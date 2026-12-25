"""Read-only client exposure scan of a built front-end folder (anti-clone review)."""
import os
from pathlib import Path
import re
from ..core.paths import Stop, linked, safe_path
from .context import DENY_TEXT
from .security import SECRET

MAX_FILES = 4000
MAX_BYTES = 5_000_000
MAX_TOTAL = 64_000_000
MAX_FINDINGS = 256
TEXT_SUFFIX = {".js", ".mjs", ".cjs", ".css", ".html", ".htm", ".json", ".txt", ".xml",
               ".yaml", ".yml", ".md", ".svg", ".php"}
MAP_COMMENT = re.compile(r"[#@]\s*sourceMappingURL=")
DEBUG_CALL = re.compile(r"\bconsole\.(?:log|debug|trace)\s*\(|(?:^|[;{}])\s*debugger\s*(?:;|$)", re.M)
API_DOCS = re.compile(r"^(?:openapi|swagger)[^/]*\.(?:json|ya?ml)$|\.md$", re.I)
INTERNAL_NAME = re.compile(r"(?:^|[/._-])(?:admin|internal|beta|staging|debug)(?=$|[/._-])", re.I)
SECRET_FILE = re.compile(r"^\.env(?:\..*)?$|\.(?:pem|key|p12|pfx|sqlite3?|db|sql)$", re.I)
NOT_CHECKED = ("server-side business logic", "server-side paid feature checks", "API authentication",
               "rate limits and response size limits", "live HTTP headers and responses",
               "legal terms, copyright and trademark")


def scan(root, directory):
    """Scan one project-relative build folder. Matched values are never returned."""
    rel = str(directory).replace(os.sep, "/").rstrip("/")
    if not rel or rel == ".":
        raise Stop("Choose the build output folder, for example --dir dist")
    base = safe_path(root, rel, directory=True)
    if not base.is_dir():
        raise Stop("Build folder not found; build the project first")
    findings, counts = [], {"high": 0, "review": 0}
    coverage = {"files": 0, "scanned": 0, "skipped": 0, "bytes": 0, "truncated": False}

    def add(name, line, kind, severity):
        counts[severity] += 1
        item = {"path": None if DENY_TEXT.search(name) else name, "line": line,
                "kind": kind, "severity": severity}
        if len(findings) < MAX_FINDINGS:
            findings.append(item)
        elif severity == "high":
            for i in range(len(findings) - 1, -1, -1):
                if findings[i]["severity"] != "high":
                    findings[i] = item
                    break

    def walk_error(_):
        coverage["skipped"] += 1

    for current, dirs, files in os.walk(base, onerror=walk_error):
        here = Path(current)
        keep = []
        for d in sorted(dirs):
            if d.casefold() == ".git":
                add((here / d).relative_to(base).as_posix(), 0, "git-directory-in-build", "high")
            elif linked(here / d):
                coverage["skipped"] += 1
            else:
                keep.append(d)
        dirs[:] = keep
        for filename in sorted(files):
            if coverage["files"] >= MAX_FILES:
                coverage["truncated"] = True
                break
            coverage["files"] += 1
            path = here / filename
            name = path.relative_to(base).as_posix()
            suffix = path.suffix.lower()
            if suffix == ".map":
                add(name, 0, "source-map-file", "high")
            if SECRET_FILE.search(filename):
                add(name, 0, "secret-or-database-file", "high")
            if API_DOCS.search(filename):
                add(name, 0, "api-or-internal-document", "review")
            if INTERNAL_NAME.search(name):
                add(name, 0, "admin-or-unreleased-name", "review")
            try:
                if linked(path) or not path.is_file():
                    coverage["skipped"] += 1
                    continue
                size = path.stat().st_size
                text_like = suffix in TEXT_SUFFIX or suffix == ".map" or bool(SECRET_FILE.search(filename))
                if not text_like:
                    continue
                if size > MAX_BYTES or coverage["bytes"] + size > MAX_TOTAL:
                    coverage["truncated"] = True
                    coverage["skipped"] += 1
                    continue
                raw = path.read_bytes()
            except OSError:
                coverage["skipped"] += 1
                continue
            coverage["bytes"] += len(raw)
            coverage["scanned"] += 1
            body = raw.decode("utf-8", "replace")
            seen = set()
            for number, line in enumerate(body.split("\n"), 1):
                checks = [("potential-credential", "high", SECRET)]
                if suffix in {".js", ".mjs", ".cjs", ".css"}:
                    checks.append(("source-map-reference", "review", MAP_COMMENT))
                if suffix in {".js", ".mjs", ".cjs", ".html", ".htm", ".php"}:
                    checks.append(("debug-statement", "review", DEBUG_CALL))
                for kind, severity, pattern in checks:
                    match = pattern.search(line)
                    if match and kind not in seen:
                        seen.add(kind)
                        if kind == "source-map-reference" and line[match.end():].startswith("data:"):
                            kind, severity = "inline-source-map", "high"
                        add(name, number, kind, severity)
        if coverage["truncated"] and coverage["files"] >= MAX_FILES:
            break
    incomplete = coverage["truncated"] or coverage["skipped"] or not coverage["scanned"]
    status = "FAIL" if counts["high"] else "REVIEW" if counts["review"] or incomplete else "PASS"
    return {"schema": 1, "status": status, "directory": rel, "high": counts["high"],
            "review": counts["review"], "coverage": coverage, "findings": findings,
            "findings_truncated": sum(counts.values()) > len(findings),
            "server_side_gate": "NOT_RUN", "not_checked": list(NOT_CHECKED),
            "note": "Heuristic scan of built files only. PASS does not mean the app cannot be copied or is secure."}


def markdown(report):
    lines = ["# Client exposure scan", "",
             f"Status: **{report['status']}** · folder `{report['directory']}` · "
             f"high {report['high']} · review {report['review']} · files scanned {report['coverage']['scanned']}", ""]
    if report["findings"]:
        lines += ["| Severity | Finding | File | Line |", "|---|---|---|---:|"]
        lines += [f"| {f['severity']} | {f['kind']} | {(f['path'] or '(name withheld)').replace('|', '/')} | {f['line'] or ''} |"
                  for f in report["findings"]]
        lines.append("")
    if report["coverage"]["truncated"] or report["coverage"]["skipped"]:
        lines.append("Some files were skipped, so the result is incomplete.")
    lines += ["Not checked here: " + "; ".join(report["not_checked"]) + ".", "", report["note"]]
    return "\n".join(lines)
