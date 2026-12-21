"""Local planner tests; no external skills service or runtime exercised."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import rar
from rar_os.services import routing, skill_discovery


class SkillDiscoveryTests(unittest.TestCase):
    def test_cli_local_plan_and_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text("synthetic fixture", encoding="utf-8")
            args = ["--root", str(root), "find-skills", "--profile", "static-web",
                    "--task", "Review UI accessibility of confidential-fixture-name"]
            for extra, expected in (([], "USE_EXISTING_FIRST"), (["--gap"], "DISCOVERY_REVIEW_REQUIRED")):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(rar.main(args + extra), 0)
                result = json.loads(out.getvalue())
                self.assertEqual(result["status"], expected)
                self.assertIn("web ui ux accessibility", result["generic_queries"])
                self.assertIn("ui-designer", result["roles"])
                self.assertTrue(result["curated_references"])
                self.assertTrue(result["directory_categories"])
                self.assertNotIn("confidential-fixture-name", out.getvalue())
                self.assertNotIn(str(root), out.getvalue())
                self.assertFalse(result["network"])
                self.assertFalse(result["writes"])
                self.assertFalse(result["authorization"])
                self.assertEqual(result["external_search"], "NOT_RUN")
                self.assertEqual(result["installation"], "NOT_RUN")

    def test_design_standard_is_prioritized_without_activation(self):
        for profile in ("flutter", "static-web", "wordpress", "node", "financial-tally"):
            route = {"profile": profile, "categories": ["design"], "roles": ["ui-designer"],
                     "domains": [2], "status": "PLANNED"}
            result = skill_discovery.plan(route, rar.skill_sources(), rar.design_tools())
            refs = result["curated_references"]
            self.assertEqual([r["id"] for r in refs[:5]], list(skill_discovery.DESIGN_STANDARD))
            self.assertLessEqual(len(refs), 8)
            self.assertTrue(all(r["status"] == "REFERENCE_ONLY" for r in refs))
            self.assertEqual(result["installation"], "NOT_RUN")
            self.assertFalse(result["network"])
            self.assertFalse(result["authorization"])
        route = {"profile": "python", "categories": ["architecture"],
                 "roles": ["architect"], "domains": [3], "status": "PLANNED"}
        self.assertEqual(skill_discovery.plan(route, rar.skill_sources(), rar.design_tools())
                         ["curated_references"], [])

    def test_all_profiles_and_categories(self):
        self.assertEqual(set(skill_discovery.STACK), set(routing.ADAPTERS))
        self.assertEqual(set(skill_discovery.QUERIES), set(routing.KINDS))
        for profile in skill_discovery.STACK:
            for kind in routing.KINDS:
                selected = {"profile": profile, "categories": [kind], "roles": ["tech-lead"],
                            "domains": [10], "status": "PLANNED"}
                result = skill_discovery.plan(selected, rar.skill_sources(), rar.design_tools(), gap=True)
                self.assertTrue(result["generic_queries"])
                self.assertTrue(result["directory_categories"])
                self.assertEqual(result["status"], "DISCOVERY_REVIEW_REQUIRED")

    def test_ambiguous_profile_and_query_budget(self):
        selected = {"profile": "generic", "categories": list(routing.KINDS),
                    "roles": ["tech-lead"], "domains": [10], "status": "PROFILE_REVIEW_REQUIRED"}
        result = skill_discovery.plan(selected, rar.skill_sources(), rar.design_tools(), gap=True)
        self.assertEqual(result["status"], "PROFILE_REVIEW_REQUIRED")
        self.assertLessEqual(len(result["generic_queries"]), 4)
        self.assertLessEqual(len(result["curated_references"]), 8)

    def test_documentation_map(self):
        body = (rar.TEMPLATE / ".rar-ai/ENGINEERING_FRAMEWORK.md").read_text(encoding="utf-8")
        block = body.split("#### Project documentation coverage map (domains 01–15)", 1)[1].split("### 08.", 1)[0]
        for i in range(1, 16):
            self.assertIn(f"| {i:02d} |", block)
        entry = (rar.TEMPLATE / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("safe skill discovery", entry)
        self.assertIn("Do not auto-install", entry)


if __name__ == "__main__":
    unittest.main()
