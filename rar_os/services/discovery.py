"""Bounded marker-only project inventory; never executes or reads manifests."""
import os
from pathlib import Path
import shutil
from ..core.paths import linked, safe_path, Stop

PROFILES = ("generic", "python", "php", "wordpress", "flutter", "node",
            "supabase-pwa", "financial-tally", "static-web", "excel-mis")
MARKERS = {
    "python": ("pyproject.toml", "requirements.txt", "setup.py", "Pipfile"),
    "node": ("package.json",),
    "php": ("composer.json",),
    "flutter": ("pubspec.yaml",),
    "wordpress": ("wp-config.php",),
    "supabase-pwa": ("supabase/config.toml",),
    "static-web": ("index.html",),
}
LOCKS = ("package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock",
         "bun.lock", "bun.lockb", "composer.lock", "pubspec.lock", "uv.lock",
         "poetry.lock", "Pipfile.lock")
TOOLS = {"python": ("python",), "node": ("node", "npm", "pnpm", "yarn"),
         "php": ("php", "composer"), "flutter": ("flutter",),
         "wordpress": ("php", "wp"), "supabase-pwa": ("supabase", "node"),
         "static-web": ("python",)}
SKIP = {".git", ".rar-ai", ".agents", ".claude", "node_modules", "vendor",
        "dist", "build", "target", "__pycache__", "coverage", "venv", "env",
        "secrets", "credentials", "private", "data", "backups", "dumps"}
MAX_DEPTH = 3
MAX_DIRS = 128
MAX_ENTRIES = 4096
MAX_UNITS = 64


def marker(root, rel):
    try:
        return safe_path(root, rel).is_file()
    except (Stop, OSError):
        return False


def inspect_project(root, *, max_depth=MAX_DEPTH, max_dirs=MAX_DIRS,
                    max_entries=MAX_ENTRIES):
    root = Path(root)
    if not root.is_dir() or linked(root):
        raise Stop("Discovery needs a real directory")
    if not 0 <= max_depth <= MAX_DEPTH or not 1 <= max_dirs <= MAX_DIRS or not 1 <= max_entries <= MAX_ENTRIES:
        raise Stop("Discovery limits outside supported bounds")
    units, pending = [], [(root, 0)]
    visited = inspected = excluded = 0
    truncated = False
    inaccessible = 0
    while pending:
        if visited >= max_dirs or inspected >= max_entries or len(units) >= MAX_UNITS:
            truncated = True
            break
        folder, depth = pending.pop(0)
        visited += 1
        rel = folder.relative_to(root).as_posix()
        if folder != root and (linked(folder) or (folder / ".git").exists() or linked(folder / ".git")):
            excluded += 1
            continue
        hits = {k: [m for m in names if marker(folder, m)] for k, names in MARKERS.items()}
        hits = {k: v for k, v in hits.items() if v}
        locks = [m for m in LOCKS if marker(folder, m)]
        children = []
        try:
            with os.scandir(folder) as entries:
                for ent in entries:
                    if inspected >= max_entries:
                        truncated = True
                        break
                    inspected += 1
                    name = ent.name
                    try:
                        if name.startswith(".") or name.casefold() in SKIP or linked(Path(ent.path)):
                            excluded += 1
                            continue
                        if ent.is_dir(follow_symlinks=False):
                            if depth == max_depth:
                                truncated = True
                            elif len(pending) + len(children) + visited < max_dirs:
                                safe_path(root, Path(ent.path).relative_to(root), directory=True)
                                children.append(Path(ent.path))
                            else:
                                truncated = True
                    except (Stop, OSError):
                        inaccessible += 1
        except OSError:
            inaccessible += 1
        if hits:
            candidates = sorted(hits)
            units.append({"path": rel, "candidates": candidates,
                          "confidence": "marker-only" if len(candidates) == 1 else "ambiguous",
                          "markers": hits, "lockfiles": locks})
        pending.extend((p, depth + 1) for p in sorted(children))
    all_candidates = sorted({c for unit in units for c in unit["candidates"]})
    tools = sorted({t for c in all_candidates for t in TOOLS.get(c, ())})
    return {"schema": 1, "units": units, "candidates": all_candidates,
            "recommended_profile": all_candidates[0] if len(all_candidates) == 1 and not truncated and not inaccessible else "generic",
            "selection_required": len(all_candidates) != 1 or truncated or bool(inaccessible),
            "tools": {t: bool(shutil.which(t)) for t in tools},
            "limits": {"max_depth": max_depth, "max_dirs": max_dirs,
                       "max_entries": max_entries, "max_units": MAX_UNITS},
            "coverage": {"directories": visited, "entries": inspected, "excluded": excluded,
                         "inaccessible": inaccessible, "truncated": truncated},
            "note": "Marker inventory only; no manifest contents, dependency versions, remote verification or execution. Excludes hidden, dependency, data and nested Git directories."}


def legacy_profiles(root):
    # Preserve v2.4 root-only API and Python test heuristic.
    found = {k for k, names in MARKERS.items() if any(marker(root, m) for m in names)}
    # Previous API recognized only these exact markers; richer discovery is opt-in.
    old = {"python": ("pyproject.toml", "requirements.txt"),
           **{k: names for k, names in MARKERS.items() if k != "python"}}
    found = {k for k, names in old.items() if any(marker(root, m) for m in names)}
    if (root / "tests").is_dir() and not linked(root / "tests") and any(root.glob("*.py")):
        found.add("python")
    return sorted(found)
