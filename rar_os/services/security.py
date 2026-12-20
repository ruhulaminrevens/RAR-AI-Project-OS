"""Bounded tracked-tree heuristic scan plus explicit external review inventory."""
import ast
import hashlib
import re
import shutil
from ..core.git import git, state
from ..core.paths import Stop, safe_path
from .context import DENY_PATH, DENY_TEXT, TOKEN_PREFIX

SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|" + TOKEN_PREFIX +
    r"|(?:password|passwd|api[_ -]?key|access[_ -]?token|refresh[_ -]?token|client[_ -]?secret|secret)['\"]?\s*[:=]\s*['\"][^'\"\r\n]{6,}"
    r"|Bearer\s+[A-Za-z0-9._-]{8,}|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}", re.I)
MAX_FILES = 4000
MAX_BYTES = 262144
MAX_TOTAL = 16000000
MAX_FINDINGS = 256


def scan(root):
    before = state(root)
    paths = [x for x in git(root, "ls-files", "-z").split("\0") if x]
    coverage = {"tracked": len(paths), "scanned": 0, "skipped": 0,
                "bytes": 0, "truncated": len(paths) > MAX_FILES}
    findings, high, review = [], 0, 0
    def add(rel, line, kind, severity):
        nonlocal high, review
        if severity == "high":
            high += 1
        else:
            review += 1
        if len(findings) >= MAX_FINDINGS and severity == "high":
            # Keep high findings when the list is full: drop the last review finding instead.
            drop = next((i for i in range(len(findings) - 1, -1, -1) if findings[i]["severity"] != "high"), None)
            if drop is not None:
                findings.pop(drop)
        if len(findings) < MAX_FINDINGS:
            findings.append({"path_id": hashlib.sha256(rel.encode("utf-8", "replace")).hexdigest()[:16],
                             "path": None if DENY_PATH.search(rel) or DENY_TEXT.search(rel) else rel,
                             "line": line, "kind": kind, "severity": severity})
    for rel in paths[:MAX_FILES]:
        if coverage["bytes"] >= MAX_TOTAL:
            coverage["truncated"] = True
            break
        if DENY_PATH.search(rel):
            add(rel, 0, "sensitive-path-review", "review")
        try:
            p = safe_path(root, rel)
            if not p.is_file() or p.stat().st_size > MAX_BYTES:
                continue
            with p.open("rb") as f:
                raw = f.read(min(MAX_BYTES, MAX_TOTAL - coverage["bytes"]) + 1)
            if len(raw) > MAX_BYTES or coverage["bytes"] + len(raw) > MAX_TOTAL:
                coverage["truncated"] = True
                continue
            coverage["bytes"] += len(raw)
            if b"\0" in raw:
                continue
            body = raw.decode("utf-8")
        except (Stop, OSError, UnicodeError):
            continue
        coverage["scanned"] += 1
        for i, line in enumerate(body.splitlines(), 1):
            if SECRET.search(line):
                add(rel, i, "potential-credential", "high")
        if p.suffix == ".py":
            try:
                tree = ast.parse(body)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call):
                        if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                            add(rel, node.lineno, "dynamic-code-review", "review")
                        if any(k.arg == "shell" and isinstance(k.value, ast.Constant) and k.value.value is True for k in node.keywords):
                            add(rel, node.lineno, "shell-execution-review", "review")
            except (SyntaxError, RecursionError):
                add(rel, 0, "python-parse-review", "review")
    coverage["skipped"] = len(paths) - coverage["scanned"]
    changed = state(root) != before
    status = "FAIL" if high else "REVIEW" if review or coverage["skipped"] or coverage["truncated"] or changed or before["dirty"] or not paths else "PASS"
    tools = [{"tool": t, "available": bool(shutil.which(t)), "status": "NOT_RUN",
              "reason": "Separate reviewed tool, lockfile/network policy and approval required"}
             for t in ("bandit", "semgrep", "pip-audit", "npm", "composer")]
    return {"schema": 1, "status": status, "head": before["head"], "coverage": coverage,
            "high": high, "review": review, "findings": findings,
            "scan_limits": {"skipped_files": bool(coverage["skipped"]), "truncated": bool(coverage["truncated"]),
                            "changed_during_scan": changed, "dirty_worktree": bool(before["dirty"]),
                            "no_tracked_files": not paths},
            "findings_truncated": high + review > len(findings), "external_tools": tools,
            "full_security_gate": "NOT_RUN",
            "note": "Heuristic tracked working-tree scan only; no history, dependency vulnerability database or complete SAST/PII guarantee. Values withheld."}


def scan_with_triage(root):
    """Raw scan plus the separately reported committed triage (Issue #36 W1)."""
    from . import review_records
    return review_records.apply_triage(root, scan(root))


def effective_status(report):
    return ((report or {}).get("triage") or {}).get("effective_status") or (report or {}).get("status", "UNKNOWN")


def summary(report):
    """Compact gate summary; status is the effective status, the raw status stays visible."""
    report = report or {}
    triage = report.get("triage") or {}
    return {"status": effective_status(report), "raw_status": report.get("status", "UNKNOWN"),
            "high": report.get("high", 0), "review": report.get("review", 0),
            "triage_state": triage.get("state", "UNTRIAGED"),
            "owner_signoff": bool((triage.get("owner_signoff") or {}).get("matches_current_findings"))}
