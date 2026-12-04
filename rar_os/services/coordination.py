"""Local common-Git-directory coordination, no distributed lease or network lock."""
import contextlib
import json
from pathlib import Path
import re
from ..core.git import git, state, require_branch, repository
from ..core.paths import Stop, linked, safe_path
from ..core.journal import digest

ACTIVE = {"ACTIVE", "REVIEW", "BLOCKED"}


def scopes(root, values):
    values = values or ["."]
    if len(values) > 64:
        raise Stop("Too many scope paths")
    clean = []
    for rel in values:
        safe_path(root, rel, directory=(rel == "." or (root / rel).is_dir()))
        clean.append(rel.casefold())
    return sorted(set(clean))


def overlaps(a, b):
    return any(x == "." or y == "." or x == y or x.startswith(y + "/") or y.startswith(x + "/")
               for x in a for y in b)


def common_dir(root):
    p = Path(git(root, "rev-parse", "--git-common-dir"))
    p = p if p.is_absolute() else root / p
    if linked(p) or not p.is_dir():
        raise Stop("Invalid common Git directory")
    return p.resolve()


@contextlib.contextmanager
def locked(root):
    folder = common_dir(root)
    lock = folder / "rar-local-coordination.lock"
    if linked(lock):
        raise Stop("Unsafe coordination lock")
    try:
        with lock.open("x", encoding="ascii") as f:
            f.write("Local advisory lock; inspect before manual recovery\n")
    except FileExistsError:
        raise Stop("Local coordination busy or interrupted; inspect common Git directory") from None
    try:
        yield folder
    finally:
        lock.unlink()


def records(folder):
    p = folder / "rar-local-claims.json"
    if linked(p):
        raise Stop("Unsafe claim registry")
    if not p.exists():
        return []
    with p.open("rb") as f:
        raw = f.read(262145)
    if len(raw) > 262144:
        raise Stop("Claim registry too large")
    try:
        rows = json.loads(raw)
        if not isinstance(rows, list) or len(rows) > 128:
            raise ValueError()
        for row in rows:
            if (not isinstance(row, dict) or set(row) != {"task", "owner", "branch", "base", "root", "scopes"}
                or not all(isinstance(row[k], str) for k in ("task", "owner", "branch", "base", "root"))
                or not isinstance(row["scopes"], list) or not row["scopes"] or
                not all(isinstance(x, str) for x in row["scopes"])):
                raise ValueError()
        return rows
    except (ValueError, TypeError):
        raise Stop("Invalid claim registry; manual review required") from None


def save(folder, rows, writer):
    p = folder / "rar-local-claims.json"
    if linked(p):
        raise Stop("Unsafe claim registry")
    writer(p, (json.dumps(rows, indent=2) + "\n").encode(),
           expected=digest(p.read_bytes()) if p.exists() else None, create=not p.exists())


def claim(root, task, owner, paths, baseline, *, writer, write_task):
    scope = scopes(root, paths)
    with locked(root) as folder:
        if require_branch(root) != baseline:
            raise Stop("Task baseline changed")
        rows = records(folder)
        if len(rows) >= 128:
            raise Stop("Local claim registry limit reached")
        if any(row["task"] == task or overlaps(scope, row["scopes"]) for row in rows):
            raise Stop("Conflicting local worktree claim")
        record = {"task": task, "owner": owner, "branch": baseline["branch"],
                  "base": baseline["head"], "root": str(root.resolve()), "scopes": scope}
        save(folder, rows + [record], writer)
        # If interrupted, preserve the claim to block overlapping work.
        write_task(scope)


def checkpoint(root, item, observed, new_state, *, owner, writer, write_task):
    if item.get("branch") != observed["branch"]:
        raise Stop("Task branch mismatch")
    if owner is not None and owner != item.get("owner"):
        raise Stop("Task owner mismatch")
    base = item.get("base", "")
    if not isinstance(base, str) or not re.fullmatch(r"[0-9a-f]{40}", base):
        raise Stop("Task base missing or invalid")
    try:
        git(root, "merge-base", "--is-ancestor", base, observed["head"])
    except Stop:
        raise Stop("Task base is not an ancestor of current head") from None
    with locked(root) as folder:
        if require_branch(root) != observed:
            raise Stop("Checkpoint baseline changed")
        rows = records(folder)
        matches = [r for r in rows if r["task"] == item["id"]]
        if item.get("scope_paths") is not None:
            if len(matches) != 1:
                raise Stop("Local claim missing; coordinate ownership before resuming")
            r = matches[0]
            if (r["owner"], r["branch"], r["base"], r["root"], r["scopes"]) != (
                    item["owner"], item["branch"], item["base"], str(root.resolve()), item["scope_paths"]):
                raise Stop("Claim identity mismatch")
            if item.get("owner_required", True) and owner is None:
                raise Stop("Explicit --owner required for scoped checkpoint")
        elif any(overlaps(["."], r["scopes"]) for r in rows):
            raise Stop("Legacy task conflicts with a local claim")
        write_task()
        if new_state in {"DONE", "CANCELLED"} and matches:
            save(folder, [r for r in rows if r["task"] != item["id"]], writer)


def remote_status(root, item, *, verify=False):
    s = state(root)
    if item.get("branch") != s["branch"]:
        raise Stop("Task branch mismatch")
    result = {"local_git": s, "remote_verified": False, "remote_status": "NOT_RUN",
              "tested_head": item.get("observed_head"), "checkpoint_head": s["head"],
              "note": "Remote equality is not approval or validation; checkpoint/tested SHA may differ."}
    if not verify:
        return result
    if s["dirty"] or s["branch"] == "DETACHED":
        result["remote_status"] = "LOCAL_DIRTY"
        return result
    # Restrict network to explicitly recognized GitHub origin. No URL secrets,
    # fetch, push or arbitrary remote helpers. Trusted local Git config required.
    try:
        repo = repository(root)
        ref = "refs/heads/" + s["branch"]
        if not re.fullmatch(r"refs/heads/ai/[A-Za-z0-9._/-]+", ref):
            raise Stop("Unsupported remote branch")
        raw = git(root, "ls-remote", "--exit-code", "https://github.com/" + repo + ".git", ref)
        parts = raw.split("\t")
        if len(parts) != 2 or parts[1] != ref or not re.fullmatch(r"[0-9a-f]{40}", parts[0]):
            raise Stop("Unexpected remote response")
        result["remote_head"] = parts[0]
        if state(root) != s:
            result["remote_status"] = "LOCAL_CHANGED"
        else:
            result["remote_verified"] = parts[0] == s["head"]
            result["remote_status"] = "MATCH" if result["remote_verified"] else "STALE"
    except Stop:
        result["remote_status"] = "UNAVAILABLE"
    return result
