# Multi-AI resource engine — draft foundation

Base candidate: 579630029abdf7043bd30e1ff7664eeb5fd1222f.
This change is advisory, local, and opt-in. Existing routing output is unchanged
without the new flag. No provider SDK, API, network call, credential storage,
automatic switch, release approval, or new dependency.

## Manual input

    {
      "observations": {
        "antigravity-gemini": {
          "short": {"remaining": 3, "observed_utc": "2026-12-06T06:00:00Z"},
          "weekly": {"remaining": 76, "observed_utc": "2026-12-06T06:00:00Z"}
        },
        "antigravity-claude-gpt": {
          "short": {"remaining": 0, "observed_utc": "2026-12-06T06:00:00Z"},
          "weekly": {"remaining": 50, "observed_utc": "2026-12-06T06:00:00Z"}
        }
      }
    }

Historical example only. Refresh timestamps from actual observations, not merely
by editing the example. Unobserved independent ChatGPT/Codex pools are unknown.
The optional models array replaces the alias registry. Each object has id, pool,
tier (light/standard/advanced), and included (boolean; true only after owner
confirms no additional cost for that usage). Default included is false for every
model. Map shared allowances to the same pool; only confirmed independent
allowances may use separate pools. No assertion about real provider offerings.

RAR policy (not provider limits): fresh short observations <=30 minutes old,
weekly <=24 hours old; future or missing readings ineligible. Minimum remaining
on BOTH windows: light 10%, standard 20%, advanced 40%. Checkpoint recommendation
at <=15%, or no eligible model, or conflict. No speculative replenishment.
Choose the least capable eligible tier first, then higher remaining quota.
Subagents and turbo disabled in this foundation.

## CLI

    python rar.py --root <project> route --task "Review architecture" --ai-observations .rar-ai/ai-observations.json
    python -m rar_os.services.ai_resources --input /path/to/observations.json --category architecture

Exit 2 means hold or invalid input. Standalone mode has only a manual conflict
flag; the integrated route additionally checks existing local common-Git claims.
This is a point-in-time advisory check, not an atomic claim or distributed lock.
Do not use it to replace coordination, task contracts, evidence or approvals.
No actual cross-provider dispatch or quota acquisition is supported.

## Acceptance scope

Focused local Python tests cover shared pools, the supplied 3%/0% scenario,
unknown/stale/future quotas, cost confirmation, conflicts, weekly restriction,
risk, invalid values, and new aliases. Full candidate tests, cross-platform
tests, browser accessibility, security review and human acceptance remain
pending. Existing release gates remain unchanged and release_authorized=false.
Model preference ranking, budget allocation, usage history and outcome evidence,
and direct roadmap readiness binding require subsequent implementation. Packet
and dashboard integration code is described below; full integration tests remain
pending. No release or version bump.

## Command Center and handover integration

The same optional observation input can be attached to a manual packet. HOLD is
included as a warning in the packet, not an authorization to start or switch.
Existing context filtering and packet target-bound digests are preserved.

    python rar.py --root <project> packet --task "Review architecture" --ai generic --ai-observations .rar-ai/ai-observations.json
    python rar.py --root <project> command-center --out <new-report.html> --ai-observations .rar-ai/ai-observations.json --ai-task "Review architecture"

Use the existing export preview/apply procedure. Observation bytes and task
description are digest-bound in the command-center preview; the snapshot is
re-evaluated on apply. AI resources are NOT_CONFIGURED without explicit input.
The panel is offline and read-only. Roadmap filter counts, clear/empty state,
keyboard tabs, mobile width and reduced-scroll-motion improvements are isolated
from the PulsoIcon assets/recipes. Full integration and browser gates are not
certified by the isolated fixture tests.

See `MULTI_AI_DRAFT_ACCEPTANCE.md` for the exact focused evidence, capability matrix, and continuation checkpoint.


## Resource policy expansion

Optional `policy` fields in the quota observation JSON: `minimum_effort`
(light/standard/advanced, escalation only), `preferences` (category to ordered
model alias list), `context_limit_bytes` (1000..64000), `review_slots` (0..2,
default 0), and `allow_high_resource` (boolean, default false). Model entries
may include a provider alias; this is metadata, not API access. Configure actual
shared allowances correctly. A distinct pool name is a manual assertion, not
proof of a separate allowance.

Ranking selects the least capable sufficient tier, then task-category
preferences, then remaining quota. Same-pool alternatives are separate from
fallbacks, which contain at most one candidate per other pool. Checkpoint when
the selected pool is within 10 percentage points of its effort threshold, or
when the earlier low-pool or conflict rules apply. Context cap is 4000 bytes
on HOLD, otherwise 8000/16000/32000 by tier, reduced for low quota, checkpoint
or user cap. These are UTF-8 byte caps, not token forecasts. Manual packet
exports apply the cap and omit extra requested files on HOLD; normal context
filtering remains in force.

Advanced review proposals require explicit slots, 80% or more fresh remaining
in primary and separate reviewer pools, and no checkpoint condition.
High-resource recommendation additionally requires explicit opt-in and 90%
or more remaining for the selected advanced model. These are conservative RAR
policies, not provider limits; no automatic parallel agent, write, or setting
change. A read-only AI review is not independent human approval.

For configured roadmaps add `--ai-node <node-id>` to route, packet or
command-center with quota observations. New-work recommendations require
the existing projection at matching clean HEAD, a NOT_STARTED node in the
ready frontier and no unmet dependencies. Existing claims, legacy active task
pointers and an existing referenced task contract block new-work advice.
Missing or stale readiness does not become PASS. Project manifest risk, when
present, is a floor. Keep observation files untracked and locally excluded
from Git; an untracked file will otherwise make a roadmap worktree dirty.
The standalone module has no project/roadmap access and is advisory only.
This is not an atomic or cross-machine ownership guarantee.

## Local usage receipts

`ai-usage` is an explicit local manual evidence ledger, not provider telemetry
or billing reconciliation. Use `python rar.py --root <project> ai-usage` to
list receipts. An event JSON follows `schemas/ai-usage.v1.json`; fill the
actual current full HEAD, active task ID, manually observed model/pool alias,
UTC timestamp, actual input/output token counts (or null when unknown), and
reported outcome. Do not store prompts, credentials, session tokens or raw
output. Keep the observation file locally Git-excluded. Example workflow:

    python rar.py --root <project> ai-usage --event .rar-ai/usage-event.json
    python rar.py --root <project> ai-usage --event .rar-ai/usage-event.json --apply --digest <exact-preview-digest>

Receipt writes require an existing task branch, clean exact HEAD, matching
active task/branch, ancestor baseline, existing common-Git lock and exact
preview digest. The local file rar-ai-usage-v1.json in the common Git metadata
directory is limited to 256 receipts and 512 KiB; a full ledger stops rather
than discarding evidence. It records checkpoint state and, only when the
existing validation gate considers it current, a SHA-256 of its actual
validation bytes. No validation digest certifies the reported task outcome.
Local receipt hashes detect accidental changes, not authenticated tampering.
The Command Center shows only aggregate known counts and explicit unknowns,
not raw receipts. No automatic upload or provider query. No quota is inferred
from token totals, and manual observations never change release gates.
