"""Deterministic routing to existing engineering roles, not agent execution."""
import re
from .discovery import PROFILES, inspect_project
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
    return {"schema": 1, "status": "PROFILE_REVIEW_REQUIRED" if needs else "PLANNED",
            "profile": selected, "explicit_profile": profile is not None,
            "categories": [row[0] for row in matches] or ["development"],
            "domains": sorted(ds), "roles": sorted(rs), "risk": risk,
            "adapter": ADAPTERS[selected], "candidates": inv["candidates"],
            "required_gates": ["scope-review", "project-specific-tests", "checkpoint"] +
                              (["security-review", "data-integrity-review"] if risk != "standard" else []),
            "execution": "NOT_RUN", "note": "Deterministic recommendation only. No role/agent was executed; adapter support is limited to observed capabilities."}


def resource_recommendation(root, selected, raw):
    """Opt-in advisory layer; preserve existing roles and all execution gates."""
    from . import ai_resources, coordination
    try:
        data = ai_resources.parse_input(raw)
        folder = coordination.common_dir(root)
        # No claim is created here. A current claim or interrupted lock blocks
        # recommendations; remote or concurrent ownership must still be checked.
        conflict = ((folder / "rar-local-coordination.lock").exists()
                    or bool(coordination.records(folder))
                    or selected["status"] != "PLANNED")
        return ai_resources.recommend(selected["categories"], selected["risk"],
                                      conflict=conflict, **data)
    except (ValueError, TypeError, OSError, RecursionError):
        raise Stop("Invalid or unavailable AI resource input") from None
