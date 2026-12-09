> **Archived design record (2026-12-09).** Superseded by the shipped v3.0.0 Roadmap Engine and Unified Engineering Command Center; see `docs/v3/ADRs/0003-rme-roadmap-baseline.md` and `docs/releases/v3.0.0.md`. Kept unchanged below for design rationale. Not shipped in 3.0: RME-09 (provider adapter experiment), RME-10 representative pilot acceptance, and Python/Node scratch-to-stage. Gates described here as mandatory were closed or waived by the owner as recorded in `docs/v3/RELEASE_GATE.json`. Originally proposed in PR #20.

# Interactive Project Engineering Roadmap & Visual Command Center

Status: proposed, design-only workstream. Created 2026-12-05. Baseline: main a770044f509446caac4138ea7fa8321ae51c7b82 (Phase 5, VERSION 2.4.0). Do not merge this workstream into T360 branches. Implementation starts only after verified stable baseline; refresh this plan against that exact commit. No version bump, publication, deployment or automatic project adoption.

## 1. Boundaries and reuse

- Keep each application repository authoritative; the central kit supplies contracts, adapters, templates and UI. Do not centralize customer or financial data.
- Reuse rar.py task-start/checkpoint/tasks/portfolio/report; rar_os/core contracts, policy, evidence, git, paths, runner and journal; discovery, routing, context, coordination, quality, security/audit, visual, benchmark, artifacts, promotion, staging, observability, recovery and command_center services.
- Preserve v2.4 CLI and task schema 1 readers, existing tasks, manifest, local customizations and history. No forced migration. Core stays dependency-free; optional network/UI tooling explicit. No automatic provider requests, GitHub writes, paid APIs, production writes, or approval inference.
- Existing command_center.py renders point-in-time offline evidence. Extend it with a shared projected model rather than replace it. Local Git handoff is not distributed lock; local health is not production readiness.

## 2. Proposed data and trust model

Project-owned .rar-ai/roadmap.json (opt-in): schema version, canonical project identity, revision, milestones (stable IDs and ordering), nodes (stable ID, title, domain, milestone, task_ref, dependencies, acceptance IDs, weight integer, optional estimate), declared required gates and exclusions. No commands, credentials, arbitrary URLs or executable fields. Reuse existing task-state records by reference; do not duplicate task status. Validate limits, uniqueness, references, acyclic graph, weights, safe paths and version. Preview/apply via existing reviewed digest and journal patterns; no silent overwrite. Local estimates and task metadata are planning data, not evidence.

Projected runtime evidence: repo/head, branch, observed timestamp, provider and environment, artifact digest where applicable, check ID, status, source identity, scope, limitations. Preserve existing evidence shape; add a versioned projection if required. Reject wrong repository/head/environment, stale/missing/ambiguous evidence; do not equate local check with remote CI or self-review with independent approval. Statuses: NOT_STARTED, ACTIVE, BLOCKED, REVIEW, VERIFIED_DONE, STALE, UNKNOWN, NOT_APPLICABLE (only explicit scoped rationale). No fabricated percentage for unknown plan. Weight-based verified completion = sum eligible verified node weights / sum eligible planned weights; show unknown/unverified separately; denominator changes require plan revision and audit history. Completion, health and release readiness are independent. Mandatory gates never waived by percentage.

Dependency DAG: deterministic topological ordering; reject duplicate, dangling and self edges, cycles; show blocked dependencies; estimate-based critical path only when required estimates exist; no fake date/schedule. Parallel scopes only under current coordination boundary. Milestone/sprint/kanban are views of same model, not competing sources.

## 3. Sequenced work packages

