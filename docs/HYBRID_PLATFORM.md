# Hybrid Engineering Platform — operating guide

Python 3.11+ (supported runtime) and Git required. No mandatory AI API, subscription, server or new dependencies. The CLI is a local deterministic assistant; it never commits, pushes, merges, deploys, installs external tools or makes production writes. Use the existing AGENTS.md and project protocol alongside it.

## First use (Windows PowerShell)
From the central kit folder:
```powershell
python rar.py --version
python rar.py --help
python rar.py --root "X:\GitHub\MyProject" doctor
python rar.py --root "X:\GitHub\MyProject" adopt --profile python
```
Review the preview, then use a clean committed `ai/<task>-<slug>` branch and add `--apply`. For a brand-new folder, initialize Git and create an initial commit on a task branch first; `init` is an alias of adopt. Existing files are never replaced during adoption. Unknown customized files are preserved and require manual review. The old installer remains supported.

## Daily work
```powershell
python rar.py --root "X:\GitHub\MyProject" status
python rar.py --root "X:\GitHub\MyProject" task-start --id T101 --goal "Fix login" --acceptance "Login test passes" --scope "auth" --owner "owner"
python rar.py --root "X:\GitHub\MyProject" context --file src/auth.py
python rar.py --root "X:\GitHub\MyProject" validate
python rar.py --root "X:\GitHub\MyProject" validate --run
python rar.py --root "X:\GitHub\MyProject" checkpoint --summary "Implemented" --next "Review and push" --state REVIEW
python rar.py --root "X:\GitHub\MyProject" handover
```
Only execute tests from a trusted checkout. The initial built-in executable checks cover Python unittest and Flutter analyze/test. For other profiles, configure reviewed project-specific checks in .rar-ai/project.json, for example a `checks` property with value `[["php", "-l", "index.php"]]`. Preview with `validate --custom`, then explicitly execute with `validate --custom --run`. Configured checks are never executed implicitly; commands run trusted project code and may have side effects. Review them before execution. Use non-destructive local/staging checks only; do not configure production actions as tests. Local test evidence is in Git metadata, not a remote attestation. A DONE task requires local passing validation at the current clean commit; it does not mean production readiness. A checkpoint changes tracked files, so review and commit after it. Remote verify separately.

## Update existing projects
```powershell
python rar.py --root "X:\GitHub\MyProject" sync --preview
python rar.py --root "X:\GitHub\MyProject" sync --apply
```
The sync engine compares prior managed-file hash, local hash and incoming hash. It updates untouched files, retains local-only edits, and refuses both-side changes or locally deleted managed files. It does not perform an automatic text merge. Resolve conflicts manually and review the resulting diff; do not falsify baseline hashes. State, decisions, tasks, secrets and app source are never managed by sync. No files are deleted.

## Portfolio and release
```powershell
python rar.py --root "X:\GitHub\MyProject" portfolio --register
python rar.py --root "X:\GitHub\MyProject" portfolio --html rar-dashboard.html
python rar.py --root "X:\GitHub\MyProject" release
```
Portfolio is a local snapshot of explicitly registered Git worktrees (registry under ~/.rar-os). HTML output is local only. Release is a readiness preview; no deployment is performed. GitHub remote CI, project-specific checks, risk review, backup, rollback and approval remain required.

## Limits and next stages
No live GitHub Projects synchronization, remote agent runtime, distributed task lock, AI quota API, production health collector or deployment adapters are implemented. Task ownership is a local convention; coordinate branches/owners through GitHub. Context filtering is conservative but not a guarantee against all secrets; review output before sharing. No automatic release/version bump. The supported hybrid baseline is intended for isolated pilot projects before finance/production adoption.
