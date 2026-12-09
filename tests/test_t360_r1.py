"""Actual Python/Node scratch-to-disposable-native-stage acceptance."""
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
from rar_os.services import scaffold,native_stage
from rar_os.core.paths import Stop


class NativeStage(unittest.TestCase):
    def exercise(self,profile):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()/"project"
            root.mkdir()
            p=scaffold.scaffold(root,rar.KIT,profile,apply=False,expected_digest=None,writer=rar.atomic)
            scaffold.scaffold(root,rar.KIT,profile,apply=True,expected_digest=p["plan_digest"],writer=rar.atomic)
            def git(*args):
                return subprocess.run(["git","-C",str(root),*args],check=True,capture_output=True)
            git("init","-b","ai/native-fixture")
            git("config","core.autocrlf","true")
            git("add",".")
            git("-c","user.name=Fixture","-c","user.email=test@example.invalid","commit","-m","starter")
            def cli(*args):
                out,err=io.StringIO(),io.StringIO()
                with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
                    code=rar.main(["--root",str(root),"native-stage","--profile",profile,*args])
                return code,out.getvalue(),err.getvalue()
            before=git("status","--porcelain").stdout
            code,raw,err=cli()
            self.assertEqual(code,0,err)
            preview=json.loads(raw)
            self.assertEqual(preview,native_stage.plan(root,rar.KIT,profile))
            self.assertEqual(cli("--run","--digest","0"*64)[0],2)
            code,raw,err=cli("--run","--digest",preview["plan_digest"])
            self.assertEqual(code,0,raw+err)
            result=json.loads(raw)
            self.assertEqual(result["status"],"PASS",result)
            self.assertTrue(result["stage_removed"])
            self.assertTrue(all(v=="PASS" for v in result["checks"].values()))
            self.assertEqual(git("status","--porcelain").stdout,before)
            app=root/("app.py" if profile=="python" else "app.mjs")
            with app.open("ab") as stream:
                stream.write(b"\n# altered fixture\n")
            with self.assertRaises(Stop):
                native_stage.plan(root,rar.KIT,profile)
            git("add",".")
            git("-c","user.name=Fixture","-c","user.email=test@example.invalid","commit","-m","altered")
            with self.assertRaises(Stop):
                native_stage.plan(root,rar.KIT,profile)
    def test_python_scratch_to_native_stage(self):
        self.exercise("python")
    def test_node_scratch_to_native_stage(self):
        if not shutil.which("node"):
            if os.environ.get("CI")=="true":
                self.fail("Node required on CI")
            self.skipTest("Node unavailable")
        self.exercise("node")

if __name__=="__main__":
    unittest.main()
