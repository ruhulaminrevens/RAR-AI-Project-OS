#!/usr/bin/env python3
"""Preview/create missing template files only. No Git writes or network calls."""
import argparse
from pathlib import Path
import subprocess
import sys
from rar_os.core import journal
from rar_os.core.paths import safe_path, Stop, linked
from rar_os.core.git import require_branch, state
from rar import atomic

TEMPLATE = Path(__file__).resolve().parent / 'template'


def classify(root, source):
    rel = source.relative_to(TEMPLATE)
    try:
        dest = safe_path(root, rel)
        local = journal.current(root, rel.as_posix())
        return journal.classify(local, journal.digest(source.read_bytes())), rel, dest
    except Stop:
        return "UNSAFE", rel, root / rel


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--target', required=True)
    p.add_argument('--apply', action='store_true')
    p.add_argument('--skip-conflicts', action='store_true', help='Copy missing files only; still report conflicting files and return nonzero.')
    a = p.parse_args()
    root = Path(a.target).expanduser().resolve()
    if not root.is_dir() or root == root.parent or root == TEMPLATE.parent or TEMPLATE.parent in root.parents or root in TEMPLATE.parent.parents:
        print('Refusing invalid, central-kit, ancestor, or nested target; use a separate existing project directory.', file=sys.stderr)
        return 2
    try:
        journal.ensure_clear(root)
    except Stop as exc:
        print("STOP:", exc)
        return 2
    try:
        sources = []
        for source in sorted(TEMPLATE.rglob('*')):
            rel = source.relative_to(TEMPLATE)
            if "__pycache__" in rel.parts or source.suffix == ".pyc":
                continue
            if linked(source):
                raise Stop("Linked template source: " + rel.as_posix())
            if source.is_file():
                sources.append(source)
        plan = [classify(root, source) for source in sources]
    except (Stop, OSError) as exc:
        print("STOP:", exc)
        return 2
    for status, rel, _ in plan:
        if status != 'SAME':
            print(f'{status:9} {rel.as_posix()}')
    count = lambda label: sum(x[0] == label for x in plan)
    print('Summary:', ', '.join(f'{k}={count(k)}' for k in ('CREATE','SAME','CONFLICT','UNSAFE')))
    if count('UNSAFE') or (count('CONFLICT') and not a.skip_conflicts):
        print('STOP: unsafe path or differing existing file. No changes made. Preserve and review existing content.')
        return 2
    if not a.apply:
        print('PREVIEW ONLY. No files changed.')
        return 2 if count('CONFLICT') else 0
    if not count('CREATE'):
        print('No missing files. Nothing written.')
        return 2 if count('CONFLICT') else 0
    try:
        probe = git(root, 'rev-parse', '--show-toplevel')
    except FileNotFoundError:
        print('Git is required to check target safety before applying. No files changed.')
        return 2
    if probe.returncode == 0:
        if Path(probe.stdout.strip()).resolve() != root:
            print('STOP: target is not the root of its Git worktree.')
            return 2
        status = git(root, 'status', '--porcelain', '--untracked-files=all')
        branch = git(root, 'branch', '--show-current')
        if status.returncode or status.stdout.strip() or branch.returncode or not branch.stdout.strip() or branch.stdout.strip() in ('main','master'):
            print('STOP: use a clean, named task branch (not main/master). No files changed.')
            return 2
    elif (root / '.git').exists() or any(root.iterdir()):
        print('STOP: cannot verify Git worktree. For new projects, use an empty folder or initialize a clean task branch.')
        return 2
    try:
        baseline = require_branch(root, clean=True) if probe.returncode == 0 else None
        writes = [(rel.as_posix(), None, (TEMPLATE / rel).read_bytes())
                  for status, rel, dest in plan if status == "CREATE"]
        guards = [(rel.as_posix(), journal.current(root, rel.as_posix())) for status, rel, dest in plan]
        # Recheck the plan classification, not just the current hashes.
        for status, rel, _ in plan:
            if classify(root, TEMPLATE / rel)[0] != status:
                raise Stop("Template plan changed")
        def recheck():
            if baseline is not None and require_branch(root, clean=True) != baseline:
                raise Stop("Stale Git baseline")
            if baseline is None and any(root.iterdir()):
                raise Stop("New target is no longer empty")
        journal.apply(root, "install", writes, guards, atomic, recheck)
    except (OSError, RuntimeError, Stop) as e:
        print(f"STOP: {e}. Preserve interrupted journal; no automatic deletion.")
        return 2
    print(f"Created {len(writes)} missing files. No existing file overwritten. No commit/push performed.")
    if count('CONFLICT'):
        print('INCOMPLETE: merge remaining instruction differences manually; do not replace live project state.')
        return 2
    return 0

if __name__ == '__main__':
    sys.exit(main())
