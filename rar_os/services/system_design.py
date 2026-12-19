"""Read-only architecture review prompts from Engineering Framework domain 03."""
from ..core.git import state
from ..core.paths import Stop

FOCUS = ("api", "db", "distributed", "events", "files", "mobile", "realtime",
         "scale", "search", "transactions", "web")
NOTE = ("Review triggers against actual requirements. Static hints cannot establish load, "
        "implementation or readiness. Record decisions and test evidence in the architecture log.")


def catalog(framework):
    """Use the same checklist for adopted projects, CLI and Command Center."""
    rows = []
    for line in framework.splitlines():
        if not line.startswith("| SD-"):
            continue
        cells = [cell.strip() for cell in line.split("|")[1:-1]]
        if len(cells) != 5 or not all(cells) or cells[0] != f"SD-{len(rows) + 1:02d}":
            raise Stop("Invalid System Design checklist row or ID")
        key, name, trigger, check, focus = cells
        if set(focus.split()) - set(FOCUS) - {"always"}:
            raise Stop("Unknown System Design focus")
        rows.append(dict(id=key, name=name, trigger=trigger, check=check, focus=focus.split()))
    if len(rows) != 25 or len({row["name"] for row in rows}) != 25:
        raise Stop("Expected 25 distinct System Design concepts")
    return rows


def review(framework, inventory, focus=()):
    """Accept either a performance report or its underlying bounded inventory."""
    traits = set(inventory["traits"])
    requested = set(focus)
    if requested.difference(FOCUS):
        raise Stop("Unknown System Design focus")
    active = traits | requested | {"always"}
    if "images" in traits:
        active.add("files")
    rows = catalog(framework)
    for row in rows:
        row["matched"] = sorted(active.intersection(row["focus"]))
        row["priority"] = "REVIEW_FIRST" if row["matched"] else "CONDITIONAL"
    scan = inventory.get("scan", inventory)
    return {"schema": 1, "kind": "RAR_SYSTEM_DESIGN", "execution": "NOT_RUN",
            "head": inventory["head"], "dirty": inventory["dirty"],
            "traits": sorted(traits), "focus": sorted(requested),
            "files_scanned": scan["files_scanned"], "truncated": scan["truncated"],
            "review_first": sum(bool(row["matched"]) for row in rows),
            "concepts": rows, "note": NOTE, "writes": False, "network": False}


def inspect(root, framework, focus=()):
    from . import performance, quality
    observed = state(root)
    inventory = performance.scan(root, quality.tracked(root))
    return review(framework, {**observed, **inventory}, focus)


def markdown(report):
    lines = ["# System Design review", "",
             f"Revision `{report['head']}` · {'dirty' if report['dirty'] else 'clean'} working tree · "
             f"{report['files_scanned']} files scanned · checks NOT_RUN",
             f"Detected traits — {', '.join(report['traits']) or 'none'}",
             f"Requested focus — {', '.join(report['focus']) or 'none'}", "", report["note"]]
    if report["truncated"]:
        lines.append("Scan limit reached. Review omitted areas manually.")
    for priority, heading in (("REVIEW_FIRST", "Review first"), ("CONDITIONAL", "Conditional")):
        rows = [row for row in report["concepts"] if row["priority"] == priority]
        if rows:
            lines.extend(["", f"## {heading} ({len(rows)})", "",
                          "| Concept | Matched focus | Trigger | Trade-off and validation |",
                          "|---|---|---|---|"])
            for row in rows:
                lines.append(f"| {row['id']} {row['name']} | {', '.join(row['matched']) or '—'} "
                             f"| {row['trigger']} | {row['check']} |")
    lines.extend(["", "## Decision log", "",
                  "| ID | Evidence and decision | Alternative and cost | Test result | Rollback | Owner and revisit trigger |",
                  "|---|---|---|---|---|---|"])
    lines.extend(f"| {r['id']} | | | NOT_RUN | | |" for r in report["concepts"] if r["matched"])
    return "\n".join(lines)