| ID | Depends | Scope and files (proposed) | Mandatory acceptance |
|---|---|---|---|
| RME-00 | T360 closure | Baseline refresh and ADR; supported capability matrix | Exact reviewed main SHA; no unresolved P0; mandatory CI, independent review, verified artifacts; no new release unless authorized |
| RME-01 | RME-00 | roadmap.v1 schema + roadmap.py; versioned opt-in migration | Strict bounded schema, backward compatibility, dry-run no writes, stale digest refusal, no overwritten state |
| RME-02 | RME-01 | dependencies.py | Deterministic DAG, cycle/dangling/duplicate/self-loop rejection, blocker propagation; unit and adversarial tests |
| RME-03 | RME-01,02 | progress.py, evidence projection | Missing, stale, wrong-head, wrong-environment, skipped and failed checks never counted as verified; denominator change audit; release gates independent |
| RME-04 | RME-03 | command_center extension, roadmap and task detail views | Keyboard, mobile drawer, sticky sidebar, ScrollSpy, active parent, reduced motion, dark/light, no overflow, CSP/XSS, accessible labels, offline export |
| RME-04A | RME-03 | Optional PulsoIcon semantic icon registry and motion policy | Pinned reviewed subset, license notices, offline/CSP, reduced motion, contrast, size and actual browser checks; see §4.1 |
| RME-05 | RME-04,04A | milestones/sprints/kanban/timeline; optional estimates | One source of truth; accessible filters; no fabricated date or hidden blockers |
| RME-06 | RME-03 | optional github_sync read-only adapter | Explicit repo allowlist and opt-in; least privilege; pagination/rate-limit/timeout, sanitized errors; no token persistence, exact head evidence; offline fallback and fixture tests |
| RME-07 | RME-04,04A,05,06 | unified portfolio and evidence refresh | Local registry reuse, per-project risk and evidence isolation, freshness timestamps, partial failure visible, no silent network |
| RME-08 | RME-07 | lifecycle gate dashboard and existing stage/recovery integration | Exact artifact binding, failed or unavailable checks block; no automatic external mutation; rollback requirements visible |
| RME-09 | RME-08 | optional provider-neutral adapter experiment | Manual mode remains; no mandatory API or subscriptions; explicit scope, reviewed result; unsupported runtime NOT_RUN |
| RME-10 | RME-08 | cross-platform and representative pilot acceptance | Existing CLI regression suite, Python/Node/static fixtures, scoped PHP/Flutter/WordPress/Supabase/Tally capabilities honestly classified; independent review and artifact integrity; no production data |

RME-09 is optional and is not evidence of autonomous orchestration unless actual authorized provider integration is tested. RME-10 completion means agreed supported scope accepted, not every conceivable software stack supported.

## 4. UI and operating model

Overview -> Roadmap (expandable DAG, node detail and blockers) -> Tasks (kanban and list) -> Milestones / timeline -> GitHub evidence -> Validation & security -> Artifacts / stage / release -> Reliability -> Handover. Desktop sticky independently scrollable sidebar, ScrollSpy, active parent; mobile drawer, keyboard focus, escape, reduced motion. Read-only default, local export; no automatic background daemon. Distinguish plan, observed evidence, assumptions and unsupported actions; no invented KPIs.

New CLI command names are proposals only: roadmap plan/validate/show, progress, roadmap export, github evidence refresh. Match existing parser conventions and preview/apply policy after baseline review. Avoid multiple state stores.

### 4.1 PulsoIcon — optional reviewed icon provider (owner-requested, 2026-12-05)

