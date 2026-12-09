import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import rar


class V2Tests(unittest.TestCase):
    """v2.0.0 Mission Control: doctor/health, scan, tasks, prompt, skills, report."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.git("init", "-b", "ai/test")
        (self.root / "README.md").write_text("fixture", encoding="utf-8")
        (self.root / ".gitignore").write_text(".env\n__pycache__/\n", encoding="utf-8")
        self.commit()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "fixture")

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = rar.main(["--root", str(self.root), *args])
        return code, out.getvalue()

    def adopt(self):
        self.assertEqual(self.run_cli("adopt", "--profile", "python", "--apply")[0], 0)
        self.commit()

    def test_adopt_ignores_stale_template_bytecode(self):
        cache = rar.TEMPLATE / ".rar-ai" / "__pycache__"
        existed = cache.exists()
        cache.mkdir(parents=True, exist_ok=True)
        stale = cache / "stale_fixture.cpython-0.pyc"
        stale.write_bytes(b"stale")
        self.addCleanup(lambda: stale.unlink() if stale.exists() else None)
        if not existed:
            self.addCleanup(lambda: cache.rmdir() if cache.exists() and not any(cache.iterdir()) else None)
        self.adopt()
        self.assertEqual(list(self.root.rglob("*.pyc")), [])

    def test_doctor_before_adoption_fails_with_actions(self):
        code, out = self.run_cli("doctor")
        self.assertEqual(code, 1)
        r = json.loads(out)
        self.assertIn(r["grade"], "ABCDF")
        self.assertEqual({c["id"] for c in r["checks"] if c["status"] == "FAIL"} >= {"manifest", "agents"}, True)
        self.assertTrue(r["next_actions"])

    def test_health_score_improves_after_adoption_and_gate(self):
        before = json.loads(self.run_cli("health")[1])["score"]
        self.adopt()
        code, out = self.run_cli("health")
        after = json.loads(out)
        self.assertEqual(code, 0)
        self.assertGreater(after["score"], before)
        self.assertEqual(self.run_cli("health", "--min-score", "100")[0], 1)
        self.assertEqual(self.run_cli("health", "--min-score", "101")[0], 2)

    def test_doctor_outside_git_does_not_crash(self):
        with tempfile.TemporaryDirectory() as d:
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = rar.main(["--root", d, "doctor"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(out.getvalue())["checks"][-1]["id"], "git")

    def test_scan_reports_location_never_value(self):
        token = "ghp_" + "A1b2C3d4E5f6G7h8I9j0"
        (self.root / "config.py").write_text("x = 1\nTOKEN = '" + token + "'\n", encoding="utf-8")
        self.commit()
        code, out = self.run_cli("scan")
        self.assertEqual(code, 1)
        self.assertNotIn(token, out)
        r = json.loads(out)
        self.assertEqual(r["high"], 1)
        self.assertEqual((r["findings"][0]["path"], r["findings"][0]["line"]), ("config.py", 2))
        self.assertEqual(json.loads(self.run_cli("doctor")[1])["checks"][-1]["status"], "FAIL")

    def test_scan_clean_and_sensitive_filename_is_review(self):
        self.assertEqual(self.run_cli("scan")[0], 0)
        (self.root / "data.csv").write_text("a,b\n", encoding="utf-8")
        self.commit()
        code, out = self.run_cli("scan")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["review"], 1)

    def test_tasks_list_and_timeline(self):
        self.adopt()
        self.assertEqual(self.run_cli("task-start", "--id", "T7", "--goal", "Ship", "--acceptance", "ok",
                                      "--scope", "app", "--owner", "me")[0], 0)
        self.assertEqual(self.run_cli("checkpoint", "--summary", "half way", "--next", "finish")[0], 0)
        listing = json.loads(self.run_cli("tasks")[1])
        self.assertEqual(listing["counts"], {"REVIEW": 1})
        self.assertTrue(listing["tasks"][0]["active"])
        one = json.loads(self.run_cli("tasks", "--id", "T7")[1])
        self.assertEqual([h["state"] for h in one["history"]], ["ACTIVE", "REVIEW"])
        self.assertEqual(self.run_cli("tasks", "--id", "../x")[0], 2)

    def test_history_is_bounded(self):
        self.adopt()
        self.run_cli("task-start", "--id", "T8", "--goal", "g", "--acceptance", "a", "--scope", "s", "--owner", "o")
        for i in range(rar.HISTORY_LIMIT + 5):
            self.run_cli("checkpoint", "--summary", f"s{i}", "--next", "n", "--state", "ACTIVE")
        one = json.loads(self.run_cli("tasks", "--id", "T8")[1])
        self.assertEqual(len(one["history"]), rar.HISTORY_LIMIT)

    def test_prompt_languages_and_secret_filter(self):
        self.adopt()
        (self.root / ".env").write_text("SECRET_VALUE_XYZ", encoding="utf-8")
        code, out = self.run_cli("prompt", "--ai", "claude", "--file", ".env")
        self.assertEqual(code, 0)
        self.assertIn("Rules", out)
        self.assertIn("CLAUDE.md", out)
        self.assertNotIn("SECRET_VALUE_XYZ", out)
        code, out = self.run_cli("prompt", "--lang", "bn", "--mode", "handover")
        self.assertEqual(code, 0)
        self.assertIn("নিয়ম", out)
        dest = self.root / "p.md"
        self.assertEqual(self.run_cli("prompt", "--out", str(dest))[0], 0)
        self.assertEqual(self.run_cli("prompt", "--out", str(dest))[0], 2)

    def test_prompt_requires_manifest(self):
        self.assertEqual(self.run_cli("prompt")[0], 2)

    def test_skills_catalog(self):
        code, out = self.run_cli("skills")
        self.assertEqual(code, 0)
        rows = json.loads(out)
        self.assertEqual(len(rows), 13)
        self.assertTrue(all(r["description"] for r in rows))
        code, out = self.run_cli("skills", "--name", "architect")
        self.assertIn("# Architect", out)
        self.assertEqual(self.run_cli("skills", "--name", "nope")[0], 2)

    def test_report_html_escapes_and_is_create_only(self):
        self.adopt()
        self.run_cli("task-start", "--id", "T9", "--goal", "<script>alert(1)</script>", "--acceptance", "a",
                     "--scope", "s", "--owner", "o")
        dest = self.root / "report.html"
        self.assertEqual(self.run_cli("report", "--html", str(dest))[0], 0)
        text = dest.read_text(encoding="utf-8")
        self.assertIn("RAR Project Report", text)
        self.assertNotIn("<script>alert(1)", text)
        self.assertIn("prefers-reduced-motion", text)
        self.assertEqual(self.run_cli("report", "--html", str(dest))[0], 2)

    def test_portfolio_rows_include_health(self):
        self.adopt()
        with patch.object(rar, "registry_path", return_value=self.root.parent / (self.root.name + "-reg.json")):
            code, out = self.run_cli("portfolio", "--register")
        self.addCleanup(lambda: (self.root.parent / (self.root.name + "-reg.json")).unlink(missing_ok=True))
        self.assertEqual(code, 0)
        row = json.loads(out)[0]
        self.assertIn(row["grade"], "ABCDF")
        self.assertIsInstance(row["score"], int)

    def test_pretty_format_is_readable(self):
        self.adopt()
        code, out = self.run_cli("--format", "pretty", "doctor")
        self.assertEqual(code, 0)
        self.assertIn("Project health", out)
        self.assertNotIn("\033[", out)  # no colour when not a TTY
        self.assertRaises(json.JSONDecodeError, json.loads, out)


if __name__ == "__main__":
    unittest.main()
