"""Evidence-bound performance audit and readiness engine (RAR Performance Intelligence).

Static detection is a hint, never proof: a technique counts as VERIFIED only with
current test evidence or a current passing benchmark receipt. Read-only except an
explicitly previewed benchmark run (local receipt in Git metadata) and an
explicitly previewed report file. No network, installs, provider calls,
production access or load tests.
"""
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
import time
from datetime import datetime, timezone

from ..core.git import git, state, require_branch
from ..core.paths import Stop, safe_path, linked
from ..core.runner import run_trusted
from .benchmark import environment
from .context import sensitive

CONFIG = ".rar-ai/performance.json"
ID = re.compile(r"PERF-(0[1-9]|[12][0-9]|3[01])")
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,47}")
RECEIPT = re.compile(r"[0-9]{8}T[0-9]{6}Z-[a-z0-9][a-z0-9-]{0,47}\.json")
SHA = re.compile(r"[0-9a-f]{40}")
SHELLS = {"cmd", "cmd.exe", "powershell", "powershell.exe", "pwsh", "pwsh.exe",
          "bash", "sh", "zsh", "fish", "dash", "ksh", "csh", "tcsh"}
MAX_CONFIG = 65536
MAX_SCAN_FILES = 3000
MAX_FILE = 262144
MAX_TOTAL = 24 * 1024 * 1024
MAX_RECEIPTS = 500
MAX_LOCATIONS = 20
SKIP_DIRS = {"node_modules", "vendor", "dist", "build", ".next", ".nuxt", "coverage",
             "__pycache__", ".rar-ai", ".agents", ".claude", "out", ".venv", "venv", "target"}
TEXT = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro", ".html",
        ".htm", ".css", ".scss", ".php", ".py", ".dart", ".sql", ".json", ".toml", ".yaml",
        ".yml", ".conf", ".rb", ".go", ".java", ".kt", ".cs", ".prisma", ".twig", ".ini"}
TEST = re.compile(r"(^|/)(tests?|__tests__|spec|e2e|integration_test)/|(^|/)test_[^/]+$|[._-](test|spec)\.[a-z]+$", re.I)

