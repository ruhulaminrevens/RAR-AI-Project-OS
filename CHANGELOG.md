# Changelog

All notable changes to RAR AI Project OS. Versions follow [Semantic Versioning](https://semver.org/); each release has full notes in `docs/releases/`.

## [Unreleased]

### Added
- Central Decision Intelligence: read-only `decision --input` for bounded option ranking and controlled improvement evidence comparison, mirrored in RAR-AI. No action authority or automatic policy changes.
- `exposure --dir <build-folder>`: read-only scan of built front-end files for source maps, secrets, secret or database files, debug statements, API documents and admin or unreleased file names. Server-side protections are reported as not checked.
- Anti-clone and client exposure review (AC-01 to AC-16) in Engineering Framework domain 11, linked from the `security-engineer` skill.
- Plain-writing checks in the Design Guide, adapted from No AI Slop (pinned in `SKILL_SOURCES.md`).

### Changed
- README is now a short overview. Detailed guides moved to `docs/AGENT_WORKFLOW.md`, `GUIDE_BN.md`, `CLI.md` and `REFERENCE.md`.

### Fixed
- A managed file linked to a document that exists only in this repository, which broke link checks in adopted projects. A test now checks relative links in all managed Markdown files.

## [3.3.0] — 2026-12-23 · Review Evidence & Agent Setup

[Release notes](docs/releases/v3.3.0.md) · [Owner authorization and conditions](docs/v3/RELEASE_GATE.json). Covers #43 to #47.

### Added
- Python/Node scratch-to-stage for the reviewed RAR starters (T360-P0-02): `build-artifact --profile python|node` packages the exact starter files, `release-plan` checks them against the trusted fixture, and `stage`/`stage-rollback` keep persistent slots whose native tests and entrypoint smoke must pass before the pointer moves. One stage holds one profile. No general application staging.
- Security triage record (W1): committed `.rar-ai/security-triage.json` with a reviewed disposition per finding and an owner sign-off bound to the findings digest. `security` keeps the raw status and reports `triage.effective_status` separately; only a matching owner sign-off can change it. `security --triage-template` prints a preview skeleton. Guide: `docs/REVIEW_EVIDENCE.md`.
- Security and owner review as roadmap gate evidence (W2): `progress`, `lifecycle` and the Command Center feed the scan's effective status into `security` gates and committed `.rar-ai/owner-review.json` decisions into `owner_review` gates. A review counts only for its reviewed commit or a descendant where only the review record changed. Neither satisfies `independent_review`.
- Cross-platform UI design standard (DS-01–06): four new pinned Design Studio entries (Unslop, Hallmark, Hairline, 21st.dev), reuse of Astryx, managed agent guidance and task-aware offline discovery; no external runtime installed.

- Command Center motion polish (owner request 2026-12-21): sections fade and rise into view on scroll, one mouse-wheel notch glides with an eased curve, cards lift on hover, buttons respond to presses, tab panels, progress meters and the mobile menu animate in. Progressive enhancement only: without JavaScript, in print, with the OS reduced-motion setting or after **Reduce motion**, everything is shown at once and scrolling is native. Trackpads, touch, keyboard, zoom and inner scrollers keep native scrolling.

- Claude Code setup review: read-only `claude-code` command and domain 12 checks CC-01 to CC-11 for instruction loading, imports, skills, agents, permissions, hooks and MCP servers. Guide and reference analysis: `docs/CLAUDE_CODE.md`.
- `rar-reviewer`, a read-only Claude Code subagent for a fresh-context review, and `.rar-ai/claude-settings.example.json`, an inactive permission reference. Both are managed files. No hook, MCP server or active permission is installed.

### Changed
- The 13 role skills now say when to use them, not only what they do.
- The `security` exit code, Command Center header and release governance use the effective security status; the raw status stays visible.
- Evidence bound to one roadmap node no longer satisfies another node's gate, and project gates read only project-wide evidence.
- Documented the Command Center output path and `--github-allow-repo` requirement (C2).

### Fixed
- The template `CLAUDE.md` asked Claude in words to read `AGENTS.md`, which kept Claude Code from loading the shared rules on its own. It now imports the file. Adopted projects get this through `sync`.

## [3.2.0] — 2026-12-20 · System Design Review

[Release notes](docs/releases/v3.2.0.md) · [Owner authorization and conditions](docs/v3/RELEASE_GATE.json). Includes the first external pilot fixes tracked in #36 and the architecture review in #41.

### Added
- System Design review for 25 concepts in domain 03, a read-only `system-design` CLI with optional workload focus and Markdown decision log, and a Command Center section. English and Bangla system design requests route to Architect.

### Fixed
- `progress` and `roadmap init` stopped with "Unexpected path type" once `.rar-ai/task-state/` held a task record (D1).
- Credential detection matched vendor token prefixes case-insensitively, so words such as `asian_...`, `task-...` and base64 data were high findings. Prefixes are now case-sensitive and word-bounded; AWS key ids need the real shape (D2).
- A failed benchmark run read as NOT_MEASURED with overall REVIEW. Receipts now say which run failed and why (raw output still withheld); the audit, budgets, release check, report and Command Center show the failure (D3).
- Framework-free single-page apps (hash/popstate routing) were not given the `spa` trait (D4).
- Command Center header counts left out the security scan and performance audit; high findings could be hidden behind review rows shown as `None:0`; a progress error looked like NOT_CONFIGURED. `security` keeps high findings when its list is full (D5).
- `validate` printed a FAIL line without the reason; it now names an output-budget overrun (with its limit) or the exit code (C1).

## [3.1.0] — 2026-12-14 · Intelligent Engineering Studio
Released by owner authorization (independent review waived by the owner); see `docs/v3/RELEASE_GATE.json`. Full notes: `docs/releases/v3.1.0.md`.
### Added
- **Performance Audit & Readiness Engine** (`performance audit|status|benchmark|compare|report`): stack detection, applicability of the 31 domain-16 techniques, bounded static scanner (paths/lines only), evidence validator, preview/digest-bound benchmark runs with local receipts, budgets, regression detection, impact/effort/risk roadmap, Markdown report, Command Center section, release-readiness input and Find Skills hint. Optional config `.rar-ai/performance.json` (`schemas/performance.v1.json`); guide `docs/PERFORMANCE_ENGINE.md`.
- **RAR Design Studio**: 20-entry pinned reference registry and selective workflow (Design Guide §9); offline `skills --design-tools [--stage ...]`.
- **Optional application catalog**: nine opt-in application references with an activation contract (catalog only).
- **AI Intelligence**: offline `ai-intelligence status|benchmark|preflight` for four pinned references (OmniRoute, Claude-Mem, Headroom, Task Observer); fail-closed metadata preflight and synthetic lossless byte benchmark; Command Center card. Guide `docs/AI_INTELLIGENCE.md`.
- **Motion & Interaction Engineering**: 12 accessible motion patterns and MQ-01–05 QA checks (Design Guide §10).
- **Task-aware Find Skills**: `find-skills --task ... [--gap]` reuses routing, proposes curated references and controlled-vocabulary public queries; never sends task text, installs or searches.
- Engineering Framework domain 07 documentation coverage map for domains 01–15; domain 16 automated-assessment section.
### Fixed
- README `#quick-start` anchor pointed at the new catalog section instead of Quick Start.
### Compatibility
- No new dependency, no network call, no automatic install or execution. Existing commands, manifests (schema 1/2), task records, roadmap and Command Center work unchanged; `release` adds a `performance` field and only blocks on failing budgets/regressions when a project opts in.
- Managed `sync` updates seven files (AGENTS.md and six `.rar-ai` guides); rolling back to v3.0.0 restores them.
### Not run
- All external references (design, application, AI intelligence, skill directory) remain CATALOG_ONLY / NOT_RUN. Database, browser, real-user, network-throttled and production performance metrics need separate authorized evidence.

## [3.0.0] — 2026-12-09 · Engineering Command Center, Roadmap & Design Craft
Released by owner authorization; see `docs/releases/v3.0.0.md` and `docs/v3/RELEASE_GATE.json`.
### Added
- Phase 0–5 core: contracts, discovery, orchestration, quality, artifact/stage and reliability services under `rar_os/`.
- Roadmap engine: opt-in `.rar-ai/roadmap.json`, dependency DAG, evidence-bound progress, lifecycle, multi-project view.
- Unified Engineering Command Center (local HTML, CSP-safe) with pinned PulsoIcon WAAPI icon subset.
- Multi-AI resource engine: manual quota observations, role/model preferences, context budgets, usage receipts.
- Design Craft quality: CRAFT-01–07 guidance (adapted from Taste Skill, Anti-Slop, Unslop) and optional pinned Impeccable detector adapter (checksum-verified, explicit `--run`).
- Windows one-click acceptance runner, Bandit runtime SAST review lane, reproducible canonical candidate archive.
- MIT `LICENSE`, root `AGENTS.md` for any AI agent, `SECURITY.md`, `CONTRIBUTING.md`, `.gitattributes` for byte-exact vendored assets, and publisher root-allowlist drift test.
### Fixed
- Windows: vendored PulsoIcon license no longer rewritten to CRLF (provenance check).
- Roadmap: preview digest no longer goes stale when the clock ticks between preview and apply.
- `adopt` and `install.py` no longer copy stale `__pycache__`/`.pyc` or follow symlinks; removed unused imports across core/services (retiring `rar.py:16 B404`).
### Scope and limits
- Python/Node scratch-to-isolated-stage is not included (static staging only).
- Independent human review was waived by the owner; CI evidence: 13/13 jobs on Windows, macOS, Linux.
- Runner executes trusted local code only; it is not a hostile-code sandbox.

## [2.4.0] — 2026-12-04 · UI Engineering & Visual QA
### Added
- Design Guide section 6: eight-stage UI engineering pipeline, project profiles, interaction/motion rules and visual evidence contract.
- Optional managed local Playwright capture runner with preview, desktop/mobile/theme profiles, layout and browser-error checks, local artifacts and explicit limitations.
- Standalone UI/UX Master Prompt and tests for runner policy and integration.

### Changed
- Existing UI, UX, QA and Speed Engineer roles and both native skill mirrors use the same guide; Engineering Framework domains 02 and 14 connect to it.
- Managed sync includes the runner; core CLI remains dependency-free and no external skills are automatically installed.

## [2.3.0] — 2026-12-03 · Performance & Optimization
### Added
- Domain 16 expanded to a 31-technique optimization checklist with measurement, safety and evidence requirements.
- Standalone Master Prompt in the managed Prompt Library (section 11).
- One regression test for checklist parity and skill integration.

### Changed
- Both Speed Engineer skill templates now reference Domain 16 and the Master Prompt.
- README and release notes updated; no new runtime dependencies or CLI changes.

## [2.2.0] — 2026-12-01 · Skill Sources
### Added
- `template/.rar-ai/SKILL_SOURCES.md` (managed): curated map of the public SkillsClaude directory — 25 categories (~27,000 third-party skills) linked to RAR roles and Engineering Framework domains — plus a 9-step safe adoption checklist and a DECISIONS.md entry template.
- `skills --sources` and `skills --sources --category <name|slug>`.
- 4 tests.

### Changed
- `ROLE_PLAYBOOK.md` points to the skill sources catalog.

## [2.1.0] — 2026-12-01 · Engineering Framework
### Added
- Central, reusable Engineering Framework at `template/.rar-ai/ENGINEERING_FRAMEWORK.md` (operating modes, 20 engineering domains, execution workflow, rules, approval gates, Definition of Done, completion report, handover). Installed into every project and kept current as a managed file through `sync`.
- `framework` command: list sections and domains, print one with `--section N` or `--domain N`.
- `doctor` check "Engineering framework" (WARN with a sync fix when missing).
- 6 tests.

### Changed
- `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` and `PROTOCOL.md` (revision 1.1) link to the framework with an explicit precedence order.
- `prompt` asks the AI to finish against the framework's Definition of Done with its Standard Completion Report.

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
