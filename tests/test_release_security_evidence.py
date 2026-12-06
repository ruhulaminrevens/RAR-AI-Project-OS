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

    def invoke(self,heads=("a"*40,"a"*40),returncode=0):
        def run(argv,**kwargs):
            folder=Path(kwargs["cwd"])
            self.assertNotEqual(folder,scan.ROOT)
            self.assertIn("-I",argv)
            self.assertIn("--ignore-nosec",argv)
            self.assertEqual({p.relative_to(folder).as_posix():p.read_bytes() for p in folder.rglob("*.py")},self.files)
            return subprocess.CompletedProcess(argv,returncode,json.dumps(self.data).encode(),b"")
        with patch.object(scan,"runtime_files",return_value=self.files), patch.object(scan.subprocess,"run",side_effect=run), patch.object(scan.importlib.metadata,"version",return_value="fixture"), patch.object(scan,"clean_head",side_effect=heads):
            return scan.review()

    def test_snapshot_complete(self):
        result=self.invoke()
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(result["head"],"a"*40)
        self.assertEqual(result["files_scanned"],4)
        self.assertFalse(result["release_authorized"])

    def test_windows_and_posix_repeated_current_dir_prefixes(self):
        self.data["metrics"]={
            ".\\./rar.py":{},
            "././rar_os/__init__.py":{},
            ".\\././install.py":{},
            ".\\publish.py":{},
            "_totals":{},
        }
        self.data["results"]=[
            {"issue_severity":"LOW","filename":".\\./rar.py","line_number":12,"test_id":"B404"},
            {"issue_severity":"LOW","filename":"././rar_os/__init__.py","line_number":3,"test_id":"B603"},
        ]
        result=self.invoke(returncode=1)
        self.assertEqual(result["status"],"REVIEW")
        self.assertEqual(result["files_scanned"],4)
        self.assertEqual(result["severity_counts"]["LOW"],2)
        self.assertEqual([f["path"] for f in result["findings"]],["rar.py","rar_os/__init__.py"])
        self.assertFalse(result["release_authorized"])

    def test_unsafe_scanner_paths_rejected(self):
        for bad in ("./../rar.py","/rar.py","C:\\rar.py",".//rar.py","rar_os//__init__.py","","rar_os/other.py"):
            with self.subTest(bad=bad):
                self.data["results"]=[{"issue_severity":"LOW","filename":bad,"line_number":1,"test_id":"B404"}]
                with self.assertRaises(ValueError):
                    self.invoke(returncode=1)
        self.data["results"]=[]

    def test_missing_metric(self):
        del self.data["metrics"]["rar.py"]
        with self.assertRaises(ValueError):
            self.invoke()

    def test_extra_and_alias_metrics(self):
        for path in ("rar_os/extra.py","./rar.py",".\\./rar.py","././rar.py"):
            with self.subTest(path=path):
                self.data["metrics"][path]={}
                with self.assertRaises(ValueError):
                    self.invoke()
                del self.data["metrics"][path]

    def test_high_severity_blocks(self):
        self.data["results"]=[{"issue_severity":"HIGH","filename":".\\./install.py","line_number":5,"test_id":"B602"}]
        result=self.invoke(returncode=1)
        self.assertEqual(result["status"],"BLOCKED")
        self.assertEqual(result["severity_counts"]["HIGH"],1)
        self.assertFalse(result["release_authorized"])

    def test_changed_head(self):
        with self.assertRaises(ValueError):
            self.invoke(("a"*40,"b"*40))

    def test_dirty_source(self):
        with patch.object(scan,"git",side_effect=[b"a"*40,b" M rar.py"]), self.assertRaises(ValueError):
            scan.clean_head()

