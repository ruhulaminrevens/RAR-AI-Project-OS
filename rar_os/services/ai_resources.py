"""Local, advisory AI resource routing. Never runs providers or grants permission."""
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from . import ai_policy

# Names are user-configurable aliases, not verified provider API identifiers.
DEFAULT_MODELS = [
    {"id": "gemini-neon", "pool": "antigravity-gemini", "tier": "advanced", "included": False},
    {"id": "gemini-carbon", "pool": "antigravity-gemini", "tier": "standard", "included": False},
    {"id": "gemini-hydrogen", "pool": "antigravity-gemini", "tier": "light", "included": False},
    {"id": "claude-opus", "pool": "antigravity-claude-gpt", "tier": "advanced", "included": False},
    {"id": "chatgpt", "pool": "chatgpt-separate", "tier": "advanced", "included": False},
    {"id": "codex", "pool": "codex-separate", "tier": "advanced", "included": False},
]
TIERS = {"light": 0, "standard": 1, "advanced": 2}
# RAR policy thresholds, not provider-published limits. All percentages remaining.
MINIMUM = {"light": 10, "standard": 20, "advanced": 40}
ID = re.compile(r"[a-z][a-z0-9-]{0,63}")
WINDOWS = {"short": 1800, "weekly": 86400}


def _require(ok):
    if not ok:
        raise ValueError("Invalid AI resource input")


def _id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def _utc(value):
    _require(isinstance(value, str))
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise ValueError("Invalid UTC observation") from None


def _models(models):
    _require(type(models) is list and 0 < len(models) <= 64)
    seen = set()
    for m in models:
        _require(type(m) is dict and {"id", "pool", "tier", "included"} <= set(m) <= {"id", "pool", "tier", "included", "provider"})
        _require("provider" not in m or _id(m["provider"]))
        _require(_id(m["id"]) and _id(m["pool"]) and m["id"] not in seen)
        _require(isinstance(m["tier"], str) and m["tier"] in TIERS and type(m["included"]) is bool)
        seen.add(m["id"])
    return models


def classify(categories, risk):
    _require(risk in ("standard", "high", "critical"))
    _require(type(categories) is list and 0 < len(categories) <= 32 and all(_id(c) for c in categories))
    kinds = set(categories)
    if risk != "standard" or kinds & {"architecture", "security", "release", "reliability"}:
        return "advanced"
    if kinds <= {"content", "continuity"}:
        return "light"
    return "standard"


def recommend(categories, risk, observations, *, models=None, now=None, conflict=False, policy=None, readiness="NOT_CONFIGURED"):
    """Pure recommendation. Claims, task contracts and provider controls remain authoritative.

    A fresh manual observation and explicit included-cost confirmation are both required.
    Unknown/future/stale meters never qualify. No reset or consumption is predicted.
    """
    models = _models(DEFAULT_MODELS if models is None else models)
    policy = ai_policy.settings(policy)
    tier = max((classify(categories, risk), policy["minimum_effort"]), key=TIERS.get)
    _require(readiness in ("NOT_CONFIGURED", "READY_FOR_REVIEW", "NODE_REQUIRED", "NODE_UNAVAILABLE",
                           "PROJECTION_UNVERIFIED", "EXISTING_WORK_OR_REVIEW", "DEPENDENCIES_UNVERIFIED"))
    _require(type(conflict) is bool and type(observations) is dict and len(observations) <= 64)
    now = datetime.now(timezone.utc) if now is None else now
    _require(isinstance(now, datetime) and now.tzinfo is not None and now.utcoffset().total_seconds() == 0)
    pools = {}
    for pool, windows in observations.items():
        _require(_id(pool) and type(windows) is dict and set(windows) <= set(WINDOWS))
        for window, row in windows.items():
            _require(type(row) is dict and set(row) == {"remaining", "observed_utc"})
            remaining = row["remaining"]
            _require(remaining is None or type(remaining) is int and 0 <= remaining <= 100)
            observed = _utc(row["observed_utc"])
            age = (now - observed).total_seconds()
            status = "UNKNOWN" if remaining is None else "FUTURE" if age < 0 else "STALE" if age > WINDOWS[window] else "FRESH"
            pools.setdefault(pool, {})[window] = {"status": status, "remaining": remaining, "observed_utc": row["observed_utc"]}
    for m in models:
        p = pools.setdefault(m["pool"], {})
        for w in WINDOWS:
            p.setdefault(w, {"status": "UNKNOWN", "remaining": None, "observed_utc": None})
    rows = []
    for m in models:
        windows = pools[m["pool"]].values()
        fresh = all(w["status"] == "FRESH" for w in windows)
        limiting = min(w["remaining"] for w in windows) if fresh else None
        reasons = []
        if conflict:
            reasons.append("ACTIVE_WORK_CONFLICT")
        if readiness not in ("NOT_CONFIGURED", "READY_FOR_REVIEW"):
            reasons.append("ROADMAP_" + readiness)
        if not m["included"]:
            reasons.append("COST_NOT_CONFIRMED")
        if not fresh:
            reasons.append("QUOTA_UNKNOWN_OR_STALE")
        elif limiting < MINIMUM[tier]:
            reasons.append("QUOTA_BELOW_TASK_THRESHOLD")
        if TIERS[m["tier"]] < TIERS[tier]:
            reasons.append("INSUFFICIENT_TIER")
        rows.append({"id": m["id"], "pool": m["pool"], "tier": m["tier"], "provider": m.get("provider"), "remaining": limiting,
                     "eligible": not reasons, "reasons": reasons})
    eligible = ai_policy.rank_models(rows, categories, policy)
    checkpoint = conflict or not eligible or any(m["remaining"] is not None and m["remaining"] <= 15 for m in rows)
    if eligible and eligible[0]["remaining"] <= MINIMUM[tier] + 10:
        checkpoint = True
    budget = ai_policy.resource_plan(eligible, tier, checkpoint, policy)
    return {"schema": 1, "status": "REVIEW_RECOMMENDATION" if eligible else "HOLD",
            "effort": tier, "pools": pools, "models": rows,
            "recommended": eligible[0]["id"] if eligible else None,
            "checkpoint_required": checkpoint, "roadmap_readiness": readiness,
            **budget, "budget_kind": "utf8-bytes", "review_only": True,
            "execution": "NOT_RUN", "switch_authorized": False, "release_authorized": False,
            "next": "Preserve verified checkpoint; refresh quota or resolve conflicts" if not eligible else
                    "Review recommendation, verify task ownership and provider permission before manual resume"}


def load_input(path):
    with Path(path).open("rb") as f:
        raw = f.read(65537)
    return parse_input(raw)


def parse_input(raw):
    _require(isinstance(raw, bytes) and len(raw) <= 65536)
    def unique(pairs):
        out = dict(pairs)
        _require(len(out) == len(pairs))
        return out
    data = json.loads(raw, object_pairs_hook=unique)
    _require(type(data) is dict and set(data) <= {"observations", "models", "policy"} and "observations" in data)
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Explicit local quota observation JSON")
    parser.add_argument("--category", action="append", required=True)
    parser.add_argument("--risk", choices=("standard", "high", "critical"), default="standard")
    parser.add_argument("--conflict", action="store_true", help="Known active-work conflict")
    args = parser.parse_args(argv)
    try:
        data = load_input(args.input)
        result = recommend(args.category, args.risk, conflict=args.conflict, **data)
    except (ValueError, OSError, TypeError, RecursionError):
        parser.exit(2, "Invalid or unavailable AI resource input\n")
    print(json.dumps(result, indent=2))
    return 0 if result["recommended"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
