#!/usr/bin/env python3
"""RAR AI Project OS: local, explicit, dependency-free engineering workflow.

Same project, any AI, any device. The CLI previews before it writes, never
commits, pushes, merges or deploys to external environments, and keeps the Git repository as the
single source of truth.
"""
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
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
           ".rar-ai/ROLE_PLAYBOOK.md", ".rar-ai/TASK_TEMPLATE.md",
           ".rar-ai/ENGINEERING_FRAMEWORK.md", ".rar-ai/SKILL_SOURCES.md",
           ".rar-ai/visual_qa.py", ".rar-ai/impeccable_qa.py",
           ".rar-ai/claude-settings.example.json"}
RISK = ("standard", "high", "critical")
HISTORY_LIMIT = 50
VERSION = (KIT / "VERSION").read_text(encoding="utf-8").strip()
TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
SECRET_PATH = re.compile(r"(^|[._/-])(env|secrets?|credentials?|passwords?|private[-_]?key|tokens?|dump)([._/-]|$)|\.(pem|key|p12|pfx|sql|sqlite3?|db|xlsx?|csv|zip)$", re.I)
SECRET_TEXT = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-)[A-Za-z0-9_-]{12,}|(?:password|api[_-]?key|access[_-]?token|secret)\s*[:=]\s*['\"][^'\"]{6,}", re.I)


from rar_os.core.paths import Stop, safe_path, linked
from rar_os.core.git import git, state, require_branch
from rar_os.core import journal, evidence
from rar_os.core.runner import run_trusted
from rar_os.services import discovery, scaffold, onboarding, routing, coordination, bridge
from rar_os.services import context as secure_context
from rar_os.services import quality, security, benchmark, pilots, visual, audit, review_records
from rar_os.services import artifacts, promotion, staging, migration
from rar_os.services import observability, recovery, command_center, native_stage, system_design, claude_code, exposure
from rar_os.services import roadmap as roadmap_svc, progress as progress_svc, github_sync, lifecycle



def utc():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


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
    return discovery.legacy_profiles(root)


def manifest(root):
    m = load(safe_path(root, META + "/project.json"))
    if not isinstance(m, dict) or type(m.get("schema")) is not int or m.get("schema") not in (1, 2) or m.get("profile") not in PROFILES or m.get("risk") not in RISK:
        raise Stop("Missing/invalid project manifest; run adopt --apply on a task branch")
    if m["schema"] == 2:
        onboarding.validate_v2(root, m)
    return m


def managed_files():
    for p in sorted(TEMPLATE.rglob("*")):
        if not p.is_file() or p.is_symlink():
            continue
        rel = p.relative_to(TEMPLATE).as_posix()
        if rel in MANAGED or re.fullmatch(r"\.(agents|claude)/skills/[a-z0-9-]+/SKILL\.md|\.claude/agents/[a-z0-9-]+\.md", rel):
            yield rel, p.read_bytes()


def sync_plan(root):
    journal.ensure_clear(root)
    old = load(safe_path(root, META + "/template-lock.json"), {"schema": 1, "files": {}})
    if not isinstance(old, dict) or old.get("schema") != 1 or not isinstance(old.get("files"), dict):
        raise Stop("Invalid template lock")
    plan = []
    for rel, data in managed_files():
        dest = safe_path(root, rel)
        new = digest(data)
        local = digest(dest.read_bytes()) if dest.exists() else None
        prior = old["files"].get(rel)
        action = journal.classify(local, new, prior, managed=True)
        plan.append((rel, action, local, new, data))
    return plan, old


def sync(root, apply):
    baseline = require_branch(root, clean=True) if apply else None
    lock = META + "/template-lock.json"
    lock_hash = journal.current(root, lock)
    plan, old = sync_plan(root)
    if journal.current(root, lock) != lock_hash:
        raise Stop("Template lock changed during planning")
    print(json.dumps([{"path": r, "action": a} for r, a, *_ in plan], indent=2))
    conflicts = [r for r, a, *_ in plan if a == "CONFLICT"]
    if not apply:
        return 2 if conflicts else 0
    if conflicts:
        raise Stop("Template conflict; no files written. Review: " + ", ".join(conflicts))
    hashes = dict(old["files"])
    writes = []
    guards = []
    for rel, action, local, new, data in plan:
        guards.append((rel, local))
        if action in {"CREATE", "UPDATE"}:
            writes.append((rel, local, data))
        if action != "KEEP_LOCAL":
            hashes[rel] = new
    guards.append((lock, lock_hash))
    lock_data = (json.dumps({"schema": 1, "files": hashes}, indent=2, ensure_ascii=False) + "\n").encode()
    if lock_hash != digest(lock_data):
        writes.append((lock, lock_hash, lock_data))
    def recheck():
        if require_branch(root, clean=True) != baseline:
            raise Stop("Stale Git baseline")
    journal.apply(root, "sync", writes, guards, atomic, recheck)
    print("Applied managed files only; review git diff. No commit/push.")
    return 0


