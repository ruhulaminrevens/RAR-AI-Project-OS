"""Focused tests of advisory routing; no upstream execution or visual claims."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from rar_os.services import design_actions, routing


class ImpeccableActionsTests(unittest.TestCase):
    def test_catalog_and_modes(self):
        actions = [a for group in design_actions.GROUPS.values() for a in group]
        self.assertEqual(len(actions), 24)
        self.assertEqual(len(set(actions)), 24)
        self.assertEqual(set(design_actions.MODES), {"operate", "persuade", "read", "experience"})
        for action in actions:
            advice = design_actions.advise("impeccable " + action + " sample")
            self.assertEqual(advice["action"], action)
            self.assertEqual(advice["execution"], "NOT_RUN")
            self.assertEqual(advice["detector"], "NOT_RUN")
            self.assertFalse(advice["upstream_installed"])
            self.assertNotIn("sample", str(advice))

    def test_scope_and_unavailable_tools(self):
        self.assertEqual(design_actions.advise("/impeccable")["status"], "MENU")
        self.assertEqual(design_actions.advise("$impeccable nonsense")["status"], "UNKNOWN_ACTION")
        self.assertEqual(design_actions.advise("impeccable live")["status"], "EXTERNAL_TOOL_NOT_ENABLED")
        self.assertEqual(design_actions.advise("impeccable generate")["status"], "EXTERNAL_TOOL_NOT_ENABLED")
        self.assertIn("read-only", design_actions.advise("impeccable audit")["scope"])
        self.assertIsNone(design_actions.advise("backend impeccable audit"))
        self.assertIsNone(design_actions.advise("impeccablex audit"))

    def test_route_and_explicit_kind_precedence(self):
        roles = {r for _, _, _, rs in routing.RULES for r in rs}
        roles.update(("tech-lead", "qa-engineer", "security-engineer", "project-manager"))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def route(task, **kw):
                return routing.route(root, task, profile="generic", roles=roles,
                                     domains=set(range(1, 21)), **kw)
            with patch("subprocess.Popen", side_effect=AssertionError("unexpected process")):
                report = route("impeccable critique settings", risk="critical")
                self.assertIn("design", report["categories"])
                self.assertIn("ui-designer", report["roles"])
                self.assertIn("security-engineer", report["roles"])
                self.assertIn("security-review", report["required_gates"])
                self.assertEqual(report["design_workflow"]["action"], "critique")
                self.assertEqual(report["execution"], "NOT_RUN")
                self.assertNotIn("design_workflow", route("impeccable audit", kind="security"))
                self.assertNotIn("design_workflow", route("fix backend bug"))
                self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
