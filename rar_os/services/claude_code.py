"""Read-only review of a project's tracked Claude Code setup (Engineering Framework domain 12).

Configuration values are never printed: findings carry a path, a line or a key name only.
"""
import json
import re
from pathlib import PurePosixPath

from ..core.git import state
from ..core.paths import Stop, safe_path
from . import quality

MAX_BYTES = 256 * 1024
MAX_FINDINGS = 25
MAX_LINES = 200          # per instruction file
MAX_SKILL_LINES = 500
MAX_DESCRIPTION = 1536   # skill listing truncates after this
MAX_HOPS = 4             # nested @imports
CHECKS = (
    ("CC-01", "Entry point loads"),
    ("CC-02", "Instruction size"),
    ("CC-03", "Imports resolve"),
    ("CC-04", "Rules are path-scoped"),
    ("CC-05", "Skill triggers"),
    ("CC-06", "Least-privilege skills and agents"),
    ("CC-07", "Permission settings"),
    ("CC-08", "Hooks reviewed"),
    ("CC-09", "MCP servers"),
    ("CC-10", "Personal files stay local"),
    ("CC-11", "Verification command"),
)
NOTE = ("Static review of tracked files only. It does not start Claude Code, run hooks or MCP servers, "
        "or read user and managed settings. PASS is not evidence that instructions are followed.")
EXAMPLE = ".rar-ai/claude-settings.example.json"
VENDORED = {"node_modules", "vendor", "third_party"}
TRIGGER = re.compile(r"\b(use|invoke|trigger|run)\s+(this|when|whenever|for|to|before|after|if|proactively)\b|\bwhen\b|যখন", re.I)
BROAD_SHELL = re.compile(r"(?<![\w(])(?:Bash|PowerShell)(?:\((?::?\*)\)|(?![\w(]))")
BROAD_ALLOW = re.compile(r"\*|(?:Bash|PowerShell)(?:\(:?\*\))?")
TEST_COMMAND = re.compile(r"\b(unittest|pytest|phpunit|composer test|(?:npm|pnpm|yarn|bun)(?: run)? test|npx playwright|"
                          r"node --test|flutter test|dart test|go test|cargo test|make test|dotnet test|"
                          r"gradlew? test|mvn test|validate --run)\b", re.I)
SECRET_KEY = re.compile(r"token|secret|passw|api[_-]?key|authorization|credential", re.I)
SECRET_VALUE = re.compile(r"\b(?:gh[pousr]_|github_pat_|sk-|xox[abprs]-)[A-Za-z0-9_-]{12,}|"
                          r"[?&](?:token|key|api[_-]?key|secret|access_token)=(?!\$\{)[^&\s]{6,}")