# (slug, traits any-of, conditional, impact, effort, risk, implementation signal regex)
# conditional: consider only when a signal or the owner shows a measured need.
T = [
    ("skeleton-loading", {"web", "spa", "mobile"}, False, 2, 1, 1, r"skeleton|aria-busy"),
    ("modern-image-formats", {"images"}, False, 3, 1, 1, r"\.(webp|avif)\b|<picture|image/avif"),
    ("api-request-deduplication", {"spa"}, False, 2, 2, 2, r"@tanstack/(react-|vue-)?query|react-query|\bswr\b|dedup|in-?flight"),
    ("search-debouncing", {"web", "spa"}, True, 2, 1, 1, r"debounce"),
    ("pagination", {"api", "db"}, False, 3, 2, 2, r"\b(paginat\w*|per_page|page_size|pageSize|cursor|offset)\b"),
    ("cdn-integration", {"web"}, True, 2, 2, 2, r"\bcdn\b|cloudfront|fastly|cloudflare"),
    ("background-job-queues", {"api"}, True, 3, 3, 3, r"\b(celery|bullmq|sidekiq|wp_schedule_event|queue)\b"),
    ("fix-n-plus-one-queries", {"db"}, False, 3, 2, 2, r"select_related|prefetch_related|joinedload|selectinload|dataloader|eager"),
    ("response-compression", {"api"}, False, 2, 1, 1, r"\b(gzip|brotli|deflate)\b|compression\("),
    ("redis-caching", {"api"}, True, 2, 3, 3, r"\bredis\b"),
    ("dependency-optimization", {"deps"}, False, 1, 2, 2, None),
    ("api-timeouts", {"api", "spa", "ai"}, False, 3, 1, 1, r"timeout|AbortController|AbortSignal\.timeout"),
    ("ai-response-streaming", {"ai"}, False, 2, 2, 2, r"stream\s*[:=]\s*true|stream=True|text/event-stream|ReadableStream"),
    ("optimistic-ui-updates", {"spa"}, True, 1, 2, 3, r"optimistic|onMutate"),
    ("lazy-loading", {"web", "spa", "mobile"}, False, 2, 1, 1, r"loading=[\"']lazy|React\.lazy|defineAsyncComponent|\bimport\(\s*[\"'`]"),
    ("parallel-requests", {"api", "spa"}, False, 2, 2, 2, r"Promise\.all(Settled)?|asyncio\.gather|ThreadPoolExecutor|Future\.wait"),
    ("database-indexing", {"db"}, False, 3, 2, 3, r"CREATE\s+(UNIQUE\s+)?INDEX|index\s*=\s*True|@@index|add_index|\bKEY\s+`?\w+`?\s*\("),
    ("opentelemetry", {"api"}, True, 1, 2, 2, r"opentelemetry"),
    ("server-location-optimization", {"api"}, True, 1, 3, 3, None),
    ("ssr-or-build-time-rendering", {"spa"}, True, 2, 3, 2, r"getServerSideProps|getStaticProps|generateStaticParams|renderToString|prerender"),
    ("third-party-script-optimization", {"web"}, True, 2, 1, 2, r"<script[^>]*\b(async|defer)\b[^>]*src=[\"']https?://|<script[^>]*src=[\"']https?://[^>]*\b(async|defer)\b"),
    ("javascript-code-splitting", {"spa"}, False, 2, 2, 2, r"\bimport\(\s*[\"'`]|React\.lazy|manualChunks|splitChunks"),
    ("list-virtualization", {"spa"}, True, 2, 2, 2, r"react-window|react-virtualized|@tanstack/(react-|vue-)?virtual|virtual-scroll"),
    ("selective-database-queries", {"db"}, False, 2, 1, 2, r"\bSELECT\s+(?!\*)[A-Za-z_`\"]|\.only\(|\.values\(|select\s*:\s*\{"),
    ("database-connection-pooling", {"db"}, True, 2, 2, 3, r"createPool|pool_size|max_connections|connection_?pool|hyperdrive|\bPool\("),
    ("prevent-unnecessary-re-renders", {"react"}, False, 1, 2, 2, r"React\.memo|\bmemo\(|useMemo|useCallback"),
    ("browser-caching", {"web"}, False, 2, 1, 2, r"Cache-Control|\bETag\b|max-age|immutable"),
    ("load-balancing", {"api"}, True, 1, 3, 3, r"load.?balanc|\bupstream\s+\w+\s*\{"),
    ("font-optimization", {"fonts"}, False, 1, 1, 1, r"font-display|unicode-range|rel=[\"']preload[\"'][^>]*\bas=[\"']font"),
    ("real-user-monitoring", {"web", "spa"}, True, 2, 2, 2, r"web-vitals|onLCP|onINP|onCLS|PerformanceObserver"),
    ("low-end-device-network-testing", {"web", "spa", "mobile"}, False, 2, 2, 1, r"cpuThrottling|emulateNetworkConditions|Slow 3G|networkConditions|throttl"),
]
SIGNALS = [re.compile(x[6], re.I) if x[6] else None for x in T]
DEPS = {"package.json", "composer.json", "pyproject.toml", "requirements.txt", "pubspec.yaml", "Pipfile", "go.mod", "Gemfile"}
CLIENT_ROUTING = re.compile(r"""(?:addEventListener\(\s*["'](?:hashchange|popstate)["']|\bon(?:hashchange|popstate)\s*=)""")
TRAIT_TEXT = {
    "spa": re.compile(r"[\"'](react|react-dom|vue|svelte|@angular/core|preact|solid-js|next|nuxt|@sveltejs/kit)[\"']\s*:"),
    "react": re.compile(r"[\"'](react|preact|next)[\"']\s*:"),
    "api": re.compile(r"[\"'](express|fastify|koa|hono|@nestjs/core|wrangler)[\"']\s*:|^\s*(?:(?:from|import)\s+)?(flask|django|fastapi|starlette|aiohttp)\b|register_rest_route|add_action\(", re.M | re.I),
    "db": re.compile(r"[\"'](pg|mysql2?|sqlite3|better-sqlite3|prisma|@prisma/client|drizzle-orm|knex|mongoose|sequelize|typeorm|@supabase/supabase-js)[\"']\s*:|^\s*(?:(?:from|import)\s+)?(sqlalchemy|psycopg2?|pymysql|asyncpg|sqlite3)\b|\$wpdb|d1_databases", re.M | re.I),
    "ai": re.compile(r"[\"'](openai|@anthropic-ai/sdk|ai|@google/generative-ai|langchain)[\"']\s*:|^\s*(?:(?:from|import)\s+)?(openai|anthropic|google-generativeai|langchain)\b|openrouter\.ai|api\.openai\.com|api\.anthropic\.com", re.M | re.I),
}
TEXT_STATES = ("VERIFIED", "NOT_MEASURED", "PENDING", "NOT_APPLICABLE")


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def catalog(framework_text):
    """The 31 techniques come from the managed Engineering Framework (no drift)."""
    if not isinstance(framework_text, str):
        raise Stop("Engineering Framework unavailable")
    start = framework_text.find("#### 31-technique optimization checklist")
    end = framework_text.find("#### Implementation and safety rules", start)
    if start < 0 or end < 0:
        raise Stop("Performance checklist markers missing")
    rows = re.findall(r"^(\d+)\. \*\*([^*]+)\*\* — (.+)$", framework_text[start:end], re.M)
    if [int(n) for n, _, _ in rows] != list(range(1, 32)) or len(T) != 31:
        raise Stop("Performance checklist must have exactly 31 techniques")
    return [{"id": f"PERF-{int(n):02d}", "name": name.strip(), "slug": T[int(n) - 1][0],
             "guidance": text.strip()} for n, name, text in rows]


def _number(value, low, high, integer=True):
    ok = (type(value) is int) if integer else (type(value) in (int, float) and math.isfinite(value))
    return ok and low <= value <= high


