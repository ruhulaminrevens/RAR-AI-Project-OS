"""Phase 1 acceptance using disposable local fixtures."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import rar
from rar_os.services import discovery, onboarding, scaffold
from rar_os.core import journal
from rar_os.core.paths import Stop

ROOT = Path(__file__).resolve().parents[1]


class ProjectIntelligence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rar.main(["--root", str(self.root), *args])
        return code, out.getvalue(), err.getvalue()

    def write(self, path, text="fixture"):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args],
                              check=True, capture_output=True)

    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                 "commit", "-m", "fixture")

    def test_discovery_profiles_and_ambiguity(self):
        for profile, marker in (("python", "pyproject.toml"), ("node", "package.json"),
                                ("php", "composer.json"), ("flutter", "pubspec.yaml"),
                                ("static-web", "index.html")):
            p = self.write(marker, "not parsed")
            before = sorted(self.root.iterdir())
            with patch("subprocess.Popen", side_effect=AssertionError("unexpected execution")):
                code, out, err = self.cli("discover")
            self.assertEqual(code, 0, err)
            report = json.loads(out)
            self.assertEqual(report["candidates"], [profile])
            self.assertEqual(report["recommended_profile"], profile)
            self.assertEqual(sorted(self.root.iterdir()), before)
            p.unlink()
        self.write("package.json")
        self.write("composer.json")
        report = discovery.inspect_project(self.root)
        self.assertTrue(report["selection_required"])
        self.assertEqual(report["recommended_profile"], "generic")

    def test_workspace_exclusions_and_lockfiles(self):
        self.write("apps/web/package.json")
        self.write("apps/web/pnpm-lock.yaml")
        self.write("services/api/pyproject.toml")
        self.write("node_modules/pkg/composer.json")
        self.write("data/private/pubspec.yaml")
        self.write(".hidden/package.json")
        self.write("nested/.git")
        self.write("nested/wp-config.php")
        report = discovery.inspect_project(self.root)
        self.assertEqual({u["path"] for u in report["units"]}, {"apps/web", "services/api"})
        self.assertEqual(report["candidates"], ["node", "python"])
        self.assertEqual(next(u for u in report["units"] if u["path"] == "apps/web")["lockfiles"],
                         ["pnpm-lock.yaml"])
        self.assertGreaterEqual(report["coverage"]["excluded"], 4)

    def test_discovery_bound_and_unsafe_marker(self):
        self.write("a/b/c/d/package.json")
        report = discovery.inspect_project(self.root, max_depth=1)
        self.assertTrue(report["coverage"]["truncated"])
        self.assertTrue(report["selection_required"])
        report = discovery.inspect_project(self.root, max_entries=1)
        self.assertLessEqual(report["coverage"]["entries"], 1)
        with tempfile.TemporaryDirectory() as ext:
            external = Path(ext) / "marker"
            external.write_text("fixture", encoding="utf-8")
            try:
                (self.root / "package.json").symlink_to(external)
            except OSError:
                self.skipTest("symlink unavailable")
            self.assertNotIn("node", discovery.legacy_profiles(self.root))

    def preview(self, profile, target=None):
        args = ("scaffold", "--profile", profile, "--target", str(target or self.root))
        code, out, err = self.cli(*args)
        self.assertEqual(code, 0, err)
        return args, json.loads(out)

    def create(self, profile, target=None):
        args, preview = self.preview(profile, target)
        code, out, err = self.cli(*args, "--apply", "--digest", preview["plan_digest"])
        self.assertEqual(code, 0, err)
        applied = json.loads(out)
        self.assertEqual(applied["files"], preview["files"])
        self.assertEqual(applied["plan_digest"], preview["plan_digest"])
        self.assertEqual(applied["status"], "CREATED")
        return applied

    def test_scaffold_preview_and_target_binding(self):
        args, preview = self.preview("python")
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertEqual(self.preview("python")[1], preview)
        self.assertEqual(self.cli(*args, "--apply", "--digest", "0"*64)[0], 2)
        with tempfile.TemporaryDirectory() as other:
            alt = Path(other).resolve()
            self.assertEqual(self.cli("scaffold", "--profile", "python", "--target", str(alt),
                                      "--apply", "--digest", preview["plan_digest"])[0], 2)
            self.assertEqual(list(alt.iterdir()), [])
        self.assertEqual(self.cli(*args, "--apply", "--digest", preview["plan_digest"])[0], 0)
        self.assertFalse((self.root / ".git").exists())
        self.assertFalse((self.root / journal.MARKER).exists())
        original = (self.root / "app.py").read_bytes()
        self.assertEqual(self.cli(*args, "--apply", "--digest", preview["plan_digest"])[0], 2)
        self.assertEqual((self.root / "app.py").read_bytes(), original)

    def test_scaffold_reject_git_ancestor_and_nonempty(self):
        self.git("init", "-b", "ai/test")
        p = self.root / "nested"
        p.mkdir()
        self.assertEqual(self.cli("scaffold", "--profile", "node", "--target", str(p))[0], 2)
        self.assertEqual(list(p.iterdir()), [])

    def test_python_starter_to_adopt_and_validate(self):
        self.create("python")
        self.git("init", "-b", "ai/setup")
        self.commit()
        self.assertEqual(self.cli("adopt", "--profile", "python", "--apply")[0], 0)
        self.commit()
        code, out, err = self.cli("validate", "--run")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.cli("release")[0], 0)
        self.assertFalse(rar.state(self.root)["dirty"])

    def test_node_starter_actual_test(self):
        self.create("node")
        node = shutil.which("node")
        if not node:
            if os.environ.get("CI") == "true":
                self.fail("CI requires Node runtime")
            self.skipTest("Node unavailable")
        run = subprocess.run([node, "--test"], cwd=self.root, capture_output=True,
                             text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("greet", run.stdout)

    def test_static_starter_local_assets(self):
        self.create("static-web")
        from html.parser import HTMLParser
        class Parser(HTMLParser):
            assets = []
            def handle_starttag(self, tag, attrs):
                fields = dict(attrs)
                if tag == "script":
                    self.assets.append(fields["src"])
                if tag == "link":
                    self.assets.append(fields["href"])
        p = Parser()
        p.feed((self.root / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(p.assets, ["style.css", "app.js"])
        self.assertTrue(all((self.root / x).is_file() for x in p.assets))

    def adopt(self):
        self.write("README.md")
        self.git("init", "-b", "ai/setup")
        self.commit()
        code, out, err = self.cli("adopt", "--profile", "python", "--apply")
        self.assertEqual(code, 0, out + err)
        self.commit()

    def test_migration_preserves_state_backup_and_legacy_commands(self):
        self.adopt()
        manifest = self.root / onboarding.MANIFEST
        m = json.loads(manifest.read_text(encoding="utf-8"))
        m["custom_setting"] = {"keep": True}
        m["checks"] = [["python", "-c", "print(42)"]]
        manifest.write_text(json.dumps(m, indent=2), encoding="utf-8")
        self.write(".rar-ai/PROJECT_STATE.md", "local state")
        self.write(".rar-ai/DECISIONS.md", "local decisions")
        self.write(".rar-ai/task-state/T1.json", '{"local":true}')
        self.write("AGENTS.md", "local rules")
        self.commit()
        before = {p.relative_to(self.root).as_posix(): p.read_bytes()
                  for p in (self.root / ".rar-ai").rglob("*") if p.is_file()}
        old = manifest.read_bytes()
        code, out, err = self.cli("migrate", "--profile", "node")
        self.assertEqual(code, 0, err)
        plan = json.loads(out)
        self.assertEqual(manifest.read_bytes(), old)
        self.assertFalse((self.root / onboarding.BACKUP).exists())
        self.assertEqual(self.cli("migrate", "--profile", "python", "--apply",
                                  "--digest", plan["plan_digest"])[0], 2)
        self.assertEqual(self.cli("migrate", "--profile", "node", "--apply",
                                  "--digest", plan["plan_digest"])[0], 0)
        new = rar.manifest(self.root)
        self.assertEqual(new["schema"], 2)
        self.assertEqual(new["profile"], "node")
        self.assertEqual(new["custom_setting"], m["custom_setting"])
        self.assertEqual(new["checks"], m["checks"])
        self.assertEqual((self.root / onboarding.BACKUP).read_bytes(), old)
        for rel, data in before.items():
            if rel != onboarding.MANIFEST:
                self.assertEqual((self.root / rel).read_bytes(), data, rel)
        self.assertEqual((self.root / "AGENTS.md").read_text(encoding="utf-8"), "local rules")
        self.assertEqual(self.cli("status")[0], 0)
        self.assertEqual(self.cli("adopt", "--apply")[0], 2)
        self.assertEqual(json.loads(self.cli("migrate")[1])["status"], "ALREADY_SCHEMA_2")
        self.assertEqual(self.cli("migrate", "--profile", "php")[0], 2)
        # Explicit restoration of original manifest bytes: other state stays intact.
        manifest.write_bytes((self.root / onboarding.BACKUP).read_bytes())
        self.assertEqual(rar.manifest(self.root)["schema"], 1)

    def test_migration_stale_head_and_dirty_rejected(self):
        self.adopt()
        plan = json.loads(self.cli("migrate")[1])
        self.write("new.txt")
        self.assertEqual(self.cli("migrate", "--apply", "--digest", plan["plan_digest"])[0], 2)
        self.commit()
        self.assertEqual(self.cli("migrate", "--apply", "--digest", plan["plan_digest"])[0], 2)
        self.assertFalse((self.root / onboarding.BACKUP).exists())

    def test_schema2_unsafe_unit_rejected(self):
        self.adopt()
        path = self.root / onboarding.MANIFEST
        value = json.loads(path.read_text(encoding="utf-8"))
        value.update(schema=2, units=[{"path": "../outside", "profile": "python"}])
        path.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaises(Stop):
            rar.manifest(self.root)


if __name__ == "__main__":
    unittest.main()
