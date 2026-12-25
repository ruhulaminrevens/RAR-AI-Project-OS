<div align="center">

  <h1>RAR AI Project OS</h1>
  <p><strong>একই Project · যেকোনো AI · যেকোনো Device</strong></p>
  <p>
    <img alt="Version 3.3.0" src="https://img.shields.io/badge/version-3.3.0-5eead4?style=flat-square">
    <img alt="Python 3.11 to 3.13" src="https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-818cf8?style=flat-square">
    <img alt="Zero dependencies" src="https://img.shields.io/badge/dependencies-0-34d399?style=flat-square">
    <img alt="Windows, macOS, Linux" src="https://img.shields.io/badge/OS-Windows%20%7C%20macOS%20%7C%20Linux-334155?style=flat-square">
    <img alt="Validation workflow" src="https://github.com/ruhulaminrevens/RAR-AI-Project-OS/actions/workflows/validate.yml/badge.svg">
  </p>
  <p><strong>v3.3.0 — Review Evidence &amp; Agent Setup</strong> · <a href="https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases/latest">Latest release</a> · <a href="CHANGELOG.md">Changelog</a></p>
  <p>আপনার software project ChatGPT, Claude, Gemini, DeepSeek, Codex বা অন্য AI দিয়ে — Office PC, Home PC, Laptop ও Phone থেকে — নিরাপদে শুরু, continue এবং handover করার সহজ system। সাথে আছে একটি dependency-free CLI, যা project-এর health দেখায়, secret খোঁজে, task-এর history রাখে এবং যেকোনো AI-এর জন্য ready prompt বানায়।</p>
  <p>
    <a href="#agent-workflow">🤖 Agent Workflow & Prompts</a> ·
    <a href="#system-design">System Design · 25 concepts</a> ·
    <a href="#claude-code-setup">Claude Code setup</a> ·
    <a href="#quick-start">⚡ Quick Start</a> ·
    <a href="#সহজ-ব্যবহার-নির্দেশিকা">🚀 বাংলা Start Guide</a> ·
    <a href="#cli">🖥️ CLI Commands</a> ·
    <a href="#engineering-framework">🧭 Engineering Framework</a> ·
    <a href="template/.rar-ai/PROMPTS.md">📋 Prompts</a> ·
    <a href="template/.rar-ai/PROTOCOL.md">🛡️ Safety Protocol</a> ·
    <a href="template/.rar-ai/DESIGN_GUIDE.md">🎨 UI/UX Guide</a>
  </p>
</div>

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🧩 Existing Project</h3>
      <p>আগে থেকেই GitHub-এ website, app বা software আছে? একবার নিরাপদে RAR OS setup করুন।</p>
      <a href="#সহজ-২">Existing Project guide →</a>
    </td>
    <td width="50%" valign="top">
      <h3>✨ New Project</h3>
      <p>একেবারে নতুন project? Idea থেকে repository, project brief ও প্রথম task শুরু করুন।</p>
      <a href="#সহজ-৩">New Project guide →</a>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔄 Office PC ↔ Home PC</h3>
      <p>এক PC-তে কাজ save করে অন্য PC-তে একই branch থেকে continue করুন।</p>
      <a href="#সহজ-৪">Cross-device guide →</a>
    </td>
    <td width="50%" valign="top">
      <h3>📱 Phone / New AI / New Chat</h3>
      <p>ফোনে review করুন, নতুন chat বা অন্য AI-কে verified checkpoint থেকে কাজ দিন।</p>
      <a href="#সহজ-৫">Phone guide</a> · <a href="#সহজ-৬">AI handover guide →</a>
    </td>
  </tr>
</table>

## 📑 সূচিপত্র

