# Hybrid Engineering Platform — operating guide (v2.0.0 Mission Control)

Python 3.11+ (supported runtime) and Git required. No mandatory AI API, subscription, server or new dependencies. The CLI is a local deterministic assistant; it never commits, pushes, merges, deploys, installs external tools or makes production writes. Use the existing AGENTS.md and project protocol alongside it.

## First use (Windows PowerShell)
From the central kit folder:
```powershell
python rar.py --version
python rar.py --help
python rar.py --root "X:\GitHub\MyProject" doctor
python rar.py --root "X:\GitHub\MyProject" scan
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

## Health, prompts and insight (v2)
```powershell
python rar.py --root "X:\GitHub\MyProject" doctor                 # 15 checks, score, grade, next actions
python rar.py --root "X:\GitHub\MyProject" health --min-score 80  # exit 1 below 80 (CI gate)
python rar.py --root "X:\GitHub\MyProject" scan                   # tracked-file secret scan, values never printed
python rar.py --root "X:\GitHub\MyProject" tasks                  # all tasks with state counts
python rar.py --root "X:\GitHub\MyProject" tasks --id T101        # one task with its timeline
python rar.py --root "X:\GitHub\MyProject" prompt --ai claude --mode continue --lang bn
python rar.py --root "X:\GitHub\MyProject" prompt --ai chatgpt --mode handover --out handover.md
python rar.py --root "X:\GitHub\MyProject" report --html report.html
python rar.py skills
python rar.py skills --name security-engineer
python rar.py skills --sources                    # external skill directory map (25 categories)
python rar.py skills --sources --category devops  # one category, its link and RAR roles
python rar.py framework                 # central Engineering Framework: 15 sections, 20 domains
python rar.py framework --section 10    # Definition of Done
python rar.py framework --domain 14     # Testing & QA
```
The Engineering Framework (`.rar-ai/ENGINEERING_FRAMEWORK.md`) is a managed template file installed in every project and updated through `sync`. Apply it selectively; project rules and PROTOCOL.md safety take precedence.
`doctor` exits 1 when any check fails; `health` only fails on `--min-score`. The score weights each check (PASS full, WARN half, FAIL zero; INFO is not scored). It is a local guide, not a release approval. `scan` is pattern-based, reads only tracked files under 1 MB, skips binaries and does not inspect Git history; rotate any real credential it finds. `prompt` reuses the secret-filtered `context` bundle, so review it before pasting into an external AI. HTML outputs are create-only and never overwrite a file.

Output style: on a terminal commands print a colour view; when piped they print JSON, exactly like v1. Force either with `--format pretty` or `--format json` before the subcommand. `NO_COLOR=1` disables colour.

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
No live GitHub Projects synchronization, remote agent runtime, distributed task lock, AI quota API, production health collector or deployment adapters are implemented. Task ownership is a local convention; coordinate branches/owners through GitHub. Context filtering is conservative but not a guarantee against all secrets; review output before sharing. No automatic release/version bump. The health score and secret scan are local aids, not attestations. The supported hybrid baseline is intended for isolated pilot projects before finance/production adoption.
