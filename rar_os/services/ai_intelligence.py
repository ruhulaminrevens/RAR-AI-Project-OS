"""Offline, metadata-only review adapters for optional AI intelligence tools.

No provider calls, subprocesses, imports of upstream packages, hooks, persistence
or policy enforcement outside this process. User attestations are not proof.
"""
import json
import re

from ..core.paths import Stop
from .context import sensitive

REFERENCES = (
    ("omniroute","cheaper-inference/OmniRoute","07c070231e2c6dd7229b9a2a55bbb17ee395755e","MIT","provider-routing"),
    ("claude-mem","thedotmack/claude-mem","eef59132bbe0665bed1629763e57292bd2bed9b3","Apache-2.0","memory"),
    ("headroom","headroomlabs-ai/headroom","5bb695a68a4775f595914b26ad1a0971eb2939d6","Apache-2.0","compression"),
    ("task-observer","rebelytics/one-skill-to-rule-them-all","407f62489d7553c67e7579c4f16ecd20f05371c2","CC-BY-4.0","learning"),
)
REFS = {row[0]: row[2] for row in REFERENCES}
COMMON = ("source_reviewed", "license_reviewed", "owner_authorized",
          "zero_extra_cost", "synthetic_pilot_reviewed", "no_sensitive_data",
          "retention_reviewed")
CONTROLS = {
    "omniroute": ("provider_terms_reviewed", "provider_retention_reviewed",
                  "paid_routes_disabled", "fallback_disabled", "logging_disabled",
                  "telemetry_disabled", "provider_allowlist_verified"),
    "claude-mem": ("network_disabled", "cloud_sync_disabled", "telemetry_disabled",
                   "screenshots_disabled", "automatic_capture_disabled",
                   "local_observer_verified", "project_isolated", "checkpoint_verified",
                   "trial_disabled", "deletion_tested"),
    "headroom": ("network_disabled", "cache_isolated", "retrieval_tested",
                 "critical_context_preserved", "learning_disabled", "telemetry_disabled",
                 "deletion_tested"),
    "task-observer": ("network_disabled", "project_isolated", "proposal_only",
                      "human_review_required", "protected_rules_unchanged",
                      "auto_apply_disabled", "hooks_disabled", "checkpoint_verified"),
}
CLASSES = ("public", "synthetic", "private", "office", "client", "financial",
           "customer", "credential", "unknown")
ALIAS = re.compile(r"[a-z][a-z0-9-]{0,63}")
SHA = re.compile(r"[a-f0-9]{40}")
MAX_INPUT = 16384


def _require(ok):
    if not ok:
        raise Stop("Invalid AI intelligence metadata; no content accepted")


def _match(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def parse(raw):
    _require(type(raw) is bytes and len(raw) <= MAX_INPUT)

    def unique(pairs):
        result = dict(pairs)
        _require(len(pairs) == len(result))
        return result

    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise Stop("Invalid AI intelligence metadata JSON") from None


def status():
    return {"schema": 1, "status": "NOT_CONFIGURED",
            "tools": [{"id": name, "repository": repo, "revision": rev,
                       "license": lic, "purpose": purpose, "execution": "NOT_RUN",
                       "status": "REFERENCE_ONLY"}
                      for name, repo, rev, lic, purpose in REFERENCES],
            "network": False, "writes": False, "authorization": False,
            "note": "Optional reference pins and local review adapters only; no upstream runtime installed or verified."}


def preflight(data, observed):
    """Fail closed on unknown/restricted classification, stale state or missing controls.

    Positive output means eligible for manual review only. No action or transfer.
    """
    _require(type(data) is dict)
    tool = data.get("tool")
    _require(isinstance(tool, str) and tool in REFS)
    fields = {"schema", "tool", "classification", "revision", "head", "controls"}
    if tool == "omniroute":
        fields |= {"provider", "allowlist"}
    _require(set(data) == fields and type(data["schema"]) is int and data["schema"] == 1)
    _require(isinstance(data["classification"], str) and data["classification"] in CLASSES)
    _require(_match(SHA, data["revision"]) and _match(SHA, data["head"]))
    flags = data["controls"]
    required = COMMON + CONTROLS[tool]
    _require(type(flags) is dict and set(flags) <= set(required)
             and all(type(value) is bool for value in flags.values()))
    reasons = []
    if data["classification"] not in ("public", "synthetic"):
        reasons.append("RESTRICTED_OR_UNKNOWN_DATA")
    if data["revision"] != REFS[tool]:
        reasons.append("REFERENCE_REVISION_MISMATCH")
    if data["head"] != observed.get("head") or observed.get("dirty") is not False:
        reasons.append("STALE_OR_DIRTY_CHECKPOINT")
    reasons.extend("CONTROL_UNCONFIRMED:" + name for name in required if flags.get(name) is not True)
    if tool == "omniroute":
        allowlist = data["allowlist"]
        _require(type(allowlist) is list and len(allowlist) <= 32
                 and all(_match(ALIAS, x) and not sensitive(x) for x in allowlist)
                 and len(set(allowlist)) == len(allowlist))
        _require(_match(ALIAS, data["provider"]) and not sensitive(data["provider"]))
        if data["provider"] not in allowlist:
            reasons.append("PROVIDER_NOT_ALLOWLISTED")
    return {"schema": 1, "tool": tool,
            "status": "HOLD" if reasons else "MANUAL_REVIEW_ONLY",
            "reasons": reasons, "execution": "NOT_RUN",
            "network": False, "writes": False, "authorization": False,
            "note": "Self-reported metadata, not evidence of actual controls; no provider or plugin action permitted by this result."}


def _encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def benchmark():
    """Local deterministic lossless record-deduplication demo, not Headroom or a tokenizer."""
    records = [{"kind": "synthetic", "message": "Repeated fixture line", "level": "INFO"} for _ in range(128)]
    records.insert(67, {"kind": "synthetic", "message": "FATAL fixture marker", "level": "ERROR"})
    unique, indices, lookup = [], [], {}
    for row in records:
        key = _encode(row)
        if key not in lookup:
            lookup[key] = len(unique)
            unique.append(row)
        indices.append(lookup[key])
    encoded = _encode({"records": unique, "indices": indices})
    decoded = json.loads(encoded)
    restored = [decoded["records"][index] for index in decoded["indices"]]
    original = _encode(records)
    same = _encode(restored) == original
    return {"schema": 1, "status": "PASS" if same else "FAIL",
            "kind": "RAR_SYNTHETIC_LOSSLESS_DEDUP",
            "original_bytes": len(original), "encoded_bytes": len(encoded),
            "bytes_saved": len(original) - len(encoded), "roundtrip_exact": same,
            "critical_marker_preserved": restored[67] == records[67],
            "upstream_headroom": "NOT_RUN", "token_savings": None,
            "note": "Synthetic byte measurement only; no inference, real data, or provider token benchmark."}
