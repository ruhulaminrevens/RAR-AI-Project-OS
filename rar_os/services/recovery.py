"""Scoped local incident rollback, durable-ish duplicate receipt, no financial replay."""
import contextlib
import re
import os
import sqlite3
from ..core.git import require_branch
from ..core.paths import Stop, safe_path
from . import artifacts, staging, migration

INCIDENTS=("stage-rollback","financial-ambiguous","restore-drill")
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def plan(root,kit,kind,incident,target=None):
    if kind not in INCIDENTS or not isinstance(incident,str) or not ID.fullmatch(incident):
        raise Stop("Invalid incident category or ID")
    baseline=require_branch(root,clean=True)
    body={"schema":1,"incident":incident,"category":kind,"head":baseline["head"],
          "branch":baseline["branch"],"status":"PREVIEW","production":False,
          "authorization":"Explicit local preview digest; not authenticated remote approval"}
    if kind=="financial-ambiguous":
        if target is not None:
            raise Stop("No target accepted for ambiguous financial posting")
        body.update(status="BLOCKED",runbook=["Stop automatic retry","Reconcile source voucher identity and destination ledger",
                        "Verify posting/approval independently","Require authorized correction before replay"])
    elif kind=="restore-drill":
        if target is not None:
            raise Stop("No user database target accepted")
        body.update(drill=migration.plan(),runbook=["Run only disposable SQLite rehearsal","Verify original row/schema equivalence"])
    else:
        if target is None:
            raise Stop("Dedicated local stage required")
        stage,dest=staging.plan(root,kit,target,None,None,True)
        receipt=safe_path(dest,"recovery-"+incident.casefold()+".json")
        if receipt.exists():
            raise Stop("Incident already attempted; reconcile receipt before any new recovery")
        # Fail closed on unresolved prior receipts, including different IDs.
        count=0
        with os.scandir(dest) as entries:
            for entry in entries:
                count+=1
                if count>256:
                    raise Stop("Stage recovery inventory exceeds review bound")
                if entry.name.startswith("recovery-") and entry.name.endswith(".json"):
                    prior,_=staging.read_json(dest,entry.name)
                    if not isinstance(prior,dict) or prior.get("status")!="ROLLED_BACK":
                        raise Stop("Unresolved prior recovery receipt; reconcile manually")
        body.update(stage=stage,runbook=["Check previous artifact integrity","Verify loopback smoke","Switch pointer only after checks",
                                       "Inspect receipt and active pointer on interruption"])
    body["plan_digest"]=artifacts.fingerprint(body)
    return body


@contextlib.contextmanager
def lock(dest):
    p=safe_path(dest,"recovery.lock")
    try:
        with p.open("x",encoding="ascii") as stream:
            stream.write("Local recovery lock; reconcile manually if interrupted\n")
    except FileExistsError:
        raise Stop("Recovery active or interrupted")
    try:
        yield
    finally:
        p.unlink()


def execute(root,kit,kind,incident,target,expected,writer):
    p=plan(root,kit,kind,incident,target)
    if p["status"]=="BLOCKED":
        return p
    if expected!=p["plan_digest"]:
        raise Stop("Exact recovery preview digest required")
    if kind=="restore-drill":
        try:
            result=migration.run(p["drill"]["plan_digest"])
        except (Stop,OSError,ValueError,sqlite3.Error):
            return {**p,"status":"FAILED","note":"Disposable restore drill failed; review locally"}
        return {**p,"status":result["status"],"results":result["results"],
                "note":"Disposable isolated drill; no persistent mutation or financial replay"}
    dest=artifacts.external_path(target,root,kit)
    with lock(dest):
        if plan(root,kit,kind,incident,target)!=p:
            raise Stop("Recovery preview changed")
        receipt=safe_path(dest,"recovery-"+incident.casefold()+".json")
        record={"schema":1,"incident":incident,"plan_digest":expected,"status":"PENDING",
                "environment_id":p["stage"]["environment_id"],"before":p["stage"]["before"],
                "candidate":p["stage"]["artifact_sha256"]}
        writer(receipt,artifacts.encode(record),create=True)
        old=artifacts.digest(artifacts.encode(record))
        try:
            result=staging.apply(root,kit,target,None,None,True,p["stage"]["plan_digest"],writer,
                                 pending_recovery=(receipt.name,old))
            record["status"]="ROLLED_BACK" if result["status"]=="ROLLED_BACK" else "FAILED"
        except (Stop,OSError,ValueError):
            record["status"]="FAILED"
        # A failed/partial receipt update remains PENDING and blocks the same ID.
        writer(receipt,artifacts.encode(record),expected=old)
        return {**p,"status":record["status"],"receipt":record,
                "note":"Local advisory receipt only; never retry ambiguous operations automatically"}
