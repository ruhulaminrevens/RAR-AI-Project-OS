# Claude Code setup: guide and adoption record

How RAR AI Project OS configures Claude Code in adopted projects, how to review that setup, and what was taken from the public reference.

## Review a project

```powershell
python rar.py --root <project> claude-code --markdown
python rar.py --root <project> --format json claude-code
```

The command reads tracked files at the current commit's worktree and checks CC-01 to CC-11 ([Engineering Framework domain 12](../template/.rar-ai/ENGINEERING_FRAMEWORK.md#claude-code-setup-review)). It writes nothing, uses no network, and never starts Claude Code, a hook or an MCP server. Credential values are not printed. Exit code is 1 on FAIL, 0 on PASS or REVIEW, 2 on an error.

| Status | Meaning |
|---|---|
| FAIL | The setup is broken, or lets something run or leak that should not. Fix it. |
| REVIEW | A person should decide. The current choice may be fine. |
| PASS | The files look right. It does not prove that instructions are followed. |
| NOT_APPLICABLE | The project does not use that feature. |

It does not read user settings (`~/.claude`), managed settings, plugins or untracked files, and its text checks are heuristics.

## What adoption and sync install

| File | Effect |
|---|---|
| `CLAUDE.md` | Loads `AGENTS.md` through `@AGENTS.md` and adds four Claude Code working rules. |
| `.claude/skills/*/SKILL.md` | The same 13 roles. Descriptions now say when each applies. `.agents/skills` stays identical. |
| `.claude/agents/rar-reviewer.md` | Read-only subagent (`Read, Grep, Glob`) for a second look in a fresh context. Runs only when Claude or the user delegates to it. |
| `.rar-ai/claude-settings.example.json` | Reference only. **No permission changes until the owner copies rules to `.claude/settings.json`.** |

Existing projects: `python rar.py --root <project> sync` previews the update; apply it on a clean task branch. A `CLAUDE.md` changed locally is reported as a conflict or kept, never overwritten. In that case replace the sentence that asks Claude to read `AGENTS.md` with a line containing only `@AGENTS.md`.

### Turning on the permission reference

Read each rule, copy the wanted ones to `.claude/settings.json`, and commit that on a task branch after owner approval. Deny rules win over ask, and ask wins over allow. The rules match command text. They reduce accidents but are not a sandbox: `git -C . push`, or a script that opens `.env` itself, is not matched. Keep branch protection and CI as the real gate.

## The main defect this fixed

Up to v3.2.0 the template `CLAUDE.md` told Claude in words to read `AGENTS.md`. Claude Code reads `AGENTS.md` by itself only when there is no `CLAUDE.md`, so the shared rules reached the session only if Claude chose to open the file. The [official memory guide](https://code.claude.com/docs/en/memory#agents-md) names this setup and recommends the import.

## Reference analysis

Source: [shanraisshan/claude-code-best-practice](https://github.com/shanraisshan/claude-code-best-practice) at `dbe0183e0a6aedd34db44ec1bcd9a458644e6b62` (2026-12-23), MIT, © 2025-2026 Shayan Rais. It was read as reference material. No file, script or text was copied and nothing from it was run or installed. Claims that affect behavior were checked against the official Claude Code pages for [memory](https://code.claude.com/docs/en/memory), [skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents) and [permissions](https://code.claude.com/docs/en/permissions) on 2026-12-23.

| Practice | Decision | Where |
|---|---|---|
| Short instruction files, imports, path-scoped rules | Adopted | `CLAUDE.md`, CC-01 to CC-04 |
| Description is a trigger, not a summary | Adopted | 13 skills in both formats, CC-05 |
| Separate context finds what the author missed | Adopted, read-only | `rar-reviewer` |
| Enforce rules in settings instead of prose | Adopted as an inactive reference | Example settings, CC-07 |
| Instructions name the exact test command | Adopted | CC-11 |
| New task, new session; compact early with a hint; rewind instead of stacking fixes | Adopted | `USAGE_OPTIMIZATION.md` §4 |
| Plan first, verify each step, small changes | Already covered | Engineering Framework §05, `PROTOCOL.md` |
| Research → Plan → Execute → Review → Ship | Already covered | Engineering Framework §05 |
| Broad allow lists, `bypassPermissions` agents, automatic approval of all MCP servers | Rejected | Conflicts with owner approval gates; flagged by CC-06, CC-07 and CC-09 |
| Hooks for sounds, formatting, approvals | Not installed | Hooks run commands unasked; each project decides, CC-08 |
| MCP servers, third-party workflow and skill packs | Not installed | Catalog-only policy; use `SKILL_SOURCES.md` |
| Agent teams, autonomous loops | Not adopted | One writer per task, bounded cost |
| Always squash; one commit per file | Not adopted | Each project keeps its own Git rules |
| Personal tips (terminal, voice, status line, themes) | Out of scope | User preference |

The reference changes often. Check official documentation before relying on a version-specific detail.
