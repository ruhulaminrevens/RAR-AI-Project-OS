"""Disposable native staging of exact trusted RAR starters, not a sandbox.

No package install, external service, arbitrary app code or production target.
Stage archives are temporary and contain exact committed fixture bytes.
"""
import io
import re
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile
from ..core.git import git, require_branch
from ..core.paths import Stop, safe_path
from ..core.runner import run_trusted
from . import artifacts, scaffold

PROFILES=("python","node")


def source(root,kit,profile):
    if profile not in PROFILES:
        raise Stop("Only reviewed Python and Node starter fixtures supported")
    baseline=require_branch(root,clean=True)
    rows=scaffold.plan(kit,profile)
    files={}
    for rel,_,trusted in rows:
        safe_path(root,rel)
        entry=git(root,"ls-tree","-z",baseline["head"],"--",":(literal)"+rel)
        m=re.fullmatch(r"100(?:644|755) blob ([0-9a-f]{40})\t([^\0]+)\0",entry)
        if not m or m.group(2)!=rel:
            raise Stop("Exact committed regular starter file required")
        raw=artifacts.committed_blob(root,m.group(1))
        # Git text conversion may normalize CRLF. The allowed starter is
        # reviewed text; all archived bytes remain the raw committed bytes.
        if raw.replace(b"\r\n",b"\n")!=trusted.replace(b"\r\n",b"\n"):
            raise Stop("Starter differs from trusted fixture; general staging not supported")
        files[rel]=raw
    if require_branch(root,clean=True)!=baseline:
        raise Stop("Source changed during stage review")
    return baseline,files


def archive(files):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_STORED) as z:
        for rel,data in sorted(files.items()):
            info=zipfile.ZipInfo(rel,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data)
    return stream.getvalue()


def plan(root,kit,profile):
    baseline,files=source(root,kit,profile)
    exe=sys.executable if profile=="python" else shutil.which("node")
    raw=archive(files)
    body={"schema":1,"status":"PREVIEW","profile":profile,"root":str(root.resolve()),
          "git":baseline,"executable":str(Path(exe).absolute()) if exe else None,
          "artifact_sha256":artifacts.digest(raw),
          "files":[{"path":p,"sha256":artifacts.digest(d),"size":len(d)} for p,d in sorted(files.items())],
          "scope":"trusted exact starter in disposable extracted native stage",
          "production":False,"network_policy":"no network used by fixed fixture; not OS-isolated"}
    body["plan_digest"]=artifacts.fingerprint(body)
    return body


def execute(root,kit,profile,expected):
    p=plan(root,kit,profile)
    if expected!=p["plan_digest"]:
        raise Stop("Exact native stage preview required")
    if not p["executable"]:
        return {**p,"status":"NOT_RUN","reason":"Native tool unavailable"}
    baseline,files=source(root,kit,profile)
    raw=archive(files)
    if baseline!=p["git"] or artifacts.digest(raw)!=p["artifact_sha256"]:
        raise Stop("Stale native staging input")
    with tempfile.TemporaryDirectory(prefix="rar-native-stage-") as tmp:
        dest=Path(tmp).resolve()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if len(z.infolist())!=len(files) or set(z.namelist())!=set(files):
                raise Stop("Stage archive inventory mismatch")
            for rel,data in files.items():
                if z.read(rel)!=data:
                    raise Stop("Stage artifact byte mismatch")
                target=safe_path(dest,rel)
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open("xb") as stream:
                    stream.write(data)
        exe=p["executable"]
        version=run_trusted([exe,"--version"],dest,10,4096)
        if profile=="python":
            tests=run_trusted([exe,"-B","-m","unittest","discover","-s","tests","-v"],dest,60)
            count=bool(re.search(rb"Ran [1-9][0-9]* tests?",tests.output))
            smoke=run_trusted([exe,"-I","-B","app.py"],dest,30)
        else:
            tests=run_trusted([exe,"--test"],dest,60)
            count=bool(re.search(rb"(?:# tests|tests) [1-9][0-9]*",tests.output))
            smoke=run_trusted([exe,"--input-type=module","-e","import {greet} from './app.mjs'; console.log(greet())"],dest,30)
        verified=all(safe_path(dest,rel).read_bytes()==data for rel,data in files.items())
        checks={"artifact_integrity":"PASS" if verified else "FAIL",
                "native_tests":"PASS" if tests.status=="PASS" and count else "FAIL",
                "native_stage_smoke":"PASS" if smoke.status=="PASS" and smoke.output.strip()==b"Hello, world!" else "FAIL",
                "tool_version":"PASS" if version.status=="PASS" else "FAIL"}
        ver=version.output.decode("ascii","replace").strip()
        if not re.fullmatch(r"(?:Python )?v?[0-9]+\.[0-9]+\.[0-9]+",ver):
            ver="UNVERIFIED"
            checks["tool_version"]="FAIL"
    if require_branch(root,clean=True)!=baseline:
        raise Stop("Source changed during native staging")
    return {**p,"status":"PASS" if all(v=="PASS" for v in checks.values()) else "FAIL",
            "checks":checks,"tool_version":ver,"stage_removed":True,
            "note":"Actual native tests and entrypoint smoke in temporary extracted stage; no server, deployment, dependency install, or hostile-code sandbox"}
