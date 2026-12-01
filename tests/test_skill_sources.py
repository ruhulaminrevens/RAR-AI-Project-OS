import contextlib
import io
import json
from pathlib import Path
import unittest
import rar

ROOT = Path(__file__).resolve().parents[1]
ROLES = {p.parent.name for p in (ROOT / "template/.claude/skills").glob("*/SKILL.md")}


class SkillSourceTests(unittest.TestCase):
    """v2.2.0: curated external skill directory map with a safe adoption checklist."""

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = rar.main(list(args))
        return code, out.getvalue()

    def test_catalog_is_managed_and_linked(self):
        self.assertIn(".rar-ai/SKILL_SOURCES.md", rar.MANAGED)
        self.assertIn(".rar-ai/SKILL_SOURCES.md", dict(rar.managed_files()))
        self.assertIn("SKILL_SOURCES.md", (ROOT / "template/.rar-ai/ROLE_PLAYBOOK.md").read_text(encoding="utf-8"))

    def test_25_categories_map_to_real_roles_and_domains(self):
        rows = rar.skill_sources()
        self.assertEqual(len(rows), 25)
        for r in rows:
            self.assertTrue(r["url"].startswith("https://skillsclaude.org/skills/category/"), r)
            self.assertTrue(set(r["roles"]) <= ROLES, r)
            self.assertTrue(all(1 <= d <= 20 for d in r["domains"]), r)

    def test_cli_lists_and_filters(self):
        code, out = self.cli("skills", "--sources")
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)["categories"]), 25)
        for key in ("testing", "Testing", "agents", "Agents & MCP", "engineering"):
            code, out = self.cli("skills", "--sources", "--category", key)
            self.assertEqual(code, 0, key)
            self.assertEqual(len(json.loads(out)["categories"]), 1, key)
        self.assertEqual(self.cli("skills", "--sources", "--category", "nope")[0], 2)
        self.assertEqual(self.cli("skills", "--category", "testing")[0], 2)

    def test_catalog_has_adoption_checklist_and_no_bundled_skills(self):
        text = rar.SKILL_SOURCES.read_text(encoding="utf-8")
        for phrase in ("Safe adoption checklist", "Check the license", "Pin a revision", "DECISIONS.md"):
            self.assertIn(phrase, text)
        self.assertEqual(len(ROLES), 13)
        self.assertIsNone(rar.SECRET_TEXT.search(text))


if __name__ == "__main__":
    unittest.main()
