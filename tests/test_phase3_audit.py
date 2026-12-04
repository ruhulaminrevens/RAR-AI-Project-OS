"""Actual Bandit fixtures; npm registry calls deliberately not made."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from rar_os.services import audit
from rar_os.core.paths import Stop

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.git("init","-b","ai/audit")
        (self.root/"app.py").write_text("x = 1\n",encoding="utf-8")
        self.commit()
    def git(self,*args):
        return subprocess.run(["git","-C",str(self.root),*args],check=True,capture_output=True)
    def commit(self):
        self.git("add",".")
        self.git("-c","user.name=Fixture","-c","user.email=test@example.invalid","commit","-m","fixture")
    def test_bandit_actual_clean_and_finding(self):
        if audit.tool_identity("bandit") is None:
            if os.environ.get("RAR_SAST_SMOKE")=="1":
                self.fail("Bandit required in dedicated CI")
            self.skipTest("Optional Bandit unavailable")
        p=audit.plan(self.root,"bandit",".")
        result=audit.execute(self.root,"bandit",".",p["plan_digest"])
        self.assertEqual(result["status"],"PASS",result)
        (self.root/"app.py").write_text("eval('1+1') # nosec\n",encoding="utf-8")
        self.commit()
        with self.assertRaises(Stop):
            audit.execute(self.root,"bandit",".",p["plan_digest"])
        p=audit.plan(self.root,"bandit",".")
        result=audit.execute(self.root,"bandit",".",p["plan_digest"])
        self.assertIn(result["status"],("REVIEW","FAIL"),result)
        self.assertNotIn("eval(",json.dumps(result))
        self.assertGreater(sum(result["severity_counts"].values()),0)
    def test_npm_permission_no_registry_call(self):
        (self.root/"package.json").write_text('{"name":"fixture","version":"1.0.0"}',encoding="utf-8")
        (self.root/"package-lock.json").write_text('{"name":"fixture","version":"1.0.0","lockfileVersion":3,"packages":{}}',encoding="utf-8")
        self.commit()
        p=audit.plan(self.root,"npm",".")
        self.assertTrue(p["network_required"])
        with patch("rar_os.services.audit.run_trusted") as run:
            with self.assertRaises(Stop):
                audit.execute(self.root,"npm",".",p["plan_digest"])
            run.assert_not_called()
    def test_sanitized_npm_parser(self):
        def report(high):
            return json.dumps({"metadata":{"vulnerabilities":{"info":0,"low":0,"moderate":0,"high":high,"critical":0,"total":high}},"vulnerabilities":{"raw":"SENSITIVE_FIXTURE"}}).encode()
        self.assertEqual(audit.summarize("npm",report(0),0)["status"],"PASS")
        bad=audit.summarize("npm",report(1),1)
        self.assertEqual(bad["status"],"FAIL")
        self.assertNotIn("SENSITIVE_FIXTURE",json.dumps(bad))
        self.assertEqual(audit.summarize("npm",report(0),1)["status"],"NOT_RUN")
        self.assertEqual(audit.summarize("npm",b"network error",1)["status"],"NOT_RUN")
