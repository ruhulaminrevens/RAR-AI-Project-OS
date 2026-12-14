"""Offline registry and CLI checks; no external application runtime claims."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import rar


class DesignStudioTests(unittest.TestCase):
    def cli(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            status = rar.main(list(args))
        return status, output.getvalue()

    def test_registry_and_existing_categories(self):
        rows = rar.design_tools()
        self.assertEqual(len(rows), 15)
        self.assertEqual(len({r["id"] for r in rows}), 15)
        self.assertEqual(len(rar.skill_sources()), 25)
        self.assertIn(".rar-ai/SKILL_SOURCES.md", rar.MANAGED)
        self.assertIn(".rar-ai/DESIGN_GUIDE.md", rar.MANAGED)
        for row in rows:
            self.assertEqual(row["status"], "CATALOG_ONLY")
            self.assertEqual(row["execution"], "NOT_RUN")
            self.assertRegex(row["revision"], r"^[a-f0-9]{40}$")
            self.assertEqual(row["url"], "https://github.com/" + row["repository"] + "/tree/" + row["revision"])
        self.assertEqual({r["id"] for r in rows if r["stage"] == "qa"}, {"agent-browser", "axe-core"})

    def test_cli_and_conflicting_options(self):
        status, out = self.cli("skills", "--design-tools")
        self.assertEqual(status, 0)
        self.assertEqual(len(json.loads(out)["tools"]), 15)
        status, out = self.cli("skills", "--design-tools", "--stage", "qa")
        self.assertEqual(status, 0)
        self.assertEqual(len(json.loads(out)["tools"]), 2)
        status, out = self.cli("--format", "pretty", "skills", "--design-tools")
        self.assertEqual(status, 0)
        self.assertIn("RAR Design Studio", out)
        for args in (("--stage", "qa"), ("--design-tools", "--sources"),
                     ("--design-tools", "--name", "architect"), ("--design-tools", "--category", "testing")):
            self.assertEqual(self.cli("skills", *args)[0], 2)

    def test_malformed_registry_rejected(self):
        original = rar.SKILL_SOURCES.read_text(encoding="utf-8")
        for invalid in (original.replace("<!-- RAR_DESIGN_STUDIO_END -->", ""),
                        original.replace("| frontend-design | intelligence |", "| ui-ux-pro-max | intelligence |"),
                        original.replace("| frontend-design | intelligence |", "| frontend-design | invalid |")):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "catalog.md"
                path.write_text(invalid, encoding="utf-8")
                with patch.object(rar, "SKILL_SOURCES", path):
                    with self.assertRaises(rar.Stop):
                        rar.design_tools()


if __name__ == "__main__":
    unittest.main()
