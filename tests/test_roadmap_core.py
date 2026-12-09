"""Comprehensive unit and adversarial tests for Phase 3 Roadmap Core Engine."""
import contextlib
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import rar
from rar_os.core.paths import Stop
from rar_os.services import dependencies, github_sync, lifecycle, progress, roadmap

NOW = datetime(2026, 12, 6, 12, 0, 0, tzinfo=timezone.utc)
HEAD = "a" * 40


def sample_roadmap():
    return {
        "schema": 1,
        "project": {
            "id": "demo-app",
            "name": "Demo Engineering App",
            "repository": "example/demo-app",
            "default_branch": "main",
            "risk_tier": "high",
        },
        "revision": 1,
        "milestones": [
            {"id": "M1", "title": "Foundation", "order": 1, "description": "Core baseline"},
            {"id": "M2", "title": "UI & Release", "order": 2, "description": "Dashboard & acceptance"},
        ],
        "sprints": [
            {"id": "S1", "title": "Sprint 1", "milestone_id": "M1", "goal": "Core", "order": 1, "status": "ACTIVE"},
            {"id": "S2", "title": "Sprint 2", "milestone_id": "M2", "goal": "UI", "order": 2, "status": "PLANNED"},
        ],
        "nodes": [
            {
                "id": "RME-01",
                "title": "Schema & Roadmap Store",
                "domain": 4,
                "milestone_id": "M1",
                "sprint_id": "S1",
                "task_ref": "T101",
                "dependencies": [],
                "acceptance_ids": ["ACC-01"],
                "weight": 20,
                "estimate_hours": 4,
                "required_gates": ["validation", "security"],
                "scope_paths": ["rar_os/services/roadmap.py"],
                "exclusions": [],
                "owner": "engineer-a",
            },
            {
                "id": "RME-02",
                "title": "DAG Engine",
                "domain": 3,
                "milestone_id": "M1",
                "sprint_id": "S1",
                "task_ref": "T102",
                "dependencies": ["RME-01"],
                "acceptance_ids": ["ACC-02"],
                "weight": 30,
                "estimate_hours": 6,
                "required_gates": ["validation"],
                "scope_paths": ["rar_os/services/dependencies.py"],
                "exclusions": [],
                "owner": "engineer-b",
            },
            {
                "id": "RME-03",
                "title": "Command Center UI",
                "domain": 2,
                "milestone_id": "M2",
                "sprint_id": "S2",
                "task_ref": "T103",
                "dependencies": ["RME-02"],
                "acceptance_ids": ["ACC-03"],
                "weight": 50,
                "estimate_hours": 8,
                "required_gates": ["validation", "browser_qa"],
                "scope_paths": ["rar_os/services/command_center.py"],
                "exclusions": [],
                "owner": "engineer-a",
            },
        ],
        "required_gates": ["validation", "security", "independent_review"],
        "exclusions": ["No automatic production deploy"],
        "revision_history": [
            {
                "revision": 1,
                "changed_utc": "2026-12-06T00:00:00Z",
                "summary": "Initial roadmap",
                "denominator_weight_before": 0,
                "denominator_weight_after": 100,
            }
        ],
    }


