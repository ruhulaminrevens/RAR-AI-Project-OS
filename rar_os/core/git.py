"""Read-only Git identity and task-branch checks, no credential use."""
import os
from pathlib import Path
import subprocess
import re
from .paths import Stop


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if k.upper() in
           {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL",
            "HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "XDG_CONFIG_HOME", "PROGRAMDATA"}}
    # Preserve trusted local/system Git configuration (including core.autocrlf
    # and safe.directory). Drop ambient GIT_* overrides and credentials.
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    try:
        p = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=30, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Stop("Git unavailable or timed out") from exc
    if p.returncode:
        raise Stop("Git check failed: " + args[0])
    return p.stdout.strip()


def state(root):
    root = Path(root).resolve()
    top = Path(git(root, "rev-parse", "--show-toplevel")).resolve()
    if top != root:
        raise Stop("Select the repository root, not a nested folder")
    return {"branch": git(root, "branch", "--show-current") or "DETACHED",
            "head": git(root, "rev-parse", "HEAD"),
            "dirty": bool(git(root, "status", "--porcelain", "--untracked-files=all"))}


def require_branch(root, clean=False):
    s = state(root)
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


def repository(root):
    """Local origin identity only; not proof of a remote HEAD."""
    raw = git(root, "config", "--local", "--get", "remote.origin.url")
    m = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                     r"([A-Za-z0-9-]+/[A-Za-z0-9_.-]+)", raw)
    if not m:
        raise Stop("Unsupported or credential-bearing origin")
    return m.group(1).removesuffix(".git")
