"""Performance Audit & Readiness engine tests on synthetic fixtures only."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import rar
from rar_os.core.paths import Stop
from rar_os.services import command_center, performance

FRAMEWORK = (Path(rar.KIT) / "template/.rar-ai/ENGINEERING_FRAMEWORK.md").read_text(encoding="utf-8")
ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True, env=ENV).stdout.strip()


def cli(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = rar.main(list(args))
    return code, out.getvalue()


class Fixture:
    def __init__(self, files):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q", "-b", "main")
        self.write(files)
        git(self.root, "switch", "-q", "-c", "ai/perf")
        self.commit()

    def write(self, files):
        for rel, text in files.items():
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")

    def commit(self):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "--allow-empty", "-m", "fixture")

    def close(self):
        self.tmp.cleanup()


APP = {
    "package.json": json.dumps({"dependencies": {"react": "1", "pg": "1"}}),
    "src/App.jsx": "const Page = React.lazy(() => import('./Big'));\nexport default function App(){ return <img src='a.png'/> }\n",
    "src/db.js": "for (const id of ids) {\n  await db.query('SELECT * FROM synthetic_orders WHERE id=$1', [id]);\n}\n",
    "src/search.js": "export const run = debounce(() => fetch('/api'), 200);\n",
    "tests/test_app.py": "import unittest\n",
}


class CatalogTests(unittest.TestCase):
    def test_catalog_matches_framework_31_techniques(self):
        rows = performance.catalog(FRAMEWORK)
        self.assertEqual([r["id"] for r in rows], [f"PERF-{i:02d}" for i in range(1, 32)])
        self.assertEqual(rows[0]["name"], "Skeleton Loading Screens")
        self.assertEqual(rows[30]["name"], "Low-End Device & Network Testing")
        self.assertEqual(len(performance.T), 31)
        with self.assertRaises(Stop):
            performance.catalog(FRAMEWORK.replace("31. **Low-End", "32. **Low-End"))

    def test_config_validation_fails_closed(self):
        ok = {"schema": 1, "benchmarks": [{"id": "b", "argv": ["python", "bench.py"]}],
              "budgets": [{"benchmark": "b", "statistic": "p95", "max_ms": 10}],
              "techniques": {"PERF-05": {"implementation": "implemented", "evidence": ["benchmark:b", "tests/test_x.py"]}}}
        cfg = performance.parse_config(json.dumps(ok).encode())
        self.assertEqual(cfg["benchmarks"][0]["repeats"], 5)
        bad = [
            {**ok, "extra": 1},
            {**ok, "schema": 2},
            {**ok, "benchmarks": [{"id": "b", "argv": ["bash", "-c", "x"]}]},
            {**ok, "benchmarks": [{"id": "b", "argv": ["/usr/bin/python", "x"]}]},
            {**ok, "benchmarks": [{"id": "b", "argv": ["python", "x", "password='hunter2-synthetic'"]}]},
            {**ok, "budgets": [{"benchmark": "missing", "statistic": "p95", "max_ms": 1}]},
            {**ok, "techniques": {"PERF-32": {}}},
            {**ok, "techniques": {"PERF-01": {"applicability": "not_applicable"}}},
            {**ok, "techniques": {"PERF-01": {"evidence": ["../outside.py"]}}},
            {**ok, "techniques": {"PERF-01": {"evidence": ["benchmark:unknown"]}}},
        ]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(Stop):
                performance.parse_config(json.dumps(value).encode())
        with self.assertRaises(Stop):
            performance.parse_config(b'{"schema":1,"schema":1}')


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture(APP)

    def tearDown(self):
        self.fx.close()

    def test_static_detection_never_verifies(self):
        code, out = cli("--root", str(self.fx.root), "performance", "audit")
        self.assertEqual(code, 0)
        report = json.loads(out)
        self.assertNotIn("synthetic_orders", out)  # no source content leaves the scan
        self.assertIn("spa", report["traits"])
        self.assertIn("db", report["traits"])
        by = {r["id"]: r for r in report["techniques"]}
        self.assertEqual(by["PERF-15"]["implementation"], "DETECTED")
        self.assertEqual(by["PERF-15"]["status"], "NOT_MEASURED")
        self.assertEqual(by["PERF-04"]["status"], "NOT_MEASURED")  # conditional, signal present
        self.assertEqual(by["PERF-10"]["status"], "NOT_APPLICABLE")  # Redis: conditional
        self.assertEqual(by["PERF-29"]["status"], "NOT_APPLICABLE")  # no fonts
        self.assertEqual(report["summary"]["verified"], 0)
        self.assertEqual(report["summary"]["total"], 31)
        s = report["summary"]
        self.assertEqual(s["applicable"], s["verified"] + s["pending"] + s["not_measured"])
        self.assertEqual(report["findings"]["select-star"]["count"], 1)
        self.assertEqual(report["findings"]["query-in-loop"]["count"], 1)
        self.assertTrue(report["roadmap"])
        self.assertEqual([x["priority"] for x in report["roadmap"]], list(range(1, len(report["roadmap"]) + 1)))
        self.assertTrue(report["skill_discovery"]["suggested"])
        self.assertEqual(report["skill_discovery"]["external_search"], "NOT_RUN")
        self.assertFalse(report["network"])
        self.assertFalse(report["release_authorized"])
        code, out = cli("--root", str(self.fx.root), "performance", "status")
        self.assertEqual(json.loads(out)["kind"], "RAR_PERFORMANCE_STATUS")

    def test_flag_misuse_rejected(self):
        for args in (["performance", "audit", "--run"], ["performance", "status", "--id", "x"],
                     ["performance", "benchmark"], ["performance", "audit", "--out", "a.md"]):
            code, _ = cli("--root", str(self.fx.root), *args)
            self.assertEqual(code, 2)

    def test_report_preview_then_exact_apply(self):
        code, out = cli("--root", str(self.fx.root), "performance", "report", "--out", "docs/PERFORMANCE.md")
        plan = json.loads(out)
        self.assertEqual(plan["status"], "PREVIEW")
        self.assertFalse((self.fx.root / "docs/PERFORMANCE.md").exists())
        code, _ = cli("--root", str(self.fx.root), "performance", "report", "--out", "docs/PERFORMANCE.md", "--apply", "--digest", "0" * 64)
        self.assertEqual(code, 2)
        code, out = cli("--root", str(self.fx.root), "performance", "report", "--out", "docs/PERFORMANCE.md", "--apply", "--digest", plan["plan_digest"])
        self.assertEqual(json.loads(out)["status"], "WRITTEN")
        text = (self.fx.root / "docs/PERFORMANCE.md").read_text(encoding="utf-8")
        self.assertIn("# Performance Audit & Readiness", text)
        self.assertIn("PERF-31", text)
        code, _ = cli("--root", str(self.fx.root), "performance", "report", "--out", "../escape.md")
        self.assertEqual(code, 2)

    def test_release_without_config_is_unchanged(self):
        code, _ = cli("--root", str(self.fx.root), "adopt", "--apply")
        self.assertEqual(code, 0)
        self.fx.commit()
        code, out = cli("--root", str(self.fx.root), "release")
        result = json.loads(out)
        self.assertEqual(result["performance"]["status"], "NOT_CONFIGURED")
        self.assertEqual(code, 2)  # unchanged: no current local validation evidence
        self.assertEqual(len(result["remaining"]), 2)


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture({**APP, "bench/work.py": "sum(range(1000))\n",
                           ".rar-ai/performance.json": json.dumps({
                               "schema": 1,
                               "benchmarks": [{"id": "work", "argv": ["python", "bench/work.py"], "repeats": 3, "timeout": 60}],
                               "budgets": [{"benchmark": "work", "statistic": "p95", "max_ms": 60000}],
                               "techniques": {"PERF-11": {"implementation": "implemented", "evidence": ["benchmark:work"]},
                                              "PERF-10": {"applicability": "not_applicable", "reason": "No shared cache"}}})})
        self.root = str(self.fx.root)

    def tearDown(self):
        self.fx.close()

    def run_bench(self):
        code, out = cli("--root", self.root, "performance", "benchmark", "--id", "work")
        self.assertEqual(code, 0)
        plan = json.loads(out)
        self.assertEqual(plan["execution"], "NOT_RUN")
        code, out = cli("--root", self.root, "performance", "benchmark", "--id", "work", "--run", "--digest", plan["plan_digest"])
        return code, json.loads(out)

    def test_benchmark_receipt_verifies_and_compares(self):
        code, _ = cli("--root", self.root, "performance", "benchmark", "--id", "work", "--run", "--digest", "f" * 64)
        self.assertEqual(code, 2)
        code, receipt = self.run_bench()
        self.assertEqual(code, 0, receipt)
        self.assertEqual(receipt["status"], "PASS")
        self.assertEqual(len(receipt["samples_ms"]), 3)
        self.assertTrue(receipt["lab_only"])
        self.assertEqual(git(self.fx.root, "status", "--porcelain"), "")  # receipt stays in Git metadata
        code, out = cli("--root", self.root, "performance", "audit")
        report = json.loads(out)
        by = {r["id"]: r for r in report["techniques"]}
        self.assertEqual(by["PERF-11"]["status"], "VERIFIED")
        self.assertEqual(by["PERF-10"]["reason"], "Owner: No shared cache")
        self.assertEqual(report["budgets"][0]["status"], "PASS")
        code, out = cli("--root", self.root, "performance", "compare", "--id", "work")
        self.assertEqual(json.loads(out)["status"], "NOT_MEASURED")
        self.assertEqual(code, 2)
        import time
        time.sleep(1.1)
        self.assertEqual(self.run_bench()[0], 0)
        code, out = cli("--root", self.root, "performance", "compare", "--id", "work")
        self.assertIn(json.loads(out)["status"], ("PASS", "FAIL"))
        html = command_center._render_performance_section(report)
        self.assertIn("Performance Readiness", html)
        self.assertIn("Readiness", html)

    def test_budget_failure_blocks_release_and_stale_evidence(self):
        cfg_path = self.fx.root / ".rar-ai/performance.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["budgets"][0]["max_ms"] = 0.001
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        self.fx.commit()
        code, receipt = self.run_bench()
        self.assertEqual(code, 1)
        self.assertEqual(receipt["status"], "FAIL")
        self.assertEqual(receipt["budgets"][0]["status"], "FAIL")
        code, out = cli("--root", self.root, "performance", "status")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["status"], "FAIL")
        # Not adopted: release requires a manifest, so evaluate the release summary directly.
        report, _ = rar.performance_audit(self.fx.root)
        summary = performance.release_summary(report)
        self.assertEqual(summary["budget_failures"], 1)
        by = {r["id"]: r for r in report["techniques"]}
        self.assertEqual(by["PERF-11"]["status"], "NOT_MEASURED")
        code, _ = cli("--root", self.root, "adopt", "--apply")
        self.assertEqual(code, 0)
        self.fx.commit()
        code, out = cli("--root", self.root, "release")
        self.assertEqual(code, 2)
        result = json.loads(out)
        self.assertEqual(result["performance"]["budget_failures"], 1)
        self.assertTrue(any("performance budgets" in x for x in result["remaining"]))

    def test_receipt_state_and_comparison_rules(self):
        cfg = performance.load_config(self.fx.root)
        bench = cfg["benchmarks"][0]
        head = git(self.fx.root, "rev-parse", "HEAD")
        base = {"argv_digest": performance._argv_digest(bench), "status": "PASS", "head": head,
                "utc": "2026-01-01T00:00:00+00:00"}
        import datetime
        now = datetime.datetime(2026, 1, 2, tzinfo=datetime.timezone.utc).timestamp()
        self.assertEqual(performance.receipt_state(self.fx.root, base, bench, head, 30, now), "VALID")
        self.assertEqual(performance.receipt_state(self.fx.root, base, bench, head, 30, now + 40 * 86400), "STALE")
        self.assertEqual(performance.receipt_state(self.fx.root, {**base, "head": "a" * 40}, bench, head, 30, now), "STALE")
        self.assertEqual(performance.receipt_state(self.fx.root, {**base, "argv_digest": "x"}, bench, head, 30, now), "MISMATCH")
        self.assertEqual(performance.receipt_state(self.fx.root, {**base, "status": "FAIL"}, bench, head, 30, now), "FAILED")
        self.assertEqual(performance.receipt_state(self.fx.root, None, bench, head, 30, now), "MISSING")
        r = {"benchmark": "work", "argv_digest": "d", "environment": {"host_id": "h"}, "execution": "PASS"}
        before = {**r, "receipt": "a", "stats": {"p50_ms": 100.0}}
        after = {**r, "receipt": "b", "stats": {"p50_ms": 120.0}}
        self.assertEqual(performance.compare(before, after, 10)["status"], "FAIL")
        self.assertEqual(performance.compare(before, after, 25)["status"], "PASS")
        self.assertEqual(performance.compare(before, {**after, "environment": {"host_id": "other"}}, 10)["status"], "NOT_COMPARABLE")
        with self.assertRaises(Stop):
            performance.compare(before, after, 101)


class CommandCenterTests(unittest.TestCase):
    def test_section_escapes_and_handles_missing(self):
        self.assertIn("NOT_CONFIGURED", command_center._render_performance_section(None))
        report = {"status": "REVIEW", "head": "a" * 40,
                  "summary": {"total": 31, "applicable": 1, "verified": 0, "pending": 1, "not_measured": 0,
                              "not_applicable": 30, "readiness_percent": 0},
                  "techniques": [{"id": "PERF-01", "name": "<script>x</script>", "status": "PENDING", "implementation": "NONE"}],
                  "roadmap": [{"id": "PERF-01", "name": "<b>n</b>", "status": "PENDING", "impact": "high"}],
                  "budgets": [], "regressions": []}
        html = command_center._render_performance_section(report)
        self.assertNotIn("<script>x", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("NOT_MEASURED", html)


if __name__ == "__main__":
    unittest.main()