| অংশ | কী পাবেন | কার জন্য |
|---|---|---|
| [🤖 Agent Workflow & Prompts](#agent-workflow) | দুই repository, one-time setup, adopt/sync, daily task prompts | Owner ও coding agent |
| [⚡ Quick Start](#quick-start) | ৫ মিনিটে install, version check ও প্রথম `doctor` | সবাই |
| [✨ v2.0.0-তে নতুন কী](#whats-new) | Mission Control feature-এর সারাংশ | সবাই |
| [🧭 Engineering Framework](#engineering-framework) | সব project-এর জন্য একটি central engineering standard (v2.1.0) | সবাই ও AI agent |
| **Part A — [সহজ বাংলা নির্দেশিকা](#সহজ-ব্যবহার-নির্দেশিকা)** | | Coding expert না হলেও |
| &nbsp;&nbsp;[১. মূল ধারণা](#সহজ-১) · [২. Existing Project](#সহজ-২) · [৩. New Project](#সহজ-৩) | Setup | |
| &nbsp;&nbsp;[৪. Office ↔ Home PC](#সহজ-৪) · [৫. Phone](#সহজ-৫) · [৬. New Chat / New AI](#সহজ-৬) · [৭. Safety Rules](#সহজ-৭) | দৈনন্দিন কাজ ও handover | |
| **Part B — [CLI Reference](#cli)** | সব command, output style, health score, usage optimization | Daily user, power user |
| **Part C — [Technical Reference](#architecture)** | Architecture, file map, installer, AI platforms, skills, multi-agent, safety gates, design, testing, FAQ | Developer ও AI agent |

> [!IMPORTANT]
> **সবচেয়ে জরুরি নিয়ম:** Chat history নয় — প্রতিটি application-এর নিজের GitHub repository-তে থাকা সর্বশেষ verified branch, commit, task record ও checkpoint হলো আসল project record। কাজ অন্য device বা AI-তে নেওয়ার আগে Commit + Push + Remote Verify করতে হবে।

**v3.3.0-এ নতুন কী**

- **Claude Code-এ shared rules এখন সব সময় load হয়।** আগের template-এ `CLAUDE.md` শুধু `AGENTS.md` পড়তে বলত, তাই file-টা নিজে থেকে load হতো না। এখন সরাসরি import করে। বিদ্যমান project-এ `sync` চালালে এই fix পাবেন।
- **[Claude Code setup review](#claude-code-setup):** `claude-code` command project-এর instructions, skills, agents, permissions, hooks ও MCP setup-এর ১১টি বিষয় দেখে। কিছু বদলায় না।
- **১৩টি role skill** এখন বলে দেয় কোন কাজে কোনটা ব্যবহার করতে হবে।
- **Security triage ও owner review** এখন repository-তে committed record হিসেবে থাকে, আর roadmap gate-এ প্রমাণ হিসেবে ধরা হয়। [Guide](docs/REVIEW_EVIDENCE.md)
- **Python ও Node starter** artifact বানিয়ে local stage-এ তোলা এবং rollback করা যায়।
- **UI design standard (DS-01–06)** ও Command Center-এর smooth motion যোগ হয়েছে। Reduced motion setting মানা হয়।

[Release notes](docs/releases/v3.3.0.md) · [Published releases](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases) · [Upgrade guide](docs/v3/MIGRATION_GUIDE.md) · [Release conditions](docs/v3/RELEASE_GATE.json)

### Engineering workflow

| Goal | Command (after `python rar.py --root PROJECT`) |
|---|---|
| Discover workspace | `discover` |
| New project | `scaffold --profile python --target EMPTY_DIR` |
| Existing project | `adopt --profile python`, review, then `--apply` |
| Optional manifest upgrade | `migrate`, review digest, then `--apply --digest DIGEST` |
| Route / transfer work | `route --task "fix UI" --profile static-web`, `packet --ai claude --task "fix UI" --profile static-web` |
| Test and review | `quality --profile static-web`, `security` ([triage and owner review](docs/REVIEW_EVIDENCE.md)), optional `security-audit` |
| Local packaging / staging | `build-artifact` (`--profile static-web\|python\|node`), `release-plan`, `stage-init`, `stage`, `stage-rollback` |
| Recovery and health | `observe`, `recover`, `command-center` (`--include-portfolio`, `--github-repo`) |
| Opt-in roadmap & lifecycle | `roadmap init/validate/show/views`, `progress`, `github-evidence`, `lifecycle` |
| [System Design review](#system-design) (v3.2) | `framework --domain 3`, `system-design --markdown`, `system-design --focus transactions` |
| [Claude Code setup review](#claude-code-setup) (v3.3) | `claude-code --markdown`, `framework --domain 12` |
| Performance audit & readiness (v3.1) | `performance audit`, `performance status`, `performance benchmark --id ID`, `performance compare --id ID`, `performance report` |
| Design, AI intelligence & skill discovery (v3.1) | `skills --design-tools`, `ai-intelligence status`, `find-skills --task "..."` |
| Windows offline acceptance | `scripts\run_windows_acceptance.cmd` (`scripts/windows_acceptance.ps1`) |

All new write actions require their documented preview and explicit apply; native checks run only trusted reviewed code. No automatic external provider, production deployment or financial replay. Context filtering is heuristic, not DLP. Local claims are not distributed. Unified Command Center embeds a pinned local PulsoIcon subset (`CityPulso/PulsoIcon-Package@b13f966ab491`, ISC + third-party notices in `rar_os/assets/pulsoicon/LICENSE`) with zero-dependency WAAPI motion and reduced-motion support. [Operations guides](docs/v3/README.md) document supported scope and examples.


<a id="agent-workflow"></a>
## Agent Workflow — Existing & Future Projects

**একবার setup করুন, তারপর সাধারণ ভাষায় কাজ দিন।** এই guide Google Antigravity, Gemini, Claude, Codex, ChatGPT এবং repository access-সহ অন্যান্য coding agent-এর জন্য। Central framework ও actual application repository আলাদা থাকবে।

| Repository | দায়িত্ব | কখন নির্দেশ দেবেন |
|---|---|---|
| [RAR AI PROJECT OS](https://github.com/ruhulaminrevens/RAR-AI-Project-OS) | Central skills, protocols, templates, CLI, engineering standards | প্রথমবার distribution policy; পরে framework upgrade হলে |
| Working Project repository | Actual implementation, bugs, tests, roadmap, project state ও release | প্রথমবার adoption; পরে প্রতিটি নির্দিষ্ট development task |
| Previously adopted project | Reviewed managed template synchronization | Compatible approved framework update হলে |

~~~~mermaid
flowchart TD
    A["Central RAR OS<br/>Approved revision"] --> B["Coding agent<br/>Read + verify + preview"]
    B --> C{"Already adopted?"}
    C -->|Yes| D["Review managed sync"]
    C -->|No| E["Review adoption"]
    D --> F["Working project task branch"]
    E --> F
    F --> G["Implement + test + review"]
    G --> H["Checkpoint + authorized PR"]
~~~~

### 1. Stable vs. development candidate

For stable installations, check [Latest release](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases/latest) and use its published tag. A checkout of `main` can include changes awaiting publication.

| Baseline | Status | Usage |
|---|---|---|
| [v3.3.0](docs/releases/v3.3.0.md) | Review Evidence & Agent Setup | Use after the tag appears in Releases. |
| [v3.2.0](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases/tag/v3.2.0) | System Design Review | Rollback target for v3.3.0 |
| [v3.1.0](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases/tag/v3.1.0) | Intelligent Engineering Studio | Older stable |
| [v3.0.0](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases/tag/v3.0.0) | Previous stable | Rollback target; see [migration guide](docs/v3/MIGRATION_GUIDE.md) |
| [v2.4.0](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases/tag/v2.4.0) | Older stable | Rollback target for v2 manifests |

v2.4.0 included the central framework, 13 original specialist roles, 20 engineering domains, task/context continuity, design guidance and optional local Playwright capture. v3.0.0 adds roadmap DAG, unified engineering command center, pinned PulsoIcon WAAPI subset, manual Multi-AI resource recommendations, CRAFT-01–07 guidance adapted from Taste Skill / Anti-Slop / Unslop, and an optional pinned Impeccable detector adapter. Optional tools are never installed or executed automatically by sync; the Impeccable binary runs only with explicit `--run` after checksum verification. v3.1.0 adds the evidence-bound Performance Audit & Readiness Engine, the RAR Design Studio reference registry, offline AI Intelligence review adapters, 12 motion patterns and task-aware Find Skills; all external references stay CATALOG_ONLY / NOT_RUN.

Read [Final acceptance](docs/v3/T360_FINAL_ACCEPTANCE.md), [Capability matrix](docs/v3/SUPPORTED_CAPABILITIES.md), [Migration guide](docs/v3/MIGRATION_GUIDE.md) and [Issue #19](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/issues/19) for release evidence and limitations.

### 2. Central RAR OS agent — one-time distribution prompt

RAR OS-এর নিজের agent conversation-এ নিচের prompt দিন। প্রতিবার application task-এর জন্য central repository পরিবর্তন করতে হবে না।

~~~~text
# RAR AI PROJECT OS — Central Framework Distribution

Maintain RAR AI PROJECT OS as the authoritative reusable engineering framework for all my existing and future software projects.

Keep approved framework updates safely distributable through adopt and sync. Maintain stable/candidate compatibility, exact revision information, migration guidance, original specialist roles, engineering standards, security, QA, performance, project continuity and handover.

Maintain relevant roadmap, command center, Multi-AI resource, Taste Skill, Anti-Slop, Unslop, PulsoIcon, Playwright and Impeccable capabilities according to their actual release and acceptance status.

Preserve project-specific instructions and local edits. Do not automatically propagate unverified candidate features into production projects. Do not install unreviewed external scripts, binaries or hooks.

Zero additional cost. No unauthorized main merge, production deployment, permission expansion or release gate bypass.

Use GitHub as the authoritative checkpoint. Record verified changes, tests, blockers, compatibility and next safe action. Do not claim unreleased features are stable.
~~~~

### 3. Working project agent — universal adoption and implementation prompt

প্রতিটি existing project-এর নিজের agent conversation-এ একবার দিন। শুধু WORKING PROJECT REPOSITORY-তে নিজের GitHub URL বসান। Example: `https://github.com/YOUR-USER/your-project`.

~~~~text
# RAR AI PROJECT OS — Existing Project Adoption & Engineering Execution

CENTRAL FRAMEWORK: https://github.com/ruhulaminrevens/RAR-AI-Project-OS
WORKING PROJECT REPOSITORY: [INSERT WORKING PROJECT GITHUB URL]

Act as my Principal Software Engineer. Continue the existing project; do not rebuild it.

1. Verify baseline
Inspect the actual repository, branch, HEAD, pending PRs, architecture and working state. Read AGENTS.md, GEMINI.md, CLAUDE.md and relevant .rar-ai instructions. Check whether RAR OS has already been adopted.

2. Adopt or synchronize
Obtain authorized read access to the central framework. Verify and pin the latest approved compatible stable revision. Use stable by default; never treat a draft PR as a published release. If already adopted, preview managed sync; otherwise preview adoption using the correct profile/risk. Apply only on a clean isolated task branch after reviewing conflicts and authorization. Preserve existing instructions, project.json, tasks, decisions, checkpoints, business rules and configurations. Do not overwrite local edits. Candidate pilots require explicit approval, a pinned commit, isolated fixtures and separate acceptance.

3. Select relevant engineering capabilities
Apply the existing RAR roles and Engineering Framework selectively: architecture, debugging, UI/UX, design craft (Taste Skill, Anti-Slop, Unslop, Impeccable), PulsoIcon, Playwright, performance, security, accessibility, regression, roadmap, AI resource guidance and handover where the selected revision actually supports them. Do not force web tools into backend, Excel or native-only work. Do not automatically install optional tools or external hooks. Record unavailable capabilities as NOT_RUN or NOT_APPLICABLE.

4. Implement and validate
Prioritize actual defects and requested features. Preserve working behavior, architecture, brand, business integrity and compatibility. Make the smallest safe change; run relevant trusted tests, review actual results, check functional and visual regression. Use synthetic isolated data for testing. Do not fabricate PASS, production readiness or agent execution.

5. Optimize resources and security
Use focused reads, checkpoints, relevant roles and appropriate model effort. Do not repeat completed work without regression risk. Zero additional cost; no unauthorized production writes, database migrations, deployment, secret disclosure, permission expansion, destructive operations, unreviewed direct main changes or unnecessary version bump. Preserve all mandatory gates.

6. Complete and hand over
Record exact framework revision, working repo/branch/HEAD, task ID, changed files, test evidence, limitations, blockers, PR status and next safe action. Persist only authorized commits/pushes and verify remote state. Continue autonomously within scope; stop writes for real blockers or required approval.

Start by verifying the current baseline and existing RAR OS adoption. Carry out authorized implementation, not a planning-only response.
~~~~

### 4. Safe adopt / sync — agent execution reference

Central kit ও working project আলাদা folder-এ রাখুন। GitHub Releases-এ v3.3.0 প্রকাশিত হলে নিচের উদাহরণ ব্যবহার করুন। তার আগে সর্বশেষ প্রকাশিত tag বেছে নিন। Working repo-তে সঠিক task branch ও অনুমোদিত scope যাচাই করুন। Uncommitted কাজ থাকলে থামুন।

~~~~powershell
# From a clean central kit checkout, select the approved revision.
git fetch origin --tags
git switch --detach v3.3.0
git rev-parse HEAD
python rar.py --version

# Inspect the working project.
python rar.py --root "C:/Projects/PROJECT" doctor

# First adoption only: preview, then approved apply.
# Replace static-web with the actual project profile.
python rar.py --root "C:/Projects/PROJECT" adopt --profile static-web
python rar.py --root "C:/Projects/PROJECT" adopt --profile static-web --apply

# OR existing adopted project: preview, then approved apply.
python rar.py --root "C:/Projects/PROJECT" sync --preview
python rar.py --root "C:/Projects/PROJECT" sync --apply

# Review changes and preview relevant trusted checks before running.
python rar.py --root "C:/Projects/PROJECT" validate
python rar.py --root "C:/Projects/PROJECT" validate --run
python rar.py --root "C:/Projects/PROJECT" scan
~~~~

Use `--risk high` or `--risk critical` for first adoption when project risk requires it. Preserve the existing project risk on sync. Inspect the actual CLI help for the pinned revision; do not run all alternatives. On conflict or unsafe path, stop writes and review. For manual setup details see [Existing Project guide](#সহজ-২). A managed sync is not application code modernization; the working agent must perform and validate that separately.

### 5. Daily task prompt — after adoption

~~~~text
Follow the adopted RAR AI PROJECT OS framework.
Continue from the latest verified project baseline.

Task:
[WRITE MY CURRENT REQUIREMENT HERE]

Apply relevant engineering and design skills. Preserve existing features and business rules. Implement the smallest safe change, run actual relevant tests and update the GitHub project checkpoint. Record exact revisions, evidence and remaining blockers.

Zero additional cost. No unauthorized deployment or release.
~~~~

পরবর্তী chat বা device-এ শুধু **Continue** বললেই চলবে যদি repo, task ও verified checkpoint ইতিমধ্যে identified থাকে। নতুন context-এ [Handover / Continue prompts](#সহজ-৬) ব্যবহার করুন।

### 6. কোন কাজের জন্য কোন capability?

| আপনার নির্দেশ | Applicable role / workflow |
|---|---|
| System Design review ও scaling plan | Architect, domain 03, [২৫টি concept ও CLI](#system-design) |
| UI professional ও modern করুন | UI/UX Designer; approved design references; CRAFT and Impeccable guidance when available |
| Animated icons ও smooth transitions | Project-specific motion; candidate PulsoIcon; reduced motion and interaction tests |
| App slow / 50–60 concurrent users | Speed Engineer, measured baseline, isolated load testing; no unsupported capacity claim |
| Bug fix বা feature implementation | Tech Lead, Architect as needed, QA Engineer, targeted regression |
| Security / finance / database | Security Engineer, scoped permissions, reconciliation, backups, reviewed migration/rollback |
| Mobile UI ও responsive fixes | UI/UX, native tests or optional Playwright where appropriate |
| Project status / release readiness | Health, tasks, report; candidate roadmap/command center where available |
| AI quota / context optimization | Usage protocol; candidate manual resource recommendations, not provider telemetry |
| New chat / new AI | Checkpoint, context packet and handover on the approved revision |

For Impeccable (draft PR #30), use [Design Guide section 8](template/.rar-ai/DESIGN_GUIDE.md) and the optional managed [detector adapter](template/.rar-ai/impeccable_qa.py) only after pin, executable review and authorization. No native engine or automatic hook is bundled. Missing binary or unexecuted test is not PASS. Use Playwright separately for actual rendering and behavior.

### 7. Recommended agent workspace organization

| Workspace / agent | Repository responsibility |
|---|---|
| RAR AI PROJECT OS | Central framework maintenance |
| Finance app (example) | Finance, Supabase, Tally and PWA |
| E-commerce platform (example) | Separate Shop, Seller and CMS repositories as applicable |
| WooCommerce store (example) | Storefront and plugins |
| PHP website (example) | PHP website |
| Desktop/Android app (example) | Desktop and Android projects |

Each working agent needs authorized access to its own application repo and read access to the pinned framework if synchronization is needed. Use least privilege; if the provider cannot enforce per-repository read/write separation, keep central writes out of the working task. Do not grant all-repository access merely for adoption. The central kit is not a live multi-agent dispatch service. No automatic propagation, production deploy, quota changes or external tool execution.

**Owner's normal workflow:** select the working project → paste the adoption prompt once → give normal development tasks → validate and checkpoint → authorize merge/deployment separately. Keep the central framework revision distinct from the application version.

---

### Optional external applications (catalog only)

[See the nine optional application references and activation contract](template/.rar-ai/SKILL_SOURCES.md#optional-external-application-catalog--2026-12-14): Open-Higgsfield, VoiceStudio, OpenSEO, AppFlowy, OpenWhispr, OpenProject, Cal.com (cal.diy), Chatwoot and Cap. These are opt-in references, not installed integrations. Select only for a real task gap, keep Git as the source of truth, and use local or community workflows with no extra cost. OpenSEO and hosted generative models may incur charges; never enable them automatically. Reviewed revision, security and license review, isolated testing and owner authorization are required before activation.

### RAR Design Studio — optional design reference discovery

Use the [Design Studio workflow](template/.rar-ai/DESIGN_GUIDE.md#9-rar-design-studio--selective-workflow) with the [24-entry reference registry](template/.rar-ai/SKILL_SOURCES.md#design-studio-reference-registry--2026-12-14). Five requested sources (Frontend Design, UI/UX Pro Max, Stitch Skills, Astryx and Agent Browser) plus ten supplementary references and five additional named frontend capabilities (Awesome DESIGN.md, Web Design Guidelines, Taste Skill, Playwright CLI and Image to Code) are routed through existing roles. Existing Taste and browser guidance is reused; Vercel guidelines shares the Agent Skills upstream pin. The [cross-platform UI design standard](template/.rar-ai/DESIGN_GUIDE.md#cross-platform-ui-design-standard-unslop-hallmark-astryx-hairline-21stdev) adds Unslop audit, Hallmark identity, Astryx semantic tokens, optional Hairline illustrations and 21st.dev component references to existing UI/UX/QA roles. Apply DS-01–06 to new or materially changed UI; use Flutter/native equivalents instead of importing React code into other stacks. No extra subscription, automatic install or external data transfer is required. Adopt or preview managed sync on a task branch to apply the guidance to an existing project. The CLI is read-only and works offline:

```powershell
python rar.py skills --design-tools
python rar.py --format pretty skills --design-tools --stage qa
```

Keep the current stack and approved visual system; use actual local/browser/native tests. All external references are disabled for execution by default. No source packages or service credentials are bundled; verify component terms, actual free usage, compatibility and isolated acceptance before activation.

### AI Intelligence — optional local review

[AI Intelligence reference and configuration guide](docs/AI_INTELLIGENCE.md) covers OmniRoute, Claude-Mem, Headroom and Task Observer. Use the existing AI Resource Command Center and new offline commands:

```powershell
python rar.py ai-intelligence status
python rar.py ai-intelligence benchmark
python rar.py --root <project> ai-intelligence preflight --input <git-excluded-metadata.json>
```

No external packages, providers or hooks are installed. Public/synthetic pilot data only; fail closed on restricted/unknown classification, unreviewed provider, stale checkpoint or missing controls. All review results are advisory; no external action, token savings or release authorization is implied.

### Motion & Interaction Engineering

[12 reusable motion patterns and QA guidance](template/.rar-ai/DESIGN_GUIDE.md#10-rar-motion--interaction-engineering--12-patterns): Easing, Spring, Stagger, Fade up, Scale in, Parallax, Scroll triggered, Pinned section, Marquee, View transition, Hover lift and Reduced motion. Project-specific rules select appropriate effects; static fallbacks and MQ-01–05 evidence are required where applicable. No automatic animation injection, new dependencies or changes to existing PulsoIcon runtime.

### Task-aware skill discovery and project documentation

The [Engineering Framework domain 07 documentation map](template/.rar-ai/ENGINEERING_FRAMEWORK.md#07-readme--technical-documentation) covers all first 15 domains without requiring duplicate files. For specialist capability gaps use [safe Find Skills](template/.rar-ai/SKILL_SOURCES.md#task-aware-find-skills--safe-extensibility):

```powershell
python rar.py --root <project> find-skills --task "Review responsive UI and accessibility"
python rar.py --root <project> find-skills --profile flutter --task "Test mobile navigation" --gap
```

The offline planner reuses project profile/role routing and proposes curated references plus generic public search queries. An agent may use approved public discovery when a real gap exists; no private task content is sent, no automatic installation, and external execution remains NOT_RUN until separately reviewed. No new dependency or subscription is required.

<a id="system-design"></a>
### System Design review (v3.2.0)

নতুন project বা existing feature-এর data flow, traffic ও failure handling পর্যালোচনার জন্য [Engineering Framework domain 03](template/.rar-ai/ENGINEERING_FRAMEWORK.md#system-design-review)-এ ২৫টি concept আছে। প্রতিটির সঙ্গে ব্যবহারের কারণ, trade-off ও যাচাইয়ের পদ্ধতি দেওয়া হয়েছে। Agent-কে কাজ দিতে [System Design prompt](template/.rar-ai/PROMPTS.md#১৪-system-design-review) ব্যবহার করুন।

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

`.rar-ai/claude-settings.example.json` শুধু নমুনা। Owner approve করে `.claude/settings.json`-এ copy না করলে কোনো permission বদলায় না। বিস্তারিত ও reference analysis [এই guide-এ](docs/CLAUDE_CODE.md)।

### Performance Audit & Readiness Engine (v3.1.0)

[RAR Performance Intelligence](docs/PERFORMANCE_ENGINE.md) turns Engineering Framework domain 16 into an evidence-bound assessment: stack detection, applicability of all 31 techniques, static opportunities (paths and line numbers only), an impact/effort/risk roadmap, budgets, before/after regression checks, a Command Center section and release-readiness input.

```powershell
python rar.py --root <project> performance audit
python rar.py --root <project> performance status
python rar.py --root <project> performance benchmark --id api-list            # preview, then --run --digest <digest>
python rar.py --root <project> performance compare --id api-list
python rar.py --root <project> performance report --out docs/PERFORMANCE.md   # preview, then --apply --digest <digest>
```

Static detection is a hint, never proof: a technique is VERIFIED only with current passing test evidence or a current passing benchmark receipt. Benchmarks are opt-in through `.rar-ai/performance.json` ([schema](schemas/performance.v1.json)) and run trusted project code on a clean `ai/` branch; receipts stay in local Git metadata. Lab timings are not real-user, production or load-test results; database, browser, network and production metrics remain NOT_RUN until separately authorized and measured.

<a id="quick-start"></a>
## ⚡ Quick Start

**প্রয়োজন:** Git এবং Python 3.11 বা নতুন। কোনো `pip install`, server, API key বা subscription লাগে না।

**১. Central kit একবার PC-তে আনুন** (আগে থেকে থাকলে শুধু update করুন):

```powershell
git clone https://github.com/ruhulaminrevens/RAR-AI-Project-OS.git C:/AI/RAR-AI-Project-OS
cd C:/AI/RAR-AI-Project-OS
git fetch origin --tags
git switch --detach v3.3.0     # after publication, on a clean checkout
python rar.py --version        # RAR AI Project OS 3.3.0
```

**UI Engineering (v2.4.0):** Design taste, interaction/page grammar and optional Playwright local visual evidence are integrated into the existing 13 roles and 20 domains. See [Design Guide §6](template/.rar-ai/DESIGN_GUIDE.md#6-ui-engineering-pipeline--design-taste-interaction-and-visual-evidence) and [release notes](docs/releases/v2.4.0.md). Core Python CLI remains dependency-free; browser tooling is explicitly opt-in. For existing projects, preview managed sync on a clean task branch before applying.

**Performance optimization (v2.3.0):** `python rar.py framework --domain 16` — ৩১টি technique, measurement, safety rules ও deliverables। [Copy-paste Master Prompt](template/.rar-ai/PROMPTS.md) · [Release notes](docs/releases/v2.3.0.md)। বিদ্যমান project-এ task branch থেকে `python rar.py --root "C:/Projects/PROJECT" sync` দিয়ে preview করুন; review-এর পর `sync --apply` চালান। এই playbook নিজে application optimize বা deploy করে না।

**২. আপনার project-এর health দেখুন:**

```powershell
python rar.py --root "C:/Projects/PROJECT" doctor
```

`doctor` ১৫টি check চালিয়ে 0–100 score, A–F grade এবং "Next actions" দেখায়। প্রথমবার manifest নেই বলে FAIL আসা স্বাভাবিক — তখন [২. Existing Project](#সহজ-২) বা [৩. New Project](#সহজ-৩) অনুসরণ করুন।

**৩. দৈনন্দিন loop:**

~~~~mermaid
flowchart LR
    A["doctor"] --> B["task-start"]
    B --> C["Focused work<br/>with any AI"]
    C --> D["validate --run<br/>scan"]
    D --> E["checkpoint"]
    E --> F["prompt --mode handover<br/>report --html"]
    F -. "next device / AI" .-> A
~~~~

> Windows ছাড়া macOS/Linux-এ একই command চলে; শুধু path বদলান (যেমন `~/AI/RAR-AI-Project-OS`)।

<a id="whats-new"></a>
## ✨ v2.0.0 — Mission Control-এ নতুন কী

v1.0.0-এর নিরাপদ foundation অক্ষত রেখে v2.0.0 যোগ করেছে insight, safety ও futuristic presentation। সব v1 command আগের মতোই চলে। [Release notes](docs/releases/v2.0.0.md) · [Changelog](CHANGELOG.md)

| | Feature | Command |
|---|---|---|
| 🩺 | ১৫-point diagnostics, 0–100 health score, A–F grade, next actions, CI gate | `doctor` · `health --min-score 80` |
| 🔐 | Tracked file-এ token, private key, password খোঁজা — শুধু file:line দেখায়, value কখনো নয় | `scan` |
| 🕒 | সব task-এর list ও প্রতিটির checkpoint timeline | `tasks` · `tasks --id T101` |
| 🤖 | ChatGPT / Claude / Gemini / DeepSeek / Codex-এর জন্য ready prompt, English বা বাংলা | `prompt --ai claude --lang bn` |
| 🧠 | ১৩টি specialist skill-এর catalog | `skills` · `skills --name architect` |
| 📊 | Futuristic HTML report ও multi-project Command Center (dark/light, search, phone-friendly) | `report --html` · `portfolio --html` |
| 🖥️ | Terminal-এ colour view, script-এ আগের মতো JSON | `--format pretty / json` |
| ✅ | CI: Windows · macOS · Ubuntu × Python 3.11–3.13; release-এ source zip + SHA-256 | GitHub Actions |

**কী করে না (by design):** live AI agent চালানো, auto deploy, production write, AI quota API, GitHub Projects sync। Health score একটি local guide — production readiness-এর প্রমাণ নয়।

## 🗺️ RAR AI Project OS — এক নজরে

~~~~mermaid
flowchart LR
    OWNER["আপনি<br/>Project Owner"] --> AI["AI tools<br/>ChatGPT · Claude<br/>Gemini · DeepSeek"]
    CENTRAL["Central RAR OS<br/>Rules · Templates · Skills"] -. "Reviewed setup" .-> REPO[["Project GitHub repo<br/>Code · Tasks · State"]]
    AI <-->|"Authorized access"| REPO
    REPO --> CHECK["Verified checkpoint<br/>Branch · Commit · Tests"]
    CHECK --> DEVICE["Office · Home · Laptop<br/>Phone"]
    DEVICE -. "Continue" .-> AI
    classDef owner fill:#183153,color:#FFFFFF,stroke:#5DD8FF,stroke-width:2px
    classDef central fill:#2A0011,color:#FFFFFF,stroke:#FF173D,stroke-width:2px
    classDef ai fill:#5B21B6,color:#FFFFFF,stroke:#F5F3FF,stroke-width:2px
    classDef repo fill:#0F766E,color:#FFFFFF,stroke:#ECFDF5,stroke-width:2px
    classDef check fill:#1D61F3,color:#FFFFFF,stroke:#EAF2FF,stroke-width:2px
    classDef device fill:#334155,color:#FFFFFF,stroke:#CBD5E1,stroke-width:2px
    class OWNER owner
    class CENTRAL central
    class AI ai
    class REPO repo
    class CHECK check
    class DEVICE device
~~~~

<table>
  <tr>
    <td width="33%" align="center"><strong>১. Setup</strong><br>প্রতিটি project-এ একবার</td>
    <td width="33%" align="center"><strong>২. Work & Validate</strong><br>একটি task, নির্দিষ্ট branch</td>
    <td width="33%" align="center"><strong>৩. Checkpoint</strong><br>Commit, Push, Verify</td>
  </tr>
</table>

**দুইটি repository গুলিয়ে ফেলবেন না:**

- **Central RAR OS repo:** reusable rules, installer, templates ও skills রাখে।
- **আপনার Application repo:** actual code, project brief, task, decision, checkpoint ও release history রাখে।

Central OS-এর update প্রতিটি application-এ automatically sync হয় না। প্রয়োজন হলে revision দেখে, diff review করে, আলাদা branch-এ update করতে হবে।

---

<a id="engineering-framework"></a>
## 🧭 Central Engineering Framework (v2.1.0)

RAR AI Project OS এখন একটি **central, reusable Engineering Framework** সাথে নিয়ে আসে: [`template/.rar-ai/ENGINEERING_FRAMEWORK.md`](template/.rar-ai/ENGINEERING_FRAMEWORK.md)। এটি প্রতিটি AI-কে একটি পুরো software engineering team-এর মতো কাজ করার একই standard দেয় — ChatGPT, Claude, Gemini, DeepSeek বা Codex যেটাই হোক।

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

---

<a id="সহজ-ব্যবহার-নির্দেশিকা"></a>
# Part A — সহজ বাংলা ব্যবহার নির্দেশিকা

এই system বানানো হয়েছে যাতে আপনি coding expert না হলেও নিজের software project ChatGPT, Claude, Gemini, DeepSeek বা অন্য AI দিয়ে গুছিয়ে চালাতে পারেন। আপনাকে সব Git command মুখস্থ করতে হবে না। নিচের ধাপগুলো অনুসরণ করুন; কোনো জায়গায় output বুঝতে না পারলে screenshot পাঠিয়ে সাহায্য নিন।

> **সবচেয়ে জরুরি কথা:** আপনার application-এর code থাকবে আপনার application-এর GitHub repository-তে। RAR-AI-Project-OS repository হলো নিয়ম, template ও instruction-এর কেন্দ্রীয় জায়গা। প্রতিটি project-এ template একবার বসানোর পর project-এর নিজের repository-ই হবে সেই project-এর আসল record।

<a id="সহজ-১"></a>
## ১. আগে সহজ করে বুঝে নিন

| নাম | সহজ অর্থ |
|---|---|
| Central OS | এই RAR-AI-Project-OS repository — সব project-এর জন্য reusable নিয়ম ও template |
| Project Repository | যে GitHub repo-তে আপনার actual website/app/software-এর code আছে |
| Branch | মূল code নষ্ট না করে আলাদা লাইনে কাজ করার জায়গা |
| Task ID | নির্দিষ্ট কাজের পরিচয়, যেমন TASK-101 |
| Checkpoint | কাজের সর্বশেষ যাচাই করা save point |
| Handover | এক PC/AI/chat থেকে অন্য PC/AI/chat-এ কাজ বুঝিয়ে দেওয়া |
| Commit + Push | কাজ Git history-তে save করে GitHub-এ পাঠানো |
| Pull Request (PR) | main project-এ পরিবর্তন যোগ করার আগে review করার অনুরোধ |

### পুরো system এক নজরে

~~~~mermaid
flowchart LR
    A["১ · Start<br/>Open project + verify branch"] --> B["২ · Work<br/>One task · implement · test"]
    B --> C["৩ · Save<br/>Update state · commit · push"]
    C --> D["৪ · Resume<br/>Verify remote · new PC / AI"]
    D --> A
    classDef start fill:#183153,color:#FFFFFF,stroke:#5DD8FF,stroke-width:2px
    classDef work fill:#5B21B6,color:#FFFFFF,stroke:#F5F3FF,stroke-width:2px
    classDef save fill:#0F766E,color:#FFFFFF,stroke:#ECFDF5,stroke-width:2px
    class A start
    class B work
    class C,D save
~~~~

**তিনটি বিষয় মনে রাখবেন:**

1. Central RAR OS-এ আপনার সব application-এর code রাখবেন না।
2. প্রতিটি application-এর নিজের repository-তেই তার project brief, task, decision ও checkpoint থাকবে।
3. Chat history সহায়ক; GitHub-এ commit ও push করা verified code/checkpoint হলো আসল save point।

---

<a id="সহজ-২"></a>
## ২. আগে থেকে GitHub-এ থাকা Existing Project-এ setup করবেন যেভাবে

উদাহরণ: আপনার web app, WordPress plugin, PHP project বা Flutter app-এর GitHub repository আগে থেকেই আছে।

### এই কাজটি একবারই করতে হবে

~~~~mermaid
flowchart LR
    A["১ · Inspect repo<br/>Check branch + unsaved work"] --> B{"Safe to proceed?"}
    B -->|No| STOP["STOP<br/>Preserve current work"]
    B -->|Yes| C["২ · Setup branch<br/>Preview installer"]
    C --> D{"Conflict / unsafe?"}
    D -->|Yes| STOP
    D -->|No| E["৩ · Apply + review<br/>Missing files only · test"]
    E --> F["৪ · Save<br/>Commit · push · open PR"]
    classDef check fill:#183153,color:#FFFFFF,stroke:#5DD8FF,stroke-width:2px
    classDef setup fill:#5B21B6,color:#FFFFFF,stroke:#F5F3FF,stroke-width:2px
    classDef save fill:#0F766E,color:#FFFFFF,stroke:#ECFDF5,stroke-width:2px
    classDef stop fill:#7F1D1D,color:#FFFFFF,stroke:#FCA5A5,stroke-width:2px
    class A,B check
    class C,D setup
    class E,F save
    class STOP stop
~~~~

### ধাপে ধাপে কী করবেন

**ধাপ ১ — PC-তে project repository খুলুন**

যদি project আগে থেকেই ওই PC-তে থাকে, তার folder-এ যান। না থাকলে GitHub থেকে project clone করতে হবে। নিচের example-এ নিজের repository ও folder বসাবেন।

~~~~powershell
git clone https://github.com/OWNER/PROJECT.git C:/Projects/PROJECT
cd C:/Projects/PROJECT
~~~~

যদি folder আগে থেকেই থাকে, আবার clone করবেন না; শুধু সেই folder-এ গিয়ে পরের ধাপে যান।

**ধাপ ২ — আগে project-এর অবস্থা পরীক্ষা করুন**

~~~~powershell
git status --short --branch
git fetch origin
git branch -r
~~~~

এখানে কোনো unsaved/uncommitted কাজ থাকলে installer চালাবেন না। AI-কে আগে কাজগুলো পরীক্ষা করে নিরাপদে save করার পরিকল্পনা করতে বলুন। নিজের অনুমতি ছাড়া AI-কে reset, clean, overwrite বা delete করতে দেবেন না।

**ধাপ ৩ — Central RAR OS একবার PC-তে রাখুন**

~~~~powershell
git clone https://github.com/ruhulaminrevens/RAR-AI-Project-OS.git C:/AI/RAR-AI-Project-OS
~~~~

যদি এই folder-এ আগে থেকেই RAR OS clone করা থাকে, আবার clone করবেন না। এই Central OS clone প্রতিটি PC-তে রাখতেই হবে এমন নয়; এটি শুধু installer চালানোর জন্য প্রয়োজন। Project-এ template বসে গেলে অন্য PC-তে মূলত application-এর repository clone করলেই হবে।

**ধাপ ৪ — project-এর জন্য আলাদা setup branch তৈরি করুন**

আপনার default branch যদি main হয়:

~~~~powershell
git switch -c ai/setup-rar-os origin/main
~~~~

আপনার project-এর default branch যদি master বা অন্য নাম হয়, origin/main অনুমান করে ব্যবহার করবেন না। AI-কে branch যাচাই করতে বলুন। একই নামের setup branch আগে থাকলে নতুন আলাদা নাম নিন।

**ধাপ ৫ — প্রথমে Preview, তারপর Apply**

~~~~powershell
python C:/AI/RAR-AI-Project-OS/install.py --target "C:/Projects/PROJECT"
~~~~

এটি শুধু দেখাবে কোন file নতুন তৈরি হবে; কিছু লিখবে না।

- CREATE = নতুন file তৈরি হবে।
- SAME = একই file আগে থেকেই আছে।
- CONFLICT = একই নামে আলাদা content-এর file আছে।
- UNSAFE = path বা file নিয়ে নিরাপত্তাজনিত সমস্যা।

CONFLICT বা UNSAFE দেখালে নিজে আন্দাজ করে এগোবেন না। Screenshot/output পাঠান। বিশেষ করে আগে থেকে AGENTS.md, CLAUDE.md বা GEMINI.md থাকলে পুরোনো instruction মুছে ফেলবেন না।

সব ঠিক থাকলে:

~~~~powershell
python C:/AI/RAR-AI-Project-OS/install.py --target "C:/Projects/PROJECT" --apply
git status --short
~~~~

এটি শুধু missing files যোগ করবে; existing files overwrite করবে না। Apply-এর পর নতুন file-গুলো review করতে হবে। Installer নিজে commit বা push করে না।

**ধাপ ৬ — Review করে GitHub-এ save করুন**

নতুন file-গুলো ঠিক আছে নিশ্চিত হলে:

~~~~powershell
git add AGENTS.md CLAUDE.md GEMINI.md .rar-ai .agents .claude
git diff --cached --stat
git commit -m "chore: add RAR AI Project OS"
git push -u origin ai/setup-rar-os
~~~~

তারপর GitHub-এ project repository খুলে এই branch থেকে default branch-এ একটি Pull Request তৈরি করুন। PR review করে merge করবেন। কোনো conflict, error বা অচেনা output হলে থামুন; বারবার command চালাবেন না।

**ধাপ ৭ — Project register করে health দেখুন (v2)**

PR merge-এর আগে একই setup branch-এ RAR CLI দিয়ে project-টি register করুন। এতে `.rar-ai/project.json` manifest তৈরি হয়, যাতে পরে `doctor`, `tasks`, `prompt` ও `report` কাজ করে। এটিও কোনো existing file বদলায় না।

~~~~powershell
python C:/AI/RAR-AI-Project-OS/rar.py --root "C:/Projects/PROJECT" adopt
python C:/AI/RAR-AI-Project-OS/rar.py --root "C:/Projects/PROJECT" adopt --apply
python C:/AI/RAR-AI-Project-OS/rar.py --root "C:/Projects/PROJECT" doctor
git add .rar-ai
git commit -m "chore: register project with RAR OS"
git push
~~~~

প্রথম command শুধু preview। Technology নিজে থেকে না চিনলে `--profile python` (বা `flutter`, `php`, `wordpress`, `node`, `static-web` ইত্যাদি) যোগ করুন; finance বা গুরুত্বপূর্ণ data থাকলে `--risk high`। `doctor`-এর "Next actions" তালিকা ধরে বাকি কাজ করুন।

**ধাপ ৮ — AI-কে project বুঝিয়ে দিন**

নিচের [৬-A. Existing Project Prompt](#সহজ-৬) ব্যবহার করুন। AI-কে actual source দেখে project brief, state ও task structure তৈরি করতে বলুন। শুধু file তৈরি হলেই project সম্পর্কে সব তথ্য AI জেনে গেছে — এমন নয়।

---

<a id="সহজ-৩"></a>
## ৩. একেবারে নতুন Project শুরু করবেন যেভাবে

উদাহরণ: নতুন PHP application, WordPress plugin, Flutter app, Windows utility বা অন্য software।

~~~~mermaid
flowchart LR
    A["১ · Create<br/>Empty GitHub repo<br/>Empty PC folder"] --> B["২ · Install RAR OS<br/>Preview → Apply"]
    B --> C["৩ · First save<br/>Git init · Commit · Push"]
    C --> D["৪ · Start development<br/>Task branch · AI plan"]
    classDef create fill:#183153,color:#FFFFFF,stroke:#5DD8FF,stroke-width:2px
    classDef setup fill:#5B21B6,color:#FFFFFF,stroke:#F5F3FF,stroke-width:2px
    classDef save fill:#0F766E,color:#FFFFFF,stroke:#ECFDF5,stroke-width:2px
    class A create
    class B setup
    class C,D save
~~~~

### ধাপে ধাপে

**ধাপ ১:** GitHub-এ New repository নির্বাচন করুন। Repository name দিন এবং Private রাখুন। সহজ initial setup-এর জন্য README, .gitignore বা License auto-create করবেন না; repository-টি empty রাখুন।

**ধাপ ২:** PC-তে একটি নতুন, একেবারে empty folder তৈরি করুন। উদাহরণ: C:\Projects\MyNewProject

**ধাপ ৩:** Central RAR OS clone আগে না থাকলে সেটি clone করুন (আগের ধাপের command দেখুন)। এরপর Preview চালান:

~~~~powershell
New-Item -ItemType Directory -Force -Path "C:/Projects/MyNewProject"
python C:/AI/RAR-AI-Project-OS/install.py --target "C:/Projects/MyNewProject"
~~~~

সব file CREATE দেখালে Apply করুন:

~~~~powershell
python C:/AI/RAR-AI-Project-OS/install.py --target "C:/Projects/MyNewProject" --apply
~~~~

**ধাপ ৪:** এখন folder-টিকে Git repository বানিয়ে প্রথম baseline GitHub-এ পাঠান। OWNER ও REPO নিজের মতো বসাবেন।

~~~~powershell
cd C:/Projects/MyNewProject
git init -b main
git add .
git commit -m "chore: initialize project OS"
git remote add origin https://github.com/OWNER/REPO.git
git push -u origin main
~~~~

**ধাপ ৫:** প্রথম actual development-এর জন্য আলাদা branch তৈরি করুন:

~~~~powershell
git switch -c ai/001-initial-build
~~~~

**ধাপ ৬:** Project register করুন, যাতে health check ও task tracking চালু হয়:

~~~~powershell
python C:/AI/RAR-AI-Project-OS/rar.py --root "C:/Projects/MyNewProject" adopt --profile python --apply
git add .rar-ai
git commit -m "chore: register project with RAR OS"
~~~~

`--profile`-এ নিজের technology দিন (`php`, `flutter`, `wordpress`, `node`, `static-web`, `generic` ইত্যাদি)।

**ধাপ ৭:** নিচের [৬-B. New Project Prompt](#সহজ-৬) AI-কে দিন। Project কী করবে, কারা ব্যবহার করবে, কী কী feature দরকার — সাধারণ ভাষায় লিখলেই হবে। AI-কে আগে পরিকল্পনা দেখাতে বলুন; আপনার অনুমতি ছাড়া বড় implementation শুরু করতে বলবেন না।

> এই পদ্ধতিটি শুধু নতুন ও empty folder-এর জন্য। আগে থেকেই code-সহ local folder থাকলে এই command sequence সরাসরি চালাবেন না; আগে তার Git history ও source যাচাই করাতে হবে।

---

<a id="সহজ-৪"></a>
## ৪. Office PC-তে শুরু করে Home PC-তে, বা উল্টোভাবে Continue করবেন যেভাবে

এটাই এই system-এর সবচেয়ে গুরুত্বপূর্ণ অংশ। Office PC-তে কাজ শেষ করে শুধু PC বন্ধ করবেন না। আগে AI-কে Handover করাবেন।

~~~~mermaid
flowchart LR
    A["১ · Office PC<br/>Finish task · update state<br/>Commit + push"] --> B{"Remote checkpoint<br/>verified?"}
    B -->|No| STOP["STOP · LOCAL ONLY<br/>Do not switch device"]
    B -->|Yes| C["২ · Home PC<br/>Fetch same branch<br/>New chat / AI · Continue"]
    classDef office fill:#183153,color:#FFFFFF,stroke:#5DD8FF,stroke-width:2px
    classDef home fill:#0F766E,color:#FFFFFF,stroke:#ECFDF5,stroke-width:2px
    classDef stop fill:#7F1D1D,color:#FFFFFF,stroke:#FCA5A5,stroke-width:2px
    class A,B office
    class C home
    class STOP stop
~~~~

### Office PC বন্ধ করার আগে

**CLI দিয়ে (v2):** কাজের অবস্থা save করে handover prompt তৈরি করুন:

~~~~powershell
python C:/AI/RAR-AI-Project-OS/rar.py --root "C:/Projects/PROJECT" checkpoint --summary "আজ login form শেষ" --next "Validation test লিখতে হবে"
python C:/AI/RAR-AI-Project-OS/rar.py --root "C:/Projects/PROJECT" doctor
~~~~

`checkpoint` শুধু `task-start` দিয়ে তৈরি active task থাকলে চলে। এটি `.rar-ai/task-state/` file বদলায়, তাই এরপর review করে commit + push করুন (নিচের AI prompt এই কাজটিই করায়)।

**AI দিয়ে:**

AI-কে এই prompt দিন:

~~~~text
আজকের কাজ শেষ করার আগে CHECKPOINT & HANDOVER করুন।

১. আজ কী কী পরিবর্তন করেছেন, কোন file পরিবর্তন হয়েছে তা দেখান।
২. প্রাসঙ্গিক test চালান; যা চালাতে পারেননি NOT RUN লিখুন।
৩. .rar-ai/PROJECT_STATE.md এবং সংশ্লিষ্ট task record update করুন।
৪. বর্তমান task branch-এ approved changes ও checkpoint commit করুন।
৫. GitHub-এ push করে remote branch/head এবং checkpoint সত্যিই আছে কি না যাচাই করুন।
৬. পরবর্তী AI বা PC-এর জন্য পরবর্তী কাজ, blocker ও ঝুঁকি লিখুন।

Push করতে না পারলে স্পষ্টভাবে LOCAL ONLY / UNPERSISTED বলবেন।
কোনো force push, reset, clean, delete বা production deploy করবেন না।
শেষে আমাকে বলবেন: অন্য PC থেকে Continue করা নিরাপদ কি না।
~~~~

**গুরুত্বপূর্ণ:** AI যদি বলে push হয়নি, local changes আছে বা checkpoint UNPERSISTED, তাহলে অন্য PC থেকে একই কাজ continue করা যাবে না। আগে বর্তমান PC-তে কাজ নিরাপদে save করতে হবে।

### Home PC-তে প্রথমবার project নিলে

~~~~powershell
git clone https://github.com/OWNER/PROJECT.git C:/Projects/PROJECT
cd C:/Projects/PROJECT
git fetch origin
git switch --track origin/ai/101-task-name
git status --short --branch
~~~~

এখানে ai/101-task-name-এর জায়গায় Handover-এ লেখা প্রকৃত branch নাম বসাবেন।

### Home PC-তে project আগে থেকেই থাকলে

~~~~powershell
cd C:/Projects/PROJECT
git fetch origin
git switch ai/101-task-name
git pull --ff-only origin ai/101-task-name
git status --short --branch
~~~~

Branch-এর নাম না জানলে অনুমান করবেন না; AI-কে GitHub-এর task record/remote branch দেখে বের করতে বলুন। Local branch ও remote branch-এর মধ্যে conflict/divergence হলে থামুন।

এরপর `python C:/AI/RAR-AI-Project-OS/rar.py --root "C:/Projects/PROJECT" prompt --ai chatgpt --lang bn` চালিয়ে output নতুন ChatGPT, Claude বা Gemini chat-এ paste করুন, অথবা [৬-C. Continue Prompt](#সহজ-৬) দিন। পুরোনো chat-এর সম্পূর্ণ history copy করার দরকার নেই, যদি verified checkpoint ঠিকভাবে push করা থাকে।

**একই branch একই সময়ে দুই PC বা দুই AI দিয়ে edit করবেন না।** এক জায়গায় কাজ বন্ধ করে Handover verify করার পর অন্য জায়গায় কাজ শুরু করবেন।

---

### Device বদলানোর আগে এই ছোট Safety Check

~~~~mermaid
flowchart TD
    A["অন্য device-এ যেতে চান?"] --> B{"Commit + push complete?"}
    B -->|না| STOP["STOP · বর্তমান PC-তেই থাকুন"]
    B -->|হ্যাঁ| C{"Remote head + checkpoint verified?"}
    C -->|না| STOP
    C -->|হ্যাঁ| D["নিরাপদে next device-এ Continue করুন"]
    classDef start fill:#183153,color:#FFFFFF,stroke:#5DD8FF,stroke-width:2px
    classDef check fill:#5B21B6,color:#FFFFFF,stroke:#F5F3FF,stroke-width:2px
    classDef safe fill:#0F766E,color:#FFFFFF,stroke:#ECFDF5,stroke-width:2px
    classDef stop fill:#7F1D1D,color:#FFFFFF,stroke:#FCA5A5,stroke-width:2px
    class A start
    class B,C check
    class D safe
    class STOP stop
~~~~

<a id="সহজ-৫"></a>
## ৫. Phone থেকে কাজ করবেন কীভাবে?

~~~~mermaid
flowchart LR
    A["Phone<br/>Choose project + task"] --> B{"AI has<br/>repo access?"}
    B -->|Yes| C["Verify remote<br/>Small scoped edit / PR"]
    B -->|No| D["Share sanitized files<br/>Read-only review / patch"]
    C --> E["Authorized PC<br/>Review + run tests"]
    D --> E
    E --> F["Commit + push<br/>Verify checkpoint"]
    classDef phone fill:#183153,color:#FFFFFF,stroke:#5DD8FF,stroke-width:2px
    classDef access fill:#5B21B6,color:#FFFFFF,stroke:#F5F3FF,stroke-width:2px
    classDef safe fill:#0F766E,color:#FFFFFF,stroke:#ECFDF5,stroke-width:2px
    class A,B phone
    class C,D access
    class E,F safe
~~~~

Phone-এ coding environment বা installer setup করা বাধ্যতামূলক নয়। বেশিরভাগ সময় phone-কে planning, review, monitoring ও ছোটখাটো কাজের জন্য ব্যবহার করাই নিরাপদ।

### Phone-এ আপনি যা করতে পারবেন

1. ChatGPT / Claude / Gemini app খুলে একই project-এর নাম, GitHub repository এবং task ID উল্লেখ করুন।
2. AI-কে বলুন কোন branch-এ কাজ হচ্ছে এবং সর্বশেষ checkpoint verify করতে।
3. Screenshot, error message, ছোট code snippet বা requirement পাঠিয়ে analysis নিতে পারেন।
4. GitHub mobile app/browser দিয়ে Issue, branch, commit, Pull Request ও review status দেখতে পারেন।
5. AI-এর GitHub integration সত্যিই write-capable হলে আলাদা branch ও PR-তে কাজ করতে বলুন; পরিবর্তনের diff ও test evidence না দেখে merge করবেন না।

### Phone-এ AI-এর GitHub access না থাকলে

শুধু private GitHub link পাঠালেই AI repository দেখতে পাবে না। তখন প্রয়োজনীয় sanitized file দিন — যেমন AGENTS.md, PROJECT_STATE.md, relevant task record এবং সমস্যার সঙ্গে সম্পর্কিত code file। AI-কে Read-only review বা proposed patch দিতে বলুন। পরে PC-তে authorized repository writer পরিবর্তনটি যাচাই করে apply করবে।

**Phone থেকে সরাসরি বড় database migration, production deployment, bulk delete বা sensitive financial/customer data upload করবেন না।** Phone-এ করা কাজও অন্য device-এ নিতে হলে commit + push এবং verified checkpoint প্রয়োজন।

### Phone-এর জন্য Copy-Paste Prompt

~~~~text
আমি এখন Phone থেকে কাজ করছি।

Project repository: OWNER/PROJECT
Task ID: TASK-101
Task branch: ai/101-task-name

প্রথমে বর্তমান remote repository ও checkpoint verify করুন।
আপনার GitHub access read-only নাকি write-capable, সেটি স্পষ্ট করুন।
Access না থাকলে আমাকে প্রয়োজনীয় file-এর তালিকা দিন।
এখন কোনো production change, delete বা deployment করবেন না।
প্রথমে সমস্যাটি বুঝিয়ে ছোট ও নিরাপদ next step দিন।
~~~~

---

<a id="সহজ-৬"></a>
## ৬. নতুন Chat / নতুন AI-তে কাজ Continue করবেন কীভাবে?

প্রতিবার নতুন chat খুললে AI-কে আবার পুরো project history লিখে দেওয়ার দরকার নেই — যদি project-এর latest checkpoint GitHub-এ commit ও push করা থাকে।

তবে নতুন chat-এ শুধু “Continue” লিখলেই সবসময় যথেষ্ট নয়। AI-কে কোন repository, branch ও task-এ ফিরতে হবে তা জানাতে হবে।

> [!TIP]
> **v2 shortcut:** নিচের prompt হাতে লেখার বদলে CLI নিজেই project, branch, active task ও secret-filtered context দিয়ে prompt বানিয়ে দেয়:
>
> ```powershell
> python C:/AI/RAR-AI-Project-OS/rar.py --root "C:/Projects/PROJECT" prompt --ai claude --mode continue --lang bn
> python C:/AI/RAR-AI-Project-OS/rar.py --root "C:/Projects/PROJECT" prompt --ai chatgpt --mode handover --out handover.md
> ```
>
> `--ai`: `chatgpt`, `claude`, `gemini`, `deepseek`, `codex`, `generic` · `--mode`: `continue`, `handover`, `review` · `--lang`: `en`, `bn`। Paste করার আগে একবার পড়ে নিন।

### A. Existing Project প্রথমবার AI-কে বুঝিয়ে দিতে

~~~~text
আমি coding expert নই। আমার existing project নিরাপদে continue করতে
RAR AI Project OS ব্যবহার করতে চাই।

Repository: OWNER/PROJECT
Default branch: main

প্রথমে কোনো file পরিবর্তন করবেন না।
Repository-এর বর্তমান source, branch, latest commit এবং project instructions
যাচাই করুন। AGENTS.md এবং .rar-ai/ এর project files পড়ুন।

আমার project কী করে, কোন technology ব্যবহার করে, কী কী feature আছে,
কোন কাজ pending এবং কীভাবে test/deploy হয় — actual source দেখে বুঝুন।
PROJECT_BRIEF.md ও PROJECT_STATE.md-তে কী তথ্য নেই তা জানান।

একবারে একটি করে প্রয়োজনীয় প্রশ্ন করুন।
আগে আমাকে সহজ ভাষায় setup plan ও ঝুঁকি বুঝিয়ে দিন।
আমার অনুমতি ছাড়া existing code overwrite, delete, migration বা deployment করবেন না।
~~~~

### B. একেবারে New Project শুরু করতে

~~~~text
আমি একটি নতুন software project শুরু করতে চাই।

Project name: [নাম]
Project কী করবে: [সাধারণ ভাষায় লিখুন]
কাদের জন্য: [ব্যবহারকারী]
প্রয়োজনীয় feature: [যা যা দরকার]
Preferred technology (জানা থাকলে): [PHP / WordPress / Flutter / Python / অন্য]

RAR AI Project OS অনুসরণ করুন।
প্রথমে আমাকে সহজ ভাষায় project plan, architecture, required tools,
estimated phases এবং ঝুঁকি বুঝিয়ে দিন।

PROJECT_BRIEF ও acceptance criteria তৈরি করুন।
একবারে একটি করে জরুরি প্রশ্ন করুন।
আমি plan approve না করা পর্যন্ত application code বা production data পরিবর্তন করবেন না।
~~~~

### C. নতুন Chat / নতুন AI / অন্য PC থেকে Continue করতে

~~~~text
আমি আগের কাজটি এখান থেকে Continue করতে চাই।

Project repository: OWNER/PROJECT
Task ID: TASK-101
Task branch: ai/101-task-name

RAR AI Project OS-এর নিয়ম অনুসরণ করুন।
AGENTS.md, .rar-ai/PROTOCOL.md, PROJECT_BRIEF.md,
PROJECT_STATE.md, DECISIONS.md এবং সংশ্লিষ্ট task record পড়ুন।

প্রথমে GitHub-এর সর্বশেষ remote branch, commit ও checkpoint verify করুন।
আগের কাজ পুনরায় শুরু থেকে করবেন না।
কী complete হয়েছে, কী pending, কী test হয়েছে এবং পরবর্তী নিরাপদ কাজ কী —
সংক্ষেপে আমাকে জানান।

Source বা GitHub access না থাকলে অনুমান করবেন না; শুধু প্রয়োজনীয়
file বা access চাইবেন। পুরোনো chat-কে source of truth ধরবেন না।
আমার অনুমতি ছাড়া destructive change বা production deployment করবেন না।
~~~~

### D. কাজ শেষ করে অন্য AI-কে Handover করতে

~~~~text
CHECKPOINT & HANDOVER করুন।

বর্তমান কাজ, পরিবর্তিত file, test result, pending কাজ, blocker ও risk লিখুন।
PROJECT_STATE.md এবং task record update করুন।
অনুমোদিত হলে commit ও push করুন।
GitHub-এর remote branch/head এবং checkpoint verify করুন।

পরবর্তী AI-কে দেওয়ার জন্য একটি ছোট handover summary তৈরি করুন:
১. Repository ও task ID
২. Branch ও latest verified commit
৩. কী কী complete
৪. কোন test PASS / FAIL / NOT RUN
৫. কী pending
৬. পরবর্তী একটিমাত্র safe action

Push না হলে UNPERSISTED লিখুন। কোনো কাজ হয়েছে বলে দাবি করবেন না
যদি বাস্তবে verify করা না যায়।
~~~~

---

<a id="সহজ-৭"></a>
## ৭. জরুরি নিরাপত্তা নিয়ম — এগুলো কখনো বাদ দেবেন না

- **Main branch-এ সরাসরি experiment নয়:** সাধারণ development task আলাদা branch-এ হবে।
- **এক branch, এক active writer:** একই সময়ে দুই AI বা দুই PC একই branch edit করবে না।
- **আগে save, পরে device change:** unpushed কাজ অন্য PC-তে পাওয়া যাবে না।
- **Conflict দেখলে থামুন:** existing file overwrite বা delete করবেন না।
- **AI-এর কথা নয়, evidence দেখুন:** commit SHA, remote branch, test result ও deployment status যাচাই করুন।
- **Production আলাদা অনুমতি:** code change, PR merge ও production deployment তিনটি আলাদা ধাপ।
- **Secret কখনো upload নয়:** password, API key, .env, customer data, bank details বা raw database backup AI chat/GitHub-এ দেবেন না।
- **এক project-এর state অন্য project-এ কপি নয়:** প্রতিটি repository-র নিজস্ব brief, task ও checkpoint থাকবে।

### কোনো command বুঝতে না পারলে কী করবেন?

Command নিজে অনুমান করে পরিবর্তন করবেন না। AI-কে এই কথাটি বলুন:

~~~~text
আমি এই command-এর technical details বুঝতে পারছি না।
প্রথমে command-টি কী করবে, কোন folder/repository-তে কাজ করবে,
কোন file পরিবর্তন করতে পারে এবং ঝুঁকি কী — সহজ বাংলায় বুঝিয়ে দিন।
এখনই execute করবেন না। আগে আমার অনুমতি নিন।
~~~~

### ছোট Glossary

- **Clone:** GitHub-এর project নিজের PC-তে আনা।
- **Fetch:** GitHub-এ নতুন commit/branch এসেছে কি না দেখা।
- **Branch:** মূল code থেকে আলাদা development line।
- **Commit:** local Git history-তে একটি save point।
- **Push:** commit GitHub-এ পাঠানো।
- **Pull:** remote-এর নতুন commit নিজের local branch-এ আনা।
- **PR:** পরিবর্তন review করে মূল branch-এ নেওয়ার প্রস্তাব।
- **Checkpoint:** পরের AI/device-এর জন্য verified save point।
- **Handover:** পরের AI/device-কে কাজ বুঝিয়ে দেওয়া এবং remote state verify করা।

> **শেষ কথা:** এই system-এর উদ্দেশ্য আপনাকে Git expert বানানো নয়। উদ্দেশ্য হলো — আপনি শুধু project ও task বলবেন; AI actual repository পড়ে কাজ বুঝবে, নিরাপদে কাজ করবে, test-এর প্রমাণ রাখবে এবং পরের AI/device-এর জন্য checkpoint তৈরি করবে। তবে GitHub access, commit/push এবং user approval ছাড়া কোনো AI স্বয়ংক্রিয়ভাবে সব কিছু synchronize করতে পারবে না।

---

<a id="cli"></a>
# Part B — CLI Reference

সব command central kit folder থেকে চলে: `python rar.py --root "<project>" <command>`। প্রতিটি লেখার command আগে preview দেখায়; CLI কখনো commit, push, merge বা deploy করে না। পূর্ণ বিবরণ: [Hybrid Platform guide](docs/HYBRID_PLATFORM.md)।

### Setup ও sync

| Command | কাজ |
|---|---|
| `adopt` / `init` | কোন file তৈরি হবে তার preview। Clean `ai/` task branch-এ `--apply` দিলে শুধু missing file তৈরি হয় এবং `.rar-ai/project.json` manifest বসে। `--profile python` / `flutter` / `php` ইত্যাদি, `--risk standard / high / critical` |
| `sync --preview` / `sync --apply` | Central template update review ও apply (3-way hash)। Local edit থাকলে রেখে দেয়, দুই দিকেই বদল হলে থামে |
| `status` | Git branch, head, dirty অবস্থা, detected technology ও manifest |

### Health ও safety

| Command | কাজ |
|---|---|
| `doctor` | ১৫টি check, score, grade ও next actions। কোনো check FAIL হলে exit code 1 |
| `health --min-score 80` | একই report; score 80-এর কম হলে exit 1 — CI gate হিসেবে ব্যবহার করুন |
| `scan` | Tracked file-এ secret খোঁজে; high finding থাকলে exit 1। Value কখনো print হয় না |
| `exposure --dir dist` | Build করা front-end folder-এ source map, secret, debug code ও admin file খোঁজে; high finding থাকলে exit 1। Server-side সুরক্ষা check করে না |
| `validate` / `validate --run` | Built-in test-এর preview ও run (Python unittest, Flutter)। Custom check: `validate --custom --run` |
| `release` | Release-readiness preview — কখনো deploy করে না |

### Task ও AI handover

| Command | কাজ |
|---|---|
| `task-start --id T101 --goal ... --acceptance ... --scope ... --owner ...` | Task contract তৈরি |
| `checkpoint --summary ... --next ... --state REVIEW` | Task-এর অবস্থা save ও timeline-এ entry। `DONE`-এর জন্য বর্তমান clean commit-এ passing validation লাগে |
| `tasks` / `tasks --id T101` | সব task ও state count; একটি task-এর timeline |
| `resume` / `handover` | Active task ও local Git অবস্থা |
| `context --file src/app.py` | Secret-filtered, size-bounded context bundle |
| `prompt --ai claude --mode continue --lang bn` | নতুন chat/AI-তে paste করার ready prompt। `--mode continue / handover / review`, `--out file.md` |
| `skills` / `skills --name qa-engineer` | Specialist skill catalog |
| `skills --sources` / `skills --sources --category testing` | ২৫টি category-তে ~২৭,০০০ public third-party skill-এর curated map, RAR role ও framework domain সহ |
| `framework` / `framework --section 10` / `framework --domain 14` | Central Engineering Framework-এর section ও domain দেখা ও print করা |

### Dashboard

| Command | কাজ |
|---|---|
| `report --html report.html` | এক project-এর HTML report: health ring, diagnostics ও fix, task timeline, validation evidence |
| `portfolio --register` | Project-কে local registry-তে যোগ (`~/.rar-os/projects.json`) |
| `portfolio` / `portfolio --html rar-dashboard.html` | সব registered project-এর Command Center — terminal-এ বা HTML-এ |

HTML file সবসময় নতুন নামে তৈরি হয়, পুরোনো file overwrite করে না। এগুলো local snapshot; কোথাও upload হয় না।

### Output style

Terminal-এ command সুন্দর colour view দেখায়; pipe বা script-এ আগের মতো JSON দেয়। জোর করে বদলাতে subcommand-এর **আগে** `--format pretty` বা `--format json` দিন। `NO_COLOR=1` colour বন্ধ করে; পুরোনো Windows console-এ symbol স্বয়ংক্রিয়ভাবে ASCII হয়ে যায়।

```powershell
python rar.py --root "C:/Projects/PROJECT" --format json doctor > health.json
```

### Health score কীভাবে হিসাব হয়

প্রতিটি check-এর একটি weight আছে (যেমন manifest ও secret scan 3, AGENTS.md ও validation evidence 2, CI workflow 1)। PASS পুরো weight পায়, WARN অর্ধেক, FAIL শূন্য; INFO (যেমন active task) গোনা হয় না। Grade: A ≥ 90 · B ≥ 75 · C ≥ 60 · D ≥ 40 · F।

| Check | কী দেখে |
|---|---|
| Python runtime · Git repository root · Task branch · Clean worktree | পরিবেশ ও Git অবস্থা |
| Project manifest · AGENTS.md · PROJECT_STATE.md · PROTOCOL.md · Engineering framework | RAR OS ঠিকমতো বসানো আছে কি না |
| Template sync | Central kit-এর update বা conflict আছে কি না |
| Active task (INFO) · Validation configured · Validation evidence | কাজ ও test-এর প্রমাণ |
| Remote CI workflow · `.env` ignored · Secret scan | Remote check ও secret সুরক্ষা |

<a id="universal-ai-usage-optimization"></a>
### Universal AI Usage Optimization

**Focused Work → Validate → Checkpoint → Handover → Resume**

সব AI-এর জন্য [Usage Optimization Protocol](template/.rar-ai/USAGE_OPTIMIZATION.md) অনুসরণ করুন। প্রাসঙ্গিক file পড়ুন, safe কাজ batch করুন, একই approval/test পুনরাবৃত্তি নয়, task অনুযায়ী model/effort বাছুন। বাধ্যতামূলক platform approval ও production safeguards অক্ষত থাকবে।

| Usage used | করণীয় |
|---|---|
| 50% | Usage monitor; scope সীমিত রাখুন |
| 70% | বর্তমান task ও validation priority |
| 85% | Safe checkpoint প্রস্তুত করুন (`checkpoint`) |
| 95% | নতুন বড় task নয়; handover (`prompt --mode handover`) |

এই threshold RAR OS-এর planning policy, provider-এর official limit নয়। New chat context ছোট করে; quota reset করে না।

> **Focused execution:** স্পষ্ট task পেলে safe in-scope কাজ ও focused test সরাসরি করুন। অপ্রয়োজনীয় approval, repeated audit, polling ও chat replay নয়। বাধ্যতামূলক platform approval bypass নয়। Production/financial write-এর scope-specific authorization বজায় রাখুন। বিস্তারিত: [Efficient execution protocol](template/.rar-ai/PROTOCOL.md#efficient-execution--mandatory)।

> Existing project-এর code, state বা production database স্বয়ংক্রিয়ভাবে update হয় না। Central kit-এর version এবং আপনার application-এর version আলাদা।

---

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

Quick links: [Working protocol](template/.rar-ai/PROTOCOL.md) · [Universal prompts](template/.rar-ai/PROMPTS.md) · [Design guide](template/.rar-ai/DESIGN_GUIDE.md) · [Role playbook](template/.rar-ai/ROLE_PLAYBOOK.md)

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

১৩টি role-এর বাইরে কিছু লাগলে [`SKILL_SOURCES.md`](template/.rar-ai/SKILL_SOURCES.md) দেখুন। এখানে public directory [SkillsClaude](https://skillsclaude.org/categories)-এর ২৫টি category (Automation, Backend, Web & Frontend, AI & ML, DevOps, Security, Testing, Docs, Finance, Compliance ইত্যাদি, মোট প্রায় ২৭,০০০ skill) কোন RAR role ও Engineering Framework domain-এর সাথে মেলে তা দেওয়া আছে।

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

Resource review 2026-11-27: public pages and GitHub READMEs reviewed; FeralUI direct fetch denied (403), indexed description inspected; third-party packages not installed or runtime-tested. See [Design Guide](template/.rar-ai/DESIGN_GUIDE.md) for selection and palette details. External documentation may change.

### Color inspiration — not automatic project defaults

![RAR AI Project OS — 12 UI color palettes](docs/assets/palette-gallery.svg)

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

See [Multi-AI resource guide](docs/v3/MULTI_AI_RESOURCE_ENGINE.md) and
[focused acceptance evidence and limitations](docs/v3/MULTI_AI_DRAFT_ACCEPTANCE.md).
Provider execution is never automatic; recommendations are advisory.

<a id="versions"></a>
## C10. Version history

| Version | Date | Highlights |
|---|---|---|
| [v3.3.0 — Review Evidence & Agent Setup](docs/releases/v3.3.0.md) | 2026-12-23 | Claude Code setup review and rule-loading fix, security triage and owner review evidence, Python/Node starter staging, UI design standard, Command Center motion |
| [v3.2.0 — System Design Review](docs/releases/v3.2.0.md) | 2026-12-20 | 25 architecture concepts, CLI, decision log, Command Center, Architect routing and pilot fixes |
| [v3.1.0 — Intelligent Engineering Studio](docs/releases/v3.1.0.md) | 2026-12-14 | Performance Audit & Readiness Engine, RAR Design Studio registry, AI Intelligence review, 12 motion patterns, task-aware Find Skills, documentation coverage map |
| [v3.0.0](docs/releases/v3.0.0.md) | 2026-12-09 | Engineering Command Center, roadmap DAG, Multi-AI resources, Design Craft, MIT license |
| [v2.4.0](docs/releases/v2.4.0.md) | 2026-12-04 | Design taste, interaction rules, optional Playwright capture and QA integration |
| [v2.3.0](docs/releases/v2.3.0.md) | 2026-12-03 | 31-technique performance playbook, standalone master prompt, Speed Engineer skills and regression coverage |
| [v2.2.0](docs/releases/v2.2.0.md) | 2026-12-01 | External skill sources: curated map of the SkillsClaude directory, `skills --sources`, safe adoption checklist |
| [v2.1.0](docs/releases/v2.1.0.md) | 2026-12-01 | Central Engineering Framework installed in every project, `framework` command, doctor check, prompt rule |
| [v2.0.1](docs/releases/v2.0.1.md) | 2026-11-30 | README reorganized into Quick Start + Part A/B/C, full CLI reference, v2 steps in the Bangla guide |
| [v2.0.0 — Mission Control](docs/releases/v2.0.0.md) | 2026-11-30 | Health score, secret scan, task timeline, AI prompts, skill catalog, HTML report, redesigned Command Center, terminal UI, macOS + Python 3.13 CI, release zip + checksum |
| [v1.0.0 — Hybrid Engineering Platform](docs/releases/v1.0.0.md) | 2026-11-28 | First formal version: adopt, sync, task contracts, context, checkpoint, validation evidence, release preview, portfolio, CI and release workflow |

The release workflow stays held; changing `VERSION` on `main` does not publish a release. Each publication needs an explicit owner action recorded in the release gate. See [release gate](docs/v3/RELEASE_GATE.json) and [CHANGELOG.md](CHANGELOG.md).

---

<div align="center">

Maintainer: [ruhulaminrevens](https://github.com/ruhulaminrevens) · Licensed under [MIT](LICENSE) · RAR AI Project OS v3.3.0

</div>