def init_git_repo(path):
    subprocess.run(["git", "init", "-b", "main"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=path, check=True, capture_output=True)
    (path / "README.md").write_text("# Demo\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "switch", "-c", "ai/roadmap-test"], cwd=path, check=True, capture_output=True)


class RoadmapSchemaAndDAGTests(unittest.TestCase):
    def test_valid_roadmap_and_deterministic_toposort(self):
        rm = sample_roadmap()
        summary = roadmap.validate_roadmap(rm)
        self.assertTrue(summary["valid"])
        self.assertEqual(summary["order"], ["RME-01", "RME-02", "RME-03"])
        self.assertEqual(summary["eligible_planned_weight"], 100)
        cp = dependencies.critical_path(rm)
        self.assertTrue(cp["available"])
        self.assertEqual(cp["path"], ["RME-01", "RME-02", "RME-03"])
        self.assertEqual(cp["total_estimate_hours"], 18.0)

    def test_critical_path_unavailable_when_estimates_missing(self):
        rm = sample_roadmap()
        rm["nodes"][1]["estimate_hours"] = None
        cp = dependencies.critical_path(rm)
        self.assertFalse(cp["available"])
        self.assertEqual(cp["missing_estimates"], ["RME-02"])
        self.assertIsNone(cp["total_estimate_hours"])

    def test_cycle_self_loop_dangling_and_duplicate_edges_rejected(self):
        # Cycle
        rm = sample_roadmap()
        rm["nodes"][0]["dependencies"] = ["RME-03"]
        with self.assertRaises(dependencies.DependencyError) as exc:
            roadmap.validate_roadmap(rm)
        self.assertIn("cycle", str(exc.exception).lower())

        # Self loop
        rm2 = sample_roadmap()
        rm2["nodes"][0]["dependencies"] = ["RME-01"]
        with self.assertRaises(dependencies.DependencyError):
            dependencies.validate_graph(rm2)

        # Dangling
        rm3 = sample_roadmap()
        rm3["nodes"][0]["dependencies"] = ["RME-99"]
        with self.assertRaises(dependencies.DependencyError):
            dependencies.validate_graph(rm3)

        # Duplicate edge
        rm4 = sample_roadmap()
        rm4["nodes"][1]["dependencies"] = ["RME-01", "RME-01"]
        with self.assertRaises(dependencies.DependencyError):
            dependencies.validate_graph(rm4)

    def test_adversarial_schema_rejects_secrets_urls_commands_and_bad_paths(self):
        rm = sample_roadmap()
        rm["nodes"][0]["title"] = "Use ghp_1234567890abcdef123456 token"
        with self.assertRaises(ValueError):
            roadmap.validate_roadmap(rm)

        rm2 = sample_roadmap()
        rm2["nodes"][0]["title"] = "Visit https://evil.example/script"
        with self.assertRaises(ValueError):
            roadmap.validate_roadmap(rm2)

        rm3 = sample_roadmap()
        rm3["nodes"][0]["command"] = "rm -rf /"
        with self.assertRaises(ValueError):
            roadmap.validate_roadmap(rm3)

        rm4 = sample_roadmap()
        rm4["nodes"][0]["scope_paths"] = ["../outside.py"]
        with self.assertRaises(ValueError):
            roadmap.validate_roadmap(rm4)

    def test_ready_frontier_and_scope_overlap_detection(self):
        rm = sample_roadmap()
        rm["nodes"][1]["dependencies"] = []
        rm["nodes"][1]["scope_paths"] = ["rar_os/services/roadmap.py"]
        frontier = dependencies.ready_frontier(rm, {"RME-01": "NOT_STARTED", "RME-02": "NOT_STARTED", "RME-03": "NOT_STARTED"})
        self.assertEqual(frontier["ready_nodes"], ["RME-01", "RME-02"])
        self.assertEqual(len(frontier["scope_overlaps"]), 1)
        self.assertEqual(frontier["scope_overlaps"][0]["shared_paths"], ["rar_os/services/roadmap.py"])


class ProgressProjectionTests(unittest.TestCase):
    def test_honest_evidence_projection_and_blocker_propagation(self):
        rm = sample_roadmap()
        tasks = {
            "T101": {"id": "T101", "state": "DONE"},
            "T102": {"id": "T102", "state": "ACTIVE"},
            "T103": {"id": "T103", "state": "NOT_STARTED"},
        }
        evidence = [
            {"check_id": "validation", "repository": "example/demo-app", "head": HEAD, "observed_utc": "2026-12-06T11:30:00Z", "status": "PASS"},
            {"check_id": "security", "repository": "example/demo-app", "head": HEAD, "observed_utc": "2026-12-06T11:35:00Z", "status": "PASS"},
        ]
        proj = progress.project_progress(None, rm, observed_head=HEAD, evidence_records=evidence, task_records=tasks, now=NOW)
        statuses = {n["id"]: n["status"] for n in proj["nodes"]}
        self.assertEqual(statuses["RME-01"], "VERIFIED_DONE")
        self.assertEqual(statuses["RME-02"], "ACTIVE")
        self.assertEqual(statuses["RME-03"], "NOT_STARTED")
        self.assertEqual(proj["weights"]["verified_weight"], 20)
        self.assertEqual(proj["weights"]["verified_completion_percent"], 20.0)
        self.assertFalse(proj["release_gates"]["all_mandatory_gates_pass"])
        self.assertFalse(proj["release_gates"]["release_authorized"])

        # Stale evidence (wrong HEAD) must NEVER verify RME-01
        stale_ev = [dict(e, head="b" * 40) for e in evidence]
        proj_stale = progress.project_progress(None, rm, observed_head=HEAD, evidence_records=stale_ev, task_records=tasks, now=NOW)
        self.assertEqual(proj_stale["nodes"][0]["status"], "STALE")
        self.assertEqual(proj_stale["weights"]["verified_weight"], 0)
        self.assertEqual(proj_stale["weights"]["verified_completion_percent"], 0.0)

        # Skipped check must NEVER verify RME-01
        skip_ev = [evidence[0], dict(evidence[1], status="SKIPPED")]
        proj_skip = progress.project_progress(None, rm, observed_head=HEAD, evidence_records=skip_ev, task_records=tasks, now=NOW)
        self.assertEqual(proj_skip["nodes"][0]["status"], "REVIEW")
        self.assertEqual(proj_skip["weights"]["verified_weight"], 0)

        # Failed upstream blocks downstream transitively
        fail_ev = [dict(evidence[0], status="FAIL"), evidence[1]]
        proj_fail = progress.project_progress(None, rm, observed_head=HEAD, evidence_records=fail_ev, task_records=tasks, now=NOW)
        fail_statuses = {n["id"]: n["status"] for n in proj_fail["nodes"]}
        self.assertEqual(fail_statuses["RME-01"], "BLOCKED")
        self.assertEqual(fail_statuses["RME-02"], "BLOCKED")
        self.assertEqual(fail_statuses["RME-03"], "BLOCKED")
        self.assertGreaterEqual(len(proj_fail["views"]["blockers"]), 3)

    def test_zero_eligible_weight_does_not_fabricate_percentage(self):
        rm = sample_roadmap()
        for n in rm["nodes"]:
            n["not_applicable_rationale"] = "Out of scope for test fixture"
        proj = progress.project_progress(None, rm, observed_head=HEAD, evidence_records=[], task_records={}, now=NOW)
        self.assertIsNone(proj["weights"]["verified_completion_percent"])
        self.assertEqual(proj["weights"]["not_applicable_weight"], 100)


class GitHubSyncAndLifecycleTests(unittest.TestCase):
    def test_github_allowlist_offline_default_and_partial_restriction(self):
        with self.assertRaises(ValueError):
            github_sync.fetch_evidence("owner/other", allowed_repos=["owner/allowed"])

        offline = github_sync.fetch_evidence("owner/allowed", allowed_repos=["owner/allowed"], expected_head=HEAD, live=False)
        self.assertEqual(offline["status"], "OFFLINE_FALLBACK")

        def mock_transport(endpoint):
            if endpoint == "repos/owner/allowed":
                return {"ok": True, "status": "OK", "data": {"default_branch": "main", "private": True}}
            if endpoint == "repos/owner/allowed/branches/main":
                return {"ok": True, "status": "OK", "data": {"commit": {"sha": HEAD}}}
            if endpoint.startswith("repos/owner/allowed/issues"):
                return {"ok": True, "status": "OK", "data": [{"number": 19, "title": "Queue", "state": "open", "labels": []}]}
            if endpoint.startswith("repos/owner/allowed/pulls"):
                return {"ok": True, "status": "OK", "data": [{"number": 20, "title": "Design", "state": "open", "draft": True, "head": {"ref": "ai/d", "sha": HEAD}, "base": {"ref": "main"}}]}
            if endpoint.startswith("repos/owner/allowed/actions/runs"):
                return {"ok": False, "status": "RESTRICTED", "error": "HTTP 403 Resource not accessible by integration with ghp_secret1234567890"}
            return {"ok": False, "status": "UNAVAILABLE", "error": "not found"}

        live = github_sync.fetch_evidence(
            "owner/allowed", allowed_repos=["owner/allowed"], expected_head=HEAD, live=True, transport=mock_transport
        )
        self.assertEqual(live["status"], "PARTIAL")
        self.assertTrue(live["head_matches"])
        self.assertEqual(live["checks_status"], "RESTRICTED")
        self.assertEqual(len(live["issues"]), 1)
        self.assertEqual(len(live["pull_requests"]), 1)
        self.assertNotIn("ghp_secret1234567890", json.dumps(live))

    def test_preview_digest_survives_clock_change_before_apply(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp).resolve() / "proj"
            proj.mkdir()
            init_git_repo(proj)
            with patch.object(roadmap, "_now_utc", return_value="2026-01-01T00:00:00Z"):
                candidate = roadmap.build_default_roadmap(proj, repository="owner/proj")
                preview = roadmap.plan_write(proj, candidate, operation="roadmap-init")[0]
            with patch.object(roadmap, "_now_utc", return_value="2026-01-01T00:00:07Z"):
                candidate = roadmap.build_default_roadmap(proj, repository="owner/proj")
                applied = roadmap.apply_write(
                    proj, candidate, expected_digest=preview["plan_digest"],
                    writer=lambda target, data, create: target.write_bytes(data),
                    operation="roadmap-init")
            self.assertEqual(applied["status"], "APPLIED")

    def test_cli_roadmap_preview_apply_and_multi_project_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            proj_a = base / "proj-a"
            proj_a.mkdir()
            init_git_repo(proj_a)

            # Preview init
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = rar.main(["--root", str(proj_a), "roadmap", "init", "--repository", "owner/proj-a"])
            self.assertEqual(rc, 0)
            preview = json.loads(buf.getvalue())
            self.assertEqual(preview["status"], "PREVIEW")
            self.assertFalse((proj_a / ".rar-ai/roadmap.json").exists())

            # Wrong digest blocked
            with contextlib.redirect_stderr(io.StringIO()):
                rc_bad = rar.main(["--root", str(proj_a), "roadmap", "init", "--repository", "owner/proj-a", "--apply", "--digest", "wrong"])
            self.assertEqual(rc_bad, 2)

            # Exact digest apply succeeds
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                rc2 = rar.main(["--root", str(proj_a), "roadmap", "init", "--repository", "owner/proj-a", "--apply", "--digest", preview["plan_digest"]])
            self.assertEqual(rc2, 0)
            applied = json.loads(buf2.getvalue())
            self.assertEqual(applied["status"], "APPLIED")
            self.assertTrue((proj_a / ".rar-ai/roadmap.json").is_file())

            # Validate, show, views, progress via CLI
            for cmd in (["roadmap", "validate"], ["roadmap", "show"], ["roadmap", "views"], ["progress"]):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(rar.main(["--root", str(proj_a), *cmd]), 0, cmd)
                self.assertTrue(json.loads(out.getvalue()))

            # Multi-project lifecycle with one healthy + one missing project keeps partial failure visible
            missing = base / "missing-proj"
            non_git = base / "non-git-proj"
            non_git.mkdir()
            rep = lifecycle.portfolio_lifecycle([proj_a, missing, non_git], rar.KIT)
            self.assertEqual(rep["project_count"], 3)
            self.assertEqual(rep["available_count"], 1)
            self.assertEqual(rep["degraded_or_unavailable_count"], 2)
            self.assertFalse(rep["release_authorized"])

    def test_github_pagination_truncation_stale_and_anti_false_pass(self):
        # 1. Truncated workflow runs NEVER produce PASS
        def trunc_transport(ep):
            if ep == "repos/o/r":
                return {"ok": True, "status": "OK", "data": {"default_branch": "main", "private": True}}
            if ep == "repos/o/r/branches/main":
                return {"ok": True, "status": "OK", "data": {"commit": {"sha": HEAD}}}
            if ep.startswith("repos/o/r/issues"):
                return {"ok": True, "status": "OK", "data": [{"number": 1, "title": "A", "state": "open", "labels": []}] if "page=1" in ep else []}
            if ep.startswith("repos/o/r/pulls"):
                return {"ok": True, "status": "OK", "data": []}
            if ep.startswith("repos/o/r/actions/runs"):
                return {
                    "ok": True,
                    "status": "OK",
                    "data": {
                        "total_count": 50,
                        "workflow_runs": [{"id": 1, "name": "Validate", "head_sha": HEAD, "status": "completed", "conclusion": "success", "run_attempt": 1}],
                    },
                }
            return {"ok": False, "status": "UNAVAILABLE", "error": "not found"}

        res_trunc = github_sync.fetch_evidence(
            "o/r", allowed_repos=["o/r"], expected_head=HEAD, live=True, limit=1, max_pages=1,
            required_workflows=["Validate"], transport=trunc_transport,
        )
        self.assertTrue(res_trunc["pagination"]["runs_truncated"])
        self.assertEqual(res_trunc["checks_status"], "INCOMPLETE")
        self.assertEqual(res_trunc["status"], "PARTIAL")

        # 2. Stale remote HEAD vs expected_head NEVER produces PASS
        st_stale, _ = github_sync.evaluate_workflow_checks(
            [{"id": 1, "name": "Validate", "head_sha": HEAD, "status": "completed", "conclusion": "success"}],
            expected_head=HEAD, remote_head="b" * 40, runs_truncated=False, required_workflows=["Validate"],
        )
        self.assertEqual(st_stale, "STALE")

        # 3. Skipped/neutral conclusion NEVER produces PASS
        st_skip, _ = github_sync.evaluate_workflow_checks(
            [{"id": 1, "name": "Validate", "head_sha": HEAD, "status": "completed", "conclusion": "skipped"}],
            expected_head=HEAD, remote_head=HEAD, runs_truncated=False, required_workflows=["Validate"],
        )
        self.assertEqual(st_skip, "INCOMPLETE")

        # 4. Missing required workflow -> INCOMPLETE
        st_miss, _ = github_sync.evaluate_workflow_checks(
            [{"id": 1, "name": "Validate", "head_sha": HEAD, "status": "completed", "conclusion": "success"}],
            expected_head=HEAD, remote_head=HEAD, runs_truncated=False, required_workflows=["Validate", "Security"],
        )
        self.assertEqual(st_miss, "INCOMPLETE")

        # 5. Unspecified required_workflows -> REVIEW (never false full PASS)
        st_unspec, _ = github_sync.evaluate_workflow_checks(
            [{"id": 1, "name": "Validate", "head_sha": HEAD, "status": "completed", "conclusion": "success"}],
            expected_head=HEAD, remote_head=HEAD, runs_truncated=False, required_workflows=None,
        )
        self.assertEqual(st_unspec, "REVIEW")

        # 6. Complete non-truncated exact-HEAD all required workflows success -> PASS
        st_ok, _ = github_sync.evaluate_workflow_checks(
            [
                {"id": 1, "name": "Validate", "head_sha": HEAD, "status": "completed", "conclusion": "failure", "run_attempt": 1},
                {"id": 2, "name": "Validate", "head_sha": HEAD, "status": "completed", "conclusion": "success", "run_attempt": 2},
                {"id": 3, "name": "Security", "head_sha": HEAD, "status": "completed", "conclusion": "success", "run_attempt": 1},
            ],
            expected_head=HEAD, remote_head=HEAD, runs_truncated=False, required_workflows=["Validate", "Security"],
        )
        self.assertEqual(st_ok, "PASS")

    def test_local_rar_validation_schema_and_stage_recovery_governance(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            proj = base / "proj"
            proj.mkdir()
            init_git_repo(proj)
            head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=proj, check=True, capture_output=True, text=True).stdout.strip()

            # Write actual rar.py rar-validation.json schema (utc, passed, clean, branch, checks)
            val_path = proj / ".git" / "rar-validation.json"
            val_path.write_text(json.dumps({
                "utc": NOW.isoformat(),
                "head": head,
                "branch": "ai/roadmap-test",
                "clean": True,
                "passed": True,
                "checks": [{"command": ["python", "-m", "unittest"], "status": "PASS", "exit": 0}],
            }), encoding="utf-8")

            rm = sample_roadmap()
            rm["nodes"][0]["required_gates"] = ["validation"]
            proj_ok = progress.project_progress(proj, rm, task_records={"T101": {"id": "T101", "state": "DONE"}}, now=NOW)
            self.assertEqual(proj_ok["nodes"][0]["status"], "VERIFIED_DONE")

            # Unconfigured stage must report NOT_CONFIGURED (never false PASS)
            gov_no_stage = lifecycle.evaluate_release_governance(proj)
            rec_gate = next(g for g in gov_no_stage["gates"] if g["gate"] == "recovery_receipts")
            self.assertEqual(rec_gate["status"], "NOT_CONFIGURED")

            # Stage with PENDING receipt must FAIL
            stage_dir = base / "stage"
            stage_dir.mkdir()
            (stage_dir / "recovery-i1.json").write_text(json.dumps({"status": "PENDING"}), encoding="utf-8")
            gov_bad = lifecycle.evaluate_release_governance(proj, stage_target=stage_dir)
            rec_bad = next(g for g in gov_bad["gates"] if g["gate"] == "recovery_receipts")
            self.assertEqual(rec_bad["status"], "FAIL")

            # Stage with ROLLED_BACK receipt passes recovery_receipts gate
            (stage_dir / "recovery-i1.json").write_text(json.dumps({"status": "ROLLED_BACK"}), encoding="utf-8")
            gov_ok = lifecycle.evaluate_release_governance(proj, stage_target=stage_dir)
            rec_ok = next(g for g in gov_ok["gates"] if g["gate"] == "recovery_receipts")
            self.assertEqual(rec_ok["status"], "PASS")


if __name__ == "__main__":
    unittest.main()

