# RAR OS — Technical Reference

[← README](../README.md) · [Agent Workflow](AGENT_WORKFLOW.md) · [বাংলা Guide](GUIDE_BN.md) · [CLI](CLI.md) · [Reference](REFERENCE.md)

---

### Engineering workflow

| Goal | Command (after `python rar.py --root PROJECT`) |
|---|---|
| Discover workspace | `discover` |
| New project | `scaffold --profile python --target EMPTY_DIR` |
| Existing project | `adopt --profile python`, review, then `--apply` |
| Optional manifest upgrade | `migrate`, review digest, then `--apply --digest DIGEST` |
| Route / transfer work | `route --task "fix UI" --profile static-web`, `packet --ai claude --task "fix UI" --profile static-web` |
| Test and review | `quality --profile static-web`, `security` ([triage and owner review](REVIEW_EVIDENCE.md)), optional `security-audit` |
| Local packaging / staging | `build-artifact` (`--profile static-web\|python\|node`), `release-plan`, `stage-init`, `stage`, `stage-rollback` |
| Recovery and health | `observe`, `recover`, `command-center` (`--include-portfolio`, `--github-repo`) |
| Opt-in roadmap & lifecycle | `roadmap init/validate/show/views`, `progress`, `github-evidence`, `lifecycle` |
| [System Design review](#system-design) (v3.2) | `framework --domain 3`, `system-design --markdown`, `system-design --focus transactions` |
| [Claude Code setup review](#claude-code-setup) (v3.3) | `claude-code --markdown`, `framework --domain 12` |
| Performance audit & readiness (v3.1) | `performance audit`, `performance status`, `performance benchmark --id ID`, `performance compare --id ID`, `performance report` |
| Design, AI intelligence & skill discovery (v3.1) | `skills --design-tools`, `ai-intelligence status`, `find-skills --task "..."` |
| Windows offline acceptance | `scripts\run_windows_acceptance.cmd` (`scripts/windows_acceptance.ps1`) |

All new write actions require their documented preview and explicit apply; native checks run only trusted reviewed code. No automatic external provider, production deployment or financial replay. Context filtering is heuristic, not DLP. Local claims are not distributed. Unified Command Center embeds a pinned local PulsoIcon subset (`CityPulso/PulsoIcon-Package@b13f966ab491`, ISC + third-party notices in `rar_os/assets/pulsoicon/LICENSE`) with zero-dependency WAAPI motion and reduced-motion support. [Operations guides](v3/README.md) document supported scope and examples.

### Optional external applications (catalog only)

[See the nine optional application references and activation contract](../template/.rar-ai/SKILL_SOURCES.md#optional-external-application-catalog--2026-12-14): Open-Higgsfield, VoiceStudio, OpenSEO, AppFlowy, OpenWhispr, OpenProject, Cal.com (cal.diy), Chatwoot and Cap. These are opt-in references, not installed integrations. Select only for a real task gap, keep Git as the source of truth, and use local or community workflows with no extra cost. OpenSEO and hosted generative models may incur charges; never enable them automatically. Reviewed revision, security and license review, isolated testing and owner authorization are required before activation.

### RAR Design Studio — optional design reference discovery

Use the [Design Studio workflow](../template/.rar-ai/DESIGN_GUIDE.md#9-rar-design-studio--selective-workflow) with the [24-entry reference registry](../template/.rar-ai/SKILL_SOURCES.md#design-studio-reference-registry--2026-12-14). Five requested sources (Frontend Design, UI/UX Pro Max, Stitch Skills, Astryx and Agent Browser) plus ten supplementary references and five additional named frontend capabilities (Awesome DESIGN.md, Web Design Guidelines, Taste Skill, Playwright CLI and Image to Code) are routed through existing roles. Existing Taste and browser guidance is reused; Vercel guidelines shares the Agent Skills upstream pin. The [cross-platform UI design standard](../template/.rar-ai/DESIGN_GUIDE.md#cross-platform-ui-design-standard-unslop-hallmark-astryx-hairline-21stdev) adds Unslop audit, Hallmark identity, Astryx semantic tokens, optional Hairline illustrations and 21st.dev component references to existing UI/UX/QA roles. Apply DS-01–06 to new or materially changed UI; use Flutter/native equivalents instead of importing React code into other stacks. No extra subscription, automatic install or external data transfer is required. Adopt or preview managed sync on a task branch to apply the guidance to an existing project. The CLI is read-only and works offline:

```powershell
python rar.py skills --design-tools
python rar.py --format pretty skills --design-tools --stage qa
```

Keep the current stack and approved visual system; use actual local/browser/native tests. All external references are disabled for execution by default. No source packages or service credentials are bundled; verify component terms, actual free usage, compatibility and isolated acceptance before activation.

### AI Intelligence — optional local review

[AI Intelligence reference and configuration guide](AI_INTELLIGENCE.md) covers OmniRoute, Claude-Mem, Headroom and Task Observer. Use the existing AI Resource Command Center and new offline commands:

```powershell
python rar.py ai-intelligence status
python rar.py ai-intelligence benchmark
python rar.py --root <project> ai-intelligence preflight --input <git-excluded-metadata.json>
```

No external packages, providers or hooks are installed. Public/synthetic pilot data only; fail closed on restricted/unknown classification, unreviewed provider, stale checkpoint or missing controls. All review results are advisory; no external action, token savings or release authorization is implied.

### Motion & Interaction Engineering

[12 reusable motion patterns and QA guidance](../template/.rar-ai/DESIGN_GUIDE.md#10-rar-motion--interaction-engineering--12-patterns): Easing, Spring, Stagger, Fade up, Scale in, Parallax, Scroll triggered, Pinned section, Marquee, View transition, Hover lift and Reduced motion. Project-specific rules select appropriate effects; static fallbacks and MQ-01–05 evidence are required where applicable. No automatic animation injection, new dependencies or changes to existing PulsoIcon runtime.

### Task-aware skill discovery and project documentation

The [Engineering Framework domain 07 documentation map](../template/.rar-ai/ENGINEERING_FRAMEWORK.md#07-readme--technical-documentation) covers all first 15 domains without requiring duplicate files. For specialist capability gaps use [safe Find Skills](../template/.rar-ai/SKILL_SOURCES.md#task-aware-find-skills--safe-extensibility):

```powershell
python rar.py --root <project> find-skills --task "Review responsive UI and accessibility"
python rar.py --root <project> find-skills --profile flutter --task "Test mobile navigation" --gap
```

The offline planner reuses project profile/role routing and proposes curated references plus generic public search queries. An agent may use approved public discovery when a real gap exists; no private task content is sent, no automatic installation, and external execution remains NOT_RUN until separately reviewed. No new dependency or subscription is required.

<a id="system-design"></a>
### System Design review (v3.2.0)

নতুন project বা existing feature-এর data flow, traffic ও failure handling পর্যালোচনার জন্য [Engineering Framework domain 03](../template/.rar-ai/ENGINEERING_FRAMEWORK.md#system-design-review)-এ ২৫টি concept আছে। প্রতিটির সঙ্গে ব্যবহারের কারণ, trade-off ও যাচাইয়ের পদ্ধতি দেওয়া হয়েছে। Agent-কে কাজ দিতে [System Design prompt](../template/.rar-ai/PROMPTS.md#১৪-system-design-review) ব্যবহার করুন।

Central kit folder থেকে চালান। প্রথম command-এ পুরো checklist দেখবেন। পরের দুটিতে নিজের project-এর Git root দিন। অন্তত একটি commit থাকতে হবে।

```powershell
python rar.py framework --domain 3
python rar.py --root "C:/Projects/PROJECT" system-design --markdown
python rar.py --root "C:/Projects/PROJECT" --format json system-design --focus transactions --focus events
```

| ফলাফল | কীভাবে ব্যবহার করবেন |
|---|---|
| **Review first** | Tracked files ও নির্বাচিত `--focus` থেকে পাওয়া ইঙ্গিতের সঙ্গে প্রকৃত চাহিদা মিলিয়ে নিন। |
| **Conditional** | Traffic, data volume বা service boundary বদলালে প্রাসঙ্গিক concept আবার দেখুন। |
| **Decision log** | Markdown report-এ সিদ্ধান্ত, বিকল্প, test result, rollback ও দায়িত্বপ্রাপ্ত ব্যক্তির নাম লিখুন। |

**উদাহরণ** — একই payment request দুবার এলে একটি posting নিশ্চিত করতে SD-18 SQL Transactions ও SD-24 Idempotency Key দেখুন। একই সময়ে দুটি request এবং response হারানোর পর retry দিয়ে test করুন। ভিন্ন service-এ স্বতন্ত্র commit থাকলে SD-20 Saga Pattern বিবেচনা করুন।

**Agent-কে দেওয়ার prompt**

```text
এই feature-এর System Design review করুন। বর্তমান data flow ও source of truth দেখান।
Domain 03 থেকে প্রাসঙ্গিক concept বাছুন। প্রতিটি সিদ্ধান্তের কারণ, ঝুঁকি,
failure test ও rollback লিখুন। মাপা তথ্য ও অনুমান আলাদা রাখুন।
যে পরীক্ষা চালানো হয়নি তার পাশে NOT_RUN লিখুন।
```

See `python rar.py system-design --help` for all focus areas.

The offline Command Center shows both groups using detected traits only. CLI focus flags are temporary. Markdown includes a decision log for recording evidence, alternatives and rollback. No checks run automatically, no infrastructure is installed and release gates stay unchanged. Existing adopters can preview the managed guide and Architect updates with `python rar.py --root <project> sync` before approved apply.

<a id="claude-code-setup"></a>
### Claude Code setup review (v3.3.0)

Project-এ Claude Code ব্যবহার করলে setup ঠিক আছে কিনা দেখুন। এই command শুধু tracked file পড়ে। Claude Code, hook বা MCP server চালায় না, আর credential-এর মান দেখায় না।

```powershell
python rar.py --root "C:/Projects/PROJECT" claude-code --markdown
python rar.py framework --domain 12
```

| ফলাফল | কী করবেন |
|---|---|
| **FAIL** | Setup ভাঙা বা ঝুঁকিপূর্ণ। ঠিক করুন। |
| **REVIEW** | নিজে দেখে সিদ্ধান্ত নিন। বর্তমান setup ঠিকও হতে পারে। |
| **PASS** | File ঠিক আছে। Claude নিয়ম মানছে কিনা, এটা তার প্রমাণ নয়। |

`.rar-ai/claude-settings.example.json` শুধু নমুনা। Owner approve করে `.claude/settings.json`-এ copy না করলে কোনো permission বদলায় না। বিস্তারিত ও reference analysis [এই guide-এ](CLAUDE_CODE.md)।

### Performance Audit & Readiness Engine (v3.1.0)

[RAR Performance Intelligence](PERFORMANCE_ENGINE.md) turns Engineering Framework domain 16 into an evidence-bound assessment: stack detection, applicability of all 31 techniques, static opportunities (paths and line numbers only), an impact/effort/risk roadmap, budgets, before/after regression checks, a Command Center section and release-readiness input.

```powershell
python rar.py --root <project> performance audit
python rar.py --root <project> performance status
python rar.py --root <project> performance benchmark --id api-list            # preview, then --run --digest <digest>
python rar.py --root <project> performance compare --id api-list
python rar.py --root <project> performance report --out docs/PERFORMANCE.md   # preview, then --apply --digest <digest>
```

Static detection is a hint, never proof: a technique is VERIFIED only with current passing test evidence or a current passing benchmark receipt. Benchmarks are opt-in through `.rar-ai/performance.json` ([schema](../schemas/performance.v1.json)) and run trusted project code on a clean `ai/` branch; receipts stay in local Git metadata. Lab timings are not real-user, production or load-test results; database, browser, network and production metrics remain NOT_RUN until separately authorized and measured.

<a id="engineering-framework"></a>
## 🧭 Central Engineering Framework (v2.1.0)

RAR AI Project OS এখন একটি **central, reusable Engineering Framework** সাথে নিয়ে আসে: [`template/.rar-ai/ENGINEERING_FRAMEWORK.md`](../template/.rar-ai/ENGINEERING_FRAMEWORK.md)। এটি প্রতিটি AI-কে একটি পুরো software engineering team-এর মতো কাজ করার একই standard দেয় — ChatGPT, Claude, Gemini, DeepSeek বা Codex যেটাই হোক।

| অংশ | কী আছে |
|---|---|
| §01–03 | Role & mission, ৬টি operating mode (New project, Upgrade, Bug fix, Performance/Security, Release, Continuation), source-of-truth নিয়ম |
| §04 | ২০টি engineering domain: PRD, UI/UX, Architecture, Database, API, AI agent rules, README, Roadmap, Setup, Features, Security, MCP, Integrations, Testing, Debugging, Performance, DevOps, Monitoring, Release, AI context |
| §05–09 | ১০-ধাপের execution workflow, mandatory engineering rules, repository organization, risk-based approval gates, tool management |
| §10–12 | **Definition of Done**, **Standard Completion Report**, handover protocol |
| §13–15 | Adaptive principle (ছোট/মাঝারি/বড় project), final directive, current-task template |

**কীভাবে যুক্ত:**

- **প্রতিটি project-এ install হয়:** `install.py` ও `rar.py adopt` এটি `.rar-ai/ENGINEERING_FRAMEWORK.md`-এ বসায়। এটি একটি *managed* file, তাই central kit-এ update হলে `rar.py sync --preview` / `--apply` দিয়ে সব project-এ নিরাপদে পৌঁছায় — local edit থাকলে sync থামে।
- **সব AI entry point থেকে linked:** `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` ও `PROTOCOL.md` AI-কে বলে task-এর আকার ও ঝুঁকি অনুযায়ী প্রয়োজনীয় অংশটুকু পড়তে।
- **CLI থেকে দেখা যায়:** `python rar.py framework` সব section ও domain দেখায়; `framework --section 10` (Definition of Done) বা `framework --domain 14` (Testing) একটি অংশ print করে — যেকোনো AI chat-এ paste করার জন্য।
- **Prompt-এ যুক্ত:** `rar.py prompt` এখন AI-কে framework-এর Definition of Done মেনে Standard Completion Report দিতে বলে।
- **Doctor check:** `doctor` দেখে project-এ framework আছে কি না; না থাকলে WARN দিয়ে `sync` করতে বলে।

**Precedence:** user-এর সর্বশেষ স্পষ্ট নির্দেশ → project-এর নিজস্ব নিয়ম (AGENTS.md, DECISIONS.md) → `PROTOCOL.md`-এর safety ও authorization → Engineering Framework। Framework নিজে কোনো commit, push, merge, release, deploy বা migration-এর অনুমতি দেয় না, এবং সব document বা process জোর করে তৈরি করতে বলে না — project-এর আকার অনুযায়ী যতটুকু দরকার ততটুকুই।

<a id="architecture"></a>
# Part C — Technical Reference

## C1. Architecture — কেন এই system?

Office PC-তে ChatGPT, বাসায় Claude, laptop-এ Gemini, phone-এ DeepSeek — AI বা device বদলালেও development state যেন হারিয়ে না যায়। প্রত্যেক AI নতুন session-এ actual repository থেকে প্রয়োজনীয় context পড়বে; পুরোনো chat-এর অনুমানের ওপর কাজ করবে না।

```mermaid
flowchart LR
    OWNER["Project owner"] --> OS["Central RAR OS<br/>Rules · templates · skills"]
    OS -. "Reviewed + pinned setup" .-> REPO["Each app's own repo<br/>Code · brief · decisions · state"]
    REPO --> WORK["Task branch<br/>Focused work · QA · Security"]
    WORK --> CHECK["Commit + remote checkpoint<br/>Next AI / device"]
    WORK --> PR["Pull request review"]
    PR --> MERGE["Approved merge"]
    MERGE --> DEPLOY["Separately approved deploy"]
    classDef owner fill:#183153,color:#FFFFFF,stroke:#5DD8FF,stroke-width:2px
    classDef os fill:#2A0011,color:#FFFFFF,stroke:#FF173D,stroke-width:2px
    classDef repo fill:#5B21B6,color:#FFFFFF,stroke:#F5F3FF,stroke-width:2px
    classDef work fill:#0F766E,color:#FFFFFF,stroke:#ECFDF5,stroke-width:2px
    classDef release fill:#334155,color:#FFFFFF,stroke:#CBD5E1,stroke-width:2px
    class OWNER owner
    class OS os
    class REPO repo
    class WORK,CHECK work
    class PR,MERGE,DEPLOY release
```

Central repository-তে reusable template, skills ও reference থাকে। Actual application-এর code, database schema, decisions, tasks, release status এবং checkpoint ওই application-এর নিজের repository-তে থাকবে। Central OS কখনো সব project-এর production database বা secrets-এর storage হবে না।

### File map

| Path | Purpose |
|---|---|
| `rar.py` | Hybrid CLI (v2 Mission Control): adopt, sync, doctor/health, scan, tasks, prompt, validate, report, portfolio |
| `install.py` | Preview-first, create-only installer; overwrite বা auto-push নয় |
| `publish.py` | **শুধু নতুন, এখনো তৈরি হয়নি এমন central repo** publish করার helper; এই existing repo-তে পুনরায় চালাবেন না |
| `VERSION` · `CHANGELOG.md` · `docs/releases/` | Version, change history ও প্রতিটি release-এর notes |
| `docs/HYBRID_PLATFORM.md` | পূর্ণ CLI operating guide |
| `tests/` | Offline test suite; browser, PHP and Bandit lanes run in CI |
| `.github/workflows/validate.yml` | CI: Windows · macOS · Ubuntu × Python 3.11–3.13, CLI smoke test |
| `.github/workflows/release.yml` | Manual validation only. Publication stays disabled in this workflow. Verify the owner-approved version, final CI, ZIP and checksum before a separate release. |
| `template/AGENTS.md` | Universal AI entry point |
| `template/CLAUDE.md`, `template/GEMINI.md` | Platform-specific entry points |
| `template/.rar-ai/PROTOCOL.md` | Working rules and safety boundaries |
| `template/.rar-ai/SKILL_SOURCES.md` | External skill directory map (25 categories → RAR roles + framework domains) and safe adoption checklist |
| `template/.rar-ai/ENGINEERING_FRAMEWORK.md` | Central reusable Engineering Framework: operating modes, 20 domains, workflow, Definition of Done, completion report, handover |
| `template/.rar-ai/USAGE_OPTIMIZATION.md` | Cross-provider efficient execution policy |
| `template/.rar-ai/PROJECT_BRIEF.md` | Project identity, goals, stack, constraints |
| `template/.rar-ai/PROJECT_STATE.md` | Latest verified checkpoint |
| `template/.rar-ai/DECISIONS.md` | Durable approved decisions |
| `template/.rar-ai/TASK_TEMPLATE.md`, `tasks/` | Task scope, owner, evidence, next step |
| `template/.rar-ai/PROMPTS.md` | Initialize, Continue, Handover, chat-only prompts |
| `template/.rar-ai/ROLE_PLAYBOOK.md` | Portable original skill instructions |
| `template/.rar-ai/DESIGN_GUIDE.md` | UI/UX resource selection, palettes, validation |
| `template/.agents/skills/` · `template/.claude/skills/` | 13 Codex-format + 13 mirrored Claude Code skill files |
| `template/.claude/agents/rar-reviewer.md` | Optional read-only Claude Code review subagent |
| `template/.rar-ai/claude-settings.example.json` | Inactive permission reference for `.claude/settings.json`; needs owner review |

`adopt --apply`-এর পর application repo-তে CLI নিজে তৈরি করে: `.rar-ai/project.json` (manifest), `.rar-ai/template-lock.json` (sync hash), `.rar-ai/task-state/*.json` ও `.rar-ai/active-task.json` (task record)। Local validation evidence থাকে `.git/rar-validation.json`-এ — এটি commit হয় না।

Template placeholder কোনো project-এর actual state-এর প্রমাণ নয়। Installation-এর আগে current Git tree দেখুন এবং central revision pin করুন।

Quick links: [Working protocol](../template/.rar-ai/PROTOCOL.md) · [Universal prompts](../template/.rar-ai/PROMPTS.md) · [Design guide](../template/.rar-ai/DESIGN_GUIDE.md) · [Role playbook](../template/.rar-ai/ROLE_PLAYBOOK.md)

<a id="installer"></a>
## C2. Installer — advanced reference

### Prerequisites

- Git, Python 3.11+ (3.11–3.13 tested) for the hybrid CLI, authenticated GitHub access; GitHub CLI optional.
- If the central repo is private, each AI must have authorized access separately; a GitHub URL alone grants no access. If it is public, agents can read it, but write access still needs explicit authorization.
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
## C3. AI Platform Setup — Web, Mobile, CLI ও Desktop

| Environment | Entry point | How to resume |
|---|---|---|
| ChatGPT Projects | Project instructions from PROMPTS.md; authorized GitHub access or current files | Same project chat, verify live branch/checkpoint |
| Codex | AGENTS.md, .agents/skills/ | Open correct checkout/branch; verify native discovery |
| Claude Code | CLAUDE.md (imports AGENTS.md), .claude/skills/, .claude/agents/ | Open correct repo and task branch |
| Gemini CLI | GEMINI.md; shared role playbook | Read entry point and live state; verify client-specific skill support |
| Gemini / Claude / DeepSeek web or app | Explicit repository context or sanitized snapshot | Paste Resume prompt; no access means no claimed read/write |
| Cursor / other agents | Read AGENTS.md and project rules explicitly | Native integrations vary; do not assume automatic loading |

Each service/account/device must authenticate independently with the minimum required repository permissions. A connector may only read, may edit, or may lack terminal/production access; verify actual capabilities. No cross-platform sync is created by merely installing these Markdown files. ChatGPT Projects may retain context, but project sources can become stale; always retrieve current remote state first.

**Portable AI rule:** If native skills aren't available, the AI reads ROLE_PLAYBOOK.md and the relevant SKILL.md explicitly. This is task-specific context loading, not retraining any AI model.

### Chat-only / phone workflow

Provide repo name, task branch, task ID and a current sanitized snapshot with exact source commit; attach only relevant files. Ask the AI for a proposed patch or review, not a claim of direct edits. An authorized writer must re-check current remote base, review/apply the patch, test, commit and verify. Never upload .env, production dumps, customer data, banking details or private credentials to an external chat.

<a id="specialist-skills"></a>
## C4. ১৩টি Specialist Skills — প্রয়োজন অনুযায়ী ব্যবহার করুন

প্রতিটি role একটি নির্দিষ্ট ধরনের কাজের নির্দেশনা। সব task-এ ১৩টি skill একসঙ্গে চালানোর দরকার নেই। AI task বুঝে প্রয়োজনীয় role বেছে নেবে। তালিকা দেখতে `python rar.py skills`, একটির পূর্ণ নির্দেশনা দেখতে `python rar.py skills --name security-engineer`।

<table>
  <tr>
    <td width="50%" valign="top"><strong>🧭 Project Manager</strong><br>Task scope, priority, dependency, coordination ও checkpoint.</td>
    <td width="50%" valign="top"><strong>🏗️ Architect</strong><br>System design, database schema, integration ও compatibility.</td>
  </tr>
  <tr>
    <td valign="top"><strong>🧑‍💻 Tech Lead</strong><br>Implementation, debugging, code review ও minimal changes.</td>
    <td valign="top"><strong>🎨 UI Designer</strong><br>Visual hierarchy, design system, responsive interface.</td>
  </tr>
  <tr>
    <td valign="top"><strong>🧭 UX Designer</strong><br>User journey, form, navigation, accessibility ও interaction.</td>
    <td valign="top"><strong>✍️ Copywriter</strong><br>Accurate UI copy, product content ও localization.</td>
  </tr>
  <tr>
    <td valign="top"><strong>📈 Conversion Expert</strong><br>Checkout, funnel friction ও measurable experiments.</td>
    <td valign="top"><strong>🔎 SEO Expert</strong><br>Sitemap, canonical, metadata, schema ও indexability.</td>
  </tr>
  <tr>
    <td valign="top"><strong>🤖 AI Search Expert</strong><br>Clear, factual content ও AI-search discoverability.</td>
    <td valign="top"><strong>🗓️ Content Strategist</strong><br>Audience, content pillars, calendar ও channel goals.</td>
  </tr>
  <tr>
    <td valign="top"><strong>🛡️ Security Engineer</strong><br>Authentication, permissions, threat review ও data protection.</td>
    <td valign="top"><strong>⚡ Speed Engineer</strong><br>Measured performance, rendering, database ও caching.</td>
  </tr>
  <tr>
    <td valign="top"><strong>🧪 QA Engineer</strong><br>Acceptance criteria, regression, smoke test ও release evidence.</td>
    <td valign="top"><strong>13টি role · 26টি mirrored skill file</strong><br>13 Codex-format + 13 Claude Code skill manifests.</td>
  </tr>
</table>

**কোন কাজে কোন role?**

- Cash Register bug → Tech Lead + QA; permission/security বদলালে Security Engineer-ও।
- eCommerce checkout → UX + Conversion + Tech Lead + QA।
- Corporate website → UI/UX + Copywriter + SEO + Speed + QA।
- Database migration → Architect + Security + Tech Lead + QA; migration approval আলাদা।

### আরও skill দরকার? — External skill sources (v2.2.0)

১৩টি role-এর বাইরে কিছু লাগলে [`SKILL_SOURCES.md`](../template/.rar-ai/SKILL_SOURCES.md) দেখুন। এখানে public directory [SkillsClaude](https://skillsclaude.org/categories)-এর ২৫টি category (Automation, Backend, Web & Frontend, AI & ML, DevOps, Security, Testing, Docs, Finance, Compliance ইত্যাদি, মোট প্রায় ২৭,০০০ skill) কোন RAR role ও Engineering Framework domain-এর সাথে মেলে তা দেওয়া আছে।

```powershell
python rar.py skills --sources
python rar.py skills --sources --category security
```

এই skill-গুলো অন্যদের লেখা, GitHub-এ আলাদা আলাদা license-এ। তাই RAR OS এগুলো **copy, install বা run করে না** — শুধু খুঁজে পাওয়ার map ও একটি ৯-ধাপের safe adoption checklist দেয়: source repo খোলা, পুরো SKILL.md ও script পড়া, license যাচাই, commit SHA pin করা, `ai/` branch-এ application repo-তে যোগ করা, `DECISIONS.md`-এ লেখা, `scan` ও test চালিয়ে PR review।

এই skills হলো portable instructions — এগুলো নিজে থেকে ১৩টি আলাদা autonomous AI agent চালু করে না। Platform native skill discovery না করলে AI-কে relevant SKILL.md বা ROLE_PLAYBOOK.md পড়তে বলতে হবে। 13টি role-এর original instruction RAR-এর নিজস্ব; Deft-এর paid skill content এখানে copy করা হয়নি।

<a id="handover"></a>
## C5. Multi-agent Task Management & Handover

**Focused Work → Validate → Checkpoint → Remote Verify → New Chat → Continue**

~~~~mermaid
flowchart LR
    OWNER["You<br/>Project owner"] --> AGENTS["Parallel isolated tasks<br/>ChatGPT · TASK-101<br/>Claude · TASK-102<br/>Gemini · TASK-103<br/>One branch per task"]
    AGENTS --> PR["PR review<br/>Diff · CI · QA"]
    PR --> MERGE["Approved merge"]
    MERGE --> DEPLOY["Separate deployment approval"]
    classDef owner fill:#183153,color:#FFFFFF,stroke:#5DD8FF,stroke-width:2px
    classDef agents fill:#5B21B6,color:#FFFFFF,stroke:#F5F3FF,stroke-width:2px
    classDef review fill:#0F766E,color:#FFFFFF,stroke:#ECFDF5,stroke-width:2px
    classDef release fill:#334155,color:#FFFFFF,stroke:#CBD5E1,stroke-width:2px
    class OWNER owner
    class AGENTS agents
    class PR,MERGE review
    class DEPLOY release
~~~~

**একাধিক AI ব্যবহার করলে:** প্রত্যেক AI-কে আলাদা task ID ও branch দিন; file/module scope যেন overlap না করে। একই branch-এ একসঙ্গে একাধিক AI দিয়ে write করাবেন না। সব branch-এর পরিবর্তন Pull Request-এ review করে merge করতে হবে। Branch protection GitHub Settings-এ আলাদাভাবে configure ও verify করতে হয়।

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

The CLI builds these prompts with live repository state: `rar.py prompt --mode handover` and `rar.py prompt --mode continue` (any `--ai`, `--lang en|bn`). `rar.py tasks --id <ID>` shows the checkpoint timeline.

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
## C6. Safety & Production Release Gates

- Never overwrite, force push, reset, clean, auto stash or change a dirty checkout. Never rebuild from an outdated ZIP.
- Use repo-specific branch protection/rulesets where plan permits: PR review, required CI, no force pushes or deletion, least privilege. GitHub plan/permissions may restrict rules; document any unenforced rule. Agent instructions alone cannot enforce them.
- Review migration scripts, backups, rollback and data integrity before approved database changes. Deployment approval is separate from code review and merge. Existing project release/version rules take precedence.
- Test auth, roles, financial totals, stock/accounting reconciliation, responsive/PWA behavior, cache and offline features as appropriate; never fabricate test results. Use staging and non-sensitive fixtures.
- No secrets in commits, checkpoint, issue, logs, AI prompts or screenshots. Use scoped credentials and secret stores; rotate exposed credentials. No auto-install/execute third-party commands or untrusted skill instructions. Inspect source/license, pin revision and get approval first.
- Before release: confirm exact commit, approved environment, migration/backup/rollback, CI, smoke tests and deploy authorization. After release, verify actual deployed version and key workflows; report separately what is unverified.

- Use `rar.py scan` before sharing context or opening a PR, and `rar.py health --min-score <N>` as an extra CI gate if you want one. Neither replaces review.

<a id="design"></a>
## C7. UI/UX Design Intelligence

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

Resource review 2026-11-27: public pages and GitHub READMEs reviewed; FeralUI direct fetch denied (403), indexed description inspected; third-party packages not installed or runtime-tested. See [Design Guide](../template/.rar-ai/DESIGN_GUIDE.md) for selection and palette details. External documentation may change.

### Color inspiration — not automatic project defaults

![RAR AI Project OS — 12 UI color palettes](assets/palette-gallery.svg)

প্রথম ৬টি palette আপনার দেওয়া; পরের ৬টি suggested। Image-এ color swatch, HEX code এবং pair contrast একসঙ্গে দেখানো হয়েছে। নিচের table-এ exact contrast তথ্য আছে।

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
- Flowcharts: use Landscape (LR) for process stages, handover and collaboration; use Portrait (TD) for short decision trees or vertical checklists. Keep labels concise, avoid oversized diagrams, and review GitHub desktop/mobile readability; never force every diagram into one direction.

<a id="validation"></a>
## C8. Testing & Troubleshooting

Central kit-এর নিজের test এবং একটি real project-এর diagnostics:

```powershell
python -m unittest discover -s tests -v
python rar.py --root "C:/Projects/PROJECT" doctor
```

**Verified:** 42টি test (v2.2.0) GitHub Actions-এ Windows, macOS ও Ubuntu-তে Python 3.11, 3.12 ও 3.13 দিয়ে pass করেছে ([CI results](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/actions))। এই test real project installation, native skill discovery, branch protection, cross-device handover বা production deployment প্রমাণ করে না — সেগুলো আলাদাভাবে যাচাই করতে হবে।

| সমস্যা | নিরাপদ সমাধান |
|---|---|
| `doctor` manifest-এ FAIL দেখায় | `adopt` preview, তারপর clean `ai/` branch-এ `adopt --apply` |
| `scan` high finding দেখায় | File থেকে সরান, credential rotate করুন, history নিয়ে owner-এর সাথে কথা বলুন |
| Health score কম | Numbered next actions অনুসরণ করুন; `--min-score` না দিলে score শুধু guide |
| `STOP: Use a named ai/ task branch` | `git switch -c ai/<task>-<slug>`; main-এ লেখা হয় না |
| Old Windows console-এ symbol ভাঙা | `--format json` বা Windows Terminal ব্যবহার করুন |
| ভুল repository/branch | লেখা থামান; repo ও base নিশ্চিত করুন |
| Existing file conflict | File রেখে দিন; হাতে review/merge করুন |
| Uncommitted কাজ | থামুন; কাজ কীভাবে রাখবেন owner-কে জিজ্ঞেস করুন |
| Push rejected | Fetch করে দেখুন; কখনো force নয় |
| Private repo-তে access নেই | Authorization বা sanitized snapshot চান |
| Checkpoint পুরোনো | Current head-এর সাথে মিলিয়ে মাঝের commit review করুন |
| AI test চালাতে পারে না | NOT RUN লিখুন; authorized environment-এ চালান |
| Deployment ব্যর্থ | আসল status ও approved rollback plan দেখুন; অন্ধভাবে redeploy নয় |

<a id="faq"></a>
## C9. FAQ & Limits

**Will new chats automatically remember everything?** No. Repository-based checkpoint makes continuation reliable when current repository/task access and saved state are available. Context limits, client differences, access and stale checkpoints still matter.

**Can I use all AIs simultaneously?** Yes for isolated non-overlapping tasks and separate branches/checkouts, but coordinate writers; never treat task labels as distributed locks. Review integration before merge.

**Do I need to buy all external skills?** No. RAR provides original portable roles. External resources are optional, subject to license and approved installation.

**Can I auto-sync all projects with the central OS?** Not by default. Pin a central commit per project, review diffs and apply upgrades on task branches. Never overwrite project-specific state. Keep central updates and application release versions separate.

**Will it prevent every mistake?** No. Safe defaults, reviewable Git history, real branch protection, restricted permissions, CI, backups and manual approval reduce risk; they do not guarantee zero bugs or data loss.

**What if an AI cannot push?** Use an UNPERSISTED checkpoint and sanitized patch; an authorized writer must verify and persist them. Do not switch devices assuming unsaved work is remote.


**Does the CLI need internet, an API key or `pip install`?** No. It uses only the Python standard library and Git, and works offline. GitHub access is needed only for your own push/pull.

**Is the health score a release approval?** No. It is a local guide that points to the next fix. Remote CI, review, backup, rollback and scoped approval are still required.

**Can `scan` find every secret?** No. It is pattern-based, reads tracked files under 1 MB and does not inspect Git history. Treat a clean scan as "nothing obvious", not "safe".

## Multi-AI resource intelligence (v3.0)

v3.0 adds manual quota observations, role/category
model preferences, shared-pool-aware recommendations, conservative context
budgets, read-only review/high-resource suggestions, roadmap readiness and local
usage receipts. It requires no API key or paid service. Existing v2.4.0
functionality is unchanged.

See [Multi-AI resource guide](v3/MULTI_AI_RESOURCE_ENGINE.md) and
[focused acceptance evidence and limitations](v3/MULTI_AI_DRAFT_ACCEPTANCE.md).
Provider execution is never automatic; recommendations are advisory.

<a id="versions"></a>
## C10. Version history

| Version | Date | Highlights |
|---|---|---|
| [v3.3.0 — Review Evidence & Agent Setup](releases/v3.3.0.md) | 2026-12-23 | Claude Code setup review and rule-loading fix, security triage and owner review evidence, Python/Node starter staging, UI design standard, Command Center motion |
| [v3.2.0 — System Design Review](releases/v3.2.0.md) | 2026-12-20 | 25 architecture concepts, CLI, decision log, Command Center, Architect routing and pilot fixes |
| [v3.1.0 — Intelligent Engineering Studio](releases/v3.1.0.md) | 2026-12-14 | Performance Audit & Readiness Engine, RAR Design Studio registry, AI Intelligence review, 12 motion patterns, task-aware Find Skills, documentation coverage map |
| [v3.0.0](releases/v3.0.0.md) | 2026-12-09 | Engineering Command Center, roadmap DAG, Multi-AI resources, Design Craft, MIT license |
| [v2.4.0](releases/v2.4.0.md) | 2026-12-04 | Design taste, interaction rules, optional Playwright capture and QA integration |
| [v2.3.0](releases/v2.3.0.md) | 2026-12-03 | 31-technique performance playbook, standalone master prompt, Speed Engineer skills and regression coverage |
| [v2.2.0](releases/v2.2.0.md) | 2026-12-01 | External skill sources: curated map of the SkillsClaude directory, `skills --sources`, safe adoption checklist |
| [v2.1.0](releases/v2.1.0.md) | 2026-12-01 | Central Engineering Framework installed in every project, `framework` command, doctor check, prompt rule |
| [v2.0.1](releases/v2.0.1.md) | 2026-11-30 | README reorganized into Quick Start + Part A/B/C, full CLI reference, v2 steps in the Bangla guide |
| [v2.0.0 — Mission Control](releases/v2.0.0.md) | 2026-11-30 | Health score, secret scan, task timeline, AI prompts, skill catalog, HTML report, redesigned Command Center, terminal UI, macOS + Python 3.13 CI, release zip + checksum |
| [v1.0.0 — Hybrid Engineering Platform](releases/v1.0.0.md) | 2026-11-28 | First formal version: adopt, sync, task contracts, context, checkpoint, validation evidence, release preview, portfolio, CI and release workflow |

The release workflow stays held; changing `VERSION` on `main` does not publish a release. Each publication needs an explicit owner action recorded in the release gate. See [release gate](v3/RELEASE_GATE.json) and [CHANGELOG.md](../CHANGELOG.md).
