import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import rar

ROOT = Path(__file__).resolve().parents[1]


class FrameworkTests(unittest.TestCase):
    """v2.1.0: central Engineering Framework shipped, synced, browsable and checked."""

    def cli(self, *args, root=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = rar.main((["--root", str(root)] if root else []) + list(args))
        return code, out.getvalue()

    def test_framework_is_a_managed_template_file(self):
        self.assertTrue(rar.FRAMEWORK.is_file())
        self.assertIn(".rar-ai/ENGINEERING_FRAMEWORK.md", rar.MANAGED)
        self.assertIn(".rar-ai/ENGINEERING_FRAMEWORK.md", dict(rar.managed_files()))

    def test_entry_points_reference_framework(self):
        for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".rar-ai/PROTOCOL.md"):
            self.assertIn("ENGINEERING_FRAMEWORK.md", (ROOT / "template" / name).read_text(encoding="utf-8"), name)

    def test_framework_index_has_15_sections_and_20_domains(self):
        code, out = self.cli("framework")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual([s["number"] for s in data["sections"]], list(range(1, 16)))
        self.assertEqual([d["number"] for d in data["domains"]], list(range(1, 21)))

    def test_framework_prints_one_part(self):
        code, out = self.cli("framework", "--section", "10")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("## 10. DEFINITION OF DONE"))
        self.assertNotIn("## 11.", out)
        code, out = self.cli("framework", "--domain", "14")
        self.assertTrue(out.startswith("### 14. Testing & Quality Assurance"))
        self.assertNotIn("### 15.", out)
        self.assertEqual(self.cli("framework", "--domain", "21")[0], 2)

    def test_framework_has_no_secret_patterns(self):
        text = rar.FRAMEWORK.read_text(encoding="utf-8")
        self.assertIsNone(rar.SECRET_TEXT.search(text))

    def test_installer_and_adopt_deliver_framework_and_doctor_checks_it(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d).resolve()
            r = subprocess.run([sys.executable, str(ROOT / "install.py"), "--target", str(dest), "--apply"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertEqual((dest / ".rar-ai/ENGINEERING_FRAMEWORK.md").read_bytes(), rar.FRAMEWORK.read_bytes())
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            git = lambda *a: subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True)
            git("init", "-b", "ai/fw")
            (root / "README.md").write_text("x", encoding="utf-8")
            commit = lambda: (git("add", "."), git("-c", "user.name=T", "-c", "user.email=t@example.invalid", "commit", "-m", "c"))
            commit()
            self.assertEqual(self.cli("adopt", "--apply", root=root)[0], 0)
            commit()
            fw = [c for c in json.loads(self.cli("doctor", root=root)[1])["checks"] if c["id"] == "framework"][0]
            self.assertEqual(fw["status"], "PASS")
            (root / ".rar-ai/ENGINEERING_FRAMEWORK.md").unlink()
            commit()
            fw = [c for c in json.loads(self.cli("doctor", root=root)[1])["checks"] if c["id"] == "framework"][0]
            self.assertEqual(fw["status"], "WARN")
            self.assertIn("sync", fw["fix"])
            code, out = self.cli("prompt", root=root)
            self.assertIn("ENGINEERING_FRAMEWORK.md", out)


    def test_performance_playbook_prompt_and_skills_stay_aligned(self):
        import re
        code, domain = self.cli("framework", "--domain", "16")
        self.assertEqual(code, 0)
        self.assertTrue(domain.startswith("### 16. Performance & Resource Optimization"))
        checklist = re.findall(r"^([0-9]+)[.] [*][*](.+?)[*][*] — ", domain, re.M)
        self.assertEqual([int(n) for n, _ in checklist], list(range(1, 32)))
        self.assertEqual(len({name for _, name in checklist}), 31)
        prompt = (ROOT / "template/.rar-ai/PROMPTS.md").read_text(encoding="utf-8")
        section = prompt.split("## ১১. Application Performance & Optimization — Master Prompt", 1)[1]
        prompt_items = re.findall(r"^([0-9]+)[.] (.+?) — ", section, re.M)
        self.assertEqual(prompt_items, checklist)
        managed = dict(rar.managed_files())
        self.assertIn(".rar-ai/PROMPTS.md", managed)
        skills = [f".{platform}/skills/speed-engineer/SKILL.md" for platform in ("agents", "claude")]
        for path in skills:
            self.assertIn(path, managed)
            content = (ROOT / "template" / path).read_text(encoding="utf-8")
            self.assertIn("Domain 16", content)
            self.assertIn("PROMPTS.md", content)
        self.assertEqual((ROOT / "template" / skills[0]).read_bytes(),
                         (ROOT / "template" / skills[1]).read_bytes())


if __name__ == "__main__":
    unittest.main()
