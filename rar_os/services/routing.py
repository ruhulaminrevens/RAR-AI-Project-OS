"""Deterministic routing to existing engineering roles, not agent execution."""
import re
from .discovery import PROFILES, inspect_project
from . import design_actions
from ..core.paths import Stop

# Existing reviewed capabilities only. Detection is not execution support.
ADAPTERS = {p: {"profile": p, "tier": "guidance", "checks": []} for p in PROFILES}
ADAPTERS.update({
    "python": {"profile": "python", "tier": "limited", "checks": ["unittest"]},
    "flutter": {"profile": "flutter", "tier": "limited", "checks": ["analyze", "test"]},
    "static-web": {"profile": "static-web", "tier": "limited", "checks": ["local Chromium fixture"]},
    "node": {"profile": "node", "tier": "limited", "checks": ["native node:test plan"]},
    "php": {"profile": "php", "tier": "limited", "checks": ["tracked PHP lint", "explicit tests/smoke.php"]},
    "wordpress": {"profile": "wordpress", "tier": "limited", "checks": ["PHP lint only; WP integration separate"]},
    "financial-tally": {"profile": "financial-tally", "tier": "limited", "checks": ["synthetic ledger reconciliation only"]},
    "excel-mis": {"profile": "excel-mis", "tier": "limited", "checks": ["synthetic integer reconciliation only"]},
})
RULES = (
    ("requirements", r"\b(prd|requirements?|planning|roadmap)\b", (1, 8), ("project-manager", "architect")),
    ("architecture", r"\b(architecture|schema|database|migration|api|integration)\b", (3, 4, 5, 13), ("architect", "tech-lead")),
    ("design", r"\b(ui|ux|design|responsive|accessibility|interaction|visual)\b", (2, 14), ("ui-designer", "ux-designer", "qa-engineer")),
    ("security", r"\b(security|auth|authorization|authentication|secret|privacy|rls)\b", (4, 11, 14), ("security-engineer", "qa-engineer")),
    ("performance", r"\b(performance|speed|optimiz\w*|latency|cache|scalability)\b", (15, 16), ("speed-engineer", "tech-lead")),
    ("debug", r"\b(debug|bug|fix|regression|test|qa|verify)\b", (10, 14, 15), ("tech-lead", "qa-engineer")),
    ("release", r"\b(deploy\w*|release|build|ci|cd|rollback)\b", (17, 19), ("tech-lead", "qa-engineer", "project-manager")),
    ("reliability", r"\b(monitor\w*|incident|health|recovery|observability)\b", (18, 16), ("tech-lead", "speed-engineer")),
    ("content", r"\b(content|copy|seo|marketing|conversion|ai.search)\b", (7, 10), ("copywriter", "content-strategist", "seo-expert", "conversion-expert", "ai-search-expert")),
    ("continuity", r"\b(handover|context|agent|mcp|checkpoint|resume)\b", (6, 12, 20), ("project-manager", "tech-lead")),
    ("setup", r"\b(setup|scaffold|install|environment)\b", (9, 3), ("architect", "tech-lead")),
)
KINDS = ("development",) + tuple(x[0] for x in RULES)


def route(root, task, *, profile=None, kind=None, risk="standard", roles, domains):
    if not isinstance(task, str) or not 1 <= len(task) <= 2000:
        raise Stop("Task description must be 1..2000 characters")
    if risk not in {"standard", "high", "critical"} or kind not in (None, *KINDS):
        raise Stop("Invalid routing inputs")
    inv = inspect_project(root)
    matches = [row for row in RULES if (row[0] == kind if kind else re.search(row[1], task, re.I))]
    design_advice = design_actions.advise(task) if kind in (None, "design") else None
    if design_advice and not any(row[0] == "design" for row in matches):
        matches.append(next(row for row in RULES if row[0] == "design"))
    selected = profile or inv["recommended_profile"]
    if selected not in ADAPTERS:
        raise Stop("Unknown adapter profile")
    ds, rs = {6, 8, 10, 14, 20}, {"tech-lead", "qa-engineer"}
    for _, _, d, role in matches:
        ds.update(d)
        rs.update(role)
    if risk != "standard":
        ds.update((4, 11))
        rs.add("security-engineer")
    if risk == "critical":
        rs.add("project-manager")
    if not rs.issubset(roles) or not ds.issubset(domains):
        raise Stop("Existing role/domain catalog mismatch")
    needs = profile is None and inv["selection_required"]
    result = {"schema": 1, "status": "PROFILE_REVIEW_REQUIRED" if needs else "PLANNED",
            "profile": selected, "explicit_profile": profile is not None,
            "categories": [row[0] for row in matches] or ["development"],
            "domains": sorted(ds), "roles": sorted(rs), "risk": risk,
            "adapter": ADAPTERS[selected], "candidates": inv["candidates"],
            "required_gates": ["scope-review", "project-specific-tests", "checkpoint"] +
                              (["security-review", "data-integrity-review"] if risk != "standard" else []),
            "execution": "NOT_RUN", "note": "Deterministic recommendation only. No role/agent was executed; adapter support is limited to observed capabilities."}
    if design_advice is not None:
        result["design_workflow"] = design_advice
    return result


