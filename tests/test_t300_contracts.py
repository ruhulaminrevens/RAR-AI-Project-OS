import argparse
import copy
import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

import rar
from rar_os.core.contracts import (ContractError, validate, canonical_plan_digest,
                                   check_approval_binding, check_result_binding)

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 4, 6, tzinfo=timezone.utc)


def fixture():
    plan = {"schema": 1, "plan_id": "P300", "repository": "example/fixture",
            "expected_head": "a"*40, "task_id": "T300", "adapter": "python",
            "adapter_version": "1.0.0", "action": "test", "cwd": ".",
            "argv": ["python", "-m", "unittest"], "scope": ["tests"],
            "environment": {"id": "local", "kind": "local-fixture",
                            "network": "deny", "permissions": []},
            "timeout_seconds": 120, "output_bytes": 65536,
            "required_approvals": ["local-execution"]}
    approval = {"schema": 1, "approval_id": "A300", "plan_digest": canonical_plan_digest(plan),
                "repository": plan["repository"], "expected_head": plan["expected_head"],
                "environment_id": "local", "environment_kind": "local-fixture",
                "actor": "fixture-owner", "source": "owner", "issued_utc": "2026-12-04T05:00:00Z",
                "expires_utc": "2026-12-04T07:00:00Z", "permitted_action": "test",
                "scope": ["tests"], "grants": ["local-execution"]}
    result = {"schema": 1, "plan_id": "P300", "plan_digest": approval["plan_digest"],
              "repository": plan["repository"], "observed_head": plan["expected_head"],
              "environment_id": "local", "started_utc": "2026-12-04T06:00:00Z",
              "ended_utc": "2026-12-04T06:00:01Z", "tool_versions": [],
              "status": "PASS", "exit_code": 0, "tree_clean": True,
              "evidence": [], "limitations": []}
    return plan, approval, result


