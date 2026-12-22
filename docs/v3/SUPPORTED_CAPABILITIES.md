# Supported capability matrix

## v3.1.0 — Intelligent Engineering Studio (2026-12-14)

| Capability | Verified action | Evidence | Not supported or not run |
|---|---|---|---|
| Performance Audit & Readiness | `performance audit/status/report`: trait detection, 31-technique applicability, static opportunities, roadmap, readiness; `benchmark` preview/run with receipts, budgets; `compare` regression | `tests/test_performance.py` on Windows/macOS/Linux × Python 3.11–3.13 CI; manual run on synthetic project | Static detection is not proof; DB query plans, Core Web Vitals, RUM, throttled networks, load and production metrics not run |
| RAR Design Studio | `skills --design-tools [--stage]` offline registry (20 pinned references) | `tests/test_design_studio.py` | All references CATALOG_ONLY / NOT_RUN; upstream pins not re-verified at release |
| Optional applications | Catalog and activation contract (9 references) | Documentation only | NOT_RUN; no install or connection |
| AI Intelligence | `ai-intelligence status/benchmark/preflight` (offline, fail closed) | `tests/test_ai_intelligence.py` | Upstream OmniRoute/Claude-Mem/Headroom/Task Observer NOT_RUN; benchmark is synthetic bytes, not token savings |
| Motion patterns | 12 patterns, MQ-01–05 guidance | `tests/test_motion_patterns.py` (documentation parity) | No runtime animation injection |
| Find Skills | `find-skills --task [--gap]` local plan, controlled-vocabulary queries | `tests/test_skill_discovery.py` | External search and installation NOT_RUN |
| Existing v3.0.0 features | Unchanged | Full suite in the same CI | As below |

## Unreleased additions

- Python and Node: reviewed-starter scratch-to-stage. `build-artifact --profile python|node`, `release-plan`, `stage` and `stage-rollback` work for the exact RAR starters, with native tests and entrypoint smoke inside the persistent stage slot before the pointer moves. Arbitrary application code, dependency installs and servers stay out of scope. This closes the reviewed-starter part of T360-P0-02.

## v3.0.0 baseline (historical development notes)

Evidence baseline: merged Phase 5 a770044f509446caac4138ea7fa8321ae51c7b82; Phase 5 CI 47329248709 (12/12). Final candidate CI separately linked from PR. All automation assumes trusted single-writer local code and tools. Tier A below means tested action, not complete app/stack support.

| Stack | Verified action | Evidence / tool lane | Not supported or not run |
|---|---|---|---|
| Python | scaffold, adopt, unittest, local validation | Python 3.11–3.13 Windows/macOS/Linux synthetic pilots | native packaging and scratch-to-stage out of scope for 3.0 |
| Node | scaffold, native node:test, existing adopt/migrate | same matrix, runner Node installed | generic scripts and build; scratch-to-stage out of scope for 3.0; registry audit unverified |
| Static web | scratch, structural check, explicit committed text ZIP, isolated local HTTP stage/rollback | same matrix; Chromium on Ubuntu | live hosting, arbitrary binary assets, app-wide browser acceptance |
| PHP | existing adopt, lint and functional smoke | dedicated Ubuntu PHP job, 8.3.6 observed Phase 3; other OS conditional | Composer dependency install/build, full WordPress environment |
| Flutter | fixed analyze/test commands | Windows synthetic batch only | actual SDK/native build not run |
| WordPress | limited PHP lint/smoke | shared PHP fixtures | WP integration/plugin packaging not run |
| Supabase/PWA | marker discovery, guidance | synthetic tests only | real RLS, migrations, offline sync not run |
| Tally / Excel MIS | synthetic integer balance and duplicate fixture; ambiguity blocks retry | stdlib fixture matrix | live bridge/posting, workbook/Excel formulas, actual idempotency not run |
| AI providers | manual local packets for ChatGPT, Claude, Gemini, DeepSeek, Codex | local export fixtures | external API execution/auth not run |

Security: tracked heuristic coverage, actual Bandit 1.9.4 fixture tests, and exact-snapshot runtime Bandit 1.9.4 review (36 files scanned, 26 LOW / 0 MEDIUM / 0 HIGH; individual implementing-agent triage in `T360_SAST_TRIAGE.md`; independent reviewer sign-off pending). Native npm audit requires explicit network consent, not tested live. Browser checks: automated Playwright Chromium 159 tests (starter, visual regression, Command Center desktop/mobile/theme/contrast/XSS, visual QA fixture) pass on Linux; Windows/macOS browser runs and independent manual a11y certification pending. Observability: point-in-time local, not a scheduler, telemetry service or uptime SLA. Remote verification transport mocked; local claims and recovery receipts advisory. No signed provenance, verified host sandbox or production authorization. Exact stable version remains 2.4.0.

R1–RME-00 stacked development: exact trusted Python/Node starter native-stage adapters added (disposable extraction/tests/entrypoint smoke only; see `T360_R1_REVIEW.md`), Windows/POSIX Bandit path normalization fixed with regression tests, and consolidated offline one-click Windows acceptance runner added (`scripts/run_windows_acceptance.cmd`, `scripts/windows_acceptance.ps1`).

Isolated RME development (Phases 3–5, unmerged draft PRs): opt-in `schemas/roadmap.v1.json`, deterministic DAG & cycle detection (`dependencies.py`), evidence-based progress projection (`progress.py`), read-only allowlisted GitHub evidence adapter (`github_sync.py`), multi-project lifecycle governance (`lifecycle.py`), pinned licensed PulsoIcon semantic registry & zero-dependency WAAPI motion runtime (`icons.py`, `CityPulso/PulsoIcon-Package@b13f966ab491`, full `LICENSE` bundled), and Unified Engineering Command Center (`command_center.py`) verified on Linux Python 3.12 / Node 22 / PHP 8.3.6 / Chromium 159 / Bandit 1.9.4. Native Windows/macOS execution on final exact commits, genuine independent human review, and explicit owner release authorization remain required before any merge to `main` or release.



### Multi-AI resource draft (PR #27, isolated from PR #26)
| Capability | Current scope | Limitation |
|---|---|---|
| Manual model registry, shared pool, short/weekly quota | Local advisory routing | No provider API, live quota or allowance discovery |
| Freshness, unknown, cost confirmation, fallback, HOLD | Focused deterministic Python tests | Owner-confirmed input; no guarantee of current account state |
| Local claims and manual packet | Opt-in integration with existing roles and coordination | Point-in-time conflict check; no distributed ownership or automatic switch |
| Resource panel and accessible roadmap | Isolated renderer/interaction tests | Full candidate integration and browser acceptance pending |
| Subagent and high-resource advice | Explicit opt-in read-only budget; fresh distinct pools; focused tests | No automatic execution or provider setting changes |
| Usage history/outcomes | Local bounded manual receipts tied to exact task/HEAD; focused tests | Full CLI integration pending; no provider telemetry or verified outcome |
| Roadmap/task readiness and context policy | Advisory readiness/risk binding, distinct-pool fallback and byte caps | Full integration tests pending; not distributed locking |
All new gates remain pending on exact integrated candidate; no release authorization.

Phase 2 focused evidence: 28/28 Python tests, updated isolated Chromium fixture at 1280/390/320px. See `MULTI_AI_DRAFT_ACCEPTANCE.md` for exact blob identities and pending gates. Release remains held.
