# 03 · v3.0 Implementation Roadmap

**Status:** historical implementation roadmap; Phase 0–5 scoped changes merged, T360 release gate blocked. See [current acceptance](T360_FINAL_ACCEPTANCE.md) for actual evidence and unresolved items. Dates are not commitments. Release numbers are proposed milestones, not existing versions. Avoid release bumps for minor tasks; publish milestones only when explicitly approved.

## 1. Milestone sequence

| Phase | Proposed milestone | Deliverable | Exit gate |
|---|---|---|---|
| 0 | foundation before v2.5 | safety, policy, execution/evidence contracts | P0 negative fixtures; no unsafe default |
| 1 | v2.5 | project intelligence + scaffold | scratch + existing fixture, no overwrite |
| 2 | v2.6 | routing, context, orchestration | deterministic routing, safe handoff |
| 3 | v2.7 | testing, security, performance | required gates and approved adapters |
| 4 | v2.8 | build, release, staging | artifact identity and authorized staging |
| 5 | v2.9 | reliability, UI, pilot | health, restore/recovery, supported-stack pilots |
| 6 | v3.0 | stable platform | all mandatory acceptance gates, owner review |

Critical path T300 → T301/T302 → T310 → T311 → T320 → T330 → T340 → T350 → T360. Parallelize only non-overlapping worktrees/scopes. No big-bang rewrite.

## 2. Execution rules for every work package

Create a task record with ID, owner, current base SHA, branch ai/<id>-<slug>, exact scope, exclusions, acceptance IDs and risk. Read project-local rules; confirm current source; preserve existing behavior. Run baseline tests first for affected modules, add negative cases, then CI. Record commands, environment/tool versions, UTC, actual results and remaining limitations. Commit/push/review only in authorized scope. Merge and production deployment are separate. A failed gate is BLOCKED, not waived silently. Checkpoint after each coherent task and use remote-verified handoff to continue. Never overwrite production data, auto-run external scripts, force-push or mass update application repos.

## 3. Work packages (dependencies, implementation, acceptance)