def frontmatter(text):
    """Top-level YAML keys as strings; enough for the fields reviewed here, not a YAML parser."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    for end, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            break
    else:
        return None, text
    data, key = {}, None
    for line in lines[1:end]:
        found = re.match(r"([A-Za-z][\w-]*):(?:\s+(.*))?$", line)
        if found:
            key = found[1]
            value = (found[2] or "").strip()
            data[key] = "" if re.fullmatch(r"[>|][+-]?", value) else value.strip("\"'")
        elif key and line.strip() and not line.lstrip().startswith("#"):
            data[key] = (data[key] + " " + re.sub(r"^\s*-\s+", "", line).strip().strip("\"'")).strip()
    return data, "\n".join(lines[end + 1:])


def imports(text):
    """@path imports outside code spans, fences and HTML comments."""
    text = re.sub(r"(?ms)^\s*(```+|~~~+).*?^\s*\1\s*$", "", text)
    text = re.sub(r"(?s)<!--.*?-->", "", text)
    text = re.sub(r"(`+).+?\1", "", text)
    rows = []
    for raw in re.findall(r"(?:^|(?<=\s))@((?:\\ |\S)+)", text):
        path = raw.replace("\\ ", " ").rstrip(".,;:)")
        if "/" in path or "\\" in path or re.search(r"\.\w+$", path):
            rows.append(path)
    return rows


class Review:
    def __init__(self, root):
        self.root = root
        self.paths = [p for p in quality.tracked(root) if not VENDORED.intersection(p.split("/"))]
        self.known = set(self.paths)
        self.rows = {key: {"id": key, "name": name, "status": "NOT_APPLICABLE", "findings": [], "omitted": 0}
                     for key, name in CHECKS}
        self.cache = {}

    def note(self, key, status, detail="", path=""):
        row = self.rows[key]
        rank = ("NOT_APPLICABLE", "PASS", "REVIEW", "FAIL")
        row["status"] = max(row["status"], status, key=rank.index)
        if detail:
            row["findings"].append({"severity": status, "path": path, "detail": detail})

    def read(self, rel):
        """None when a file is unreadable or too large; callers report it."""
        if rel not in self.cache:
            try:
                path = safe_path(self.root, rel)
                data = path.read_bytes() if path.stat().st_size <= MAX_BYTES else None
                self.cache[rel] = None if data is None else data.decode("utf-8", errors="replace")
            except (Stop, OSError):
                self.cache[rel] = None
        return self.cache[rel]

    def text(self, key, rel):
        text = self.read(rel)
        if text is None:
            self.note(key, "REVIEW", "not reviewed: missing, linked or over the size limit", rel)
        return text

    def matching(self, pattern):
        return [p for p in self.paths if re.search(pattern, p)]


def resolve(base, target):
    """Project-relative path of an import, or None when it leaves the project."""
    if target.startswith(("/", "~")) or re.match(r"[A-Za-z]:", target):
        return None
    parts = list(PurePosixPath(base).parent.parts)
    for part in target.split("/"):
        if part == "..":
            if not parts:
                return None
            parts.pop()
        elif part not in ("", "."):
            parts.append(part)
    return "/".join(parts)


def follow(r, start):
    """Return every tracked file loaded through start; report broken imports once."""
    loaded, queue = {start}, [(start, 0)]
    while queue:
        rel, hops = queue.pop(0)
        for target in imports(r.read(rel) or ""):
            r.note("CC-03", "PASS")
            if "\\" in target:
                r.note("CC-03", "FAIL", "import uses backslashes and is not loaded; use forward slashes", rel)
                continue
            dest = resolve(rel, target)
            if dest is None:
                r.note("CC-03", "REVIEW", "import leaves the project; it needs separate approval on each machine", rel)
            elif dest not in r.known:
                r.note("CC-03", "FAIL", f"import target is not a tracked file: {dest}", rel)
            elif hops >= MAX_HOPS:
                r.note("CC-03", "FAIL", f"import is deeper than {MAX_HOPS} hops and is not loaded: {dest}", rel)
            elif dest not in loaded:
                loaded.add(dest)
                queue.append((dest, hops + 1))
    return loaded


def instructions(r):
    entries = r.matching(r"(^|/)(CLAUDE|AGENTS)\.md$")
    folders = {}
    for rel in entries:
        folder = str(PurePosixPath(rel).parent)
        folder = str(PurePosixPath(folder).parent) if PurePosixPath(folder).name == ".claude" else folder
        folders.setdefault(folder, []).append(rel)
    if "." not in folders:
        r.note("CC-01", "FAIL", "no CLAUDE.md or AGENTS.md at the project root")
    loaded = set()
    for folder in sorted(folders):
        claude = [p for p in folders[folder] if p.endswith("CLAUDE.md")]
        agents = [p for p in folders[folder] if p.endswith("AGENTS.md")]
        reached = set().union(*(follow(r, p) for p in claude or agents))
        loaded |= reached
        r.note("CC-01", "PASS")
        for rel in agents if claude else ():
            if rel not in reached:
                r.note("CC-01", "FAIL", f"CLAUDE.md hides this file from Claude Code; add an @{PurePosixPath(rel).name} "
                       "import instead of asking Claude to read it", rel)
    verified = False
    for rel in sorted(loaded):
        text = r.text("CC-02", rel)
        if text is None:
            continue
        count = len(text.splitlines())
        r.note("CC-02", "PASS")
        if count > MAX_LINES:
            r.note("CC-02", "REVIEW", f"{count} lines load every session; target is {MAX_LINES}. "
                   "Move part-specific text to path-scoped rules or skills", rel)
        verified = verified or bool(TEST_COMMAND.search(text))
    if loaded:
        r.note("CC-11", "PASS" if verified else "REVIEW",
               "" if verified else "no test command found in loaded instructions; add the exact command and how to read its result")


def rules(r):
    for rel in r.matching(r"(^|/)\.claude/rules/.+\.md$"):
        text = r.text("CC-04", rel)
        if text is None:
            continue
        meta, _ = frontmatter(text)
        scoped = bool((meta or {}).get("paths"))
        r.note("CC-04", "PASS" if scoped else "REVIEW",
               "" if scoped else "no paths field, so it loads every session; confirm it applies everywhere", rel)


def skills(r):
    for rel in r.matching(r"(^|/)\.claude/(skills/.+/SKILL|commands/.+)\.md$"):
        text = r.text("CC-05", rel)
        if text is None:
            continue
        meta, body = frontmatter(text)
        meta = meta or {}
        about = " ".join(filter(None, (meta.get("description"), meta.get("when_to_use"))))
        r.note("CC-05", "PASS")
        if meta.get("disable-model-invocation", "").lower() != "true":
            if not about:
                r.note("CC-05", "REVIEW", "no description; Claude cannot tell when to use it", rel)
            elif not TRIGGER.search(about):
                r.note("CC-05", "REVIEW", "description says what it does, not when to use it", rel)
        if len(about) > MAX_DESCRIPTION:
            r.note("CC-05", "REVIEW", f"description is cut after {MAX_DESCRIPTION} characters", rel)
        if len(body.splitlines()) > MAX_SKILL_LINES:
            r.note("CC-05", "REVIEW", f"over {MAX_SKILL_LINES} lines; move reference material to separate files", rel)
        r.note("CC-06", "PASS")
        if BROAD_SHELL.search(meta.get("allowed-tools", "")):
            r.note("CC-06", "FAIL", "allowed-tools approves every shell command without a prompt", rel)


def agents(r):
    for rel in r.matching(r"(^|/)\.claude/agents/.+\.md$"):
        text = r.text("CC-06", rel)
        if text is None:
            continue
        meta, _ = frontmatter(text)
        meta = meta or {}
        r.note("CC-06", "PASS")
        if not meta.get("name") or not meta.get("description"):
            r.note("CC-06", "FAIL", "agent needs name and description", rel)
        if meta.get("permissionMode") == "bypassPermissions":
            r.note("CC-06", "FAIL", "agent skips permission prompts", rel)
        if not meta.get("tools"):
            r.note("CC-06", "REVIEW", "no tools list, so it inherits every tool", rel)


def load_json(r, key, rel):
    text = r.text(key, rel)
    if text is None:
        return None
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if not isinstance(data, dict):
        r.note(key, "FAIL", "not a valid JSON object", rel)
        return None
    return data


def strings(value):
    return [x for x in value if isinstance(x, str)] if isinstance(value, list) else []


def settings(r):
    rel = ".claude/settings.json"
    if rel not in r.known:
        r.note("CC-07", "REVIEW", f"no shared settings; review {EXAMPLE} and adopt what fits")
        return
    data = load_json(r, "CC-07", rel)
    if data is None:
        return
    r.note("CC-07", "PASS")
    permissions = data.get("permissions")
    permissions = permissions if isinstance(permissions, dict) else {}
    if permissions.get("defaultMode") == "bypassPermissions":
        r.note("CC-07", "FAIL", "defaultMode skips permission prompts", rel)
    if any(BROAD_ALLOW.fullmatch(x.strip()) for x in strings(permissions.get("allow"))):
        r.note("CC-07", "FAIL", "allow list approves every shell command or tool", rel)
    if not any(x.startswith("Read(") and ".env" in x and "(!" not in x for x in strings(permissions.get("deny"))):
        r.note("CC-07", "REVIEW", "no Read deny rule for .env files", rel)
    if data.get("enableAllProjectMcpServers") is True:
        r.note("CC-09", "REVIEW", "approves every project MCP server, including ones added later", rel)
    hooks = data.get("hooks")
    if isinstance(hooks, dict) and hooks:
        names = [x for x in sorted(hooks) if re.fullmatch(r"[A-Za-z]{1,40}", x)]
        r.note("CC-08", "REVIEW", "hooks run commands automatically; review each one: " + ", ".join(names), rel)


def mcp(r):
    rel = ".mcp.json"
    if rel not in r.known:
        return
    data = load_json(r, "CC-09", rel)
    if data is None:
        return
    r.note("CC-09", "PASS")
    servers = data.get("mcpServers")
    for name, server in sorted(servers.items()) if isinstance(servers, dict) else ():
        if not isinstance(server, dict):
            r.note("CC-09", "FAIL", "server entry is not an object", rel)
            continue
        label = name if re.fullmatch(r"[\w.-]{1,64}", name) else "(unnamed)"
        inline = bool(SECRET_VALUE.search(json.dumps(server)))
        for group in ("env", "headers"):
            values = server.get(group)
            for key, value in values.items() if isinstance(values, dict) else ():
                inline = inline or bool(SECRET_KEY.search(key) and isinstance(value, str) and value and "${" not in value)
        if inline:
            r.note("CC-09", "FAIL", f"{label}: credential written in the file; use ${{VARIABLE}}", rel)
        command = PurePosixPath(str(server.get("command", "")).replace("\\", "/")).name.lower()
        if command.split(".")[0] in ("npx", "bunx", "uvx", "pnpx"):
            package = next((x for x in strings(server.get("args")) if not x.startswith("-")), "")
            if not re.search(r"(?:.@|==)v?\d", package):
                r.note("CC-09", "REVIEW", f"{label}: package version is not pinned", rel)


def personal(r):
    r.note("CC-10", "PASS")
    for rel in r.matching(r"(^|/)(CLAUDE\.local\.md|\.claude/settings\.local\.json)$"):
        r.note("CC-10", "FAIL", "personal file is committed; untrack it and add it to .gitignore", rel)


def inspect(root):
    observed = state(root)
    r = Review(root)
    for step in (instructions, rules, skills, agents, settings, mcp, personal):
        step(r)
    rows = list(r.rows.values())
    for row in rows:
        row["findings"].sort(key=lambda x: x["severity"] != "FAIL")
        row["omitted"] = max(0, len(row["findings"]) - MAX_FINDINGS)
        del row["findings"][MAX_FINDINGS:]
    found = {row["status"] for row in rows}
    return {"schema": 1, "kind": "RAR_CLAUDE_CODE_REVIEW", "execution": "STATIC_ONLY",
            "status": "FAIL" if "FAIL" in found else "REVIEW" if "REVIEW" in found else "PASS",
            "head": observed["head"], "dirty": observed["dirty"], "checks": rows,
            "note": NOTE, "writes": False, "network": False}


def markdown(report):
    lines = ["# Claude Code setup review", "",
             f"**{report['status']}** · revision `{report['head']}` · "
             f"{'dirty' if report['dirty'] else 'clean'} working tree", "", report["note"], "",
             "| Check | Status | Findings |", "|---|---|---|"]
    for row in report["checks"]:
        notes = [(f"`{x['path']}` " if x["path"] else "") + x["detail"] for x in row["findings"]]
        if row["omitted"]:
            notes.append(f"{row['omitted']} more")
        lines.append(f"| {row['id']} {row['name']} | {row['status']} | "
                     f"{'<br>'.join(n.replace('|', chr(92) + '|') for n in notes) or '—'} |")
    return "\n".join(lines)
