"""Regression tests for engine defects found in the first external pilot (NABIAD, v3.1.0).

Each test reproduces a defect with synthetic data and fails on the v3.1.0 engine.
"""
import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import rar
from rar_os.services import context, progress, roadmap, security


def _git(path, *args):
    return subprocess.run(["git", *args], cwd=path, check=True, capture_output=True, text=True).stdout.strip()


def _init_repo(path):
    _git(path, "init", "-b", "main")
    _git(path, "config", "user.email", "test@example.invalid")
    _git(path, "config", "user.name", "Test User")
    (path / "README.md").write_text("# Demo\n", encoding="utf-8")
    _git(path, "add", "README.md")
    _git(path, "commit", "-m", "init")
    _git(path, "switch", "-c", "ai/pilot-test")


def _run(root, *argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = rar.main(["--root", str(root), *argv])
    return rc, out.getvalue(), err.getvalue()


class TaskStateDirectoryTests(unittest.TestCase):
    """D1: progress and roadmap init stopped with 'Unexpected path type' once a task record existed."""

    def _project(self, tmp):
        root = Path(tmp).resolve() / "proj"
        root.mkdir()
        _init_repo(root)
        state = root / ".rar-ai" / "task-state"
        state.mkdir(parents=True)
        (state / "T1.json").write_text(json.dumps({"id": "T1", "goal": "Pilot task", "state": "DONE"}), encoding="utf-8")
        (state / "list.json").write_text("[1, 2]", encoding="utf-8")  # malformed record is skipped
        (state / "broken.json").write_text("{", encoding="utf-8")
        return root

    def test_loaders_read_real_task_state_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            records = progress._load_task_records(root)
            self.assertEqual(list(records), ["T1"])
            seeded = roadmap._seed_nodes_from_tasks(root)
            self.assertEqual([n["id"] for n in seeded], ["T1"])

    @unittest.skipIf(os.name == "nt", "symlink creation needs privileges on Windows")
    def test_linked_task_record_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            outside = Path(tmp).resolve() / "outside.json"
            outside.write_text(json.dumps({"id": "EVIL", "state": "DONE"}), encoding="utf-8")
            (root / ".rar-ai" / "task-state" / "evil.json").symlink_to(outside)
            self.assertNotIn("EVIL", progress._load_task_records(root))
            self.assertNotIn("EVIL", [n["id"] for n in roadmap._seed_nodes_from_tasks(root)])

    def test_cli_roadmap_init_and_progress_with_task_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            _git(root, "add", "-A")
            _git(root, "commit", "-m", "task records")
            rc, out, err = _run(root, "roadmap", "init", "--repository", "owner/proj")
            self.assertEqual(rc, 0, err)
            digest = json.loads(out)["plan_digest"]
            rc, out, err = _run(root, "roadmap", "init", "--repository", "owner/proj", "--apply", "--digest", digest)
            self.assertEqual(rc, 0, err)
            rc, out, err = _run(root, "progress")
            self.assertEqual(rc, 0, err)
            proj = json.loads(out)
            self.assertIn("T1", [n["id"] for n in proj["nodes"]])


class CredentialPatternTests(unittest.TestCase):
    """D2: case-insensitive vendor prefixes flagged ordinary words and base64 as high secrets."""

    FAKE_AWS = "AKIA" + "ABCDEFGHIJKLMNOP"  # synthetic, split so this file is not itself flagged

    def test_ordinary_text_is_not_a_credential(self):
        for text in ("const region = 'asian_and_pacific_markets';",
                     "img = 'data:image/png;base64,R0lGODlhAKIAqgCyAAAAAAAAACH5BAEAAAAALAAAAAA'",
                     "see task-management-overview-notes for details",
                     "GHP_" + "a" * 20):
            with self.subTest(text=text):
                self.assertIsNone(security.SECRET.search(text))
                self.assertIsNone(context.DENY_TEXT.search(text))

    def test_real_token_shapes_are_still_flagged(self):
        for text in ("aws = '" + self.FAKE_AWS + "'", "ghp_" + "a" * 20, "github_pat_" + "b" * 20,
                     "sk-" + "c" * 20, "xoxb-" + "1" * 12):
            with self.subTest(text=text[:8]):
                self.assertIsNotNone(security.SECRET.search(text))
                self.assertIsNotNone(context.DENY_TEXT.search(text))

    def test_scan_counts_only_the_real_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            _init_repo(root)
            (root / "app.js").write_text("const r = 'asian_and_pacific_markets';\nconst k = '" + self.FAKE_AWS + "';\n",
                                         encoding="utf-8")
            _git(root, "add", "app.js")
            _git(root, "commit", "-m", "app")
            result = security.scan(root)
            self.assertEqual(result["high"], 1)
            self.assertEqual([f["line"] for f in result["findings"] if f["severity"] == "high"], [2])


if __name__ == "__main__":
    unittest.main()
