"""System design planning uses synthetic local Git projects only."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import rar
from rar_os.core.paths import Stop
from rar_os.services import command_center, system_design
from tests.test_performance import Fixture, cli, git

FRAMEWORK = rar.FRAMEWORK.read_text(encoding="utf-8")


class SystemDesignTests(unittest.TestCase):
    def test_managed_catalog_order_and_integrity(self):
        names = ("Caching|Load Balancer|CDN|Database Index|Read Replicas|Sharding|Consistent Hashing|"
                 "Message Queue|Pub/Sub|Stream Processing|WebSockets|Rate Limiting|API Gateway|"
                 "Circuit Breaker|Replication|Leader Election|CAP Theorem|SQL Transactions|NoSQL|"
                 "Saga Pattern|Object Storage|Search Index|Bloom Filter|Idempotency Key|Monitoring")
        domain = rar.framework_index()[1][2]["body"]
        self.assertEqual([r["name"] for r in system_design.catalog(domain)], names.split("|"))
        for old, new in [("SD-01", "SD-02"), ("| SD-19", "| broken"), ("| always |", "| typo |"),
                         ("| Caching |", "| CDN |")]:
            with self.subTest(old=old), self.assertRaises(Stop):
                system_design.catalog(domain.replace(old, new))
        managed = dict(rar.managed_files())
        for name in (".agents/skills/architect/SKILL.md", ".claude/skills/architect/SKILL.md",
                     ".rar-ai/PROMPTS.md", ".rar-ai/ROLE_PLAYBOOK.md"):
            self.assertIn(name, managed)
            self.assertIn("system-design", (rar.KIT / "template" / name).read_text(encoding="utf-8"))

    def test_route_architecture_and_keep_mixed_design_intent(self):
        with tempfile.TemporaryDirectory() as root:
            for task in ("System Design", "system-design review", "সিস্টেম ডিজাইন", "System design and UI"):
                code, out = cli("--root", root, "find-skills", "--profile", "python", "--task", task)
                self.assertEqual(code, 0)
                roles = json.loads(out)["roles"]
                self.assertIn("architect", roles)
                self.assertEqual("ui-designer" in roles, "UI" in task)

    def test_cli_focus_privacy_and_no_changes(self):
        app = Fixture({"index.html": "private-fixture-content", "schema.sql": "-- example"})
        self.addCleanup(app.close)
        app.write({"untracked.php": "fixture"})
        args = ["--root", str(app.root), "--format", "json", "system-design"]
        code, out = cli(*args)
        self.assertEqual(code, 0, out)
        data = json.loads(out)
        self.assertTrue(data["dirty"])
        self.assertEqual(data["traits"], ["db", "web"])
        self.assertEqual(data["execution"], "NOT_RUN")
        self.assertFalse(data["writes"] or data["network"])
        self.assertNotIn("private-fixture", out)
        self.assertNotIn("index.html", out)
        first = {r["id"] for r in data["concepts"] if r["priority"] == "REVIEW_FIRST"}
        self.assertTrue({"SD-03", "SD-04", "SD-18", "SD-25"} <= first)
        self.assertFalse({"SD-06", "SD-24"} & first)
        args += ["--focus", "transactions", "--focus", "realtime"]
        rows = json.loads(cli(*args)[1])["concepts"]
        self.assertEqual(rows[23]["matched"], ["transactions"])
        self.assertEqual(rows[10]["matched"], ["realtime"])
        md = cli(*args, "--markdown")[1]
        self.assertIn("## Decision log", md)
        self.assertLess(md.index("SD-24"), md.index("## Conditional"))
        self.assertEqual(git(app.root, "status", "--porcelain"), "?? untracked.php")

    def test_export_reuses_inventory_and_warns_on_limited_scan(self):
        app = Fixture({"app.py": "import sqlite3"})
        self.addCleanup(app.close)
        with tempfile.TemporaryDirectory() as tmp:
            # macOS may expose its temporary directory through the /var symlink.
            dest = Path(tmp).resolve() / "review.html"
            args = ["--root", str(app.root), "command-center", "--out", str(dest)]
            code, out = cli(*args)
            self.assertEqual(code, 0, out)
            preview = json.loads(out)
            with patch("rar_os.services.performance.MAX_SCAN_FILES", 0), \
                    patch.object(system_design, "inspect", side_effect=AssertionError("second scan")):
                code, out = cli(*args, "--apply", "--digest", preview["plan_digest"])
            self.assertEqual(code, 0, out)
            html = dest.read_text(encoding="utf-8")
            self.assertIn('href="#system-design"', html)
            self.assertIn("Scan limit reached", html)
            self.assertIn("Review first (1)", html)
            self.assertIn("Conditional (24)", html)
            self.assertIn("Idempotency Key", html)

    def test_empty_hints_and_escaping(self):
        inv = dict(traits=[], files_scanned=0, truncated=True, dirty=False, head="a" * 40)
        report = system_design.review(FRAMEWORK, inv)
        self.assertEqual(report["review_first"], 1)
        self.assertIn("Scan limit reached", system_design.markdown(report))
        report["concepts"][0]["name"] = "<img src=x>"
        self.assertIn("&lt;img src=x&gt;", command_center._render_system_design(report))
        self.assertIn("unavailable", command_center._render_system_design(None))
