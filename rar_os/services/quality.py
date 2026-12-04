"""Reviewed stack plans; explicitly executed trusted local checks only."""
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import sys
from ..core.git import git, state, require_branch
from ..core.paths import Stop, safe_path
from ..core.runner import run_trusted
from .discovery import PROFILES
from .context import sensitive

MAX_FILES = 64
MAX_READ = 262144


def read(root, rel):
    p = safe_path(root, rel)
    if not p.is_file():
        return None
    with p.open("rb") as stream:
        data = stream.read(MAX_READ + 1)
    if len(data) > MAX_READ:
        raise Stop("Review file exceeds size limit")
    return data


def tracked(root):
    raw = git(root, "ls-files", "-z")
    rows = [x for x in raw.split("\0") if x]
    if len(rows) > 20000:
        raise Stop("Tracked inventory exceeds review limit")
    return rows


def plan(root, profile, unit="."):
    if profile not in PROFILES:
        raise Stop("Unknown profile")
    s = state(root)
    cwd = safe_path(root, unit, directory=True)
    if not cwd.is_dir():
        raise Stop("Unit directory missing")
    prefix = "" if unit == "." else unit + "/"
    paths = [p[len(prefix):] for p in tracked(root) if p.startswith(prefix)]
    markers, checks, builds, notes = [], [], [], []
    def marker(name):
        data = read(cwd, name)
        if data is not None:
            markers.append({"path": name, "sha256": hashlib.sha256(data).hexdigest()})
        return data
    def command(tool, args, kind):
        exe = sys.executable if tool == "python" else shutil.which(tool)
        checks.append({"tool": tool, "argv": args, "kind": kind,
                       "available": bool(exe), "executable": str(Path(exe).absolute()) if exe else None})
    if profile == "python":
        for name in ("pyproject.toml", "requirements.txt", "uv.lock", "poetry.lock"):
            marker(name)
        if any(p.startswith("tests/") and Path(p).name.startswith("test") and p.endswith(".py") for p in paths):
            command("python", ["-m", "unittest", "discover", "-s", "tests", "-v"], "unittest")
        builds.append("Review pyproject build backend and lockfile; no automatic build/install")
    elif profile == "node":
        data = marker("package.json")
        for name in ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock"):
            marker(name)
        if data:
            try:
                obj = json.loads(data)
            except ValueError:
                raise Stop("Invalid package manifest") from None
            if not isinstance(obj, dict) or not isinstance(obj.get("scripts", {}), dict):
                raise Stop("Invalid package scripts")
            notes.append("Recognized script names: " + ", ".join(k for k in ("test", "lint", "build") if k in obj.get("scripts", {})))
            # No arbitrary package scripts run, including lifecycle hooks.
            if any(re.search(r"(?:^|/)(?:test|tests)/.*\.(?:js|mjs|cjs)$|(?:^|/)[^/]+\.test\.(?:js|mjs|cjs)$", p) for p in paths):
                command("node", ["--test"], "node-test")
            builds.append("Review package build script and package-manager lockfile; build not executed")
    elif profile in ("php", "wordpress"):
        marker("composer.json")
        marker("composer.lock")
        php = [p for p in paths if p.endswith(".php") and not p.startswith(("vendor/", "node_modules/"))]
        if len(php) > MAX_FILES:
            raise Stop("PHP lint scope too large; choose a smaller unit")
        for name in sorted(php):
            safe_path(cwd, name)
            if sensitive(name):
                raise Stop("Sensitive path requires manual review")
            command("php", ["-l", name], "php-lint")
        if "tests/smoke.php" in php:
            command("php", ["tests/smoke.php"], "php-smoke")
        builds.append("Review Composer packaging; WordPress requires isolated WP integration separately")
    elif profile == "static-web":
        if marker("index.html") is not None:
            checks.append({"tool": "internal", "argv": ["index.html"], "kind": "static", "available": True})
        builds.append("Static asset inventory; no bundler assumed")
    elif profile == "flutter":
        marker("pubspec.yaml")
        marker("pubspec.lock")
        command("flutter", ["analyze"], "flutter-analyze")
        command("flutter", ["test"], "flutter-test")
        builds.append("Android/iOS SDK build and device integration require separate reviewed environment")
    elif profile == "supabase-pwa":
        marker("supabase/config.toml")
        notes.append("RLS, migrations and offline/cache tests require isolated database and application fixtures")
    elif profile in ("financial-tally", "excel-mis"):
        notes.append("Use synthetic reconciliation fixture command; actual Tally/Excel integration not run")
    if not checks:
        notes.append("No runnable adapter check discovered; configure project-specific validation")
    body = {"schema": 1, "root": str(root), "unit": unit, "git": s, "profile": profile,
            "markers": markers, "checks": checks, "build_review": builds, "notes": notes,
            "status": "PREVIEW", "execution": "NOT_RUN", "scope": "limited adapter checks, not release certification"}
    body["plan_digest"] = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


class StaticParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lang = False
        self.title = False
        self.assets = []
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "html":
            self.lang = bool(d.get("lang"))
        if tag == "title":
            self.title = True
        if tag == "script" and "src" in d:
            self.assets.append(d["src"])
        if tag == "link" and d.get("rel") == "stylesheet":
            self.assets.append(d.get("href", ""))


def static_check(root):
    try:
        raw = read(root, "index.html")
        p = StaticParser()
        p.feed(raw.decode("utf-8"))
        if not p.lang or not p.title or len(p.assets) > 64:
            return False
        return all(bool(x) and safe_path(root, x).is_file() for x in p.assets)
    except (Stop, OSError, ValueError, AttributeError):
        return False


def execute(root, profile, unit, expected_digest, timeout=120):
    baseline = require_branch(root, clean=True)
    p = plan(root, profile, unit)
    if p["plan_digest"] != expected_digest or p["git"] != baseline:
        raise Stop("Exact clean task-branch preview required")
    cwd = safe_path(root, unit, directory=True)
    results = []
    for row in p["checks"]:
        if state(root) != baseline:
            raise Stop("Workspace changed during checks")
        kind, tool = row["kind"], row["tool"]
        if tool == "internal":
            status = "PASS" if static_check(cwd) else "FAIL"
            results.append({"kind": kind, "status": status})
            continue
        exe = sys.executable if tool == "python" else shutil.which(tool)
        if exe and str(Path(exe).absolute()) != row["executable"]:
            raise Stop("Reviewed executable changed")
        if not exe:
            results.append({"kind": kind, "status": "NOT_RUN", "reason": "tool unavailable"})
            continue
        outcome = run_trusted([str(Path(exe).absolute()), *row["argv"]], cwd, timeout)
        status = outcome.status
        if kind == "unittest" and not re.search(rb"Ran\s+[1-9][0-9]*\s+tests?", outcome.output):
            status = "FAIL"
        if kind == "node-test" and not re.search(rb"(?:# tests|tests)\s+[1-9][0-9]*", outcome.output):
            status = "FAIL"
        results.append({"kind": kind, "status": status, "exit": outcome.exit_code,
                        "captured_bytes": outcome.captured_bytes})
    current = state(root) == baseline
    status = ("PASS" if results and all(x["status"] == "PASS" for x in results) and current else
              "FAIL" if any(x["status"] == "FAIL" for x in results) or not current else "NOT_RUN")
    return {"schema": 1, "status": status, "plan_digest": expected_digest,
            "profile": profile, "head": baseline["head"], "results": results,
            "tree_unchanged": current, "release_authorized": False,
            "note": "Limited checks only. No raw output, install, build or deployment; trusted local code, not a sandbox."}
