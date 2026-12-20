"""Evidence-based roadmap progress projection; never promotes missing, stale, skipped, or failed checks."""
from datetime import datetime, timezone
import json
from pathlib import Path

from ..core import git
from ..core.paths import Stop, safe_path
from . import dependencies, review_records, roadmap as roadmap_svc, security as security_svc

STATUSES = (
    "NOT_STARTED",
    "ACTIVE",
    "BLOCKED",
    "REVIEW",
    "VERIFIED_DONE",
    "STALE",
    "UNKNOWN",
    "NOT_APPLICABLE",
)


def _parse_utc(value):
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo is not None else None
    except ValueError:
        return None


def _load_task_records(root):
    records = {}
    # The task-state folder is a directory: safe_path must be told so, or it rejects
    # the folder as an "Unexpected path type" as soon as one task record exists.
    task_dir = safe_path(Path(root), ".rar-ai/task-state", directory=True)
    if not task_dir.is_dir():
        return records
    for path in sorted(task_dir.glob("*.json")):
        try:
            path = safe_path(Path(root), f".rar-ai/task-state/{path.name}")
            item = json.loads(path.read_text(encoding="utf-8"))
        except (Stop, OSError, ValueError):
            continue
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            records[item["id"]] = item
    return records


def _load_local_validation_evidence(root):
    try:
        raw_dir = git.git(root, "rev-parse", "--git-dir")
        git_dir = Path(raw_dir)
        if not git_dir.is_absolute():
            git_dir = (Path(root) / git_dir).resolve()
    except Exception:
        git_dir = Path(root) / ".git"
    path = git_dir / "rar-validation.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def _evaluate_evidence_item(record, *, expected_repo, expected_head, now, max_age_seconds):
    """Validate a single projected evidence record against repo, head, freshness, and pass criteria."""
    if not isinstance(record, dict):
        return "UNKNOWN", "Malformed evidence record"
    status = str(record.get("status", "UNKNOWN")).upper()
    repo = record.get("repository")
    if expected_repo and repo and repo != expected_repo:
        return "STALE", f"Wrong repository ({repo} != {expected_repo})"
    head = record.get("head")
    if expected_head and head != expected_head:
        return "STALE", "Observed evidence HEAD differs from current repository HEAD"
    obs = _parse_utc(record.get("observed_utc"))
    if obs is None:
        return "UNKNOWN", "Missing or invalid observed_utc timestamp"
    age = (now - obs).total_seconds()
    if age < -60:
        return "UNKNOWN", "Evidence timestamp is in the future"
    if age > max_age_seconds:
        return "STALE", f"Evidence age {int(age)}s exceeds max_age_seconds ({max_age_seconds}s)"
    if status == "PASS":
        return "PASS", "Observed PASS on exact HEAD within freshness window"
    if status == "FAIL":
        return "FAIL", record.get("detail") or "Observed FAIL"
    if status in ("SKIPPED", "NOT_RUN", "UNAVAILABLE", "STALE", "REVIEW", "BLOCKED"):
        return status, record.get("detail") or f"Observed {status} (not verified pass)"
    return "UNKNOWN", f"Unrecognized evidence status: {status}"


