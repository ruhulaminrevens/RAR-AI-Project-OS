"""Point-in-time local probes. No scheduler, telemetry upload, or live SLA claim."""
from datetime import datetime, timezone
import json
import re
import socket
import time
from pathlib import Path
from ..core import evidence, journal
from ..core.git import state
from ..core.paths import Stop, safe_path, linked
from . import artifacts, staging

STATES = {"PASS","FAIL","STALE","UNAVAILABLE","NOT_CONFIGURED","NOT_RUN","REVIEW"}


def row(name, status, detail):
    if status not in STATES:
        raise Stop("Invalid health state")
    return {"name":name,"status":status,"detail":detail}


def loopback(port, timeout):
    if type(port) is not int or not 1 <= port <= 65535 or not 0.1 <= timeout <= 3:
        raise Stop("Loopback port or timeout outside bounds")
    start=time.monotonic()
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as client:
            client.settimeout(timeout)
            client.connect(("127.0.0.1",port))
        status,detail="PASS","TCP connection accepted; application health not measured"
    except socket.timeout:
        status,detail="UNAVAILABLE","Loopback TCP timeout"
    except OSError:
        status,detail="UNAVAILABLE","Loopback TCP connection unavailable"
    return {**row("loopback_tcp",status,detail),"elapsed_ms":round((time.monotonic()-start)*1000,2)}


def validation(root, observed, required, path, max_age, now):
    if required is None:
        return row("validation","UNAVAILABLE","Manifest or required check configuration unavailable")
    if not required:
        return row("validation","NOT_CONFIGURED","No required local checks configured")
    if path is None or not path.exists():
        return row("validation","NOT_RUN","No local validation evidence")
    if any(linked(x) for x in (path,*path.parents)):
        return row("validation","UNAVAILABLE","Unsafe evidence location")
    try:
        with path.open("rb") as stream:
            raw=stream.read(262145)
        if len(raw)>262144:
            raise ValueError()
        ev=json.loads(raw)
        if not isinstance(ev,dict):
            raise ValueError()
        stamp=datetime.fromisoformat(ev["utc"])
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError()
        age=(now-stamp).total_seconds()
        if age<0:
            return row("validation","UNAVAILABLE","Evidence time is in the future")
        if (ev.get("head"),ev.get("branch"))!=(observed["head"],observed["branch"]) or observed["dirty"] or age>max_age:
            return row("validation","STALE","Evidence expired or source identity changed")
        ok=evidence.current(ev,observed,required)
        return {**row("validation","PASS" if ok else "FAIL","Current local checks passed" if ok else "Required local checks did not pass"),
                "age_seconds":int(age),"evidence_sha256":artifacts.digest(raw)}
    except (OSError,ValueError,KeyError,TypeError,OverflowError):
        return row("validation","UNAVAILABLE","Invalid or unavailable evidence")


def snapshot(root, kit, *, required=None, evidence_path=None, stage=None,
             port=None, timeout=1.0, max_age=3600):
    if not 1<=max_age<=86400:
        raise Stop("Evidence age must be 1..86400 seconds")
    now=datetime.now(timezone.utc)
    checks=[]
    try:
        observed=state(root)
        checks.append(row("git","REVIEW" if observed["dirty"] else "PASS",
                          "Dirty worktree" if observed["dirty"] else "Clean worktree observed"))
        checks.append(validation(root,observed,required,evidence_path,max_age,now))
    except (Stop,OSError,ValueError):
        observed=None
        checks.extend([row("git","UNAVAILABLE","Git state unavailable"),row("validation","UNAVAILABLE","Source identity unavailable")])
    try:
        marker=safe_path(root,journal.MARKER)
        checks.append(row("template_transaction","REVIEW" if marker.exists() else "PASS",
                          "Interrupted transaction; inspect journal" if marker.exists() else "No interruption marker"))
    except (Stop,OSError):
        checks.append(row("template_transaction","UNAVAILABLE","Transaction marker unavailable"))
    if stage is None:
        checks.append(row("local_stage","NOT_CONFIGURED","No local stage selected"))
    else:
        try:
            dest=artifacts.external_path(stage,root,kit)
            marker,ptr,_=staging.observed(dest)
            if marker["source_root"]!=str(root.resolve()):
                raise Stop("Wrong source")
            if safe_path(dest,"stage.lock").exists() or safe_path(dest,"recovery.lock").exists():
                checks.append(row("local_stage","REVIEW","Stage or recovery operation interrupted or active"))
            elif ptr["active"] is None:
                checks.append(row("local_stage","NOT_RUN","No active artifact"))
            else:
                m=staging.slot(dest,ptr["active"])
                checks.append({**row("local_stage","PASS","Active local artifact integrity verified"),
                               "artifact_sha256":ptr["active"],"artifact_head":m["head"],
                               "version":m["version"]})
        except (Stop,OSError,ValueError):
            checks.append(row("local_stage","FAIL","Local stage invalid or unavailable; inspect manually"))
    checks.append(loopback(port,timeout) if port is not None else row("loopback_tcp","NOT_CONFIGURED","No explicit loopback endpoint"))
    checks.extend([row("remote_monitoring","NOT_CONFIGURED","No monitoring service configured"),
                   row("production_backup","NOT_RUN","No production backup verification"),
                   row("financial_sync","NOT_CONFIGURED","No live ledger or bridge connection")])
    if observed is not None:
        try:
            if state(root)!=observed:
                checks=[row(x["name"],"STALE","Source changed during observation") if x["name"] in ("git","validation") else x for x in checks]
        except (Stop,OSError):
            checks=[row(x["name"],"UNAVAILABLE","Source identity unavailable after observation") if x["name"] in ("git","validation") else x for x in checks]
    return {"schema":1,"observed_utc":now.isoformat(),"max_age_seconds":max_age,
            "head":observed["head"] if observed else None,
            "source_identity":artifacts.fingerprint(observed) if observed else None,"checks":checks,
            "mode":"POINT_IN_TIME","continuous_monitoring":False,
            "note":"Local evidence only, not signed attestation, production readiness or an uptime SLA."}
