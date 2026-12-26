<div align="center">

# RAR AI Project OS

**একই Project · যেকোনো AI · যেকোনো Device**

<img alt="Version 3.3.0" src="https://img.shields.io/badge/version-3.3.0-5eead4?style=flat-square">
<img alt="Python 3.11 to 3.13" src="https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-818cf8?style=flat-square">
<img alt="Zero dependencies" src="https://img.shields.io/badge/dependencies-0-34d399?style=flat-square">
<img alt="Windows, macOS, Linux" src="https://img.shields.io/badge/OS-Windows%20%7C%20macOS%20%7C%20Linux-334155?style=flat-square">
<img alt="Validation workflow" src="https://github.com/ruhulaminrevens/RAR-AI-Project-OS/actions/workflows/validate.yml/badge.svg">

[Quick Start](#quick-start) · [Agent Workflow](#agent-workflow) · [Commands](#commands) · [Safety](#safety) · [Docs](#docs)

</div>

ChatGPT, Claude, Gemini, Codex, DeepSeek বা অন্য যেকোনো AI দিয়ে software project নিরাপদে **শুরু, continue ও handover** করার system। Project-এর নিয়ম, task আর checkpoint থাকে আপনার নিজের Git repository-তে, chat history-তে নয়।

## কী পাবেন

| | |
|---|---|
| **এক standard** | [Engineering Framework](template/.rar-ai/ENGINEERING_FRAMEWORK.md): ২০টি domain, Definition of Done, completion report |
| **Role skills** | Architect, Tech Lead, QA, Security, UI/UX-সহ ১৩টি specialist |
| **Continuity** | Task contract, checkpoint, যেকোনো AI-এর জন্য ready prompt (English বা বাংলা) |
| **Health ও safety** | Project health score, secret scan, build exposure scan |
| **সহজ setup** | শুধু Python ও Git। `pip install`, server বা API key লাগে না |

## দুই repository

| Repository | কী থাকে |
|---|---|
| **RAR AI Project OS** (এটি) | Reusable নিয়ম, template, skill ও CLI |
| **আপনার project** | Actual code, project brief, task, decision ও checkpoint |

```mermaid
flowchart LR
    A["RAR OS"] -->|"adopt / sync"| B[("আপনার<br/>project repo")]
    B <--> C["যেকোনো AI<br/>যেকোনো device"]
    C --> D["Test → Checkpoint<br/>→ Commit + Push"]
    D --> B
```

<a id="quick-start"></a>
## Quick Start

**লাগবে:** Git এবং Python 3.11–3.13।

**১. একবার PC-তে আনুন**

```powershell
git clone https://github.com/ruhulaminrevens/RAR-AI-Project-OS.git C:/AI/RAR-AI-Project-OS
cd C:/AI/RAR-AI-Project-OS
python rar.py --version
```

স্থির version চাইলে [latest release](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases/latest)-এর tag নিন, যেমন `git switch --detach v3.3.0`। `main`-এ এখনো release না হওয়া পরিবর্তন থাকতে পারে ([Unreleased](CHANGELOG.md))।

**২. আপনার project-এ বসান** (project-এ uncommitted কাজ থাকলে আগে save করুন)

```powershell
git -C "C:/Projects/PROJECT" switch -c ai/setup-rar-os
python rar.py --root "C:/Projects/PROJECT" adopt --profile static-web          # preview
python rar.py --root "C:/Projects/PROJECT" adopt --profile static-web --apply  # apply
```

Profile: `generic` · `python` · `node` · `php` · `wordpress` · `flutter` · `static-web` · `supabase-pwa` · `excel-mis` · `financial-tally`। বেশি ঝুঁকির project-এ `--risk high` বা `critical` দিন।

**৩. অবস্থা দেখুন**

```powershell
python rar.py --root "C:/Projects/PROJECT" doctor
```

`doctor` score (0–100), grade ও পরের করণীয় দেখায়। macOS/Linux-এ একই command, শুধু path বদলান।

<a id="agent-workflow"></a>
## Agent Workflow — Existing & Future Projects

AI agent-কে **একবার** এই prompt দিন:

```text
CENTRAL FRAMEWORK: https://github.com/ruhulaminrevens/RAR-AI-Project-OS
WORKING PROJECT: [আপনার project-এর GitHub URL]

Act as my Principal Software Engineer. Continue the existing project; do not rebuild it.
Verify the repo, branch and HEAD. Adopt or preview-sync the latest stable RAR OS release
on a task branch without overwriting local edits. Make the smallest safe change, run the
relevant tests, record evidence and checkpoint. No merge, deploy or release without my approval.
```

তারপর প্রতিদিন:

```text
Continue from the latest verified checkpoint.
Task: [আপনার কাজ]
```

[পূর্ণ prompt ও release channel →](docs/AGENT_WORKFLOW.md)

<a id="commands"></a>
## Commands

`python rar.py --root "<project>" <command>`

| Command | কাজ |
|---|---|
| `adopt` · `sync --preview` | Framework বসানো ও update করা |
| `doctor` · `health --min-score 80` | Health report ও CI gate |
| `scan` | Tracked file-এ secret খোঁজা |
| `exposure --dir dist` | Build folder-এ source map, secret ও debug code খোঁজা |
| `validate` → `validate --run` | Test preview ও run |
| `task-start` · `checkpoint` · `tasks` | কাজের record |
| `prompt --ai claude --lang bn` | নতুন chat বা AI-এর জন্য handover prompt |
| `decision --input decision.json` | [Decision Intelligence](docs/DECISION_INTELLIGENCE.md): option selection and improvement review |
| `report --html report.html` | HTML health report |
| `system-design` · `claude-code` · `performance audit` | Architecture, Claude Code setup ও performance review |

[সব command →](docs/CLI.md) অথবা `python rar.py --help`

<a id="safety"></a>
## Safety

- লেখার command আগে preview দেখায়। CLI কখনো commit, push, merge বা deploy করে না।
- `main`-এ সরাসরি কাজ নয়; এক branch-এ এক সময়ে এক writer।
- Password, API key, `.env` বা customer data কখনো AI chat বা GitHub-এ দেবেন না।
- Device বদলানোর আগে **Commit → Push → Verify**।
- Test না চালালে PASS নয়।
- `doctor`, `scan` ও `exposure` সহায়ক check; security বা production readiness-এর প্রমাণ নয়।

<a id="docs"></a>
## Docs

| Guide | কার জন্য |
|---|---|
| [সহজ বাংলা নির্দেশিকা](docs/GUIDE_BN.md) | Coding expert না হলেও: setup, Office ↔ Home PC, phone, নতুন AI |
| [Agent Workflow](docs/AGENT_WORKFLOW.md) | Owner ও coding agent |
| [CLI Reference](docs/CLI.md) | সব command ও health score |
| [Technical Reference](docs/REFERENCE.md) | Architecture, skills, design, testing, FAQ |
| [Prompts](template/.rar-ai/PROMPTS.md) · [Protocol](template/.rar-ai/PROTOCOL.md) · [Design Guide](template/.rar-ai/DESIGN_GUIDE.md) | Copy-paste prompt ও নিয়ম; 12 reusable motion patterns |
| [Performance](docs/PERFORMANCE_ENGINE.md) · [Claude Code](docs/CLAUDE_CODE.md) · [AI Intelligence](docs/AI_INTELLIGENCE.md) · [Review evidence](docs/REVIEW_EVIDENCE.md) | নির্দিষ্ট বিষয় |

## Project

[Releases](https://github.com/ruhulaminrevens/RAR-AI-Project-OS/releases) · [Changelog](CHANGELOG.md) · [Upgrade guide](docs/v3/MIGRATION_GUIDE.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT License](LICENSE) · Maintainer: [ruhulaminrevens](https://github.com/ruhulaminrevens)
