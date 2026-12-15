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


def _snapshot():
    from rar_os.services import observability
    return {"observed_utc": "2026-12-15T00:00:00Z", "head": "a" * 40, "max_age_seconds": 3600,
            "checks": [observability.row("git", "PASS", "Clean"), observability.row("validation", "PASS", "Current"),
                       observability.row("local_stage", "NOT_CONFIGURED", "No stage")],
            "note": "Synthetic snapshot"}


def _count(doc, label):
    import re
    m = re.search(r'<div class="stat"><span>' + label + r'</span><b>(\d+)</b></div>', doc)
    return int(m.group(1))


class CommandCenterHonestyTests(unittest.TestCase):
    """D5: header counts left out the security scan, highs were hidden behind review rows,
    and a progress error looked like an unconfigured roadmap."""

    def _security(self):
        review = [{"path_id": f"r{i}", "path": None, "line": 0, "kind": "sensitive-path-review", "severity": "review"}
                  for i in range(25)]
        high = [{"path_id": "h1", "path": "src/app.js", "line": 7, "kind": "potential-credential", "severity": "high"}]
        return {"status": "FAIL", "high": 1, "review": 25, "findings": review + high}

    def test_header_counts_include_security_and_performance(self):
        doc = command_center.render(_snapshot(), security_report=self._security(),
                                    performance_report=None)
        self.assertEqual(_count(doc, "FAIL"), 1)
        self.assertEqual(_count(doc, "PASS"), 2)

    def test_high_findings_listed_first_and_withheld_paths_named(self):
        doc = command_center.render(_snapshot(), security_report=self._security())
        block = doc[doc.index("Scoped Security Scan"):]
        block = block[:block.index("</ul>")]
        self.assertIn("src/app.js:7", block)
        self.assertLess(block.index("src/app.js:7"), block.index("[path withheld]"))
        self.assertNotIn("None:0", block)
        self.assertIn("1 high · 25 review · showing 20", block)

    def test_progress_error_is_unavailable_not_unconfigured(self):
        doc = command_center.render(_snapshot(), roadmap_error="Unexpected path type")
        for sec_id in ("roadmap", "tasks"):
            section = doc[doc.index(f'<section id="{sec_id}"'):]
            section = section[:section.index("</section>")]
            self.assertIn("UNAVAILABLE", section)
            self.assertNotIn("NOT_CONFIGURED", section)
            self.assertIn("Unexpected path type", section)
        self.assertEqual(_count(doc, "UNAVAILABLE"), 1)

    def test_scan_keeps_high_findings_when_the_list_is_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            _init_repo(root)
            logs = root / "logs"
            logs.mkdir()
            for i in range(security.MAX_FINDINGS + 5):
                (logs / f"run{i:03d}.log").write_text("ok\n", encoding="utf-8")
            (root / "zz.js").write_text("const k = 'ghp_" + "a" * 20 + "';\n", encoding="utf-8")
            _git(root, "add", "-A")
            _git(root, "commit", "-m", "many")
            result = security.scan(root)
            self.assertEqual(result["high"], 1)
            self.assertTrue(result["findings_truncated"])
            self.assertEqual(sum(f["severity"] == "high" for f in result["findings"]), 1)
            self.assertEqual(len(result["findings"]), security.MAX_FINDINGS)

    def test_cli_command_center_reports_progress_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "proj"
            root.mkdir()
            _init_repo(root)
            rc, out, err = _run(root, "roadmap", "init", "--repository", "owner/proj")
            digest = json.loads(out)["plan_digest"]
            rc, out, err = _run(root, "roadmap", "init", "--repository", "owner/proj", "--apply", "--digest", digest)
            self.assertEqual(rc, 0, err)
            (root / ".rar-ai" / "task-state").write_text("not a folder", encoding="utf-8")
            _git(root, "add", "-A")
            _git(root, "commit", "-m", "broken task-state")
            dest = Path(tmp).resolve() / "out" / "cc.html"
            dest.parent.mkdir()
            rc, out, err = _run(root, "command-center", "--out", str(dest))
            self.assertEqual(rc, 0, err)
            digest = json.loads(out)["plan_digest"]
            rc, out, err = _run(root, "command-center", "--out", str(dest), "--apply", "--digest", digest)
            self.assertEqual(rc, 0, err)
            doc = dest.read_text(encoding="utf-8")
            section = doc[doc.index('<section id="roadmap"'):]
            self.assertIn("UNAVAILABLE", section[:section.index("</section>")])


class ValidateReasonTests(unittest.TestCase):
    """C1: validate printed 'FAIL (raw output withheld; 65536 bytes captured)' with no reason."""

    def _project(self, tmp, checks):
        root = Path(tmp).resolve()
        _init_repo(root)
        rc, _, err = _run(root, "adopt", "--profile", "generic", "--apply")
        self.assertEqual(rc, 0, err)
        path = root / ".rar-ai" / "project.json"
        m = json.loads(path.read_text(encoding="utf-8"))
        m["checks"] = checks
        path.write_text(json.dumps(m), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-m", "checks")
        return root

    def test_output_budget_and_exit_code_are_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp, [["python", "-c", "print('x' * 200000)"],
                                       ["python", "-c", "import sys; sys.exit(4)"],
                                       ["python", "-c", "print('quiet')"]])
            rc, out, err = _run(root, "validate", "--custom", "--run")
            self.assertEqual(rc, 1)
            lines = [x for x in out.splitlines() if x.startswith("Check ")]
            self.assertIn("FAIL - output budget exceeded: the check printed more than 65536 bytes", lines[0])
            self.assertIn("FAIL - exit code 4", lines[1])
            self.assertTrue(lines[2].startswith("Check 3: PASS (raw output withheld;"), lines[2])
            self.assertNotIn("xxxx", out)
            result, _ = json.JSONDecoder().raw_decode(out[out.index("{\n  \"utc\""):])
            self.assertEqual(result["checks"][0]["output_limit_bytes"], 65536)


if __name__ == "__main__":
    unittest.main()
