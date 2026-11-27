# Universal prompts (any AI)
## Initialize (first time, or missing context)
Repository: <owner/name>; target branch: <branch>; task: <ID or objective>. Read AGENTS.md and .rar-ai/PROTOCOL.md, PROJECT_BRIEF.md, PROJECT_STATE.md, DECISIONS.md and relevant task records from the actual repository. Verify repo access, branch and latest head. State available permissions, baseline, conflicts, selected skills and next safe action. Preserve existing instructions and features; do not write without appropriate authorization.

## Resume (different platform, device or chat)
Repository: <owner/name>; task branch: <branch>; task ID: <ID>. Continue from the latest verified remote checkpoint. Read AGENTS.md and .rar-ai/ files first. Check remote head and handoff ownership; reconcile stale state before changes. Do not use memory as source of truth. If repo access is unavailable, ask only for the current sanitized context snapshot or necessary source files; stay read-only until verified.

## Handover
Checkpoint & Handover. Update task and PROJECT_STATE, record actual source/head, changed paths, tests, pending work, PR/deployment status, risks and next action. Persist only with authorization, verify remote checkpoint and branch head, then report handoff readiness. If you cannot persist, provide full sanitized checkpoint marked UNPERSISTED; do not claim synchronization.

## ChatGPT Project Instructions (paste once per project)
Use the named repository and task branch as source of truth. At every new chat read AGENTS.md and referenced .rar-ai/ files from the live repository; verify current head and ownership before edits. If unavailable, ask for minimum current evidence and label snapshot stale/unverified. Select roles by task, QA for code and Security for sensitive changes. Continue from the last verified checkpoint without repeating known context. Preserve existing features and rules. Never invent access, changes, tests, deployment or persistence. Handover follows the repository protocol. Use separate project per repo and explicit branch/task when ambiguous.

## Chat-only / mobile without repo access
Attach current sanitized AGENTS.md, .rar-ai/PROTOCOL.md, PROJECT_BRIEF.md, PROJECT_STATE.md, DECISIONS.md, relevant task/role files and only necessary source at the recorded SHA. Ask for proposed patch/analysis, not direct edits. Hand the patch and checkpoint to the authorized repo writer; verify current base before applying.
