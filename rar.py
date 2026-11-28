#!/usr/bin/env python3
"""RAR OS: local, explicit, dependency-free engineering workflow."""
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

KIT = Path(__file__).resolve().parent
TEMPLATE = KIT / "template"
META = ".rar-ai"
PROFILES = {
    "generic": [],
    "python": [["python", "-m", "unittest", "discover", "-s", "tests", "-v"]],
    "php": [],
    "wordpress": [],
    "flutter": [["flutter", "analyze"], ["flutter", "test"]],
    "node": [],
    "supabase-pwa": [],
    "financial-tally": [],
    "static-web": [],
    "excel-mis": [],
}
MANAGED = {"AGENTS.md", "CLAUDE.md", "GEMINI.md",
           ".rar-ai/PROTOCOL.md", ".rar-ai/USAGE_OPTIMIZATION.md",
           ".rar-ai/DESIGN_GUIDE.md", ".rar-ai/PROMPTS.md",
           ".rar-ai/ROLE_PLAYBOOK.md", ".rar-ai/TASK_TEMPLATE.md"}
RISK = ("standard", "high", "critical")
TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
SECRET_PATH = re.compile(r"(^|[._/-])(env|secrets?|credentials?|passwords?|private[-_]?key|tokens?|dump)([._/-]|$)|\.(pem|key|p12|pfx|sql|sqlite3?|db|xlsx?|csv|zip)$", re.I)
SECRET_TEXT = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-)[A-Za-z0-9_-]{12,}|(?:password|api[_-]?key|access[_-]?token|secret)\s*[:=]\s*['\"][^'\"]{6,}", re.I)


class Stop(Exception):
    pass


def utc():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    try:
        p = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Stop("Git unavailable or timed out") from exc
    if p.returncode:
        raise Stop("Git check failed: " + args[0])
    return p.stdout.strip()


def state(root):
    top = Path(git(root, "rev-parse", "--show-toplevel")).resolve()
    if top != root:
        raise Stop("Select the repository root, not a nested folder")
    return {"branch": git(root, "branch", "--show-current") or "DETACHED",
            "head": git(root, "rev-parse", "HEAD"),
            "dirty": bool(git(root, "status", "--porcelain", "--untracked-files=all"))}


def require_branch(root, clean=False):
    s = state(root)
    # Also protect a locally known custom default branch.
    default = ""
    try:
        default = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").removeprefix("origin/")
    except Stop:
        pass
    if s["branch"] in {"main", "master", "DETACHED", default} or not s["branch"].startswith("ai/"):
        raise Stop("Use a named ai/ task branch, not the default branch")
    if clean and s["dirty"]:
        raise Stop("Use a clean worktree for template adoption/sync")
    return s


def safe_path(root, rel):
    p = Path(rel)
    if p.is_absolute() or p.drive or not p.parts or any(x in ("..", ".git") for x in p.parts):
        raise Stop("Unsafe path: " + str(rel))
    dest = root / p
    for parent in [dest, *dest.parents]:
        if parent == root:
            break
        if parent.is_symlink() or (parent.exists() and parent != dest and not parent.is_dir()):
            raise Stop("Unsafe path: " + str(rel))
    if not dest.resolve().is_relative_to(root):
        raise Stop("Path escapes root")
    if dest.exists() and not dest.is_file():
        raise Stop("Expected a regular file: " + str(rel))
    return dest


def load(path, default=None):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise Stop("Invalid JSON: " + path.name) from exc


