# Supported capability matrix — development candidate, not v3 release

Evidence baseline: merged Phase 5 a770044f509446caac4138ea7fa8321ae51c7b82; Phase 5 CI 47329248709 (12/12). Final candidate CI separately linked from PR. All automation assumes trusted single-writer local code and tools. Tier A below means tested action, not complete app/stack support.

| Stack | Verified action | Evidence / tool lane | Not supported or not run |
|---|---|---|---|
| Python | scaffold, adopt, unittest, local validation | Python 3.11–3.13 Windows/macOS/Linux synthetic pilots | native packaging / scratch-to-stage not run |
| Node | scaffold, native node:test, existing adopt/migrate | same matrix, runner Node installed | generic scripts, build and scratch-to-stage not run; registry audit unverified |
| Static web | scratch, structural check, explicit committed text ZIP, isolated local HTTP stage/rollback | same matrix; Chromium on Ubuntu | live hosting, arbitrary binary assets, app-wide browser acceptance |
| PHP | existing adopt, lint and functional smoke | dedicated Ubuntu PHP job, 8.3.6 observed Phase 3; other OS conditional | Composer dependency install/build, full WordPress environment |
| Flutter | fixed analyze/test commands | Windows synthetic batch only | actual SDK/native build not run |
| WordPress | limited PHP lint/smoke | shared PHP fixtures | WP integration/plugin packaging not run |
| Supabase/PWA | marker discovery, guidance | synthetic tests only | real RLS, migrations, offline sync not run |
| Tally / Excel MIS | synthetic integer balance and duplicate fixture; ambiguity blocks retry | stdlib fixture matrix | live bridge/posting, workbook/Excel formulas, actual idempotency not run |
| AI providers | manual local packets for ChatGPT, Claude, Gemini, DeepSeek, Codex | local export fixtures | external API execution/auth not run |

Security: tracked heuristic coverage and actual Bandit synthetic fixtures; no comprehensive DLP/SAST/dependency certification. Native npm audit requires explicit network consent, not tested live. Browser checks: automated synthetic and Command Center interaction, manual screenshot/a11y review pending. Observability: point-in-time local, not a scheduler, telemetry service or uptime SLA. Remote verification transport mocked; local claims and recovery receipts advisory. No signed provenance, verified host sandbox or production authorization. Exact stable version remains 2.4.0.

R1 stacked development: exact trusted Python/Node starter native-stage adapters added, disposable extraction/tests/entrypoint smoke only. See T360_R1_REVIEW.md; final CI pending. No general native application build or persistent deployment.
