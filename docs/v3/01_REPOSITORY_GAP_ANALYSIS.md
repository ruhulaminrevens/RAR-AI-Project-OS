# 01 · Full Repository Gap Analysis

## Executive decision

v2.4.0 is an operational project-governance kit with a local Python CLI, managed templates, task/evidence workflows, 20 engineering domains, 13 mirrored skills and optional Chromium QA. It is not yet an autonomous software factory. The next investment should be execution contracts, safety and adapter coverage, not another prompt catalog.

**Audit scope:** full recursive Git tree inventory (not truncated); targeted source inspection of rar.py, install.py, publish.py, design/engineering/protocol documents, task/state templates, all six test modules' test inventory, and both CI workflows. Selected implementation functions were inspected; not every source line was independently re-audited or dynamically attacked. No application repo, device, production environment or live credential was tested. Findings marked potential require reproduction before claiming a defect. 

## 1. Frozen baseline and evidence

| Item | Observed |
|---|---|
| Version / main | 2.4.0 / f2aac6f4abc0878d86f5670f9b6f31311e69219b |
| Release | [v2.4.0](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases/tag/v2.4.0), source ZIP + SHA-256 asset published |
| PR validation | [47268830754](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/actions/runs/47268830754), success; 9 OS/Python jobs + Chromium job |
| Main validation | [47269019961](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/actions/runs/47269019961), success |
| Release workflow | [47269019882](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/actions/runs/47269019882), success |
| Test evidence | PR Ubuntu log: 48 tests, 1 skipped; dedicated browser job: 5 tests passed including positive/negative fixture. No manual screenshot review or real app certification. |
| Governance | GitHub GET branches/main: protected=false, required checks off. GET rulesets returned 403 with plan/visibility restriction message. Do not make private repo public to solve this. |
| Runtime | Python stdlib core + Git; optional Playwright 1.65.3; Windows/macOS/Linux CI with Python 3.11–3.13 |

Source permalink prefix: https://github.com/ruhulaminrevens/RAR-AI-Project-OS/blob/f2aac6f4abc0878d86f5670f9b6f31311e69219b/

## 2. Repository inventory and reuse

| Path/group | Current responsibility | Decision |
|---|---|---|
| rar.py (~65 KB) | CLI, Git, adoption/sync, task state, context, scan, validate, reports | Keep entry point and existing flags/output contracts; incrementally extract modules |
| install.py | Missing-file template install, conflict checks | Preserve entry point; unify planner/path policy with adoption |
| publish.py | Bootstrap a new private copy of central kit, owner check | Preserve behavior; not a generic application publisher; update known packaging allowlist if modules added |
| template/.rar-ai/ | Project brief/state, decisions, protocol, 20-domain framework, design, prompts, roles, skill sources, tasks, visual_qa.py | Keep project-owned state separate from managed files |
| template/.agents and .claude | 13 roles in two client-specific mirrors | Generate/check mirror parity; no extra competing roles |
| template/{AGENTS,CLAUDE,GEMINI}.md | AI entry points | Keep project-local rules and selective context loading |
| tests/test_{hybrid,install,v2,framework,skill_sources,visual_qa}.py | Core regression and optional browser fixture | Extend, don't delete |
| .github/workflows/{validate,release}.yml | OS matrix, Chromium smoke, central source release | Reuse; harden supply chain and enforce approval outside workflow |
| docs/, README, VERSION, CHANGELOG | User guide, prior releases, palette | Preserve historical version docs; simplify navigation and link lifecycle docs |

## 3. Capability gaps

Status: E = executable baseline; P = partial implementation; G = guidance only; N = absent. Priority P0 blocks safe automation; P1 blocks supported production lifecycle; P2 enhancement. IDs map to roadmap.

