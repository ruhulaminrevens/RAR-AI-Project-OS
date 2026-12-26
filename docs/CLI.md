# RAR OS — CLI Reference

[← README](../README.md) · [Agent Workflow](AGENT_WORKFLOW.md) · [বাংলা Guide](GUIDE_BN.md) · [CLI](CLI.md) · [Reference](REFERENCE.md)

---

<a id="cli"></a>
# Part B — CLI Reference

সব command central kit folder থেকে চলে: `python rar.py --root "<project>" <command>`। প্রতিটি লেখার command আগে preview দেখায়; CLI কখনো commit, push, merge বা deploy করে না। পূর্ণ বিবরণ: [Hybrid Platform guide](HYBRID_PLATFORM.md)।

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
| `decision --input decision.json` | Structured low-risk advisory selection and improvement review; no authorization. [Contract](DECISION_INTELLIGENCE.md) |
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

সব AI-এর জন্য [Usage Optimization Protocol](../template/.rar-ai/USAGE_OPTIMIZATION.md) অনুসরণ করুন। প্রাসঙ্গিক file পড়ুন, safe কাজ batch করুন, একই approval/test পুনরাবৃত্তি নয়, task অনুযায়ী model/effort বাছুন। বাধ্যতামূলক platform approval ও production safeguards অক্ষত থাকবে।

| Usage used | করণীয় |
|---|---|
| 50% | Usage monitor; scope সীমিত রাখুন |
| 70% | বর্তমান task ও validation priority |
| 85% | Safe checkpoint প্রস্তুত করুন (`checkpoint`) |
| 95% | নতুন বড় task নয়; handover (`prompt --mode handover`) |

এই threshold RAR OS-এর planning policy, provider-এর official limit নয়। New chat context ছোট করে; quota reset করে না।

> **Focused execution:** স্পষ্ট task পেলে safe in-scope কাজ ও focused test সরাসরি করুন। অপ্রয়োজনীয় approval, repeated audit, polling ও chat replay নয়। বাধ্যতামূলক platform approval bypass নয়। Production/financial write-এর scope-specific authorization বজায় রাখুন। বিস্তারিত: [Efficient execution protocol](../template/.rar-ai/PROTOCOL.md#efficient-execution--mandatory)।

> Existing project-এর code, state বা production database স্বয়ংক্রিয়ভাবে update হয় না। Central kit-এর version এবং আপনার application-এর version আলাদা।
