"""Representative scratch and existing-project fixtures; actual native checks."""
import contextlib
import io
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest
import rar
from rar_os.services import scaffold, quality, artifacts, staging, onboarding

class ProjectPilots(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.parent=Path(self.tmp.name).resolve()
        self.root=self.parent/"project"
        self.root.mkdir()
    def git(self,*args):
        return subprocess.run(["git","-C",str(self.root),*args],capture_output=True,check=True)
    def init(self):
        self.git("init","-b","ai/pilot")
    def commit(self):
        self.git("add",".")
        self.git("-c","user.name=Fixture","-c","user.email=test@example.invalid","commit","-m","fixture")
    def cli(self,*args):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            code=rar.main(["--root",str(self.root),*args])
        self.assertEqual(code,0,out.getvalue()+err.getvalue())
    def starter(self,profile):
        p=scaffold.scaffold(self.root,rar.KIT,profile,apply=False,expected_digest=None,writer=rar.atomic)
        scaffold.scaffold(self.root,rar.KIT,profile,apply=True,expected_digest=p["plan_digest"],writer=rar.atomic)
        self.init()
        self.commit()
    def check(self,profile):
        p=quality.plan(self.root,profile)
        result=quality.execute(self.root,profile,".",p["plan_digest"])
        self.assertEqual(result["status"],"PASS",result)
    def test_static_scratch_to_local_stage(self):
        self.starter("static-web")
        self.check("static-web")
        raw,_=artifacts.make(self.root,["index.html","style.css","app.js"],"1.0.0")
        sha=artifacts.digest(raw)
        target=self.parent/"stage"
        p=staging.initialize(self.root,rar.KIT,target,False,None,rar.atomic)
        staging.initialize(self.root,rar.KIT,target,True,p["plan_digest"],rar.atomic)
        p,_=staging.plan(self.root,rar.KIT,target,raw,sha)
        r=staging.apply(self.root,rar.KIT,target,raw,sha,False,p["plan_digest"],rar.atomic)
        self.assertEqual(r["http_smoke"],"PASS")
        self.assertEqual(staging.observed(target)[1]["active"],sha)
    def test_python_scratch_adopt_and_validate(self):
        self.starter("python")
        self.cli("adopt","--profile","python","--apply")
        self.commit()
        self.check("python")
        self.cli("validate","--run")
    def test_existing_node_onboard_and_migrate(self):
        if not shutil.which("node"):
            if os.environ.get("CI")=="true":
                self.fail("Node required")
            self.skipTest("Node unavailable")
        (self.root/"package.json").write_text('{"name":"fixture","private":true}',encoding="utf-8")
        test=self.root/"test"
        test.mkdir()
        source=test/"fixture.test.mjs"
        source.write_text('import {test} from "node:test"; import assert from "node:assert/strict"; test("fixture",()=>assert.equal(2,2));',encoding="utf-8")
        before=source.read_bytes()
        self.init()
        self.commit()
        self.cli("adopt","--profile","node","--apply")
        self.commit()
        p,_,_=onboarding.migration_plan(self.root)
        onboarding.migrate(self.root,None,apply=True,expected_digest=p["plan_digest"],writer=rar.atomic)
        self.commit()
        self.check("node")
        self.assertEqual(source.read_bytes(),before)
        self.assertEqual(rar.manifest(self.root)["schema"],2)
    def test_existing_php_adoption_and_native_checks(self):
        if not shutil.which("php"):
            if os.environ.get("RAR_PHP_SMOKE")=="1":
                self.fail("PHP required")
            self.skipTest("PHP unavailable")
        src=self.root/"app.php"
        src.write_text("<?php function add($a,$b){return $a+$b;}",encoding="utf-8")
        tests=self.root/"tests"
        tests.mkdir()
        (tests/"smoke.php").write_text("<?php require __DIR__.'/../app.php'; exit(add(1,2)===3?0:1);",encoding="utf-8")
        before=src.read_bytes()
        self.init()
        self.commit()
        self.cli("adopt","--profile","php","--apply")
        self.commit()
        self.check("php")
        self.assertEqual(src.read_bytes(),before)
