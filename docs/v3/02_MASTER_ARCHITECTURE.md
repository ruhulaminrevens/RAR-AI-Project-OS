# 02 · Master Architecture — Universal AI Engineering Platform

**Status:** proposed v3.0 architecture. Keep v2.4.0 source and application repositories stable until individual work packages pass.

## 1. Product contract

One central portable kit, many application repositories, any authorized AI client, any supported execution environment. Git remains the authoritative project record. The platform coordinates an end-to-end workflow; it does not replace a developer, application framework, CI provider or human production approver. "Universal" means common contracts plus extensible adapters, not every language automatically supported.

### Design decisions

- Local-first modular Python core, stdlib by default; no mandatory cloud, database, server, AI key or subscription.
- Retain 20 domains / 13 roles; executable capabilities map to them. Keep portable instructions and optional AI provider adapters separate.
- One application repo owns its code, decisions, state and tasks; central kit owns templates and tested adapters. Do not copy app secrets or data centrally.
- Typed, versioned plan/result contracts; deterministic policy engine; read-only discovery by default. No unreviewed commands or generic arbitrary tool execution.
- Prefer existing project tooling and lockfiles; no forced framework migration; no automatic dependency installs.
- Every irreversible/external mutation requires explicit scope and platform authorization. Finance posting/migration never becomes a generic autonomous action.

## 2. Logical architecture

```mermaid
flowchart LR
  U["Owner / AI client"] --> C["CLI + local command center"]
  C --> P["Planner + role router"]
  P --> G{"Policy / approval"}
  G -->|allowed| R["Bounded runner"]
  R --> A["Stack / tool adapters"]
  A --> T["Local fixtures / approved CI"]
  T --> E["Evidence + artifacts"]
  E --> S["Project state + Git checkpoint"]
  E --> C
  G -->|denied| B["Blocked / next action"]
  S --> P
```

Trust boundaries: source files/issues/logs are untrusted inputs, AI output is a proposal, adapters run reviewed project code, CI and target environment are independent authorities. Credentials live in the OS/CI secret store, never in plan/evidence/task JSON. Central and application versions are independent.

## 3. Proposed module map

```text
RAR-AI-Project-OS/
  rar.py                         # backwards-compatible CLI entry
  install.py / publish.py        # backwards-compatible wrappers
  rar_os/
    cli.py                       # argument parsing, stable output/exit codes
    core/
      paths.py                   # root, symlink and path policy
      git.py                     # identity, branch/head and remote verification
      contracts.py               # versioned models + schema validation
      policy.py                  # risk, approval, plan digest
      runner.py                  # process, timeout, env, output and cleanup
      evidence.py                # result and artifact identity
      journal.py                 # safe writes, recovery
    services/
      discovery.py               # stack/workspace evidence
      scaffold.py                # create-only starter plans
      routing.py                 # domains, roles, capability selection
      context.py                 # bounded context + sanitization
      tasks.py                   # task contracts/ownership/handoff
      validation.py              # mandatory check plans/results
      security.py                # reviewed scanner adapters
      build.py                   # reproducible artifacts
      release.py                 # policy and artifact promotion
      reliability.py             # read-only health and recovery plans
    adapters/
      registry.py                # built-in reviewed adapters only
      python.py / node.py / php.py / flutter.py / static_web.py
      wordpress.py / supabase.py / tally.py / excel.py
    ui/                          # local HTML reports, assets, accessibility
  schemas/                       # versioned plan/result/manifest contracts
  scaffolds/                     # original minimal starters, no secrets
  template/                      # existing 13 mirrored roles and managed files
  tests/
    ... existing test modules
    unit/ / contract/ / integration/ / fixtures/
  docs/v3/                       # this architecture and roadmap
```

This is a target layout, not present files. Extract in small slices under T300–T320. Do not duplicate existing implementation in a second active core; retain import/CLI compatibility for current tests, release packaging and publish allowlist. Ship only needed files, update installer and package tests for hidden template files.

## 4. Lifecycle capabilities mapped to current domains

