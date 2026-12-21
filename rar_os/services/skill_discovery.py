"""Offline task-aware skill discovery planning; never installs or calls the network."""
from ..core.paths import Stop

UPSTREAM = "https://github.com/vercel-labs/skills/tree/d6a9216cb6f70efaec9906aa923dd4a3d4b1f5a3/skills/find-skills"
# Only controlled vocabulary can leave this planner. Never forward task text,
# source, project names, directory paths, repository identity or credentials.
STACK = {
    "generic": "", "python": "python", "php": "php", "wordpress": "wordpress",
    "flutter": "flutter", "node": "javascript", "supabase-pwa": "supabase",
    "financial-tally": "accounting", "static-web": "web", "excel-mis": "excel",
}
QUERIES = {
    "requirements": ("requirements planning", ("planning", "docs")),
    "architecture": ("architecture database api", ("backend", "data", "integrations")),
    "design": ("ui ux accessibility", ("web", "testing")),
    "security": ("security authentication", ("security", "compliance")),
    "performance": ("performance optimization", ("analysis", "engineering")),
    "debug": ("testing debugging", ("testing", "engineering")),
    "release": ("ci cd deployment", ("devops", "automation")),
    "reliability": ("observability monitoring", ("devops", "analysis")),
    "content": ("content seo", ("content", "marketing")),
    "continuity": ("agent context mcp", ("agents", "productivity")),
    "setup": ("environment setup", ("engineering", "docs")),
    "development": ("development best practices", ("engineering", "codegen")),
}
DESIGN_STAGES = {"design": {"intelligence", "system", "generation", "interaction", "qa"},
                 "performance": {"performance"}, "debug": {"qa"}}
# Prioritize the cross-platform design standard for UI tasks. These are
# references only, even for native projects; they are not install candidates.
DESIGN_STANDARD = ("unslop", "hallmark", "astryx", "hairline", "21st-dev")


def plan(route, categories, design, *, gap=False):
    """Use existing role routing, then identify a bounded discovery plan.

    A gap is a caller declaration, not inferred proof of missing capability.
    All external results must be independently reviewed; nothing is installed.
    """
    if type(gap) is not bool or route.get("profile") not in STACK:
        raise Stop("Invalid skill discovery inputs")
    kinds = route.get("categories")
    if not isinstance(kinds, list) or not kinds or any(k not in QUERIES for k in kinds):
        raise Stop("Invalid skill discovery categories")
    prefix = STACK[route["profile"]]
    searches, slugs, stages = [], set(), set()
    for kind in kinds:
        query, related = QUERIES[kind]
        q = " ".join(part for part in (prefix, query) if part)
        if q not in searches and len(searches) < 4:
            searches.append(q)
        slugs.update(related)
        stages.update(DESIGN_STAGES.get(kind, ()))
    dirs = [{"category": row["category"], "url": row["url"]} for row in categories
            if row["url"].rsplit("/", 1)[-1] in slugs]
    candidates = [row for row in design if row["stage"] in stages]
    if "design" in kinds:
        priority = {ident: index for index, ident in enumerate(DESIGN_STANDARD)}
        candidates.sort(key=lambda row: priority.get(row["id"], len(priority)))
    refs = [{"id": row["id"], "url": row["url"], "status": "REFERENCE_ONLY"}
            for row in candidates[:8]]
    ambiguous = route.get("status") != "PLANNED"
    return {"schema": 1, "status": "PROFILE_REVIEW_REQUIRED" if ambiguous else
            "DISCOVERY_REVIEW_REQUIRED" if gap else "USE_EXISTING_FIRST",
            "profile": route["profile"], "categories": kinds,
            "roles": route["roles"], "domains": route["domains"],
            "declared_gap": gap, "curated_references": refs,
            "directory_categories": dirs, "generic_queries": searches,
            "public_directory": "https://skills.sh/", "find_skills_reference": UPSTREAM,
            "external_search": "NOT_RUN", "installation": "NOT_RUN",
            "network": False, "writes": False, "authorization": False,
            "note": "Local recommendation only. If a real capability gap remains, use approved public search with generic queries only; review exact source, license, scripts, cost, security and owner approval before project-scoped adoption."}
