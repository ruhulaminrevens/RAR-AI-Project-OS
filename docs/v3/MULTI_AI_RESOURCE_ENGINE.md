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
