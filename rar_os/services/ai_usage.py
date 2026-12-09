"""Local manual usage receipts, bound to task/HEAD. Not provider or signed evidence."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from ..core.paths import Stop, linked

MAX_ROWS = 256
MAX_BYTES = 512 * 1024
NAME = "rar-ai-usage-v1.json"
OUTCOMES = ("UNKNOWN", "PARTIAL", "COMPLETED_REPORTED", "BLOCKED_REPORTED", "FAILED_REPORTED")
STATES = ("ACTIVE", "REVIEW", "BLOCKED", "DONE", "CANCELLED")
FIELDS = {"task_id", "head", "model", "pool", "observed_utc", "input_tokens", "output_tokens", "outcome"}
TASK = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
ALIAS = re.compile(r"[a-z][a-z0-9-]{0,63}")
SHA = re.compile(r"[0-9a-f]{40}")
HASH = re.compile(r"[0-9a-f]{64}")
BRANCH = re.compile(r"ai/[A-Za-z0-9._/-]{1,75}")


def _require(ok):
    if not ok:
        raise Stop("Invalid AI usage evidence")


def _matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _bytes(obj):
    return (json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _parse(raw, maximum):
    _require(type(raw) is bytes and len(raw) <= maximum)
    def unique(pairs):
        data = dict(pairs)
        _require(len(data) == len(pairs))
        return data
    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise Stop("Invalid AI usage JSON") from None


def validate_event(event, now=None):
    _require(type(event) is dict and set(event) == FIELDS)
    _require(_matches(TASK, event["task_id"]) and _matches(SHA, event["head"]))
    _require(_matches(ALIAS, event["model"]) and _matches(ALIAS, event["pool"]))
    _require(event["outcome"] in OUTCOMES)
    for field in ("input_tokens", "output_tokens"):
        n = event[field]
        _require(n is None or type(n) is int and 0 <= n <= 100_000_000)
    try:
        stamp = datetime.strptime(event["observed_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        raise Stop("Invalid AI usage timestamp") from None
    _require(stamp.strftime("%Y-%m-%dT%H:%M:%SZ") == event["observed_utc"])
    if now is not None:
        _require(isinstance(now, datetime) and now.tzinfo is not None and stamp <= now)
    return dict(event)


def parse_event(raw):
    return validate_event(_parse(raw, 8192))


def _identity(event):
    return tuple(event[k] for k in ("task_id", "head", "model", "pool", "observed_utc"))


def _validate_rows(rows):
    _require(type(rows) is list and len(rows) <= MAX_ROWS)
    seen = set()
    for row in rows:
        _require(type(row) is dict and set(row) == {"event", "branch", "task_state", "validation_sha256", "source", "receipt_id"})
        event = validate_event(row["event"])
        _require(_matches(BRANCH, row["branch"]) and row["task_state"] in STATES)
        _require(row["validation_sha256"] is None or _matches(HASH, row["validation_sha256"]))
        _require(row["source"] == "MANUAL_OBSERVATION" and row["receipt_id"] == _digest(_bytes({k: v for k, v in row.items() if k != "receipt_id"})))
        key = _identity(event)
        _require(key not in seen)
        seen.add(key)
    return rows


def read(folder):
    folder = Path(folder)
    path = folder / NAME
    _require(folder.is_dir() and not linked(folder) and not linked(path))
    if not path.exists():
        return [], None
    _require(path.is_file())
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    data = _parse(raw, MAX_BYTES)
    _require(type(data) is dict and set(data) == {"schema", "rows"} and type(data["schema"]) is int and data["schema"] == 1)
    return _validate_rows(data["rows"]), _digest(raw)


def prepare(folder, event, observed, task, validation_sha256=None, *, now=None):
    event = validate_event(event, datetime.now(timezone.utc) if now is None else now)
    _require(_matches(BRANCH, observed.get("branch")) and event["head"] == observed.get("head") and observed.get("dirty") is False)
    _require(task.get("id") == event["task_id"] and task.get("branch") == observed["branch"] and task.get("state") in STATES)
    _require(validation_sha256 is None or _matches(HASH, validation_sha256))
    rows, previous = read(folder)
    _require(len(rows) < MAX_ROWS and all(_identity(row["event"]) != _identity(event) for row in rows))
    row = {"event": event, "branch": observed["branch"], "task_state": task["state"],
           "validation_sha256": validation_sha256, "source": "MANUAL_OBSERVATION"}
    row["receipt_id"] = _digest(_bytes(row))
    raw = _bytes({"schema": 1, "rows": rows + [row]})
    _require(len(raw) <= MAX_BYTES)
    bound = _digest(_bytes({"previous": previous, "receipt": row, "folder": str(Path(folder).resolve())}))
    return {"status": "PREVIEW", "plan_digest": bound, "receipt": row,
            "execution": "NOT_RUN", "outcome_verified": False, "release_authorized": False}, raw, previous


def apply(folder, event, observed, task, expected_digest, writer, validation_sha256=None, *, now=None):
    """Caller must hold existing common-Git coordination lock and verify task ancestry."""
    report, raw, previous = prepare(folder, event, observed, task, validation_sha256, now=now)
    if not expected_digest or expected_digest != report["plan_digest"]:
        raise Stop("Exact AI usage preview digest required")
    writer(Path(folder) / NAME, raw, expected=previous, create=previous is None)
    report["status"] = "RECORDED"
    return report


def summary(rows):
    rows = _validate_rows(rows)
    result = {"status": "MANUAL_OBSERVATIONS" if rows else "NOT_RECORDED", "records": len(rows),
              "outcomes": {kind: sum(r["event"]["outcome"] == kind for r in rows) for kind in OUTCOMES},
              "outcome_verified": False, "release_authorized": False}
    for field in ("input_tokens", "output_tokens"):
        known = [r["event"][field] for r in rows if r["event"][field] is not None]
        result[field] = {"known_total": sum(known) if known else None, "known_records": len(known), "unknown_records": len(rows) - len(known)}
    return result
