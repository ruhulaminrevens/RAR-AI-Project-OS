"""Create-only original minimal starters, without install or Git mutation."""
from pathlib import Path
from ..core import journal
from ..core.paths import Stop, linked, safe_path

STARTERS = ("python", "static-web", "node")


def target_root(target, kit):
    p = Path(target).expanduser().absolute()
    if any(linked(x) for x in [p, *p.parents]):
        raise Stop("Linked scaffold target/ancestor")
    p = p.resolve()
    if not p.is_dir() or p == p.parent or p == kit or kit in p.parents or p in kit.parents:
        raise Stop("Use an existing separate empty directory")
    if any((a / ".git").exists() or linked(a / ".git") for a in [p, *p.parents]):
        raise Stop("Scaffold target must be outside existing Git worktrees")
    if any(p.iterdir()):
        raise Stop("Scaffold target must be empty; use adopt for existing projects")
    return p


def plan(kit, profile):
    if profile not in STARTERS:
        raise Stop("Unsupported starter profile")
    src = kit / "scaffolds" / profile
    files = []
    for p in sorted(src.rglob("*")):
        if linked(p):
            raise Stop("Unsafe starter source")
        if p.is_file():
            rel = p.relative_to(src).as_posix()
            if "__pycache__" in p.parts or p.suffix == ".pyc":
                continue
            files.append((rel, None, p.read_bytes()))
    if not files:
        raise Stop("Starter missing")
    return files


def fingerprint(root, profile, writes):
    import json
    return journal.digest(json.dumps([str(root), profile, [(rel, journal.digest(data)) for rel, _, data in writes]],
                                     separators=(",", ":")).encode())


def scaffold(target, kit, profile, *, apply, expected_digest, writer):
    root = target_root(target, kit)
    writes = plan(kit, profile)
    for rel, _, _ in writes:
        safe_path(root, rel)
    digest = fingerprint(root, profile, writes)
    report = {"status": "PREVIEW", "profile": profile, "target": str(root),
              "plan_digest": digest, "files": [{"path": r, "sha256": journal.digest(d)} for r, _, d in writes],
              "git_initialized": False, "dependencies_installed": False,
              "next": "Review files; initialize Git explicitly on ai/ task branch, commit starter, then adopt --apply."}
    if apply:
        if expected_digest != digest:
            raise Stop("Apply requires exact preview --digest")
        journal.apply(root, "scaffold", writes, [], writer,
                      lambda: target_root(root, kit))
        report["status"] = "CREATED"
    return report
