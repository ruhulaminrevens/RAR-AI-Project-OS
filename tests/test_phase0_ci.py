"""Static workflow policy checks; actual Actions execution verified separately."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CIControls(unittest.TestCase):
    def test_pins_and_permissions(self):
        for filename in ("validate.yml", "release.yml"):
            content = (ROOT / ".github/workflows" / filename).read_text(encoding="utf-8")
            pins = re.findall(r"uses: actions/[^@\s]+@([^\s]+)", content)
            self.assertTrue(pins)
            self.assertTrue(all(re.fullmatch(r"[0-9a-f]{40}", p) for p in pins))
            self.assertEqual(content.count("uses: actions/checkout@"), content.count("persist-credentials: false"))
            self.assertIn("permissions:\n  contents: read", content)
            self.assertNotIn("pull_request_target:", content)
            if filename == "validate.yml":
                self.assertNotIn("contents: write", content)
                self.assertNotIn("secrets.", content)
            else:
                self.assertIn("needs: validation", content)
                self.assertIn("if: github.ref == 'refs/heads/main'", content)
