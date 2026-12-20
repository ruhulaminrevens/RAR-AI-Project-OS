"""Committed human review records the engine reads as evidence (Issue #36 W1/W2).

Two optional files, read only from the committed ``HEAD`` tree so that an
uncommitted edit can never change a result:

* ``.rar-ai/security-triage.json`` (W1) records a reviewed disposition for each
  security finding plus an optional owner sign-off. The raw scan status is never
  changed. An *effective* status is reported separately and differs from the raw
  status only when every remaining finding is dispositioned and the owner signed
  off on the exact current findings digest.
* ``.rar-ai/owner-review.json`` (W2) records owner review decisions bound to a
  reviewed commit. A review counts for the current ``HEAD`` only when nothing but
  this file changed since the reviewed commit.

Neither record can satisfy an ``independent_review`` gate, and neither authorizes a
release.
"""
from datetime import datetime, timezone
import hashlib
import json
import re

from ..core.git import git
from ..core.paths import Stop
from .context import sensitive

TRIAGE_PATH = ".rar-ai/security-triage.json"
OWNER_REVIEW_PATH = ".rar-ai/owner-review.json"
MAX_RECORD_BYTES = 65536
MAX_ENTRIES = 256
MAX_TEXT = 500
MAX_NAME = 100
DISPOSITIONS = ("false_positive", "accepted_risk")
DECISIONS = {"APPROVED": "PASS", "CHANGES_REQUESTED": "REVIEW", "REJECTED": "FAIL"}
PATH_ID = re.compile(r"[0-9a-f]{16}")
SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
NODE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
KIND = re.compile(r"[a-z][a-z0-9-]{1,63}")


def _utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _text(value, limit, field):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{field} must be non-empty text of at most {limit} characters")
    if sensitive(value):
        raise ValueError(f"{field} looks like a credential or personal data")
    return value.strip()


def _read_committed(root, rel):
    """Return (state, data, detail). state is ABSENT, INVALID or LOADED."""
    try:
        listed = git(root, "ls-tree", "HEAD", "--", rel)
    except Stop:
        return "ABSENT", None, "No committed HEAD"
    if not listed:
        return "ABSENT", None, f"{rel} is not committed on HEAD"
    try:
        size = int(git(root, "cat-file", "-s", f"HEAD:{rel}"))
        if size > MAX_RECORD_BYTES:
            return "INVALID", None, f"{rel} exceeds {MAX_RECORD_BYTES} bytes"
        data = json.loads(git(root, "show", f"HEAD:{rel}"))
    except (Stop, ValueError):
        return "INVALID", None, f"{rel} could not be read as JSON"
    if not isinstance(data, dict) or data.get("schema") != 1:
        return "INVALID", None, f"{rel} must be an object with schema 1"
    return "LOADED", data, f"Read from committed HEAD:{rel}"


