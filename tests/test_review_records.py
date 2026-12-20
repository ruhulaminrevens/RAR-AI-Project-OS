"""Issue #36 W1/W2: committed security triage and owner review records as evidence.

Synthetic repositories only. The fake token below is assembled at runtime so this
file never holds a credential-shaped literal.
"""
import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import rar
from rar_os.services import command_center, lifecycle, observability, progress, review_records, security

FAKE_TOKEN = "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0"


def _git(path, *args):
    return subprocess.run(["git", *args], cwd=path, check=True, capture_output=True, text=True).stdout.strip()


def _repo(tmp):
    root = Path(tmp).resolve() / "proj"
    root.mkdir()
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.email", "test@example.invalid")
    _git(root, "config", "user.name", "Test User")
    (root / "README.md").write_text("# Demo\n", encoding="utf-8")
    (root / "app.py").write_text("print('ok')\ntoken = '" + FAKE_TOKEN + "'\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-m", "init")
    _git(root, "switch", "-c", "ai/review-test")
    return root


def _commit(root, rel, data, msg="record"):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    _git(root, "add", rel)
    _git(root, "commit", "-m", msg)


def _high(report):
    return next(f for f in report["findings"] if f["severity"] == "high")


def _disposition(f, **extra):
    item = {"path_id": f["path_id"], "line": f["line"], "kind": f["kind"], "disposition": "false_positive",
            "reason": "Synthetic test fixture value, never a live credential", "reviewer": "Repository owner",
            "reviewed_date": "2026-12-20"}
    item.update(extra)
    return item


def _roadmap(gates, project_gates=("security", "owner_review")):
    node = {"id": "P0-ACCEPT", "title": "Pilot acceptance", "domain": 4, "milestone_id": "M1", "sprint_id": "S1",
            "dependencies": [], "acceptance_ids": ["ACC-01"], "weight": 10, "required_gates": list(gates),
            "scope_paths": [], "exclusions": [], "owner": "engineer-a"}
    other = dict(node, id="P1-NEXT", title="Next", required_gates=["owner_review"])
    return {"schema": 1,
            "project": {"id": "demo", "name": "Demo", "repository": "example/demo", "default_branch": "main",
                        "risk_tier": "standard"},
            "revision": 1,
            "milestones": [{"id": "M1", "title": "M", "order": 1, "description": "d"}],
            "sprints": [{"id": "S1", "title": "S", "milestone_id": "M1", "goal": "g", "order": 1, "status": "ACTIVE"}],
            "nodes": [node, other], "required_gates": list(project_gates), "exclusions": [],
            "revision_history": [{"revision": 1, "changed_utc": "2026-12-20T00:00:00Z", "summary": "init",
                                  "denominator_weight_before": 0, "denominator_weight_after": 20}]}


def _gate(proj, node_id, gate):
    node = next(n for n in proj["nodes"] if n["id"] == node_id)
    return next(e for e in node["evidence"] if e["check_id"] == gate)