def adopt(root, a):
    baseline = require_branch(root, clean=True) if a.apply else None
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
               if p.is_file() and not p.is_symlink()
               and "__pycache__" not in p.parts and p.suffix != ".pyc"
               and not safe_path(root, p.relative_to(TEMPLATE)).exists()]
    print(json.dumps({"root": str(root), "detected": found, "profile": profile,
                      "risk": a.risk, "missing": missing, "managed_conflicts": conflicts}, indent=2))
    if not a.apply:
        return 0
    writes = [(rel, None, (TEMPLATE / rel).read_bytes()) for rel in missing]
    incoming = dict((rel, digest(data)) for rel, _, data in writes)
    hashes = {}
    guards = []
    for rel, data in managed_files():
        local = journal.current(root, rel)
        guards.append((rel, local))
        if incoming.get(rel, local) == digest(data):
            hashes[rel] = digest(data)
    for rel, obj in ((META + "/template-lock.json", {"schema": 1, "files": hashes}),
                     (META + "/project.json", {"schema": 1, "id": root.name,
                       "profile": profile, "risk": a.risk, "production_auto": False})):
        writes.append((rel, None, (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()))
    def recheck():
        if require_branch(root, clean=True) != baseline:
            raise Stop("Stale Git baseline")
    journal.apply(root, "adopt", writes, guards, atomic, recheck)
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
    if secure_context.sensitive(a.goal + " " + a.acceptance + " " + a.scope + " " + a.owner):
        raise Stop("Potential secret in task contract")
    now = utc()
    item = {"schema": 1, "id": a.id, "goal": a.goal, "acceptance": a.acceptance,
            "scope": a.scope, "owner": a.owner, "state": "ACTIVE",
            "base": s["head"], "branch": s["branch"], "updated": now,
            "history": [{"utc": now, "state": "ACTIVE", "summary": "Task started"}]}
    def write_task(scope):
        item["scope_paths"] = scope
        item["owner_required"] = bool(a.scope_path)
        save_json(root, p.relative_to(root).as_posix(), item, create=True)
        save_json(root, META + "/active-task.json", {"id": a.id})
    coordination.claim(root, a.id, a.owner, a.scope_path, s, writer=atomic, write_task=write_task)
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
    if secure_context.sensitive(a.next + " " + a.summary):
        raise Stop("Potential secret in checkpoint")
    if a.state == "DONE":
        builtin, custom = validation_commands(root, manifest(root))
        if not evidence.current(local_evidence(root), s, builtin + custom):
            raise Stop("DONE requires passing validation at current clean commit; checkpoint as REVIEW instead")
    now = utc()
    history = item.get("history") if isinstance(item.get("history"), list) else []
    history = (history + [{"utc": now, "state": a.state, "summary": a.summary,
                           "head": s["head"][:12]}])[-HISTORY_LIMIT:]
    item.update({"state": a.state, "updated": now, "observed_head": s["head"],
                 "observed_dirty": s["dirty"], "summary": a.summary, "next": a.next,
                 "handoff": "LOCAL_ONLY_UNTIL_COMMIT_PUSH_REMOTE_VERIFY",
                 "history": history})
    coordination.checkpoint(root, item, s, a.state, owner=a.owner, writer=atomic,
                            write_task=lambda: save_json(root, p.relative_to(root).as_posix(), item))
    print(json.dumps(item, indent=2))
    return 0


def ai_usage_dashboard(root):
    from rar_os.services import ai_usage
    try:
        rows, _ = ai_usage.read(coordination.common_dir(root))
        return ai_usage.summary(rows)
    except (Stop, OSError, ValueError):
        return {"status": "UNAVAILABLE"}


def ai_usage_command(root, a):
    from rar_os.services import ai_usage
    folder = coordination.common_dir(root)
    if not a.event:
        if a.apply or a.digest:
            raise Stop("Usage write requires an explicit event")
        rows, _ = ai_usage.read(folder)
        print(json.dumps({"summary": ai_usage.summary(rows), "receipts": rows}, indent=2))
        return 0
    raw = quality.read(root, a.event)
    if raw is None:
        raise Stop("AI usage event missing")
    event = ai_usage.parse_event(raw)
    if any(secure_context.sensitive(event[k]) for k in ("task_id", "model", "pool")):
        raise Stop("Potential sensitive usage identifier")

    def current():
        journal.ensure_clear(root)
        observed = require_branch(root, clean=True)
        _, item = active_task(root)
        if not isinstance(item.get("base"), str) or not ai_usage.SHA.fullmatch(item["base"]):
            raise Stop("Task baseline missing or invalid")
        git(root, "merge-base", "--is-ancestor", item["base"], observed["head"])
        validation_digest = None
        # Link only the existing current validation bytes, never assert outcome.
        builtin, custom = validation_commands(root, manifest(root))
        validation_path = evidence_path(root)
        if not linked(validation_path) and validation_path.is_file():
            with validation_path.open("rb") as f:
                validation_raw = f.read(262145)
            if len(validation_raw) <= 262144:
                try:
                    validation_data = json.loads(validation_raw)
                except (ValueError, RecursionError):
                    validation_data = None
                if evidence.current(validation_data, observed, builtin + custom):
                    validation_digest = digest(validation_raw)
        if state(root) != observed:
            raise Stop("Usage observation baseline changed")
        return observed, item, validation_digest

    if a.apply:
        with coordination.locked(root) as locked_folder:
            observed, item, validation_digest = current()
            report = ai_usage.apply(locked_folder, event, observed, item, a.digest, atomic, validation_digest)
    else:
        if a.digest:
            raise Stop("Usage digest is only for apply")
        observed, item, validation_digest = current()
        report, _, _ = ai_usage.prepare(folder, event, observed, item, validation_digest)
    print(json.dumps(report, indent=2))
    return 0


def context_packet(root, files, limit):
    try:
        m = manifest(root)
    except Stop:
        m = None
    try:
        _, item = active_task(root)
    except Stop:
        item = None
    return secure_context.collect(root, files, limit, manifest=m, task=item)


def build_context(root, files, limit):
    """Bounded local review packet; no implicit external transfer."""
    return secure_context.serialized(context_packet(root, files, limit))


def context(root, a):
    print(build_context(root, a.file, a.limit))
    return 0


def evidence_path(root):
    # Per-worktree Git metadata; never committed or shared as authoritative evidence.
    loc = Path(git(root, "rev-parse", "--absolute-git-dir")).resolve()
    return loc / "rar-validation.json"


def local_evidence(root):
    p = evidence_path(root)
    if linked(p):
        raise Stop("Unsafe evidence path")
    value = load(p)
    if value is not None and not isinstance(value, dict):
        raise Stop("Invalid local validation evidence")
    return value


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


def validation_commands(root, m):
    commands = PROFILES[m["profile"]]
    if m["profile"] == "python" and (not (root / "tests").is_dir() or not any((root / "tests").rglob("test*.py"))):
        commands = []
    return commands, configured_checks(m)


def write_evidence(root, result):
    p = evidence_path(root)
    if linked(p):
        raise Stop("Unsafe evidence path")
    atomic(p, (json.dumps(result, indent=2) + "\n").encode(),
           expected=digest(p.read_bytes()) if p.exists() else None, create=not p.exists())


def validate(root, a):
    m = manifest(root)
    s = state(root)
    commands, custom = validation_commands(root, m)
    if custom and a.custom:
        commands = commands + custom
    print(json.dumps({"profile": m["profile"], "commands": commands,
                      "configured_custom_checks": custom, "custom_enabled": a.custom,
                      "note": "Execute only trusted project checks; custom checks need --custom --run."}, indent=2))
    if not a.run:
        return 0
    # Invalidate previous success before an explicit run, including blocked runs.
    write_evidence(root, {"utc": utc(), "head": s["head"], "branch": s["branch"],
                          "clean": False, "passed": False, "checks": []})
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
        outcome = run_trusted([str(Path(exe).absolute()), *command[1:]], root, a.timeout, VALIDATE_OUTPUT_BYTES)
        empty = command[0] == "python" and "-m" in command and "unittest" in command and re.search(rb"Ran\s+0\s+tests?", outcome.output)
        row = {"command": command, "status": "FAIL" if empty else outcome.status,
               "exit": outcome.exit_code}
        if outcome.reason or empty:
            row["reason"] = "empty test suite" if empty else outcome.reason
        if outcome.reason == "output budget exceeded":
            row["output_limit_bytes"] = VALIDATE_OUTPUT_BYTES
        results.append(row)
        print(validate_line(len(results), row, outcome.captured_bytes))
    after = state(root)
    result = {"utc": utc(), "head": s["head"], "branch": s["branch"],
              "clean": not s["dirty"] and not after["dirty"] and after["head"] == s["head"] and after["branch"] == s["branch"],
              "passed": (after["head"] == s["head"] and after["branch"] == s["branch"] and evidence.required_pass(results, commands)), "checks": results}
    write_evidence(root, result)
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


VALIDATE_OUTPUT_BYTES = 65536


def validate_line(n, row, captured):
    """One terminal line per check: status, why it failed, and how much output was withheld."""
    line = "Check " + str(n) + ": " + row["status"]
    if row["status"] != "PASS":
        why = row.get("reason")
        if row.get("exit") is not None and why in (None, "nonzero exit"):
            why = "exit code " + str(row["exit"])
        if why == "output budget exceeded":
            why = ("output budget exceeded: the check printed more than " + str(VALIDATE_OUTPUT_BYTES) +
                   " bytes and was stopped; make it quieter (for example unittest -b or a terse reporter)")
        if why:
            line += " - " + why
    return line + " (raw output withheld; " + str(captured) + " bytes captured)"


def performance_command(root, a):
    from rar_os.services import performance
    if a.action in ("benchmark", "compare") and not a.id:
        raise Stop("--id is required for " + a.action)
    if a.action not in ("benchmark", "compare") and (a.id or a.baseline):
        raise Stop("--id/--baseline only for benchmark or compare")
    if a.run and a.action != "benchmark":
        raise Stop("--run is only for benchmark")
    if (a.out or a.apply) and a.action != "report":
        raise Stop("--out/--apply are only for report")
    if a.baseline and a.action != "compare":
        raise Stop("--baseline is only for compare")
    if a.action == "benchmark":
        cfg = performance.load_config(root)
        if a.run:
            if not a.digest:
                raise Stop("Benchmark run requires the preview --digest")
            result = performance.benchmark_run(root, cfg, a.id, a.digest, atomic)
            emit(result)
            return 0 if result["status"] == "PASS" else 1
        if a.digest:
            raise Stop("--digest needs --run")
        emit(performance.benchmark_plan(root, cfg, a.id)[0])
        return 0
    if a.action == "compare":
        cfg = performance.load_config(root)
        bench = next((b for b in (cfg or {}).get("benchmarks", []) if b["id"] == a.id), None)
        if bench is None:
            raise Stop("Unknown benchmark id")
        result = performance.regression(root, cfg, bench, performance.load_receipts(root), baseline=a.baseline)
        emit(result)
        return 1 if result["status"] == "FAIL" else 0 if result["status"] == "PASS" else 2
    report, _ = performance_audit(root)
    if a.action == "report":
        if a.out:
            if a.digest and not a.apply:
                raise Stop("--digest needs --apply")
            emit(performance.report_plan(root, report, a.out, a.apply, a.digest, atomic))
        else:
            if a.apply or a.digest:
                raise Stop("--apply needs --out")
            print(performance.markdown(report))
        return 0
    result = report if a.action == "audit" else performance.status_view(report)

    def render(d):
        sm = d["summary"]
        OUT.title("Performance Readiness", f"{d['status']} · readiness {sm['readiness_percent'] if sm['readiness_percent'] is not None else 'n/a'}%")
        OUT.table(["TOTAL", "APPLICABLE", "VERIFIED", "PENDING", "NOT MEASURED", "N/A"],
                  [[sm["total"], sm["applicable"], sm["verified"], sm["pending"], sm["not_measured"], sm["not_applicable"]]])
        rows = d.get("techniques") or []
        if rows:
            OUT.table(["ID", "TECHNIQUE", "STATUS"], [[x["id"], x["name"], x["status"]] for x in rows])
        for x in (d.get("roadmap") or d.get("next") or [])[:5]:
            print(f"  next: {x['id']} {x['name']} ({x['status']}, impact {x['impact']})")
        print(d["note"])
    emit(result, render)
    return 1 if result["status"] == "FAIL" else 0


def validation_is_current(root):
    try:
        m = manifest(root)
    except Stop:
        return False
    builtin, custom = validation_commands(root, m)
    return evidence.current(local_evidence(root), state(root), builtin + custom)


def performance_dashboard(root):
    try:
        return performance_audit(root)[0]
    except (Stop, OSError, ValueError):
        return None


def performance_audit(root):
    from rar_os.services import performance
    try:
        profile = manifest(root)["profile"]
    except Stop:
        profile = discovery.inspect_project(root)["recommended_profile"]
    cfg = performance.load_config(root)
    return performance.audit(root, FRAMEWORK.read_text(encoding="utf-8"), profile=profile,
                             validation_current=validation_is_current(root), config=cfg), cfg


def release(root):
    m, s, ev = manifest(root), state(root), local_evidence(root)
    builtin, custom = validation_commands(root, m)
    matched = evidence.current(ev, s, builtin + custom)
    remaining = ["Verify project-specific tests, remote CI and review",
                 "Obtain scoped release approval, backup and rollback evidence"]
    perf = {"status": "NOT_CONFIGURED", "note": "Opt in with .rar-ai/performance.json; see `performance audit`."}
    perf_blocked = False
    if safe_path(root, META + "/performance.json").exists():
        from rar_os.services import performance
        perf = performance.release_summary(performance_audit(root)[0])
        perf_blocked = perf["budget_failures"] > 0 or perf["regressions"] > 0 or perf["benchmark_failures"] > 0
        if perf_blocked:
            remaining.append("Resolve failing performance budgets, benchmark runs or regressions (performance status)")
        elif perf["status"] != "PASS":
            remaining.append("Review pending or unmeasured applicable performance techniques")
    print(json.dumps({"mode": "PREVIEW_ONLY", "profile": m["profile"], "risk": m["risk"],
                      "state": s, "local_validation_current": matched, "performance": perf,
                      "release_authorized": False, "production_ready": False,
                      "remaining": remaining}, indent=2))
    return 0 if matched and not perf_blocked else 2


# ---------------------------------------------------------------------------
# Terminal presentation (v2). JSON stays the default for pipes and scripts;
# a TTY gets a readable "mission control" view. NO_COLOR is respected.
# ---------------------------------------------------------------------------

class Console:
    def __init__(self, mode="json"):
        tty = bool(getattr(sys.stdout, "isatty", lambda: False)())
        self.pretty = mode == "pretty" or (mode == "auto" and tty)
        self.color = self.pretty and tty and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"
        enc = (getattr(sys.stdout, "encoding", None) or "").lower()
        self.unicode = "utf" in enc
        self.sym = ({"PASS": "✔", "WARN": "▲", "FAIL": "✖", "INFO": "●", "bar": "█", "dim": "░", "line": "─"}
                    if self.unicode else
                    {"PASS": "+", "WARN": "!", "FAIL": "x", "INFO": "*", "bar": "#", "dim": ".", "line": "-"})

    def c(self, text, code):
        return "\033[" + code + "m" + str(text) + "\033[0m" if self.color else str(text)

    def status(self, value):
        code = {"PASS": "32", "WARN": "33", "FAIL": "31", "INFO": "36"}.get(value, "37")
        return self.c(self.sym.get(value, "*") + " " + value.ljust(4), code + ";1")

    def title(self, text, sub=""):
        print(self.c("RAR", "36;1") + self.c(" // ", "90") + self.c(text, "1"))
        if sub:
            print(self.c(sub, "90"))
        print(self.c(self.sym["line"] * 64, "90"))

    def meter(self, score, width=32):
        filled = round(width * score / 100)
        code = "32" if score >= 75 else "33" if score >= 50 else "31"
        return self.c(self.sym["bar"] * filled, code) + self.c(self.sym["dim"] * (width - filled), "90")

    def table(self, headers, rows):
        widths = [max(len(str(h)), *(len(str(r[i])) for r in rows)) if rows else len(str(h)) for i, h in enumerate(headers)]
        print("  ".join(self.c(str(h).ljust(w), "36;1") for h, w in zip(headers, widths)))
        for r in rows:
            print("  ".join(str(v).ljust(w) for v, w in zip(r, widths)))


OUT = Console()


def emit(obj, render=None):
    if OUT.pretty and render:
        render(obj)
    else:
        print(json.dumps(obj, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------------------
# Secret scan, diagnostics and health score
# ---------------------------------------------------------------------------

SCAN_MAX_BYTES = 1_000_000


def secret_kind(line):
    m = SECRET_TEXT.search(line)
    if not m:
        return None
    text = m.group(0)
    if text.startswith("-----BEGIN"):
        return "private-key"
    if re.match(r"(?:gh[pousr]_|github_pat_|sk-)", text):
        return "access-token"
    return "credential-assignment"


def scan(root):
    """Read-only scan of tracked files. Never returns the matched value."""
    state(root)
    listed = git(root, "ls-files", "-z")
    findings = []
    files = [f for f in listed.split("\0") if f]
    for rel in files:
        if SECRET_PATH.search(rel):
            findings.append({"path": rel, "line": 0, "kind": "sensitive-filename", "severity": "review"})
        p = root / rel
        try:
            if p.is_symlink() or not p.is_file() or p.stat().st_size > SCAN_MAX_BYTES:
                continue
            data = p.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:4096]:
            continue
        text = data.decode("utf-8", errors="replace")
        for n, line in enumerate(text.splitlines(), 1):
            kind = secret_kind(line)
            if kind:
                findings.append({"path": rel, "line": n, "kind": kind, "severity": "high"})
    return {"files_scanned": len(files), "findings": findings,
            "high": sum(f["severity"] == "high" for f in findings),
            "review": sum(f["severity"] == "review" for f in findings),
            "note": "Values are never printed. Rotate any real credential; deleting it from HEAD does not remove it from history."}


def render_scan(r):
    OUT.title("Secret scan", f"{r['files_scanned']} tracked files · values never printed")
    if not r["findings"]:
        print(OUT.status("PASS") + "  No potential secrets in tracked files.")
        return
    OUT.table(["SEVERITY", "KIND", "LOCATION"],
              [[f["severity"].upper(), f["kind"], f["path"] + (":" + str(f["line"]) if f["line"] else "")] for f in r["findings"]])
    print()
    print(OUT.c(r["note"], "90"))


def check(cid, label, status, detail, fix="", weight=1):
    return {"id": cid, "label": label, "status": status, "detail": detail, "fix": fix, "weight": weight}


def diagnose(root):
    checks = []
    py = sys.version_info
    checks.append(check("python", "Python runtime", "PASS" if py >= (3, 11) else "WARN",
                        f"{py.major}.{py.minor}.{py.micro}", "Use Python 3.11 or newer", 1))
    try:
        s = state(root)
    except Stop as exc:
        checks.append(check("git", "Git repository root", "FAIL", str(exc),
                            "Run from the repository root of an initialized Git project", 3))
        return checks, None
    checks.append(check("git", "Git repository root", "PASS", s["branch"] + " @ " + s["head"][:12], weight=3))
    task_branch = s["branch"].startswith("ai/") and s["branch"] not in ("main", "master")
    checks.append(check("branch", "Task branch", "PASS" if task_branch else "WARN", s["branch"],
                        "git switch -c ai/<task>-<slug> before changing files", 1))
    checks.append(check("clean", "Clean worktree", "WARN" if s["dirty"] else "PASS",
                        "uncommitted changes" if s["dirty"] else "nothing to commit",
                        "Commit or stash before handover", 1))
    m = None
    try:
        m = manifest(root)
        checks.append(check("manifest", "Project manifest", "PASS",
                            f"profile={m['profile']} risk={m['risk']}", weight=3))
    except Stop:
        checks.append(check("manifest", "Project manifest", "FAIL", "missing or invalid .rar-ai/project.json",
                            "python rar.py --root <project> adopt --apply (on a clean ai/ branch)", 3))
    for cid, rel, label, weight in (("agents", "AGENTS.md", "AI entry point (AGENTS.md)", 2),
                                    ("state", META + "/PROJECT_STATE.md", "Project state record", 2),
                                    ("protocol", META + "/PROTOCOL.md", "Safety protocol", 1),
                                    ("framework", META + "/ENGINEERING_FRAMEWORK.md", "Engineering framework", 1)):
        ok = (root / rel).is_file()
        missing = "WARN" if cid == "framework" else "FAIL"
        fix = "sync --preview, then sync --apply on a clean ai/ branch" if cid == "framework" else "adopt --apply or restore " + rel
        checks.append(check(cid, label, "PASS" if ok else missing, rel if ok else rel + " missing", fix, weight))
    if m:
        try:
            plan, _ = sync_plan(root)
            counts = {}
            for _, action, *_ in plan:
                counts[action] = counts.get(action, 0) + 1
            if counts.get("CONFLICT"):
                st, fix = "WARN", "sync --preview, then merge conflicting managed files by hand"
            elif counts.get("CREATE") or counts.get("UPDATE"):
                st, fix = "WARN", "sync --preview then sync --apply on a clean ai/ branch"
            else:
                st, fix = "PASS", ""
            checks.append(check("sync", "Template sync", st,
                                ", ".join(f"{k.lower()}={v}" for k, v in sorted(counts.items())), fix, 2))
        except Stop as exc:
            checks.append(check("sync", "Template sync", "WARN", str(exc), "Review .rar-ai/template-lock.json", 2))
        try:
            _, item = active_task(root)
            checks.append(check("task", "Active task", "INFO", f"{item['id']} · {item.get('state')}", weight=0))
        except Stop:
            checks.append(check("task", "Active task", "INFO", "none",
                                "task-start --id ... to record a task contract", 0))
        has_tests = (m["profile"] == "python" and (root / "tests").is_dir()) or m["profile"] == "flutter" or bool(m.get("checks"))
        checks.append(check("tests", "Validation configured", "PASS" if has_tests else "WARN",
                            "built-in or custom checks" if has_tests else "no checks for this profile",
                            "Add tests/ or reviewed custom checks in project.json", 2))
    try:
        ev = local_evidence(root)
    except Stop:
        ev = None
    try:
        builtin, custom = validation_commands(root, m) if m else ([], [])
        current = evidence.current(ev, s, builtin + custom)
    except Stop:
        current = False
    checks.append(check("evidence", "Validation evidence", "PASS" if current else "WARN",
                        "passing at current commit" if current else ("stale or failing" if ev else "never run"),
                        "validate --run", 2))
    ci = root / ".github" / "workflows"
    has_ci = ci.is_dir() and any(ci.glob("*.y*ml"))
    checks.append(check("ci", "Remote CI workflow", "PASS" if has_ci else "WARN",
                        ".github/workflows" if has_ci else "none", "Add a GitHub Actions workflow", 1))
    gi = root / ".gitignore"
    ignores_env = gi.is_file() and re.search(r"(?m)^\s*/?\.env", gi.read_text(encoding="utf-8", errors="replace"))
    checks.append(check("gitignore", ".env ignored", "PASS" if ignores_env else "WARN",
                        ".gitignore covers .env" if ignores_env else ".env not ignored",
                        "Add .env and .env.* to .gitignore", 1))
    try:
        r = scan(root)
        st = "FAIL" if r["high"] else "WARN" if r["review"] else "PASS"
        checks.append(check("secrets", "Secret scan", st, f"high={r['high']} review={r['review']}",
                            "python rar.py --root <project> scan", 3))
    except Stop as exc:
        checks.append(check("secrets", "Secret scan", "WARN", str(exc), weight=3))
    return checks, s


def score(checks):
    total = sum(c["weight"] for c in checks)
    got = sum(c["weight"] * (1 if c["status"] == "PASS" else 0.5 if c["status"] == "WARN" else 0)
              for c in checks if c["status"] != "INFO")
    total -= sum(c["weight"] for c in checks if c["status"] == "INFO")
    value = round(100 * got / total) if total else 0
    grade = "A" if value >= 90 else "B" if value >= 75 else "C" if value >= 60 else "D" if value >= 40 else "F"
    return value, grade


def health_report(root):
    checks, s = diagnose(root)
    value, grade = score(checks)
    return {"root": str(root), "version": VERSION, "score": value, "grade": grade, "git": s,
            "summary": {k: sum(c["status"] == k for c in checks) for k in ("PASS", "WARN", "FAIL", "INFO")},
            "checks": checks,
            "next_actions": [c["fix"] for c in checks if c["status"] in ("FAIL", "WARN") and c["fix"]][:6]}


def render_health(r):
    OUT.title("Project health", r["root"])
    print(f"  {OUT.meter(r['score'])}  {OUT.c(str(r['score']) + '/100', '1')}  grade {OUT.c(r['grade'], '36;1')}")
    print()
    for c in r["checks"]:
        print(f"  {OUT.status(c['status'])}  {c['label'].ljust(28)} {OUT.c(c['detail'], '90')}")
    if r["next_actions"]:
        print()
        print(OUT.c("  Next actions", "1"))
        for i, fix in enumerate(r["next_actions"], 1):
            print(f"  {i}. {fix}")


def render_status(r):
    OUT.title("Status", r["root"])
    g = r["git"]
    m = r.get("manifest") or {}
    OUT.table(["FIELD", "VALUE"], [["branch", g["branch"]], ["head", g["head"][:12]],
                                   ["dirty", g["dirty"]], ["detected", ", ".join(r["detected"]) or "-"],
                                   ["profile", m.get("profile", "-")], ["risk", m.get("risk", "-")]])


# ---------------------------------------------------------------------------
# Tasks, prompts and skills
# ---------------------------------------------------------------------------

def all_tasks(root):
    folder = root / META / "task-state"
    items = []
    if folder.is_dir() and not folder.is_symlink():
        for p in sorted(folder.glob("*.json")):
            if not TASK_ID.fullmatch(p.stem) or p.is_symlink():
                continue
            item = load(p, {})
            if isinstance(item, dict) and item.get("id") == p.stem:
                items.append(item)
    items.sort(key=lambda x: str(x.get("updated", "")), reverse=True)
    return items


def tasks(root, a):
    if a.id:
        item = load(task_path(root, a.id))
        if not isinstance(item, dict):
            raise Stop("Unknown task: " + a.id)
        emit(item, render_task)
        return 0
    items = all_tasks(root)
    active = load(safe_path(root, META + "/active-task.json"), {}) or {}
    rows = [{"id": t["id"], "state": t.get("state"), "goal": t.get("goal"), "owner": t.get("owner"),
             "branch": t.get("branch"), "updated": t.get("updated"), "active": t["id"] == active.get("id")}
            for t in items]
    counts = {}
    for r in rows:
        counts[r["state"]] = counts.get(r["state"], 0) + 1
    emit({"tasks": rows, "counts": counts}, render_tasks)
    return 0


def render_tasks(r):
    OUT.title("Tasks", ", ".join(f"{k}={v}" for k, v in sorted(r["counts"].items())) or "no tasks yet")
    if r["tasks"]:
        OUT.table(["", "ID", "STATE", "OWNER", "UPDATED", "GOAL"],
                  [["*" if t["active"] else "", t["id"], t["state"], t["owner"], str(t["updated"])[:16], str(t["goal"])[:48]]
                   for t in r["tasks"]])


def render_task(t):
    OUT.title("Task " + t["id"], str(t.get("goal")))
    for k in ("state", "owner", "scope", "acceptance", "branch", "next"):
        if t.get(k):
            print(f"  {OUT.c(k.ljust(11), '36')} {t[k]}")
    if t.get("history"):
        print()
        print(OUT.c("  Timeline", "1"))
        for h in t["history"]:
            print(f"  {OUT.c(str(h.get('utc'))[:16], '90')}  {str(h.get('state')).ljust(9)} {h.get('summary')}")


AI_HINTS = {
    "generic": "You may not have repository access. Ask for any missing file instead of guessing.",
    "chatgpt": "If you have no GitHub connector for this private repository, work only from the context below.",
    "claude": "CLAUDE.md and .claude/skills/ in the repository apply when you have repository access.",
    "gemini": "GEMINI.md in the repository applies when you have repository access.",
    "deepseek": "You likely have no repository access. Work only from the context below and return patches for review.",
    "codex": "AGENTS.md and .agents/skills/ in the repository apply. Run the project checks before you report done.",
}
MODES = {
    "continue": ("Continue the active task",
                 "Verify the remote branch and head first. Then continue the active task within its scope and acceptance criteria. Checkpoint when the state changes."),
    "handover": ("Prepare a handover",
                 "Summarize what is done, what is verified, what is pending and the exact next action. Do not start new work."),
    "review": ("Review the current work",
               "Review read-only. Report correctness, safety and test gaps with file references. Do not change files."),
}
MODES_BN = {
    "continue": ("Active task continue করুন",
                 "প্রথমে remote branch ও head verify করুন। তারপর task-এর scope ও acceptance অনুযায়ী কাজ continue করুন। State বদলালে checkpoint দিন।"),
    "handover": ("Handover প্রস্তুত করুন",
                 "কী শেষ, কী verified, কী pending এবং ঠিক পরের কাজ কী তা সংক্ষেপে লিখুন। নতুন কাজ শুরু করবেন না।"),
    "review": ("বর্তমান কাজ review করুন",
               "শুধু read-only review করুন। Correctness, safety ও test gap file reference সহ জানান। কোনো file বদলাবেন না।"),
}


def prompt(root, a):
    if not 1000 <= a.limit <= 64000:
        raise Stop("Context limit must be 1000..64000")
    m = manifest(root)
    s = state(root)
    try:
        _, item = active_task(root)
    except Stop:
        item = None
    goal, steps = (MODES_BN if a.lang == "bn" else MODES)[a.mode]
    item = secure_context.projected_task(item)
    task_line = (f"{item['id']} — {item.get('goal')} (acceptance: {item.get('acceptance')}; scope: {item.get('scope')})"
                 if item else "No active task recorded.")
    if a.lang == "bn":
        rules = ["Chat history নয়, repository-র verified branch, commit ও task record-ই আসল record।",
                 f"শুধু `{secure_context.safe_label(s['branch'])}` branch-এ কাজ করুন; main-এ push, merge বা deploy করবেন না।",
                 "AGENTS.md ও .rar-ai/PROTOCOL.md আগে পড়ুন; production বা secret স্পর্শ করবেন না।",
                 "অনুমান না করে যাচাই করুন; test/validation ফলাফল সৎভাবে জানান।",
                 ".rar-ai/ENGINEERING_FRAMEWORK.md থেকে প্রয়োজনীয় অংশ অনুসরণ করুন; শেষে Definition of Done মিলিয়ে Standard Completion Report দিন।"]
        head = f"# RAR AI Project OS — {goal}\n\nProject: `{secure_context.safe_label(m.get('id', 'project'))}` · profile `{m['profile']}` · risk `{m['risk']}`\nBranch: `{secure_context.safe_label(s['branch'])}` @ `{s['head'][:12]}`\nTask: {task_line}\n\n## নিয়ম\n"
        tail = f"\n## এখন কী করবেন\n{steps}\n\n## AI নোট\n{AI_HINTS[a.ai]}\n\n## Context\n"
    else:
        rules = ["The repository's verified branch, commit and task record are the source of truth, not chat history.",
                 f"Work only on branch `{secure_context.safe_label(s['branch'])}`. Never push to main, merge or deploy.",
                 "Read AGENTS.md and .rar-ai/PROTOCOL.md first. Do not touch production data or secrets.",
                 "Verify instead of guessing, and report test and validation results honestly.",
                 "Apply the relevant parts of .rar-ai/ENGINEERING_FRAMEWORK.md; finish against its Definition of Done with its Standard Completion Report."]
        head = f"# RAR AI Project OS — {goal}\n\nProject: `{secure_context.safe_label(m.get('id', 'project'))}` · profile `{m['profile']}` · risk `{m['risk']}`\nBranch: `{secure_context.safe_label(s['branch'])}` @ `{s['head'][:12]}`\nTask: {task_line}\n\n## Rules\n"
        tail = f"\n## What to do now\n{steps}\n\n## Note for {a.ai}\n{AI_HINTS[a.ai]}\n\n## Context\n"
    body = head + "".join(f"{i}. {r}\n" for i, r in enumerate(rules, 1)) + tail
    text = body + "~~~~text\n" + build_context(root, a.file, a.limit) + "\n~~~~\n"
    if a.out:
        out = Path(a.out).expanduser().absolute()
        if out.exists() or out.is_symlink():
            raise Stop("Prompt output already exists; choose a new filename")
        atomic(out, text.encode("utf-8"), create=True)
        print("Created " + str(out))
    else:
        print(text)
    return 0


def skills_catalog():
    items = []
    for p in sorted((TEMPLATE / ".claude" / "skills").glob("*/SKILL.md")):
        text = p.read_text(encoding="utf-8")
        meta = dict(re.findall(r"(?m)^(name|description):\s*(.+)$", text.split("---", 2)[1] if text.startswith("---") else ""))
        items.append({"name": meta.get("name", p.parent.name), "description": meta.get("description", ""),
                      "path": p.relative_to(KIT).as_posix(), "body": text.split("---", 2)[-1].strip()})
    return items


SKILL_SOURCES = TEMPLATE / META / "SKILL_SOURCES.md"


def skill_sources():
    """Parse the curated external skill directory map (category table) from SKILL_SOURCES.md."""
    rows = []
    for line in SKILL_SOURCES.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[2].startswith("https://") and cells[1].isdigit():
            rows.append({"category": cells[0], "skills": int(cells[1]), "url": cells[2],
                         "roles": [r.strip() for r in cells[3].split(",")],
                         "domains": [int(d) for d in cells[4].split(",")]})
    return rows


def sources(a):
    rows = skill_sources()
    if a.category:
        key = a.category.lower().replace("&", "and").replace(" ", "")
        rows = [r for r in rows if key in (r["category"].lower().replace("&", "and").replace(" ", ""),
                                           r["url"].rsplit("/", 1)[-1])]
        if not rows:
            raise Stop("Unknown category; run skills --sources to list them")
    data = {"directory": "https://skillsclaude.org/categories", "catalog": META + "/SKILL_SOURCES.md",
            "categories": rows,
            "note": "Third-party skills are not bundled or installed. Follow the safe adoption checklist in SKILL_SOURCES.md."}

    def render(d):
        OUT.title("External skill sources", f"{len(d['categories'])} categories · {d['directory']} · nothing is installed")
        OUT.table(["CATEGORY", "SKILLS", "RAR ROLES", "DOMAINS"],
                  [[r["category"], r["skills"], ", ".join(r["roles"]), ", ".join(f"{x:02d}" for x in r["domains"])]
                   for r in d["categories"]])
        if len(d["categories"]) == 1:
            print()
            print("  " + d["categories"][0]["url"])
        print()
        print(OUT.c("  " + d["note"], "90"))
    emit(data, render)
    return 0


def design_tools():
    """Read the managed reference registry without network or tool execution."""
    start = "<!-- RAR_DESIGN_STUDIO_BEGIN -->"
    end = "<!-- RAR_DESIGN_STUDIO_END -->"
    text = SKILL_SOURCES.read_text(encoding="utf-8")
    if text.count(start) != 1 or text.count(end) != 1:
        raise Stop("Invalid Design Studio registry markers")
    block = text.split(start, 1)[1].split(end, 1)[0]
    stages = {"intelligence", "generation", "system", "interaction", "qa", "performance"}
    gates = {"reference", "local-review", "service-gated", "stack-gated", "license-gated"}
    rows, seen = [], set()
    for line in block.splitlines():
        if not line.strip():
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells == ["ID", "Stage", "Repository", "Revision", "License metadata", "Gate", "Purpose"] or cells == ["---"] * 7:
            continue
        if len(cells) != 7:
            raise Stop("Invalid Design Studio registry row")
        ident, stage, repo, rev, license_name, gate, purpose = cells
        if (not re.fullmatch(r"[a-z0-9-]+", ident) or ident in seen
                or stage not in stages or gate not in gates
                or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo)
                or not re.fullmatch(r"[a-f0-9]{40}", rev)
                or not license_name or not purpose):
            raise Stop("Invalid or duplicate Design Studio reference")
        seen.add(ident)
        rows.append({"id": ident, "stage": stage, "repository": repo,
                     "revision": rev, "url": f"https://github.com/{repo}/tree/{rev}",
                     "license": license_name, "gate": gate, "purpose": purpose,
                     "status": "CATALOG_ONLY", "execution": "NOT_RUN"})
    if not rows:
        raise Stop("Empty Design Studio registry")
    return rows


def design_tool_sources(a):
    rows = design_tools()
    if a.stage:
        rows = [row for row in rows if row["stage"] == a.stage]
        if not rows:
            raise Stop("No Design Studio references for stage")
    data = {"catalog": META + "/SKILL_SOURCES.md", "tools": rows,
            "note": "Reference only; no installation, network calls or execution. Review license, cost, security and approval before activation."}

    def render(d):
        OUT.title("RAR Design Studio", f"{len(d['tools'])} optional references")
        OUT.table(["ID", "STAGE", "GATE", "STATUS"],
                  [[x["id"], x["stage"], x["gate"], x["status"]] for x in d["tools"]])
        for x in d["tools"]:
            print("  " + x["id"] + ": " + x["url"])
        print(d["note"])
    emit(data, render)
    return 0


def skills(a):
    if getattr(a, "design_tools", False):
        if a.sources or a.name or a.category:
            raise Stop("--design-tools cannot be combined with --sources, --name or --category")
        return design_tool_sources(a)
    if getattr(a, "stage", None):
        raise Stop("--stage needs --design-tools")
    if a.sources:
        return sources(a)
    if a.category:
        raise Stop("--category needs --sources")
    items = skills_catalog()
    if a.name:
        match = [x for x in items if x["name"] == a.name]
        if not match:
            raise Stop("Unknown skill; run skills to list them")
        print(match[0]["body"])
        return 0
    emit([{k: x[k] for k in ("name", "description", "path")} for x in items],
         lambda rows: (OUT.title("Specialist skills", f"{len(rows)} roles · .claude/skills and .agents/skills"),
                       OUT.table(["SKILL", "WHEN TO USE"], [[x["name"], x["description"]] for x in rows])))
    return 0


FRAMEWORK = TEMPLATE / META / "ENGINEERING_FRAMEWORK.md"


def framework_index():
    """Split the central Engineering Framework into numbered sections and domains."""
    text = FRAMEWORK.read_text(encoding="utf-8")
    sections, domains = [], []
    parts = re.split(r"(?m)^(?=## \d{2}\. )", text)
    for part in parts[1:]:
        title = part.splitlines()[0][3:].strip()
        num = int(title[:2])
        sections.append({"number": num, "title": title[4:].strip(), "body": part.rstrip()})
        if num == 4:
            for d in re.split(r"(?m)^(?=### \d{2}\. )", part)[1:]:
                dt = d.splitlines()[0][4:].strip()
                domains.append({"number": int(dt[:2]), "title": dt[4:].strip(), "body": d.rstrip()})
    return sections, domains


def framework(a):
    sections, domains = framework_index()
    if a.section is not None or a.domain is not None:
        pool, key = (sections, a.section) if a.section is not None else (domains, a.domain)
        match = [x for x in pool if x["number"] == key]
        if not match:
            raise Stop("Unknown framework number; run framework to list sections and domains")
        print(match[0]["body"])
        return 0
    data = {"file": FRAMEWORK.relative_to(KIT).as_posix(), "installed_as": META + "/ENGINEERING_FRAMEWORK.md",
            "sections": [{k: x[k] for k in ("number", "title")} for x in sections],
            "domains": [{k: x[k] for k in ("number", "title")} for x in domains]}

    def render(d):
        OUT.title("Engineering Framework", f"{len(d['sections'])} sections · {len(d['domains'])} engineering domains · {d['installed_as']}")
        OUT.table(["§", "SECTION"], [[f"{x['number']:02d}", x["title"]] for x in d["sections"]])
        print()
        OUT.table(["D", "ENGINEERING DOMAIN"], [[f"{x['number']:02d}", x["title"]] for x in d["domains"]])
        print()
        print(OUT.c("  framework --section 10   ·   framework --domain 14", "90"))
    emit(data, render)
    return 0


# ---------------------------------------------------------------------------
# HTML: Command Center (portfolio) and single-project report
# ---------------------------------------------------------------------------

THEME = """
:root{--bg:#070b14;--panel:#0e1526;--panel2:#121b31;--line:#1f2a44;--text:#e6ecff;--muted:#8a97b8;
--accent:#5eead4;--accent2:#818cf8;--pass:#34d399;--warn:#fbbf24;--fail:#f87171;--info:#60a5fa;color-scheme:dark}
@media (prefers-color-scheme:light){:root:not([data-theme=dark]){--bg:#f5f7fb;--panel:#fff;--panel2:#eef2f9;--line:#dbe2ee;
--text:#0f172a;--muted:#55627d;--accent:#0d9488;--accent2:#4f46e5;--pass:#059669;--warn:#b45309;--fail:#dc2626;--info:#2563eb;color-scheme:light}}
:root[data-theme=light]{--bg:#f5f7fb;--panel:#fff;--panel2:#eef2f9;--line:#dbe2ee;--text:#0f172a;--muted:#55627d;
--accent:#0d9488;--accent2:#4f46e5;--pass:#059669;--warn:#b45309;--fail:#dc2626;--info:#2563eb;color-scheme:light}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 ui-sans-serif,system-ui,"Segoe UI",Roboto,"Noto Sans Bengali",sans-serif}
body:before{content:"";position:fixed;inset:0;pointer-events:none;background:radial-gradient(900px 400px at 10% -10%,color-mix(in srgb,var(--accent2) 18%,transparent),transparent),radial-gradient(700px 360px at 100% 0,color-mix(in srgb,var(--accent) 14%,transparent),transparent)}
main{position:relative;max-width:1180px;margin:auto;padding:32px 16px 48px}
header{display:flex;flex-wrap:wrap;gap:16px;align-items:center;justify-content:space-between;margin-bottom:24px}
.brand{display:flex;gap:12px;align-items:center}.logo{width:40px;height:40px;border-radius:12px;display:grid;place-items:center;font-weight:800;color:var(--bg);background:linear-gradient(135deg,var(--accent),var(--accent2))}
h1{margin:0;font-size:24px;letter-spacing:.2px}h2{font-size:16px;margin:0 0 12px;color:var(--muted);text-transform:uppercase;letter-spacing:.12em}
.sub{color:var(--muted);margin:2px 0 0;font-size:13px}
.grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));margin-bottom:24px}
.card{background:color-mix(in srgb,var(--panel) 92%,transparent);border:1px solid var(--line);border-radius:16px;padding:18px;backdrop-filter:blur(8px)}
.kpi{font-size:30px;font-weight:750;font-variant-numeric:tabular-nums}.kpi small{font-size:13px;color:var(--muted);font-weight:500;margin-left:6px}
.label{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.1em}
.tools{display:flex;gap:8px;flex-wrap:wrap}input,button{font:inherit;color:var(--text);background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:8px 12px}
button{cursor:pointer}input:focus-visible,button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:12px 10px;text-align:left;border-bottom:1px solid var(--line);white-space:nowrap}
th{color:var(--muted);font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.08em}tbody tr:hover{background:color-mix(in srgb,var(--accent) 6%,transparent)}
td.wrap{white-space:normal;min-width:220px}code{font:12px ui-monospace,SFMono-Regular,Consolas,monospace;color:var(--accent)}
.chip{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;font-weight:650;border:1px solid currentColor}
.PASS,.standard,.clean{color:var(--pass)}.WARN,.high,.dirty{color:var(--warn)}.FAIL,.critical{color:var(--fail)}.INFO,.UNKNOWN{color:var(--info)}
.bar{height:8px;border-radius:99px;background:var(--panel2);overflow:hidden;min-width:90px}.bar i{display:block;height:100%;background:linear-gradient(90deg,var(--accent2),var(--accent))}
.ring{display:flex;gap:20px;align-items:center}.ring svg{width:120px;height:120px}.ring circle{fill:none;stroke-width:10}
.ring .track{stroke:var(--panel2)}.ring .val{stroke:url(#g);stroke-linecap:round;transform:rotate(-90deg);transform-origin:50% 50%;animation:draw 1.2s ease-out}
@keyframes draw{from{stroke-dasharray:0 999}}
.timeline{list-style:none;margin:0;padding:0}.timeline li{position:relative;padding:0 0 14px 22px;border-left:2px solid var(--line);margin-left:6px}
.timeline li:before{content:"";position:absolute;left:-7px;top:4px;width:12px;height:12px;border-radius:50%;background:var(--accent)}
.fix{color:var(--muted);font-size:13px}footer{margin-top:28px;color:var(--muted);font-size:12px;display:flex;flex-wrap:wrap;gap:8px;justify-content:space-between}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

THEME_JS = """
(function(){var r=document.documentElement,b=document.getElementById('theme');
try{var t=localStorage.getItem('rar-theme');if(t)r.dataset.theme=t}catch(e){}
if(b)b.onclick=function(){var n=(r.dataset.theme||(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'))==='light'?'dark':'light';r.dataset.theme=n;try{localStorage.setItem('rar-theme',n)}catch(e){}};
var q=document.getElementById('q');if(q)q.oninput=function(){var v=q.value.toLowerCase();document.querySelectorAll('tbody tr').forEach(function(tr){tr.hidden=v&&tr.textContent.toLowerCase().indexOf(v)<0})};})();
"""


def esc(v):
    return html.escape(str(v), quote=True)


def page(title, subtitle, body, tools=""):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="color-scheme" content="dark light">'
            f'<title>{esc(title)}</title><style>{THEME}</style></head><body><main>'
            f'<header><div class="brand"><div class="logo" aria-hidden="true">R</div><div><h1>{esc(title)}</h1>'
            f'<p class="sub">{esc(subtitle)}</p></div></div><div class="tools">{tools}'
            '<button id="theme" type="button" aria-label="Toggle light or dark theme">Theme</button></div></header>'
            + body +
            f'<footer><span>RAR AI Project OS v{esc(VERSION)} · local snapshot · no deployment claims</span>'
            f'<span>Generated {esc(utc())}</span></footer></main><script>{THEME_JS}</script></body></html>')


def kpi(label, value, small=""):
    return f'<div class="card"><div class="label">{esc(label)}</div><div class="kpi">{esc(value)}<small>{esc(small)}</small></div></div>'


def ring(value, grade):
    c = 2 * 3.14159 * 50
    return ('<div class="ring"><svg viewBox="0 0 120 120" role="img" aria-label="Health score ' + esc(value) + ' of 100">'
            '<defs><linearGradient id="g"><stop offset="0" stop-color="var(--accent2)"/><stop offset="1" stop-color="var(--accent)"/></linearGradient></defs>'
            '<circle class="track" cx="60" cy="60" r="50"/>'
            f'<circle class="val" cx="60" cy="60" r="50" stroke-dasharray="{c * value / 100:.1f} {c:.1f}"/>'
            f'<text x="60" y="66" text-anchor="middle" font-size="26" font-weight="700" fill="currentColor">{esc(value)}</text></svg>'
            f'<div><div class="label">Health grade</div><div class="kpi">{esc(grade)}<small>/ A–F</small></div></div></div>')


def write_html(dest, text):
    out = Path(dest).expanduser().absolute()
    if out.exists() or out.is_symlink():
        raise Stop("HTML output already exists; choose a new filename")
    atomic(out, text.encode("utf-8"), create=True)
    print("Created " + str(out))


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
            value, grade = score(diagnose(d)[0])
            rows.append({"project": m["id"], "profile": m["profile"], "risk": m["risk"], **s,
                         "score": value, "grade": grade})
        except (Stop, OSError, KeyError, TypeError):
            rows.append({"project": str(record.get("id", "unknown")) if isinstance(record, dict) else "unknown",
                         "profile": "UNKNOWN", "risk": "UNKNOWN", "branch": "UNKNOWN", "head": "UNKNOWN",
                         "dirty": "UNKNOWN", "score": 0, "grade": "UNKNOWN"})
    if a.html:
        known = [r for r in rows if r["grade"] != "UNKNOWN"]
        avg = round(sum(r["score"] for r in known) / len(known)) if known else 0
        cards = ('<section class="grid">' + kpi("Projects", len(rows)) + kpi("Average health", avg, "/100")
                 + kpi("Uncommitted", sum(r["dirty"] is True for r in rows), "worktrees")
                 + kpi("High / critical risk", sum(r["risk"] in ("high", "critical") for r in rows)) + '</section>')
        cells = "".join(
            "<tr>" + f'<td><strong>{esc(r["project"])}</strong></td><td>{esc(r["profile"])}</td>'
            f'<td><span class="chip {esc(r["risk"])}">{esc(r["risk"])}</span></td><td><code>{esc(r["branch"])}</code></td>'
            f'<td><code>{esc(str(r["head"])[:12])}</code></td>'
            f'<td><span class="chip {"dirty" if r["dirty"] is True else "clean" if r["dirty"] is False else "UNKNOWN"}">'
            f'{"dirty" if r["dirty"] is True else "clean" if r["dirty"] is False else esc(r["dirty"])}</span></td>'
            f'<td><div class="bar" title="{esc(r["score"])}/100"><i style="width:{int(r["score"])}%"></i></div></td>'
            f'<td><strong>{esc(r["grade"])}</strong> <small>{esc(r["score"])}</small></td></tr>' for r in rows)
        table = ('<section class="card"><h2>Registered projects</h2><div class="scroll"><table><thead><tr>'
                 '<th>Project</th><th>Profile</th><th>Risk</th><th>Branch</th><th>Head</th><th>Dirty</th><th>Health</th><th>Grade</th>'
                 '</tr></thead><tbody>' + cells + '</tbody></table></div></section>')
        tools = '<input id="q" type="search" placeholder="Filter projects" aria-label="Filter projects">'
        write_html(a.html, page("RAR Command Center", "Local registered projects · snapshot only · no deployment claims",
                                cards + table, tools))
    else:
        emit(rows, lambda rs: (OUT.title("Command Center", f"{len(rs)} registered projects"),
                               OUT.table(["PROJECT", "PROFILE", "RISK", "BRANCH", "DIRTY", "HEALTH"],
                                         [[r["project"], r["profile"], r["risk"], r["branch"], r["dirty"],
                                           f"{r['grade']} {r['score']}"] for r in rs])))
    return 0


def report(root, a):
    r = health_report(root)
    m = load(safe_path(root, META + "/project.json"), {}) or {}
    items = all_tasks(root) if r["git"] else []
    try:
        ev = local_evidence(root) or {}
    except Stop:
        ev = {}
    cards = ('<section class="grid"><div class="card">' + ring(r["score"], r["grade"]) + '</div>'
             + kpi("Checks passing", r["summary"]["PASS"], f'of {len(r["checks"])}')
             + kpi("Warnings", r["summary"]["WARN"]) + kpi("Failures", r["summary"]["FAIL"])
             + kpi("Tasks", len(items), "recorded") + '</section>')
    rows = "".join(f'<tr><td><span class="chip {esc(c["status"])}">{esc(c["status"])}</span></td><td>{esc(c["label"])}</td>'
                   f'<td class="wrap">{esc(c["detail"])}</td><td class="wrap fix">{esc(c["fix"]) if c["status"] in ("WARN", "FAIL") else ""}</td></tr>'
                   for c in r["checks"])
    checks = ('<section class="card" style="margin-bottom:16px"><h2>Diagnostics</h2><div class="scroll"><table><thead><tr>'
              '<th>Status</th><th>Check</th><th>Detail</th><th>Fix</th></tr></thead><tbody>' + rows + '</tbody></table></div></section>')
    task_rows = "".join(f'<tr><td><strong>{esc(t["id"])}</strong></td><td><span class="chip INFO">{esc(t.get("state"))}</span></td>'
                        f'<td class="wrap">{esc(t.get("goal"))}</td><td>{esc(t.get("owner"))}</td><td>{esc(str(t.get("updated"))[:16])}</td></tr>'
                        for t in items) or '<tr><td colspan="5">No tasks recorded yet.</td></tr>'
    timeline = ""
    if items and items[0].get("history"):
        timeline = ('<section class="card" style="margin-bottom:16px"><h2>Latest task timeline · ' + esc(items[0]["id"]) + '</h2><ul class="timeline">'
                    + "".join(f'<li><strong>{esc(h.get("state"))}</strong> {esc(h.get("summary"))}<div class="fix">{esc(str(h.get("utc"))[:16])}</div></li>'
                              for h in reversed(items[0]["history"][-10:])) + '</ul></section>')
    tasks_html = ('<section class="card" style="margin-bottom:16px"><h2>Tasks</h2><div class="scroll"><table><thead><tr>'
                  '<th>ID</th><th>State</th><th>Goal</th><th>Owner</th><th>Updated</th></tr></thead><tbody>' + task_rows + '</tbody></table></div></section>')
    evidence = ('<section class="card"><h2>Local validation evidence</h2>'
                + (f'<p>{"Passing" if ev.get("passed") else "Not passing"} at <code>{esc(str(ev.get("head"))[:12])}</code> on '
                   f'<code>{esc(ev.get("branch"))}</code> · {esc(ev.get("utc"))}</p><p class="fix">Local evidence only. Remote CI and review are still required.</p>'
                   if ev else '<p class="fix">No validation run yet. Run <code>validate --run</code>.</p>') + '</section>')
    g = r["git"] or {}
    sub = f'{m.get("id", root.name)} · {m.get("profile", "no profile")} · {g.get("branch", "no git")} @ {str(g.get("head", ""))[:12]}'
    write_html(a.html, page("RAR Project Report", sub, cards + checks + timeline + tasks_html + evidence))
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="rar.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Guide: docs/HYBRID_PLATFORM.md · Every write command previews first and never commits, pushes or deploys externally.")
    parser.add_argument("--version", action="version", version="RAR AI Project OS " + VERSION)
    parser.add_argument("--root", default=".", help="Existing project root")
    parser.add_argument("--format", choices=("auto", "json", "pretty"), default="auto",
                        help="Output style: auto (pretty on a terminal, JSON when piped), json or pretty")
    sub = parser.add_subparsers(dest="cmd", required=True, metavar="COMMAND")
    for name in ("init", "adopt"):
        x = sub.add_parser(name, help="Preview or adopt the kit on a committed Git task branch")
        x.add_argument("--profile", choices=PROFILES)
        x.add_argument("--risk", choices=RISK, default="standard")
        x.add_argument("--apply", action="store_true")
    x = sub.add_parser("sync", help="Preview or apply managed template updates (3-way hash)")
    mode = x.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--apply", action="store_true")
    j = sub.add_parser("journal", help="Inspect interrupted template transaction; explicit acknowledgement after reconciliation")
    j.add_argument("--acknowledge", metavar="DIGEST")
    sub.add_parser("discover", help="Bounded read-only workspace marker inventory")
    x = sub.add_parser("scaffold", help="Preview or create minimal starter in an empty directory")
    x.add_argument("--profile", choices=scaffold.STARTERS, required=True)
    x.add_argument("--target", required=True)
    x.add_argument("--apply", action="store_true")
    x.add_argument("--digest", help="Exact preview digest required for apply")
    x = sub.add_parser("migrate", help="Preview schema 1 to 2; preserves project state")
    x.add_argument("--profile", choices=PROFILES)
    x.add_argument("--apply", action="store_true")
    x.add_argument("--digest", help="Exact preview digest required for apply")
    sub.add_parser("status", help="Repository, profile and manifest snapshot")
    x = sub.add_parser("doctor", help="Diagnose the project, with a health score and next actions")
    x.add_argument("--min-score", type=int, default=0, metavar="0..100", help="Exit 1 when the score is lower")
    x = sub.add_parser("health", help="Alias of doctor")
    x.add_argument("--min-score", type=int, default=0, metavar="0..100")
    sub.add_parser("scan", help="Read-only secret scan of tracked files (values never printed)")
    for name, text in (("resume", "Show the active task to resume"), ("handover", "Show the active task for handover"),
                       ("release", "Release-readiness preview (never deploys)")):
        x = sub.add_parser(name, help=text)
        if name != "release":
            x.add_argument("--verify-remote", action="store_true", help="Explicit read-only GitHub remote check")
    for name in ("observe", "command-center"):
        x = sub.add_parser(name, help="Point-in-time local health and evidence; no monitoring daemon")
        x.add_argument("--stage-target")
        x.add_argument("--port", type=int, help="Optional loopback TCP port only")
        x.add_argument("--timeout", type=float, default=1.0)
        x.add_argument("--max-age", type=int, default=3600)
        if name == "command-center":
            x.add_argument("--out", required=True)
            x.add_argument("--apply", action="store_true")
            x.add_argument("--digest")
            x.add_argument("--include-portfolio", action="store_true")
            x.add_argument("--github-repo")
            x.add_argument("--github-allow-repo", action="append", default=[])
            x.add_argument("--github-live", action="store_true")
            x.add_argument("--ai-observations", help="Optional project-relative manual quota JSON")
            x.add_argument("--ai-task", help="Task description for quota recommendation")
            x.add_argument("--ai-node", help="Existing roadmap node ID for new-work readiness review")
            x.add_argument("--ai-risk", choices=RISK, default="standard")
    x = sub.add_parser("recover", help="Explicit incident rollback or disposable restore rehearsal")
    x.add_argument("--kind", choices=recovery.INCIDENTS, required=True)
    x.add_argument("--incident", required=True)
    x.add_argument("--target")
    x.add_argument("--apply", action="store_true")
    x.add_argument("--digest")
    x = sub.add_parser("native-stage", help="Preview/run exact trusted Python or Node starter in disposable stage")
    x.add_argument("--profile", choices=native_stage.PROFILES, required=True)
    x.add_argument("--run", action="store_true")
    x.add_argument("--digest")
    x = sub.add_parser("build-artifact", help="Preview/build a committed static fixture or reviewed Python/Node starter ZIP")
    x.add_argument("--profile", choices=("static-web", "python", "node"), default="static-web")
    x.add_argument("--file", action="append", default=[], help="Static files (required for static-web; starters use their fixed file set)")
    x.add_argument("--version-label", required=True)
    x.add_argument("--out", required=True)
    x.add_argument("--apply", action="store_true")
    x.add_argument("--digest")
    x = sub.add_parser("verify-artifact", help="Verify local archive digest and inventory")
    x.add_argument("--artifact", required=True)
    x.add_argument("--artifact-sha", required=True)
    x = sub.add_parser("release-plan", help="Read-only local promotion gate (static or reviewed starter)")
    x.add_argument("--artifact", required=True)
    x.add_argument("--artifact-sha", required=True)
    for name in ("stage-init", "stage", "stage-rollback"):
        x = sub.add_parser(name, help="Dedicated local fixture staging only")
        x.add_argument("--target", required=True)
        x.add_argument("--apply", action="store_true")
        x.add_argument("--digest")
        if name == "stage":
            x.add_argument("--artifact", required=True)
            x.add_argument("--artifact-sha", required=True)
    x = sub.add_parser("migration-rehearsal", help="Disposable SQLite backup and restore test")
    x.add_argument("--run", action="store_true")
    x.add_argument("--digest")
    x = sub.add_parser("quality", help="Preview or run limited stack-specific checks")
    x.add_argument("--profile", choices=PROFILES, required=True)
    x.add_argument("--unit", default=".")
    x.add_argument("--run", action="store_true")
    x.add_argument("--digest")
    x.add_argument("--timeout", type=int, default=120)
    x = sub.add_parser("security", help="Read-only scoped security heuristic scan with committed triage")
    x.add_argument("--triage-template", action="store_true",
                   help="Print a preview skeleton for .rar-ai/security-triage.json; writes nothing")
    x = sub.add_parser("security-audit", help="Preview or run an optional reviewed scanner")
    x.add_argument("--tool", choices=audit.TOOLS, required=True)
    x.add_argument("--unit", default=".")
    x.add_argument("--run", action="store_true")
    x.add_argument("--digest")
    x.add_argument("--allow-network", action="store_true")
    x = sub.add_parser("benchmark", help="Measure synthetic workload; compare approved baseline")
    x.add_argument("--run", action="store_true")
    x.add_argument("--size", type=int, default=10000)
    x.add_argument("--repeats", type=int, default=5)
    x.add_argument("--baseline")
    x.add_argument("--baseline-digest")
    x.add_argument("--threshold", type=float)
    x = sub.add_parser("visual-regression", help="Optional synthetic HTML screenshot hash comparison")
    x.add_argument("--fixture", required=True)
    x.add_argument("--screenshots", help="Optional new directory for manual screenshot review")
    x.add_argument("--tolerance", type=float, default=0.0, help="Explicit coarse RGB mean delta percent; default exact hash")
    x.add_argument("--run", action="store_true")
    x.add_argument("--baseline")
    x.add_argument("--baseline-digest")
    x = sub.add_parser("reconcile-fixture", help="Synthetic finance/MIS reconciliation, no live data")
    x.add_argument("--file", required=True)
    x.add_argument("--run", action="store_true")
    x = sub.add_parser("route", help="Select existing roles and domains without executing agents")
    x.add_argument("--task", required=True)
    x.add_argument("--kind", choices=routing.KINDS)
    x.add_argument("--profile", choices=PROFILES)
    x.add_argument("--risk", choices=RISK, default="standard")
    x.add_argument("--ai-observations", help="Optional project-relative manual quota JSON; advisory only")
    x.add_argument("--ai-node", help="Existing roadmap node ID for new-work readiness review")
    x = sub.add_parser("system-design", help="Review 25 architecture concepts against tracked project traits")
    x.add_argument("--focus", choices=system_design.FOCUS, action="append", default=[],
                   help="Add a planned workload or concern (repeatable)")
    x.add_argument("--markdown", action="store_true", help="Print a Markdown review and decision log")
    x = sub.add_parser("claude-code", help="Read-only review of the tracked Claude Code setup (CLAUDE.md, skills, agents, settings, hooks, MCP)")
    x.add_argument("--markdown", action="store_true", help="Print a Markdown table")
    x = sub.add_parser("exposure", help="Read-only scan of a built front-end folder for source maps, secrets and debug code")
    x.add_argument("--dir", required=True, help="Project-relative build output folder, for example dist")
    x.add_argument("--markdown", action="store_true", help="Print a Markdown table")
    x = sub.add_parser("performance", help="Evidence-bound performance audit, readiness, benchmarks and regression checks")
    x.add_argument("action", choices=("audit", "status", "benchmark", "compare", "report"))
    x.add_argument("--id", help="Benchmark id from .rar-ai/performance.json (benchmark, compare)")
    x.add_argument("--baseline", help="With compare: receipt name to compare the latest receipt against")
    x.add_argument("--run", action="store_true", help="With benchmark: execute after preview")
    x.add_argument("--out", help="With report: project-relative .md output")
    x.add_argument("--apply", action="store_true", help="With report --out: write after preview")
    x.add_argument("--digest")
    x = sub.add_parser("find-skills", help="Find relevant local references and plan safe external skill discovery")
    x.add_argument("--task", required=True, help="Local task description; never sent externally")
    x.add_argument("--kind", choices=routing.KINDS)
    x.add_argument("--profile", choices=PROFILES)
    x.add_argument("--risk", choices=RISK, default="standard")
    x.add_argument("--gap", action="store_true", help="Declare an unresolved specialist capability gap; review only")
    x = sub.add_parser("packet", help="Preview or export a provider-neutral local work packet")
    x.add_argument("--ai", choices=bridge.PROVIDERS, default="generic")
    x.add_argument("--ai-observations", help="Optional project-relative manual quota JSON; advisory only")
    x.add_argument("--ai-node", help="Existing roadmap node ID for new-work readiness review")
    x.add_argument("--task", required=True)
    x.add_argument("--kind", choices=routing.KINDS)
    x.add_argument("--profile", choices=PROFILES)
    x.add_argument("--file", action="append", default=[])
    x.add_argument("--limit", type=int, default=16000)
    x.add_argument("--out")
    x.add_argument("--apply", action="store_true")
    x.add_argument("--digest")
    x = sub.add_parser("ai-usage", help="Preview or record local manual AI usage receipts")
    x.add_argument("--event", help="Project-relative JSON usage observation; omit to list local receipts")
    x.add_argument("--apply", action="store_true")
    x.add_argument("--digest")
    x = sub.add_parser("ai-intelligence", help="Offline optional AI tool status, synthetic benchmark and metadata preflight")
    x.add_argument("action", choices=("status", "benchmark", "preflight"))
    x.add_argument("--input", help="Project-relative metadata JSON for preflight only")
    x = sub.add_parser("decision", help="Read-only decision ranking or improvement evidence review")
    x.add_argument("--input", required=True, help="Project-relative metadata JSON")
    x = sub.add_parser("context", help="Bounded, secret-filtered context bundle for any AI")
    x.add_argument("--file", action="append", default=[])
    x.add_argument("--limit", type=int, metavar="1000..64000", default=24000)
    x = sub.add_parser("prompt", help="Copy-paste prompt for ChatGPT, Claude, Gemini, DeepSeek or Codex")
    x.add_argument("--ai", choices=sorted(AI_HINTS), default="generic")
    x.add_argument("--mode", choices=sorted(MODES), default="continue")
    x.add_argument("--lang", choices=("en", "bn"), default="en", help="Prompt language: English or Bangla")
    x.add_argument("--file", action="append", default=[])
    x.add_argument("--limit", type=int, metavar="1000..64000", default=16000)
    x.add_argument("--out", help="Write to a new file instead of stdout")
    x = sub.add_parser("task-start", help="Record a structured task contract")
    for name in ("id", "goal", "acceptance", "scope", "owner"):
        x.add_argument("--" + name, required=True)
    x.add_argument("--scope-path", action="append", default=[], help="Explicit local worktree claim (repeatable)")
    x = sub.add_parser("checkpoint", help="Checkpoint the active task (adds a timeline entry)")
    x.add_argument("--owner", help="Required for owner-bound claimed tasks")
    x.add_argument("--summary", required=True)
    x.add_argument("--next", required=True)
    x.add_argument("--state", choices=("ACTIVE", "BLOCKED", "REVIEW", "DONE", "CANCELLED"), default="REVIEW")
    x = sub.add_parser("tasks", help="List tasks, or show one task with its timeline")
    x.add_argument("--id")
    x = sub.add_parser("validate", help="Preview or run built-in and reviewed checks")
    x.add_argument("--run", action="store_true", help="Execute trusted project test code")
    x.add_argument("--custom", action="store_true", help="Include explicitly reviewed manifest checks")
    x.add_argument("--timeout", type=int, default=120)
    x = sub.add_parser("portfolio", help="Local multi-project Command Center (terminal or HTML)")
    x.add_argument("--register", action="store_true")
    x.add_argument("--html")
    x = sub.add_parser("report", help="Single-project HTML health report")
    x.add_argument("--html", required=True)
    x = sub.add_parser("skills", help="List the 13 specialist skills, print one, or browse external skill sources")
    x.add_argument("--name")
    x.add_argument("--sources", action="store_true", help="Curated map of the public skill directory by category")
    x.add_argument("--category", help="With --sources: show one category (name or slug)")
    x.add_argument("--design-tools", action="store_true", help="List optional Design Studio reference tools (offline)")
    x.add_argument("--stage", choices=("intelligence", "generation", "system", "interaction", "qa", "performance"), help="With --design-tools: filter by workflow stage")
    x = sub.add_parser("framework", help="Browse the central Engineering Framework (sections and 20 domains)")
    pick = x.add_mutually_exclusive_group()
    pick.add_argument("--section", type=int, metavar="N", help="Print section N (1-15)")
    pick.add_argument("--domain", type=int, metavar="N", help="Print engineering domain N (1-20)")
    x = sub.add_parser("roadmap", help="Opt-in versioned roadmap (.rar-ai/roadmap.json): init, validate, show, views")
    x.add_argument("action", choices=("init", "validate", "show", "views"))
    x.add_argument("--repository", help="Canonical owner/repo for roadmap init")
    x.add_argument("--name", help="Project display name for roadmap init")
    x.add_argument("--risk", choices=RISK, default="standard")
    x.add_argument("--apply", action="store_true")
    x.add_argument("--digest")
    x = sub.add_parser("progress", help="Evidence-based roadmap progress projection on current HEAD")
    x.add_argument("--max-age", type=int, default=86400)
    x = sub.add_parser("github-evidence", help="Optional read-only GitHub evidence refresh (offline by default)")
    x.add_argument("--repo", required=True)
    x.add_argument("--allow-repo", action="append", default=[])
    x.add_argument("--branch")
    x.add_argument("--live", action="store_true")
    x.add_argument("--limit", type=int, default=10)
    x.add_argument("--max-pages", type=int, default=3)
    x.add_argument("--required-workflow", action="append", default=[])
    x.add_argument("--timeout", type=int, default=15)
    x = sub.add_parser("lifecycle", help="Multi-project engineering lifecycle & release governance snapshot")
    x.add_argument("--project-root", action="append", default=[])
    x.add_argument("--use-registry", action="store_true")
    x.add_argument("--max-age", type=int, default=86400)
    return parser


def main(argv=None):
    global OUT
    parser = build_parser()
    a = parser.parse_args(argv)
    OUT = Console(a.format)
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(errors="replace")
        except (ValueError, OSError):
            pass
    root = Path(a.root).expanduser().resolve()
    try:
        if a.cmd == "skills":
            return skills(a)
        if a.cmd == "framework":
            return framework(a)
        if a.cmd == "ai-intelligence" and a.action != "preflight":
            from rar_os.services import ai_intelligence
            if a.input is not None:
                raise Stop("--input is only for preflight")
            result = ai_intelligence.status() if a.action == "status" else ai_intelligence.benchmark()
            emit(result)
            return 1 if result["status"] == "FAIL" else 0
        if a.cmd == "scaffold":
            scaffold_report = scaffold.scaffold(a.target, KIT, a.profile, apply=a.apply,
                                                expected_digest=a.digest, writer=atomic)
            print(json.dumps(scaffold_report, indent=2))
            return 0
        if not root.is_dir() or root == KIT or KIT in root.parents or root in KIT.parents or root == root.parent:
            raise Stop("Choose a separate existing application root")
        if a.cmd == "system-design":
            design_review = system_design.inspect(root, FRAMEWORK.read_text(encoding="utf-8"), a.focus)
            if a.markdown:
                print(system_design.markdown(design_review))
            else:
                emit(design_review, lambda result: print(system_design.markdown(result)))
            return 0
        if a.cmd == "claude-code":
            setup = claude_code.inspect(root)
            if a.markdown:
                print(claude_code.markdown(setup))
            else:
                emit(setup, lambda result: print(claude_code.markdown(result)))
            return 1 if setup["status"] == "FAIL" else 0
        if a.cmd == "exposure":
            found = exposure.scan(root, a.dir)
            if a.markdown:
                print(exposure.markdown(found))
            else:
                emit(found, lambda result: print(exposure.markdown(result)))
            return 1 if found["status"] == "FAIL" else 0
        if a.cmd == "performance":
            return performance_command(root, a)
        if a.cmd == "find-skills":
            from rar_os.services import skill_discovery
            selected = routing.route(root, a.task, profile=a.profile, kind=a.kind, risk=a.risk,
                                     roles={item["name"] for item in skills_catalog()},
                                     domains=set(range(1, 21)))
            result = skill_discovery.plan(selected, skill_sources(), design_tools(), gap=a.gap)
            emit(result)
            return 2 if result["status"] == "PROFILE_REVIEW_REQUIRED" else 0
        if a.cmd == "discover":
            print(json.dumps(discovery.inspect_project(root), indent=2))
            return 0
        if a.cmd == "migrate":
            print(json.dumps(onboarding.migrate(root, a.profile, apply=a.apply,
                                                expected_digest=a.digest, writer=atomic), indent=2))
            return 0
        if a.cmd == "journal":
            if a.acknowledge:
                journal.acknowledge(root, a.acknowledge)
            print(json.dumps(journal.inspect(root), indent=2))
            return 0
        if a.cmd in ("init", "adopt"):
            return adopt(root, a)
        if a.cmd == "sync":
            manifest(root)
            return sync(root, a.apply)
        if a.cmd == "status":
            emit({"root": str(root), "detected": discover(root), "git": state(root),
                  "manifest": load(safe_path(root, META + "/project.json"))}, render_status)
            return 0
        if a.cmd in ("doctor", "health"):
            if not 0 <= a.min_score <= 100:
                raise Stop("--min-score must be 0..100")
            r = health_report(root)
            emit(r, render_health)
            if r["summary"]["FAIL"] and a.cmd == "doctor" and not a.min_score:
                return 1
            return 1 if r["score"] < a.min_score else 0
        if a.cmd == "scan":
            r = scan(root)
            emit(r, render_scan)
            return 1 if r["high"] else 0
        if a.cmd in ("observe", "command-center"):
            required, ev_path = None, None
            try:
                built, custom = validation_commands(root, manifest(root))
                required = built + custom
                ev_path = evidence_path(root)
            except (Stop, OSError, ValueError):
                if not (root / META / "project.json").exists():
                    required = []
            snapshot = observability.snapshot(root, KIT, required=required, evidence_path=ev_path,
                                              stage=a.stage_target, port=a.port, timeout=a.timeout, max_age=a.max_age)
            if a.cmd == "observe":
                print(json.dumps(snapshot, indent=2))
                return 1 if any(c["status"] == "FAIL" for c in snapshot["checks"]) else 2 if any(c["status"] in {"STALE", "UNAVAILABLE", "REVIEW"} for c in snapshot["checks"]) else 0
            cc_options = {
                "stage": a.stage_target,
                "port": a.port,
                "timeout": a.timeout,
                "max_age": a.max_age,
                "include_portfolio": bool(a.include_portfolio),
                "github_repo": a.github_repo,
                "github_live": bool(a.github_live),
            }
            resource_report = None
            if a.ai_observations or a.ai_task or a.ai_node:
                if not a.ai_observations or not a.ai_task or secure_context.sensitive(a.ai_task):
                    raise Stop("AI resources require a safe task description and explicit observation file")
                raw = quality.read(root, a.ai_observations)
                if raw is None:
                    raise Stop("AI observations missing")
                _, domain_catalog = framework_index()
                project_risk = manifest(root)["risk"] if safe_path(root, META + "/project.json").exists() else a.ai_risk
                effective_risk = routing.resource_risk(root, max((a.ai_risk, project_risk), key=RISK.index))
                selected = routing.route(root, a.ai_task, risk=effective_risk,
                                         roles={x["name"] for x in skills_catalog()},
                                         domains={x["number"] for x in domain_catalog})
                resource_report = routing.resource_recommendation(root, selected, raw, node_id=a.ai_node)
                cc_options["ai_node"] = a.ai_node
                cc_options["ai_observations_sha256"] = digest(raw)
                cc_options["ai_task_sha256"] = digest(a.ai_task.encode("utf-8"))
                cc_options["ai_risk"] = effective_risk
            cc_context = None
            if a.apply:
                rm_proj, rm_error = None, None
                sec_rep = security.scan_with_triage(root)
                try:
                    rm_data = roadmap_svc.load(root)
                    if rm_data is not None:
                        rm_proj = progress_svc.project_progress(root, rm_data, max_age_seconds=a.max_age,
                                                                security_report=sec_rep)
                except Stop as exc:
                    rm_proj, rm_error = None, str(exc) or "progress stopped"
                except (OSError, ValueError):
                    rm_proj, rm_error = None, "roadmap or evidence could not be read"
                gov_rep = lifecycle.evaluate_release_governance(
                    root,
                    roadmap_projection=rm_proj,
                    security_summary=security.summary(sec_rep),
                    obs_snapshot=snapshot,
                    stage_target=a.stage_target,
                )
                handover_rep = lifecycle._load_active_handover(root)
                port_rep = None
                if a.include_portfolio:
                    roots = [str(root)] + [str(p) for p in lifecycle.load_registered_roots()]
                    port_rep = lifecycle.portfolio_lifecycle(roots, KIT, max_age_seconds=a.max_age)
                gh_rep = None
                if a.github_repo:
                    gh_rep = github_sync.fetch_evidence(
                        a.github_repo,
                        allowed_repos=a.github_allow_repo,
                        expected_head=snapshot.get("head"),
                        live=a.github_live,
                    )
                perf = performance_dashboard(root)
                try:
                    framework_text = FRAMEWORK.read_text(encoding="utf-8")
                    design_review = (system_design.review(framework_text, perf) if perf else
                                     system_design.inspect(root, framework_text))
                except (Stop, OSError, ValueError):
                    design_review = None
                cc_context = {
                    "roadmap_projection": rm_proj,
                    "roadmap_error": rm_error,
                    "github_evidence": gh_rep,
                    "portfolio": port_rep,
                    "security_report": sec_rep,
                    "release_governance": gov_rep,
                    "handover": handover_rep,
                    "ai_resource_report": resource_report,
                    "ai_usage_summary": ai_usage_dashboard(root),
                    "performance_report": perf,
                    "system_design_report": design_review,
                }
            center_result = command_center.export(root, KIT, snapshot, a.out, a.apply, a.digest, atomic,
                                                  options=cc_options, context=cc_context)
            print(json.dumps(center_result, indent=2))
            return 0
        if a.cmd == "recover":
            recovered = (recovery.execute(root, KIT, a.kind, a.incident, a.target, a.digest, atomic)
                         if a.apply else recovery.plan(root, KIT, a.kind, a.incident, a.target))
            print(json.dumps(recovered, indent=2))
            return 2 if recovered["status"] == "BLOCKED" else 1 if recovered["status"] in {"FAILED", "FAIL"} else 0
        if a.cmd == "native-stage":
            staged = native_stage.execute(root, KIT, a.profile, a.digest) if a.run else native_stage.plan(root, KIT, a.profile)
            print(json.dumps(staged, indent=2))
            return 0 if staged["status"] in {"PASS","PREVIEW"} else 1 if staged["status"]=="FAIL" else 2
        if a.cmd == "build-artifact":
            if a.profile == "static-web" and not a.file:
                raise Stop("Explicit static file list including index.html required")
            result = artifacts.build(root, KIT, a.file, a.version_label, a.out, a.apply, a.digest, atomic, profile=a.profile)
            print(json.dumps(result, indent=2))
            return 0
        if a.cmd in ("verify-artifact", "release-plan"):
            raw = artifacts.read_archive(a.artifact)
            if a.cmd == "verify-artifact":
                meta, _ = artifacts.inspect(raw, a.artifact_sha)
                result = {"status": "PASS", "manifest": meta, "artifact_sha256": a.artifact_sha}
            else:
                result = promotion.plan(root, raw, a.artifact_sha, KIT)
            print(json.dumps(result, indent=2))
            return 2 if result["status"] == "BLOCKED" else 0
        if a.cmd == "stage-init":
            result = staging.initialize(root, KIT, a.target, a.apply, a.digest, atomic)
            print(json.dumps(result, indent=2))
            return 0
        if a.cmd in ("stage", "stage-rollback"):
            rollback = a.cmd == "stage-rollback"
            raw = None if rollback else artifacts.read_archive(a.artifact)
            sha = None if rollback else a.artifact_sha
            result = (staging.apply(root, KIT, a.target, raw, sha, rollback, a.digest, atomic)
                      if a.apply else staging.plan(root, KIT, a.target, raw, sha, rollback)[0])
            print(json.dumps(result, indent=2))
            return 0
        if a.cmd == "migration-rehearsal":
            result = migration.run(a.digest) if a.run else migration.plan()
            print(json.dumps(result, indent=2))
            return 1 if result["status"] == "FAIL" else 0
        if a.cmd == "quality":
            if not 1 <= a.timeout <= 900:
                raise Stop("Timeout must be 1..900 seconds")
            quality_result = quality.execute(root, a.profile, a.unit, a.digest, a.timeout) if a.run else quality.plan(root, a.profile, a.unit)
            print(json.dumps(quality_result, indent=2))
            return 0 if quality_result["status"] in {"PASS", "PREVIEW"} else 1 if quality_result["status"] == "FAIL" else 2
        if a.cmd == "security-audit":
            audit_result = audit.execute(root, a.tool, a.unit, a.digest, a.allow_network) if a.run else audit.plan(root, a.tool, a.unit)
            print(json.dumps(audit_result, indent=2))
            return 0 if audit_result["status"] in {"PASS", "PREVIEW"} else 1 if audit_result["status"] == "FAIL" else 2
        if a.cmd == "security":
            security_result = security.scan_with_triage(root)
            if a.triage_template:
                print(json.dumps(review_records.triage_template(security_result), indent=2))
                return 0
            print(json.dumps(security_result, indent=2))
            effective = security.effective_status(security_result)
            return 1 if effective == "FAIL" else 2 if effective == "REVIEW" else 0
        if a.cmd in ("benchmark", "visual-regression", "reconcile-fixture"):
            if not a.run:
                print(json.dumps({"status": "NOT_RUN", "note": "Explicit --run on trusted synthetic fixture only"}))
                return 2
            if a.cmd == "reconcile-fixture":
                raw = quality.read(root, a.file)
                if raw is None:
                    raise Stop("Fixture missing")
                pilot_result = pilots.reconcile(json.loads(raw))
            else:
                before = None
                if a.baseline:
                    raw = quality.read(root, a.baseline)
                    if raw is None or digest(raw) != a.baseline_digest:
                        raise Stop("Exact reviewed baseline digest required")
                    before = json.loads(raw)
                if a.cmd == "benchmark":
                    if before is not None and a.threshold is None:
                        raise Stop("Explicit comparison threshold required")
                    pilot_result = benchmark.measure(a.size, a.repeats)
                    if before is not None:
                        pilot_result["comparison"] = benchmark.compare(before, pilot_result, a.threshold)
                        pilot_result["status"] = pilot_result["comparison"]["status"]
                else:
                    pilot_result = visual.capture(root, a.fixture, a.screenshots)
                    if before is not None:
                        pilot_result["comparison"] = visual.compare(before, pilot_result, a.tolerance)
                        pilot_result["status"] = pilot_result["comparison"]["status"]
            print(json.dumps(pilot_result, indent=2))
            return 0 if pilot_result["status"] == "PASS" else 1 if pilot_result["status"] == "FAIL" else 2
        if a.cmd in ("route", "packet"):
            if secure_context.sensitive(a.task):
                raise Stop("Potential sensitive task description")
            risk = a.risk if a.cmd == "route" else manifest(root)["risk"]
            if a.ai_node and not a.ai_observations:
                raise Stop("AI node requires explicit quota observations")
            if a.ai_observations and safe_path(root, META + "/project.json").exists():
                risk = max((risk, manifest(root)["risk"]), key=RISK.index)
            if a.ai_observations:
                risk = routing.resource_risk(root, risk)
            _, domain_catalog = framework_index()
            selected = routing.route(root, a.task, profile=a.profile, kind=a.kind, risk=risk,
                                     roles={x["name"] for x in skills_catalog()},
                                     domains={x["number"] for x in domain_catalog})
            if a.ai_observations:
                raw = quality.read(root, a.ai_observations)
                if raw is None:
                    raise Stop("AI observations missing")
                selected["ai_resources"] = routing.resource_recommendation(root, selected, raw, node_id=a.ai_node)
            if a.cmd == "route":
                print(json.dumps(selected, indent=2))
                held = selected.get("ai_resources", {}).get("status") == "HOLD"
                return 2 if selected["status"] == "PROFILE_REVIEW_REQUIRED" or held else 0
            if selected["status"] != "PLANNED":
                raise Stop("Explicit profile required for ambiguous workspace")
            try:
                _, item = active_task(root)
            except Stop:
                item = None
            handoff = coordination.remote_status(root, item) if item else {"remote_verified": False, "remote_status": "NOT_RUN"}
            advice = selected.get("ai_resources")
            if not 1000 <= a.limit <= 64000:
                raise Stop("Context limit must be 1000..64000")
            cap = min(a.limit, advice["context_budget_bytes"]) if advice else a.limit
            files = [] if advice and advice["status"] == "HOLD" else a.file
            value = bridge.packet(context_packet(root, files, cap), selected, handoff, a.ai, a.task)
            print(json.dumps(bridge.export(value, output=a.out, apply=a.apply,
                                          expected_digest=a.digest, writer=atomic), indent=2, ensure_ascii=True))
            return 0
        if a.cmd == "ai-intelligence":
            from rar_os.services import ai_intelligence
            if not a.input:
                raise Stop("Preflight requires project-relative --input metadata")
            path = safe_path(root, a.input)
            if not path.is_file():
                raise Stop("AI intelligence metadata missing")
            with path.open("rb") as stream:
                raw = stream.read(ai_intelligence.MAX_INPUT + 1)
            observed = state(root)
            result = ai_intelligence.preflight(ai_intelligence.parse(raw), observed)
            if state(root) != observed:
                raise Stop("Git state changed during intelligence preflight")
            emit(result)
            return 2 if result["status"] == "HOLD" else 0
        if a.cmd == "decision":
            from rar_os.services import decision_intelligence
            path = safe_path(root, a.input)
            if not path.is_file():
                raise Stop("Decision metadata missing")
            with path.open("rb") as stream:
                result = decision_intelligence.evaluate_bytes(stream.read(decision_intelligence.MAX_INPUT + 1))
            emit(result)
            return 0 if result["status"] == "SELECTED_ADVISORY" else 2
        if a.cmd == "ai-usage":
            return ai_usage_command(root, a)
        if a.cmd == "context":
            if not 1000 <= a.limit <= 64000:
                raise Stop("Context limit must be 1000..64000")
            return context(root, a)
        if a.cmd == "prompt":
            return prompt(root, a)
        if a.cmd == "task-start":
            return task_start(root, a)
        if a.cmd == "checkpoint":
            return checkpoint(root, a)
        if a.cmd == "tasks":
            return tasks(root, a)
        if a.cmd in ("resume", "handover"):
            _, item = active_task(root)
            s = state(root)
            if item.get("branch") != s["branch"]:
                raise Stop("Task branch mismatch")
            handoff = coordination.remote_status(root, item, verify=a.verify_remote)
            print(json.dumps({"task": item, **handoff}, indent=2))
            return 2 if a.verify_remote and not handoff["remote_verified"] else 0
        if a.cmd == "validate":
            if not 1 <= a.timeout <= 900:
                raise Stop("Timeout must be 1..900 seconds")
            return validate(root, a)
        if a.cmd == "release":
            return release(root)
        if a.cmd == "roadmap":
            if a.action == "init":
                existing = roadmap_svc.load(root)
                if existing is not None:
                    raise Stop("Roadmap already exists; do not overwrite silently")
                candidate = roadmap_svc.build_default_roadmap(
                    root, name=a.name, repository=a.repository, risk_tier=a.risk
                )
                result = (
                    roadmap_svc.apply_write(root, candidate, expected_digest=a.digest, writer=atomic, operation="roadmap-init", summary="Initial opt-in roadmap v1")
                    if a.apply else roadmap_svc.plan_write(root, candidate, operation="roadmap-init", summary="Initial opt-in roadmap v1")[0]
                )
                print(json.dumps(result, indent=2))
                return 0
            data = roadmap_svc.load(root)
            if data is None:
                raise Stop("No .rar-ai/roadmap.json found; run 'roadmap init' first")
            if a.action == "validate":
                print(json.dumps(roadmap_svc.validate_roadmap(data), indent=2))
                return 0
            if a.action == "show":
                print(json.dumps(data, indent=2))
                return 0
            proj = progress_svc.project_progress(root, data)
            print(json.dumps(proj["views"], indent=2))
            return 0
        if a.cmd == "progress":
            data = roadmap_svc.load(root)
            if data is None:
                raise Stop("No .rar-ai/roadmap.json found; run 'roadmap init' first")
            proj = progress_svc.project_progress(root, data, max_age_seconds=a.max_age)
            print(json.dumps(proj, indent=2))
            return 0
        if a.cmd == "github-evidence":
            git_info = state(root)
            ev = github_sync.fetch_evidence(
                a.repo,
                allowed_repos=a.allow_repo,
                branch=a.branch,
                expected_head=git_info.get("head"),
                live=a.live,
                limit=a.limit,
                max_pages=a.max_pages,
                required_workflows=a.required_workflow or None,
                timeout=a.timeout,
            )
            print(json.dumps(ev, indent=2))
            return 0 if ev["status"] in ("OK", "OFFLINE_FALLBACK") else 2
        if a.cmd == "lifecycle":
            roots = list(a.project_root) if a.project_root else [str(root)]
            if a.use_registry:
                roots.extend(str(p) for p in lifecycle.load_registered_roots())
            rep = lifecycle.portfolio_lifecycle(roots, KIT, max_age_seconds=a.max_age)
            print(json.dumps(rep, indent=2))
            return 0
        if a.cmd == "portfolio":
            return portfolio(a, root)
        if a.cmd == "report":
            return report(root, a)
    except (Stop, OSError, ValueError) as exc:
        print("STOP: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
