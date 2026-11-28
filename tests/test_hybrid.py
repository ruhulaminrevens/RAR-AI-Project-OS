import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import rar


class HybridTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.git("init", "-b", "ai/test")
        (self.root / "README.md").write_text("fixture", encoding="utf-8")
        self.commit()
    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)
    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "fixture")
    def run_cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return rar.main(["--root", str(self.root), *args])
    def adopt(self):
        self.assertEqual(self.run_cli("adopt", "--profile", "python", "--apply"), 0)
        self.commit()
    def test_version(self):
        expected = (rar.KIT / "VERSION").read_text(encoding="utf-8").strip()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as exc:
            rar.main(["--version"])
        self.assertEqual(exc.exception.code, 0)
        self.assertEqual(out.getvalue().strip(), "RAR AI Project OS " + expected)
        self.assertRegex(expected, r"^\d+\.\d+\.\d+$")
    def test_preview_no_write(self):
        self.assertEqual(self.run_cli("adopt"), 0)
        self.assertFalse((self.root / ".rar-ai").exists())
    def test_adopt_preserves_custom_file(self):
        (self.root / "AGENTS.md").write_text("custom")
        self.commit()
        self.adopt()
        self.assertEqual((self.root / "AGENTS.md").read_text(), "custom")
        self.assertEqual(self.run_cli("sync", "--apply"), 2)
    def test_sync_update_preserves_state(self):
        self.adopt()
        state = self.root / ".rar-ai/PROJECT_STATE.md"
        state.write_text("local project history")
        self.commit()
        with patch.object(rar, "managed_files", return_value=iter([("AGENTS.md", b"new template")])):
            self.assertEqual(self.run_cli("sync", "--apply"), 0)
        self.assertEqual((self.root / "AGENTS.md").read_bytes(), b"new template")
        self.assertEqual(state.read_text(), "local project history")
    def test_sync_local_edit_conflict(self):
        self.adopt()
        p = self.root / "AGENTS.md"
        p.write_text("custom rule")
        self.commit()
        with patch.object(rar, "managed_files", return_value=iter([("AGENTS.md", b"new template")])):
            self.assertEqual(self.run_cli("sync", "--apply"), 2)
        self.assertEqual(p.read_text(), "custom rule")
    def test_refuse_main_and_dirty(self):
        self.git("checkout", "-b", "main")
        self.assertEqual(self.run_cli("adopt", "--apply"), 2)
        self.git("checkout", "ai/test")
        (self.root / "untracked").write_text("keep")
        self.assertEqual(self.run_cli("adopt", "--apply"), 2)
    def test_context_excludes_secrets_and_traversal(self):
        (self.root / ".env").write_text("DO_NOT_SHOW")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(rar.main(["--root", str(self.root), "context", "--file", ".env"]), 0)
        self.assertNotIn("DO_NOT_SHOW", out.getvalue())
        self.assertEqual(self.run_cli("context", "--file", "../outside"), 2)
    def test_task_checkpoint_and_no_duplicate_active(self):
        self.adopt()
        args = ("task-start", "--id", "T1", "--goal", "fix", "--acceptance", "test", "--scope", "src", "--owner", "me")
        self.assertEqual(self.run_cli(*args), 0)
        self.assertEqual(self.run_cli(*args), 2)
        self.assertEqual(self.run_cli("checkpoint", "--summary", "work", "--next", "review"), 0)
        self.assertEqual(self.run_cli("resume"), 0)
        self.assertEqual(self.run_cli("checkpoint", "--summary", "work", "--next", "release", "--state", "DONE"), 2)
    def test_validation_without_tests_is_not_pass(self):
        self.adopt()
        self.assertEqual(self.run_cli("validate", "--run"), 2)
        self.assertEqual(self.run_cli("release"), 2)
    def test_real_validation_and_stale_evidence(self):
        self.adopt()
        folder = self.root / "tests"
        folder.mkdir()
        (folder / "test_example.py").write_text("import unittest\nclass T(unittest.TestCase):\n def test_ok(self): self.assertEqual(1,1)\n", encoding="utf-8")
        (self.root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
        self.commit()
        self.assertEqual(self.run_cli("validate", "--run"), 0)
        self.assertEqual(self.run_cli("release"), 0)
        (self.root / "README.md").write_text("changed")
        self.assertEqual(self.run_cli("release"), 2)
    def test_empty_test_suite_not_pass(self):
        self.adopt()
        folder = self.root / "tests"
        folder.mkdir()
        (folder / "test_empty.py").write_text("# no test cases", encoding="utf-8")
        self.assertEqual(self.run_cli("validate", "--run"), 1)
    def test_custom_checks_require_explicit_opt_in(self):
        self.adopt()
        p = self.root / ".rar-ai/project.json"
        m = json.loads(p.read_text(encoding="utf-8"))
        m["profile"] = "generic"
        m["checks"] = [["python", "-c", "print(123)"]]
        p.write_text(json.dumps(m), encoding="utf-8")
        self.commit()
        self.assertEqual(self.run_cli("validate"), 0)
        self.assertEqual(self.run_cli("validate", "--run"), 2)
        self.assertEqual(self.run_cli("validate", "--custom", "--run"), 0)
        self.assertEqual(self.run_cli("release"), 0)
        m["checks"] = [["bash", "-c", "echo unsafe"]]
        p.write_text(json.dumps(m), encoding="utf-8")
        self.assertEqual(self.run_cli("validate", "--custom", "--run"), 2)
    def test_portfolio_html_escapes(self):
        self.adopt()
        registry = self.root / "registry.json"
        dest = self.root / "dashboard.html"
        with patch.object(rar, "registry_path", return_value=registry):
            self.assertEqual(self.run_cli("portfolio", "--register", "--html", str(dest)), 0)
            self.assertIn("RAR Command Center", dest.read_text(encoding="utf-8"))
            self.assertEqual(self.run_cli("portfolio", "--html", str(dest)), 2)


if __name__ == "__main__":
    unittest.main()