| ID | Area / observed code | State | Priority | Required change |
|---|---|---|---|---|
| G01 | Branch rules: main unprotected; protocol is advisory | P | P0 | Enforce via available private-repo controls; otherwise documented manual gate and no unattended merge |
| G02 | rar.py monolithic responsibilities; install/adopt separate planners | P | P1 | Extract tested core services; unify path/conflict policies; compatibility wrappers |
| G03 | discover(): root markers only; adopts one or generic | P | P1 | Bounded read-only multi-stack detection, monorepo units, confidence/evidence, user override |
| G04 | init aliases adopt; Git commit + ai/ branch needed; no app starter | P | P1 | Safe empty-folder scaffolds + existing-repo adoption; dry-run plan, no overwrites |
| G05 | skills_catalog lists 13 roles; framework prints 20 domains | P | P1 | Deterministic task-to-role/domain/tool routing; select minimal relevant context |
| G06 | task_start/checkpoint one active local task; resume reports remote_verified false | P | P0 | Explicit ownership, base/head and path conflict checks; remote verification; no implied distributed lock |
| G07 | build_context bounded by characters, selected paths and regex exclusions | P | P0 | Allowlisted context classes, exact budgets/truncation metadata, secret/PII deny rules and review before export |
| G08 | PROFILES contains 10 profiles; only Python and Flutter have built-in commands | P | P1 | Reviewed adapter catalog, discovered scripts and mandatory project-specific gates; unsupported status explicit |
| G09 | validate executes trusted custom argv, timeout; no isolated process policy | P | P0 | Approved plan digest, sanitized environment, scoped cwd, bounded output/process tree termination, explicit run |
| G10 | scan tracked text pattern checks, file size/binary/history limits | P | P0 | Improve scope accounting; optional reviewed secret/SAST/dependency/license tooling; suppress values |
| G11 | visual_qa.py local Chromium capture, four profiles, no visual comparison or journey tests | P | P1 | Approved baseline comparison, real interaction/keyboard/a11y tests, cross-browser where appropriate |
| G12 | Engineering Framework performance checklist; no universal metrics runner | G | P1 | Adapter benchmarks, baseline/after comparability, thresholds, not-measured status |
| G13 | release() preview only; release.yml packages central Git source ZIP | P | P1 | Artifact build, digest, SBOM/provenance, approved release policies per application |
| G14 | No application deployment adapter, migration/rollback execution | G | P0 | Plan/stage/verify/rollback contracts; separate approval, target/environment identity and backup evidence |
| G15 | No telemetry collector, scheduler or incident executor | G | P1 | Read-only health snapshots, SLO definitions, alert/runbook integration; controlled rollback only |
| G16 | portfolio/report HTML static local snapshots | P | P2 | Evidence-based command center, next actions, mobile sidebar navigation, safe artifact export |
| G17 | Template sync hashes preserve local state; multi-file changes sequential | P | P0 | Preflight/journal, stale plan rejection and recoverable interruption; no destructive auto rollback |
| G18 | No provider execution broker; skills are instructions | N | P1 | Provider-neutral work packets and optional authorized adapters; no simulated agent execution |
| G19 | No validated end-to-end application lifecycle fixtures beyond Python and browser synthetic tests | P | P1 | Representative adapter pilots and scratch-to-stage acceptance |
| G20 | CI pinned older Node-20 actions warning in PR logs; release checksum only | P | P1 | Review supported pinned actions, dependency lock/provenance, least-privilege CI and policy tests |

## 4. Safety review — concrete concerns to reproduce

These are static-review findings and design risks, not evidence of exploitation.

