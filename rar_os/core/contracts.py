"""T300: strict contract validation and binding, NOT an authorization engine.

The small schema interpreter supports only the keywords used by our bundled
schemas. It is not a general JSON Schema validator. No subprocess/network/Git
operations, credential lookup, approval issuance or runtime dispatch occur here.
"""
import hashlib
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
KINDS = {"plan", "approval", "result"}
EXTERNAL = {"stage", "deploy", "migrate", "recover", "publish"}
KEYWORDS = {"$schema", "title", "type", "properties", "required",
            "additionalProperties", "items", "minItems", "maxItems", "enum",
            "const", "minimum", "maximum", "minLength", "maxLength", "pattern"}
WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL",
                    *("COM" + str(i) for i in range(1, 10)),
                    *("LPT" + str(i) for i in range(1, 10))}


class ContractError(ValueError):
    """Contract rejected. Error messages never include supplied field values."""


def reject(field, reason):
    raise ContractError(f"{field}: {reason}")


def _validate(value, rule, field):
    if set(rule) - KEYWORDS:
        reject(field, "unsupported schema keyword")
    types = rule["type"]
    if isinstance(types, str):
        types = [types]
    matches = {"object": lambda: type(value) is dict,
               "array": lambda: type(value) is list,
               "integer": lambda: type(value) is int,
               "string": lambda: type(value) is str,
               "boolean": lambda: type(value) is bool,
               "null": lambda: value is None}
    if not any(matches[t]() for t in types):
        reject(field, "wrong type")
    if "enum" in rule and value not in rule["enum"]:
        reject(field, "unknown enum value")
    if "const" in rule and value != rule["const"]:
        reject(field, "unsupported schema version")
    if type(value) is dict:
        properties = rule["properties"]
        if set(value) != set(rule["required"]) or set(value) - set(properties):
            reject(field, "missing or unexpected fields")
        for key, sub in properties.items():
            _validate(value[key], sub, field + "." + key)
    elif type(value) is list:
        if not rule.get("minItems", 0) <= len(value) <= rule.get("maxItems", 64):
            reject(field, "array length outside bounds")
        for item in value:
            _validate(item, rule["items"], field + "[]")
    elif type(value) is str:
        if not rule.get("minLength", 0) <= len(value) <= rule.get("maxLength", 1024):
            reject(field, "string length outside bounds")
        if any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value):
            reject(field, "control or invalid Unicode character")
        if "pattern" in rule and not re.fullmatch(rule["pattern"], value):
            reject(field, "invalid format")
    elif type(value) is int:
        if not rule.get("minimum", value) <= value <= rule.get("maximum", value):
            reject(field, "number outside bounds")


def _path(value, field):
    if value == ".":
        return
    for part in value.split("/"):
        if (part in (".", "..") or part.casefold() == ".git"
                or part.endswith(".") or part.split(".")[0].upper() in WINDOWS_RESERVED):
            reject(field, "unsafe portable relative path")
    # Actual filesystem resolution, symlinks and reparse points are T301.
    # This is a lexical check only.


def _unique(values, field):
    if len(values) != len(set(values)):
        reject(field, "duplicate entries")


def _time(value, field):
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        reject(field, "invalid UTC calendar timestamp")


def _required(plan):
    action = plan["action"]
    grants = {"local-execution"}
    if action in EXTERNAL:
        grants.add("external-write")
    if plan["environment"]["kind"] == "production":
        grants.add("production")
        if action not in {"inspect", "deploy", "migrate", "recover"}:
            reject("plan.action", "production action outside contract")
    if action == "install":
        grants.add("dependency-install")
    if action == "migrate":
        grants.add("migration")
    if action == "recover":
        grants.add("recovery")
    if action in {"publish", "deploy"}:
        grants.add("release")
    if action == "stage" and plan["environment"]["kind"] != "staging":
        reject("plan.environment", "stage requires staging target")
    if action == "deploy" and plan["environment"]["kind"] not in {"staging", "production"}:
        reject("plan.environment", "deploy requires staging or production target")
    return grants


