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
        self.assertEqual(len(rows), 24)
        self.assertEqual(len({r["id"] for r in rows}), 24)
        self.assertEqual(len({r["repository"] for r in rows}), 23)
        by_id = {r["id"]: r for r in rows}
        self.assertTrue({"awesome-design-md", "web-design-guidelines", "taste-skill", "playwright-cli", "image-to-code"} <= by_id.keys())
        self.assertEqual(by_id["web-design-guidelines"]["revision"], by_id["vercel-agent-skills"]["revision"])
        self.assertEqual(by_id["taste-skill"]["revision"], "952435f63acece7d2fcb4b4d3c1786c1c43603e0")
        self.assertEqual(by_id["image-to-code"]["repository"], "Leonxlnx/imagegen-skills")
        self.assertEqual(len(rar.skill_sources()), 25)
        self.assertIn(".rar-ai/SKILL_SOURCES.md", rar.MANAGED)
        self.assertIn(".rar-ai/DESIGN_GUIDE.md", rar.MANAGED)
        for row in rows:
            self.assertEqual(row["status"], "CATALOG_ONLY")
            self.assertEqual(row["execution"], "NOT_RUN")
            self.assertRegex(row["revision"], r"^[a-f0-9]{40}$")
            self.assertEqual(row["url"], "https://github.com/" + row["repository"] + "/tree/" + row["revision"])
        self.assertEqual({r["id"] for r in rows if r["stage"] == "qa"}, {"agent-browser", "axe-core", "web-design-guidelines", "playwright-cli", "unslop"})

    def test_cross_platform_standard_and_managed_roles(self):
        expected = {
            "unslop": ("heydamir/unslop", "8091f22aaf303843caf45528541f746b4767e3de", "reference"),
            "hallmark": ("Nutlope/hallmark", "04977e15f3dfd6ee4b74c887dac3eb52665d6c92", "reference"),
            "astryx": ("meta/astryx", "b6a3c3c5d5433bc555fd358a2d5cd96a7673e7fa", "stack-gated"),
            "hairline": ("lucasmarkes/hairline", "034f4bf9902c6adcf3cf39d82f85e6010cb4e094", "stack-gated"),
            "21st-dev": ("21st-dev/skill", "d5a739a8848d30abf07126d31f82d048bc22314b", "service-gated"),
        }
        rows = {r["id"]: r for r in rar.design_tools()}
        for ident, reference in expected.items():
            row = rows[ident]
            self.assertEqual((row["repository"], row["revision"], row["gate"]), reference)
        managed = dict(rar.managed_files())
        guide = managed[".rar-ai/DESIGN_GUIDE.md"].decode()
        for check in range(1, 7):
            self.assertIn(f"DS-{check:02d}", guide)
        for text in ("Flutter", "ThemeData", "NOT_RUN", "NOT_APPLICABLE",
                     "Never import React/StyleX/DOM", "No forced installation"):
            self.assertIn(text, guide)
        for role in ("ui-designer", "ux-designer", "qa-engineer", "tech-lead"):
            agent = managed[f".agents/skills/{role}/SKILL.md"]
            self.assertEqual(agent, managed[f".claude/skills/{role}/SKILL.md"])
            self.assertIn(b"DS-0", agent)
        for path in (".rar-ai/ENGINEERING_FRAMEWORK.md", ".rar-ai/ROLE_PLAYBOOK.md",
                     ".rar-ai/PROMPTS.md", "AGENTS.md"):
            self.assertIn("cross-platform ui design standard", managed[path].decode().lower())

    def test_cli_and_conflicting_options(self):
        status, out = self.cli("skills", "--design-tools")
        self.assertEqual(status, 0)
        self.assertEqual(len(json.loads(out)["tools"]), 24)
        status, out = self.cli("skills", "--design-tools", "--stage", "qa")
        self.assertEqual(status, 0)
        self.assertEqual(len(json.loads(out)["tools"]), 5)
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
