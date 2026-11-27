#!/usr/bin/env python3
"""Preview/create missing template files only. No Git writes or network calls."""
import argparse
from pathlib import Path
import subprocess
import sys

TEMPLATE = Path(__file__).resolve().parent / 'template'


def classify(root, source):
    rel = source.relative_to(TEMPLATE)
    dest = root / rel
    for parent in reversed(dest.parents):
        if parent == root or root in parent.parents:
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                return 'UNSAFE', rel, dest
    if dest.is_symlink() or (dest.exists() and not dest.is_file()):
        return 'UNSAFE', rel, dest
    if not dest.exists():
        return 'CREATE', rel, dest
    return ('SAME' if dest.read_bytes() == source.read_bytes() else 'CONFLICT'), rel, dest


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
    plan = [classify(root, s) for s in sorted(TEMPLATE.rglob('*')) if s.is_file()]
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
    created = []
    try:
        for status, rel, dest in plan:
            if status != 'CREATE':
                continue
            if classify(root, TEMPLATE / rel)[0] != 'CREATE':
                raise RuntimeError(f'Path changed after preview: {rel}')
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as handle:
                handle.write((TEMPLATE / rel).read_bytes())
            created.append(rel.as_posix())
    except (OSError, RuntimeError) as e:
        print(f'STOP: {e}. Partial creation possible; inspect these newly created files: {created}. No automatic deletion.')
        return 2
    print(f'Created {len(created)} missing files. No existing file overwritten. No commit/push performed.')
    if count('CONFLICT'):
        print('INCOMPLETE: merge remaining instruction differences manually; do not replace live project state.')
        return 2
    return 0

if __name__ == '__main__':
    sys.exit(main())
