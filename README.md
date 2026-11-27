# RAR AI Project OS

**Universal AI Development Infrastructure · Multi-AI · Cross-device · GitHub-first**

একটি reusable development operating system — ChatGPT, Codex, Claude, Gemini, DeepSeek, Cursor এবং অন্য AI tools দিয়ে একই software project নিরাপদভাবে চালিয়ে যাওয়ার জন্য। এটি কোনো AI model, SaaS subscription বা automated deployment service নয়। এটি project instructions, skills, Git workflow, evidence-based testing এবং durable handover-এর সমন্বয়।

> **Core principle:** Chat memory নয়, প্রতিটি project-এর verified GitHub repository, branch, commit এবং checkpoint হলো source of truth।

## Contents

- [Architecture ও workflow](#architecture)
- [Quick start: নতুন ও existing project](#quick-start)
- [AI platform setup](#ai-platform-setup)
- [13 specialist skills](#specialist-skills)
- [Task management ও handover](#handover)
- [Security ও release gates](#safety)
- [UI/UX design intelligence](#design)
- [Testing ও troubleshooting](#validation)
- [FAQ এবং limitations](#faq)

<a id="architecture"></a>
## 1. Architecture — কেন এই system?

Office PC-তে ChatGPT, বাসায় Claude, laptop-এ Gemini, phone-এ DeepSeek — AI বা device বদলালেও development state যেন হারিয়ে না যায়। প্রত্যেক AI নতুন session-এ actual repository থেকে প্রয়োজনীয় context পড়বে; পুরোনো chat-এর অনুমানের ওপর কাজ করবে না।

```mermaid
flowchart TD
    Owner[Project owner] --> OS[Central RAR AI Project OS]
    OS -->|Reviewed pinned template| A[Project A repository]
    OS -->|Reviewed pinned template| B[Project B repository]
    A --> S[Project-specific brief, rules, state]
    S --> T[Issue and dedicated task branch]
    T --> W[Focused implementation]
    W --> Q[QA and security review]
    Q --> H[Commit and verified remote checkpoint]
    H --> N[Next AI or device resumes]
    H --> P[Pull request]
    P --> M[Approved merge]
    M --> D[Separately approved deployment]
```

Central repository-তে reusable template, skills ও reference থাকে। Actual application-এর code, database schema, decisions, tasks, release status এবং checkpoint ওই application-এর নিজের repository-তে থাকবে। Central OS কখনো সব project-এর production database বা secrets-এর storage হবে না।

### File map

| Path | Purpose |
|---|---|
| `install.py` | Preview-first, create-only installer; overwrite বা auto-push নয় |
| `publish.py` | **শুধু নতুন, এখনো তৈরি হয়নি এমন central repo** publish করার helper; এই existing repo-তে পুনরায় চালাবেন না |
| `tests/test_install.py` | Offline installer safety tests |
| `template/AGENTS.md` | Universal AI entry point |
| `template/CLAUDE.md`, `template/GEMINI.md` | Platform-specific entry points |
| `template/.rar-ai/PROTOCOL.md` | Working rules and safety boundaries |
| `template/.rar-ai/PROJECT_BRIEF.md` | Project identity, goals, stack, constraints |
| `template/.rar-ai/PROJECT_STATE.md` | Latest verified checkpoint |
| `template/.rar-ai/DECISIONS.md` | Durable approved decisions |
| `template/.rar-ai/TASK_TEMPLATE.md`, `tasks/` | Task scope, owner, evidence, next step |
| `template/.rar-ai/PROMPTS.md` | Initialize, Continue, Handover, chat-only prompts |
| `template/.rar-ai/ROLE_PLAYBOOK.md` | Portable original skill instructions |
| `template/.rar-ai/DESIGN_GUIDE.md` | UI/UX resource selection, palettes, validation |
| `template/.agents/skills/` | 13 Codex-format skill files |
| `template/.claude/skills/` | 13 mirrored Claude Code skill files |

The published kit contains 43 files, including 13 original roles mirrored for Codex and Claude Code, plus the design guide. Template placeholders are **not** evidence of a project's actual state. Check the current Git tree and pin the central revision before installation.

Quick links: [Working protocol](template/.rar-ai/PROTOCOL.md) · [Universal prompts](template/.rar-ai/PROMPTS.md) · [Design guide](template/.rar-ai/DESIGN_GUIDE.md) · [Role playbook](template/.rar-ai/ROLE_PLAYBOOK.md).

<a id="quick-start"></a>
## 2. Quick Start — প্রথমবার setup

### Prerequisites

- Git, Python 3.8+ (use a maintained Python version), authenticated GitHub access; GitHub CLI optional.
- Central repo private; each AI must have authorized access separately. GitHub URL alone grants no access.
- Keep central kit in a separate local folder; never run installer on a production server, production directory, or unrelated repo.
- Existing projects: preserve project-specific instructions, build tools, release rules, migrations and uncommitted work.

### A. Existing project (recommended pilot)

Windows PowerShell example — paths and target repo are examples; confirm identity and substitute your actual path.

```powershell
git clone https://github.com/ruhulaminrevens/RAR-AI-Project-OS.git C:/AI/RAR-AI-Project-OS
cd C:/Projects/your-project
git remote -v
git status --short --branch
git fetch origin
git rev-parse HEAD
git branch -a
```

Stop if working tree is dirty, wrong repo, detached HEAD, or local/remote histories diverge. Do not reset, stash or clean automatically. Confirm the approved base (example: origin/main) and choose a unique branch that does not exist already.

```powershell
git switch -c ai/setup-project-os origin/main
python C:/AI/RAR-AI-Project-OS/install.py --target "C:/Projects/your-project"
```

Expected preview: CREATE / SAME / CONFLICT / UNSAFE counts; no files written. Inspect plan. If no conflicts/unsafe paths:

```powershell
python C:/AI/RAR-AI-Project-OS/install.py --target "C:/Projects/your-project" --apply
git status --short
git diff
```

Installer creates only missing files, checks paths and requires a clean named task branch for existing Git worktrees. It blocks main/master and detached/dirty branches; if your actual default branch has a different name, **you** must ensure it is not used as the write branch. Review newly created untracked files too — git diff alone does not show them. If AGENTS.md/CLAUDE.md/GEMINI.md already exists, preserve existing text and manually merge the RAR protocol entry point. Optional `--skip-conflicts` creates missing files but still returns nonzero when differing files exist. Do not overwrite project state during upgrades. Partial creation after I/O error is possible: inspect reported files, don't delete blindly.

### B. Brand-new project

Create the new application repository first; make an initial reviewed baseline commit, then a dedicated setup branch. Alternatively, use an empty local project folder for initial template generation and initialize Git before any collaboration. Fill project brief and state from actual requirements; create app scaffold only after architecture, acceptance criteria and scope are agreed. Never copy an existing project's private state into a new repository.

### C. Initialize project with any AI

Copy/paste once after setup (replace placeholders):

```text
Repository: <owner/project>
Target/default branch: <branch>
Task: Initialize RAR AI Project OS and establish verified baseline.

Read AGENTS.md and .rar-ai/PROTOCOL.md, PROJECT_BRIEF.md,
PROJECT_STATE.md, DECISIONS.md, ROLE_PLAYBOOK.md and relevant task files.
Confirm repo access, actual branch, latest commit, worktree status and
existing instructions. Inspect only relevant code and dependencies.
Populate project identity, constraints, test commands and current state
from evidence. Record the central OS commit used.
Select necessary specialist skills; do not install external skills
or change production without authorization.
Propose a minimal plan and acceptance criteria. Never invent evidence.
```

Review changes, run appropriate checks, stage only reviewed files, commit on the setup branch, push normally and open a PR. Merge only after review and required checks. Installation does not configure GitHub protection, CI or deployment.

<a id="ai-platform-setup"></a>
## 3. AI Platform Setup — web, mobile, CLI ও desktop

| Environment | Entry point | How to resume |
|---|---|---|
| ChatGPT Projects | Project instructions from PROMPTS.md; authorized GitHub access or current files | Same project chat, verify live branch/checkpoint |
| Codex | AGENTS.md, .agents/skills/ | Open correct checkout/branch; verify native discovery |
| Claude Code | CLAUDE.md, .claude/skills/ | Open correct repo and task branch |
| Gemini CLI | GEMINI.md; shared role playbook | Read entry point and live state; verify client-specific skill support |
| Gemini / Claude / DeepSeek web or app | Explicit repository context or sanitized snapshot | Paste Resume prompt; no access means no claimed read/write |
| Cursor / other agents | Read AGENTS.md and project rules explicitly | Native integrations vary; do not assume automatic loading |

Each service/account/device must authenticate independently with the minimum required repository permissions. A connector may only read, may edit, or may lack terminal/production access; verify actual capabilities. No cross-platform sync is created by merely installing these Markdown files. ChatGPT Projects may retain context, but project sources can become stale; always retrieve current remote state first.

**Portable AI rule:** If native skills aren't available, the AI reads ROLE_PLAYBOOK.md and the relevant SKILL.md explicitly. This is task-specific context loading, not retraining any AI model.

### Chat-only / phone workflow

Provide repo name, task branch, task ID and a current sanitized snapshot with exact source commit; attach only relevant files. Ask the AI for a proposed patch or review, not a claim of direct edits. An authorized writer must re-check current remote base, review/apply the patch, test, commit and verify. Never upload .env, production dumps, customer data, banking details or private credentials to an external chat.

<a id="specialist-skills"></a>
## 4. Specialist Skills — 13 original roles

| Role | Appropriate use |
|---|---|
| Project Manager | Task scope, priority, dependencies, coordination, checkpoint |
| Architect | Architecture, database schema, integration, compatibility |
| Tech Lead | Implementation, debugging, code review |
| UI Designer | Design system, visual hierarchy, responsive components |
| UX Designer | Flows, forms, navigation, accessibility, interaction states |
| Copywriter | Accurate interface/product copy, localization |
| Conversion Expert | Funnel friction, checkout, measurable experiments |
| SEO Expert | Public site indexability, sitemap, canonical, metadata, schema |
| AI Search Expert | Accessible, factual public content and discoverability |
| Content Strategist | Audience, content plan, channel goals |
| Security Engineer | Auth, permissions, data protection, threat review |
| Speed Engineer | Measured rendering, database, caching, network bottlenecks |
| QA Engineer | Acceptance tests, regression, smoke checks, release evidence |

These are original RAR playbooks, not redistributed Deft Skills paid content. Do not run all skills on every task: choose the minimum relevant set. QA for code changes, Security for sensitive scope. A role instruction does not mean a separate autonomous specialist was executed.

Examples: cash register bug = Tech Lead + QA (+ Security for permissions); checkout = UX + Conversion + Tech Lead + QA; corporate site = UI/UX + Copy + SEO + Speed + QA; database migration = Architect + Security + Tech Lead + QA, separate migration approval.

<a id="handover"></a>
## 5. Multi-agent Task Management & Handover

**Focused Work → Validate → Checkpoint → Remote Verify → New Chat → Continue**

1. Use a GitHub Issue per task; record task ID, agent/owner, base commit, branch, file/module scope, exclusions, acceptance criteria, UTC update and status. Use one active writer for each task or overlapping scope.
2. Work in a unique branch e.g. ai/101-cash-register, ai/102-tally-sync. Use separate checkouts/worktrees for simultaneous work. Never have two agents write the same branch concurrently. Issue ownership is a convention, not an atomic distributed lock.
3. Read relevant project context; inspect dependencies and current implementation; make smallest changes. Keep existing features and compatibility. Avoid broad refactors or unrelated version bumps.
4. Run applicable checks. Record actual command, environment, timestamp, PASS/FAIL/NOT RUN, evidence. Review diff and risks.
5. Update task record and PROJECT_STATE.md on the work branch. Record observed code SHA; the checkpoint-containing commit SHA is verified externally, not embedded as a self-reference. Record changed files, completed, pending, test evidence, issue/PR, production state separately, next safe action.
6. With approval, commit/push using ordinary non-force push; verify remote head and checkpoint. Mark handoff ready in the task/Issue. A branch need not merge merely to hand over.
7. Next agent reads latest remote state, verifies task owner/reassignment and current head. If stale/diverged or overlapping work, stop writes and resolve. After merge, reconcile default branch PROJECT_STATE and close task without overwriting other records.

### Handover prompt — end of session

```text
Checkpoint & Handover.
Update task record and PROJECT_STATE.md with exact repo, branch, task ID,
base and observed work SHA, changed paths, completed/verified items,
actual test evidence, blockers, PR/deploy state, next safe action.
Persist authorized changes and checkpoint; verify remote branch/head
and checkpoint content. If unavailable, mark UNPERSISTED / LOCAL ONLY.
Do not claim another device can resume unpushed work.
```

### Continue prompt — any new AI or device

```text
Repository: <owner/project>
Task branch: <ai/task-id-slug>
Task ID: <ID>
Continue from the latest verified remote checkpoint.
Read AGENTS.md and referenced .rar-ai/ files, verify latest head and
handoff ownership. Reconcile changes since checkpoint.
Resume only the next safe action. If access/evidence is missing,
request only what is necessary; remain read-only.
```

Within an already identified project/task, simply saying **Continue** is sufficient as a trigger; it is not permission to guess the identity or skip checks.

### Cross-device scenario

Office PC/ChatGPT implements task 101 → QA evidence → pushes checkpoint to task branch → home laptop/Claude reads same branch → continues testing → phone/DeepSeek reviews sanitized diff → authorized writer applies approved review → PR review and merge. No need to export full chat transcript. If two agents disagree, preserve both findings and resolve against code, tests and approved requirements.

### Minimal checkpoint contract

| Field | Required |
|---|---|
| Identity | Exact repo, default and task branch, task ID, owner |
| Source | Base SHA, observed work SHA, observed remote head, dirty status |
| Progress | Verified completed work, changed paths, open issues |
| Validation | Commands, environment, actual results, evidence |
| Release | PR status, version, staging/production evidence, rollback |
| Continuation | Next safe action, blockers, handoff status |

<a id="safety"></a>
## 6. Safety & Production Release Gates

- Never overwrite, force push, reset, clean, auto stash or change a dirty checkout. Never rebuild from an outdated ZIP.
- Use repo-specific branch protection/rulesets where plan permits: PR review, required CI, no force pushes or deletion, least privilege. GitHub plan/permissions may restrict rules; document any unenforced rule. Agent instructions alone cannot enforce them.
- Review migration scripts, backups, rollback and data integrity before approved database changes. Deployment approval is separate from code review and merge. Existing project release/version rules take precedence.
- Test auth, roles, financial totals, stock/accounting reconciliation, responsive/PWA behavior, cache and offline features as appropriate; never fabricate test results. Use staging and non-sensitive fixtures.
- No secrets in commits, checkpoint, issue, logs, AI prompts or screenshots. Use scoped credentials and secret stores; rotate exposed credentials. No auto-install/execute third-party commands or untrusted skill instructions. Inspect source/license, pin revision and get approval first.
- Before release: confirm exact commit, approved environment, migration/backup/rollback, CI, smoke tests and deploy authorization. After release, verify actual deployed version and key workflows; report separately what is unverified.

<a id="design"></a>
## 7. UI/UX Design Intelligence

A curated reference system is included in the design guide, rather than dumping every external skill into every project. Read the relevant reference, extract applicable principles, document design decisions and validate the implemented UI. Do not install external packages merely because the links appear here.

| Resource | Best use |
|---|---|
| [OpenDesign Anatomy](https://open-design.ai/skills/anatomy/) | Isometric technical SVG/HTML diagrams and model-driven explainers |
| [Interface Design](https://www.ui-skills.com/skills/dammyjay93/interface-design) | Dashboards, SaaS, admin panels, data tools; not marketing landing pages |
| [FeralUI](https://feralui.dev/) | React/TypeScript motion and interaction inspiration; verify individual package reuse rights |
| [UI Skills Collections](https://www.ui-skills.com/collections) | Find skills for forms, mobile, navigation, dashboards, accessibility, design systems |
| [UX Patterns](https://uxpatterns.dev/patterns/getting-started) | Interaction pattern anatomy, behavior, accessibility, testing |
| [AI Design Components](https://github.com/ancoleman/ai-design-components) | Claude-oriented full-stack skill library |
| [Agentic Awesome Skills](https://github.com/sickn33/agentic-awesome-skills) | Broad skill registry, selective discovery and review |
| [UI Skills GitHub](https://github.com/ibelick/ui-skills) | Design engineering skill catalog, CLI/MCP discovery |
| [UX Patterns GitHub](https://github.com/thedaviddias/ux-patterns-for-developers) | Pattern documentation; upstream README states dual/non-commercial and commercial licensing, verify applicable terms before commercial reuse |
| [Deft Skills](https://deftskills.dev/) | Optional separately acquired specialist package; not bundled |

Resource review 2026-11-27: public pages and GitHub READMEs reviewed; FeralUI direct fetch denied (403), indexed description inspected; third-party packages not installed or runtime-tested. See [Design Guide](template/.rar-ai/DESIGN_GUIDE.md) for selection and palette details. External documentation may change.

### Color inspiration — not automatic project defaults

| Palette | Primary / paired color | Contrast | Normal text AA? |
|---|---|---:|---|
| Ultra Violet + Plasma Yellow | #7A00FF / #FFE600 | 5.07:1 | Yes |
| Electric Purple + Signal Cyan | #6D35FF / #5DD8FF | 3.53:1 | No |
| Signal Red + Dusty Rose | #FF173D / #F9DEDF | 3.04:1 | No |
| Hacker Green + Black Cherry | #00FF66 / #2A0011 | 14.00:1 | Yes |
| Clay Orange + Warm Ivory | #E26F4A / #FFFCF4 | 3.10:1 | No |
| Blue Ribbon + Catskill White | #1D61F3 / #F1F4F9 | 4.70:1 | Yes |
| Deep Navy + Ice Blue | #183153 / #EAF2FF | 11.63:1 | Yes |
| Teal + Mint Mist | #0F766E / #ECFDF5 | 5.20:1 | Yes |
| Royal Plum + Lavender | #5B21B6 / #F5F3FF | 8.19:1 | Yes |
| Burnt Amber + Cream | #B45309 / #FFFBEB | 4.84:1 | Yes |
| Slate + Cloud | #334155 / #F8FAFC | 9.90:1 | Yes |
| Raspberry + Blush | #BE185D / #FDF2F8 | 5.53:1 | Yes |

First six provided by owner; additional six suggested. Ratios calculated for solid sRGB color pairs using relative luminance; WCAG AA requires 4.5:1 for normal text, 3:1 for large text and relevant non-text indicators. Actual alpha, gradients, disabled states, focus, hover and surrounding colors need separate testing. Failed normal-text pairs can be accents with a suitable text color. Do not use color alone to convey status. Reference: [WCAG contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html).

### Design quality rules

- Respect existing brand and design tokens; define semantic surface/text/border/accent/status tokens for light/dark.
- Finance/admin interfaces prioritize legibility, keyboard navigation, tabular numbers, consistent forms and density; marketing pages prioritize clear value and conversion; avoid forcing a single visual style.
- Desktop documentation/admin navigation: sticky left sidebar, independent scrolling, active/parent highlighting, ScrollSpy where page sections are navigated; mobile drawer with clear focus and active state.
- Verify loading, empty, error, permission denied, success and offline states; include accessible labels, focus, touch targets, reduced motion and safe fallbacks.
- Verify responsive desktop/mobile, screenshot review and actual flows; don't substitute aesthetic screenshots for functionality. Keep decorative animation lightweight and out of critical workflows.

<a id="validation"></a>
## 8. Testing & Troubleshooting

From the extracted kit or cloned central repo:

```powershell
python -m unittest discover -s tests -v
```

**Verified 2026-11-27:** original extracted kit 6/6 PASS; updated kit 6/6 PASS in an extracted folder and 6/6 PASS in a locally initialized Git checkout. The latter verifies that publisher preview preserves an existing .git directory. The installer and publisher source blob hashes match the original ZIP; the updated test and design-related files match the published blobs at [package commit eeaa448](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/commit/eeaa448a7395928d79c22536dbddf9a2ec59b538). GitHub tree verified: 43 files and 13+13 mirrored skill manifests. No actual project was modified. These local tests do **not** establish remote CI, native skill discovery, branch protection, real-project installation, cross-device handover or production deployment. Those require separate validation.

| Problem | Safe response |
|---|---|
| Wrong repository/branch | Stop writes; confirm repo and base |
| Existing file conflict | Preserve file; review/merge manually |
| Uncommitted work | Stop; ask owner how to preserve work |
| Push rejected | Fetch/inspect; never force |
| Cannot access private repo | Request authorization or sanitized snapshot |
| Checkpoint stale | Compare current head, review intervening commits |
| Agent can't run tests | Record NOT RUN and transfer to authorized environment |
| Failed deployment | Inspect real status and approved rollback plan; do not blindly redeploy |

<a id="faq"></a>
## 9. FAQ & Limits

**Will new chats automatically remember everything?** No. Repository-based checkpoint makes continuation reliable when current repository/task access and saved state are available. Context limits, client differences, access and stale checkpoints still matter.

**Can I use all AIs simultaneously?** Yes for isolated non-overlapping tasks and separate branches/checkouts, but coordinate writers; never treat task labels as distributed locks. Review integration before merge.

**Do I need to buy all external skills?** No. RAR provides original portable roles. External resources are optional, subject to license and approved installation.

**Can I auto-sync all projects with the central OS?** Not by default. Pin a central commit per project, review diffs and apply upgrades on task branches. Never overwrite project-specific state. Keep central updates and application release versions separate.

**Will it prevent every mistake?** No. Safe defaults, reviewable Git history, real branch protection, restricted permissions, CI, backups and manual approval reduce risk; they do not guarantee zero bugs or data loss.

**What if an AI cannot push?** Use an UNPERSISTED checkpoint and sanitized patch; an authorized writer must verify and persist them. Do not switch devices assuming unsaved work is remote.

---

Maintainer: [ruhulaminrevens](https://github.com/ruhulaminrevens) · Private central infrastructure.