def parse_config(raw):
    """Validate optional owner config. Rejects unknown keys, shells and secrets."""
    if raw is None:
        return None
    if type(raw) is not bytes or len(raw) > MAX_CONFIG:
        raise Stop("Performance config exceeds size limit")

    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise Stop("Duplicate key in performance config")
        return result
    try:
        data = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise Stop("Invalid performance config JSON") from None
    allowed = {"schema", "techniques", "benchmarks", "budgets", "regression_threshold_percent", "max_evidence_age_days"}
    if type(data) is not dict or not set(data) <= allowed or data.get("schema") != 1 or type(data.get("schema")) is not int:
        raise Stop("Performance config must be schema 1 with known keys only")
    data.setdefault("techniques", {})
    data.setdefault("benchmarks", [])
    data.setdefault("budgets", [])
    data.setdefault("regression_threshold_percent", 10)
    data.setdefault("max_evidence_age_days", 30)
    if not _number(data["regression_threshold_percent"], 0, 100, integer=False) or not _number(data["max_evidence_age_days"], 1, 365):
        raise Stop("Invalid regression threshold or evidence age")
    benches = data["benchmarks"]
    if type(benches) is not list or len(benches) > 20:
        raise Stop("Up to 20 benchmarks")
    seen = set()
    for b in benches:
        if type(b) is not dict or not set(b) <= {"id", "argv", "repeats", "timeout", "unit"} or not {"id", "argv"} <= set(b):
            raise Stop("Invalid benchmark entry")
        b.setdefault("repeats", 5)
        b.setdefault("timeout", 120)
        b.setdefault("unit", ".")
        if (type(b["id"]) is not str or not NAME.fullmatch(b["id"]) or b["id"] in seen
                or not _number(b["repeats"], 3, 30) or not _number(b["timeout"], 1, 600)
                or type(b["unit"]) is not str or sensitive(b["unit"])):
            raise Stop("Invalid benchmark id, repeats, timeout or unit")
        seen.add(b["id"])
        argv = b["argv"]
        if (type(argv) is not list or not 1 <= len(argv) <= 32
                or any(type(x) is not str or not x or len(x) > 512 or any(ord(c) < 32 for c in x) for x in argv)):
            raise Stop("Invalid benchmark argv")
        if Path(argv[0]).name != argv[0] or "/" in argv[0] or "\\" in argv[0] or argv[0].lower() in SHELLS:
            raise Stop("Benchmark requires a named non-shell executable")
        if any(sensitive(x) for x in argv):
            raise Stop("Potential secret in benchmark argv")
    budgets = data["budgets"]
    if type(budgets) is not list or len(budgets) > 40:
        raise Stop("Up to 40 budgets")
    for g in budgets:
        if (type(g) is not dict or set(g) != {"benchmark", "statistic", "max_ms"} or g["benchmark"] not in seen
                or g["statistic"] not in ("p50", "p95", "max") or not _number(g["max_ms"], 0.001, 3600000, integer=False)):
            raise Stop("Invalid performance budget")
    techniques = data["techniques"]
    if type(techniques) is not dict or not all(type(k) is str and ID.fullmatch(k) for k in techniques):
        raise Stop("Technique keys must be PERF-01..PERF-31")
    for row in techniques.values():
        if type(row) is not dict or not set(row) <= {"applicability", "implementation", "evidence", "reason"}:
            raise Stop("Invalid technique entry")
        if row.get("applicability", "auto") not in ("auto", "applicable", "not_applicable"):
            raise Stop("Applicability must be auto, applicable or not_applicable")
        if row.get("implementation", "auto") not in ("auto", "implemented", "planned"):
            raise Stop("Implementation must be auto, implemented or planned")
        reason = row.get("reason", "")
        if type(reason) is not str or len(reason) > 200 or (reason and sensitive(reason)):
            raise Stop("Reason must be short and non-sensitive")
        if row.get("applicability") == "not_applicable" and not reason:
            raise Stop("not_applicable requires a reason")
        refs = row.get("evidence", [])
        if type(refs) is not list or len(refs) > 10 or any(type(r) is not str for r in refs):
            raise Stop("Evidence must be up to 10 references")
        for r in refs:
            if r.startswith("benchmark:"):
                if r[10:] not in seen:
                    raise Stop("Evidence names an unknown benchmark")
            else:
                _rel(r)
    return data


def _rel(rel):
    if (not rel or "\\" in rel or ":" in rel or rel.startswith("/") or len(rel) > 300
            or any(p in ("", ".", "..") or p.casefold() == ".git" for p in rel.split("/"))):
        raise Stop("Unsafe evidence path")
    return rel


def load_config(root):
    p = safe_path(root, CONFIG)
    if not p.exists():
        return None
    if linked(p) or not p.is_file():
        raise Stop("Unsafe performance config")
    with p.open("rb") as f:
        raw = f.read(MAX_CONFIG + 1)
    return parse_config(raw)


def _read(root, rel):
    p = Path(root).joinpath(*PurePosixPath(rel).parts)
    try:
        s = p.lstat()
    except OSError:
        return None
    if not stat.S_ISREG(s.st_mode) or s.st_size > MAX_FILE or linked(p):
        return None
    try:
        with p.open("rb") as f:
            data = f.read(MAX_FILE + 1)
    except OSError:
        return None
    if len(data) > MAX_FILE or b"\x00" in data[:4096]:
        return None
    return data.decode("utf-8", "replace")