| Ref | Observation | Risk / regression acceptance |
|---|---|---|
| S01 / G01 | main is not protected in GitHub response | No automatic production or release action on an unreviewed branch. Verify required checks/PR policy; if unavailable, record unenforced and require a manual review gate. |
| S02 / G09 | configured_checks rejects shell executable names but permits other named interpreters and project scripts; validate inherits environment | A denylist is not a sandbox. Treat all scripts as executable code; approval binds argv/cwd/head/env policy; isolated runner must not inherit unrelated tokens. Test malicious fixtures without real secrets. |
| S03 / G09 | validate uses subprocess.PIPE then truncates output tail | Potential unbounded memory/output and lingering descendants. Test oversized output, timeout, child cleanup, Windows process handling; never persist raw sensitive logs. |
| S04 / G17 | sync/adopt use multiple writes; existing hash checks are per-file | Partial application on interruption or race possible. Preflight all paths and recover via journal; no silent overwrite or stale locks. |
| S05 / G06 | local task ownership and registry JSON are not distributed locks | Concurrent workers could overlap. One writer per scope; remote lease only if actual CAS backend exists; reject stale ownership. |
| S06 / G10 | scan skips symlink final entries, binary/large content; reports len(tracked paths) as files_scanned | Count actual inspected, skipped and unavailable separately; test ancestor symlink/reparse paths, NUL filenames, sensitive path reporting. Do not promise complete secret detection. |
| S07 / G07 | context excludes matching paths/text but uses character budget, not token count; selected files may include unrecognized secrets | Redaction/allowlist and explicit review; test secrets with alternate formats and export metadata, never call filtering foolproof. |
| S08 / G11 | browser request routing is best effort; redirects/network behavior can bypass interception, GET may mutate | Isolated synthetic loopback fixtures only, deny external network at environment boundary if required; test blocked navigation. No sensitive screenshots or production browser session. |
| S09 / G13 | release preview binds evidence to clean commit, not remote CI or approval; central ZIP checksums do not attest origin | Bind approved artifact, head, required checks and environment; separate attestation from checksum. |
| S10 / G04 | install allows named non-main/master branch, rar.py requires ai/ branch; different planners | Harmonize policy with compatibility mode and migration notes; test custom default, dirty and symlink paths. |
| S11 / G06 | checkpoint DONE requires local evidence at current clean commit; writing checkpoint changes tree | Keep observed tested code SHA vs checkpoint-containing SHA distinct; validate changed paths between them before claiming release evidence. |

## 5. Current profile and compatibility limits

| Current profile | Built-in validation | v3 expectation |
|---|---|---|
| python | unittest discovery | pytest/unittest detection plus reviewed packaging; no implicit install |
| flutter | flutter analyze, flutter test | Android build and integration via approved SDK; iOS separate macOS proof |
| node | none | lockfile-aware npm/pnpm/yarn test/lint/build review |
| php | none | composer/PHPUnit/Pest where present; lint; fixture server |
| wordpress | none | plugin ZIP, WP-CLI/isolated WordPress integration, PHP compatibility |
| static-web | none | local fixture, link/accessibility/Playwright checks |
| supabase-pwa | none | JS tests, RLS/migration/fixture tests, offline behavior |
| financial-tally | none | mock bridge, idempotency, reconciliation, authorized sandbox only |
| excel-mis | none | workbook fixture/formulas, exact totals, native Excel validation if needed |
| generic | none | explicit reviewed checks; unsupported automation clearly indicated |

New adapters are conditional: C/C++, .NET, Rust, Electron, Android native, API/services, n8n and data tools. Detection or docs alone do not confer support.

## 6. Prioritization and acceptance

P0 work first: policy and execution boundary, safe sync, evidence identity, secret handling, branch governance. P1 adds usable development paths, tests, builds and reliability only after P0 gates. P2 report polish after reliable data contracts. Do not score overall production readiness by averaging these gaps: a missing mandatory safety control blocks the affected action even when many other checks pass.

Retest: all baseline tests and CI, new hostile synthetic fixtures, schema compatibility, at least one representative application flow per declared supported adapter, documented limits and rollback/recovery evidence. See [roadmap](03_IMPLEMENTATION_ROADMAP.md) for task-by-task acceptance.

## 7. External reference mapping

- [NIST SSDF SP 800-218 v1.1](https://csrc.nist.gov/pubs/sp/800/218/final): secure lifecycle practices.
- [OWASP ASVS 5.0.0](https://owasp.org/projects/asvs): web application security requirements; map relevant requirements to evidence, not blanket certification.
- [SLSA v1.2 build track](https://slsa.dev/spec/v1.2/build-track-basics): provenance and artifact trust; claim no level until requirements independently verified.
- [OpenTelemetry signals](https://opentelemetry.io/docs/concepts/signals/): logs, metrics and traces for applicable services.

References inform proposed controls, not evidence the present repository meets them.
