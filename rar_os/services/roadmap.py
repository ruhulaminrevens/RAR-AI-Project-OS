"""Opt-in versioned project roadmap (.rar-ai/roadmap.json) management and unified views."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re

from ..core import git
from ..core.paths import Stop, safe_path
from . import artifacts, dependencies
from .context import DENY_TEXT

ROADMAP_REL = ".rar-ai/roadmap.json"
MAX_ROADMAP_BYTES = 512 * 1024
MAX_NODES = 200
MAX_MILESTONES = 50
MAX_SPRINTS = 50
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,47}$")
PROJECT_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}$")
REPO_RE = re.compile(r"^[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+$")
GATE_RE = re.compile(r"^[a-z][a-z0-9_-]{0,47}$")
ACCEPT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")
BRANCH_RE = re.compile(r"^[a-zA-Z0-9._/-]{1,80}$")
URL_RE = re.compile(r"(?:https?|ftp|file|javascript|data):", re.IGNORECASE)
FORBIDDEN_KEYS = {"command", "commands", "argv", "shell", "script", "url", "href", "token", "secret", "password"}


def _now_utc():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _check_safe_text(value, field, max_len, *, allow_empty=False):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    if not allow_empty and not value.strip():
        raise ValueError(f"{field} cannot be empty")
    if len(value) > max_len:
        raise ValueError(f"{field} exceeds maximum length {max_len}")
    if "\x00" in value:
        raise ValueError(f"{field} contains NUL byte")
    if DENY_TEXT.search(value):
        raise ValueError(f"{field} contains disallowed secret-like pattern")
    if URL_RE.search(value):
        raise ValueError(f"{field} cannot contain URL or executable scheme")


def _check_safe_rel_path(value, field):
    _check_safe_text(value, field, 200)
    if value.startswith(("/", "\\")) or ":" in value or "\\" in value or "//" in value:
        raise ValueError(f"{field} must be a safe POSIX relative path")
    parts = value.split("/")
    if any(p in ("", ".", "..") or p.casefold() == ".git" for p in parts):
        raise ValueError(f"{field} contains unsafe path segment")


def _reject_extra(obj, allowed, ctx):
    if not isinstance(obj, dict):
        raise ValueError(f"{ctx} must be an object")
    extra = sorted(set(obj) - allowed)
    if extra:
        raise ValueError(f"{ctx} has unexpected field(s): {', '.join(extra)}")
    for k in obj:
        if k.lower() in FORBIDDEN_KEYS:
            raise ValueError(f"{ctx} contains forbidden field: {k}")


def eligible_planned_weight(roadmap):
    return sum(
        n["weight"]
        for n in roadmap.get("nodes", [])
        if not n.get("not_applicable_rationale")
    )


def validate_roadmap(data):
    """Validate roadmap v1 schema, safety constraints, references, and DAG acyclicity."""
    top_allowed = {
        "schema", "project", "revision", "milestones", "sprints",
        "nodes", "required_gates", "exclusions", "revision_history",
    }
    _reject_extra(data, top_allowed, "roadmap")
    if type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("roadmap.schema must be integer 1")
    rev = data.get("revision")
    if type(rev) is not int or not 1 <= rev <= 100000:
        raise ValueError("roadmap.revision must be integer 1..100000")

    project = data.get("project")
    _reject_extra(project, {"id", "name", "repository", "default_branch", "risk_tier"}, "project")
    if not isinstance(project.get("id"), str) or not PROJECT_ID_RE.fullmatch(project["id"]):
        raise ValueError("project.id invalid")
    _check_safe_text(project.get("name"), "project.name", 120)
    if not isinstance(project.get("repository"), str) or not REPO_RE.fullmatch(project["repository"]):
        raise ValueError("project.repository must match owner/repo")
    if "default_branch" in project:
        if not isinstance(project["default_branch"], str) or not BRANCH_RE.fullmatch(project["default_branch"]):
            raise ValueError("project.default_branch invalid")
    if "risk_tier" in project and project["risk_tier"] not in ("standard", "high", "critical"):
        raise ValueError("project.risk_tier invalid")

    milestones = data.get("milestones")
    if not isinstance(milestones, list) or not 1 <= len(milestones) <= MAX_MILESTONES:
        raise ValueError(f"milestones must contain 1..{MAX_MILESTONES} items")
    ms_ids = set()
    for idx, ms in enumerate(milestones):
        ctx = f"milestones[{idx}]"
        _reject_extra(ms, {"id", "title", "order", "description", "target_scope", "exclusions"}, ctx)
        mid = ms.get("id")
        if not isinstance(mid, str) or not ID_RE.fullmatch(mid):
            raise ValueError(f"{ctx}.id invalid")
        if mid in ms_ids:
            raise ValueError(f"Duplicate milestone ID: {mid}")
        ms_ids.add(mid)
        _check_safe_text(ms.get("title"), f"{ctx}.title", 140)
        order = ms.get("order")
        if type(order) is not int or not 0 <= order <= 10000:
            raise ValueError(f"{ctx}.order must be integer 0..10000")
        if "description" in ms:
            _check_safe_text(ms["description"], f"{ctx}.description", 500, allow_empty=True)
        if "target_scope" in ms:
            _check_safe_text(ms["target_scope"], f"{ctx}.target_scope", 300, allow_empty=True)
        if "exclusions" in ms:
            if not isinstance(ms["exclusions"], list) or len(ms["exclusions"]) > 20:
                raise ValueError(f"{ctx}.exclusions invalid")
            for ex in ms["exclusions"]:
                _check_safe_text(ex, f"{ctx}.exclusions[]", 200)

    sprints = data.get("sprints", [])
    if not isinstance(sprints, list) or len(sprints) > MAX_SPRINTS:
        raise ValueError(f"sprints must contain 0..{MAX_SPRINTS} items")
    sprint_ids = set()
    for idx, sp in enumerate(sprints):
        ctx = f"sprints[{idx}]"
        _reject_extra(sp, {"id", "title", "milestone_id", "goal", "order", "status"}, ctx)
        sid = sp.get("id")
        if not isinstance(sid, str) or not ID_RE.fullmatch(sid):
            raise ValueError(f"{ctx}.id invalid")
        if sid in sprint_ids:
            raise ValueError(f"Duplicate sprint ID: {sid}")
        sprint_ids.add(sid)
        _check_safe_text(sp.get("title"), f"{ctx}.title", 140)
        if sp.get("milestone_id") not in ms_ids:
            raise ValueError(f"{ctx}.milestone_id references unknown milestone")
        if "goal" in sp:
            _check_safe_text(sp["goal"], f"{ctx}.goal", 400, allow_empty=True)
        order = sp.get("order")
        if type(order) is not int or not 0 <= order <= 10000:
            raise ValueError(f"{ctx}.order must be integer 0..10000")
        if sp.get("status") not in ("PLANNED", "ACTIVE", "CLOSED"):
            raise ValueError(f"{ctx}.status invalid")

    nodes = data.get("nodes")
    if not isinstance(nodes, list) or len(nodes) > MAX_NODES:
        raise ValueError(f"nodes must contain 0..{MAX_NODES} items")
    node_allowed = {
        "id", "title", "domain", "milestone_id", "sprint_id", "task_ref",
        "dependencies", "acceptance_ids", "weight", "estimate_hours",
        "required_gates", "scope_paths", "exclusions", "owner",
        "not_applicable_rationale", "blocker_note",
    }
    for idx, node in enumerate(nodes):
        ctx = f"nodes[{idx}]"
        _reject_extra(node, node_allowed, ctx)
        nid = node.get("id")
        if not isinstance(nid, str) or not ID_RE.fullmatch(nid):
            raise ValueError(f"{ctx}.id invalid")
        _check_safe_text(node.get("title"), f"{ctx}.title", 160)
        dom = node.get("domain")
        if type(dom) is not int or not 1 <= dom <= 20:
            raise ValueError(f"{ctx}.domain must be integer 1..20")
        if node.get("milestone_id") not in ms_ids:
            raise ValueError(f"{ctx}.milestone_id references unknown milestone")
        if node.get("sprint_id") is not None and node["sprint_id"] not in sprint_ids:
            raise ValueError(f"{ctx}.sprint_id references unknown sprint")
        if node.get("task_ref") is not None:
            if not isinstance(node["task_ref"], str) or not ID_RE.fullmatch(node["task_ref"]):
                raise ValueError(f"{ctx}.task_ref invalid")
        deps = node.get("dependencies")
        if not isinstance(deps, list) or len(deps) > 50 or any(not isinstance(d, str) or not ID_RE.fullmatch(d) for d in deps):
            raise ValueError(f"{ctx}.dependencies invalid")
        accs = node.get("acceptance_ids")
        if not isinstance(accs, list) or len(accs) > 30 or any(not isinstance(a, str) or not ACCEPT_RE.fullmatch(a) for a in accs):
            raise ValueError(f"{ctx}.acceptance_ids invalid")
        weight = node.get("weight")
        if type(weight) is not int or not 1 <= weight <= 100:
            raise ValueError(f"{ctx}.weight must be integer 1..100")
        est = node.get("estimate_hours")
        if est is not None:
            if type(est) not in (int, float) or isinstance(est, bool) or not 0 < float(est) <= 10000:
                raise ValueError(f"{ctx}.estimate_hours must be number (0, 10000]")
        for g in node.get("required_gates", []):
            if not isinstance(g, str) or not GATE_RE.fullmatch(g):
                raise ValueError(f"{ctx}.required_gates invalid")
        if len(node.get("required_gates", [])) > 20:
            raise ValueError(f"{ctx}.required_gates exceeds limit")
        for spath in node.get("scope_paths", []):
            _check_safe_rel_path(spath, f"{ctx}.scope_paths[]")
        if len(node.get("scope_paths", [])) > 30:
            raise ValueError(f"{ctx}.scope_paths exceeds limit")
        for ex in node.get("exclusions", []):
            _check_safe_text(ex, f"{ctx}.exclusions[]", 200)
        if len(node.get("exclusions", [])) > 20:
            raise ValueError(f"{ctx}.exclusions exceeds limit")
        for opt_field, limit in (("owner", 80), ("not_applicable_rationale", 300), ("blocker_note", 300)):
            if node.get(opt_field) is not None:
                _check_safe_text(node[opt_field], f"{ctx}.{opt_field}", limit)

    gates = data.get("required_gates")
    if not isinstance(gates, list) or len(gates) > 30 or any(not isinstance(g, str) or not GATE_RE.fullmatch(g) for g in gates):
        raise ValueError("roadmap.required_gates invalid")

    exclusions = data.get("exclusions")
    if not isinstance(exclusions, list) or len(exclusions) > 30:
        raise ValueError("roadmap.exclusions invalid")
    for ex in exclusions:
        _check_safe_text(ex, "roadmap.exclusions[]", 200)

    history = data.get("revision_history")
    if not isinstance(history, list) or not 1 <= len(history) <= 100:
        raise ValueError("roadmap.revision_history must contain 1..100 entries")
    for idx, entry in enumerate(history):
        ctx = f"revision_history[{idx}]"
        _reject_extra(
            entry,
            {"revision", "changed_utc", "summary", "denominator_weight_before", "denominator_weight_after"},
            ctx,
        )
        if type(entry.get("revision")) is not int or entry["revision"] < 1:
            raise ValueError(f"{ctx}.revision invalid")
        _check_safe_text(entry.get("changed_utc"), f"{ctx}.changed_utc", 40)
        _check_safe_text(entry.get("summary"), f"{ctx}.summary", 300)
        for wf in ("denominator_weight_before", "denominator_weight_after"):
            if type(entry.get(wf)) is not int or entry[wf] < 0:
                raise ValueError(f"{ctx}.{wf} invalid")
    if history[-1]["revision"] != rev:
        raise ValueError("Latest revision_history entry must match roadmap.revision")

    # Enforce DAG invariants
    graph = dependencies.validate_graph(data)
    return {
        "valid": True,
        "revision": rev,
        "milestones": len(milestones),
        "sprints": len(sprints),
        "nodes": graph["node_count"],
        "edges": graph["edge_count"],
        "eligible_planned_weight": eligible_planned_weight(data),
        "order": graph["order"],
    }


def load(root):
    """Safely load and validate .rar-ai/roadmap.json from project root, or return None if absent."""
    path = safe_path(Path(root), ROADMAP_REL)
    if not path.exists():
        return None
    raw = path.read_bytes()
    if len(raw) > MAX_ROADMAP_BYTES:
        raise Stop("Roadmap file exceeds 512 KB bound")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise Stop(f"Invalid roadmap JSON: {exc}") from None
    try:
        validate_roadmap(data)
    except (ValueError, dependencies.DependencyError) as exc:
        raise Stop(f"Invalid roadmap contract: {exc}") from None
    return data


def _require_clean_task_branch(root):
    return git.require_branch(root, clean=True)


def _seed_nodes_from_tasks(root):
    """Read existing .rar-ai/task-state/*.json to create initial reference nodes without duplicating task status."""
    task_dir = safe_path(Path(root), ".rar-ai/task-state", directory=True)
    if not task_dir.is_dir():
        return []
    nodes = []
    for f in sorted(task_dir.glob("*.json")):
        try:
            f = safe_path(Path(root), f".rar-ai/task-state/{f.name}")
            item = json.loads(f.read_text(encoding="utf-8"))
        except (Stop, OSError, ValueError):
            continue
        if not isinstance(item, dict):
            continue
        tid = item.get("id")
        if not isinstance(tid, str) or not ID_RE.fullmatch(tid):
            continue
        goal = str(item.get("goal") or f"Task {tid}").strip()[:150]
        if DENY_TEXT.search(goal) or URL_RE.search(goal):
            goal = f"Task {tid}"
        owner = item.get("owner")
        if not isinstance(owner, str) or len(owner) > 80 or DENY_TEXT.search(owner) or URL_RE.search(owner):
            owner = None
        nodes.append({
            "id": tid,
            "title": goal,
            "domain": 10,
            "milestone_id": "M1",
            "sprint_id": None,
            "task_ref": tid,
            "dependencies": [],
            "acceptance_ids": [f"ACC-{tid}"],
            "weight": 10,
            "estimate_hours": None,
            "required_gates": ["validation", "security"],
            "scope_paths": [],
            "exclusions": [],
            "owner": owner,
        })
    return nodes


def build_default_roadmap(root, *, project_id=None, name=None, repository=None, risk_tier="standard", seed_tasks=True):
    root_path = Path(root).resolve()
    manifest_path = safe_path(root_path, ".rar-ai/project.json")
    manifest = None
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            manifest = None

    raw_id = project_id or (manifest.get("name") if isinstance(manifest, dict) else None) or root_path.name
    clean_id = re.sub(r"[^a-zA-Z0-9._-]+", "-", str(raw_id)).strip("-") or "project"
    clean_name = name or (manifest.get("name") if isinstance(manifest, dict) else None) or root_path.name
    clean_repo = repository or f"local/{clean_id}"
    clean_risk = risk_tier or (manifest.get("risk") if isinstance(manifest, dict) else None) or "standard"
    if clean_risk not in ("standard", "high", "critical"):
        clean_risk = "standard"

    nodes = _seed_nodes_from_tasks(root_path) if seed_tasks else []
    weight_total = sum(n["weight"] for n in nodes)

    data = {
        "schema": 1,
        "project": {
            "id": clean_id[:64],
            "name": str(clean_name)[:120],
            "repository": clean_repo,
            "default_branch": "main",
            "risk_tier": clean_risk,
        },
        "revision": 1,
        "milestones": [
            {
                "id": "M1",
                "title": "Baseline & Initial Delivery",
                "order": 1,
                "description": "Opt-in roadmap baseline bound to verified task records and quality gates.",
                "target_scope": "Initial scoped engineering delivery",
                "exclusions": ["Unapproved production deployment"],
            }
        ],
        "sprints": [
            {
                "id": "S1",
                "title": "Sprint 1",
                "milestone_id": "M1",
                "goal": "Establish verified baseline and execute initial tasks",
                "order": 1,
                "status": "ACTIVE",
            }
        ],
        "nodes": nodes,
        "required_gates": ["validation", "security", "independent_review"],
        "exclusions": ["Automatic production deploy", "Unreviewed release authorization"],
        "revision_history": [
            {
                "revision": 1,
                "changed_utc": _now_utc(),
                "summary": "Initial opt-in roadmap v1 baseline",
                "denominator_weight_before": 0,
                "denominator_weight_after": weight_total,
            }
        ],
    }
    validate_roadmap(data)
    return data


def _digest_view(prepared):
    """Payload view bound by the preview digest. Wall-clock history stamps are
    excluded: they are regenerated on apply and would otherwise make every
    preview stale as soon as the clock moves to the next second."""
    view = json.loads(json.dumps(prepared))
    for entry in view.get("revision_history", []):
        if isinstance(entry, dict):
            entry.pop("changed_utc", None)
    return view


def plan_write(root, candidate, *, operation="roadmap-write", summary="Update roadmap"):
    """Preview creating or updating .rar-ai/roadmap.json with canonical digest binding."""
    root_path = Path(root).resolve()
    info = _require_clean_task_branch(root_path)
    existing = load(root_path)
    target = safe_path(root_path, ROADMAP_REL)

    prepared = json.loads(json.dumps(candidate))
    if existing is not None:
        before_w = eligible_planned_weight(existing)
        after_w = eligible_planned_weight(prepared)
        next_rev = existing["revision"] + 1
        prepared["revision"] = next_rev
        history = list(existing.get("revision_history", []))
        if len(history) >= 100:
            history = history[-99:]
        history.append({
            "revision": next_rev,
            "changed_utc": prepared["revision_history"][-1]["changed_utc"] if prepared.get("revision_history") else _now_utc(),
            "summary": summary[:300],
            "denominator_weight_before": before_w,
            "denominator_weight_after": after_w,
        })
        prepared["revision_history"] = history
    validation = validate_roadmap(prepared)
    payload_bytes = (json.dumps(prepared, indent=2, sort_keys=False) + "\n").encode("utf-8")
    existing_sha = artifacts.fingerprint({"existing": existing}) if existing is not None else "NONE"
    body = {
        "status": "PREVIEW",
        "operation": operation,
        "target": ROADMAP_REL,
        "head": info["head"],
        "branch": info["branch"],
        "existing_digest": existing_sha,
        "payload_sha256": artifacts.fingerprint({"payload": _digest_view(prepared)}),
        "validation": validation,
        "will_create": not target.exists(),
    }
    body["plan_digest"] = artifacts.fingerprint(body)
    return body, prepared, payload_bytes


def apply_write(root, candidate, *, expected_digest, writer, operation="roadmap-write", summary="Update roadmap"):
    """Apply a previewed roadmap write after checking exact digest, head, and clean task branch."""
    if not expected_digest:
        raise Stop("Exact preview --digest required for roadmap --apply")
    preview, prepared, payload_bytes = plan_write(root, candidate, operation=operation, summary=summary)
    if expected_digest != preview["plan_digest"]:
        raise Stop("Roadmap preview digest mismatch or stale state")
    target = safe_path(Path(root).resolve(), ROADMAP_REL)
    target.parent.mkdir(parents=True, exist_ok=True)
    writer(target, payload_bytes, create=not target.exists())
    preview["status"] = "APPLIED"
    preview["revision"] = prepared["revision"]
    return preview


def build_views(roadmap, projected_nodes):
    """Derive milestones, sprints, Kanban board, dependency timeline, and blockers from one model."""
    by_id = {n["id"]: n for n in projected_nodes}
    ms_list = sorted(roadmap.get("milestones", []), key=lambda m: (m["order"], m["id"]))
    sp_list = sorted(roadmap.get("sprints", []), key=lambda s: (s["order"], s["id"]))

    milestones_view = []
    for ms in ms_list:
        ms_nodes = [n for n in projected_nodes if n["milestone_id"] == ms["id"]]
        eligible = [n for n in ms_nodes if n["status"] != "NOT_APPLICABLE"]
        planned_w = sum(n["weight"] for n in eligible)
        verified_w = sum(n["weight"] for n in eligible if n["status"] == "VERIFIED_DONE")
        pct = round(100.0 * verified_w / planned_w, 1) if planned_w else None
        milestones_view.append({
            **ms,
            "node_ids": [n["id"] for n in ms_nodes],
            "node_count": len(ms_nodes),
            "verified_count": sum(1 for n in eligible if n["status"] == "VERIFIED_DONE"),
            "blocked_count": sum(1 for n in ms_nodes if n["status"] == "BLOCKED"),
            "planned_weight": planned_w,
            "verified_weight": verified_w,
            "verified_percent": pct,
        })

    sprints_view = []
    for sp in sp_list:
        sp_nodes = [n for n in projected_nodes if n.get("sprint_id") == sp["id"]]
        eligible = [n for n in sp_nodes if n["status"] != "NOT_APPLICABLE"]
        planned_w = sum(n["weight"] for n in eligible)
        verified_w = sum(n["weight"] for n in eligible if n["status"] == "VERIFIED_DONE")
        sprints_view.append({
            **sp,
            "node_ids": [n["id"] for n in sp_nodes],
            "node_count": len(sp_nodes),
            "verified_count": sum(1 for n in eligible if n["status"] == "VERIFIED_DONE"),
            "blocked_count": sum(1 for n in sp_nodes if n["status"] == "BLOCKED"),
            "planned_weight": planned_w,
            "verified_weight": verified_w,
            "verified_percent": round(100.0 * verified_w / planned_w, 1) if planned_w else None,
        })

    # Kanban columns derived strictly from projected status (no competing status store)
    columns = {
        "NOT_STARTED": [],
        "ACTIVE": [],
        "BLOCKED": [],
        "REVIEW": [],
        "VERIFIED_DONE": [],
        "STALE_OR_UNKNOWN": [],
    }
    for n in projected_nodes:
        st = n["status"]
        if st in columns:
            columns[st].append(n["id"])
        elif st in ("STALE", "UNKNOWN"):
            columns["STALE_OR_UNKNOWN"].append(n["id"])

    # Dependency-ordered timeline stages (no fabricated calendar dates)
    graph = dependencies.validate_graph(roadmap)
    stages = {}
    for nid in graph["order"]:
        d = graph["depth"][nid]
        stages.setdefault(d, []).append(nid)
    timeline = [
        {
            "stage": stage_idx,
            "label": f"Dependency Stage {stage_idx + 1}",
            "nodes": [by_id[nid] for nid in nids if nid in by_id],
        }
        for stage_idx, nids in sorted(stages.items())
    ]

    blockers = [
        {
            "node_id": n["id"],
            "title": n["title"],
            "status": n["status"],
            "reason": n.get("status_reason"),
            "direct_blockers": n.get("direct_blockers", []),
            "transitive_blockers": n.get("transitive_blockers", []),
            "blocker_note": n.get("blocker_note"),
        }
        for n in projected_nodes
        if n["status"] == "BLOCKED" or n.get("direct_blockers") or n.get("blocker_note")
    ]

    return {
        "milestones": milestones_view,
        "sprints": sprints_view,
        "kanban": columns,
        "timeline": timeline,
        "blockers": blockers,
        "note": "Milestones, sprints, Kanban, and dependency timeline are read-only projections of the single roadmap + observed evidence model; no calendar dates fabricated.",
    }
