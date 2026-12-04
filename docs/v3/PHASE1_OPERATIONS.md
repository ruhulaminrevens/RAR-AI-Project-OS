# Phase 1 — Project intelligence and onboarding

T310: `python rar.py --root PROJECT discover` scans marker filenames, lockfile names and tool availability only. No manifest contents, package install, network or arbitrary commands. Bounded depth 3, directories 128, entries 4096, units 64; hidden/dependency/data/nested Git paths excluded. Ambiguity or incomplete scan selects generic and requests review. Existing status/adopt root-only behavior retained; use explicit --profile to override. No dependency versions or framework certification inferred.

T311: original minimal Python, Node and static web starters. Use existing empty separate directory outside Git worktrees, never a live project. Preview:
```powershell
python rar.py scaffold --profile python --target C:/Projects/NewApp
```
Copy plan_digest (bound to target, profile and starter bytes) from JSON and apply:
```powershell
python rar.py scaffold --profile python --target C:/Projects/NewApp --apply --digest PREVIEW_DIGEST
```
No Git initialization, dependency install or network. Review files, then explicitly initialize Git in the new directory (`git init -b ai/setup`), stage/commit reviewed starter, adopt with chosen profile. Python: unittest; Node: node --test (Node 20+); static: serve loopback and inspect. These are minimal starter fixtures, not complete business applications.

T312: existing schema-1 manifest still supported; adoption remains create-only. Migration preview `python rar.py --root PROJECT migrate --profile node` (omit profile to keep current). Apply on clean ai/ branch with `migrate --apply --digest PREVIEW_DIGEST` and same override if used. Exact before/after hash, branch and head bound. Writes only project.json and exact original .rar-ai/project.schema1.backup.json via journal. Keep project-local keys, checks, state, decisions, tasks, template lock and custom files. New schema 2 root unit explicit; discover suggestions are not auto-adopted; validate remains root-only until adapter phase. Already schema 2 returns no-op unless conflicting profile override. Backup may contain the same sensitive data as original manifest; review both before committing or sharing. Do not store secrets in manifest. Rollback: inspect journal first; on a reviewed task branch compare backup with prior Git manifest, manually restore only project.json from verified original/backup, retain backup until review, then commit separately. Do not reset other project files. Journal recovery remains manual. No version bump or app repo changes.

Limitations: trusted single-writer target, no hostile concurrent writer guarantee; tool existence not version verification; scanner does not inspect all files; Node/Flutter/PHP detection does not imply automated deployment or full stack validation.
