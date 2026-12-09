# ADR 0003 — RME-00 Baseline Review & Isolated Roadmap Command Center Architecture

- **Status:** Accepted (Design & Isolated Development Baseline; T360 release hold preserved)
- **Date:** 2026-12-05
- **Reviewed Baseline:** `main` `a770044f509446caac4138ea7fa8321ae51c7b82` + stacked T360 candidate `49d8afe40e8e9f7e143d931a0e17c30a86379b32` + SAST path fix `76ce61ab658960aa5f50d4026230c9b83747d0a6`
- **Reference Design:** `docs/roadmap/ENGINEERING_COMMAND_CENTER_PLAN.md` (PR #20; archived design record)

## Context

RAR AI Project OS v2.4.0 (`rar.py` + `rar_os/` Phase 0–5 foundation) provides a zero-dependency Python CLI, project manifest schemas (v1 and v2), safe preview/apply digest contracts, task-state timelines, validation evidence, local static staging/rollback, native starter staging, security scanning, and an initial point-in-time HTML Command Center (`rar_os/services/command_center.py`).

The owner requested an Interactive Engineering Roadmap & Unified Visual Command Center (`RME-00` through `RME-10` + `RME-04A` PulsoIcon) while preserving:
1. Strict backward compatibility with all v2.4.0 CLI commands, options, profiles, 13 specialist roles, and 20 engineering domains (`tests/test_t300_contracts.py`).
2. Zero mandatory third-party runtime dependencies in the core Python CLI and offline exported HTML.
3. Zero additional paid services or automated external mutations.
4. Separation of T360 release closure from isolated RME feature development (no premature merge to `main`, no version bump, no release authorization).

## Decisions

1. **Additive, opt-in roadmap storage (`.rar-ai/roadmap.json`, schema v1):**
   - Projects opt in explicitly via preview/apply with canonical digest binding (`roadmap plan/validate/show/update/export`).
   - Existing `.rar-ai/project.json` (schema 1 and 2) and `.rar-ai/task-state/*.json` remain untouched and authoritative for task records; roadmap nodes reference task IDs rather than duplicating mutable task status.
   - Strict bounded schema (`schemas/roadmap.v1.json`) forbids commands, credentials, arbitrary executable URLs, and unsafe paths.

2. **Deterministic DAG & Honest Evidence Projection:**
   - `rar_os/services/dependencies.py` enforces a deterministic acyclic graph (topological sort, blocker propagation, cycle/self-loop/dangling/duplicate rejection, optional estimate-only critical path without fabricated dates).
   - `rar_os/services/progress.py` computes weight-based verified completion strictly from observed, head-bound, non-stale evidence. Missing, stale, skipped, failed, or wrong-head checks are never promoted to verified completion; health, progress, and release readiness remain separate independent signals.

3. **Optional Read-Only GitHub Evidence Adapter (`rar_os/services/github_sync.py`):**
   - Disabled/offline by default; explicit repository allowlist and read-only transport injection/CLI invocation (`gh api` / injectable offline transport for deterministic tests).
   - Never persists tokens, never expands permissions to work around `statusCheckRollup` restrictions, and surfaces unavailable/partial evidence explicitly.

4. **Pinned, Licensed Local PulsoIcon Subsystem (`RME-04A`):**
   - Consumes exact pinned commit `b13f966ab49104e7be6d4392ec8f9c55cc6bc32d` from `CityPulso/PulsoIcon-Package` (v6.2.1), redistributing the full upstream ISC/third-party `LICENSE` and attribution.
   - Parses/validates icon geometry against a strict element/attribute allowlist (`path`, `rect`, `circle`, `line`, `polyline`, `polygon` only as audited from pinned upstream files) and faithfully implements upstream per-icon motion recipes (`recipes.ts` keyframes/timing/easing) with `prefers-reduced-motion` suppression, finite non-perpetual execution, accessible labels, and safe unknown-key fallbacks — all offline and CSP-compatible without npm or React runtime dependencies.

5. **Unified Engineering Command Center (`rar_os/services/command_center.py`):**
   - Extends the existing `command_center.render()` / `export()` contract backward-compatibly so all existing Phase 5 callers and browser tests continue to pass while adding rich interactive roadmap DAG, multi-project portfolio view, GitHub evidence, milestones/Kanban/timeline, Security & Quality Center, Testing & Evidence Center, Release governance, and Multi-AI handover & continuity panels.

6. **Consolidated One-Click Windows Validation (`scripts/windows_acceptance.ps1` + `.cmd`):**
   - Reduces owner manual PC effort to a single offline-capable, SHA-pinned run that executes core Python, Windows batch fixture, optional Node/PHP/Bandit/Chromium lanes, and reproducible candidate archive verification, exporting one self-contained review bundle.

## Consequences

- Zero new runtime dependencies added to Python stdlib core.
- All v2.4.0 and Phase 0–5 tests remain green.
- Isolated draft PRs allow incremental independent review without unlocking `docs/v3/RELEASE_GATE.json` or modifying `VERSION` (`2.4.0`).