def scan(root, files):
    """Bounded static inventory. Returns traits, per-technique signal paths and findings."""
    traits, signals, scanned, total, truncated = set(), {}, 0, 0, False
    findings = {"select-star": [], "query-in-loop": [], "blocking-third-party-script": [],
                "image-without-lazy": [], "large-image": [], "large-script": []}
    loop = re.compile(r"^\s*(for|foreach|while)\b|\.(forEach|map)\(", re.I)
    query = re.compile(r"\b(query|execute|get_results|get_row|findOne|findUnique|fetch_one|raw)\s*\(|->(query|get_results|get_row)\(", re.I)
    for rel in files:
        parts = rel.split("/")
        name = parts[-1]
        suffix = PurePosixPath(name).suffix.lower()
        if name in DEPS:
            traits.add("deps")
        if suffix in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif"):
            traits.add("images")
            p = Path(root).joinpath(*parts)
            try:
                if p.stat().st_size > 512000 and suffix in (".png", ".jpg", ".jpeg", ".gif"):
                    findings["large-image"].append({"path": rel})
            except OSError:
                pass
        if suffix in (".woff", ".woff2", ".ttf", ".otf"):
            traits.add("fonts")
        if suffix in (".html", ".htm", ".css", ".scss", ".vue", ".svelte", ".astro", ".twig"):
            traits.add("web")
        if suffix in (".jsx", ".tsx", ".vue", ".svelte"):
            traits.update({"web", "spa"})
        if suffix == ".dart":
            traits.add("mobile")
        if suffix == ".sql" or name.endswith(".prisma") or "migrations" in parts:
            traits.add("db")
        if suffix == ".php":
            traits.add("api")
        if name in ("wrangler.toml", "wrangler.json", "wrangler.jsonc"):
            traits.add("api")
        if suffix not in TEXT and name not in DEPS:
            continue
        if any(p in SKIP_DIRS for p in parts[:-1]):
            continue
        if scanned >= MAX_SCAN_FILES or total >= MAX_TOTAL:
            truncated = True
            continue
        text = _read(root, rel)
        if text is None:
            continue
        scanned += 1
        total += len(text)
        if suffix in (".js", ".mjs", ".cjs") and len(text) > 500000:
            findings["large-script"].append({"path": rel})
        if name in DEPS or suffix in (".json", ".toml", ".py", ".php", ".js", ".ts", ".mjs"):
            for trait, rx in TRAIT_TEXT.items():
                if (name in DEPS or trait in ("ai", "db", "api")) and rx.search(text):
                    if trait == "api" and suffix in (".js", ".ts", ".mjs") and name not in DEPS:
                        continue
                    traits.add(trait)
                    if trait == "react":
                        traits.add("spa")
        if TEST.search(rel):
            continue
        if (suffix in (".js", ".mjs", ".ts") and not name.endswith(".min.js") and "spa" not in traits
                and CLIENT_ROUTING.search(text)):
            # Framework-free single-page apps route on hashchange/popstate; no framework
            # dependency is declared, so the dependency rule above cannot see them.
            traits.add("spa")
        if suffix in (".html", ".htm", ".php", ".twig", ".jsx", ".tsx", ".vue", ".svelte", ".astro"):
            for n, line in enumerate(text.splitlines(), 1):
                if re.search(r"<script[^>]*src=[\"']https?://", line, re.I) and not re.search(r"\b(async|defer)\b", line):
                    findings["blocking-third-party-script"].append({"path": rel, "line": n})
                if re.search(r"<img\b", line, re.I) and "loading=" not in line:
                    findings["image-without-lazy"].append({"path": rel, "line": n})
        lines = text.splitlines()
        for n, line in enumerate(lines, 1):
            if re.search(r"\bSELECT\s+\*\s+FROM\b", line, re.I):
                findings["select-star"].append({"path": rel, "line": n})
            if loop.search(line) and any(query.search(x) for x in lines[n:n + 4]):
                findings["query-in-loop"].append({"path": rel, "line": n})
        for i, rx in enumerate(SIGNALS):
            if rx is not None and rx.search(text):
                signals.setdefault(i, [])
                if len(signals[i]) < MAX_LOCATIONS:
                    signals[i].append(rel)
    if "spa" in traits:
        traits.add("web")
    return {"traits": sorted(traits), "signals": signals, "files_scanned": scanned,
            "bytes_scanned": total, "truncated": truncated,
            "findings": {k: {"count": len(v), "locations": v[:MAX_LOCATIONS]} for k, v in findings.items()}}


FINDING_TECHNIQUE = {"select-star": "PERF-24", "query-in-loop": "PERF-08", "blocking-third-party-script": "PERF-21",
                     "image-without-lazy": "PERF-15", "large-image": "PERF-02", "large-script": "PERF-22"}


def receipts_dir(root):
    from .coordination import common_dir
    return common_dir(root) / "rar-performance"


def load_receipts(root):
    folder = receipts_dir(root)
    if not folder.exists():
        return []
    if linked(folder) or not folder.is_dir():
        raise Stop("Unsafe performance receipt directory")
    rows = []
    names = sorted(p.name for p in folder.iterdir())
    if len(names) > MAX_RECEIPTS:
        raise Stop("Too many local performance receipts; archive old ones")
    for name in names:
        if not RECEIPT.fullmatch(name):
            continue
        p = folder / name
        if linked(p) or not p.is_file() or p.stat().st_size > 65536:
            continue
        try:
            row = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, OSError, RecursionError):
            continue
        if type(row) is dict and row.get("schema") == 1 and row.get("kind") == "RAR_PERFORMANCE_RECEIPT":
            row["receipt"] = name
            rows.append(row)
    return rows


def _ancestor(root, old, new):
    if not (isinstance(old, str) and SHA.fullmatch(old)):
        return False
    try:
        git(root, "merge-base", "--is-ancestor", old, new)
        return True
    except Stop:
        return False


