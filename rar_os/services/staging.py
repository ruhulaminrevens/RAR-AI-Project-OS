"""Dedicated local fixture staging with immutable artifact slots and pointer rollback.

Only short-lived in-memory loopback HTTP smoke; never serves a live deployment.
Trusted single-writer directory; advisory lock, no hostile filesystem guarantee.
"""
import contextlib
import json
import os
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading
from pathlib import Path
import uuid
from ..core.paths import Stop, safe_path
from ..core.git import require_branch
from . import artifacts, promotion

MARKER="RAR-LOCAL-STAGE.json"
POINTER="active.json"


def read_json(root, name):
    p=safe_path(root,name)
    if not p.is_file():
        raise Stop("Stage metadata missing")
    with p.open("rb") as s:
        raw=s.read(16385)
    if len(raw)>16384:
        raise Stop("Stage metadata too large")
    try:
        obj=json.loads(raw)
    except ValueError:
        raise Stop("Invalid stage metadata") from None
    return obj,artifacts.digest(raw)


def initialize(root,kit,target,apply,expected,writer):
    dest=artifacts.external_path(target,root,kit)
    if dest.exists():
        raise Stop("Stage requires a new dedicated directory")
    from ..core.git import require_branch
    baseline=require_branch(root,clean=True)
    p={"status":"PREVIEW","operation":"stage-init","target":str(dest),"source_root":str(root.resolve()),
       "head":baseline["head"],"environment":"local-static-fixture"}
    p["plan_digest"]=artifacts.fingerprint(p)
    if apply:
        if expected!=p["plan_digest"]:
            raise Stop("Exact stage-init preview required")
        dest.mkdir()
        writer(dest/MARKER,artifacts.encode({"schema":1,"kind":"local-static-fixture","id":uuid.uuid4().hex,"source_root":str(root.resolve())}),create=True)
        (dest/"slots").mkdir()
        writer(dest/POINTER,artifacts.encode({"active":None,"previous":None}),create=True)
        p["status"]="INITIALIZED"
    return p


def observed(dest):
    marker,_=read_json(dest,MARKER)
    if (not isinstance(marker,dict) or set(marker)!={"schema","kind","id","source_root"} or type(marker["schema"]) is not int or marker["schema"]!=1 or not isinstance(marker["source_root"],str) or
        marker["kind"]!="local-static-fixture" or not isinstance(marker["id"],str) or len(marker["id"])!=32 or
        any(c not in "0123456789abcdef" for c in marker["id"])):
        raise Stop("Not a dedicated local fixture stage")
    ptr,h=read_json(dest,POINTER)
    if not isinstance(ptr,dict) or set(ptr)!={"active","previous"} or any(x is not None and
          (not isinstance(x,str) or not artifacts.HEX.fullmatch(x)) for x in ptr.values()):
        raise Stop("Invalid stage pointer")
    if ptr["active"] is None and ptr["previous"] is not None:
        raise Stop("Invalid stage state")
    if not safe_path(dest,"slots",directory=True).is_dir():
        raise Stop("Missing slots directory")
    return marker,ptr,h


@contextlib.contextmanager
def lock(dest):
    p=safe_path(dest,"stage.lock")
    try:
        with p.open("x",encoding="ascii") as s:
            s.write("Local advisory lock; manual reconciliation if interrupted\n")
    except FileExistsError:
        raise Stop("Stage busy or interrupted; inspect before retry") from None
    try:
        yield
    finally:
        p.unlink()


def slot(dest,sha):
    if not isinstance(sha,str) or not artifacts.HEX.fullmatch(sha):
        raise Stop("Invalid slot digest")
    folder=safe_path(dest,"slots/"+sha,directory=True)
    if not folder.is_dir():
        raise Stop("Stage slot missing")
    raw=artifacts.read_archive(folder/"artifact.zip")
    manifest,files=artifacts.inspect(raw,sha)
    for rel,data in files.items():
        p=safe_path(folder,rel)
        if not p.is_file() or p.stat().st_size!=len(data) or p.read_bytes()!=data:
            raise Stop("Stage slot integrity failed")
    expected = {"artifact.zip", *files}
    seen = set()
    for base, dirs, names in os.walk(folder, followlinks=False):
        for name in dirs:
            safe_path(folder, (Path(base)/name).relative_to(folder), directory=True)
        for name in names:
            rel = (Path(base)/name).relative_to(folder).as_posix()
            if rel not in expected:
                raise Stop("Unexpected stage slot file")
            seen.add(rel)
        if len(seen)>len(expected):
            raise Stop("Unexpected stage slot inventory")
    if seen!=expected:
        raise Stop("Incomplete slot inventory")
    if manifest["profile"]=="static-web" and not artifacts.static_smoke(files):
        raise Stop("Stage slot smoke failed")
    return manifest


def http_smoke(dest, sha):
    """Serve only verified immutable artifact bytes, no disk serving or JS."""
    folder=safe_path(dest,"slots/"+sha,directory=True)
    _,files=artifacts.inspect(artifacts.read_archive(folder/"artifact.zip"),sha)
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            rel=self.path.removeprefix("/")
            if rel not in files or self.path!="/"+rel:
                self.send_error(404)
                return
            data=files[rel]
            self.send_response(200)
            self.send_header("Content-Length",str(len(data)))
            self.send_header("Content-Type","application/octet-stream")
            self.end_headers()
            self.wfile.write(data)
        def log_message(self,*args):
            pass
    with HTTPServer(("127.0.0.1",0),Handler) as server:
        server.timeout=2
        thread=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":0.02},daemon=True)
        thread.start()
        try:
            for rel,data in files.items():
                conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
                try:
                    conn.request("GET","/"+rel)
                    response=conn.getresponse()
                    if response.status!=200 or response.read(len(data)+1)!=data:
                        raise Stop("Local HTTP smoke failed")
                finally:
                    conn.close()
        except (OSError,http.client.HTTPException):
            raise Stop("Local HTTP smoke unavailable") from None
        finally:
            server.shutdown()
            thread.join(timeout=3)
    return True


