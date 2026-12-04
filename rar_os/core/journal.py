"""Shared preflight and interruption journal for template-only writes.

Single-writer trusted workspace. No automatic rollback/deletion of user files.
Marker has hashes only; never use journal contents as a write instruction.
"""
import hashlib
import json
import os
from pathlib import Path
from .paths import Stop, safe_path

MARKER = ".rar-transaction.json"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def current(root, rel):
    p = safe_path(root, rel)
    return digest(p.read_bytes()) if p.exists() else None


def classify(local, incoming, prior=None, managed=False):
    if local is None:
        return "CONFLICT" if managed and prior is not None else "CREATE"
    if local == incoming:
        return "SAME"
    if managed and prior is not None and local == prior:
        return "UPDATE"
    if managed and prior is not None and incoming == prior:
        return "KEEP_LOCAL"
    return "CONFLICT"


def ensure_clear(root):
    if safe_path(root, MARKER).exists():
        raise Stop("Interrupted template transaction; inspect with journal command before retry")


def apply(root, operation, writes, guards, writer, recheck=lambda: None):
    """writes: (relative path, old hash or None, new bytes); guards: path/hash."""
    ensure_clear(root)
    if not writes:
        return
    expected = dict(guards)
    rows = []
    for rel, old, data in writes:
        if rel == MARKER or rel in {x["path"] for x in rows}:
            raise Stop("Duplicate or reserved transaction path")
        if rel in expected and expected[rel] != old:
            raise Stop("Inconsistent plan")
        expected[rel] = old
        rows.append({"path": rel, "before": old, "after": digest(data)})
    for rel, old in expected.items():
        if current(root, rel) != old:
            raise Stop("Stale template plan")
    recheck()
    marker = safe_path(root, MARKER)
    record = {"schema": 1, "operation": operation, "entries": rows}
    with marker.open("x", encoding="utf-8") as f:
        json.dump(record, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    try:
        for rel, old, data in writes:
            if current(root, rel) != old:
                raise Stop("Template changed after preflight")
            writer(safe_path(root, rel), data, expected=old, create=old is None)
            if current(root, rel) != digest(data):
                raise Stop("Template write verification failed")
        if any(current(root, row["path"]) != row["after"] for row in rows):
            raise Stop("Transaction verification failed")
        marker.unlink()
    except BaseException:
        # Preserve journal and existing changes for manual review.
        raise


def inspect(root):
    p = safe_path(root, MARKER)
    if not p.exists():
        return {"status": "CLEAR"}
    if p.stat().st_size > 1048576:
        raise Stop("Oversized journal; review manually")
    with p.open("rb") as f:
        raw = f.read(1048577)
    if len(raw) > 1048576:
        raise Stop("Oversized journal; review manually")
    try:
        obj = json.loads(raw)
        if obj["schema"] != 1 or obj["operation"] not in {"install", "adopt", "sync", "scaffold", "migrate"}:
            raise ValueError()
        rows = obj["entries"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
            raise ValueError()
        seen = set()
        for row in rows:
            if set(row) != {"path", "before", "after"} or row["path"] in seen or row["path"] == MARKER:
                raise ValueError()
            seen.add(row["path"])
            for h in (row["before"], row["after"]):
                if h is not None and (not isinstance(h, str) or len(h) != 64 or
                                      any(c not in "0123456789abcdef" for c in h)):
                    raise ValueError()
            if row["after"] is None:
                raise ValueError()
            observed = current(root, row["path"])
            row["status"] = ("AFTER" if observed == row["after"] else
                             "BEFORE" if observed == row["before"] else "DIVERGED")
        return {"status": "INTERRUPTED", "digest": digest(raw),
                "operation": obj["operation"], "entries": rows}
    except (ValueError, KeyError, TypeError):
        raise Stop("Invalid transaction journal; preserve and review manually") from None


def acknowledge(root, fingerprint):
    report = inspect(root)
    if report["status"] != "INTERRUPTED" or report["digest"] != fingerprint:
        raise Stop("Journal digest mismatch")
    states = {row["status"] for row in report["entries"]}
    if states not in ({"BEFORE"}, {"AFTER"}):
        raise Stop("Mixed/diverged transaction; manually reconcile files before acknowledging")
    marker = safe_path(root, MARKER)
    if digest(marker.read_bytes()) != fingerprint:
        raise Stop("Journal changed")
    marker.unlink()