| ID / priority | Depends | Scope / concrete output | Acceptance (required evidence) |
|---|---|---|---|
| T300 P0 | v2.4 baseline | ADRs, threat model, versioned plan/evidence/policy schemas; baseline CLI contract snapshots; governance review | Current 48-test suite + browser job; unsafe states rejected; branch rules evidence recorded; manual gate if unenforceable |
| T301 P0 | T300 | Extract paths/Git/policy/runner services with compatibility wrappers | Existing CLI/tests pass; stale head, path escape, symlink/reparse, wrong root/branch, unapproved command and env leakage negative tests |
| T302 P0 | T300 | Unify installer/adopt/sync planning; journal and interrupted-write recovery | Preview no writes; local changes retained; stale plan and interrupted apply fail safely; old manifest and template lock read unchanged |
| T303 P0 | T301 | Evidence contract, bounded output and process tree timeout; required gate evaluator | oversized output capped, child cleanup tested per OS, missing tool/skip/stale head not PASS; report no raw secrets |
| T304 P0 | T301 | CI governance/supply chain hardening | Review/update supported action pins, restrict permissions, verify required checks or document unenforced, no secret exposure from PR fixtures |
| T310 P1 | T301/T302 | Read-only discover: root + bounded workspace units, stack/lockfile/tool markers and confidence | Python, Node, PHP, Flutter, static and ambiguous/multi-stack fixtures; no arbitrary execution; exclusions and limits visible |
| T311 P1 | T310 | Create-only scaffold Python/static/Node minimal fixtures; manual template review, Git init explicit | New empty directory to valid fixture; no overwrite on nonempty/unsafe target; preview identical plan; no network/install default |
| T312 P1 | T310/T302 | Existing project onboarding, schema 1→2 preview, safe profile override | Existing state/decisions/tasks/local edits preserved; repeat adoption idempotent or safe blocked; migration rollback documented |
| T320 P1 | T310/T303 | Task router uses existing domains/roles and reviewed adapter registry | deterministic same input; no duplicate roles; ambiguous stack requires override; unsupported capabilities explicit |
| T321 P0 | T301/T320 | Context allowlist/budget, sanitized work packets and export review | bounded output, truncation metadata, excluded secret/PII paths and synthetic secret variants; no automatic external send |
| T322 P0 | T321 | Task ownership/scope overlap and remote verification; local-only vs remote handoff | stale base/head rejected; conflicting paths blocked; separate worktree integration; no distributed lock claim without verified CAS |
| T323 P1 | T320/T322 | Optional provider bridge interface (manual packets first) | No provider key required; one approved adapter pilot if available; missing provider reports NOT RUN; no simulated autonomous work |
| T330 P1 | T303/T310 | Python, Node, static, PHP adapter check/build-plan discovery | reviewed manifests/lockfile scripts; missing tool, empty suites, wrong cwd fail/NOT RUN; actual fixture tests |
| T331 P0 | T303/T321 | Security adapter: secret scan coverage, reviewed dependency/SAST tools, severity policy | true/false positive synthetic fixtures, values suppressed, scanned/skipped counts; unapproved installs blocked; critical findings gate |
| T332 P1 | T330 | Visual QA: approved baseline comparison, interaction/keyboard/a11y fixtures | positive and intentional regression fixtures, reduced-motion responsive states, reviewed screenshot baseline, no automatic golden approval |
| T333 P1 | T330 | Performance adapter, comparable synthetic workloads and before/after evidence | environment and inputs matched; thresholds project-defined; unavailable metric NOT_MEASURED; no production load |
| T334 P1 | T330/T331 | Flutter/WordPress/Supabase/Tally/Excel pilot adapters; additional stacks queued | Each separately tested with real tooling or classified limited/guidance; finance synthetic balance and no duplicate posting |
| T340 P1 | T330/T331 | Build artifact contract, lockfile/toolchain pin, digest and SBOM/provenance | build from reviewed SHA, artifact verification, tampered digest rejected; reproducibility evidence or limitations |
| T341 P0 | T340/T303 | Release gate and promotion plan | required checks, exact artifact/environment, approval and stale evidence negative tests; release preview cannot deploy |
| T342 P0 | T341 | First staging adapter (local/static or isolated sandbox) and rollback contract | authorized stage only, smoke and rollback to previous artifact, failed deploy stops; no default production credentials |
| T343 P1 | T342 | DB migration/backup contract and project-specific adapters (opt-in) | synthetic backup restore and forward-compatible migration; unsafe target or absent rollback blocks; no live migration |
| T350 P1 | T342 | Read-only health probes, incident/runbook model, optional telemetry | timeout and stale/unavailable status, bounded network, sanitized logs; no scheduler/monitoring claim without configured service |
| T351 P0 | T350/T343 | Controlled recovery plans, scoped approval and duplicate prevention | restore drill with isolated data; failed recovery reported; ambiguous financial posting stops for reconciliation |
| T352 P2 | T303/T350 | Command Center UI using real evidence contracts | sticky sidebar, ScrollSpy/mobile drawer, keyboard, dark/light, no fabricated KPI, no XSS, no external assets default |
| T353 P1 | T334/T342 | Representative scratch-to-staging and existing-project pilots | verified fixtures per declared Tier A, tool/OS scope listed; real-app adoption only by separate approval |
| T360 P0 | T300–T353 required scope | v3 release candidate, migration guide, acceptance matrix, release notes, signed/attested artifacts where supported | all mandatory gates pass, no unresolved P0, independent review, verified artifacts, rollback and documented unsupported features |

T334 does not promise all five adapters will reach Tier A in one release. Split into child tasks with capability-specific tests; v3 declares only verified scope. T323 optional provider runtime may remain unavailable without preventing manual workflow use, but cannot be advertised as implemented orchestration.

## 4. Representative test matrix

