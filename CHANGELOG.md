# Changelog

All notable changes to RAR AI Project OS. Versions follow [Semantic Versioning](https://semver.org/); each release has full notes in `docs/releases/`.

## [2.0.1] — 2026-11-30 · Documentation
### Changed
- README reorganized: badges, table of contents, Quick Start, "What's new", Part A (Bangla guide), Part B (full CLI reference with health-score explanation), Part C (technical reference, numbered C1–C10).
- Bangla guide now uses the v2 CLI: `adopt` registration and `doctor` in setup, `checkpoint` before switching device, `prompt` for new chats.
- File map, testing and FAQ updated for v2; outdated v1 verification notes removed; consistent example paths.

## [2.0.0] — 2026-11-30 · Mission Control
### Added
- `doctor` / `health`: 15 diagnostics, 0–100 health score, A–F grade, next actions, `--min-score` gate.
- `scan`: read-only secret scan of tracked files; reports location and kind, never the value.
- `tasks` and `tasks --id`: task list with state counts and a per-task timeline (bounded history in task records).
- `prompt`: copy-paste prompts for ChatGPT, Claude, Gemini, DeepSeek, Codex or any AI, in English or Bangla, in continue / handover / review modes.
- `skills`: catalog of the 13 specialist skills.
- `report --html`: single-project health report.
- Global `--format auto|json|pretty` with a readable terminal view; `NO_COLOR` support.
- Release workflow attaches a source zip and SHA-256 checksum.
- CI on macOS and Python 3.13, plus a CLI smoke test. 13 new tests.

### Changed
- `portfolio --html` Command Center redesigned: KPI cards, health bars, search, dark/light theme, reduced-motion support.
- `doctor` now runs diagnostics instead of repeating `status`, and exits 1 when a check fails.
- `context` logic shared with `prompt` (output unchanged).

## [1.0.0] — 2026-11-28 · Hybrid Engineering Platform
- First formal version: discovery, safe adoption, managed template sync, task contracts, context, checkpoints, validation evidence, release-readiness preview, local portfolio and HTML Command Center, CI matrix and release workflow.
