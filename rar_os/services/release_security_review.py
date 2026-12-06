"""Run installed Bandit on actual runtime source; emit value-free review evidence."""
import importlib.metadata
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from .release_candidate import ROOT,git,tree

def clean_head():
    head=git("rev-parse","HEAD").decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}",head) or git("status","--porcelain","--untracked-files=all"):
        raise ValueError("Clean exact source required")
    return head


def runtime_files(head):
    files={p:raw for p,raw in tree(ROOT,head).items()
           if p in {"rar.py","install.py","publish.py"} or (p.startswith("rar_os/") and p.endswith(".py"))}
    if not {"rar.py","install.py","publish.py","rar_os/__init__.py"}.issubset(files):
        raise ValueError("Incomplete runtime inventory")
    if any(not re.fullmatch(r"(?:rar_os/[A-Za-z0-9_/]+\.py|rar\.py|install\.py|publish\.py)",p)
           or "" in p.split("/") for p in files) or len({p.casefold() for p in files})!=len(files):
        raise ValueError("Unsafe runtime inventory")
    return files


def _normalize_scanner_path(raw):
    if not isinstance(raw,str) or not raw:
        raise ValueError("Unexpected scanner path")
    path=raw.replace("\\","/")
    while path.startswith("./"):
        path=path[2:]
    return path


def review():
    head=clean_head()
    files=runtime_files(head)
    with tempfile.TemporaryDirectory(prefix="rar-release-sast-") as tmp:
        folder=Path(tmp)
        for path,raw in files.items():
            dest=folder/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(raw)
        run=subprocess.run([sys.executable,"-I","-m","bandit","-q","--ignore-nosec","-f","json",
                            *["./"+p for p in sorted(files)]],cwd=folder,capture_output=True,timeout=120)
    if run.returncode not in (0,1) or len(run.stdout)>4*1024*1024:
        raise ValueError("Scanner did not complete within bounds")
    data=json.loads(run.stdout)
    if data.get("errors") != [] or not isinstance(data.get("results"),list) or not isinstance(data.get("metrics"),dict):
        raise ValueError("Incomplete scanner evidence")
    counts={s:0 for s in ("LOW","MEDIUM","HIGH","UNDEFINED")}
    findings=[]
    for item in data["results"]:
        sev=item["issue_severity"]
        counts[sev]+=1
        path=_normalize_scanner_path(item["filename"])
        if path not in files:
            raise ValueError("Unexpected scanner path")
        rule=item["test_id"]
        if not re.fullmatch(r"B[0-9]{3}",rule):
            raise ValueError("Unexpected scanner rule")
        findings.append({"path":path,"line":item["line_number"],"rule":rule,"severity":sev})
    metric_paths=[_normalize_scanner_path(x) for x in data["metrics"] if x!="_totals"]
    scanned=len(metric_paths)
    if set(metric_paths)!=set(files) or scanned!=len(files) or bool(findings)!=(run.returncode==1):
        raise ValueError("Incomplete scanner result")
    if clean_head()!=head:
        raise ValueError("Source changed during scan")
    return {"status":"BLOCKED" if counts["HIGH"] else "REVIEW" if findings else "PASS",
            "head":head,"scanner":"Bandit",
            "version":importlib.metadata.version("bandit"),"files_scanned":scanned,
            "severity_counts":counts,"findings":findings,"release_authorized":False,
            "note":"Exact committed runtime snapshot; scanner output projected to rule/path/line; human triage and dependency review still required"}

def main():
    try:
        result=review()
        print(json.dumps(result,indent=2))
        return 1 if result["status"]=="BLOCKED" else 0
    except (ValueError,OSError,KeyError,TypeError,AttributeError,subprocess.SubprocessError):
        print("Scanner evidence unavailable",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