| Test lane | Cases | Release gate |
|---|---|---|
| Core CLI | Windows/macOS/Linux x Python 3.11–3.13 (expand only after verification) | All baseline + new unit/contract tests pass |
| Safety | traversal, symlink/reparse, dirty/stale head, malformed JSON, secret export, process timeout, partial writes | Expected block/recovery in each supported OS |
| Scratch | empty Python/static/Node target, scaffold, adopt, task, validate, build, stage | Per-adapter declared actions actual PASS |
| Existing repo | local customization, monorepo, schema 1 upgrade, sync conflict | Existing source/state untouched outside scope |
| UI | desktop/mobile, theme, keyboard, reduced motion, overflow, console error, approved visual comparison | Actual automated results plus manual review |
| Native | Flutter SDK/Android, Windows SDK, other declared tools | Actual native runner/build evidence; no web substitute |
| Finance | synthetic debit/credit, precision, authorization, idempotency, reconciliation, delayed/out-of-order events | zero unexplained imbalance or duplicate in fixtures; no live posting |
| Commerce/PWA | sandbox checkout/stock, offline/reconnect, stale cache, auth isolation | expected behavior, no real charge/customer data |
| Security | scoped secret/dependency/SAST/a11y where relevant; exceptions tracked | no unresolved blocking finding; exact scanner version/scope |
| Build & release | artifact tamper, wrong commit/environment, failed CI, missing approval | all negative scenarios blocked |
| Reliability | timeout, stale health, rollback/restore, failed recovery | verified synthetic drill; target-specific approvals |

## 5. v3.0 definition of done (hard release gate)

- Versioned contracts and backward compatibility proven; no unreviewed destructive changes.
- All baseline matrix jobs and mandatory new policy, adapter, build and recovery checks pass at reviewed commit; report skips as skips.
- Supported adapters list exact validated actions, platforms, toolchain and evidence. At least Python/static/Node scratch-to-isolated-stage paths are target mandatory, subject to actual fixture validation; PHP and others only if tested.
- No unresolved P0 findings or missing mandatory approval; no production claims from local score alone. Document any P1 deferred feature and narrow supported scope accordingly.
- Real project-specific acceptance, security/data integrity, backup and restore evidence for any production pilot; no claim that v3 certifies every application.
- Reproducible or documented artifact build, checksum, SBOM/provenance where applicable; verify release asset and rollback path.
- Documentation/README and upgrade guide, stable CLI, migration plan, manual user guide and accessible command center reviewed.
- Owner authorizes release after CI and independent review; application rollouts are separate scoped tasks.

## 6. Proposed first task — ready to start

**Task ID:** T300. **Goal:** establish enforceable, testable safety and contract baseline without changing production behavior.  
**Branch:** ai/T300-safety-contracts (create from latest verified main when execution starts, not necessarily original audit SHA).  
**Scope:** docs/ADRs, schemas/, focused tests, baseline CLI output snapshots; only minimal code changes necessary for contract validators.  
**Excluded:** feature scaffolding, provider installation, broad rar.py refactor, auto merge, version bump, all application/production writes.  
**Acceptance:** schema definitions for plan/result/approval, threat model and decisions, existing tests unchanged/pass, negative fixtures for wrong head/approval/target, baseline command contracts captured, explicit governance limitation and next task. No actual release.

Copy-paste execution prompt:

```text
Implement T300 only from latest verified main of
ruhulaminrevens/RAR-AI-Project-OS. Read docs/v3/README.md and all three
blueprint documents, then existing protocol and relevant code/tests.
Verify current branch/head, CI and task ownership; create a clean scoped
ai/T300-safety-contracts branch if authorized. Preserve v2.4 CLI, 20 domains,
13 roles, managed templates and user state. Add versioned plan/result/
approval contracts, threat model, CLI contract snapshots and negative
fixtures. Do not implement subsequent phases or bump VERSION. Run focused
and full tests, record commands and actual evidence, review diff, persist
approved checkpoint, and prepare PR. Never claim production certification
or bypass CI/branch restrictions. Report exact blocker and next safe action.
```

## 7. Adoption sequence for owner projects

Pilot on a disposable synthetic/new project first. Then select low-risk static/PHP project or isolated clone, followed by eCommerce staging and mobile/desktop test environments. Finance/Tally/Supabase is last: synthetic reconciliations and access control first, then staging with scoped approval. No mass rollout. For each project record source baseline, kit version, adapter tier, sync preview, project-specific tests, review, rollback and next action. Keep project-local release policy.

**Completion of this roadmap document is not completion of any implementation task.**
