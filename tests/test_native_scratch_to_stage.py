"""Python/Node scratch-to-stage: reviewed starter -> artifact -> persistent local stage -> rollback.

Closes the gap recorded as T360-P0-02 for the exact reviewed RAR starters only.
"""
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
from rar_os.core.paths import Stop
from rar_os.services import artifacts, promotion, scaffold, staging


def _cli(root, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = rar.main(["--root", str(root), *args])
    return code, out.getvalue(), err.getvalue()


class NativeScratchToStage(unittest.TestCase):
    def exercise(self, profile):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root = base / "project"
            root.mkdir()
            p = scaffold.scaffold(root, rar.KIT, profile, apply=False, expected_digest=None, writer=rar.atomic)
            scaffold.scaffold(root, rar.KIT, profile, apply=True, expected_digest=p["plan_digest"], writer=rar.atomic)

            def git(*args):
                return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout

            git("init", "-b", "ai/native-stage")
            git("config", "core.autocrlf", "true")
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-m", "starter")

            def build(version):
                out = base / f"{profile}-{version}.zip"
                code, raw, err = _cli(root, "build-artifact", "--profile", profile, "--version-label", version, "--out", str(out))
                self.assertEqual(code, 0, err)
                preview = json.loads(raw)
                self.assertEqual(preview["manifest"]["profile"], profile)
                self.assertNotIn(".gitignore", [f["path"] for f in preview["manifest"]["files"]])
                code, raw, err = _cli(root, "build-artifact", "--profile", profile, "--version-label", version,
                                      "--out", str(out), "--apply", "--digest", preview["plan_digest"])
                self.assertEqual(code, 0, err)
                return out, json.loads(raw)["artifact_sha256"]

            art1, sha1 = build("0.1.0")
            gate = promotion.plan(root, artifacts.read_archive(art1), sha1, rar.KIT)
            self.assertEqual(gate["status"], "READY_FOR_LOCAL_REVIEW", gate)
            self.assertEqual(gate["checks"]["trusted_starter"], "PASS")
            self.assertEqual(gate["environment"], "local-native-starter")
            with self.assertRaises(Stop):
                promotion.plan(root, artifacts.read_archive(art1), sha1)  # kit is required for starters

            target = base / "stage"
            code, raw, err = _cli(root, "stage-init", "--target", str(target))
            self.assertEqual(code, 0, err)
            code, raw, err = _cli(root, "stage-init", "--target", str(target), "--apply", "--digest", json.loads(raw)["plan_digest"])
            self.assertEqual(code, 0, err)

            def stage(art, sha):
                code, raw, err = _cli(root, "stage", "--target", str(target), "--artifact", str(art), "--artifact-sha", sha)
                self.assertEqual(code, 0, err)
                preview = json.loads(raw)
                self.assertEqual(preview["profile"], profile)
                code, raw, err = _cli(root, "stage", "--target", str(target), "--artifact", str(art), "--artifact-sha", sha,
                                      "--apply", "--digest", preview["plan_digest"])
                self.assertEqual(code, 0, raw + err)
                return json.loads(raw)

            first = stage(art1, sha1)
            self.assertEqual(first["status"], "STAGED")
            self.assertEqual(first["native_smoke"], {"native_tests": "PASS", "entrypoint_smoke": "PASS"})
            self.assertNotIn("http_smoke", first)
            slot = target / "slots" / sha1
            self.assertFalse(any(slot.rglob("__pycache__")), "smoke must not leave bytecode in the slot")

            # A new commit that does not touch the starter gives a newer artifact.
            (root / "NOTES.md").write_text("Stage note\n", encoding="utf-8")
            git("add", "NOTES.md")
            git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-m", "notes")
            art2, sha2 = build("0.2.0")
            second = stage(art2, sha2)
            self.assertEqual(second["before"]["active"], sha1)
            self.assertEqual(json.loads((target / "active.json").read_text())["active"], sha2)

            code, raw, err = _cli(root, "stage-rollback", "--target", str(target))
            self.assertEqual(code, 0, err)
            code, raw, err = _cli(root, "stage-rollback", "--target", str(target), "--apply", "--digest", json.loads(raw)["plan_digest"])
            self.assertEqual(code, 0, raw + err)
            self.assertEqual(json.loads(raw)["status"], "ROLLED_BACK")
            self.assertEqual(json.loads((target / "active.json").read_text())["active"], sha1)

            # Altered starter code is refused at build time: no general application staging.
            app = root / ("app.py" if profile == "python" else "app.mjs")
            with app.open("ab") as stream:
                stream.write(b"\n// altered\n" if profile == "node" else b"\n# altered\n")
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-m", "altered")
            code, raw, err = _cli(root, "build-artifact", "--profile", profile, "--version-label", "0.3.0",
                                  "--out", str(base / "altered.zip"))
            self.assertEqual(code, 2, raw + err)
            self.assertIn("trusted fixture", err)
            # Starter profiles cannot package other files.
            code, raw, err = _cli(root, "build-artifact", "--profile", profile, "--file", "NOTES.md",
                                  "--version-label", "0.3.0", "--out", str(base / "other.zip"))
            self.assertEqual(code, 2, raw + err)

    def test_python_scratch_to_stage(self):
        self.exercise("python")

    def test_node_scratch_to_stage(self):
        if not shutil.which("node"):
            if os.environ.get("CI") == "true":
                self.fail("Node required on CI")
            self.skipTest("Node unavailable")
        self.exercise("node")

    def test_profile_file_rules(self):
        with self.assertRaises(Stop):
            artifacts.validate_files({"app.py": b"print('x')\n"}, "python")  # missing the starter test
        with self.assertRaises(Stop):
            artifacts.validate_files({"index.html": b"<html></html>"}, "ruby")
        with self.assertRaises(Stop):
            artifacts.valid_name("app.py", "static-web")


if __name__ == "__main__":
    unittest.main()
