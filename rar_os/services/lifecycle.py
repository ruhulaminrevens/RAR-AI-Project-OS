"""Multi-project engineering lifecycle aggregation, handover continuity, and release gate governance."""
from datetime import datetime, timezone
import json
from pathlib import Path

from ..core import git
from ..core.paths import safe_path
from . import observability, progress, roadmap as roadmap_svc, security

DEFAULT_REGISTRY = Path.home() / ".rar-os" / "projects.json"


def _now_utc():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_registered_roots(registry_path=None):
    path = Path(registry_path) if registry_path else DEFAULT_REGISTRY
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    items = data.get("projects") if isinstance(data, dict) else data
    if not isinstance(items, list):
        return []
    roots = []
    for entry in items:
        raw = entry.get("root") if isinstance(entry, dict) else entry
        if isinstance(raw, str) and raw.strip():
            roots.append(Path(raw).expanduser())
    return roots


def _load_active_handover(root):
    """Read active task and handover continuity markers from a project without mutating anything."""
    active_file = safe_path(root, ".rar-ai/active-task.json")
    state_file = safe_path(root, ".rar-ai/PROJECT_STATE.md")
    active = None
    if active_file.is_file():
        try:
            ref = json.loads(active_file.read_text(encoding="utf-8"))
            tid = ref.get("id") if isinstance(ref, dict) else None
            if tid:
                task_file = safe_path(root, f".rar-ai/task-state/{tid}.json")
                if task_file.is_file():
                    active = json.loads(task_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            active = None

    history = active.get("history", []) if isinstance(active, dict) else []
    latest_cp = history[-1] if history else None
    return {
        "has_project_state": state_file.is_file(),
        "active_task_id": active.get("id") if isinstance(active, dict) else None,
        "active_task_state": active.get("state") if isinstance(active, dict) else None,
        "active_task_owner": active.get("owner") if isinstance(active, dict) else None,
        "active_task_branch": active.get("branch") if isinstance(active, dict) else None,
        "active_task_goal": active.get("goal") if isinstance(active, dict) else None,
        "checkpoint_count": len(history),
        "latest_checkpoint_summary": latest_cp.get("summary") if isinstance(latest_cp, dict) else None,
        "latest_checkpoint_next": latest_cp.get("next") if isinstance(latest_cp, dict) else None,
        "latest_checkpoint_utc": latest_cp.get("timestamp") if isinstance(latest_cp, dict) else None,
        "supported_ai_targets": ["ChatGPT", "Claude", "Gemini", "DeepSeek", "Codex"],
    }


def _safe_git_state(root_path):
    if not root_path.is_dir():
        return {"is_git": False, "branch": None, "head": None, "dirty": True}
    try:
        st = git.state(root_path)
        return {"is_git": True, "branch": st.get("branch"), "head": st.get("head"), "dirty": bool(st.get("dirty"))}
    except Exception:
        return {"is_git": False, "branch": None, "head": None, "dirty": False}


def evaluate_release_governance(root, *, roadmap_projection=None, security_summary=None, obs_snapshot=None, artifact_sha=None, stage_target=None):
    """Compute honest release gate posture; never authorizes release automatically."""
    root_path = Path(root).resolve()
    git_info = _safe_git_state(root_path)
    gates = []

    gates.append({
        "gate": "clean_exact_head",
        "status": "PASS" if git_info.get("is_git") and git_info.get("head") and not git_info.get("dirty") else "FAIL",
        "detail": f"HEAD {git_info.get('head') or 'UNAVAILABLE'} ({'dirty' if git_info.get('dirty') else 'clean'})",
    })

    if obs_snapshot is not None:
        val_row = next((c for c in obs_snapshot.get("checks", []) if c.get("name") == "validation"), None)
        gates.append({
            "gate": "validation_evidence",
            "status": val_row["status"] if val_row else "UNAVAILABLE",
            "detail": val_row["detail"] if val_row else "Validation probe unavailable",
        })
    else:
        gates.append({"gate": "validation_evidence", "status": "NOT_RUN", "detail": "Observability snapshot not provided"})

    if security_summary is not None:
        gates.append({
            "gate": "security_scan",
            "status": security_summary.get("status", "UNKNOWN"),
            "detail": (f"High={security_summary.get('high', 0)}, Medium/Review={security_summary.get('review', 0)}"
                       + (f"; raw {security_summary['raw_status']}, triage {security_summary.get('triage_state', 'UNTRIAGED')}"
                          + (", owner signed off" if security_summary.get("owner_signoff") else "")
                          if security_summary.get("raw_status") else "")),
        })
    else:
        gates.append({"gate": "security_scan", "status": "NOT_RUN", "detail": "Security scan not run in this snapshot"})

    # Check unresolved recovery receipts in configured stage target (matches recovery.py/staging.py)
    if stage_target is None:
        gates.append({
            "gate": "recovery_receipts",
            "status": "NOT_CONFIGURED",
            "detail": "No local stage directory configured; stage recovery receipts not inspected.",
        })
    else:
        stage_dir = Path(stage_target).expanduser().resolve()
        if not stage_dir.is_dir():
            gates.append({
                "gate": "recovery_receipts",
                "status": "UNAVAILABLE",
                "detail": "Configured stage directory does not exist.",
            })
        else:
            pending_receipts = []
            for f in sorted(stage_dir.glob("recovery-*.json")):
                try:
                    data = json.loads(f.read_text(encoding="utf-8"))
                    if not isinstance(data, dict) or data.get("status") != "ROLLED_BACK":
                        pending_receipts.append(f.name)
                except (OSError, ValueError):
                    pending_receipts.append(f.name)
            gates.append({
                "gate": "recovery_receipts",
                "status": "FAIL" if pending_receipts else "PASS",
                "detail": f"Unresolved recovery receipt(s): {', '.join(pending_receipts)}" if pending_receipts else "All inspected stage recovery receipts resolved (or none present)",
            })

    gates.append({
        "gate": "artifact_binding",
        "status": "PASS" if artifact_sha else "NOT_RUN",
        "detail": f"Artifact SHA-256 bound: {artifact_sha[:16]}..." if artifact_sha else "No verified candidate artifact bound",
    })

    gates.append({
        "gate": "independent_review_and_owner_signoff",
        "status": "BLOCKED",
        "detail": "Manual independent review and explicit owner release authorization required.",
    })

    blocked = any(g["status"] in ("FAIL", "BLOCKED") for g in gates)
    incomplete = any(g["status"] in ("NOT_RUN", "NOT_CONFIGURED", "STALE", "UNAVAILABLE", "REVIEW", "MISSING", "UNKNOWN") for g in gates)
    return {
        "status": "BLOCKED" if blocked else "REVIEW" if incomplete else "READY_FOR_OWNER_APPROVAL",
        "release_authorized": False,
        "head": git_info.get("head"),
        "roadmap_verified_percent": (
            roadmap_projection["weights"]["verified_completion_percent"]
            if isinstance(roadmap_projection, dict) else None
        ),
        "gates": gates,
        "rollback_required": True,
        "note": "Release governance is strictly read-only. Completion % never overrides failed, stale, or missing mandatory gates.",
    }


def inspect_project_lifecycle(root, kit, *, max_age_seconds=86400, stage_target=None):
    """Collect isolated lifecycle state for a single project without mutating files or running external network calls."""
    root_path = Path(root).expanduser().resolve()
    observed = _now_utc()
    if not root_path.is_dir():
        return {
            "root": str(root_path),
            "name": root_path.name,
            "status": "UNAVAILABLE",
            "observed_utc": observed,
            "error": "Project directory does not exist",
            "release_authorized": False,
        }

    try:
        manifest_path = safe_path(root_path, ".rar-ai/project.json")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else None
    except (OSError, ValueError):
        manifest = None

    git_info = _safe_git_state(root_path)
    obs = observability.snapshot(root_path, kit, max_age=max_age_seconds, stage=stage_target)
    sec_error = None
    try:
        sec = security.scan_with_triage(root_path)
    except Exception as exc:
        sec_error = str(exc)
        sec = {"status": "UNAVAILABLE", "high": 0, "review": 0, "findings": []}
    handover = _load_active_handover(root_path)

    rm_data = None
    rm_error = None
    rm_projection = None
    try:
        rm_data = roadmap_svc.load(root_path)
        if rm_data is not None:
            rm_projection = progress.project_progress(root_path, rm_data, max_age_seconds=max_age_seconds,
                                                      security_report=None if sec_error else sec)
    except Exception as exc:
        rm_error = str(exc)

    governance = evaluate_release_governance(
        root_path,
        roadmap_projection=rm_projection,
        security_summary=security.summary(sec),
        obs_snapshot=obs,
        stage_target=stage_target,
    )

    name = (
        (rm_data["project"]["name"] if rm_data else None)
        or (manifest.get("name") if isinstance(manifest, dict) else None)
        or root_path.name
    )
    risk = (
        (rm_data["project"].get("risk_tier") if rm_data else None)
        or (manifest.get("risk") if isinstance(manifest, dict) else None)
        or "standard"
    )

    return {
        "root": str(root_path),
        "name": name,
        "risk_tier": risk,
        "status": "DEGRADED" if (rm_error or sec_error) else "OK",
        "observed_utc": observed,
        "git": {
            "is_git": git_info.get("is_git"),
            "branch": git_info.get("branch"),
            "head": git_info.get("head"),
            "dirty": git_info.get("dirty"),
        },
        "roadmap": {
            "configured": rm_data is not None,
            "error": rm_error,
            "revision": rm_data["revision"] if rm_data else None,
            "weights": rm_projection["weights"] if rm_projection else None,
            "status_counts": rm_projection["status_counts"] if rm_projection else None,
            "blocker_count": len(rm_projection["views"]["blockers"]) if rm_projection else 0,
        },
        "observability_summary": {
            "pass": sum(1 for c in obs["checks"] if c["status"] == "PASS"),
            "fail": sum(1 for c in obs["checks"] if c["status"] == "FAIL"),
            "stale": sum(1 for c in obs["checks"] if c["status"] == "STALE"),
            "other": sum(1 for c in obs["checks"] if c["status"] not in ("PASS", "FAIL", "STALE")),
        },
        "security": {
            "status": security.effective_status(sec),
            "raw_status": sec.get("status"),
            "triage_state": (sec.get("triage") or {}).get("state", "UNTRIAGED"),
            "findings_count": len(sec.get("findings", [])) if isinstance(sec.get("findings"), list) else 0,
        },
        "handover": handover,
        "release_governance": governance,
        "release_authorized": False,
    }


def portfolio_lifecycle(roots, kit, *, max_age_seconds=86400):
    """Aggregate isolated lifecycle reports across multiple projects; partial failures remain visible."""
    observed = _now_utc()
    seen = set()
    projects = []
    for raw in roots:
        resolved = str(Path(raw).expanduser().resolve())
        if resolved in seen:
            continue
        seen.add(resolved)
        projects.append(inspect_project_lifecycle(resolved, kit, max_age_seconds=max_age_seconds))

    return {
        "schema": 1,
        "observed_utc": observed,
        "project_count": len(projects),
        "available_count": sum(1 for p in projects if p["status"] == "OK"),
        "degraded_or_unavailable_count": sum(1 for p in projects if p["status"] != "OK"),
        "projects": projects,
        "release_authorized": False,
        "note": "Per-project isolated local lifecycle snapshot. Partial failures remain visible; no silent network calls or automatic mutations.",
    }
