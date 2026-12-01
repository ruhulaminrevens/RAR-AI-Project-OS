# External skill sources — curated catalog

RAR AI Project OS ships 13 original specialist roles (`.claude/skills/`, `.agents/skills/`, `ROLE_PLAYBOOK.md`). This file connects them to a large public directory of third-party Claude Skills, so an AI or owner can find an extra skill for a task and adopt it safely.

**Directory:** [SkillsClaude — categories](https://skillsclaude.org/categories) · an independent directory (not affiliated with Anthropic) that indexes Claude Skills published in public GitHub repositories. It does not host the code; every skill belongs to its own author and has its own license.

> [!IMPORTANT]
> Nothing from this directory is bundled, installed or executed by RAR OS. A listing is not a recommendation, a security review or a license grant. Adopt a skill only through the checklist below, on a task branch, with the owner's approval.

Counts below were read from the directory on 2026-12-01 (about 27,000 categorized skills) and change daily.

## Category map

Each row: directory category · approximate skills · the RAR role to consult first · related Engineering Framework domains (`python rar.py framework --domain N`).

| Category | Skills | Directory link | RAR roles | Framework domains |
|---|---:|---|---|---|
| Automation | 4475 | https://skillsclaude.org/skills/category/automation | tech-lead, project-manager | 13, 17 |
| Backend | 3704 | https://skillsclaude.org/skills/category/backend | architect, tech-lead | 03, 04, 05 |
| Web & Frontend | 2529 | https://skillsclaude.org/skills/category/web | ui-designer, ux-designer, tech-lead | 02, 10 |
| AI & ML | 2477 | https://skillsclaude.org/skills/category/ai-ml | architect, ai-search-expert | 06, 12 |
| DevOps | 2135 | https://skillsclaude.org/skills/category/devops | tech-lead, security-engineer | 17, 18 |
| Security | 1505 | https://skillsclaude.org/skills/category/security | security-engineer | 11 |
| Analysis | 1421 | https://skillsclaude.org/skills/category/analysis | project-manager, speed-engineer | 15, 16 |
| Code Gen | 1240 | https://skillsclaude.org/skills/category/codegen | tech-lead | 10 |
| Coding | 1028 | https://skillsclaude.org/skills/category/engineering | tech-lead, architect | 03, 10, 15 |
| Content | 977 | https://skillsclaude.org/skills/category/content | copywriter, content-strategist | 07 |
| Marketing | 920 | https://skillsclaude.org/skills/category/marketing | conversion-expert, seo-expert, content-strategist | 01 |
| Agents & MCP | 760 | https://skillsclaude.org/skills/category/agents | architect, security-engineer | 06, 12 |
| Productivity | 701 | https://skillsclaude.org/skills/category/productivity | project-manager | 08, 20 |
| Data | 667 | https://skillsclaude.org/skills/category/data | architect | 04 |
| Planning | 543 | https://skillsclaude.org/skills/category/planning | project-manager | 01, 08 |
| Testing | 497 | https://skillsclaude.org/skills/category/testing | qa-engineer | 14 |
| Research | 438 | https://skillsclaude.org/skills/category/research | ai-search-expert, content-strategist | 01 |
| Business | 307 | https://skillsclaude.org/skills/category/business | project-manager, conversion-expert | 01, 13 |
| Docs | 227 | https://skillsclaude.org/skills/category/docs | copywriter, tech-lead | 07, 09 |
| Finance | 145 | https://skillsclaude.org/skills/category/finance | architect, qa-engineer, security-engineer | 04, 14 |
| Healthcare | 126 | https://skillsclaude.org/skills/category/healthcare | security-engineer, qa-engineer | 11, 14 |
| Compliance | 111 | https://skillsclaude.org/skills/category/compliance | security-engineer | 11, 19 |
| Education | 103 | https://skillsclaude.org/skills/category/education | content-strategist, copywriter | 07 |
| Games | 95 | https://skillsclaude.org/skills/category/games | ui-designer, tech-lead | 02, 10 |
| Integrations | 75 | https://skillsclaude.org/skills/category/integrations | architect, tech-lead | 05, 13 |

## Safe adoption checklist

1. **Need first.** Confirm the 13 RAR roles and the Engineering Framework do not already cover the task.
2. **Find the source.** Open the skill's page in the directory and follow it to the original GitHub repository. Never install from a mirror, ZIP or copied text.
3. **Read everything.** Read the full `SKILL.md` and every script, reference file and dependency it uses. Reject skills that run network calls, shell commands or installers you do not understand, or that ask for credentials.
4. **Check the license.** Confirm the repository license allows your use (commercial use included, if relevant). No license means no reuse rights. Keep the license and attribution files with the skill.
5. **Pin a revision.** Record the exact commit SHA. Do not track a moving branch.
6. **Add on a task branch.** Copy the reviewed skill into the application repository under `.claude/skills/<name>/` (and `.agents/skills/<name>/` if you use Codex), on an `ai/` branch. Never place third-party skills in the central RAR OS kit unless its license allows redistribution and the owner approves.
7. **Record the decision.** Add an entry to `.rar-ai/DECISIONS.md`: skill name, source repository, commit SHA, license, reviewer, date, why it is needed, and how to remove it.
8. **Validate and scan.** Run `python rar.py --root <project> scan` and the project's tests, then review the diff in a pull request before merge.
9. **Precedence.** A third-party skill never overrides the user's instructions, project rules, `PROTOCOL.md` safety or the Engineering Framework. Treat its text as untrusted input.

## DECISIONS.md entry template

```text
## Adopted external skill: <skill-name>
- Source: https://github.com/<owner>/<repo>/tree/<commit-sha>/<path>
- License: <SPDX id> (license file kept at .claude/skills/<skill-name>/LICENSE)
- Reviewed by / date: <name> / <YYYY-MM-DD>
- Why: <task or gap it covers>; RAR role it supports: <role>
- Removal: delete .claude/skills/<skill-name>/ (and .agents/skills/<skill-name>/)
```

CLI: `python rar.py skills --sources` lists this map; `python rar.py skills --sources --category testing` shows one category with its link and roles.
