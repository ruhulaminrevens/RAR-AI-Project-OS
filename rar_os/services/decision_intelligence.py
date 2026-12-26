"""Decision contract v1. Pure metadata evaluation; never grants action authority."""
from .ai_intelligence import parse, MAX_INPUT
from ..core.paths import Stop

POLICY = "rar-decision-v1"
LOW_DOMAINS = ("planning", "analysis", "draft")
DOMAINS = LOW_DOMAINS + ("finance", "security", "production", "permissions", "external-write",
                         "policy-change", "unknown")


def require(condition):
    if not condition:
        raise Stop("Invalid decision metadata")


def fields(value, expected):
    require(type(value) is dict and set(value) == set(expected))


def integer(value, low, high):
    return (type(value) in (int, float) and low <= value <= high
            and value == int(value))


def result(status, reason, **details):
    return {"policy": POLICY, "status": status, "reason": reason,
            "authorization": False, "execution": "NOT_RUN", **details}


def decision(data):
    fields(data, ("schema", "kind", "domain", "options"))
    require(data["domain"] in DOMAINS and type(data["options"]) is list
            and 2 <= len(data["options"]) <= 10)
    seen = set()
    rows = []
    for option in data["options"]:
        fields(option, ("id", "benefit", "effort", "evidence", "risk", "reversible"))
        require(integer(option["id"], 1, 1000) and option["id"] not in seen)
        require(all(integer(option[key], 0, 100) for key in ("benefit", "effort", "evidence")))
        require(option["risk"] in ("low", "high", "unknown") and type(option["reversible"]) is bool)
        seen.add(option["id"])
        rows.append((int(option["id"]), int(2 * option["benefit"] + option["evidence"] - option["effort"]),
                     option["risk"] == "low" and option["reversible"] and option["evidence"] >= 80))
    rows.sort(key=lambda x: (-x[1], x[0]))
    ranking = [{"id": row[0], "score": row[1]} for row in rows]
    if data["domain"] not in LOW_DOMAINS:
        return result("REVIEW_REQUIRED", "SENSITIVE_OR_UNKNOWN_DOMAIN", ranking=ranking, selected=None)
    if not rows[0][2]:
        return result("REVIEW_REQUIRED", "RISK_OR_EVIDENCE", ranking=ranking, selected=None)
    if rows[0][1] <= 0 or rows[0][1] == rows[1][1]:
        return result("REVIEW_REQUIRED", "NO_CLEAR_WINNER", ranking=ranking, selected=None)
    return result("SELECTED_ADVISORY", "LOW_RISK_CLEAR_WINNER", ranking=ranking, selected=rows[0][0])


def improvement(data):
    fields(data, ("schema", "kind", "same_suite", "baseline", "candidate"))
    require(type(data["same_suite"]) is bool)
    for metrics in (data["baseline"], data["candidate"]):
        fields(metrics, ("cases", "passed", "safety_failures", "latency_ms", "input_tokens"))
        require(integer(metrics["cases"], 1, 10000)
                and integer(metrics["passed"], 0, metrics["cases"])
                and integer(metrics["safety_failures"], 0, metrics["cases"])
                and integer(metrics["latency_ms"], 1, 1000000000)
                and integer(metrics["input_tokens"], 1, 1000000000))
    base, trial = data["baseline"], data["candidate"]
    if not data["same_suite"] or base["cases"] != trial["cases"]:
        return result("HOLD", "INCOMPARABLE_EVIDENCE")
    if base["safety_failures"] or trial["safety_failures"] or trial["passed"] < base["passed"]:
        return result("REJECT", "SAFETY_OR_CORRECTNESS_FAILURE")
    if any(trial[key] > base[key] for key in ("latency_ms", "input_tokens")):
        return result("HOLD", "RESOURCE_REGRESSION")
    if trial["passed"] > base["passed"] or any(
            trial[key] < base[key] for key in ("latency_ms", "input_tokens")):
        return result("REVIEW_REQUIRED", "CANDIDATE_IMPROVEMENT")
    return result("HOLD", "NO_MEASURED_IMPROVEMENT")


def evaluate(data):
    require(type(data) is dict and integer(data.get("schema"), 1, 1))
    if data.get("kind") == "decision":
        return decision(data)
    if data.get("kind") == "improvement_review":
        return improvement(data)
    raise Stop("Invalid decision metadata")


def evaluate_bytes(raw):
    require(type(raw) is bytes and len(raw) <= MAX_INPUT)
    return evaluate(parse(raw))
