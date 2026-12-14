"""Documentation contract for motion patterns; not runtime animation acceptance."""
import re
import unittest
from pathlib import Path

import rar

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "template" / ".rar-ai"


class MotionPatternTests(unittest.TestCase):
    def test_managed_catalog_and_fallbacks(self):
        guide = (META / "DESIGN_GUIDE.md").read_text(encoding="utf-8")
        section = guide.split("## 10. RAR Motion & Interaction Engineering", 1)[1]
        rows = re.findall(r"^\| MOTION-(\d{2}) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|$", section, re.M)
        expected = ["Easing", "Spring", "Stagger", "Fade up", "Scale in", "Parallax",
                    "Scroll triggered", "Pinned section", "Marquee", "View transition",
                    "Hover lift", "Reduced motion"]
        self.assertEqual([row[0] for row in rows], [f"{i:02d}" for i in range(1, 13)])
        self.assertEqual([row[1] for row in rows], expected)
        self.assertTrue(all(row[2] and row[3] and row[4] for row in rows))
        self.assertIn(".rar-ai/DESIGN_GUIDE.md", rar.MANAGED)
        for i in range(1, 6):
            self.assertIn(f"MQ-{i:02d}", section)
        for phrase in ("prefers-reduced-motion: reduce", "pointer: fine", "pause/stop/hide",
                       "NOT_RUN", "Existing PulsoIcon behavior stays unchanged"):
            self.assertIn(phrase, section)

    def test_workflow_links(self):
        self.assertIn("DESIGN_GUIDE.md section 10", (META / "ROLE_PLAYBOOK.md").read_text(encoding="utf-8"))
        self.assertIn("section 10", (META / "PROMPTS.md").read_text(encoding="utf-8"))
        self.assertIn("12 reusable motion patterns", (ROOT / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
