# Upgrade and rollback guide

## v3.2.0 to v3.3.0

Existing manifests, task records and roadmap files keep working. No data migration.

1. Central kit: `git fetch origin --tags && git switch --detach v3.3.0`, then `python rar.py --version` (3.3.0).
2. Each adopted project, on a clean named `ai/` task branch: `python rar.py --root PROJECT sync` (preview). An unmodified v3.2.0 project shows 34 UPDATE and 2 CREATE (`.claude/agents/rar-reviewer.md`, `.rar-ai/claude-settings.example.json`). Review, `sync --apply`, review the diff, commit.
3. If `CLAUDE.md` was edited locally it is kept or reported as a conflict. Replace the sentence that asks Claude to read `AGENTS.md` with a line containing only `@AGENTS.md`.
4. Optional: `python rar.py --root PROJECT claude-code --markdown` (read-only). The permission example stays inactive until the owner copies rules to `.claude/settings.json`.
5. `security` now uses the effective status when a committed, owner-signed triage record matches; see `docs/REVIEW_EVIDENCE.md`. Without a record it behaves as before. Evidence recorded for one roadmap node no longer satisfies another node's gate, so review `progress` output after the upgrade.
6. Rollback: `git switch --detach v3.2.0` in the central kit, then `sync` preview/apply on a task branch restores the v3.2.0 content. Sync does not delete files, so remove the two created files in a reviewed commit.

## v3.0.0 to v3.1.0

v3.1.0 is backward compatible with v3.0.0 and v2.4.0 manifests, task records, roadmap files and Command Center options. It adds commands and managed guidance only; no data migration.

1. Central kit: `git fetch origin --tags && git switch --detach v3.1.0`, then `python rar.py --version` (3.1.0). Optionally verify the release ZIP against its `.sha256` file.
2. Each adopted project, on a clean named `ai/` task branch: `python rar.py --root PROJECT sync` (preview). Expect UPDATE for `AGENTS.md`, `.rar-ai/DESIGN_GUIDE.md`, `ENGINEERING_FRAMEWORK.md`, `PROMPTS.md`, `ROLE_PLAYBOOK.md`, `SKILL_SOURCES.md` and `USAGE_OPTIMIZATION.md`; locally edited managed files show as conflicts and are never overwritten. Review, `sync --apply`, review the diff, commit.
3. Optional: `python rar.py --root PROJECT performance audit` (read-only). To opt in to benchmarks and budgets add `.rar-ai/performance.json` (see `docs/PERFORMANCE_ENGINE.md`) in a reviewed commit. Projects without it behave exactly as on v3.0.0, including `release`.
4. Optional references (Design Studio, applications, AI Intelligence, Find Skills) are catalog-only; nothing is installed.
5. Rollback: `git switch --detach v3.0.0` in the central kit, then `sync` preview/apply on a task branch restores the v3.0.0 managed files. Remove `.rar-ai/performance.json` in a reviewed commit if added; local benchmark receipts in `<git-common-dir>/rar-performance/` can be deleted safely.

## v2.4.0 to v3.0.0

Do not install an unreleased candidate on production projects. Use disposable clone or nonproduction task branch; keep stable kit separately. Record current kit SHA/tag, application SHA, manifest, template lock, state, decisions and task files; commit reviewed source and make an independent backup. Never store credentials in manifest or commit them with backup.

1. Verify downloaded candidate ZIP against CI checksum and candidate.json exact source SHA. Unsigned local integrity only. Do not confuse candidate with published release. Extract into new separate directory outside project.
2. Check `python rar.py --version` (3.0.0), help, skills and framework. Existing 20 domains/13 roles unchanged.
3. On clean named ai/ task branch run `doctor` and `sync --preview`. Review every managed change/conflict; preserve AGENTS/local instructions. Apply only approved missing/managed changes with `sync --apply`, then review diff and commit.
4. Schema 1 remains supported; migration optional. Preview `migrate` (explicit profile only if intended), review digest; apply with same options and exact digest on clean task branch. Original manifest backup is `.rar-ai/project.schema1.backup.json`; treat as equally sensitive. Review/commit only approved changes.
5. Run native `quality` preview and reviewed run, existing `validate --run`, `security`, `observe`, and project-specific tests. No external data transfer by default; review all context packets manually.
6. If interrupted, inspect `journal`; restore before-state or reconcile exact after-state manually, then acknowledge exact digest only when all match. Do not reset unrelated source. For manifest rollback restore exact original bytes from independently verified backup or reviewed prior Git revision; preserve all other state, then test with prior stable kit. Keep backup until reviewed.
7. Local static stage rollback only: preview, verify previous slot and receipt; explicit apply. Unresolved receipts require manual reconciliation; do not delete to bypass. No actual DB rollback; disposable SQLite drill only.
8. Production adoption requires separate scoped approval, actual app tests, security and backup/restore evidence. No mass rollout.
9. Opt-in Roadmap & Unified Command Center: existing v2.4.0 manifests and task records work unchanged. To opt in on a clean `ai/` task branch, preview `python rar.py --root PROJECT roadmap init --repository OWNER/REPO`, review the canonical digest, and apply with `--apply --digest DIGEST`. Generate a read-only offline dashboard with `command-center --out PATH.html` (preview then `--apply --digest DIGEST`). To roll back roadmap adoption, remove `.rar-ai/roadmap.json` on a reviewed branch without altering `.rar-ai/project.json` or `.rar-ai/task-state/`.

See [Phase 0–5 guides](README.md), [Windows one-click acceptance](WINDOWS_ONE_CLICK_ACCEPTANCE.md), and [capability matrix](SUPPORTED_CAPABILITIES.md). Published v2.4.0 release remains available at https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases/tag/v2.4.0.