class Contracts(unittest.TestCase):
    def bind(self, plan, approval, **changes):
        observed = {"repository": "example/fixture", "head": "a"*40,
                    "environment_id": "local", "environment_kind": "local-fixture", "now": NOW}
        observed.update(changes)
        return check_approval_binding(plan, approval, **observed)

    def test_valid_records_match_data_not_authority(self):
        p, a, r = fixture()
        for kind, value in (("plan", p), ("approval", a), ("result", r)):
            self.assertIsNone(validate(kind, value))
        self.assertIsNone(self.bind(p, a))
        self.assertIsNone(check_result_binding(p, r))

    def test_digest_stable_order_and_changed_plan(self):
        p, a, _ = fixture()
        self.assertEqual(canonical_plan_digest(dict(reversed(list(p.items())))), a["plan_digest"])
        p["argv"].append("-v")
        self.assertNotEqual(canonical_plan_digest(p), a["plan_digest"])
        with self.assertRaises(ContractError):
            self.bind(p, a)

    def test_strict_schema_and_no_value_leak(self):
        p, _, _ = fixture()
        for key, value in (("unexpected", "SENSITIVE_FIXTURE_MARKER"),
                           ("schema", True), ("schema", 2), ("timeout_seconds", 901),
                           ("output_bytes", 0), ("argv", []), ("argv", ["x\nz"])):
            with self.subTest(key=key, value_type=type(value)):
                bad = dict(p, **{key: value})
                with self.assertRaises(ContractError) as err:
                    validate("plan", bad)
                self.assertNotIn("SENSITIVE_FIXTURE_MARKER", str(err.exception))
        del p["scope"]
        with self.assertRaises(ContractError):
            validate("plan", p)

    def test_unsafe_paths(self):
        p, _, _ = fixture()
        for path in ("../outside", "/tmp", "C:/root", "a/../b", "a/.git/config",
                     "a/.GIT/config", "a//b", "a\\b", "NUL.txt", "a/COM1", "a."):
            with self.subTest(path=path), self.assertRaises(ContractError):
                validate("plan", dict(p, cwd=path))

    def test_wrong_observed_head_repo_target(self):
        p, a, _ = fixture()
        for change in ({"head": "b"*40}, {"repository": "other/fixture"},
                       {"environment_id": "other"}, {"environment_kind": "production"}):
            with self.subTest(change=change), self.assertRaises(ContractError):
                self.bind(p, a, **change)

    def test_wrong_approval_binding(self):
        p, a, _ = fixture()
        for change in ({"scope": ["."]}, {"grants": ["local-execution", "production"]},
                       {"permitted_action": "deploy"}, {"plan_digest": "0"*64},
                       {"environment_kind": "production"}, {"expected_head": "b"*40}):
            with self.subTest(change=change), self.assertRaises(ContractError):
                self.bind(p, dict(a, **change))

    def test_expired_future_invalid_approval(self):
        p, a, _ = fixture()
        for change in ({"expires_utc": "2026-12-04T06:00:00Z"},
                       {"issued_utc": "2026-12-04T06:01:00Z"},
                       {"expires_utc": "2026-12-06T06:00:00Z"},
                       {"issued_utc": "2026-02-30T05:00:00Z"}):
            with self.subTest(change=change), self.assertRaises(ContractError):
                self.bind(p, dict(a, **change))
        with self.assertRaises(ContractError):
            self.bind(p, a, now=NOW.replace(tzinfo=None))

    def test_approval_lifetime_calendar_boundary(self):
        _, a, _ = fixture()
        a["issued_utc"] = "9999-12-31T23:00:00Z"
        a["expires_utc"] = "9999-12-31T23:59:59Z"
        self.assertIsNone(validate("approval", a))
        a["expires_utc"] = a["issued_utc"]
        with self.assertRaises(ContractError):
            validate("approval", a)

    def test_minimum_production_grants_and_target(self):
        p, _, _ = fixture()
        p["action"] = "deploy"
        with self.assertRaises(ContractError):
            validate("plan", p)
        p["environment"]["kind"] = "production"
        with self.assertRaises(ContractError):
            validate("plan", p)
        p["required_approvals"] = ["local-execution", "external-write", "production", "release"]
        self.assertIsNone(validate("plan", p))  # shape only, no permission
        p["action"] = "test"
        with self.assertRaises(ContractError):
            validate("plan", p)

    def test_migration_and_install_require_distinct_grants(self):
        p, _, _ = fixture()
        for action in ("migrate", "recover", "install", "publish"):
            with self.subTest(action=action), self.assertRaises(ContractError):
                validate("plan", dict(p, action=action))

    def test_nonpass_and_stale_evidence(self):
        p, _, r = fixture()
        for change in ({"status": "PASS", "exit_code": 1},
                       {"status": "SKIPPED", "exit_code": 0},
                       {"status": "NOT_RUN", "exit_code": None},
                       {"ended_utc": "2026-12-04T05:00:00Z"},
                       {"observed_head": "b"*40}, {"environment_id": "other"}):
            with self.subTest(change=change), self.assertRaises(ContractError):
                check_result_binding(p, dict(r, **change))
        self.assertIsNone(check_result_binding(p, dict(r, status="NOT_RUN",
                            exit_code=None, limitations=["tool unavailable"])))


class CLICompatibility(unittest.TestCase):
    def test_v24_cli_surface(self):
        snap = json.loads((ROOT / "tests/fixtures/t300_cli_v24.json").read_text(encoding="utf-8"))
        parser = rar.build_parser()
        sub = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
        self.assertTrue(set(snap["commands"]).issubset(sub.choices))
        flags = {o for a in parser._actions for o in a.option_strings}
        self.assertTrue(set(snap["global_flags"]).issubset(flags))
        for name, expected in snap["options"].items():
            actual = {o for a in sub.choices[name]._actions for o in a.option_strings}
            self.assertTrue(set(expected).issubset(actual), name)
        self.assertTrue(set(snap["profiles"]).issubset(rar.PROFILES))
        self.assertEqual(len(rar.skills_catalog()), snap["roles"])
        _, domains = rar.framework_index()
        self.assertEqual(len(domains), snap["domains"])

    def test_help_and_version(self):
        for arg, expected in (("--version", "RAR AI Project OS " + rar.VERSION),
                              ("--help", "COMMAND")):
            buf = io.StringIO()
            with redirect_stdout(buf), self.assertRaises(SystemExit) as exc:
                rar.main([arg])
            self.assertEqual(exc.exception.code, 0)
            self.assertIn(expected, buf.getvalue())


if __name__ == "__main__":
    unittest.main()