def validate(kind, value):
    """Check structural and semantic contract invariants; returns None.

    Contract data is untrusted. No validated object constitutes permission to run.
    """
    if kind not in KINDS:
        reject("contract", "unknown kind")
    rule = json.loads((SCHEMAS / (kind + ".v1.json")).read_text(encoding="utf-8"))
    _validate(value, rule, kind)
    if kind == "plan":
        _path(value["cwd"], "plan.cwd")
        for path in value["scope"]:
            _path(path, "plan.scope")
        _unique(value["scope"], "plan.scope")
        _unique(value["required_approvals"], "plan.required_approvals")
        _unique(value["environment"]["permissions"], "plan.environment.permissions")
        if not _required(value).issubset(value["required_approvals"]):
            reject("plan.required_approvals", "mandatory grants missing")
    elif kind == "approval":
        for path in value["scope"]:
            _path(path, "approval.scope")
        _unique(value["scope"], "approval.scope")
        _unique(value["grants"], "approval.grants")
        issued = _time(value["issued_utc"], "approval.issued_utc")
        expires = _time(value["expires_utc"], "approval.expires_utc")
        if not timedelta(0) < expires - issued <= timedelta(hours=24):
            reject("approval.expires_utc", "invalid approval lifetime")
    else:
        started = _time(value["started_utc"], "result.started_utc")
        ended = _time(value["ended_utc"], "result.ended_utc")
        if ended < started:
            reject("result.ended_utc", "end before start")
        for ref in value["evidence"]:
            _path(ref["path"], "result.evidence.path")
            if ref["path"] == ".":
                reject("result.evidence.path", "expected a file reference")
        _unique([ref["path"] for ref in value["evidence"]], "result.evidence")
        _unique([v["name"] for v in value["tool_versions"]], "result.tool_versions")
        if value["status"] == "PASS" and value["exit_code"] != 0:
            reject("result.exit_code", "PASS requires exit code zero")
        if value["status"] in {"NOT_RUN", "BLOCKED", "SKIPPED", "NOT_APPLICABLE"} and value["exit_code"] is not None:
            reject("result.exit_code", "unexecuted result must have null exit code")
        if value["status"] == "FAIL" and value["exit_code"] == 0:
            reject("result.exit_code", "FAIL cannot report exit zero")
        if value["status"] != "PASS" and not value["limitations"]:
            reject("result.limitations", "non-pass requires a reason")


def canonical_plan_digest(plan):
    """SHA-256 of validated canonical JSON (sorted keys, compact, UTF-8)."""
    validate("plan", plan)
    data = json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def check_approval_binding(plan, approval, *, repository, head, environment_id,
                           environment_kind, now):
    """Check a claimed approval's content against trusted caller observations.

    Returns None on matching data only. Does NOT authenticate actor/source,
    grant authority, consume/revoke an approval, verify Git or execute code.
    Future policy must verify actual host authorization independently.
    """
    fingerprint = canonical_plan_digest(plan)
    validate("approval", approval)
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() != timedelta(0):
        reject("now", "trusted UTC datetime required")
    if (plan["repository"], plan["expected_head"], plan["environment"]["id"],
            plan["environment"]["kind"]) != (repository, head, environment_id, environment_kind):
        reject("plan", "observed repository/head/target mismatch")
    expected = (fingerprint, repository, head, environment_id, environment_kind,
                plan["action"], plan["scope"], plan["required_approvals"])
    actual = tuple(approval[k] for k in ("plan_digest", "repository", "expected_head",
                   "environment_id", "environment_kind", "permitted_action", "scope", "grants"))
    if actual != expected:
        reject("approval", "plan binding or scope/grants mismatch")
    if not _time(approval["issued_utc"], "approval.issued_utc") <= now < _time(approval["expires_utc"], "approval.expires_utc"):
        reject("approval", "approval not current")


def check_result_binding(plan, result):
    """Check evidence identity only; no proof of execution or artifact contents."""
    fingerprint = canonical_plan_digest(plan)
    validate("result", result)
    if (result["plan_id"], result["plan_digest"], result["repository"], result["observed_head"],
            result["environment_id"]) != (plan["plan_id"], fingerprint, plan["repository"],
                                          plan["expected_head"], plan["environment"]["id"]):
        reject("result", "plan/head/target binding mismatch")