def resource_risk(root, risk):
    """Escalation-only risk floor for opt-in advice before selecting roles/gates."""
    from . import roadmap
    risks = ("standard", "high", "critical")
    rm = roadmap.load(root)
    return max((risk, rm["project"].get("risk_tier", "standard") if rm else "standard"), key=risks.index)


def resource_recommendation(root, selected, raw, *, node_id=None):
    """Opt-in advisory layer. Neither a claim nor permission to start or switch."""
    import json
    from . import ai_resources, ai_policy, coordination, quality, roadmap, progress
    from .context import sensitive
    from ..core.git import state, repository
    try:
        data = ai_resources.parse_input(raw)
        if node_id is not None and (not roadmap.ID_RE.fullmatch(node_id) or sensitive(node_id)):
            raise Stop("Invalid roadmap node ID")
        observed = state(root)
        folder = coordination.common_dir(root)
        lock = folder / "rar-local-coordination.lock"
        from ..core.paths import linked
        conflict = (linked(lock) or lock.exists() or bool(coordination.records(folder))
                    or selected["status"] != "PLANNED")
        # Include legacy active task pointers (which may not have a scoped claim).
        pointer = quality.read(root, ".rar-ai/active-task.json")
        if pointer is not None:
            item = json.loads(pointer)
            task_id = item.get("id") if isinstance(item, dict) else None
            if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", task_id):
                conflict = True
            else:
                body = quality.read(root, ".rar-ai/task-state/" + task_id + ".json")
                task = json.loads(body) if body is not None else None
                conflict = conflict or not isinstance(task, dict) or task.get("id") != task_id or task.get("state") not in ("DONE", "CANCELLED")
        rm = roadmap.load(root)
        projection = progress.project_progress(root, rm, max_age_seconds=3600) if rm is not None else None
        readiness = ai_policy.roadmap_readiness(projection, node_id, observed["head"])
        if rm is not None and not rm["project"]["repository"].startswith("local/"):
            try:
                matches_repo = repository(root).casefold() == rm["project"]["repository"].casefold()
            except Stop:
                matches_repo = False
            if not matches_repo:
                readiness = "PROJECTION_UNVERIFIED"
        if rm is not None and node_id:
            node = next((n for n in rm["nodes"] if n["id"] == node_id), None)
            if node:
                # Any existing referenced task, or matching node/task ID, requires review/resume.
                ref = node.get("task_ref") or node["id"]
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", ref):
                    conflict = conflict or bool(node.get("task_ref"))
                elif quality.read(root, ".rar-ai/task-state/" + ref + ".json") is not None:
                    conflict = True
        conflict = conflict or linked(lock) or lock.exists() or bool(coordination.records(folder)) or state(root) != observed
        risks = ("standard", "high", "critical")
        effective_risk = max((selected["risk"], rm["project"].get("risk_tier", "standard") if rm else "standard"), key=risks.index)
        # A changed risk floor must not leave previously selected roles/gates weaker.
        conflict = conflict or effective_risk != selected["risk"]
        report = ai_resources.recommend(selected["categories"], effective_risk,
                                        conflict=conflict, readiness=readiness, **data)
        report["risk"] = effective_risk
        report["roadmap_binding"] = {"node_id": node_id, "revision": rm["revision"] if rm else None,
                                     "observed_head": observed["head"], "review_required": True}
        return report
    except (ValueError, TypeError, OSError, RecursionError):
        raise Stop("Invalid or unavailable AI resource input") from None
