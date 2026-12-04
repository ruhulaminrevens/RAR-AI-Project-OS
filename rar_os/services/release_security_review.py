"""Run installed Bandit on actual runtime source; emit value-free review evidence."""
import importlib.metadata
import json
from pathlib import Path
import re
import subprocess
import sys
from .release_candidate import ROOT,git

def review():
    run=subprocess.run([sys.executable,"-m","bandit","-q","-r","rar_os","rar.py","install.py","publish.py",
                        "--ignore-nosec","-f","json"],cwd=ROOT,capture_output=True,timeout=120)
    if run.returncode not in (0,1) or len(run.stdout)>4*1024*1024:
        raise ValueError("Scanner did not complete within bounds")
    data=json.loads(run.stdout)
    if data.get("errors") or not isinstance(data.get("results"),list) or not isinstance(data.get("metrics"),dict):
        raise ValueError("Incomplete scanner evidence")
    counts={s:0 for s in ("LOW","MEDIUM","HIGH","UNDEFINED")}
    findings=[]
    for item in data["results"]:
        sev=item["issue_severity"]
        counts[sev]+=1
        path=item["filename"].replace("\\","/").removeprefix("./")
        if not re.fullmatch(r"(?:rar_os/[A-Za-z0-9_/]+\.py|rar\.py|install\.py|publish\.py)",path):
            raise ValueError("Unexpected scanner path")
        rule=item["test_id"]
        if not re.fullmatch(r"B[0-9]{3}",rule):
            raise ValueError("Unexpected scanner rule")
        findings.append({"path":path,"line":item["line_number"],"rule":rule,"severity":sev})
    scanned=len([x for x in data["metrics"] if x!="_totals"])
    if not scanned or bool(findings)!=(run.returncode==1):
        raise ValueError("Incomplete scanner result")
    return {"status":"BLOCKED" if counts["HIGH"] else "REVIEW" if findings else "PASS",
            "head":git("rev-parse","HEAD").decode().strip(),"scanner":"Bandit",
            "version":importlib.metadata.version("bandit"),"files_scanned":scanned,
            "severity_counts":counts,"findings":findings,"release_authorized":False,
            "note":"Actual scanner output projected to rule/path/line; human triage and dependency review still required"}

def main():
    try:
        result=review()
        print(json.dumps(result,indent=2))
        return 1 if result["status"]=="BLOCKED" else 0
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError):
        print("Scanner evidence unavailable",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