def _argv_digest(b):
    return _hash({"argv": b["argv"], "unit": b["unit"], "repeats": b["repeats"]})


def receipt_state(root, receipt, bench, head, max_age_days, now=None):
    """Return VALID, STALE, FAILED or MISMATCH for a receipt as current evidence."""
    if receipt is None:
        return "MISSING"
    if receipt.get("argv_digest") != _argv_digest(bench):
        return "MISMATCH"
    if receipt.get("status") != "PASS":
        return "FAILED"
    try:
        age = ((now or time.time()) - datetime.fromisoformat(receipt["utc"]).timestamp()) / 86400
    except (KeyError, TypeError, ValueError):
        return "STALE"
    if age < 0 or age > max_age_days or not _ancestor(root, receipt.get("head"), head):
        return "STALE"
    return "VALID"


def _latest(receipts, bench_id, n=1):
    rows = [r for r in receipts if r.get("benchmark") == bench_id]
    return rows[-n:] if n > 1 else (rows[-1] if rows else None)


def audit(root, framework_text, *, profile, validation_current, config=None, receipts=None, files=None, now=None):
    """Full read-only assessment and optimization roadmap."""
    techniques = catalog(framework_text)
    observed = state(root)
    if files is None:
        from .quality import tracked
        files = tracked(root)
    inv = scan(root, files)
    traits = set(inv["traits"])
    cfg = config or {"techniques": {}, "benchmarks": [], "budgets": [], "regression_threshold_percent": 10,
                     "max_evidence_age_days": 30}
    receipts = receipts if receipts is not None else (load_receipts(root) if config else [])
    benches = {b["id"]: b for b in cfg["benchmarks"]}
    tracked_set = set(files)
    bench_state = {bid: receipt_state(root, _latest(receipts, bid), b, observed["head"], cfg["max_evidence_age_days"], now)
                   for bid, b in benches.items()}
    finding_counts = {}
    for key, tech in FINDING_TECHNIQUE.items():
        finding_counts[tech] = finding_counts.get(tech, 0) + inv["findings"][key]["count"]
    rows = []
    for i, tech in enumerate(techniques):
        slug, needs, conditional, impact, effort, risk, _ = T[i]
        own = cfg["techniques"].get(tech["id"], {})
        signal = inv["signals"].get(i, [])
        matched = bool(needs & traits)
        if own.get("applicability") == "not_applicable":
            applicable, why = False, "Owner: " + own["reason"]
        elif own.get("applicability") == "applicable" or own.get("implementation") in ("implemented", "planned"):
            applicable, why = True, "Owner declared applicable or " + own.get("implementation", "applicable")
        elif not matched:
            applicable, why = False, "No matching stack trait detected (" + ", ".join(sorted(needs)) + ")"
        elif conditional and not signal and not finding_counts.get(tech["id"]):
            applicable, why = False, "Conditional: adopt only when a measured need justifies it"
        else:
            applicable, why = True, "Detected stack trait: " + ", ".join(sorted(needs & traits))
        implementation = ("CLAIMED" if own.get("implementation") == "implemented" else
                          "PLANNED" if own.get("implementation") == "planned" else
                          "DETECTED" if signal else "NONE")
        evidence = []
        for ref in own.get("evidence", []):
            if ref.startswith("benchmark:"):
                evidence.append({"ref": ref, "state": bench_state[ref[10:]]})
            elif ref not in tracked_set:
                evidence.append({"ref": ref, "state": "MISSING"})
            elif not TEST.search(ref):
                evidence.append({"ref": ref, "state": "NOT_A_TEST"})
            else:
                evidence.append({"ref": ref, "state": "VALID" if validation_current else "STALE"})
        valid = any(e["state"] == "VALID" for e in evidence)
        if not applicable:
            status = "NOT_APPLICABLE"
        elif valid and implementation in ("CLAIMED", "DETECTED"):
            status = "VERIFIED"
        elif implementation in ("CLAIMED", "DETECTED"):
            status = "NOT_MEASURED"
        else:
            status = "PENDING"
        rows.append({"id": tech["id"], "name": tech["name"], "slug": slug, "status": status,
                     "applicability": "APPLICABLE" if applicable else "NOT_APPLICABLE", "reason": why,
                     "implementation": implementation, "signal_paths": signal[:5],
                     "opportunities": finding_counts.get(tech["id"], 0), "evidence": evidence,
                     "impact": impact, "effort": effort, "risk": risk})
    counts = {s: sum(r["status"] == s for r in rows) for s in TEXT_STATES}
    applicable = len(rows) - counts["NOT_APPLICABLE"]
    roadmap = []
    for r in rows:
        if r["status"] in ("PENDING", "NOT_MEASURED"):
            score = r["impact"] * 3 - r["effort"] - r["risk"] + (2 if r["opportunities"] else 0) + (1 if r["status"] == "NOT_MEASURED" else 0)
            action = ("Record a test or benchmark that proves the existing implementation" if r["status"] == "NOT_MEASURED"
                      else "Measure a baseline, then make the smallest reversible change and re-measure")
            roadmap.append({"id": r["id"], "name": r["name"], "status": r["status"], "priority_score": score,
                            "impact": ("low", "medium", "high")[r["impact"] - 1],
                            "effort": ("low", "medium", "high")[r["effort"] - 1],
                            "risk": ("low", "medium", "high")[r["risk"] - 1],
                            "opportunities": r["opportunities"], "action": action})
    roadmap.sort(key=lambda x: (-x["priority_score"], x["id"]))
    for n, item in enumerate(roadmap, 1):
        item["priority"] = n
    budgets = evaluate_budgets(cfg, receipts)
    regressions = [regression(root, cfg, b, receipts) for b in cfg["benchmarks"]]
    benchmarks = [benchmark_summary(bid, _latest(receipts, bid), bench_state[bid]) for bid in benches]
    readiness = round(100 * counts["VERIFIED"] / applicable) if applicable else None
    failing = ([b for b in budgets if b["status"] == "FAIL"] + [r for r in regressions if r["status"] == "FAIL"]
               + [b for b in benchmarks if b["status"] == "FAIL"])
    overall = ("FAIL" if failing else "PASS" if applicable and counts["VERIFIED"] == applicable else "REVIEW")
    from .skill_discovery import STACK, QUERIES
    prefix = STACK.get(profile, "")
    result = {
        "schema": 1, "kind": "RAR_PERFORMANCE_AUDIT", "status": overall,
        "configured": config is not None, "profile": profile, "head": observed["head"], "dirty": observed["dirty"],
        "traits": inv["traits"],
        "summary": {"total": len(rows), "applicable": applicable, "verified": counts["VERIFIED"],
                    "pending": counts["PENDING"], "not_measured": counts["NOT_MEASURED"],
                    "not_applicable": counts["NOT_APPLICABLE"], "readiness_percent": readiness},
        "techniques": rows, "roadmap": roadmap, "findings": inv["findings"],
        "benchmarks": benchmarks, "budgets": budgets, "regressions": regressions,
        "scan": {"files_scanned": inv["files_scanned"], "bytes_scanned": inv["bytes_scanned"], "truncated": inv["truncated"]},
        "skill_discovery": {
            "suggested": bool(roadmap),
            "command": "python rar.py --root <project> find-skills --task \"performance optimization\" --kind performance --gap",
            "generic_query": " ".join(x for x in (prefix, QUERIES["performance"][0]) if x),
            "external_search": "NOT_RUN"},
        "network": False, "writes": False, "release_authorized": False,
        "note": ("Static detection is a hint, not proof. VERIFIED needs current passing test evidence or a current "
                 "passing local benchmark receipt. Lab timings are not real-user, production or load-test results; "
                 "database, network, browser and production metrics need separate authorized access and evidence."),
    }
    return result