def findings_digest(report):
    """Stable digest of the finding locations, kinds and severities (no values)."""
    rows = sorted(
        (str(f.get("path_id")), int(f.get("line") or 0), str(f.get("kind")), str(f.get("severity")))
        for f in report.get("findings", []) if isinstance(f, dict)
    )
    raw = json.dumps({"rows": rows, "high": report.get("high"), "review": report.get("review")},
                     separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _key(item):
    return (item["path_id"], item["line"], item["kind"])


def _parse_triage(data):
    entries = data.get("dispositions", [])
    if not isinstance(entries, list) or len(entries) > MAX_ENTRIES:
        raise ValueError(f"dispositions must be a list of at most {MAX_ENTRIES} entries")
    parsed = {}
    for e in entries:
        if not isinstance(e, dict):
            raise ValueError("Each disposition must be an object")
        pid, line, kind = e.get("path_id"), e.get("line"), e.get("kind")
        if not isinstance(pid, str) or not PATH_ID.fullmatch(pid):
            raise ValueError("path_id must be the 16-character id from the scan")
        if not isinstance(line, int) or isinstance(line, bool) or line < 0:
            raise ValueError("line must be a non-negative integer")
        if not isinstance(kind, str) or not KIND.fullmatch(kind):
            raise ValueError("kind must be the finding kind from the scan")
        disposition = e.get("disposition")
        if disposition not in DISPOSITIONS:
            raise ValueError("disposition must be one of " + ", ".join(DISPOSITIONS))
        date = e.get("reviewed_date")
        if not isinstance(date, str) or not DATE.fullmatch(date):
            raise ValueError("reviewed_date must be YYYY-MM-DD")
        item = {"path_id": pid, "line": line, "kind": kind, "disposition": disposition,
                "reason": _text(e.get("reason"), MAX_TEXT, "reason"),
                "reviewer": _text(e.get("reviewer"), MAX_NAME, "reviewer"),
                "reviewed_date": date}
        if _key(item) in parsed:
            raise ValueError("Duplicate disposition for one finding")
        parsed[_key(item)] = item
    signoff = data.get("owner_signoff")
    if signoff is not None:
        if not isinstance(signoff, dict):
            raise ValueError("owner_signoff must be an object")
        digest = signoff.get("findings_sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("owner_signoff.findings_sha256 must be the digest printed by the scan")
        date = signoff.get("date")
        if not isinstance(date, str) or not DATE.fullmatch(date):
            raise ValueError("owner_signoff.date must be YYYY-MM-DD")
        signoff = {"by": _text(signoff.get("by"), MAX_NAME, "owner_signoff.by"),
                   "date": date, "findings_sha256": digest}
    return parsed, signoff


def apply_triage(root, report):
    """Attach a separate triage block to a scan report; never edits the raw status."""
    raw_status = report.get("status", "UNKNOWN")
    digest = findings_digest(report)
    findings = [f for f in report.get("findings", []) if isinstance(f, dict)]
    state, data, detail = _read_committed(root, TRIAGE_PATH)
    block = {"source": TRIAGE_PATH, "record": state, "detail": detail, "raw_status": raw_status,
             "effective_status": raw_status, "findings_sha256": digest,
             "triaged_high": 0, "untriaged_high": int(report.get("high") or 0),
             "triaged_review": 0, "untriaged_review": int(report.get("review") or 0),
             "unmatched_dispositions": 0, "owner_signoff": None, "state": "UNTRIAGED"}
    if state != "LOADED":
        if state == "INVALID":
            block["state"] = "INVALID"
        return {**report, "triage": block}
    try:
        parsed, signoff = _parse_triage(data)
    except ValueError as exc:
        block.update(record="INVALID", state="INVALID", detail=str(exc))
        return {**report, "triage": block}
    matched = set()
    counts = {"high": [0, 0], "review": [0, 0]}
    for f in findings:
        sev = "high" if f.get("severity") == "high" else "review"
        k = (f.get("path_id"), int(f.get("line") or 0), f.get("kind"))
        d = parsed.get(k)
        if d:
            matched.add(k)
            f["disposition"] = d["disposition"]
            counts[sev][0] += 1
        else:
            counts[sev][1] += 1
    # Findings beyond the stored list cannot be matched, so they stay untriaged.
    hidden_high = max(0, int(report.get("high") or 0) - counts["high"][0] - counts["high"][1])
    hidden_review = max(0, int(report.get("review") or 0) - counts["review"][0] - counts["review"][1])
    block.update(triaged_high=counts["high"][0], untriaged_high=counts["high"][1] + hidden_high,
                 triaged_review=counts["review"][0], untriaged_review=counts["review"][1] + hidden_review,
                 unmatched_dispositions=len(parsed) - len(matched))
    signed = bool(signoff) and signoff["findings_sha256"] == digest and not report.get("findings_truncated")
    if signoff:
        block["owner_signoff"] = {**signoff, "matches_current_findings": signed}
    if block["untriaged_high"] or block["untriaged_review"]:
        block["state"] = "PARTIAL" if parsed else "UNTRIAGED"
    elif not signed:
        block["state"] = "TRIAGED_PENDING_SIGNOFF"
    else:
        block["state"] = "TRIAGED_SIGNED_OFF"
        # Scan limits (skipped or truncated files, a dirty or changing tree) are not
        # findings, so a sign-off cannot clear them: they keep the result at REVIEW.
        limits = report.get("scan_limits") or {}
        block["effective_status"] = "REVIEW" if any(limits.values()) or not limits else "PASS"
    report = {**report, "findings": findings, "triage": block}
    return report


def triage_template(report):
    """Preview-only skeleton for the owner to fill in; nothing is written."""
    return {
        "schema": 1,
        "dispositions": [
            {"path_id": f.get("path_id"), "line": int(f.get("line") or 0), "kind": f.get("kind"),
             "severity": f.get("severity"), "disposition": "false_positive | accepted_risk",
             "reason": "WHY THIS FINDING IS SAFE", "reviewer": "REVIEWER NAME", "reviewed_date": "YYYY-MM-DD"}
            for f in report.get("findings", []) if isinstance(f, dict) and not f.get("disposition")
        ],
        "owner_signoff": {"by": "OWNER NAME", "date": "YYYY-MM-DD", "findings_sha256": findings_digest(report)},
        "note": ("Fill every placeholder, drop the severity hints, commit the file as " + TRIAGE_PATH +
                 " through a reviewed pull request. Add owner_signoff only after every finding is dispositioned."),
    }


def security_evidence(root, report, repository, head):
    """Turn a triaged scan into a progress evidence record for the 'security' gate."""
    triage = report.get("triage") or {}
    status = triage.get("effective_status") or report.get("status") or "UNKNOWN"
    return {"check_id": "security", "repository": repository, "head": head, "observed_utc": _utc_now(),
            "status": status, "source": "local_security_scan", "environment": "local",
            "detail": (f"Scoped heuristic scan: raw {report.get('status')}, effective {status}, "
                       f"triage {triage.get('state', 'UNTRIAGED')}. Not a full SAST or dependency audit.")}


def _parse_reviews(data):
    entries = data.get("reviews", [])
    if not isinstance(entries, list) or len(entries) > MAX_ENTRIES:
        raise ValueError(f"reviews must be a list of at most {MAX_ENTRIES} entries")
    out = []
    for e in entries:
        if not isinstance(e, dict):
            raise ValueError("Each review must be an object")
        decision = e.get("decision")
        if decision not in DECISIONS:
            raise ValueError("decision must be one of " + ", ".join(DECISIONS))
        head = e.get("reviewed_head")
        if not isinstance(head, str) or not SHA.fullmatch(head):
            raise ValueError("reviewed_head must be a full commit SHA")
        node = e.get("node_id")
        if node is not None and (not isinstance(node, str) or not NODE_ID.fullmatch(node)):
            raise ValueError("node_id must be a roadmap node id or null")
        date = e.get("reviewed_date")
        if not isinstance(date, str) or not DATE.fullmatch(date):
            raise ValueError("reviewed_date must be YYYY-MM-DD")
        note = e.get("note")
        out.append({"node_id": node, "decision": decision, "reviewed_head": head, "reviewed_date": date,
                    "reviewer": _text(e.get("reviewer"), MAX_NAME, "reviewer"),
                    "note": _text(note, MAX_TEXT, "note") if note is not None else None})
    return out


def _review_status(root, reviewed, head):
    if reviewed == head:
        return "PASS", "Reviewed the exact current HEAD"
    try:
        git(root, "merge-base", "--is-ancestor", reviewed, head)
    except Stop:
        return "STALE", "Reviewed commit is not an ancestor of HEAD"
    try:
        changed = [x for x in git(root, "diff", "--name-only", "--no-renames", reviewed, head).splitlines() if x]
    except Stop:
        return "UNKNOWN", "Could not compare the reviewed commit with HEAD"
    other = [x for x in changed if x != OWNER_REVIEW_PATH]
    if other:
        return "STALE", f"{len(other)} file(s) changed since the reviewed commit"
    return "PASS", "Only the review record changed since the reviewed commit"


def owner_review_evidence(root, repository, head):
    """Read committed owner reviews and project them as 'owner_review' evidence.

    Returns (records, info). Records carry node_id when the review names a node.
    """
    state, data, detail = _read_committed(root, OWNER_REVIEW_PATH)
    info = {"source": OWNER_REVIEW_PATH, "record": state, "detail": detail, "reviews": 0}
    if state != "LOADED" or not head:
        return [], info
    try:
        reviews = _parse_reviews(data)
    except ValueError as exc:
        info.update(record="INVALID", detail=str(exc))
        return [], info
    info["reviews"] = len(reviews)
    records = []
    now = _utc_now()
    for r in reviews:
        decided = DECISIONS[r["decision"]]
        bound, why = _review_status(root, r["reviewed_head"], head)
        status = decided if bound == "PASS" else bound
        rec = {"check_id": "owner_review", "repository": repository, "head": head, "observed_utc": now,
               "status": status, "source": "owner_review_record", "environment": "local",
               "detail": f"Owner review {r['decision']} by {r['reviewer']} on {r['reviewed_date']}: {why}. "
                         "Owner review is not an independent review."}
        if r["node_id"]:
            rec["node_id"] = r["node_id"]
        records.append(rec)
    return records, info