| Capability | Domain IDs | Existing role coordination | Executable boundary |
|---|---|---|---|
| Project intelligence | 01, 08, 09 | project-manager, architect | inventory, requirements and scaffold plan |
| Architecture & data | 03, 04, 05 | architect, tech-lead | ADR/dependency/schema inventory; reviewed migration plan |
| UI & interaction | 02, 14 | ui-designer, ux-designer, qa-engineer | existing guide + browser/native test adapters |
| Development | 06, 10, 12, 13 | tech-lead, architect | task packets and approved commands, not automatic arbitrary code generation |
| Content & growth | 07, 10, 13 | copywriter, content-strategist, seo-expert, ai-search-expert, conversion-expert | targeted review/checks |
| Security & integrity | 04, 11 | security-engineer, qa-engineer | secret/dependency/SAST, authorization & reconciliation checks |
| Performance | 15, 16 | speed-engineer, tech-lead | comparable benchmarks and regression thresholds |
| Build & release | 17, 19 | tech-lead, qa-engineer, project-manager | build artifact, provenance, stage/release approval |
| Reliability | 18 | tech-lead, speed-engineer, security-engineer | read-only health, runbook, controlled recovery |
| Continuity | 06, 20 | project-manager, all relevant roles | exact repo/head/task and verified handoff |

Existing role names remain unchanged. Workflow routing chooses required domain/role coverage based on changed scope/risk; do not spawn 13 agents on every task.

## 5. Data and versioned contracts

Preserve .rar-ai/project.json schema 1 reader, template-lock.json hashes, task history, PROJECT_STATE.md, DECISIONS.md and managed sync. Schema 2 is an additive opt-in migration with preview and backup, never a silent rewrite. Project identity uses canonical repository ID/remote without embedded credentials; local paths stay local. No global application data store required.

Proposed manifest extension (illustrative, not yet executable):

```json
{
  "schema": 2,
  "id": "example-app",
  "profile": "node",
  "risk": "high",
  "production_auto": false,
  "units": [{"id": "web", "path": ".", "adapter": "node"}],
  "policy": {"require_review": true, "network": "deny-by-default"},
  "environments": [{"id": "local-fixture", "kind": "local"}],
  "required_checks": ["unit", "security", "build"],
  "checks": []
}
```

Core contracts (each has schema version; strict validation rejects unknown executable fields and malformed paths):

| Contract | Minimum fields |
|---|---|
| Discovery | repo identity, head, unit/path, markers, adapter candidate, confidence, tool availability, exclusions |
| Task | id, owner, repo, base/head, branch, scope/exclusions, risk, acceptance IDs, status, dependencies |
| Execution plan | plan ID/digest, canonical repo + expected head, task, adapter/version, action, cwd, exact argv, environment ID/policy, network/permissions, timeout/output budget, required approvals |
| Approval | plan digest, actor/source, scope, target, expiry, permitted actions; verified by real host/CI where relevant, never inferred from AI text |
| Result | plan ID, start/end UTC, environment/tool versions, exit/status, sanitized evidence refs, observed head/tree state, limitations |
| Artifact | source SHA, plan digest, artifact path, size, SHA-256, SBOM/provenance refs, build environment |
| Release decision | environment, artifact digest, required check results, review/approval, backup/restore evidence, migration and rollback plan, status |
| Handover | task, verified remote head, observed tested code SHA, checkpoint commit, evidence, unresolved scope and next action |

Use PASS / FAIL / NOT_RUN / BLOCKED / SKIPPED / NOT_APPLICABLE consistently. Skips and unavailable checks cannot satisfy mandatory gates without explicit scoped waiver; hard security and production authorization gates are not waivable by generic approval. Evidence from stale head, changed plan or different environment is invalid for that gate. JSON is local, not signed proof by default. CI attestation and approval identity require independently verified trust.

## 6. Proposed CLI contract

Global flags --root, --format and --version retained. Old commands and documented exit semantics remain compatible. New commands initially preview/read-only unless explicitly executed.

| Command (proposed) | Default / opt-in |
|---|---|
| discover | read-only stack inventory |
| scaffold --profile ... --target ... | preview; --apply create-only in empty verified target |
| route --task ... | deterministic relevant role/adapter plan |
| plan --task ... | canonical validated plan, digest |
| run --plan ... --apply | execute exact approved plan; no arbitrary unvalidated argv |
| validate / validate --run | existing behavior preserved; explicit reviewed extended policy |
| security | preview scanner plan; --run approved tools |
| benchmark | preview; --run synthetic workload only |
| build | preview build; --run with approved toolchain and output scope |
| release | existing preview; new artifact gate separate from actual publishing |
| deploy --environment ... | preview; explicit approved target/stage action only |
| health / doctor | preserve local health checks; no production certification |
| observe --environment ... | approved read-only probe, bounded requests |
| recover --incident ... | plan only by default; exact approval for supported rollback action |
| checkpoint / resume / handover | old commands + verified remote metadata when available |