def benchmark_summary(bench_id, receipt, evidence_state):
    """Latest-run view of one benchmark, so a failed run is visible instead of reading as NOT_MEASURED."""
    if receipt is None:
        return {"benchmark": bench_id, "status": "NOT_MEASURED", "evidence_state": evidence_state, "receipt": None}
    failure = receipt.get("failure") if isinstance(receipt.get("failure"), dict) else None
    row = {"benchmark": bench_id, "status": receipt.get("status") if receipt.get("status") in ("PASS", "FAIL") else "UNKNOWN",
           "evidence_state": evidence_state, "receipt": receipt.get("receipt"), "execution": receipt.get("execution"),
           "reason": receipt.get("reason") or None}
    if failure:
        row["failure"] = {k: failure.get(k) for k in ("run", "phase", "of_measured", "exit_code", "runner_reason",
                                                       "completed_measured_runs", "captured_bytes")}
    return row


def _describe_failure(b):
    f = b.get("failure") or {}
    if not f:
        return b.get("reason") or "latest run failed"
    where = "warm-up run" if f.get("phase") == "warm-up" else f"measured run {f.get('run')} of {f.get('of_measured')}"
    return f"{where} failed: {f.get('runner_reason') or 'unknown'} (exit code {f.get('exit_code')})"


def _percentile(samples, q):
    ordered = sorted(samples)
    k = max(0, math.ceil(q / 100 * len(ordered)) - 1)
    return ordered[k]


def stats(samples):
    return {"p50_ms": round(_percentile(samples, 50), 3), "p95_ms": round(_percentile(samples, 95), 3),
            "min_ms": round(min(samples), 3), "max_ms": round(max(samples), 3),
            "mean_ms": round(sum(samples) / len(samples), 3)}


def evaluate_budgets(cfg, receipts):
    out = []
    for g in cfg["budgets"]:
        r = _latest(receipts, g["benchmark"])
        key = {"p50": "p50_ms", "p95": "p95_ms", "max": "max_ms"}[g["statistic"]]
        if r is not None and r.get("execution") == "FAIL":
            # A failed latest run is a failed gate, not a missing measurement.
            out.append({**g, "status": "FAIL", "observed_ms": None, "run_failed": True,
                        "reason": "Latest run failed: " + str(r.get("reason") or "unknown"), "receipt": r.get("receipt")})
            continue
        if r is None or r.get("execution") != "PASS" or not isinstance(r.get("stats"), dict):
            out.append({**g, "status": "NOT_MEASURED", "observed_ms": None})
            continue
        value = r["stats"].get(key)
        out.append({**g, "status": "PASS" if type(value) in (int, float) and value <= g["max_ms"] else "FAIL",
                    "observed_ms": value, "receipt": r["receipt"]})
    return out