def project_progress(
    root,
    roadmap_data,
    *,
    observed_head=None,
    observed_repo=None,
    evidence_records=None,
    task_records=None,
    now=None,
    max_age_seconds=86400,
    security_report=None,
):
    """Project observed evidence and task records onto roadmap nodes with honest weight accounting."""
    roadmap_svc.validate_roadmap(roadmap_data)
    root_path = Path(root).resolve() if root is not None else None
    now_dt = now or datetime.now(timezone.utc)
    if now_dt.tzinfo is None:
        now_dt = now_dt.replace(tzinfo=timezone.utc)

    git_info = {"head": None, "branch": None, "dirty": False}
    if root_path is not None and root_path.is_dir():
        try:
            git_info = git.state(root_path)
        except Exception:
            git_info = {"head": None, "branch": None, "dirty": False}
    head = observed_head if observed_head is not None else git_info.get("head")
    repo = observed_repo or roadmap_data["project"]["repository"]

    tasks = task_records if task_records is not None else (_load_task_records(root_path) if root_path is not None else {})
    ev_list = list(evidence_records) if evidence_records is not None else []

    # Include local rar-validation.json as a non-authoritative local validation probe if present and not overridden
    if evidence_records is None and root_path is not None:
        local_val = _load_local_validation_evidence(root_path)
        if local_val:
            checks = local_val.get("checks")
            checks_ok = isinstance(checks, list) and bool(checks) and all(
                isinstance(c, dict) and c.get("status") == "PASS" for c in checks
            )
            passed_flag = bool(local_val.get("passed")) if "passed" in local_val else bool(local_val.get("ok"))
            clean_flag = bool(local_val.get("clean", True)) and not git_info.get("dirty")
            branch_ok = not local_val.get("branch") or local_val.get("branch") == git_info.get("branch")
            if passed_flag and checks_ok and clean_flag and branch_ok:
                local_status = "PASS"
            elif not clean_flag or not branch_ok:
                local_status = "STALE"
            else:
                local_status = "FAIL"
            ev_list.append({
                "check_id": "validation",
                "repository": repo,
                "head": local_val.get("head"),
                "observed_utc": local_val.get("utc") or local_val.get("timestamp") or local_val.get("observed_utc"),
                "status": local_status,
                "source": "local_git_validation",
                "environment": "local",
                "detail": "Local validation evidence (rar-validation.json); not remote CI.",
            })

    # Issue #36 W2: the scoped security scan (with its committed triage) and committed
    # owner reviews become gate evidence. Explicit evidence_records override both, as
    # they override local validation.
    review_info = None
    if evidence_records is None and root_path is not None and head:
        try:
            sec = security_report if security_report is not None else security_svc.scan_with_triage(root_path)
            ev_list.append(review_records.security_evidence(root_path, sec, repo, head))
        except (Stop, OSError, ValueError):
            pass
        try:
            owner_records, review_info = review_records.owner_review_evidence(root_path, repo, head)
            ev_list.extend(owner_records)
        except (Stop, OSError, ValueError):
            review_info = {"source": review_records.OWNER_REVIEW_PATH, "record": "UNAVAILABLE",
                           "detail": "Owner review record could not be read", "reviews": 0}

    # Index evidence by check_id and optional node_id
    by_node_ev = {}
    by_check_ev = {}
    for rec in ev_list:
        if not isinstance(rec, dict):
            continue
        nid = rec.get("node_id")
        cid = rec.get("check_id")
        if nid:
            by_node_ev.setdefault(nid, []).append(rec)
        if cid:
            by_check_ev.setdefault(cid, []).append(rec)

    graph = dependencies.validate_graph(roadmap_data)
    nodes_by_id = {n["id"]: n for n in roadmap_data.get("nodes", [])}

    preliminary = {}
    preliminary_reasons = {}
    node_evidence_summary = {}

    for nid in graph["order"]:
        node = nodes_by_id[nid]
        if node.get("not_applicable_rationale"):
            preliminary[nid] = "NOT_APPLICABLE"
            preliminary_reasons[nid] = node["not_applicable_rationale"]
            node_evidence_summary[nid] = []
            continue

        if node.get("blocker_note"):
            preliminary[nid] = "BLOCKED"
            preliminary_reasons[nid] = node["blocker_note"]
            node_evidence_summary[nid] = []
            continue

        task = tasks.get(node["task_ref"]) if node.get("task_ref") else None
        task_state = str(task.get("state", "")).upper() if isinstance(task, dict) else None

        # Gather applicable evidence for this node (explicit node evidence + required gate checks)
        required_gates = list(node.get("required_gates", []))
        evaluated = []
        has_fail = False
        has_stale = False
        has_unknown_or_missing = False
        all_gates_pass = True

        # Check explicit node-bound evidence records first
        for rec in by_node_ev.get(nid, []):
            st, reason = _evaluate_evidence_item(
                rec, expected_repo=repo, expected_head=head, now=now_dt, max_age_seconds=max_age_seconds
            )
            evaluated.append({"check_id": rec.get("check_id", "node"), "status": st, "reason": reason, "source": rec.get("source", "observed")})
            if st in ("FAIL", "BLOCKED"):
                has_fail = True
                all_gates_pass = False
            elif st == "STALE":
                has_stale = True
                all_gates_pass = False
            elif st != "PASS":
                has_unknown_or_missing = True
                all_gates_pass = False

        # Check every required gate declared on the node
        for gate in required_gates:
            # Evidence bound to another node never satisfies this node's gate.
            matching = [r for r in by_node_ev.get(nid, []) if r.get("check_id") == gate] or [
                r for r in by_check_ev.get(gate, []) if not r.get("node_id")]
            if not matching:
                evaluated.append({"check_id": gate, "status": "MISSING", "reason": f"Required gate '{gate}' has no observed evidence", "source": "none"})
                has_unknown_or_missing = True
                all_gates_pass = False
                continue
            # Require at least one valid PASS on current head, and no FAIL on current head
            gate_results = [
                _evaluate_evidence_item(r, expected_repo=repo, expected_head=head, now=now_dt, max_age_seconds=max_age_seconds)
                for r in matching
            ]
            if any(st in ("FAIL", "BLOCKED") for st, _ in gate_results):
                reason = next(rsn for st, rsn in gate_results if st in ("FAIL", "BLOCKED"))
                evaluated.append({"check_id": gate, "status": "FAIL", "reason": reason, "source": matching[0].get("source", "observed")})
                has_fail = True
                all_gates_pass = False
            elif any(st == "PASS" for st, _ in gate_results):
                evaluated.append({"check_id": gate, "status": "PASS", "reason": "Verified on exact HEAD", "source": matching[0].get("source", "observed")})
            elif any(st == "STALE" for st, _ in gate_results):
                reason = next(rsn for st, rsn in gate_results if st == "STALE")
                evaluated.append({"check_id": gate, "status": "STALE", "reason": reason, "source": matching[0].get("source", "observed")})
                has_stale = True
                all_gates_pass = False
            else:
                st, reason = gate_results[0]
                evaluated.append({"check_id": gate, "status": st, "reason": reason, "source": matching[0].get("source", "observed")})
                has_unknown_or_missing = True
                all_gates_pass = False

        node_evidence_summary[nid] = evaluated

        # Determine honest status from task state + observed evidence
        if task_state == "BLOCKED" or has_fail:
            preliminary[nid] = "BLOCKED"
            preliminary_reasons[nid] = "Task blocked or required evidence failed"
        elif task_state == "DONE":
            if not required_gates and not by_node_ev.get(nid):
                preliminary[nid] = "REVIEW"
                preliminary_reasons[nid] = "Task marked DONE but no verification gate evidence is attached"
            elif all_gates_pass and not git_info.get("dirty") and head:
                preliminary[nid] = "VERIFIED_DONE"
                preliminary_reasons[nid] = "Task DONE with all required gates PASS on clean exact HEAD"
            elif has_stale or git_info.get("dirty"):
                preliminary[nid] = "STALE"
                preliminary_reasons[nid] = "Worktree dirty or verification evidence stale for current HEAD"
            else:
                preliminary[nid] = "REVIEW"
                preliminary_reasons[nid] = "Task DONE locally, awaiting missing/unverified required gates"
        elif task_state == "REVIEW":
            preliminary[nid] = "STALE" if has_stale else "REVIEW"
            preliminary_reasons[nid] = "Task in REVIEW; pending required gate verification"
        elif task_state == "ACTIVE":
            preliminary[nid] = "ACTIVE"
            preliminary_reasons[nid] = "Task active on work branch"
        elif task_state == "CANCELLED":
            preliminary[nid] = "UNKNOWN"
            preliminary_reasons[nid] = "Referenced task cancelled; roadmap disposition required"
        else:
            # No task record; inspect direct node evidence only
            if by_node_ev.get(nid):
                if all_gates_pass and not git_info.get("dirty") and head:
                    preliminary[nid] = "VERIFIED_DONE"
                    preliminary_reasons[nid] = "All declared evidence gates PASS on clean exact HEAD"
                elif has_stale:
                    preliminary[nid] = "STALE"
                    preliminary_reasons[nid] = "Evidence is stale for current HEAD"
                elif has_unknown_or_missing:
                    preliminary[nid] = "REVIEW"
                    preliminary_reasons[nid] = "Partial evidence observed; required gates incomplete"
                else:
                    preliminary[nid] = "ACTIVE"
                    preliminary_reasons[nid] = "In progress"
            else:
                preliminary[nid] = "NOT_STARTED"
                preliminary_reasons[nid] = "No task activity or observed evidence yet"

    # Propagate dependency blockers across DAG
    block_info = dependencies.propagate_blockers(roadmap_data, preliminary)
    final_statuses = dict(preliminary)
    projected_nodes = []

    for nid in graph["order"]:
        node = nodes_by_id[nid]
        st = final_statuses[nid]
        reason = preliminary_reasons[nid]
        direct_blockers = block_info["direct_blockers"][nid]
        unmet = block_info["unmet_dependencies"][nid]
        # A node with blocked upstream dependencies cannot be VERIFIED_DONE
        if st == "VERIFIED_DONE" and unmet:
            st = "REVIEW"
            reason = f"Upstream dependencies not yet verified: {', '.join(unmet)}"
            final_statuses[nid] = st
        elif st in ("NOT_STARTED", "ACTIVE") and direct_blockers:
            st = "BLOCKED"
            reason = f"Blocked by upstream dependency: {', '.join(direct_blockers)}"
            final_statuses[nid] = st

        projected_nodes.append({
            **node,
            "status": st,
            "status_reason": reason,
            "depth": graph["depth"][nid],
            "unmet_dependencies": unmet,
            "direct_blockers": direct_blockers,
            "transitive_blockers": block_info["transitive_blockers"][nid],
            "evidence": node_evidence_summary[nid],
        })

    # Honest weight accounting (never fabricates percentage for unknown plan)
    eligible = [n for n in projected_nodes if n["status"] != "NOT_APPLICABLE"]
    planned_weight = sum(n["weight"] for n in eligible)
    verified_weight = sum(n["weight"] for n in eligible if n["status"] == "VERIFIED_DONE")
    in_progress_weight = sum(n["weight"] for n in eligible if n["status"] in ("ACTIVE", "REVIEW"))
    blocked_weight = sum(n["weight"] for n in eligible if n["status"] == "BLOCKED")
    unverified_weight = sum(n["weight"] for n in eligible if n["status"] in ("NOT_STARTED", "STALE", "UNKNOWN"))
    not_applicable_weight = sum(n["weight"] for n in projected_nodes if n["status"] == "NOT_APPLICABLE")

    verified_pct = round(100.0 * verified_weight / planned_weight, 1) if planned_weight > 0 else None

    status_counts = {s: sum(1 for n in projected_nodes if n["status"] == s) for s in STATUSES}

    # Evaluate project-level required release gates independently of completion %
    project_gates = []
    for gate in roadmap_data.get("required_gates", []):
        # Project gates read project-wide evidence only, not records bound to one node.
        recs = [r for r in by_check_ev.get(gate, []) if not r.get("node_id")]
        if not recs:
            project_gates.append({"gate": gate, "status": "MISSING", "reason": "No observed evidence for mandatory gate"})
            continue
        evals = [
            _evaluate_evidence_item(r, expected_repo=repo, expected_head=head, now=now_dt, max_age_seconds=max_age_seconds)
            for r in recs
        ]
        if any(st in ("FAIL", "BLOCKED") for st, _ in evals):
            project_gates.append({"gate": gate, "status": "FAIL", "reason": next(rsn for st, rsn in evals if st in ("FAIL", "BLOCKED"))})
        elif any(st == "PASS" for st, _ in evals) and not git_info.get("dirty"):
            project_gates.append({"gate": gate, "status": "PASS", "reason": "Observed PASS on clean exact HEAD"})
        elif any(st == "STALE" for st, _ in evals) or git_info.get("dirty"):
            project_gates.append({"gate": gate, "status": "STALE", "reason": "Gate evidence stale or worktree dirty"})
        else:
            project_gates.append({"gate": gate, "status": evals[0][0], "reason": evals[0][1]})

    all_project_gates_pass = bool(project_gates) and all(g["status"] == "PASS" for g in project_gates)
    frontier = dependencies.ready_frontier(roadmap_data, final_statuses)
    crit = dependencies.critical_path(roadmap_data)
    views = roadmap_svc.build_views(roadmap_data, projected_nodes)

    return {
        "schema": 1,
        "observed_utc": now_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "project": roadmap_data["project"],
        "revision": roadmap_data["revision"],
        "head": head,
        "branch": git_info.get("branch"),
        "dirty": bool(git_info.get("dirty")),
        "max_age_seconds": max_age_seconds,
        "weights": {
            "eligible_planned_weight": planned_weight,
            "verified_weight": verified_weight,
            "in_progress_weight": in_progress_weight,
            "blocked_weight": blocked_weight,
            "unverified_or_stale_weight": unverified_weight,
            "not_applicable_weight": not_applicable_weight,
            "verified_completion_percent": verified_pct,
        },
        "status_counts": status_counts,
        "nodes": projected_nodes,
        "views": views,
        "ready_frontier": frontier,
        "critical_path": crit,
        "release_gates": {
            "gates": project_gates,
            "all_mandatory_gates_pass": all_project_gates_pass,
            "release_authorized": False,
            "note": "Completion percentage never waives mandatory release gates; explicit independent review and owner authorization are always required.",
        },
        "revision_history": roadmap_data.get("revision_history", []),
        "owner_review_record": review_info,
    }
