"""Local observation/recovery tests, no live environment."""
import contextlib
import io
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch

import rar
from rar_os.services import observability, recovery, command_center, artifacts, staging
from rar_os.core.paths import Stop


class Reliability(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.parent=Path(self.tmp.name).resolve()
        self.root=self.parent/"project"
        self.root.mkdir()
        self.git("init","-b","ai/fixture")
        self.write("index.html",'<html lang="en"><title>Fixture</title><body>One</body></html>')
        self.commit()
        self.stage=self.parent/"stage"
    def git(self,*args):
        return subprocess.run(["git","-C",str(self.root),*args],capture_output=True,check=True)
    def write(self,rel,text):
        p=self.root/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(text,encoding="utf-8")
    def commit(self):
        self.git("add",".")
        self.git("-c","user.name=Fixture","-c","user.email=test@example.invalid","commit","-m","fixture")
    def cli(self,*args):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            code=rar.main(["--root",str(self.root),*args])
        return code,out.getvalue(),err.getvalue()
    def rows(self,snap):
        return {r["name"]:r for r in snap["checks"]}
    def test_missing_and_current_stale_evidence(self):
        required=[["python","-m","unittest"]]
        path=self.parent/"validation.json"
        def snap():
            return self.rows(observability.snapshot(self.root,rar.KIT,required=required,evidence_path=path,max_age=60))
        self.assertEqual(snap()["validation"]["status"],"NOT_RUN")
        s=rar.state(self.root)
        now=datetime.now(timezone.utc)
        ev={"utc":now.isoformat(),"head":s["head"],"branch":s["branch"],"clean":True,"passed":True,
            "checks":[{"command":required[0],"status":"PASS","exit":0}],"raw":"PRIVATE_FIXTURE_CONTENT"}
        path.write_text(json.dumps(ev),encoding="utf-8")
        self.assertEqual(snap()["validation"]["status"],"PASS")
        self.assertNotIn("PRIVATE_FIXTURE_CONTENT",json.dumps(snap()))
        ev["utc"]=(now-timedelta(minutes=10)).isoformat()
        path.write_text(json.dumps(ev),encoding="utf-8")
        self.assertEqual(snap()["validation"]["status"],"STALE")
        ev["utc"]=(now+timedelta(minutes=10)).isoformat()
        path.write_text(json.dumps(ev),encoding="utf-8")
        self.assertEqual(snap()["validation"]["status"],"UNAVAILABLE")
        ev["utc"]=now.isoformat()
        ev["checks"][0]["status"]="FAIL"
        path.write_text(json.dumps(ev),encoding="utf-8")
        self.assertEqual(snap()["validation"]["status"],"FAIL")
        self.write("index.html","dirty")
        self.assertEqual(snap()["validation"]["status"],"STALE")
    def test_loopback_actual_and_timeout(self):
        with socket.socket() as server:
            server.bind(("127.0.0.1",0))
            server.listen(1)
            self.assertEqual(observability.loopback(server.getsockname()[1],1)["status"],"PASS")
        with patch("rar_os.services.observability.socket.socket") as mocked:
            client=mocked.return_value.__enter__.return_value
            client.connect.side_effect=socket.timeout
            r=observability.loopback(12345,0.2)
            self.assertEqual(r["status"],"UNAVAILABLE")
            client.settimeout.assert_called_once_with(0.2)
            client.connect.assert_called_once_with(("127.0.0.1",12345))
        with self.assertRaises(Stop):
            observability.loopback(0,1)
    def test_observe_unconfigured_and_transaction_marker(self):
        before=rar.state(self.root)
        code,out,err=self.cli("observe")
        self.assertEqual(code,0,err)
        s=json.loads(out)
        self.assertFalse(s["continuous_monitoring"])
        self.assertEqual(self.rows(s)["remote_monitoring"]["status"],"NOT_CONFIGURED")
        self.assertEqual(self.rows(s)["validation"]["status"],"NOT_CONFIGURED")
        self.assertEqual(rar.state(self.root),before)
        self.write(".rar-transaction.json","{}")
        code,out,err=self.cli("observe")
        self.assertEqual(code,2,err)
        self.assertEqual(self.rows(json.loads(out))["template_transaction"]["status"],"REVIEW")
    def stage_two(self):
        p=staging.initialize(self.root,rar.KIT,self.stage,False,None,rar.atomic)
        staging.initialize(self.root,rar.KIT,self.stage,True,p["plan_digest"],rar.atomic)
        def deploy(version):
            raw,_=artifacts.make(self.root,["index.html"],version)
            sha=artifacts.digest(raw)
            p,_=staging.plan(self.root,rar.KIT,self.stage,raw,sha)
            staging.apply(self.root,rar.KIT,self.stage,raw,sha,False,p["plan_digest"],rar.atomic)
            return sha
        one=deploy("1.0.0")
        self.write("index.html",'<html lang="en"><title>Fixture</title><body>Two</body></html>')
        self.commit()
        return one,deploy("1.1.0")
    def test_actual_incident_rollback_and_duplicate(self):
        one,two=self.stage_two()
        snap=observability.snapshot(self.root,rar.KIT,required=[],stage=self.stage)
        self.assertEqual(self.rows(snap)["local_stage"]["artifact_sha256"],two)
        p=recovery.plan(self.root,rar.KIT,"stage-rollback","I1",self.stage)
        self.assertFalse((self.stage/"recovery-i1.json").exists())
        with self.assertRaises(Stop):
            recovery.execute(self.root,rar.KIT,"stage-rollback","I1",self.stage,"0"*64,rar.atomic)
        r=recovery.execute(self.root,rar.KIT,"stage-rollback","I1",self.stage,p["plan_digest"],rar.atomic)
        self.assertEqual(r["status"],"ROLLED_BACK")
        self.assertEqual(staging.observed(self.stage)[1]["active"],one)
        self.assertEqual(json.loads((self.stage/"recovery-i1.json").read_text())["status"],"ROLLED_BACK")
        with self.assertRaises(Stop):
            recovery.plan(self.root,rar.KIT,"stage-rollback","i1",self.stage)
    def test_failed_recovery_blocks_other_attempt_and_preserves_pointer(self):
        one,two=self.stage_two()
        p=recovery.plan(self.root,rar.KIT,"stage-rollback","I2",self.stage)
        with patch("rar_os.services.staging.http_smoke",return_value=False):
            r=recovery.execute(self.root,rar.KIT,"stage-rollback","I2",self.stage,p["plan_digest"],rar.atomic)
        self.assertEqual(r["status"],"FAILED")
        self.assertEqual(staging.observed(self.stage)[1]["active"],two)
        with self.assertRaises(Stop):
            recovery.plan(self.root,rar.KIT,"stage-rollback","I3",self.stage)
        # Existing legacy command must not bypass failed incident receipt.
        legacy,_=staging.plan(self.root,rar.KIT,self.stage,None,None,True)
        with self.assertRaises(Stop):
            staging.apply(self.root,rar.KIT,self.stage,None,None,True,legacy["plan_digest"],rar.atomic)
        self.assertEqual(staging.observed(self.stage)[1]["active"],two)
    def test_finance_block_and_real_restore_drill(self):
        p=recovery.plan(self.root,rar.KIT,"financial-ambiguous","F1")
        self.assertEqual(p["status"],"BLOCKED")
        self.assertEqual(self.cli("recover","--kind","financial-ambiguous","--incident","F1","--apply")[0],2)
        p=recovery.plan(self.root,rar.KIT,"restore-drill","D1")
        r=recovery.execute(self.root,rar.KIT,"restore-drill","D1",None,p["plan_digest"],rar.atomic)
        self.assertEqual(r["status"],"PASS")
        self.assertTrue(all(r["results"].values()))
        with self.assertRaises(Stop):
            recovery.plan(self.root,rar.KIT,"restore-drill","D1",self.parent/"live.db")
    def test_command_center_preview_options_and_xss(self):
        out=self.parent/"health.html"
        args=("command-center","--out",str(out))
        code,raw,err=self.cli(*args)
        self.assertEqual(code,0,err)
        p=json.loads(raw)
        self.assertFalse(out.exists())
        self.assertEqual(self.cli(*args,"--max-age","10","--apply","--digest",p["plan_digest"])[0],2)
        self.assertEqual(self.cli(*args,"--apply","--digest",p["plan_digest"])[0],0)
        self.assertTrue(out.is_file())
        self.assertEqual(self.cli(*args,"--apply","--digest",p["plan_digest"])[0],2)
        snapshot=observability.snapshot(self.root,rar.KIT,required=[])
        snapshot["checks"][0]["detail"]='<img src=x onerror="alert(1)">'
        page=command_center.render(snapshot)
        self.assertNotIn('<img src=x',page)
        self.assertIn("&lt;img",page)
        self.assertIn("Content-Security-Policy",page)
        self.assertIn("aria-current",page)
        self.assertNotIn("https://",page)

if __name__=="__main__":
    unittest.main()
