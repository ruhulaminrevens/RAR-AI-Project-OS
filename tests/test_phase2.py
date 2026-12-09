"""Phase 2 tests: real local Git worktrees; remote transport mocked explicitly."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import rar
from rar_os.services import routing, context, coordination, bridge
from rar_os.core.paths import Stop


class Orchestration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.parent = Path(self.tmp.name).resolve()
        self.root = self.parent / "app"
        self.root.mkdir()
        self.git(self.root, "init", "-b", "ai/first")
        self.write("README.md", "fixture")
        self.write("package.json", "{}")
        self.commit(self.root)
        self.assertEqual(self.cli("adopt", "--profile", "node", "--apply")[0], 0)
        self.commit(self.root)

    def git(self, root, *args):
        return subprocess.run(["git", "-C", str(root), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, root):
        self.git(root, "add", ".")
        self.git(root, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                 "commit", "-m", "fixture")

    def write(self, path, value):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(value, encoding="utf-8")
        return p

    def cli(self, *args, root=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rar.main(["--root", str(root or self.root), *args])
        return code, out.getvalue(), err.getvalue()

    def result(self, *args, root=None):
        code, out, err = self.cli(*args, root=root)
        self.assertEqual(code, 0, out + err)
        return json.loads(out)

    def test_route_deterministic_and_catalog(self):
        args = ("route", "--task", "fix UI performance and security", "--profile", "node", "--risk", "critical")
        a = self.result(*args)
        self.assertEqual(a, self.result(*args))
        self.assertTrue({"ui-designer", "security-engineer", "speed-engineer"}.issubset(a["roles"]))
        self.assertTrue({2, 11, 14, 16}.issubset(a["domains"]))
        self.assertEqual(len(a["roles"]), len(set(a["roles"])))
        self.assertEqual(a["execution"], "NOT_RUN")
        self.assertEqual(self.result("route", "--task", "বাংলা কাজ", "--kind", "design",
                                     "--profile", "php")["adapter"]["tier"], "limited")

    def test_ambiguous_profile_blocked(self):
        self.write("composer.json", "{}")
        code, out, err = self.cli("route", "--task", "fix")
        self.assertEqual(code, 2, err)
        self.assertEqual(json.loads(out)["status"], "PROFILE_REVIEW_REQUIRED")
        self.assertEqual(self.result("route", "--task", "fix", "--profile", "php")["profile"], "php")
        self.assertEqual(self.cli("packet", "--task", "fix")[0], 2)

    def test_sensitive_context_projection_and_allowlist(self):
        m = rar.manifest(self.root)
        m["custom_setting"] = "UNRECOGNIZED_PRIVATE_VALUE"
        m["checks"] = [["python", "-c", "print('PRIVATE_COMMAND_VALUE')"]]
        self.write(".rar-ai/project.json", json.dumps(m))
        self.write("src/ok.py", "print('ordinary source')")
        self.write("src/credential.py", "PRIVATE_PATH_VALUE")
        self.write("src/secretish.py", "password = 'fixture-password-value'")
        self.write("src/session.py", "Authorization: Bearer fixturetoken123456")
        self.write("src/config.py", 'config = {"password": "QUOTED_FIXTURE_VALUE"}')
        self.write("src/contact.md", "example.person@example.invalid")
        self.write("src/phone.md", "01712345678")
        self.write("src/customer-data.md", "PRIVATE_CUSTOMER_VALUE")
        self.write("src/personal.json", '{"data":"PRIVATE_JSON_VALUE"}')
        self.commit(self.root)
        self.write("src/untracked.py", "PRIVATE_UNTRACKED_VALUE")
        args = ["context", "--limit", "16000"]
        for p in ("src/ok.py", "src/credential.py", "src/secretish.py", "src/session.py",
                  "src/config.py", "src/contact.md", "src/phone.md", "src/customer-data.md", "src/personal.json",
                  "src/untracked.py", ".rar-ai/project.json"):
            args.extend(("--file", p))
        code, out, err = self.cli(*args)
        self.assertEqual(code, 0, err)
        self.assertIn("ordinary source", out)
        for secret in ("UNRECOGNIZED_PRIVATE_VALUE", "PRIVATE_COMMAND_VALUE", "PRIVATE_PATH_VALUE",
                       "fixture-password-value", "fixturetoken123456", "QUOTED_FIXTURE_VALUE", "example.person@example.invalid",
                       "01712345678", "PRIVATE_CUSTOMER_VALUE", "PRIVATE_JSON_VALUE", "PRIVATE_UNTRACKED_VALUE"):
            self.assertNotIn(secret, out + err)
        packet = json.loads(out)
        self.assertTrue(packet["review_required"])
        self.assertGreater(packet["omitted_counts"]["classification"], 0)
        self.assertEqual(self.cli("context", "--file", "../outside")[0], 2)

    def test_utf8_budget_and_omission(self):
        self.write("src/large.md", "বাংলা" * 5000)
        self.commit(self.root)
        obj = self.result("context", "--file", "src/large.md", "--limit", "1000")
        self.assertLessEqual(len(context.serialized(obj).encode()), 1000)
        self.assertTrue(obj["truncated"])
        self.assertNotIn("src/large.md", [x["path"] for x in obj["files"]])

    def start(self, task, scope, root=None):
        return self.cli("task-start", "--id", task, "--goal", "fix", "--acceptance", "test",
                        "--scope", "reviewed source", "--owner", "owner1", "--scope-path", scope, root=root)

    def test_linked_worktree_conflict_owner_and_release(self):
        other = self.parent / "other"
        third = self.parent / "third"
        self.git(self.root, "worktree", "add", "-b", "ai/other", str(other))
        self.git(self.root, "worktree", "add", "-b", "ai/third", str(third))
        self.assertEqual(self.start("T1", "src")[0], 0)
        self.assertEqual(self.start("T2", "src/nested", other)[0], 2)
        self.assertEqual(self.start("T3", "docs", third)[0], 0)
        self.assertEqual(self.cli("checkpoint", "--summary", "review", "--next", "test")[0], 2)
        self.assertEqual(self.cli("checkpoint", "--owner", "wrong", "--summary", "review", "--next", "test")[0], 2)
        self.assertEqual(self.cli("checkpoint", "--owner", "owner1", "--summary", "cancel",
                                  "--next", "none", "--state", "CANCELLED")[0], 0)
        self.assertEqual(self.start("T2", "src/nested", other)[0], 0)
        self.assertEqual(self.cli("checkpoint", "--owner", "owner1", "--summary", "cancel",
                                  "--next", "none", "--state", "CANCELLED", root=other)[0], 0)
        self.assertEqual(self.cli("checkpoint", "--owner", "owner1", "--summary", "cancel",
                                  "--next", "none", "--state", "CANCELLED", root=third)[0], 0)

    def test_legacy_task_claims_whole_project(self):
        other = self.parent / "legacy-other"
        self.git(self.root, "worktree", "add", "-b", "ai/legacy-other", str(other))
        self.assertEqual(self.cli("task-start", "--id", "LEGACY", "--goal", "fix",
                                  "--acceptance", "test", "--scope", "free text",
                                  "--owner", "owner1")[0], 0)
        self.assertEqual(self.start("T2", "docs", other)[0], 2)
        self.assertEqual(self.cli("checkpoint", "--summary", "cancel", "--next", "none",
                                  "--state", "CANCELLED")[0], 0)
        self.assertEqual(self.start("T2", "docs", other)[0], 0)

    def test_stale_task_base_and_scope(self):
        self.assertEqual(self.start("T1", "../outside")[0], 2)
        self.assertEqual(self.start("T1", "src")[0], 0)
        p, item = rar.active_task(self.root)
        item["base"] = "a" * 40
        p.write_text(json.dumps(item), encoding="utf-8")
        self.assertEqual(self.cli("checkpoint", "--owner", "owner1", "--summary", "review",
                                  "--next", "test")[0], 2)

    def test_remote_match_stale_unavailable_and_local_only(self):
        self.assertEqual(self.start("T1", "src")[0], 0)
        _, item = rar.active_task(self.root)
        self.commit(self.root)
        self.git(self.root, "remote", "add", "origin", "https://github.com/example/fixture.git")
        head = rar.state(self.root)["head"]
        with patch("rar_os.services.coordination.git") as probe:
            self.assertEqual(coordination.remote_status(self.root, item)["remote_status"], "NOT_RUN")
            probe.assert_not_called()
            probe.return_value = head + "\trefs/heads/ai/first"
            self.assertTrue(coordination.remote_status(self.root, item, verify=True)["remote_verified"])
            probe.assert_called_once_with(self.root, "ls-remote", "--exit-code",
                                          "https://github.com/example/fixture.git", "refs/heads/ai/first")
            probe.return_value = "b"*40 + "\trefs/heads/ai/first"
            self.assertEqual(coordination.remote_status(self.root, item, verify=True)["remote_status"], "STALE")
            probe.side_effect = Stop("network unavailable")
            self.assertEqual(coordination.remote_status(self.root, item, verify=True)["remote_status"], "UNAVAILABLE")
        self.write("dirty.txt", "fixture")
        self.assertEqual(coordination.remote_status(self.root, item, verify=True)["remote_status"], "LOCAL_DIRTY")

    def test_manual_provider_packet_review_and_target_digest(self):
        target = self.parent / "packet.json"
        args = ("packet", "--task", "fix UI", "--profile", "node", "--ai", "claude",
                "--out", str(target))
        a = self.result(*args)
        self.assertFalse(target.exists())
        self.assertEqual(a["execution"], "NOT_RUN")
        self.assertEqual(a["packet"]["requested_task"], "fix UI")
        self.assertEqual(a["packet"]["mode"], "MANUAL")
        self.assertEqual(self.cli(*args, "--apply", "--digest", "0"*64)[0], 2)
        self.assertEqual(self.cli(*args, "--apply", "--digest", a["plan_digest"])[0], 0)
        data = target.read_bytes()
        self.assertEqual(json.loads(data)["provider"], "claude")
        self.assertEqual(self.cli(*args, "--apply", "--digest", a["plan_digest"])[0], 2)
        self.assertEqual(target.read_bytes(), data)

    def test_opt_in_quota_hold_and_manual_packet(self):
        self.write(".rar-ai/ai-observations.json", '{"observations":{}}')
        args = ("--task", "fix UI", "--profile", "node",
                "--ai-observations", ".rar-ai/ai-observations.json")
        code, out, err = self.cli("route", *args)
        self.assertEqual(code, 2, err)
        self.assertEqual(json.loads(out)["ai_resources"]["status"], "HOLD")
        packet = self.result("packet", *args)["packet"]
        self.assertEqual(packet["routing"]["ai_resources"]["status"], "HOLD")
        self.assertEqual(packet["execution"], "NOT_RUN")
        self.assertTrue(any("If HOLD" in line for line in packet["instructions"]))

    def test_legacy_active_task_blocks_new_ai_work(self):
        from datetime import datetime, timezone
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        obs = {"observations": {"fixture-pool": {w: {"remaining": 90, "observed_utc": stamp}
                                                 for w in ("short", "weekly")}},
               "models": [{"id": "fixture-model", "pool": "fixture-pool", "tier": "standard", "included": True}]}
        self.write(".rar-ai/ai-observations.json", json.dumps(obs))
        args = ("route", "--task", "fix UI", "--profile", "node", "--ai-observations", ".rar-ai/ai-observations.json")
        self.assertEqual(self.result(*args)["ai_resources"]["recommended"], "fixture-model")
        self.assertEqual(self.cli("task-start", "--id", "LEGACY1", "--goal", "Review",
                                  "--acceptance", "Evidence", "--scope", "Read only", "--owner", "fixture")[0], 0)
        code, out, err = self.cli(*args)
        self.assertEqual(code, 2, err)
        self.assertEqual(json.loads(out)["ai_resources"]["status"], "HOLD")
        self.assertIn("ACTIVE_WORK_CONFLICT", json.loads(out)["ai_resources"]["models"][0]["reasons"])

    def test_opt_in_usage_receipt_preview_and_apply(self):
        from datetime import datetime, timezone
        args = ("task-start", "--id", "USAGE1", "--goal", "Review", "--acceptance", "Evidence",
                "--scope", "Read only", "--owner", "fixture")
        self.assertEqual(self.cli(*args)[0], 0)
        self.commit(self.root)
        head = self.git(self.root, "rev-parse", "HEAD")
        event = {"task_id": "USAGE1", "head": head, "model": "gemini-carbon", "pool": "gemini",
                 "observed_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "input_tokens": 17, "output_tokens": None, "outcome": "PARTIAL"}
        exclude = self.root / ".git" / "info" / "exclude"
        with exclude.open("a", encoding="utf-8") as stream:
            stream.write("\n/.rar-ai/usage-event.json\n")
        self.write(".rar-ai/usage-event.json", json.dumps(event))
        args = ("ai-usage", "--event", ".rar-ai/usage-event.json")
        preview = self.result(*args)
        self.assertEqual(preview["status"], "PREVIEW")
        self.assertEqual(self.result("ai-usage")["summary"]["records"], 0)
        recorded = self.result(*args, "--apply", "--digest", preview["plan_digest"])
        self.assertEqual(recorded["status"], "RECORDED")
        self.assertFalse(recorded["outcome_verified"])
        summary = self.result("ai-usage")["summary"]
        self.assertEqual(summary["records"], 1)
        self.assertEqual(summary["input_tokens"]["known_total"], 17)
        self.assertIsNone(summary["output_tokens"]["known_total"])
        self.assertNotEqual(self.cli(*args)[0], 0)

    def test_packet_sensitive_task_rejected(self):
        self.assertEqual(self.cli("packet", "--task", "password=fixture-secret-value",
                                  "--profile", "node")[0], 2)


if __name__ == "__main__":
    unittest.main()
