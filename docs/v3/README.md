# RAR AI Project OS v3.0 — Master Engineering Blueprint

**Status:** implementation-ready proposal, not implemented v3.0.  
**Baseline:** v2.4.0, main commit [f2aac6f4](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/commit/f2aac6f4abc0878d86f5670f9b6f31311e69219b).  
**Audit date:** 2026-12-04.

The aim is a portable, local-first, evidence-driven software engineering lifecycle platform for new and existing projects. It supports any project through a common governance contract; automated execution is supported only for tested adapters. It never claims universal autonomous production deployment.

| Document | Purpose |
|---|---|
| [01 — Repository Gap Analysis](01_REPOSITORY_GAP_ANALYSIS.md) | Baseline evidence, severity, risks, capability map and acceptance targets |
| [02 — Master Architecture](02_MASTER_ARCHITECTURE.md) | Boundaries, modules, contracts, CLI, data, security, UI, adapters and deployment |
| [03 — Implementation Roadmap](03_IMPLEMENTATION_ROADMAP.md) | Ordered executable work packages, dependencies, tests, release gates and first task |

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

Begin with **T300 — safety baseline and approval contracts** in the roadmap. Implement one scoped work package on an ai/ branch at a time. Keep stable v2.4.0 usable during development. Record actual results, not optimistic claims. Production rollout requires a separate decision for each application.