class SecurityTriageTests(unittest.TestCase):
    def test_untriaged_scan_keeps_raw_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            rep = security.scan_with_triage(root)
            self.assertEqual(rep["status"], "FAIL")
            self.assertEqual(rep["triage"]["state"], "UNTRIAGED")
            self.assertEqual(rep["triage"]["record"], "ABSENT")
            self.assertEqual(security.effective_status(rep), "FAIL")

    def test_triage_without_signoff_never_clears_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            f = _high(security.scan(root))
            _commit(root, review_records.TRIAGE_PATH, {"schema": 1, "dispositions": [_disposition(f)]})
            rep = security.scan_with_triage(root)
            self.assertEqual(rep["status"], "FAIL")
            self.assertEqual(rep["triage"]["state"], "TRIAGED_PENDING_SIGNOFF")
            self.assertEqual(rep["triage"]["triaged_high"], 1)
            self.assertEqual(security.effective_status(rep), "FAIL")
            self.assertEqual(_high(rep)["disposition"], "false_positive")

    def test_owner_signoff_on_current_findings_changes_effective_status_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            raw = security.scan(root)
            digest = review_records.findings_digest(raw)
            _commit(root, review_records.TRIAGE_PATH, {
                "schema": 1, "dispositions": [_disposition(_high(raw))],
                "owner_signoff": {"by": "Repository owner", "date": "2026-12-20", "findings_sha256": digest}})
            rep = security.scan_with_triage(root)
            self.assertEqual(rep["status"], "FAIL", "raw status is never rewritten")
            self.assertEqual(rep["triage"]["state"], "TRIAGED_SIGNED_OFF")
            self.assertTrue(rep["triage"]["owner_signoff"]["matches_current_findings"])
            self.assertIn(rep["triage"]["effective_status"], ("PASS", "REVIEW"))
            self.assertEqual(rep["triage"]["effective_status"], "PASS")

            # A new finding changes the digest: the old sign-off stops counting.
            (root / "more.py").write_text("key = '" + FAKE_TOKEN + "'\n", encoding="utf-8")
            _git(root, "add", "more.py")
            _git(root, "commit", "-m", "more")
            rep2 = security.scan_with_triage(root)
            self.assertEqual(rep2["triage"]["state"], "PARTIAL")
            self.assertEqual(rep2["triage"]["untriaged_high"], 1)
            self.assertFalse(rep2["triage"]["owner_signoff"]["matches_current_findings"])
            self.assertEqual(security.effective_status(rep2), "FAIL")

    def test_uncommitted_triage_is_ignored_and_scan_limits_keep_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            raw = security.scan(root)
            path = root / review_records.TRIAGE_PATH
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"schema": 1, "dispositions": [_disposition(_high(raw))],
                                        "owner_signoff": {"by": "Owner", "date": "2026-12-20",
                                                          "findings_sha256": review_records.findings_digest(raw)}}),
                            encoding="utf-8")
            rep = security.scan_with_triage(root)
            self.assertEqual(rep["triage"]["record"], "ABSENT")
            self.assertEqual(security.effective_status(rep), "FAIL")

            # Committed, but a binary file is skipped by the scan: sign-off still leaves REVIEW.
            (root / "logo.bin").write_bytes(b"\x00\x01\x02")
            _git(root, "add", ".")
            _git(root, "commit", "-m", "triage and binary")
            raw = security.scan(root)
            _commit(root, review_records.TRIAGE_PATH, {
                "schema": 1, "dispositions": [_disposition(_high(raw))],
                "owner_signoff": {"by": "Owner", "date": "2026-12-20", "findings_sha256": review_records.findings_digest(raw)}})
            rep = security.scan_with_triage(root)
            self.assertEqual(rep["triage"]["state"], "TRIAGED_SIGNED_OFF")
            self.assertEqual(rep["triage"]["effective_status"], "REVIEW")

    def test_invalid_or_sensitive_records_are_rejected(self):
        bad = [
            {"schema": 2, "dispositions": []},
            {"schema": 1, "dispositions": [{"path_id": "XYZ", "line": 1, "kind": "potential-credential"}]},
            {"schema": 1, "dispositions": "all"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            f = _high(security.scan(root))
            bad.append({"schema": 1, "dispositions": [_disposition(f, disposition="ignore")]})
            bad.append({"schema": 1, "dispositions": [_disposition(f, reviewer="owner@example.com")]})
            bad.append({"schema": 1, "dispositions": [_disposition(f), _disposition(f)]})
            for i, data in enumerate(bad):
                with self.subTest(i=i):
                    _commit(root, review_records.TRIAGE_PATH, data, msg=f"bad {i}")
                    rep = security.scan_with_triage(root)
                    self.assertEqual(rep["triage"]["state"], "INVALID")
                    self.assertEqual(security.effective_status(rep), "FAIL")

    def test_cli_template_is_preview_only_and_exit_code_follows_effective_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                rc = rar.main(["--root", str(root), "security", "--triage-template"])
            self.assertEqual(rc, 0)
            tpl = json.loads(out.getvalue())
            self.assertEqual(len(tpl["dispositions"]), 1)
            self.assertNotIn(FAKE_TOKEN, out.getvalue())
            self.assertFalse((root / review_records.TRIAGE_PATH).exists())
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(rar.main(["--root", str(root), "security"]), 1)

    def test_command_center_and_governance_show_raw_and_effective(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            raw = security.scan(root)
            _commit(root, review_records.TRIAGE_PATH, {
                "schema": 1, "dispositions": [_disposition(_high(raw))],
                "owner_signoff": {"by": "Repository owner", "date": "2026-12-20",
                                  "findings_sha256": review_records.findings_digest(raw)}})
            rep = security.scan_with_triage(root)
            gov = lifecycle.evaluate_release_governance(root, security_summary=security.summary(rep))
            gate = next(g for g in gov["gates"] if g["gate"] == "security_scan")
            self.assertEqual(gate["status"], "PASS")
            self.assertIn("raw FAIL", gate["detail"])
            self.assertIn("owner signed off", gate["detail"])
            snapshot = {"observed_utc": "2026-12-20T00:00:00Z", "head": "a" * 40, "max_age_seconds": 3600,
                        "checks": [observability.row("validation", "PASS", "Current")], "note": "Synthetic snapshot"}
            doc = command_center.render(snapshot, security_report=rep)
            self.assertIn("TRIAGED_SIGNED_OFF", doc)
            self.assertIn("false positive", doc)
            self.assertNotIn(FAKE_TOKEN, doc)


class OwnerReviewEvidenceTests(unittest.TestCase):
    def test_security_and_owner_review_feed_node_and_project_gates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            rm = _roadmap(["security", "owner_review"])
            proj = progress.project_progress(root, rm)
            self.assertEqual(_gate(proj, "P0-ACCEPT", "security")["status"], "FAIL")
            self.assertEqual(_gate(proj, "P0-ACCEPT", "owner_review")["status"], "MISSING")

            reviewed = _git(root, "rev-parse", "HEAD")
            _commit(root, review_records.OWNER_REVIEW_PATH, {"schema": 1, "reviews": [
                {"node_id": "P0-ACCEPT", "decision": "APPROVED", "reviewed_head": reviewed,
                 "reviewer": "Repository owner", "reviewed_date": "2026-12-20", "note": "Pilot accepted"}]})
            proj = progress.project_progress(root, rm)
            self.assertEqual(_gate(proj, "P0-ACCEPT", "owner_review")["status"], "PASS")
            # Bound to P0-ACCEPT only: never satisfies another node or the project gate.
            self.assertEqual(_gate(proj, "P1-NEXT", "owner_review")["status"], "MISSING")
            project = {g["gate"]: g["status"] for g in proj["release_gates"]["gates"]}
            self.assertEqual(project["owner_review"], "MISSING")
            self.assertEqual(project["security"], "FAIL")
            self.assertFalse(proj["release_gates"]["release_authorized"])
            self.assertEqual(proj["owner_review_record"]["reviews"], 1)

    def test_code_change_after_review_makes_it_stale_and_rejection_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            rm = _roadmap(["owner_review"])
            reviewed = _git(root, "rev-parse", "HEAD")
            _commit(root, review_records.OWNER_REVIEW_PATH, {"schema": 1, "reviews": [
                {"node_id": None, "decision": "APPROVED", "reviewed_head": reviewed,
                 "reviewer": "Repository owner", "reviewed_date": "2026-12-20"}]})
            proj = progress.project_progress(root, rm)
            self.assertEqual({g["gate"]: g["status"] for g in proj["release_gates"]["gates"]}["owner_review"], "PASS")
            self.assertEqual(_gate(proj, "P1-NEXT", "owner_review")["status"], "PASS")

            (root / "README.md").write_text("# Demo changed\n", encoding="utf-8")
            _git(root, "commit", "-am", "change")
            proj = progress.project_progress(root, rm)
            self.assertEqual(_gate(proj, "P0-ACCEPT", "owner_review")["status"], "STALE")

            head = _git(root, "rev-parse", "HEAD")
            _commit(root, review_records.OWNER_REVIEW_PATH, {"schema": 1, "reviews": [
                {"node_id": None, "decision": "REJECTED", "reviewed_head": head,
                 "reviewer": "Repository owner", "reviewed_date": "2026-12-20"}]})
            proj = progress.project_progress(root, rm)
            self.assertEqual(_gate(proj, "P0-ACCEPT", "owner_review")["status"], "FAIL")

    def test_unknown_commit_invalid_record_and_explicit_evidence_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            rm = _roadmap(["owner_review"])
            _commit(root, review_records.OWNER_REVIEW_PATH, {"schema": 1, "reviews": [
                {"node_id": None, "decision": "APPROVED", "reviewed_head": "0" * 40,
                 "reviewer": "Repository owner", "reviewed_date": "2026-12-20"}]})
            proj = progress.project_progress(root, rm)
            self.assertEqual(_gate(proj, "P0-ACCEPT", "owner_review")["status"], "STALE")

            _commit(root, review_records.OWNER_REVIEW_PATH, {"schema": 1, "reviews": [
                {"node_id": None, "decision": "MAYBE", "reviewed_head": "0" * 40,
                 "reviewer": "Repository owner", "reviewed_date": "2026-12-20"}]})
            proj = progress.project_progress(root, rm)
            self.assertEqual(proj["owner_review_record"]["record"], "INVALID")
            self.assertEqual(_gate(proj, "P0-ACCEPT", "owner_review")["status"], "MISSING")

            proj = progress.project_progress(root, rm, evidence_records=[])
            self.assertIsNone(proj["owner_review_record"])
            self.assertEqual(_gate(proj, "P0-ACCEPT", "owner_review")["status"], "MISSING")

    def test_owner_review_never_satisfies_independent_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            rm = _roadmap(["independent_review"], project_gates=("independent_review",))
            reviewed = _git(root, "rev-parse", "HEAD")
            _commit(root, review_records.OWNER_REVIEW_PATH, {"schema": 1, "reviews": [
                {"node_id": None, "decision": "APPROVED", "reviewed_head": reviewed,
                 "reviewer": "Repository owner", "reviewed_date": "2026-12-20"}]})
            proj = progress.project_progress(root, rm)
            self.assertEqual(_gate(proj, "P0-ACCEPT", "independent_review")["status"], "MISSING")
            self.assertEqual(proj["release_gates"]["gates"][0]["status"], "MISSING")


if __name__ == "__main__":
    unittest.main()