def compare(before, after, threshold):
    """Before/after comparison of two receipts of the same benchmark."""
    if not _number(threshold, 0, 100, integer=False):
        raise Stop("Threshold must be 0..100 percent")
    if before is None or after is None:
        return {"status": "NOT_MEASURED", "reason": "Two receipts required"}
    for key in ("benchmark", "argv_digest", "environment"):
        if before.get(key) != after.get(key):
            return {"status": "NOT_COMPARABLE", "reason": "Different " + key.replace("_", " "),
                    "before": before.get("receipt"), "after": after.get("receipt")}
    if before.get("execution") != "PASS" or after.get("execution") != "PASS":
        return {"status": "NOT_MEASURED", "reason": "A receipt has a failed run"}
    b, a = before["stats"]["p50_ms"], after["stats"]["p50_ms"]
    if not b or b <= 0:
        return {"status": "NOT_MEASURED", "reason": "Invalid baseline"}
    change = round((a / b - 1) * 100, 3)
    return {"status": "FAIL" if change > threshold else "PASS", "metric": "p50_ms",
            "before_ms": b, "after_ms": a, "change_percent": change, "threshold_percent": threshold,
            "before": before["receipt"], "after": after["receipt"],
            "note": "Lab timings vary with host load; repeat before concluding a regression."}


def regression(root, cfg, bench, receipts, baseline=None):
    rows = [r for r in receipts if r.get("benchmark") == bench["id"]]
    after = rows[-1] if rows else None
    if baseline is not None:
        before = next((r for r in rows if r["receipt"] == baseline), None)
        if before is None:
            raise Stop("Baseline receipt not found for benchmark")
    else:
        before = rows[-2] if len(rows) > 1 else None
    out = compare(before, after, cfg["regression_threshold_percent"])
    out["benchmark"] = bench["id"]
    return out


def benchmark_plan(root, cfg, bench_id):
    if cfg is None:
        raise Stop("No .rar-ai/performance.json benchmarks configured")
    bench = next((b for b in cfg["benchmarks"] if b["id"] == bench_id), None)
    if bench is None:
        raise Stop("Unknown benchmark id")
    cwd = safe_path(root, bench["unit"], directory=True)
    if not cwd.is_dir():
        raise Stop("Benchmark unit directory missing")
    tool = bench["argv"][0]
    exe = sys.executable if tool == "python" else shutil.which(tool)
    body = {"schema": 1, "status": "PREVIEW", "execution": "NOT_RUN", "benchmark": bench_id,
            "argv": bench["argv"], "unit": bench["unit"], "repeats": bench["repeats"], "timeout": bench["timeout"],
            "executable": str(Path(exe).absolute()) if exe else None, "available": bool(exe),
            "git": state(root), "receipt_location": "Git metadata (local, not committed)",
            "note": "Runs only trusted committed project code you reviewed; one warm-up plus measured repeats. Not a sandbox or a load test."}
    body["plan_digest"] = _hash(body)
    return body, bench, cwd


def benchmark_run(root, cfg, bench_id, expected, writer):
    baseline = require_branch(root, clean=True)
    plan, bench, cwd = benchmark_plan(root, cfg, bench_id)
    if plan["plan_digest"] != expected or plan["git"] != baseline:
        raise Stop("Exact clean task-branch preview digest required")
    if not plan["available"]:
        raise Stop("Benchmark executable unavailable")
    argv = [plan["executable"], *bench["argv"][1:]]
    samples, execution, reason, failure = [], "PASS", "", None
    for n in range(bench["repeats"] + 1):
        start = time.perf_counter_ns()
        outcome = run_trusted(argv, cwd, bench["timeout"])
        elapsed = (time.perf_counter_ns() - start) / 1e6
        if outcome.status != "PASS":
            execution, reason = "FAIL", outcome.reason or ("exit code " + str(outcome.exit_code))
            # Enough to tell a crash, a timeout and an output overflow apart without
            # storing the raw output: it stays withheld, only its size and digest are kept.
            failure = {"run": n, "phase": "warm-up" if n == 0 else "measured", "of_measured": bench["repeats"],
                       "exit_code": outcome.exit_code, "runner_reason": outcome.reason,
                       "elapsed_ms": round(elapsed, 3), "completed_measured_runs": len(samples),
                       "captured_bytes": outcome.captured_bytes,
                       "output_sha256": hashlib.sha256(outcome.output).hexdigest(),
                       "output": "withheld"}
            break
        if n:
            samples.append(elapsed)
        if state(root) != baseline:
            raise Stop("Workspace changed during benchmark")
    now = datetime.now(timezone.utc).replace(microsecond=0)
    receipt = {"schema": 1, "kind": "RAR_PERFORMANCE_RECEIPT", "benchmark": bench_id,
               "utc": now.isoformat(), "head": baseline["head"], "branch": baseline["branch"],
               "argv_digest": _argv_digest(bench), "plan_digest": expected, "environment": environment(),
               "repeats": bench["repeats"], "execution": execution,
               "samples_ms": [round(x, 3) for x in samples] if execution == "PASS" else [],
               "stats": stats(samples) if execution == "PASS" else None,
               "reason": reason, "failure": failure, "lab_only": True}
    own = {"budgets": [g for g in cfg["budgets"] if g["benchmark"] == bench_id]}
    gate = evaluate_budgets(own, [dict(receipt, receipt="(this run)")])
    receipt["budgets"] = [{k: g[k] for k in ("statistic", "max_ms", "status", "observed_ms")} for g in gate]
    receipt["status"] = "FAIL" if execution != "PASS" or any(g["status"] == "FAIL" for g in gate) else "PASS"
    folder = receipts_dir(root)
    if folder.exists() and (linked(folder) or not folder.is_dir()):
        raise Stop("Unsafe performance receipt directory")
    name = now.strftime("%Y%m%dT%H%M%SZ") + "-" + bench_id + ".json"
    writer(folder / name, (json.dumps(receipt, indent=2) + "\n").encode("utf-8"), create=True)
    receipt["receipt"] = name
    return receipt


