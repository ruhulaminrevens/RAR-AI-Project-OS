"""Regression tests for engine defects found in the first external pilot (NABIAD, v3.1.0).

Each test reproduces a defect with synthetic data and fails on the v3.1.0 engine.
"""
import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import rar
from rar_os.services import command_center, context, performance, progress, roadmap, security


def _git(path, *args):
    return subprocess.run(["git", *args], cwd=path, check=True, capture_output=True, text=True).stdout.strip()


def _init_repo(path):
    _git(path, "init", "-b", "main")
    _git(path, "config", "user.email", "test@example.invalid")
    _git(path, "config", "user.name", "Test User")
    (path / "README.md").write_text("# Demo\n", encoding="utf-8")
    _git(path, "add", "README.md")
    _git(path, "commit", "-m", "init")
    _git(path, "switch", "-c", "ai/pilot-test")


def _run(root, *argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = rar.main(["--root", str(root), *argv])
    return rc, out.getvalue(), err.getvalue()


class TaskStateDirectoryTests(unittest.TestCase):
    """D1: progress and roadmap init stopped with 'Unexpected path type' once a task record existed."""

    def _project(self, tmp):
        root = Path(tmp).resolve() / "proj"
        root.mkdir()
        _init_repo(root)
        state = root / ".rar-ai" / "task-state"
        state.mkdir(parents=True)
        (state / "T1.json").write_text(json.dumps({"id": "T1", "goal": "Pilot task", "state": "DONE"}), encoding="utf-8")
        (state / "list.json").write_text("[1, 2]", encoding="utf-8")  # malformed record is skipped
        (state / "broken.json").write_text("{", encoding="utf-8")
        return root

    def test_loaders_read_real_task_state_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            records = progress._load_task_records(root)
            self.assertEqual(list(records), ["T1"])
            seeded = roadmap._seed_nodes_from_tasks(root)
            self.assertEqual([n["id"] for n in seeded], ["T1"])

    @unittest.skipIf(os.name == "nt", "symlink creation needs privileges on Windows")
    def test_linked_task_record_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            outside = Path(tmp).resolve() / "outside.json"
            outside.write_text(json.dumps({"id": "EVIL", "state": "DONE"}), encoding="utf-8")
            (root / ".rar-ai" / "task-state" / "evil.json").symlink_to(outside)
            self.assertNotIn("EVIL", progress._load_task_records(root))
            self.assertNotIn("EVIL", [n["id"] for n in roadmap._seed_nodes_from_tasks(root)])

    def test_cli_roadmap_init_and_progress_with_task_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            _git(root, "add", "-A")
            _git(root, "commit", "-m", "task records")
            rc, out, err = _run(root, "roadmap", "init", "--repository", "owner/proj")
            self.assertEqual(rc, 0, err)
            digest = json.loads(out)["plan_digest"]
            rc, out, err = _run(root, "roadmap", "init", "--repository", "owner/proj", "--apply", "--digest", digest)
            self.assertEqual(rc, 0, err)
            rc, out, err = _run(root, "progress")
            self.assertEqual(rc, 0, err)
            proj = json.loads(out)
            self.assertIn("T1", [n["id"] for n in proj["nodes"]])


class CredentialPatternTests(unittest.TestCase):
    """D2: case-insensitive vendor prefixes flagged ordinary words and base64 as high secrets."""

    FAKE_AWS = "AKIA" + "ABCDEFGHIJKLMNOP"  # synthetic, split so this file is not itself flagged

    def test_ordinary_text_is_not_a_credential(self):
        for text in ("const region = 'asian_and_pacific_markets';",
                     "img = 'data:image/png;base64,R0lGODlhAKIAqgCyAAAAAAAAACH5BAEAAAAALAAAAAA'",
                     "see task-management-overview-notes for details",
                     "GHP_" + "a" * 20):
            with self.subTest(text=text):
                self.assertIsNone(security.SECRET.search(text))
                self.assertIsNone(context.DENY_TEXT.search(text))

    def test_real_token_shapes_are_still_flagged(self):
        for text in ("aws = '" + self.FAKE_AWS + "'", "ghp_" + "a" * 20, "github_pat_" + "b" * 20,
                     "sk-" + "c" * 20, "xoxb-" + "1" * 12):
            with self.subTest(text=text[:8]):
                self.assertIsNotNone(security.SECRET.search(text))
                self.assertIsNotNone(context.DENY_TEXT.search(text))

    def test_scan_counts_only_the_real_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            _init_repo(root)
            (root / "app.js").write_text("const r = 'asian_and_pacific_markets';\nconst k = '" + self.FAKE_AWS + "';\n",
                                         encoding="utf-8")
            _git(root, "add", "app.js")
            _git(root, "commit", "-m", "app")
            result = security.scan(root)
            self.assertEqual(result["high"], 1)
            self.assertEqual([f["line"] for f in result["findings"] if f["severity"] == "high"], [2])


FLAKY_BENCH = """import hashlib, os, pathlib, sys, tempfile
marker = pathlib.Path(tempfile.gettempdir()) / ("rar-d3-" + hashlib.sha256(os.getcwd().encode()).hexdigest()[:16])
n = int(marker.read_text()) if marker.exists() else 0
marker.write_text(str(n + 1))
print("synthetic benchmark output line")
sys.exit(3 if n == FAIL_AT else 0)
"""


class FailedBenchmarkVisibilityTests(unittest.TestCase):
    """D3: a failed run recorded only 'nonzero exit' and read as NOT_MEASURED with overall REVIEW."""

    def _project(self, tmp, fail_at):
        root = Path(tmp).resolve() / "proj"
        root.mkdir()
        _init_repo(root)
        (root / "bench").mkdir()
        (root / "bench" / "work.py").write_text(FLAKY_BENCH.replace("FAIL_AT", str(fail_at)), encoding="utf-8")
        (root / ".rar-ai").mkdir()
        (root / ".rar-ai" / "performance.json").write_text(json.dumps({
            "schema": 1,
            "benchmarks": [{"id": "work", "argv": ["python", "bench/work.py"], "repeats": 3, "timeout": 60}],
            "budgets": [{"benchmark": "work", "statistic": "p95", "max_ms": 60000}],
            "techniques": {"PERF-11": {"implementation": "implemented", "evidence": ["benchmark:work"]}}}), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-m", "bench")
        return root

    def _bench(self, root):
        rc, out, err = _run(root, "performance", "benchmark", "--id", "work")
        self.assertEqual(rc, 0, err)
        digest = json.loads(out)["plan_digest"]
        rc, out, err = _run(root, "performance", "benchmark", "--id", "work", "--run", "--digest", digest)
        return rc, json.loads(out)

    def _cleanup_marker(self, root):
        import hashlib
        marker = Path(tempfile.gettempdir()) / ("rar-d3-" + hashlib.sha256(str(root).encode()).hexdigest()[:16])
        self.addCleanup(lambda: marker.unlink(missing_ok=True))

    def test_measured_run_failure_is_recorded_and_fails_the_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp, fail_at=2)  # warm-up 0, measured 1 pass, measured 2 fails
            self._cleanup_marker(root)
            rc, receipt = self._bench(root)
            self.assertEqual(receipt["status"], "FAIL")
            failure = receipt["failure"]
            self.assertEqual((failure["run"], failure["phase"], failure["exit_code"]), (2, "measured", 3))
            self.assertEqual(failure["completed_measured_runs"], 1)
            self.assertEqual(failure["runner_reason"], "nonzero exit")
            self.assertEqual(failure["output"], "withheld")
            self.assertGreater(failure["captured_bytes"], 0)
            self.assertNotIn("synthetic benchmark output", json.dumps(receipt))

            rc, out, _ = _run(root, "performance", "audit")
            report = json.loads(out)
            self.assertEqual(report["status"], "FAIL")
            self.assertEqual(report["benchmarks"][0]["status"], "FAIL")
            self.assertEqual(report["benchmarks"][0]["failure"]["run"], 2)
            self.assertEqual(report["budgets"][0]["status"], "FAIL")
            self.assertTrue(report["budgets"][0]["run_failed"])
            self.assertEqual(performance.release_summary(report)["benchmark_failures"], 1)
            md = performance.markdown(report)
            self.assertIn("measured run 2 of 3 failed: nonzero exit (exit code 3)", md)
            html = command_center._render_performance_section(report)
            self.assertIn("measured run 2 of 3 failed", html)

            rc, out, _ = _run(root, "performance", "status")
            self.assertEqual(json.loads(out)["benchmarks"][0]["status"], "FAIL")

            # A later passing run replaces the failure as the latest evidence.
            import time
            time.sleep(1.1)
            rc, receipt = self._bench(root)
            self.assertEqual(receipt["status"], "PASS", receipt)
            self.assertIsNone(receipt["failure"])
            rc, out, _ = _run(root, "performance", "audit")
            self.assertEqual(json.loads(out)["benchmarks"][0]["status"], "PASS")

    def test_warm_up_failure_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp, fail_at=0)
            self._cleanup_marker(root)
            rc, receipt = self._bench(root)
            self.assertEqual(receipt["failure"]["phase"], "warm-up")
            self.assertEqual(receipt["failure"]["completed_measured_runs"], 0)


class PlainJsSpaTraitTests(unittest.TestCase):
    """D4: a framework-free hash-routed app was not detected as an SPA."""

    def _traits(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel, text in files.items():
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(text, encoding="utf-8")
            return set(performance.scan(root, sorted(files))["traits"])

    def test_hash_routed_plain_js_app_is_spa(self):
        traits = self._traits({"index.html": "<div id=app></div>",
                               "src/app.js": "function route(){}\nwindow.addEventListener('hashchange', route);\n"})
        self.assertIn("spa", traits)
        self.assertIn("web", traits)

    def test_static_site_and_tests_and_vendored_code_are_not_spa(self):
        traits = self._traits({"index.html": "<p>hi</p>", "src/site.js": "console.log(history.length);\n",
                               "tests/route.test.js": "addEventListener('popstate', f)\n",
                               "vendor/lib.min.js": "addEventListener('popstate', f)\n"})
        self.assertNotIn("spa", traits)


if __name__ == "__main__":
    unittest.main()
