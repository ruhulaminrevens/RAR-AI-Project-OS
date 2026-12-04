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
| RME-05 | RME-04 | milestones/sprints/kanban/timeline; optional estimates | One source of truth; accessible filters; no fabricated date or hidden blockers |
| RME-06 | RME-03 | optional github_sync read-only adapter | Explicit repo allowlist and opt-in; least privilege; pagination/rate-limit/timeout, sanitized errors; no token persistence, exact head evidence; offline fallback and fixture tests |
| RME-07 | RME-04,05,06 | unified portfolio and evidence refresh | Local registry reuse, per-project risk and evidence isolation, freshness timestamps, partial failure visible, no silent network |
| RME-08 | RME-07 | lifecycle gate dashboard and existing stage/recovery integration | Exact artifact binding, failed or unavailable checks block; no automatic external mutation; rollback requirements visible |
| RME-09 | RME-08 | optional provider-neutral adapter experiment | Manual mode remains; no mandatory API or subscriptions; explicit scope, reviewed result; unsupported runtime NOT_RUN |
| RME-10 | RME-08 | cross-platform and representative pilot acceptance | Existing CLI regression suite, Python/Node/static fixtures, scoped PHP/Flutter/WordPress/Supabase/Tally capabilities honestly classified; independent review and artifact integrity; no production data |

RME-09 is optional and is not evidence of autonomous orchestration unless actual authorized provider integration is tested. RME-10 completion means agreed supported scope accepted, not every conceivable software stack supported.

## 4. UI and operating model

Overview -> Roadmap (expandable DAG, node detail and blockers) -> Tasks (kanban and list) -> Milestones / timeline -> GitHub evidence -> Validation & security -> Artifacts / stage / release -> Reliability -> Handover. Desktop sticky independently scrollable sidebar, ScrollSpy, active parent; mobile drawer, keyboard focus, escape, reduced motion. Read-only default, local export; no automatic background daemon. Distinguish plan, observed evidence, assumptions and unsupported actions; no invented KPIs.

New CLI command names are proposals only: roadmap plan/validate/show, progress, roadmap export, github evidence refresh. Match existing parser conventions and preview/apply policy after baseline review. Avoid multiple state stores.

## 5. Release and manual action queue

Current P0: PR #17 exact head 8cfaec2bd85cb57bd734a0094e9dc2f43059ad55 and #18 exact head a2a31361f3409d162ca5e65e6d148927a2661d5f both failed 13/13 CI jobs. #17 run 47335179358 attempt 4; #18 run 47336029031 attempt 1. Sample job steps empty, log download 404 BlobNotFound. Root cause unconfirmed. Do not blindly rerun or alter gates. Independent review and artifact final verification remain unresolved.

Owner PC action queue: https://github.com/ruhulaminrevens/RAR-AI-Project-OS/issues/19. Capture actual GitHub run annotations or account/repo notices, sanitized logs, and obtain independent review at exact candidate. Do not expose secrets or authorize spending automatically.

Maintain separate PRs per package; baseline/expected head, diff, actual tests and limitations, checkpoint, owner actions and next package documented. No release/tag/version bump until explicit authorization and gates. This design is not a shipped feature.
