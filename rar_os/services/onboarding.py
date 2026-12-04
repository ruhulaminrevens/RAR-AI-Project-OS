"""Additive schema migration; exact preview binding, no state/template rewrite."""
import json
from pathlib import Path
from ..core import journal
from ..core.git import require_branch, state
from ..core.paths import Stop, safe_path
from .discovery import PROFILES, inspect_project

MANIFEST = ".rar-ai/project.json"
BACKUP = ".rar-ai/project.schema1.backup.json"


def read_manifest(root):
    p = safe_path(root, MANIFEST)
    if not p.is_file():
        raise Stop("Missing project manifest; adopt first")
    with p.open("rb") as f:
        raw = f.read(262145)
    if len(raw) > 262144:
        raise Stop("Manifest exceeds migration size limit")
    try:
        value = json.loads(raw)
    except ValueError:
        raise Stop("Invalid project manifest") from None
    if not isinstance(value, dict) or type(value.get("schema")) is not int or value["schema"] not in (1, 2) or value.get("profile") not in PROFILES or value.get("risk") not in ("standard", "high", "critical"):
        raise Stop("Invalid project manifest")
    return raw, value


def validate_v2(root, value):
    units = value.get("units")
    if not isinstance(units, list) or not 1 <= len(units) <= 64:
        raise Stop("Invalid schema 2 units")
    seen = set()
    for unit in units:
        if not isinstance(unit, dict) or set(unit) != {"path", "profile"} or not isinstance(unit["path"], str) or unit["profile"] not in PROFILES:
            raise Stop("Invalid schema 2 unit")
        p = safe_path(root, unit["path"], directory=True)
        if not p.is_dir() or unit["path"].casefold() in seen:
            raise Stop("Missing or duplicate unit")
        seen.add(unit["path"].casefold())
    if value.get("production_auto") is not False:
        raise Stop("Schema 2 must disable automatic production actions")


def migration_plan(root, profile=None):
    journal.ensure_clear(root)
    raw, before = read_manifest(root)
    observed = state(root)
    if before["schema"] == 2:
        validate_v2(root, before)
        if profile is None or profile == before["profile"]:
            return {"status": "ALREADY_SCHEMA_2", "head": observed["head"], "profile": before["profile"]}, None, None
        raise Stop("Already schema 2; review profile edits separately")
    if "units" in before:
        raise Stop("Existing units field requires manual migration")
    if safe_path(root, BACKUP).exists():
        raise Stop("Existing backup; inspect before migration")
    inv = inspect_project(root)
    selected = profile or before["profile"]
    if selected not in PROFILES:
        raise Stop("Unsupported profile override")
    after = dict(before, schema=2, profile=selected, production_auto=False)
    # Keep root profile explicit; discovered subunits are suggestions, not authorization.
    after["units"] = [{"path": ".", "profile": selected}]
    validate_v2(root, after)
    encoded = (json.dumps(after, indent=2, ensure_ascii=False) + "\n").encode()
    binding = {"head": observed["head"], "branch": observed["branch"],
               "before": journal.digest(raw), "after": journal.digest(encoded), "backup": BACKUP}
    digest = journal.digest(json.dumps(binding, sort_keys=True, separators=(",", ":")).encode())
    return {"status": "PREVIEW", "plan_digest": digest, **binding,
            "profile_before": before["profile"], "profile_after": selected,
            "schema_before": 1, "schema_after": 2, "discovery": inv,
            "note": "Preserve existing keys/state. Root unit explicit; suggested child units require separate review. No raw manifest displayed."}, raw, encoded


def migrate(root, profile, *, apply, expected_digest, writer):
    report, raw, encoded = migration_plan(root, profile)
    if not apply or raw is None:
        return report
    baseline = require_branch(root, clean=True)
    if expected_digest != report["plan_digest"] or baseline["head"] != report["head"] or baseline["branch"] != report["branch"]:
        raise Stop("Migration preview stale; exact digest and clean task branch required")
    def recheck():
        if require_branch(root, clean=True) != baseline:
            raise Stop("Migration baseline changed")
    journal.apply(root, "migrate", [(BACKUP, None, raw), (MANIFEST, report["before"], encoded)],
                  [], writer, recheck)
    report["status"] = "MIGRATED"
    return report
