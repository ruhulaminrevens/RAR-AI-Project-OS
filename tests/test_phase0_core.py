"""Phase 0 acceptance: trusted synthetic fixtures only."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from datetime import datetime, timezone, timedelta

import rar
from rar_os.core import journal, evidence
from rar_os.core.paths import safe_path, Stop
from rar_os.core.git import state, require_branch
from rar_os.core.runner import run_trusted
from rar_os.core.policy import execute_reviewed
from rar_os.core.contracts import canonical_plan_digest, ContractError


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.git("init", "-b", "ai/test")
        self.git("remote", "add", "origin", "https://github.com/example/fixture.git")
        (self.root / "README.md").write_text("fixture", encoding="utf-8")
        self.commit()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, check=True)

    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-m", "fixture")

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            status = rar.main(["--root", str(self.root), *args])
        return status, out.getvalue()

    def records(self):
        now = datetime.now(timezone.utc)
        fmt = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        p = {"schema": 1, "plan_id": "P301", "repository": "example/fixture",
             "expected_head": state(self.root)["head"], "task_id": "T301",
             "adapter": "python", "adapter_version": "1.0.0", "action": "test",
             "cwd": ".", "argv": [Path(sys.executable).name, "-c", "print(42)"],
             "scope": ["README.md"], "environment": {"id": "fixture", "kind": "local-fixture",
             "network": "deny", "permissions": []}, "timeout_seconds": 10,
             "output_bytes": 4096, "required_approvals": ["local-execution"]}
        a = {"schema": 1, "approval_id": "A301", "plan_digest": canonical_plan_digest(p),
             "repository": p["repository"], "expected_head": p["expected_head"],
             "environment_id": "fixture", "environment_kind": "local-fixture",
             "actor": "test-owner", "source": "host", "issued_utc": fmt(now-timedelta(seconds=5)),
             "expires_utc": fmt(now+timedelta(minutes=1)), "permitted_action": "test",
             "scope": p["scope"], "grants": p["required_approvals"]}
        return p, a

    def execute(self, p, a, **kw):
        # Synthetic host callbacks for unit tests. Not real sandbox certification.
        opts = {"authorize": lambda *args: True, "isolation_verified": lambda _: True,
                "environment_id": "fixture", "executable": sys.executable}
        opts.update(kw)
        return execute_reviewed(self.root, p, a, **opts)

    def test_paths_and_wrong_root(self):
        for rel in ("../x", ".GIT/config", "a/../b", "C:/x", "NUL.txt", "a//b"):
            with self.subTest(rel=rel), self.assertRaises(Stop):
                safe_path(self.root, rel)
        sub = self.root / "sub"
        sub.mkdir()
        with self.assertRaises(Stop):
            state(sub)

    def test_symlink_or_reparse(self):
        with tempfile.TemporaryDirectory() as ext:
            target = self.root / "link"
            try:
                target.symlink_to(ext, target_is_directory=True)
            except OSError:
                if os.name != "nt":
                    self.skipTest("symlink unavailable")
                p = subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(target), ext],
                                   capture_output=True)
                if p.returncode:
                    self.skipTest("junction unavailable")
            try:
                with self.assertRaises(Stop):
                    safe_path(self.root, "link/secret.txt")
            finally:
                if target.is_symlink():
                    target.unlink()
                elif target.exists():
                    target.rmdir()

    def test_git_autocrlf_configuration_preserved(self):
        # Explicit fixture global config, not the user's real config.
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            (home / ".gitconfig").write_text("[core]\n autocrlf = true\n", encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home),
                                        "XDG_CONFIG_HOME": str(home)}):
                self.assertEqual(rar.git(self.root, "config", "--get", "core.autocrlf"), "true")

    def test_wrong_branch_and_stale_head(self):
        p, a = self.records()
        self.git("checkout", "-b", "main")
        with self.assertRaises(Stop):
            self.execute(p, a)
        self.git("checkout", "ai/test")
        (self.root / "README.md").write_text("new", encoding="utf-8")
        self.commit()
        with self.assertRaises(ContractError):
            self.execute(p, a)

    def test_host_approval_and_isolation_required(self):
        p, a = self.records()
        with patch("rar_os.core.policy.run_trusted") as run:
            for change in ({"authorize": lambda *args: False},
                           {"isolation_verified": lambda _: False}, {"environment_id": "wrong"}):
                with self.subTest(change=change), self.assertRaises((Stop, ContractError)):
                    self.execute(p, a, **change)
            run.assert_not_called()
        result = self.execute(p, a)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["plan_digest"], a["plan_digest"])
        self.assertEqual(result["observed_head"], p["expected_head"])
        self.assertNotIn("output", result)
        self.assertTrue(result["tree_clean"])

    def test_bound_result_failure_without_raw_output(self):
        from rar_os.core.runner import Outcome
        p, a = self.records()
        with patch("rar_os.core.policy.run_trusted",
                   return_value=Outcome("FAIL", 0, "output budget exceeded", b"PRIVATE_FIXTURE", 15)):
            result = self.execute(p, a)
        self.assertEqual(result["status"], "FAIL")
        self.assertIsNone(result["exit_code"])
        self.assertNotIn("PRIVATE_FIXTURE", json.dumps(result))
        self.assertIn("output budget exceeded", result["limitations"])

    def test_journal_stale_and_interrupted(self):
        a = self.root / "README.md"
        old = journal.current(self.root, "README.md")
        with self.assertRaises(Stop):
            journal.apply(self.root, "sync", [("README.md", "0"*64, b"new")], [], rar.atomic)
        self.assertFalse((self.root / journal.MARKER).exists())
        writes = [("README.md", old, b"new"), ("new.txt", None, b"fresh")]
        def fail_second(path, data, **kw):
            if path.name == "new.txt":
                raise OSError("synthetic interruption")
            rar.atomic(path, data, **kw)
        with self.assertRaises(OSError):
            journal.apply(self.root, "sync", writes, [], fail_second)
        report = journal.inspect(self.root)
        self.assertEqual([x["status"] for x in report["entries"]], ["AFTER", "BEFORE"])
        with self.assertRaises(Stop):
            journal.acknowledge(self.root, report["digest"])
        with self.assertRaises(Stop):
            journal.apply(self.root, "sync", writes, [], rar.atomic)
        self.assertEqual(a.read_bytes(), b"new")
        (self.root / "new.txt").write_bytes(b"fresh")
        journal.acknowledge(self.root, report["digest"])
        self.assertEqual(journal.inspect(self.root)["status"], "CLEAR")

    def test_legacy_sync_preview_and_schema(self):
        self.assertEqual(self.cli("adopt", "--profile", "generic", "--apply")[0], 0)
        self.commit()
        lock = self.root / ".rar-ai/template-lock.json"
        self.assertEqual(json.loads(lock.read_text(encoding="utf-8"))["schema"], 1)
        self.assertEqual(self.cli("sync", "--preview")[0], 0)
        self.assertFalse((self.root / journal.MARKER).exists())
        self.assertFalse(state(self.root)["dirty"])

    def test_validation_invalidates_and_hides_output(self):
        self.assertEqual(self.cli("adopt", "--profile", "generic", "--apply")[0], 0)
        path = self.root / ".rar-ai/project.json"
        m = json.loads(path.read_text(encoding="utf-8"))
        m["checks"] = [["python", "-c", "print('RAW_FIXTURE_' + 'MARKER')"]]
        path.write_text(json.dumps(m), encoding="utf-8")
        self.commit()
        status, output = self.cli("validate", "--custom", "--run")
        self.assertEqual(status, 0)
        self.assertNotIn("RAW_FIXTURE_MARKER", output)
        self.assertEqual(self.cli("release")[0], 0)
        self.assertNotIn("RAW_FIXTURE_MARKER", json.dumps(rar.local_evidence(self.root)))
        self.assertEqual(self.cli("validate", "--run")[0], 2)
        self.assertEqual(self.cli("release")[0], 2)

    def test_missing_tool_never_passes(self):
        self.assertEqual(self.cli("adopt", "--profile", "generic", "--apply")[0], 0)
        path = self.root / ".rar-ai/project.json"
        m = json.loads(path.read_text(encoding="utf-8"))
        m["checks"] = [["rar-nonexistent-fixture-tool"]]
        path.write_text(json.dumps(m), encoding="utf-8")
        self.commit()
        self.assertEqual(self.cli("validate", "--custom", "--run")[0], 1)
        self.assertEqual(self.cli("release")[0], 2)


class RunnerTests(unittest.TestCase):
    def run_code(self, code, timeout=10, budget=4096):
        with tempfile.TemporaryDirectory() as d:
            return run_trusted([sys.executable, "-c", code], Path(d), timeout, budget)

    def test_environment_allowlist(self):
        with patch.dict(os.environ, {"RAR_PRIVATE_FIXTURE_TOKEN": "DO_NOT_INHERIT"}):
            r = self.run_code("import os; print(os.getenv('RAR_PRIVATE_FIXTURE_TOKEN','ABSENT'))")
        self.assertEqual(r.status, "PASS", r.reason)
        self.assertIn(b"ABSENT", r.output)
        self.assertNotIn(b"DO_NOT_INHERIT", r.output)

    def test_output_budget(self):
        # Explicit cwd teardown is part of the regression: Windows must not
        # retain a long-lived process lock after an output-budget stop.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            work = root / "work"
            work.mkdir()
            r = run_trusted([sys.executable, "-c",
                             "import sys; sys.stdout.write('x'*1000000); sys.stdout.flush()"],
                            work, 10, 4096)
            self.assertEqual(r.status, "FAIL", r.reason)
            self.assertEqual(r.reason, "output budget exceeded")
            self.assertLessEqual(r.captured_bytes, 4096)
            # The kernel/AV can defer releasing a terminated process's cwd
            # briefly; verify the directory becomes removable within a bound.
            deadline = time.monotonic() + 2
            while True:
                try:
                    work.rmdir()
                    break
                except PermissionError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.025)

    def test_descendant_cleanup_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            child = "import time; from pathlib import Path; time.sleep(3); Path('escaped').write_text('bad')"
            parent = "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c'," + repr(child) + "]); print('started',flush=True); time.sleep(10)"
            r = run_trusted([sys.executable, "-c", parent], Path(d), 1, 4096)
            self.assertEqual(r.status, "FAIL")
            self.assertEqual(r.reason, "execution timed out")
            self.assertIn(b"started", r.output)
            time.sleep(3.2)
            self.assertFalse((Path(d)/"escaped").exists())

    @unittest.skipUnless(os.name == "nt", "Windows batch compatibility fixture")
    def test_fixed_flutter_batch_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "flutter.bat"
            p.write_bytes(b"@echo off\r\necho synthetic-flutter\r\nexit /b 0\r\n")
            result = run_trusted([str(p), "analyze"], Path(d), 10, 4096)
            self.assertEqual(result.status, "PASS", result.reason)
            self.assertIn(b"synthetic-flutter", result.output)
            self.assertEqual(run_trusted([str(p), "other"], Path(d), 10, 4096).status, "BLOCKED")
            q = Path(d) / "other.cmd"
            q.write_bytes(b"@echo off\r\n")
            self.assertEqual(run_trusted([str(q)], Path(d), 10, 4096).status, "BLOCKED")

    def test_required_gate(self):
        req = [["python", "-m", "unittest"]]
        s = {"head": "a", "branch": "ai/test", "dirty": False}
        e = {"head": "a", "branch": "ai/test", "clean": True, "passed": True,
             "checks": [{"command": req[0], "status": "PASS", "exit": 0}]}
        self.assertTrue(evidence.current(e, s, req))
        self.assertFalse(evidence.current(e, dict(s, head="b"), req))
        self.assertFalse(evidence.current(e, s, req + [["other"]]))
        for status in ("NOT RUN", "NOT_RUN", "SKIPPED", "BLOCKED", "FAIL"):
            self.assertFalse(evidence.current(dict(e, checks=[dict(e["checks"][0], status=status)]), s, req))


if __name__ == "__main__":
    unittest.main()
