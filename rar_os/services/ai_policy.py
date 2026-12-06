"""Conservative, provider-neutral resource policy; no execution or quota prediction."""
import re

TIERS = {"light": 0, "standard": 1, "advanced": 2}
DEFAULT_PREFERENCES = {
    "security": ["claude-opus", "chatgpt", "codex", "gemini-neon"],
    "architecture": ["chatgpt", "gemini-neon", "claude-opus", "codex"],
    "requirements": ["chatgpt", "gemini-carbon"],
    "continuity": ["chatgpt", "gemini-hydrogen"],
    "development": ["gemini-neon", "gemini-carbon", "codex"],
    "debug": ["gemini-carbon", "codex", "gemini-neon"],
    "design": ["gemini-carbon", "chatgpt", "codex"],
    "performance": ["codex", "gemini-carbon", "gemini-neon"],
    "release": ["chatgpt", "codex", "claude-opus"],
    "reliability": ["codex", "chatgpt", "gemini-neon"],
    "setup": ["gemini-carbon", "codex"],
    "content": ["gemini-hydrogen", "chatgpt"],
}
ROLE_PRIORITY = tuple(DEFAULT_PREFERENCES)
ID = re.compile(r"[a-z][a-z0-9-]{0,63}")


def _check(ok):
    if not ok:
        raise ValueError("Invalid AI resource policy")


def _id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def settings(policy=None):
    if policy is None:
        policy = {}
    _check(type(policy) is dict and set(policy) <= {"minimum_effort", "preferences", "context_limit_bytes", "review_slots", "allow_high_resource"})
    result = {"minimum_effort": "light", "preferences": DEFAULT_PREFERENCES,
              "context_limit_bytes": 64000, "review_slots": 0, "allow_high_resource": False}
    result.update(policy)
    _check(isinstance(result["minimum_effort"], str) and result["minimum_effort"] in TIERS)
    _check(type(result["context_limit_bytes"]) is int and 1000 <= result["context_limit_bytes"] <= 64000)
    _check(type(result["review_slots"]) is int and 0 <= result["review_slots"] <= 2)
    _check(type(result["allow_high_resource"]) is bool)
    custom = result["preferences"]
    _check(type(custom) is dict and len(custom) <= 32)
    for category, ids in custom.items():
        _check(_id(category) and type(ids) is list and len(ids) <= 64 and all(_id(i) for i in ids))
        _check(len(ids) == len(set(ids)))
    result["preferences"] = {**DEFAULT_PREFERENCES, **custom}
    return result


def rank_models(rows, categories, policy):
    """Lowest sufficient capability tier first, then task preference, then quota."""
    order = [c for c in ROLE_PRIORITY if c in categories] + sorted(set(categories) - set(ROLE_PRIORITY))
    preferences = policy["preferences"]
    def key(row):
        ranks = tuple(preferences.get(c, []).index(row["id"]) if row["id"] in preferences.get(c, []) else 65 for c in order)
        return (TIERS[row["tier"]], ranks, -row["remaining"], row["id"])
    return sorted((row for row in rows if row["eligible"]), key=key)


def resource_plan(eligible, effort, checkpoint, policy):
    """Budget recommendations only, with no inferred quota consumption or tokenizer."""
    if not eligible:
        return {"fallbacks": [], "same_pool_alternatives": [], "context_budget_bytes": min(4000, policy["context_limit_bytes"]),
                "subagent_budget": 0, "review_candidates": [], "turbo_recommended": False}
    primary = eligible[0]
    distinct = []
    seen = {primary["pool"]}
    for row in eligible[1:]:
        if row["pool"] not in seen:
            distinct.append(row)
            seen.add(row["pool"])
    same = [row["id"] for row in eligible[1:] if row["pool"] == primary["pool"]]
    quota = primary["remaining"]
    base = {"light": 8000, "standard": 16000, "advanced": 32000}[effort]
    cap = min(base, 8000 if quota < 40 else 16000 if quota < 70 else base, policy["context_limit_bytes"])
    # A checkpoint is a safe boundary, not permission to start or switch models.
    if checkpoint:
        cap = min(cap, 8000)
    reviewers = []
    if effort == "advanced" and quota >= 80 and not checkpoint:
        reviewers = [m["id"] for m in distinct if m["tier"] == "advanced" and m["remaining"] >= 80][:policy["review_slots"]]
    return {"fallbacks": [m["id"] for m in distinct], "same_pool_alternatives": same,
            "context_budget_bytes": cap, "subagent_budget": len(reviewers), "review_candidates": reviewers,
            "turbo_recommended": bool(policy["allow_high_resource"] and effort == "advanced" and quota >= 90 and not checkpoint)}


def roadmap_readiness(projection, node_id, observed_head):
    """New-work advisory gate. Never treats ACTIVE, REVIEW or stale evidence as new work."""
    if projection is None:
        return "NOT_CONFIGURED" if node_id is None else "NODE_UNAVAILABLE"
    if not node_id:
        return "NODE_REQUIRED"
    if projection.get("head") != observed_head or not observed_head or projection.get("dirty") is not False:
        return "PROJECTION_UNVERIFIED"
    nodes = [node for node in projection.get("nodes", []) if node.get("id") == node_id]
    if len(nodes) != 1:
        return "NODE_UNAVAILABLE"
    node = nodes[0]
    if node.get("status") != "NOT_STARTED":
        return "EXISTING_WORK_OR_REVIEW"
    if node_id not in projection.get("ready_frontier", {}).get("ready_nodes", []) or node.get("unmet_dependencies") != []:
        return "DEPENDENCIES_UNVERIFIED"
    return "READY_FOR_REVIEW"
