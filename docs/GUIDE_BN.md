# RAR OS — সহজ বাংলা নির্দেশিকা

[← README](../README.md) · [Agent Workflow](AGENT_WORKFLOW.md) · [বাংলা Guide](GUIDE_BN.md) · [CLI](CLI.md) · [Reference](REFERENCE.md)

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
