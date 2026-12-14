# RAR AI Project OS v3.0 — Master Engineering Blueprint

**Status:** Released as v3.1.0 (Intelligent Engineering Studio) on 2026-12-14 by owner authorization (see `RELEASE_GATE.json`). v3.0.0 released 2026-12-09 by owner authorization. Previous stable: v2.4.0.  
**Baseline:** v2.4.0, main commit [f2aac6f4](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/commit/f2aac6f4abc0878d86f5670f9b6f31311e69219b).  
**Audit date:** 2026-12-04.

The aim is a portable, local-first, evidence-driven software engineering lifecycle platform for new and existing projects. It supports any project through a common governance contract; automated execution is supported only for tested adapters. It never claims universal autonomous production deployment.

| Document | Purpose |
|---|---|
| [01 — Repository Gap Analysis](01_REPOSITORY_GAP_ANALYSIS.md) | Baseline evidence, severity, risks, capability map and acceptance targets |
| [02 — Master Architecture](02_MASTER_ARCHITECTURE.md) | Boundaries, modules, contracts, CLI, data, security, UI, adapters and deployment |
| [03 — Implementation Roadmap](03_IMPLEMENTATION_ROADMAP.md) | Ordered executable work packages, dependencies, tests, release gates and first task |

Current documents: [Final acceptance](T360_FINAL_ACCEPTANCE.md) · [Bandit SAST triage](T360_SAST_TRIAGE.md) · [Supported capability matrix](SUPPORTED_CAPABILITIES.md) · [Migration guide](MIGRATION_GUIDE.md) · [Windows one-click acceptance](WINDOWS_ONE_CLICK_ACCEPTANCE.md) · [RME-00 ADR](ADRs/0003-rme-roadmap-baseline.md) · [Release hold](RELEASE_GATE.json).

Operations: [Phase 0](PHASE0_OPERATIONS.md) · [Phase 1](PHASE1_OPERATIONS.md) · [Phase 2](PHASE2_OPERATIONS.md) · [Phase 3](PHASE3_OPERATIONS.md) · [Phase 4](PHASE4_OPERATIONS.md) · [Phase 5](PHASE5_OPERATIONS.md).

Read in order. The existing Engineering Framework (20 domains), 13 specialist roles, design guide, protocol, project state and task history remain authoritative until an approved implementation changes them. No duplicate roles, new application version, external service subscription or production access is implied by this blueprint.

## Execution order

```mermaid
flowchart LR
  A["Audit + safety"] --> B["Discovery + scaffolding"]
  B --> C["Routing + orchestration"]
  C --> D["Testing + security"]
  D --> E["Build + release"]
  E --> F["Reliability + pilots"]
  F --> G["v3.0 readiness review"]
```

Historical implementation began with **T300 — safety baseline and approval contracts** in the roadmap. Review the current T360 gate before any new release. Implement one scoped work package on an ai/ branch at a time. Keep stable v2.4.0 usable during development. Record actual results, not optimistic claims. Production rollout requires a separate decision for each application.
