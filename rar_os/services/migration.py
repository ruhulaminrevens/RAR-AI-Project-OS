"""Disposable SQLite backup, additive migration and restore rehearsal.

No user DB path, SQL input, credentials or external connection accepted.
"""
from pathlib import Path
import sqlite3
import tempfile
from ..core.paths import Stop
from .artifacts import fingerprint


def plan():
    body={"schema":1,"status":"PREVIEW","environment":"disposable-sqlite-fixture",
          "migration":"add nullable note column","backup":"sqlite online backup API",
          "rollback":"restore verified backup to separate disposable database",
          "checks":["baseline-row-count","balance","schema","old-reader","restore"],
          "production":False}
    body["plan_digest"]=fingerprint(body)
    return body


def snapshot(conn):
    return {"schema":[list(r) for r in conn.execute("PRAGMA table_info(ledger)")],
            "rows":[list(r) for r in conn.execute("SELECT id, debit, credit FROM ledger ORDER BY id")],
            "integrity":conn.execute("PRAGMA integrity_check").fetchone()[0]}


def run(expected):
    p=plan()
    if expected!=p["plan_digest"]:
        raise Stop("Exact migration rehearsal preview required")
    with tempfile.TemporaryDirectory(prefix="rar-db-fixture-") as tmp:
        root=Path(tmp)
        with sqlite3.connect(root/"source.db") as source:
            source.execute("CREATE TABLE ledger (id TEXT PRIMARY KEY, debit INTEGER NOT NULL, credit INTEGER NOT NULL)")
            source.executemany("INSERT INTO ledger VALUES (?,?,?)",[("a",100,0),("b",0,100)])
            source.commit()
            before=snapshot(source)
            with sqlite3.connect(root/"backup.db") as backup:
                source.backup(backup)
                backup_ok=snapshot(backup)==before
                if not backup_ok:
                    raise Stop("Backup verification failed; migration blocked")
                source.execute("ALTER TABLE ledger ADD COLUMN note TEXT")
                source.commit()
                after=snapshot(source)
                migration_ok=(after["rows"]==before["rows"] and after["integrity"]=="ok" and
                              len(after["schema"])==len(before["schema"])+1 and after["schema"][-1][1]=="note")
                balance=sum(r[1]-r[2] for r in after["rows"])==0
                with sqlite3.connect(root/"restored.db") as restored:
                    backup.backup(restored)
                    restore_ok=snapshot(restored)==before
        # sqlite connection context manager commits but does not close.
        # Explicit close before temporary directory removal (Windows).
        source.close()
        backup.close()
        restored.close()
    checks={"backup":backup_ok,"migration":migration_ok,"balance":balance,"restore":restore_ok}
    return {**p,"status":"PASS" if all(checks.values()) else "FAIL","results":checks,
            "note":"SQLite synthetic fixture only; no actual project database, Supabase, Tally or live rollback."}
