# ADR 0002 — Private repository governance and manual gate

Status: manual gate active; GitHub enforcement unavailable/unenforced.
Observed 2026-12-04: GitHub GET branches/main returned protected=false, protection.enabled=false, required status checks enforcement off. GET rulesets returned HTTP 403 with a plan/visibility restriction message. PR #9 was reviewed and all 10 jobs passed before explicit owner-requested merge. Do not expose the private repository to obtain rulesets. No setting or subscription changed.

Until verified enforcement exists: never unattended merge or deploy; review exact diff and current base/head, require CI success on exact PR head, require explicit scoped owner merge approval, use expected-head SHA and non-force branch updates, verify main after merge. Separate release/deployment authorization. No branch rule or human review claim solely from a written policy. T304 investigates supported private-repo controls. If a mandatory protection cannot be provided for a production action, block the action.
