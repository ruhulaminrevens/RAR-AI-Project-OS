"""Regression checks for portable design craft instructions; not a visual audit."""
from pathlib import Path
import unittest

TEMPLATE = Path(__file__).resolve().parents[1] / "template"
ROLES = ("ui-designer", "ux-designer", "copywriter", "tech-lead", "qa-engineer")


class DesignCraftTests(unittest.TestCase):
    def test_pinned_references(self):
        catalog = (TEMPLATE / ".rar-ai/SKILL_SOURCES.md").read_text(encoding="utf-8")
        for repo, sha, license_name in (
            ("miqdadbadjuber/anti-slop", "aff9f88931fd0b168d4d350e6a94c17cd9682c7e", "MIT"),
            ("heydamir/unslop", "8091f22aaf303843caf45528541f746b4767e3de", "CC BY 4.0"),
            ("Leonxlnx/taste-skill", "952435f63acece7d2fcb4b4d3c1786c1c43603e0", "MIT"),
        ):
            self.assertIn(f"https://github.com/{repo}/tree/{sha} ; {license_name}", catalog)
            self.assertIn(f"https://github.com/{repo}/blob/{sha}/LICENSE", catalog)
        self.assertIn("Damir Sokolovsky", catalog)
        self.assertIn("No upstream source files are bundled or executed", catalog)

    def test_role_routing_on_both_clients(self):
        for role in ROLES:
            for client in (".agents", ".claude"):
                skill = (TEMPLATE / client / "skills" / role / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("DESIGN_GUIDE.md section 7", skill, (client, role))
                self.assertIn("RAR Design Craft Quality", skill, (client, role))
        for client in (".agents", ".claude"):
            self.assertEqual(len(list((TEMPLATE / client / "skills").glob("*/SKILL.md"))), 13)

    def test_craft_checks_and_safety(self):
        guide = (TEMPLATE / ".rar-ai/DESIGN_GUIDE.md").read_text(encoding="utf-8")
        section = guide.split("## 7. RAR Design Craft Quality", 1)[1]
        for i in range(1, 8):
            self.assertIn(f"CRAFT-{i:02d}", section)
        for phrase in ("NOT_RUN", "reduced motion", "PulsoIcon", "synthetic",
                       "Existing mandatory release", "do not edit", "executable behavior"):
            self.assertIn(phrase, section)
        playbook = (TEMPLATE / ".rar-ai/ROLE_PLAYBOOK.md").read_text(encoding="utf-8")
        self.assertIn("DESIGN_GUIDE.md section 7", playbook)


if __name__ == "__main__":
    unittest.main()
