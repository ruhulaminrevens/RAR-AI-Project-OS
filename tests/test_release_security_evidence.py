"""Runtime scanner snapshot and coverage tests; scanner transport mocked."""
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch
from rar_os.services import release_security_review as scan


class RuntimeEvidence(unittest.TestCase):
    def setUp(self):
        self.files={"rar.py":b"# fixture\n","rar_os/__init__.py":b"",
                    "install.py":b"# install\n","publish.py":b"# publish\n"}
        self.data={"errors":[],"results":[],"metrics":{p:{} for p in self.files}}
        self.data["metrics"]["_totals"]={}

    def invoke(self,heads=("a"*40,"a"*40)):
        def run(argv,**kwargs):
            folder=Path(kwargs["cwd"])
            self.assertNotEqual(folder,scan.ROOT)
            self.assertIn("-I",argv)
            self.assertIn("--ignore-nosec",argv)
            self.assertEqual({p.relative_to(folder).as_posix():p.read_bytes() for p in folder.rglob("*.py")},self.files)
            return subprocess.CompletedProcess(argv,0,json.dumps(self.data).encode(),b"")
        with patch.object(scan,"runtime_files",return_value=self.files), patch.object(scan.subprocess,"run",side_effect=run), patch.object(scan.importlib.metadata,"version",return_value="fixture"), patch.object(scan,"clean_head",side_effect=heads):
            return scan.review()

    def test_snapshot_complete(self):
        result=self.invoke()
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(result["head"],"a"*40)
        self.assertEqual(result["files_scanned"],4)
        self.assertFalse(result["release_authorized"])

    def test_missing_metric(self):
        del self.data["metrics"]["rar.py"]
        with self.assertRaises(ValueError):
            self.invoke()

    def test_extra_and_alias_metrics(self):
        for path in ("rar_os/extra.py","./rar.py"):
            with self.subTest(path=path):
                self.data["metrics"][path]={}
                with self.assertRaises(ValueError):
                    self.invoke()
                del self.data["metrics"][path]

    def test_changed_head(self):
        with self.assertRaises(ValueError):
            self.invoke(("a"*40,"b"*40))

    def test_dirty_source(self):
        with patch.object(scan,"git",side_effect=[b"a"*40,b" M rar.py"]), self.assertRaises(ValueError):
            scan.clean_head()
