"""Final negative gates and source-candidate validation."""
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import rar
from rar_os.services import release_candidate, staging, recovery
from rar_os.core.paths import Stop

ROOT=Path(__file__).resolve().parents[1]


class FinalGates(unittest.TestCase):
    def test_release_workflow_is_held(self):
        w=(ROOT/".github/workflows/release.yml").read_text(encoding="utf-8")
        self.assertNotIn("  push:",w)
        self.assertNotIn("contents: write",w)
        self.assertNotIn("gh release create",w)
        self.assertIn("--release-gate",w)
        hold=json.loads((ROOT/"docs/v3/RELEASE_GATE.json").read_text(encoding="utf-8"))
        # Either still held, or released by an explicit, recorded owner decision.
        if hold["status"]=="BLOCKED":
            self.assertFalse(hold["release_authorized"])
        else:
            if hold["status"] == "AUTHORIZED":
                # Authorization is conditional. The read-only publication hold still applies.
                self.assertTrue(hold["release_authorized"])
                auth = hold["authorization"]
                self.assertEqual(auth["tag"], "v" + hold["target"])
                self.assertEqual(auth["required_successful_jobs"], 13)
                self.assertEqual((auth["workflow"], auth["event"], auth["branch"]),
                                 ("validate.yml", "push", "main"))
                prefix = "V" + hold["target"].replace(".", "")
                self.assertIn("REQUIRED", hold["gates"][prefix + "-04-ci"])
                self.assertIn("REQUIRED", hold["gates"][prefix + "-06-archive"])
            else:
                self.assertEqual(hold["status"],"RELEASED")
            self.assertTrue(hold["authorization"]["by"])
            self.assertEqual(hold["target"],(ROOT/"VERSION").read_text(encoding="utf-8").strip())
            self.assertTrue(all(v for v in hold["gates"].values()))
        from unittest.mock import patch
        with patch.object(release_candidate,"git",return_value=b"a"*40):
            with self.assertRaises(ValueError):
                release_candidate.release_gate(ROOT,"a"*40)
            with self.assertRaises(ValueError):
                release_candidate.release_gate(ROOT,"b"*40)

    def test_candidate_rejects_unsafe_or_changed_archive(self):
        def bundle(name, data):
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                i=zipfile.ZipInfo(release_candidate.PREFIX+name)
                i.create_system=3
                i.external_attr=0o100644<<16
                z.writestr(i,data)
            return buf.getvalue()
        expected={"README.md":b"fixture"}
        self.assertEqual(release_candidate.verify(bundle("README.md",b"fixture"),expected),expected)
        for name,data in (("../x",b"fixture"),("README.md",b"changed")):
            with self.assertRaises(ValueError):
                release_candidate.verify(bundle(name,data),expected)

    def test_unresolved_recovery_receipt_blocks_legacy_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp).resolve()
            receipt=dest/"recovery-i1.json"
            receipt.write_text('{"status":"FAILED"}',encoding="utf-8")
            with self.assertRaises(Stop):
                staging.recovery_guard(dest)
            receipt.write_text('{"status":"PENDING"}',encoding="utf-8")
            with self.assertRaises(Stop):
                staging.recovery_guard(dest)
            (dest/"recovery.lock").write_text("fixture",encoding="utf-8")
            from rar_os.services.artifacts import digest
            staging.recovery_guard(dest,(receipt.name,digest(receipt.read_bytes())))
            with self.assertRaises(Stop):
                staging.recovery_guard(dest,(receipt.name,"0"*64))

    def test_actual_git_archive_regular_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            git=lambda *args: release_candidate.git(*args,root=root)
            git("init")
            git("config","core.autocrlf","true")
            (root/"README.md").write_bytes(b"fixture\n")
            git("add","README.md")
            git("-c","user.name=Fixture","-c","user.email=test@example.invalid","commit","-m","fixture")
            head=git("rev-parse","HEAD").decode().strip()
            expected=release_candidate.tree(root,head)
            raw=release_candidate.canonical_archive(expected)
            self.assertEqual(release_candidate.verify(raw,expected),expected)
            self.assertEqual(raw,release_candidate.canonical_archive(release_candidate.tree(root,head)))
            self.assertEqual(expected["README.md"],b"fixture\n")
            with self.assertRaises(ValueError):
                release_candidate.verify(raw,{"README.md":b"fixture\r\n"})

    def test_runtime_scan_exit_codes(self):
        from contextlib import redirect_stdout, redirect_stderr
        from unittest.mock import patch
        from rar_os.services import release_security_review as scanner
        for status,code in (("PASS",0),("REVIEW",0),("BLOCKED",1)):
            with self.subTest(status=status), patch.object(scanner,"review",return_value={"status":status}), redirect_stdout(io.StringIO()) as out:
                self.assertEqual(scanner.main(),code)
                self.assertEqual(json.loads(out.getvalue())["status"],status)
        with patch.object(scanner,"review",side_effect=ValueError("fixture")), redirect_stderr(io.StringIO()):
            self.assertEqual(scanner.main(),2)
