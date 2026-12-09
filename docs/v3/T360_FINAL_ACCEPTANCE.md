# T360 final acceptance — released as v3.0.0 (owner authorization)

Reviewed baseline a770044f509446caac4138ea7fa8321ae51c7b82; Phase 5 PR #16 merged after 12/12 CI, 203 tree entries identical. This is a second-pass technical review by the implementing assistant, NOT independent human/security approval or exhaustive line-by-line penetration test.

## Hard gates and findings

| ID | Priority | Finding / acceptance | State |
|---|---|---|---|
| T360-F01 | P0 | VERSION push could publish without independent release approval | Proposed fix: manual-only held workflow, read-only token, exact SHA check and no publication path; test required |
| T360-F02 | P0 | Legacy stage mutations could bypass unresolved recovery receipts; rollback preview not bound to current source | Proposed fix: shared guard at mutation, exact PENDING receipt for internal recovery, clean source binding and recheck; test required |
| T360-P0-01 | P0 | Independent review and owner final release authorization | BLOCKED: no independent reviewer sign-off; owner explicitly prohibited release while mandatory gates remain |
| T360-P0-02 | P0 release gate | Roadmap requires Python/static/Node scratch-to-isolated-stage; only static has actual staging | BLOCKED: Python/Node native tests pass but full scratch-to-stage not implemented |
| T360-P0-03 | P0 release gate | Manual visual/a11y review of Command Center and baseline screenshots | NOT_RUN: automated Chromium passes do not substitute |
| T360-P0-04 | P0 | Final release approval, final released artifact and rollback | BLOCKED: no approved release or signed attestation |
| G01 | P0 governance | main protection disabled, required checks off; manual gate documented ADR 0002 | UNENFORCED; keep private and exact-head manual merge |
| T340/G20 | P1 | Dependency lock/SBOM, signed provenance | Deferred; unsigned source archive inventory, pinned direct tools only |
| T301/T303 | boundary | Runner is trusted code, not verified hostile-code sandbox; host auth/isolation callbacks mocked | Limited; prohibit untrusted/production execution |
| T321/T331 | boundary | Secret/PII heuristics and scoped SAST; live dependency audit absent | Limited; no full security claim |
| T322/T351 | boundary | Local claims/receipts not distributed or crash durable | Limited; manual recovery |
| T334/T353 | P1 | Actual specialized integrations and real application pilots | Deferred; see capability matrix |

## Acceptance evidence

Phase 0–5 exact PR links: #11 (core), #12 (discovery), #13 (orchestration), #14 (quality), #15 (artifact/stage), #16 (reliability). Each merged after successful exact-head CI and tree verification. Phase 5 merge-push CI 47329960574 failed on Playwright wait_for_function vs CSP; T360 changes the assertion without weakening CSP. Initial candidate archive test rejected valid Git DOS regular-file modes; T360 adds actual Git archive fixture while preserving exact regular blob equality. Latest PR baseline Windows 3.11: 132 discovered, 127 passed, 5 skipped; dedicated browser/PHP/Bandit passed. Candidate job must compare git archive bytes to exact regular committed blobs, verify deterministic archive twice, test extracted CLI and actual four representative pilots. Actual runtime-source Bandit scan is a separate scanner review lane; findings must be triaged independently, no scan result implies release authorization. Candidate artifact is not published v3.0; VERSION remains 2.4.0. Actual final CI result recorded separately in PR checkpoint. No false gate PASS based on docs alone.

## Release decision

BLOCKED. Do not publish/tag/bump version until open mandatory gates resolved and independent reviewer + owner explicitly approve exact final head. Release workflow is intentionally held (no write token or publish path) pending separate reviewed restoration. Do not dispatch expecting publication. Scope narrowed to trusted local workflows; no real app data/deployment. [Upgrade guide](MIGRATION_GUIDE.md), [capabilities](SUPPORTED_CAPABILITIES.md), [machine-readable hold](RELEASE_GATE.json).

R1: CI 47331095853 Windows 3.11/3.12/3.13 failed exact ZIP/blob equality; canonical ZIP now writes raw committed blobs directly, independent of Git checkout conversion. Regression fixture enables core.autocrlf; exact byte comparison remains mandatory. Retest pending.

## Final decision — 2026-12-09

The repository owner authorized release of v3.0.0. P0-01, P0-03 and P0-05 were waived by the owner; P0-02 (Python/Node scratch-to-stage) was descoped from 3.0; P0-04 was granted. Evidence: 13/13 CI jobs on the release head (Windows, macOS, Linux × Python 3.11–3.13, browser, PHP, SAST, candidate). The fixes found once CI ran (Windows CRLF provenance, roadmap preview digest, Windows 3.11 test mock) are in the release. This record does not claim independent human review took place.
