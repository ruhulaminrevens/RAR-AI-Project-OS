# Phase 0 operations and limitations

Trusted, single-writer project only. Existing commands stay; explicit validate --run executes reviewed local code. No raw test output is exported by default. It is not a sandbox, credentials on disk and network may remain accessible to reviewed code. Untrusted or production execution requires real OS/container isolation and independently authenticated approvals. New policy.execute_reviewed is a library boundary, not a new user-facing executor; it refuses missing host attestation and does not implement a provider or remote approval service. On a completed local run it returns a schema-v1 result record bound to the exact plan and observed commit, with UTC times, status and limitations. It does not return raw subprocess bytes or assert artifact provenance. Use approved native executables; Windows arbitrary .bat/.cmd checks are blocked. The existing Flutter SDK flutter.bat analyze/test checks are retained as a narrowly scoped exception with conservative path and fixed arguments; the Windows test uses a synthetic batch fixture, not an installed Flutter SDK. PATH and temp/OS variables retained, unrelated tokens not inherited. A trusted command may still access disk or network. POSIX process groups and Windows kill-on-close Job Object with explicit process synchronization target ordinary descendants; no hostile-process containment claim.

Template operations use a root .rar-transaction.json marker. Preview does not create it. If interrupted, preserve marker and files; inspect:
```powershell
python rar.py --root "C:/Projects/PROJECT" journal
```
Review changed paths and Git diff. Restore before-state from verified source or complete the intended after-state manually, keeping local modifications. Do not reset or delete work blindly. Once all entries match the same before/after state, acknowledge exact digest:
```powershell
python rar.py --root "C:/Projects/PROJECT" journal --acknowledge DIGEST
```
This removes only the marker. A malformed/partial marker requires manual investigation. No automatic rollback or resume of arbitrary journal instructions. Concurrent external writers/TOCTOU remain outside guarantees. Re-run preview and commit reviewed work separately.

CI: checkout v7.0.1 (3d3c42e5aac5ba805825da76410c181273ba90b1), setup-python v7.1.0 (6d4fd22b20465ccc0f7354476588e8df7c9ca0e0), tag/commit verification via official GitHub releases API on 2026-12-04. References: https://github.com/actions/checkout/releases/tag/v7.0.1 and https://github.com/actions/setup-python/releases/tag/v7.1.0 . Dependency update PRs are review-only. Existing browser pin unchanged; transitive lock/provenance not implemented in Phase 0. Private repo main protection disabled and rulesets endpoint restricted; ADR 0002 remains binding manual procedure, not technical enforcement. No unattended production actions.