def atomic(path, data, expected=None, create=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if create:
        with path.open("xb") as f:
            f.write(data)
        return
    if expected is not None and (not path.is_file() or digest(path.read_bytes()) != expected):
        raise Stop("File changed since preview: " + path.name)
    fd, tmp = tempfile.mkstemp(prefix=".rar-tmp-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def save_json(root, rel, obj, create=False):
    p = safe_path(root, rel)
    if not p.exists():
        create = True
    atomic(p, (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode(),
           expected=digest(p.read_bytes()) if p.exists() else None, create=create)


def discover(root):
    markers = {"pubspec.yaml": "flutter", "package.json": "node",
               "composer.json": "php", "pyproject.toml": "python",
               "requirements.txt": "python", "supabase/config.toml": "supabase-pwa",
               "wp-config.php": "wordpress", "index.html": "static-web"}
    found = sorted({v for k, v in markers.items() if (root / k).is_file()})
    if (root / "tests").is_dir() and any(root.glob("*.py")):
        found = sorted(set(found + ["python"]))
    return found


def manifest(root):
    m = load(safe_path(root, META + "/project.json"))
    if not isinstance(m, dict) or m.get("schema") != 1 or m.get("profile") not in PROFILES or m.get("risk") not in RISK:
        raise Stop("Missing/invalid project manifest; run adopt --apply on a task branch")
    return m


def managed_files():
    for p in sorted(TEMPLATE.rglob("*")):
        if not p.is_file() or p.is_symlink():
            continue
        rel = p.relative_to(TEMPLATE).as_posix()
        if rel in MANAGED or re.fullmatch(r"\.(agents|claude)/skills/[a-z0-9-]+/SKILL\.md", rel):
            yield rel, p.read_bytes()


def sync_plan(root):
    old = load(safe_path(root, META + "/template-lock.json"), {"schema": 1, "files": {}})
    if not isinstance(old, dict) or old.get("schema") != 1 or not isinstance(old.get("files"), dict):
        raise Stop("Invalid template lock")
    plan = []
    for rel, data in managed_files():
        dest = safe_path(root, rel)
        new = digest(data)
        local = digest(dest.read_bytes()) if dest.exists() else None
        prior = old["files"].get(rel)
        if local is None:
            action = "CREATE" if prior is None else "CONFLICT"
        elif local == new:
            action = "SAME"
        elif prior is not None and local == prior:
            action = "UPDATE"
        elif prior is not None and new == prior:
            action = "KEEP_LOCAL"
        else:
            action = "CONFLICT"
        plan.append((rel, action, local, new, data))
    return plan, old


def sync(root, apply):
    plan, old = sync_plan(root)
    print(json.dumps([{"path": r, "action": a} for r, a, *_ in plan], indent=2))
    conflicts = [r for r, a, *_ in plan if a == "CONFLICT"]
    if not apply:
        return 2 if conflicts else 0
    require_branch(root, clean=True)
    if conflicts:
        raise Stop("Template conflict; no files written. Review: " + ", ".join(conflicts))
    hashes = dict(old["files"])
    for rel, action, local, new, data in plan:
        dest = safe_path(root, rel)
        if action == "CREATE":
            atomic(dest, data, create=True)
        elif action == "UPDATE":
            atomic(dest, data, expected=local)
        if action != "KEEP_LOCAL":
            hashes[rel] = new
    save_json(root, META + "/template-lock.json", {"schema": 1, "files": hashes})
    print("Applied managed files only; review git diff. No commit/push.")
    return 0


def adopt(root, a):
    found = discover(root)
    profile = a.profile or (found[0] if len(found) == 1 else "generic")
    existing = safe_path(root, META + "/project.json")
    if safe_path(root, META + "/template-lock.json").exists() and not existing.exists():
        raise Stop("Existing template lock without manifest; review before adoption")
    if existing.exists():
        raise Stop("Project already registered locally; use sync --preview")
    plan, _ = sync_plan(root)
    conflicts = [r for r, action, *_ in plan if action == "CONFLICT"]
    missing = [p.relative_to(TEMPLATE).as_posix() for p in TEMPLATE.rglob("*")
               if p.is_file() and not p.is_symlink() and not safe_path(root, p.relative_to(TEMPLATE)).exists()]
    print(json.dumps({"root": str(root), "detected": found, "profile": profile,
                      "risk": a.risk, "missing": missing, "managed_conflicts": conflicts}, indent=2))
    if not a.apply:
        return 0
    require_branch(root, clean=True)
    # Adoption never replaces a file. Unrecognized local files remain unmanaged until reviewed.
    for rel in missing:
        atomic(safe_path(root, rel), (TEMPLATE / rel).read_bytes(), create=True)
    hashes = {}
    for rel, data in managed_files():
        p = safe_path(root, rel)
        if p.exists() and digest(p.read_bytes()) == digest(data):
            hashes[rel] = digest(data)
    save_json(root, META + "/template-lock.json", {"schema": 1, "files": hashes}, create=True)
    save_json(root, META + "/project.json", {"schema": 1, "id": root.name,
              "profile": profile, "risk": a.risk, "production_auto": False}, create=True)
    print("Adopted missing files only. Review existing instruction conflicts and commit separately.")
    return 0


def task_path(root, task):
    if not TASK_ID.fullmatch(task):
        raise Stop("Invalid task ID")
    return safe_path(root, META + "/task-state/" + task + ".json")


def task_start(root, a):
    manifest(root)
    s = require_branch(root)
    p = task_path(root, a.id)
    active = safe_path(root, META + "/active-task.json")
    prior = load(active, {})
    if prior.get("id"):
        previous = load(task_path(root, prior["id"]), {})
        if previous.get("state") not in ("DONE", "CANCELLED"):
            raise Stop("Existing active task; checkpoint/close it before starting another")
    if p.exists():
        raise Stop("Task already exists")
    if SECRET_TEXT.search(a.goal + a.acceptance + a.scope + a.owner):
        raise Stop("Potential secret in task contract")
    item = {"schema": 1, "id": a.id, "goal": a.goal, "acceptance": a.acceptance,
            "scope": a.scope, "owner": a.owner, "state": "ACTIVE",
            "base": s["head"], "branch": s["branch"], "updated": utc()}
    save_json(root, str(p.relative_to(root)), item, create=True)
    save_json(root, META + "/active-task.json", {"id": a.id})
    print(json.dumps(item, indent=2))
    return 0


def active_task(root):
    active = load(safe_path(root, META + "/active-task.json"), {})
    if not isinstance(active, dict) or not isinstance(active.get("id"), str):
        raise Stop("No active task")
    p = task_path(root, active["id"])
    item = load(p)
    if not isinstance(item, dict) or item.get("id") != active["id"]:
        raise Stop("Active task record missing or inconsistent")
    return p, item


def checkpoint(root, a):
    s = require_branch(root)
    p, item = active_task(root)
    if item.get("branch") != s["branch"]:
        raise Stop("Task belongs to another branch")
    if SECRET_TEXT.search(a.next + a.summary):
        raise Stop("Potential secret in checkpoint")
    if a.state == "DONE":
        evidence = local_evidence(root)
        if not evidence or evidence.get("head") != s["head"] or evidence.get("branch") != s["branch"] or s["dirty"] or not evidence.get("passed") or not evidence.get("clean"):
            raise Stop("DONE requires passing validation at current clean commit; checkpoint as REVIEW instead")
    item.update({"state": a.state, "updated": utc(), "observed_head": s["head"],
                 "observed_dirty": s["dirty"], "summary": a.summary, "next": a.next,
                 "handoff": "LOCAL_ONLY_UNTIL_COMMIT_PUSH_REMOTE_VERIFY"})
    save_json(root, str(p.relative_to(root)), item)
    print(json.dumps(item, indent=2))
    return 0


def context(root, a):
    s = state(root)
    chosen = ["AGENTS.md", META + "/PROJECT_STATE.md", META + "/project.json"]
    try:
        p, _ = active_task(root)
        chosen.append(p.relative_to(root).as_posix())
    except Stop:
        pass
    chosen += a.file
    remaining = a.limit
    prefix = "Repository state: " + json.dumps(s) + "\nLocal context only; verify remote head before cross-device resume.\n"
    print(prefix, end="")
    remaining -= len(prefix)
    for rel in dict.fromkeys(chosen):
        if SECRET_PATH.search(rel):
            print("[Excluded sensitive path]", file=sys.stderr)
            continue
        p = safe_path(root, rel)
        if not p.is_file() or p.stat().st_size > 256000:
            continue
        try:
            body = p.read_text(encoding="utf-8")
        except UnicodeError:
            continue
        if SECRET_TEXT.search(body):
            print("[Excluded potential secret]", file=sys.stderr)
            continue
        header = "\n--- " + rel + " ---\n"
        if remaining <= len(header):
            break
        part = body[:remaining-len(header)]
        print(header + part, end="")
        remaining -= len(header) + len(part)
    print()
    return 0


def evidence_path(root):
    # Per-worktree Git metadata; never committed or shared as authoritative evidence.
    loc = Path(git(root, "rev-parse", "--absolute-git-dir")).resolve()
    return loc / "rar-validation.json"


def local_evidence(root):
    p = evidence_path(root)
    if p.is_symlink():
        raise Stop("Unsafe evidence path")
    return load(p)


def configured_checks(m):
    checks = m.get("checks", [])
    if not isinstance(checks, list) or len(checks) > 20:
        raise Stop("Expected up to 20 explicitly reviewed check argv lists")
    for argv in checks:
        if not isinstance(argv, list) or not argv or len(argv) > 32 or any(not isinstance(x, str) or not x or len(x) > 1024 or "\x00" in x or "\n" in x or "\r" in x for x in argv):
            raise Stop("Invalid custom check argv")
        if Path(argv[0]).name != argv[0] or "/" in argv[0] or "\\" in argv[0] or SECRET_TEXT.search(" ".join(argv)):
            raise Stop("Custom checks require a named executable and no secrets")
        if argv[0].lower() in {"cmd", "cmd.exe", "powershell", "powershell.exe", "pwsh", "bash", "sh", "zsh", "fish"}:
            raise Stop("Shell interpreters are not allowed as custom check executables")
    return checks


def validate(root, a):
    m = manifest(root)
    s = state(root)
    commands = PROFILES[m["profile"]]
    if m["profile"] == "python" and (not (root / "tests").is_dir() or not any((root / "tests").rglob("test*.py"))):
        commands = []
    custom = configured_checks(m)
    if custom and a.custom:
        commands = commands + custom
    print(json.dumps({"profile": m["profile"], "commands": commands,
                      "configured_custom_checks": custom, "custom_enabled": a.custom,
                      "note": "Execute only trusted project checks; custom checks need --custom --run."}, indent=2))
    if not a.run:
        return 0
    if custom and not a.custom:
        print("NOT RUN: configured custom checks need explicit --custom --run after preview.")
        return 2
    if not commands:
        print("NOT RUN: no built-in validation for this profile. Configure project-specific checks.")
        return 2
    results = []
    for command in commands:
        exe = sys.executable if command[0] == "python" else shutil.which(command[0])
        if not exe:
            results.append({"command": command, "status": "NOT RUN", "reason": "tool unavailable"})
            continue
        try:
            r = subprocess.run([exe, *command[1:]], cwd=root, timeout=a.timeout,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                               encoding="utf-8", errors="replace")
            # Never persist raw test output; print a bounded tail for local debugging.
            tail = r.stdout[-4000:]
            if SECRET_TEXT.search(tail):
                print("[Potential secret omitted from test output]")
            else:
                print(tail)
            empty = command[0] == "python" and "-m" in command and "unittest" in command and re.search(r"Ran\s+0\s+tests?", r.stdout)
            results.append({"command": command, "status": "PASS" if r.returncode == 0 and not empty else "FAIL",
                            "exit": r.returncode})
        except (OSError, subprocess.TimeoutExpired):
            results.append({"command": command, "status": "FAIL", "reason": "execution failed or timed out"})
    after = state(root)
    result = {"utc": utc(), "head": s["head"], "branch": s["branch"],
              "clean": not s["dirty"] and not after["dirty"] and after["head"] == s["head"] and after["branch"] == s["branch"],
              "passed": all(x["status"] == "PASS" for x in results), "checks": results}
    p = evidence_path(root)
    if p.is_symlink():
        raise Stop("Unsafe evidence path")
    atomic(p, (json.dumps(result, indent=2) + "\n").encode(),
           expected=digest(p.read_bytes()) if p.exists() else None, create=not p.exists())
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


def release(root):
    m, s, ev = manifest(root), state(root), local_evidence(root)
    matched = bool(ev and ev.get("passed") and ev.get("clean") and ev.get("head") == s["head"] and ev.get("branch") == s["branch"] and not s["dirty"])
    print(json.dumps({"mode": "PREVIEW_ONLY", "profile": m["profile"], "risk": m["risk"],
                      "state": s, "local_validation_current": matched,
                      "release_authorized": False, "production_ready": False,
                      "remaining": ["Verify project-specific tests, remote CI and review",
                                    "Obtain scoped release approval, backup and rollback evidence"]}, indent=2))
    return 0 if matched else 2


def registry_path():
    return Path.home() / ".rar-os" / "projects.json"


def portfolio(a, root):
    p = registry_path()
    if p.is_symlink() or p.parent.is_symlink():
        raise Stop("Unsafe registry path")
    registry = load(p, {})
    if not isinstance(registry, dict):
        raise Stop("Invalid local registry")
    if a.register:
        m = manifest(root)
        key = str(root)
        registry[key] = {"path": key, "id": m["id"]}
        atomic(p, (json.dumps(registry, indent=2) + "\n").encode(),
               expected=digest(p.read_bytes()) if p.exists() else None, create=not p.exists())
    rows = []
    for record in registry.values():
        try:
            d = Path(record["path"]).resolve()
            m, s = manifest(d), state(d)
            rows.append({"project": m["id"], "profile": m["profile"], "risk": m["risk"], **s})
        except (Stop, OSError, KeyError, TypeError):
            rows.append({"project": str(record.get("id", "unknown")) if isinstance(record, dict) else "unknown",
                         "profile": "UNKNOWN", "risk": "UNKNOWN", "branch": "UNKNOWN", "head": "UNKNOWN", "dirty": "UNKNOWN"})
    if a.html:
        out = Path(a.html).expanduser().absolute()
        if out.exists() or out.is_symlink():
            raise Stop("HTML output already exists; choose a new filename")
        cells = "".join("<tr>" + "".join("<td>" + html.escape(str(row[k])) + "</td>" for k in
                    ("project", "profile", "risk", "branch", "head", "dirty")) + "</tr>" for row in rows)
        page = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>RAR Command Center</title><style>body{font:16px system-ui;background:#101827;color:#e5e7eb;padding:24px}main{max-width:1200px;margin:auto}table{width:100%;border-collapse:collapse}td,th{padding:12px;text-align:left;border-bottom:1px solid #374151}th{color:#93c5fd}section{overflow:auto}small{color:#a5b4fc}</style><main><h1>RAR Command Center</h1><p>Local registered projects · snapshot only · no deployment claims</p><section><table><thead><tr><th>Project</th><th>Profile</th><th>Risk</th><th>Branch</th><th>Head</th><th>Dirty</th></tr></thead><tbody>' + cells + '</tbody></table></section><small>Generated ' + utc() + '</small></main></html>'
        atomic(out, page.encode(), create=True)
        print("Created " + str(out))
    else:
        print(json.dumps(rows, indent=2))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="RAR AI Project OS " + (KIT / "VERSION").read_text(encoding="utf-8").strip())
    parser.add_argument("--root", default=".", help="Existing project root")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("init", "adopt"):
        x = sub.add_parser(name, help="Preview or adopt a committed Git task branch")
        x.add_argument("--profile", choices=PROFILES)
        x.add_argument("--risk", choices=RISK, default="standard")
        x.add_argument("--apply", action="store_true")
    x = sub.add_parser("sync")
    mode = x.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--apply", action="store_true")
    for name in ("doctor", "status", "resume", "handover", "release"):
        sub.add_parser(name)
    x = sub.add_parser("context")
    x.add_argument("--file", action="append", default=[])
    x.add_argument("--limit", type=int, metavar="1000..64000", default=24000)
    x = sub.add_parser("task-start")
    for name in ("id", "goal", "acceptance", "scope", "owner"):
        x.add_argument("--" + name, required=True)
    x = sub.add_parser("checkpoint")
    x.add_argument("--summary", required=True)
    x.add_argument("--next", required=True)
    x.add_argument("--state", choices=("ACTIVE", "BLOCKED", "REVIEW", "DONE", "CANCELLED"), default="REVIEW")
    x = sub.add_parser("validate")
    x.add_argument("--run", action="store_true", help="Execute trusted project test code")
    x.add_argument("--custom", action="store_true", help="Include explicitly reviewed manifest checks")
    x.add_argument("--timeout", type=int, default=120)
    x = sub.add_parser("portfolio")
    x.add_argument("--register", action="store_true")
    x.add_argument("--html")
    a = parser.parse_args(argv)
    root = Path(a.root).expanduser().resolve()
    try:
        if not root.is_dir() or root == KIT or KIT in root.parents or root in KIT.parents or root == root.parent:
            raise Stop("Choose a separate existing application root")
        if a.cmd in ("init", "adopt"):
            return adopt(root, a)
        if a.cmd == "sync":
            manifest(root)
            return sync(root, a.apply)
        if a.cmd in ("doctor", "status"):
            print(json.dumps({"root": str(root), "detected": discover(root), "git": state(root),
                              "manifest": load(safe_path(root, META + "/project.json"))}, indent=2))
            return 0
        if a.cmd == "context":
            if not 1000 <= a.limit <= 64000:
                raise Stop("Context limit must be 1000..64000")
            return context(root, a)
        if a.cmd == "task-start":
            return task_start(root, a)
        if a.cmd == "checkpoint":
            return checkpoint(root, a)
        if a.cmd in ("resume", "handover"):
            _, item = active_task(root)
            s = state(root)
            if item.get("branch") != s["branch"]:
                raise Stop("Task branch mismatch")
            print(json.dumps({"task": item, "local_git": s, "remote_verified": False,
                              "note": "Verify remote branch/head and checkpoint separately."}, indent=2))
            return 0
        if a.cmd == "validate":
            if not 1 <= a.timeout <= 900:
                raise Stop("Timeout must be 1..900 seconds")
            return validate(root, a)
        if a.cmd == "release":
            return release(root)
        if a.cmd == "portfolio":
            return portfolio(a, root)
    except (Stop, OSError, ValueError) as exc:
        print("STOP: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
