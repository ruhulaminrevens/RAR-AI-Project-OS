# Upgrade and rollback guide — stable v2.4.0 to reviewed development candidate

Do not install an unreleased candidate on production projects. Use disposable clone or nonproduction task branch; keep stable kit separately. Record current kit SHA/tag, application SHA, manifest, template lock, state, decisions and task files; commit reviewed source and make an independent backup. Never store credentials in manifest or commit them with backup.

1. Verify downloaded candidate ZIP against CI checksum and candidate.json exact source SHA. Unsigned local integrity only. Do not confuse candidate with published release. Extract into new separate directory outside project.
2. Check `python rar.py --version` (still 2.4.0), help, skills and framework. Existing 20 domains/13 roles unchanged.
3. On clean named ai/ task branch run `doctor` and `sync --preview`. Review every managed change/conflict; preserve AGENTS/local instructions. Apply only approved missing/managed changes with `sync --apply`, then review diff and commit.
4. Schema 1 remains supported; migration optional. Preview `migrate` (explicit profile only if intended), review digest; apply with same options and exact digest on clean task branch. Original manifest backup is `.rar-ai/project.schema1.backup.json`; treat as equally sensitive. Review/commit only approved changes.
5. Run native `quality` preview and reviewed run, existing `validate --run`, `security`, `observe`, and project-specific tests. No external data transfer by default; review all context packets manually.
6. If interrupted, inspect `journal`; restore before-state or reconcile exact after-state manually, then acknowledge exact digest only when all match. Do not reset unrelated source. For manifest rollback restore exact original bytes from independently verified backup or reviewed prior Git revision; preserve all other state, then test with prior stable kit. Keep backup until reviewed.
7. Local static stage rollback only: preview, verify previous slot and receipt; explicit apply. Unresolved receipts require manual reconciliation; do not delete to bypass. No actual DB rollback; disposable SQLite drill only.
8. Production adoption requires separate scoped approval, actual app tests, security and backup/restore evidence. No mass rollout.

See [Phase 0–5 guides](README.md) and [capability matrix](SUPPORTED_CAPABILITIES.md). Published v2.4.0 release remains available at https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases/tag/v2.4.0.