def status_view(report):
    keep = ("schema", "status", "configured", "profile", "head", "summary", "benchmarks", "budgets", "regressions",
            "release_authorized")
    view = {k: report[k] for k in keep}
    view["kind"] = "RAR_PERFORMANCE_STATUS"
    view["next"] = report["roadmap"][:5]
    view["note"] = "Summary of `performance audit`. Readiness = verified / applicable techniques; not a production performance claim."
    return view


def release_summary(report):
    s = report["summary"]
    return {"status": report["status"], "readiness_percent": s["readiness_percent"],
            "verified": s["verified"], "applicable": s["applicable"],
            "budget_failures": sum(b["status"] == "FAIL" for b in report["budgets"]),
            "benchmark_failures": sum(b["status"] == "FAIL" for b in report.get("benchmarks", [])),
            "regressions": sum(r["status"] == "FAIL" for r in report["regressions"])}


def markdown(report):
    s = report["summary"]
    ready = "n/a" if s["readiness_percent"] is None else f"{s['readiness_percent']}%"
    lines = [
        "# Performance Audit & Readiness", "",
        f"Commit `{report['head']}` · profile `{report['profile']}` · overall **{report['status']}** · readiness **{ready}** "
        f"({s['verified']} verified of {s['applicable']} applicable).", "",
        "| Total | Applicable | Verified | Pending | Not measured | Not applicable |",
        "|---:|---:|---:|---:|---:|---:|",
        f"| {s['total']} | {s['applicable']} | {s['verified']} | {s['pending']} | {s['not_measured']} | {s['not_applicable']} |", "",
        "## Techniques", "", "| ID | Technique | Status | Implementation | Evidence | Reason |", "|---|---|---|---|---|---|"]
    for r in report["techniques"]:
        ev = ", ".join(f"{e['ref']} ({e['state']})" for e in r["evidence"]) or "—"
        lines.append(f"| {r['id']} | {r['name']} | {r['status']} | {r['implementation']} | {ev} | {r['reason'].replace('|', '/')} |")
    lines += ["", "## Optimization roadmap", ""]
    if report["roadmap"]:
        lines += ["| # | ID | Technique | Status | Impact | Effort | Risk | Opportunities | Action |", "|---:|---|---|---|---|---|---|---:|---|"]
        lines += [f"| {x['priority']} | {x['id']} | {x['name']} | {x['status']} | {x['impact']} | {x['effort']} | {x['risk']} | {x['opportunities']} | {x['action']} |"
                  for x in report["roadmap"]]
    else:
        lines.append("No pending applicable techniques.")
    lines += ["", "## Budgets and regressions", ""]
    for b in report.get("benchmarks", []):
        if b["status"] == "FAIL":
            lines.append(f"- Benchmark `{b['benchmark']}` latest run **FAIL**: {_describe_failure(b)} (receipt {b['receipt']})")
    for b in report["budgets"]:
        detail = b["reason"] if b.get("run_failed") else f"observed {b['observed_ms']}"
        lines.append(f"- Budget `{b['benchmark']}` {b['statistic']} ≤ {b['max_ms']} ms: **{b['status']}** ({detail})")
    for r in report["regressions"]:
        lines.append(f"- Regression `{r['benchmark']}`: **{r['status']}** {r.get('reason') or ''}".rstrip())
    if not report["budgets"] and not report["regressions"]:
        lines.append("No benchmarks configured (NOT_MEASURED).")
    lines += ["", "## Static opportunities (potential, unverified)", ""]
    lines += [f"- {k}: {v['count']}" for k, v in report["findings"].items()]
    lines += ["", "## Limits", "", report["note"], ""]
    return "\n".join(lines)


def report_plan(root, report, out, apply, expected, writer):
    rel = _rel(out)
    if not rel.endswith(".md") or sensitive(rel):
        raise Stop("Report output must be a project-relative .md path")
    dest = safe_path(root, rel)
    if dest.exists() and (linked(dest) or not dest.is_file()):
        raise Stop("Unsafe report destination")
    body = markdown(report).encode("utf-8")
    existing = hashlib.sha256(dest.read_bytes()).hexdigest() if dest.exists() else None
    plan = {"schema": 1, "status": "PREVIEW", "output": rel, "head": report["head"],
            "existing_sha256": existing, "report_sha256": hashlib.sha256(body).hexdigest()}
    plan["plan_digest"] = _hash(plan)
    if apply:
        if expected != plan["plan_digest"]:
            raise Stop("Exact report preview digest required")
        writer(dest, body, expected=existing, create=existing is None)
        plan["status"] = "WRITTEN"
    return plan
