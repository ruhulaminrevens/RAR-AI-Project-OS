"""Actual local stack fixtures, no production credentials or external service."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import rar
from rar_os.services import quality, security, benchmark, pilots
from rar_os.core.paths import Stop


class QualityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.git("init", "-b", "ai/quality")
        self.write("README.md", "synthetic fixture")
        self.commit()

    def git(self,*args):
        return subprocess.run(["git","-C",str(self.root),*args], check=True, capture_output=True)
    def write(self,p,s):
        path = self.root / p
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(s, encoding="utf-8")
        return path
    def commit(self):
        self.git("add",".")
        self.git("-c","user.name=Fixture","-c","user.email=test@example.invalid","commit","-m","fixture")
    def cli(self,*args):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            code=rar.main(["--root",str(self.root),*args])
        return code,out.getvalue(),err.getvalue()
    def plan_run(self,profile,unit="."):
        p=quality.plan(self.root,profile,unit)
        self.assertEqual(p["status"],"PREVIEW")
        self.assertEqual(p,quality.plan(self.root,profile,unit))
        return quality.execute(self.root,profile,unit,p["plan_digest"])
    def test_python_actual_unit_and_stale(self):
        self.write("api/pyproject.toml","[project]\nname='fixture'\n")
        self.write("api/tests/test_app.py","import unittest\nclass Test(unittest.TestCase):\n def test_one(self): self.assertEqual(2+2,4)\n")
        self.write("api/.gitignore","__pycache__/\n")
        self.commit()
        p=quality.plan(self.root,"python","api")
        self.assertEqual(self.cli("quality","--profile","python","--unit","api")[0],0)
        self.assertEqual(self.plan_run("python","api")["status"],"PASS")
        with self.assertRaises(Stop):
            quality.execute(self.root,"python",".",p["plan_digest"])
        self.write("api/tests/test_app.py","import unittest\n")
        self.commit()
        with self.assertRaises(Stop):
            quality.execute(self.root,"python","api",p["plan_digest"])
        self.assertEqual(self.plan_run("python","api")["status"],"FAIL")
    def test_node_actual_test_without_package_script(self):
        if not shutil.which("node"):
            if os.environ.get("CI")=="true":
                self.fail("Node required on CI")
            self.skipTest("Node unavailable")
        self.write("package.json",json.dumps({"scripts":{"test":"DO_NOT_EXECUTE_SCRIPT"}}))
        self.write("test/app.test.mjs",'import {test} from "node:test"; import assert from "node:assert/strict"; test("fixture",()=>assert.equal(1,1));')
        self.commit()
        p=quality.plan(self.root,"node")
        self.assertNotIn("DO_NOT_EXECUTE_SCRIPT",json.dumps(p))
        self.assertEqual(self.plan_run("node")["status"],"PASS")
    def test_php_real_lint_and_smoke(self):
        if not shutil.which("php"):
            if os.environ.get("RAR_PHP_SMOKE")=="1":
                self.fail("PHP required for dedicated stack job")
            self.skipTest("PHP unavailable")
        self.write("composer.json",'{"name":"fixture/app"}')
        self.write("app.php","<?php function add($a,$b){return $a+$b;}")
        self.write("tests/smoke.php","<?php require __DIR__.'/../app.php'; exit(add(1,2)===3 ? 0:1);")
        self.commit()
        r=self.plan_run("php")
        self.assertEqual(r["status"],"PASS",r)
        self.assertTrue(any(x["kind"]=="php-smoke" for x in r["results"]))
        self.write("app.php","<?php function broken(")
        self.commit()
        self.assertEqual(self.plan_run("php")["status"],"FAIL")
    def test_static_assets_and_missing_tool(self):
        self.write("index.html",'<html lang="en"><head><title>Fixture</title><link rel="stylesheet" href="style.css"></head></html>')
        self.write("style.css","body{margin:0}")
        self.commit()
        self.assertEqual(self.plan_run("static-web")["status"],"PASS")
        self.write("index.html",'<html lang="en"><title>Fixture</title><script src="missing.js"></script></html>')
        self.commit()
        self.assertEqual(self.plan_run("static-web")["status"],"FAIL")
        self.assertEqual(self.plan_run("supabase-pwa")["status"],"NOT_RUN")
    def test_security_clean_findings_and_coverage(self):
        self.write("app.py","x = 1\n")
        self.commit()
        self.assertEqual(security.scan(self.root)["status"],"PASS")
        value="SYNTHETIC_"+"SECRET_MARKER"
        self.write("app.py",'config = {"password": "'+value+'"}\n')
        self.write("src/dynamic.py","eval('1+1')\n")
        self.write("customer-data.csv","fake,fixture\n")
        (self.root/"blob.bin").write_bytes(b"\0\0")
        self.commit()
        r=security.scan(self.root)
        self.assertEqual(r["status"],"FAIL")
        self.assertEqual(r["coverage"]["tracked"],r["coverage"]["scanned"]+r["coverage"]["skipped"])
        self.assertEqual(r["coverage"]["skipped"],1)
        self.assertGreaterEqual(r["high"],1)
        self.assertNotIn(value,json.dumps(r))
        self.assertNotIn("customer-data.csv",json.dumps(r))
        self.assertEqual(r["full_security_gate"],"NOT_RUN")
        self.assertTrue(any(x["kind"]=="dynamic-code-review" for x in r["findings"]))
    def test_security_coverage_not_pass(self):
        (self.root/"blob.bin").write_bytes(b"\0\0")
        self.commit()
        r=security.scan(self.root)
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["coverage"]["skipped"],1)
    def test_benchmark_measurement_and_gate(self):
        a=benchmark.measure(1000,3)
        self.assertEqual(len(a["samples_ns"]),3)
        self.assertGreater(a["median_ns"],0)
        b=dict(a,samples_ns=[x*2 for x in a["samples_ns"]])
        self.assertEqual(benchmark.compare(a,a,0)["status"],"PASS")
        self.assertEqual(benchmark.compare(a,b,10)["status"],"FAIL")
        self.assertEqual(benchmark.compare(a,dict(b,size=2000),10)["status"],"NOT_MEASURED")
        p=self.write("baseline.json",json.dumps(a))
        self.assertEqual(self.cli("benchmark","--run","--size","1000","--repeats","3","--baseline","baseline.json","--baseline-digest","0"*64,"--threshold","10")[0],2)
    def test_reconciliation_and_duplicates(self):
        a={"synthetic":True,"entries":[{"id":"a","debit_minor":100,"credit_minor":0},{"id":"b","debit_minor":0,"credit_minor":100}]}
        self.assertEqual(pilots.reconcile(a)["status"],"PASS")
        self.assertEqual(pilots.reconcile(dict(a,entries=a["entries"]+[a["entries"][0]]))["status"],"FAIL")
        self.assertEqual(pilots.reconcile(dict(a,entries=a["entries"][:1]))["difference_minor"],100)
        with self.assertRaises(Stop):
            pilots.reconcile(dict(a,synthetic=False))
        self.write("ledger-fixture.json",json.dumps(a))
        self.assertEqual(self.cli("reconcile-fixture","--file","ledger-fixture.json","--run")[0],0)

if __name__=="__main__":
    unittest.main()
