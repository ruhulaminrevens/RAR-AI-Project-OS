#!/usr/bin/env python3
"""Publish this extracted kit to a new private GitHub repository using the user's CLI."""
import argparse
from pathlib import Path
import subprocess
import sys

OWNER = 'ruhulaminrevens'
REPO = OWNER + '/RAR-AI-Project-OS'
ROOT = Path(__file__).resolve().parent


def run(*args, capture=False):
    return subprocess.run(args, cwd=ROOT, check=True, text=True, capture_output=capture)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    a = parser.parse_args()
    print(f'Target: {REPO} (PRIVATE). Source: {ROOT}')
    print('Plan: check authenticated owner, refuse existing Git worktree, stage only explicit kit paths, commit, create new private repo, push main, verify remote SHA and visibility.')
    if not a.apply:
        print('PREVIEW ONLY. No repository created.')
        return 0
    try:
        owner = run('gh','api','user','--jq','.login',capture=True).stdout.strip()
        if owner.casefold() != OWNER.casefold():
            print('STOP: GitHub CLI owner mismatch.')
            return 2
        probe = subprocess.run(['git','rev-parse','--is-inside-work-tree'],cwd=ROOT,capture_output=True,text=True)
        if probe.returncode == 0 or (ROOT/'.git').exists():
            print('STOP: already inside a Git repository. Use a fresh extracted kit. Do not retry blindly after partial publication.')
            return 2
        expected = {'README.md','.gitignore','install.py','publish.py','template','tests'}
        optional = {'rar.py', 'docs', '.github', 'VERSION', 'CHANGELOG.md', 'rar_os', 'schemas', 'scaffolds',
                    'scripts', 'AGENTS.md', 'CONTRIBUTING.md', 'LICENSE', 'SECURITY.md', '.gitattributes'}
        expected.update(name for name in optional if (ROOT/name).exists())
        unexpected = {p.name for p in ROOT.iterdir()} - expected - {'__pycache__'}
        if unexpected:
            print('STOP: unexpected root entries:', ', '.join(sorted(unexpected)))
            return 2
        for name in expected:
            folder = ROOT/name
            if folder.is_symlink():
                print('STOP: symlink in kit:', folder.relative_to(ROOT)); return 2
            for path in folder.rglob('*') if folder.is_dir() else ():
                if path.is_symlink():
                    print('STOP: symlink in kit:',path.relative_to(ROOT)); return 2
        # Only stage the known template and test files; review package before executing.
        run('git','init','-b','main')
        run('git','add','--',*sorted(expected))
        run('git','diff','--cached','--stat')
        run('git','commit','-m','Initialize RAR AI Project OS')
        run('gh','repo','create',REPO,'--private','--source','.','--remote','origin','--push')
        local = run('git','rev-parse','HEAD',capture=True).stdout.strip()
        remote = run('git','ls-remote','origin','refs/heads/main',capture=True).stdout.split()
        visibility = run('gh','repo','view',REPO,'--json','visibility','--jq','.visibility',capture=True).stdout.strip()
        if not remote or remote[0] != local or visibility != 'PRIVATE':
            print('Publication not verified: remote SHA or visibility differs. Inspect GitHub.')
            return 2
        print(f'VERIFIED: https://github.com/{REPO} | PRIVATE | main {local}')
        return 0
    except (OSError,subprocess.CalledProcessError) as e:
        print(f'STOP: {e}. Inspect local and GitHub state; a partial repository/commit may exist. No force or overwrite attempted.')
        return 2

if __name__ == '__main__':
    sys.exit(main())