New commands: 0 success, 1 executed failure/gate fail, 2 not run/invalid/blocked, stable JSON status and reasons. Existing preview exits retained; new preview cannot masquerade as execution success. No automatic git push, merge, deploy, migration or billing.

## 7. Execution, safety and trust model

1. **Inspect:** verify canonical root, Git state, task owner, path scope, remote when available; capture snapshot.
2. **Plan:** resolve adapter deterministically; review scripts, lockfile, toolchain, data classification, allowed target and network.
3. **Authorize:** ordinary local trusted test may be scoped-approved; external writes, install, deployment, migration, permission changes and payments require distinct approval.
4. **Run:** direct argv, no shell by default; separate worktree or isolated process, minimized environment and bounded output; do not mistake subprocess flags for isolation. Untrusted code requires actual OS/container isolation. Refuse unsupported isolation.
5. **Verify:** check head and workspace before/after, result status, required checks, artifact digests; invalidate stale plans.
6. **Persist:** write sanitized evidence and checkpoint; atomic single-file replacement plus journal for multi-file changes, no auto reset/force/clean.
7. **Promote:** staging before production, approval bound to environment + artifact + migration + rollback; verify post-deploy state.

Use local advisory locks only as such. Multi-device concurrency requires real CAS/lease backend or explicit coordination, separate worktrees and no shared writer. Provider integration is optional: generate sanitized work packets; actual agent action only if an authorized runtime exists. MCP access least privilege. Do not add embedded credentials or a permanent agent server.

## 8. Stack adapter contract and support tiers

Adapter exposes detect, plan_scaffold (optional), plan_checks, plan_build, plan_security, plan_deploy (optional), health_probe (optional). Each action declares supported OS/tool versions, side effects, permissions, fixture requirements and evidence. No adapter guesses missing credentials or blindly installs packages.

| Tier | Definition |
|---|---|
| A — verified | Real representative fixture E2E for declared actions + CI + negative tests |
| B — limited | Detection or partial checks demonstrated, unsupported actions explicit |
| C — guidance | Instructions only; no automation claim |

Initial target A: Python, Node/static web, PHP; Flutter/WordPress when environment proves build/test; Supabase, Tally and Excel pilot-specific. Additional C++/.NET/Rust/Android/iOS/Electron, n8n/API/data adapters after independent fixtures. iOS requires appropriate macOS tooling; Windows desktop native build requires actual SDK; Excel-specific features may need actual Excel; no Playwright-only certification.

Finance adapter: synthetic ledgers, balanced debit/credit, exact decimal precision, role scope, idempotency, stale/out-of-order event tests, reconciliation across Tally/Supabase, no automatic live financial posting. PWA: offline/cache invalidation and update recovery, authorization and cross-user isolation. Commerce: checkout sandbox and stock/order integrity. Native apps: native integration/golden tests.

## 9. Command center UI

Maintain offline, dependency-free static report capability. Add accessible sticky left sidebar + independently scrollable navigation, active parent and ScrollSpy for long sections, reduced-motion support and mobile drawer. Avoid unnecessary animation in data entry and finance. Show baseline, task status, evidence freshness, mandatory blockers, adapter capability tier, build digest, last verified deploy and next action. Separate health score from gate outcome; no fake KPIs. Escape untrusted text, avoid loading external assets/telemetry by default. HTML output create-only. Optional browser QA remains fixture-only; visual diff/manual review separate.

## 10. Release, operations and continuity

Build from reviewed commit, pinned toolchain/lockfile where possible; produce deterministic artifacts or document nondeterministic inputs; verify digest, SBOM and provenance appropriate to artifact. Separate central OS release and application release. Keep previous verified build; rollback is project-specific, not automatic database reversal. Backup restore test, migration compatibility and post-deploy smoke required where applicable.

Read-only health probes and optional OpenTelemetry integrations should report observed UTC/environment and data freshness, not guarantee continuous monitoring. Define per-application SLOs, alerts and incident runbooks with owner. Do not run stress tests on production; finance recovery requires reconciliation before retry. Secrets/PII excluded from logs and screenshots. If observability absent report NOT_CONFIGURED.

Handover uses focused context, verified Git remote, task scope, actual validation, artifact and production status. Local-only work is never represented as remotely available.

## 11. Quality and standards

NIST SSDF, OWASP ASVS 5.0.0, SLSA v1.2 build provenance and OpenTelemetry inform controls; see Gap Analysis references. Standards compliance and production readiness are evidence-based per supported project, not inherited automatically. Require baseline regression, policy negative tests, cross-platform CLI, fixture E2E, accessible report review, migration/recovery test, verified release artifacts and owner acceptance before v3.0.
