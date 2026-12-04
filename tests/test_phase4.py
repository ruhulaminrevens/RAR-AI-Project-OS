"""Actual deterministic static archive, local stage, and SQLite rehearsal tests."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import rar
from rar_os.services import artifacts, promotion, staging, migration
from rar_os.core.paths import Stop


class Phase4(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.parent=Path(self.tmp.name).resolve()
        self.root=self.parent/"project"
        self.root.mkdir()
        self.git("init","-b","ai/build")
        self.write("index.html",'<html lang="en"><head><title>Fixture</title><link rel="stylesheet" href="style.css"></head><body>One</body></html>')
        self.write("style.css","body{margin:0}")
        self.commit()
        self.paths=["index.html","style.css"]
        self.target=self.parent/"stage"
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
    def result(self,*args):
        code,out,err=self.cli(*args)
        self.assertEqual(code,0,out+err)
        return json.loads(out)
    def archive(self,version="1.0.0"):
        return artifacts.make(self.root,self.paths,version)[0]
    def init(self):
        args=("stage-init","--target",str(self.target))
        p=self.result(*args)
        self.assertFalse(self.target.exists())
        self.assertEqual(self.result(*args,"--apply","--digest",p["plan_digest"])["status"],"INITIALIZED")
    def stage(self,raw):
        sha=artifacts.digest(raw)
        p,_=staging.plan(self.root,rar.KIT,self.target,raw,sha)
        return staging.apply(self.root,rar.KIT,self.target,raw,sha,False,p["plan_digest"],rar.atomic)
    def test_build_reproducible_committed_blob_and_cli(self):
        raw,m=artifacts.make(self.root,self.paths,"1.0.0")
        self.assertEqual(raw,self.archive())
        self.assertEqual(raw,artifacts.make(self.root,list(reversed(self.paths)),"1.0.0")[0])
        verified,files=artifacts.inspect(raw,artifacts.digest(raw))
        self.assertEqual(verified,m)
        self.assertEqual(files["index.html"],self.git("show","HEAD:index.html").stdout)
        out=self.parent/"artifact.zip"
        args=("build-artifact","--file","index.html","--file","style.css","--version-label","1.0.0","--out",str(out))
        p=self.result(*args)
        self.assertFalse(out.exists())
        self.assertEqual(self.cli(*args,"--apply","--digest","0"*64)[0],2)
        self.assertEqual(self.result(*args,"--apply","--digest",p["plan_digest"])["status"],"BUILT")
        self.assertEqual(out.read_bytes(),raw)
        self.assertEqual(self.cli(*args,"--apply","--digest",p["plan_digest"])[0],2)
        self.assertEqual(self.result("verify-artifact","--artifact",str(out),"--artifact-sha",artifacts.digest(raw))["status"],"PASS")
        self.assertEqual(self.result("release-plan","--artifact",str(out),"--artifact-sha",artifacts.digest(raw))["status"],"READY_FOR_LOCAL_REVIEW")
    def test_tamper_and_unsafe_zip(self):
        raw=self.archive()
        with self.assertRaises(Stop):
            artifacts.inspect(raw+b"x",artifacts.digest(raw))
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            for name in ("../evil.js",artifacts.MANIFEST):
                i=zipfile.ZipInfo(name)
                i.create_system=3
                i.external_attr=0o100644<<16
                z.writestr(i,b"{}")
        raw=b.getvalue()
        with self.assertRaises(Stop):
            artifacts.inspect(raw,artifacts.digest(raw))
        with self.assertRaises(Stop):
            artifacts.make(self.root,["../index.html"],"1.0.0")
        with self.assertRaises(Stop):
            artifacts.make(self.root,self.paths,"latest")
    def test_stale_source_and_security_gate(self):
        raw=self.archive()
        self.write("note.txt","new source")
        self.commit()
        with self.assertRaises(Stop):
            promotion.plan(self.root,raw,artifacts.digest(raw))
        self.write("config.py",'password = "SYNTHETIC_'+'PRIVATE_VALUE"')
        self.commit()
        raw=self.archive()
        p=promotion.plan(self.root,raw,artifacts.digest(raw))
        self.assertEqual(p["status"],"BLOCKED")
        self.assertEqual(p["checks"]["tracked_security_heuristic"],"FAIL")
        self.assertFalse(p["release_authorized"])
        self.assertNotIn("SYNTHETIC_PRIVATE_VALUE",json.dumps(p))
    def test_stage_and_rollback_actual_pointer(self):
        self.init()
        one=self.archive()
        a=self.stage(one)
        self.assertEqual(a["status"],"STAGED")
        self.assertEqual(a["http_smoke"],"PASS")
        _,ptr,_=staging.observed(self.target)
        self.assertEqual(ptr["active"],artifacts.digest(one))
        with self.assertRaises(Stop):
            staging.plan(self.root,rar.KIT,self.target,None,None,True)
        self.write("index.html",'<html lang="en"><title>Two</title><body>Two</body></html>')
        self.commit()
        two=self.archive("1.1.0")
        b=self.stage(two)
        self.assertEqual(b["status"],"STAGED")
        _,ptr,_=staging.observed(self.target)
        self.assertEqual(ptr,{"active":artifacts.digest(two),"previous":artifacts.digest(one)})
        p,_=staging.plan(self.root,rar.KIT,self.target,None,None,True)
        c=staging.apply(self.root,rar.KIT,self.target,None,None,True,p["plan_digest"],rar.atomic)
        self.assertEqual(c["status"],"ROLLED_BACK")
        self.assertEqual(c["http_smoke"],"PASS")
        _,ptr,_=staging.observed(self.target)
        self.assertEqual(ptr["active"],artifacts.digest(one))
        self.assertTrue((self.target/"slots"/artifacts.digest(two)/"artifact.zip").exists())
    def test_wrong_target_and_failed_stage_preserve_pointer(self):
        self.init()
        raw=self.archive()
        sha=artifacts.digest(raw)
        p,_=staging.plan(self.root,rar.KIT,self.target,raw,sha)
        other=self.parent/"other"
        q=staging.initialize(self.root,rar.KIT,other,False,None,rar.atomic)
        staging.initialize(self.root,rar.KIT,other,True,q["plan_digest"],rar.atomic)
        with self.assertRaises(Stop):
            staging.apply(self.root,rar.KIT,other,raw,sha,False,p["plan_digest"],rar.atomic)
        def fail(path,data,**kw):
            if path.name=="index.html":
                raise OSError("synthetic write failure")
            rar.atomic(path,data,**kw)
        with self.assertRaises(OSError):
            staging.apply(self.root,rar.KIT,self.target,raw,sha,False,p["plan_digest"],fail)
        _,ptr,_=staging.observed(self.target)
        self.assertIsNone(ptr["active"])
        with self.assertRaises(Stop):
            staging.apply(self.root,rar.KIT,self.target,raw,sha,False,p["plan_digest"],rar.atomic)
    def test_bad_smoke_and_tampered_rollback_block(self):
        self.init()
        one=self.archive()
        self.stage(one)
        self.write("index.html",'<html lang="en"><title>Two</title><script src="missing.js"></script></html>')
        self.commit()
        bad=self.archive("1.1.0")
        with self.assertRaises(Stop):
            self.stage(bad)
        _,ptr,_=staging.observed(self.target)
        self.assertEqual(ptr["active"],artifacts.digest(one))
        self.write("index.html",'<html lang="en"><title>Two</title></html>')
        self.commit()
        two=self.archive("1.2.0")
        self.stage(two)
        (self.target/"slots"/artifacts.digest(one)/"index.html").write_text("tampered",encoding="utf-8")
        with self.assertRaises(Stop):
            staging.plan(self.root,rar.KIT,self.target,None,None,True)
        _,ptr,_=staging.observed(self.target)
        self.assertEqual(ptr["active"],artifacts.digest(two))
    def test_http_smoke_failure_blocks_pointer_and_other_source(self):
        self.init()
        raw=self.archive()
        sha=artifacts.digest(raw)
        p,_=staging.plan(self.root,rar.KIT,self.target,raw,sha)
        with patch("rar_os.services.staging.http_smoke",return_value=False):
            with self.assertRaises(Stop):
                staging.apply(self.root,rar.KIT,self.target,raw,sha,False,p["plan_digest"],rar.atomic)
        _,ptr,_=staging.observed(self.target)
        self.assertIsNone(ptr["active"])
        self.assertEqual(self.stage(raw)["http_smoke"],"PASS")
        other=self.parent/"unrelated-project"
        other.mkdir()
        with self.assertRaises(Stop):
            staging.plan(other,rar.KIT,self.target,None,None,True)

    def test_dirty_source_and_unsafe_output_rejected(self):
        with self.assertRaises(Stop):
            artifacts.build(self.root,rar.KIT,self.paths,"1.0.0",self.root/"site.zip",False,None,rar.atomic)
        self.write("index.html","dirty")
        with self.assertRaises(Stop):
            self.archive()
    def test_actual_sqlite_backup_migrate_restore(self):
        p=self.result("migration-rehearsal")
        self.assertEqual(p["status"],"PREVIEW")
        self.assertEqual(self.cli("migration-rehearsal","--run","--digest","0"*64)[0],2)
        r=self.result("migration-rehearsal","--run","--digest",p["plan_digest"])
        self.assertEqual(r["status"],"PASS")
        self.assertTrue(all(r["results"].values()))
        self.assertEqual(r["environment"],"disposable-sqlite-fixture")

if __name__=="__main__":
    unittest.main()
