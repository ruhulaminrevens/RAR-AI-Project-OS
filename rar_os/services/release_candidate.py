"""Verify exact source archive and exercise extracted kit. Never publishes."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
PREFIX="rar-ai-project-os-candidate/"
MAX_TOTAL=32*1024*1024
MAX_FILES=1000


def git(*args,root=ROOT):
    p=subprocess.run(["git","-C",str(root),*args],check=True,capture_output=True,timeout=60)
    return p.stdout


def verify(raw,expected):
    if len(raw)>MAX_TOTAL:
        raise ValueError("Archive exceeds limit")
    result={}
    seen=set()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows=z.infolist()
        if len(rows)>MAX_FILES*2 or sum(x.file_size for x in rows)>MAX_TOTAL:
            raise ValueError("Archive inventory exceeds limit")
        if len({x.filename for x in rows})!=len(rows):
            raise ValueError("Duplicate ZIP entries")
        for x in rows:
            name=x.filename
            if not name.startswith(PREFIX):
                raise ValueError("Wrong archive prefix")
            rel=name[len(PREFIX):].rstrip("/")
            mode=x.external_attr>>16
            if x.is_dir():
                if rel and (any(p in ("",".","..") for p in rel.split("/")) or "\\" in rel or ":" in rel or ".git" in rel.split("/")):
                    raise ValueError("Unsafe directory")
                continue
            # git archive uses DOS mode 0 for ordinary non-executable files.
            # The independent exact tree inventory already requires regular blobs.
            regular=stat.S_ISREG(mode) or (x.create_system==0 and x.external_attr==0)
            if (not rel or any(p in ("",".","..") or p.casefold()==".git" for p in rel.split("/"))
                or "\\" in rel or ":" in rel or not regular
                or x.flag_bits&1 or rel.casefold() in seen or x.file_size>2*1024*1024):
                raise ValueError("Unsafe archive entry")
            seen.add(rel.casefold())
            result[rel]=z.read(x)
    if result!=expected:
        raise ValueError("Archive differs from exact committed tree")
    return result


def tree(root,head):
    raw=git("ls-tree","-r","-z",head,root=root)
    files={}
    total=0
    for row in raw.split(b"\0"):
        if not row:
            continue
        meta,name=row.split(b"\t",1)
        mode,kind,oid=meta.decode("ascii").split()
        if mode not in ("100644","100755") or kind!="blob":
            raise ValueError("Only regular committed blobs allowed")
        size=int(git("cat-file","-s",oid,root=root))
        total+=size
        if size>2*1024*1024 or total>MAX_TOTAL or len(files)>=MAX_FILES:
            raise ValueError("Tree exceeds packaging bounds")
        data=git("cat-file","blob",oid,root=root)
        if len(data)!=size:
            raise ValueError("Blob size mismatch")
        files[name.decode("utf-8")]=data
    return files


def canonical_archive(files):
    raw=io.BytesIO()
    with zipfile.ZipFile(raw,"w",compression=zipfile.ZIP_STORED) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(PREFIX+name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data)
    return raw.getvalue()


def build(root,out):
    root=root.resolve()
    out=out.resolve()
    if out.exists() or out==root or root in out.parents or out in root.parents or not out.parent.is_dir():
        raise ValueError("Use new external candidate directory")
    head=git("rev-parse","HEAD",root=root).decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}",head) or git("status","--porcelain","--untracked-files=all",root=root):
        raise ValueError("Clean exact source required")
    expected=tree(root,head)
    raw=canonical_archive(expected)
    if raw!=canonical_archive(tree(root,head)):
        raise ValueError("Archive reproducibility failed")
    files=verify(raw,expected)
    required={"rar.py","install.py","publish.py","VERSION","README.md","rar_os/core/contracts.py",
              "scaffolds/static-web/index.html","template/AGENTS.md","docs/v3/RELEASE_GATE.json"}
    if not required.issubset(files):
        raise ValueError("Candidate incomplete")
    with tempfile.TemporaryDirectory(prefix="rar-extracted-") as temp:
        kit=Path(temp)/"kit"
        kit.mkdir()
        for name,data in files.items():
            p=kit.joinpath(*PurePosixPath(name).parts)
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open("xb") as stream:
                stream.write(data)
        for args in (["rar.py","--version"],["rar.py","--help"],["rar.py","skills"],
                     ["rar.py","framework"],["install.py","--help"],["publish.py"],
                     ["-m","unittest","discover","-s","tests","-p","test_phase5_pilots.py","-v"],
                     ["-m","unittest","discover","-s","tests","-p","test_t360_r1.py","-v"]):
            result=subprocess.run([sys.executable,*args],cwd=kit,capture_output=True,timeout=180)
            if result.returncode:
                raise ValueError("Extracted kit smoke failed: "+args[0])
    if git("rev-parse","HEAD",root=root).decode().strip()!=head or git("status","--porcelain","--untracked-files=all",root=root):
        raise ValueError("Source changed")
    out.mkdir()
    name="rar-ai-project-os-candidate.zip"
    sha=hashlib.sha256(raw).hexdigest()
    (out/name).write_bytes(raw)
    (out/(name+".sha256")).write_text(sha+"  "+name+"\n",encoding="ascii")
    report={"schema":1,"status":"PASS","head":head,"version":files["VERSION"].decode().strip(),
            "files":len(files),"sha256":sha,"reproducible_same_git":True,"archive_format":"canonical-committed-blob-zip","extracted_smoke":"PASS",
            "release_authorized":False,"provenance":"unsigned CI candidate, not published release"}
    (out/"candidate.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report


def release_gate(root,expected):
    head=git("rev-parse","HEAD",root=root).decode().strip()
    if expected!=head:
        raise ValueError("Dispatch SHA mismatch")
    # Hard hold: neither a local JSON PASS nor a workflow input can authorize
    # publication. Future reviewed policy change must restore write access.
    raise ValueError("Release publication held: T360 mandatory gates and independent approval unresolved")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--out")
    group.add_argument("--release-gate")
    a=p.parse_args()
    try:
        if a.release_gate:
            release_gate(ROOT,a.release_gate)
        else:
            print(json.dumps(build(ROOT,Path(a.out)),indent=2))
        return 0
    except (ValueError,OSError,subprocess.SubprocessError,zipfile.BadZipFile) as e:
        print("BLOCKED: "+str(e),file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