Source: [CityPulso/PulsoIcon-Package](https://github.com/CityPulso/PulsoIcon-Package), reviewed main commit `b13f966ab49104e7be6d4392ec8f9c55cc6bc32d`, source package version 6.2.1. [Core README](https://github.com/CityPulso/PulsoIcon-Package/blob/b13f966ab49104e7be6d4392ec8f9c55cc6bc32d/packages/core/README.md), [package manifest](https://github.com/CityPulso/PulsoIcon-Package/blob/b13f966ab49104e7be6d4392ec8f9c55cc6bc32d/packages/core/package.json), [license](https://github.com/CityPulso/PulsoIcon-Package/blob/b13f966ab49104e7be6d4392ec8f9c55cc6bc32d/LICENSE). Upstream describes 9,955 icons and per-icon motion, 35 core recipes, framework-free data and a DOM animation player that requires optional Motion peer dependency when used. The source version is verified; npm publication, dependency integrity, and runtime compatibility are not yet tested. Full recursive upstream inventory was truncated; review limited to manifest, docs, license and selected source files.

**RME-04A (depends on RME-03 and stable RME-00): Icon & Motion Design System.** Implement a semantic icon registry shared by Command Center, roadmap, task views, milestone/timeline, validation, security, release and portfolio UI. Prefer selected, verified upstream icon data (or generated static frames) as a small deterministic local SVG subset, with accessible text fallback. No blanket migration to React, CDN, entire icon catalog, remote scripts, npm install at app runtime or new mandatory dependency. The default Python CLI and exported offline HTML remain self-contained. An optional, separately reviewed dev-time generator may use exact pinned package versions and integrity lock; only audited generated assets enter the kit. Do not execute arbitrary upstream build scripts merely to fetch icons. Evaluate a small opt-in motion layer separately; native upstream DOM player requires Motion and cannot be represented as a zero-dependency import. Local CSS/JS adaptations may be used if licensed and tested; distinguish them from upstream motion parity.

| Semantic slot | Verified upstream icon source key | Use |
|---|---|---|
| Overview | layout-dashboard | Command Center |
| Roadmap | route | Dependency navigation |
| Repository | git-branch | Branch/commit |
| Security | shield-check | Security evidence |
| Milestone | calendar | Schedule |
| GitHub | brand-github | Provider identity, not endorsement |
| Health | activity | Observability |

Seven source files checked at the pinned commit. Keep semantic keys stable even if icon provider changes. Do not use icons or animation alone to represent pass/fail, blocked status, warnings or irreversible actions.

**Acceptance (RME-04A):** review source hashes, package provenance/lock integrity and applicable third-party notices; distribute the complete upstream LICENSE and preserve source comments/attributions for copied or adapted assets; comply with trademark terms. Static export works offline with existing CSP and no external requests, no untrusted SVG markup/event attributes, no external references or runtime arbitrary SVG injection. Restrict imported SVG elements/attributes to a reviewed allowlist; unknown keys render a safe fallback. Verify currentColor, consistent sizing, readable contrast on both themes (including OS/explicit theme mismatch), keyboard focus, accessible control labels, no layout shift/overflow and mobile/touch behavior. Disable nonessential animation for reduced motion; no perpetual motion, no animation that falsely suggests verified completion, no hover-only controls. Establish and measure small subset byte budget and render/interaction regressions before merge; no fabricated performance benefit. Test deterministic local export, CSP/XSS, visual and keyboard regressions and actual browser motion if enabled. Native/React/Vue/other framework packages are optional guidance for individual application repositories; no auto-install in existing projects.

Status: design inclusion only; no upstream runtime dependency, assets or license redistribution added yet. Integrate after T360 closure, with RME-04A acceptance before unified dashboard acceptance. Preserve all previously agreed gates.

### 4.2 RME-04A pinned asset intake checkpoint (2026-12-06)

Read-only preflight: seven exact upstream icon definitions were fetched at the §4.1 pinned commit. Git blob IDs (under packages/core/src/icons/):

| Source | Blob SHA |
|---|---|
| layout-dashboard.ts | 27a06bfeee1bd1eb0286961d86860886eabec31c |
| route.ts | 49fc751fb3cbcdec3d458415f96a4d04778b23f2 |
| git-branch.ts | 261ba46e73a84d7db3c2f444269c4830b0b9e60b |
| shield-check.ts | 37c9312af758a7db1faec64bfd09952ed6f0062d |
| calendar.ts | ba3b25f4ceb8fd2476a8cc0a6cffc2730c87387b |
| brand-github.ts | b84729a4544d7660d2decf8a18299e05fb6b6f79 |
| activity.ts | fd77033d9a3d1818cc657545ae5810d1ac2c4097 |

Pinned LICENSE blob: 19c35a748caeda0ab5092ae08501e9ec008612a0. Includes ISC and third-party notices; preserve applicable attribution and trademark restrictions. Source definitions use path, rect and circle geometry. Proposed initial allowlist: path(d), rect(x,y,width,height,rx), circle(cx,cy,r); reject unknown elements/attributes, invalid geometry, executable markup, external references and event handlers. Construct from validated data, never evaluate upstream TypeScript or accept arbitrary user SVG. Static fallback first; optional local motion separately tested, not native motion parity.

After RME-00 and RME-03: refresh exact stable baseline and UI/CSP contract; extract deterministic pinned subset with provenance and notices; bind accessible semantic registry and unknown-key fallback; add optional finite motion with reduced-motion support; execute offline/CSP/theme/mobile/keyboard/size/browser tests; record exact candidate and independent review. No runtime assets or dependencies added in this checkpoint.

PRs #17, #18 and #21 rechecked open/unmerged. Issue #19 comment 7443516114 records Windows SAST repair locally validated, 26 LOW findings pending triage, patch not pushed, release_authorized=false. Runtime implementation remains blocked by existing acceptance gates. No new PC task, release, version bump, paid service or CI rerun authorized by this checkpoint.

## 5. Release and manual action queue

Current P0: PR #17 exact head 8cfaec2bd85cb57bd734a0094e9dc2f43059ad55 and #18 exact head a2a31361f3409d162ca5e65e6d148927a2661d5f both failed 13/13 CI jobs. #17 run 47335179358 attempt 4; #18 run 47336029031 attempt 1. Sample job steps empty, log download 404 BlobNotFound. Root cause unconfirmed. Do not blindly rerun or alter gates. Independent review and artifact final verification remain unresolved.

Owner PC action queue: https://github.com/ruhulaminrevens/RAR-AI-Project-OS/issues/19. Capture actual GitHub run annotations or account/repo notices, sanitized logs, and obtain independent review at exact candidate. Do not expose secrets or authorize spending automatically.

Maintain separate PRs per package; baseline/expected head, diff, actual tests and limitations, checkpoint, owner actions and next package documented. No release/tag/version bump until explicit authorization and gates. This design is not a shipped feature.
