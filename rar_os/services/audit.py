"""Optional reviewed scanners; no install, raw findings or implicit network."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from ..core.git import state, require_branch
from ..core.paths import Stop, safe_path
from ..core.runner import run_trusted
from .quality import tracked, read
from .context import DENY_PATH, sensitive

TOOLS = ("bandit", "npm")
MAX_FILES = 64
MAX_TOTAL = 2_000_000


def inputs(root, tool, unit):
    cwd = safe_path(root, unit, directory=True)
    if not cwd.is_dir():
        raise Stop("Unit missing")
    prefix = "" if unit == "." else unit + "/"
    paths = [p[len(prefix):] for p in tracked(root) if p.startswith(prefix)]
    if tool == "bandit":
        names = sorted(p for p in paths if p.endswith(".py")
                       and not p.startswith(("vendor/", "node_modules/")))
    elif tool == "npm":
        names = ["package.json", "package-lock.json"]
        if not all(n in paths for n in names):
            raise Stop("npm audit requires tracked package.json and package-lock.json")
    else:
        raise Stop("Unsupported audit tool")
    if not names or len(names) > MAX_FILES:
        raise Stop("Choose a nonempty smaller audit scope")
    out = {}
    for name in names:
        if sensitive(name) or DENY_PATH.search(name):
            raise Stop("Sensitive audit path requires separate review")
        raw = read(cwd, name)
        if raw is None:
            raise Stop("Tracked audit input missing")
        out[name] = raw
    if sum(map(len, out.values())) > MAX_TOTAL:
        raise Stop("Audit inputs exceed total size bound")
    return out


def tool_identity(tool):
    if tool == "bandit":
        try:
            version = importlib.metadata.version("bandit")
        except importlib.metadata.PackageNotFoundError:
            return None
        return {"path": str(Path(sys.executable).absolute()), "version": version}
    exe = shutil.which("npm")
    # Existing runner explicitly refuses arbitrary Windows batch commands.
    if not exe or os.name == "nt":
        return None
    return {"path": str(Path(exe).absolute()), "version": "not independently verified"}


def plan(root, tool, unit):
    s = state(root)
    data = inputs(root, tool, unit)
    info = tool_identity(tool)
    p = {"schema": 1, "tool": tool, "unit": unit, "git": s,
         "root": str(root), "tool_identity": info, "network_required": tool == "npm",
         "input_count": len(data),
         "inputs": [{"sha256": hashlib.sha256(v).hexdigest(), "path": k} for k,v in data.items()],
         "status": "PREVIEW", "execution": "NOT_RUN",
         "note": ("npm audit sends dependency names/versions to the public npm registry; explicit --allow-network required; no fix/install"
                  if tool == "npm" else "Bandit local Python SAST on temporary tracked source copies; no automatic install")}
    p["plan_digest"] = hashlib.sha256(json.dumps(p, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return p


def summarize(tool, output, exit_code, expected_files=None):
    # Runner merges stderr into stdout; any unexpected format fails closed.
    try:
        v = json.loads(output)
        if not isinstance(v, dict):
            raise ValueError()
        if tool == "bandit":
            rows, errors, metrics = v["results"], v["errors"], v["metrics"]
            if not isinstance(rows, list) or not isinstance(errors, list) or not isinstance(metrics, dict):
                raise ValueError()
            counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "UNDEFINED": 0}
            for row in rows:
                counts[row["issue_severity"]] += 1
            scanned = len([k for k in metrics if k != "_totals"])
            if errors or not scanned or scanned != expected_files or exit_code not in (0,1) or bool(rows) != (exit_code == 1):
                return {"status": "NOT_RUN", "reason": "Incomplete SAST execution", "scanned": scanned}
            return {"status": "FAIL" if counts["HIGH"] else "REVIEW" if rows else "PASS",
                    "severity_counts": counts, "scanned": scanned}
        meta = v["metadata"]["vulnerabilities"]
        keys = ("info","low","moderate","high","critical","total")
        counts = {k:meta[k] for k in keys}
        if (not all(type(x) is int and x >= 0 for x in counts.values())
            or sum(counts[k] for k in keys[:-1]) != counts["total"]
            or "error" in v or exit_code not in (0,1)
            or bool(counts["total"]) != (exit_code == 1)):
            raise ValueError()
        return {"status": "FAIL" if counts["high"] or counts["critical"] else
                "REVIEW" if counts["total"] else "PASS", "severity_counts": counts}
    except (ValueError, KeyError, TypeError, UnicodeError):
        return {"status": "NOT_RUN", "reason": "Unexpected or incomplete scanner output; raw output withheld"}


def execute(root, tool, unit, expected_digest, allow_network=False):
    s = require_branch(root, clean=True)
    p = plan(root, tool, unit)
    if p["plan_digest"] != expected_digest or p["git"] != s:
        raise Stop("Exact clean task-branch audit preview required")
    if p["network_required"] and not allow_network:
        raise Stop("Explicit --allow-network required for dependency metadata transfer")
    if not p["tool_identity"]:
        return {"status": "NOT_RUN", "reason": "Reviewed scanner unavailable on this platform"}
    data = inputs(root, tool, unit)
    if [{"sha256":hashlib.sha256(v).hexdigest(),"path":k} for k,v in data.items()] != p["inputs"]:
        raise Stop("Audit inputs changed after preview")
    with tempfile.TemporaryDirectory(prefix="rar-audit-") as tmp:
        folder = Path(tmp).resolve()
        for rel, raw in data.items():
            dest = safe_path(folder, rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as f:
                f.write(raw)
        exe = p["tool_identity"]["path"]
        if tool == "bandit":
            argv = [exe,"-I","-m","bandit","-q","-f","json","--ignore-nosec",
                    *["./"+k for k in data]]
        else:
            empty = folder / "empty.npmrc"
            empty.touch()
            argv = [exe,"audit","--package-lock-only","--ignore-scripts","--json","--audit-level=low",
                    "--registry=https://registry.npmjs.org/","--userconfig="+str(empty),
                    "--globalconfig="+str(empty),"--cache="+str(folder/"cache")]
        result = run_trusted(argv, folder, 120, 1048576)
        if result.reason not in ("", "nonzero exit"):
            summary = {"status":"NOT_RUN","reason":"Scanner runner did not complete"}
        else:
            summary = summarize(tool, result.output, result.exit_code, len(data))
    if state(root) != s:
        summary = {"status":"NOT_RUN","reason":"Project changed during audit"}
    return {"schema":1, "tool":tool, "head":s["head"], "plan_digest":expected_digest,
            **summary, "full_security_gate":"NOT_RUN",
            "note":"Scope-specific local evidence only; raw scanner results withheld."}