def plan(root,kit,target,raw,sha,rollback=False):
    baseline=require_branch(root,clean=True)
    dest=artifacts.external_path(target,root,kit)
    marker,ptr,h=observed(dest)
    if marker["source_root"]!=str(root.resolve()):
        raise Stop("Stage belongs to another source project")
    if ptr["active"]:
        current=slot(dest,ptr["active"])
    else:
        current=None
    if rollback:
        if not ptr["previous"]:
            raise Stop("No verified previous artifact")
        candidate=ptr["previous"]
        m=slot(dest,candidate)
        gate={"status":"READY_FOR_LOCAL_REVIEW","checks":{"previous_slot":"PASS"}}
    else:
        gate=promotion.plan(root,raw,sha,kit)
        if gate["status"]!="READY_FOR_LOCAL_REVIEW":
            raise Stop("Local promotion gates blocked")
        candidate=sha
        m,_=artifacts.inspect(raw,sha)
        if current and current["profile"]!=m["profile"]:
            raise Stop("A stage holds one profile; use a new stage for a different profile")
        if current and tuple(map(int,m["version"].split(".")))<=tuple(map(int,current["version"].split("."))):
            raise Stop("New promotion version must exceed active version; use rollback for prior artifact")
    body={"status":"PREVIEW","operation":"rollback" if rollback else "stage",
          "target":str(dest),"environment_id":marker["id"],"pointer_sha256":h,
          "before":ptr,"artifact_sha256":candidate,"version":m["version"],"profile":m["profile"],
          "source_head":m["head"],"reviewed_head":baseline["head"],"reviewed_branch":baseline["branch"],"gate":gate,"production":False}
    body["plan_digest"]=artifacts.fingerprint(body)
    return body,dest


def recovery_guard(dest, pending=None):
    """No legacy mutation bypass of an unresolved incident receipt.

    Internal recovery call may consume its exact PENDING receipt while the
    recovery lock exists. This is not authenticated distributed authorization.
    """
    lock_exists=safe_path(dest,"recovery.lock").exists()
    if lock_exists != (pending is not None):
        raise Stop("Recovery active/interrupted; inspect before mutation")
    matched=False
    with os.scandir(dest) as entries:
        for i,entry in enumerate(entries):
            if i>=256:
                raise Stop("Stage recovery inventory exceeds review bound")
            name=entry.name
            if not name.startswith("recovery-") or not name.endswith(".json"):
                continue
            value,h=read_json(dest,name)
            if not isinstance(value,dict):
                raise Stop("Invalid recovery receipt")
            if value.get("status")=="ROLLED_BACK":
                continue
            if pending==(name,h) and value.get("status")=="PENDING":
                matched=True
                continue
            raise Stop("Unresolved recovery receipt; reconcile manually")
    if pending is not None and not matched:
        raise Stop("Exact pending recovery receipt required")


def apply(root,kit,target,raw,sha,rollback,expected,writer,*,pending_recovery=None):
    p,dest=plan(root,kit,target,raw,sha,rollback)
    if expected!=p["plan_digest"]:
        raise Stop("Exact staging or rollback preview digest required")
    with lock(dest):
        recovery_guard(dest,pending_recovery)
        latest,_=plan(root,kit,target,raw,sha,rollback)
        if latest!=p:
            raise Stop("Staging state changed")
        candidate=p["artifact_sha256"]
        if not rollback:
            folder=safe_path(dest,"slots/"+candidate,directory=True)
            if folder.exists():
                slot(dest,candidate)
            else:
                _,files=artifacts.inspect(raw,candidate)
                folder.mkdir()
                writer(folder/"artifact.zip",raw,create=True)
                for rel,data in files.items():
                    writer(safe_path(folder,rel),data,create=True)
                slot(dest,candidate)
        else:
            slot(dest,candidate)
        # No pointer change until candidate is fully verified.
        if p["profile"]=="static-web":
            if not http_smoke(dest,candidate):
                raise Stop("Local HTTP smoke failed")
        else:
            native=artifacts.native_smoke(safe_path(dest,"slots/"+candidate,directory=True),p["profile"])
            if native["status"]!="PASS":
                raise Stop("Native stage smoke "+native["status"]+"; pointer unchanged")
        # Re-verify bytes and inventory: a smoke run must not leave or change files.
        slot(dest,candidate)
        recovery_guard(dest,pending_recovery)
        current_source=require_branch(root,clean=True)
        if current_source["head"]!=p["reviewed_head"] or current_source["branch"]!=p["reviewed_branch"]:
            raise Stop("Reviewed source changed during staging")
        before=p["before"]
        writer(safe_path(dest,POINTER),artifacts.encode({"active":candidate,"previous":before["active"]}),
               expected=p["pointer_sha256"])
        p["status"]="ROLLED_BACK" if rollback else "STAGED"
        if p["profile"]=="static-web":
            p["http_smoke"]="PASS"
        else:
            p["native_smoke"]=native["checks"]
    return p
