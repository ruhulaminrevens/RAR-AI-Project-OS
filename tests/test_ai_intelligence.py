"""Offline metadata review and synthetic benchmark checks; no live tool claims."""
import contextlib
import io
import json
import unittest

import rar
from rar_os.core.paths import Stop
from rar_os.services import ai_intelligence as ai
from rar_os.services.ai_resource_ui import render_section


class IntelligenceTests(unittest.TestCase):
    observed = {"head": "a" * 40, "dirty": False}

    def metadata(self, tool):
        row = {"schema": 1, "tool": tool, "classification": "synthetic",
               "revision": ai.REFS[tool], "head": self.observed["head"],
               "controls": {k: True for k in ai.COMMON + ai.CONTROLS[tool]}}
        if tool == "omniroute":
            row.update(provider="demo-provider", allowlist=["demo-provider"])
        return row

    def test_all_tools_review_only(self):
        for tool in ai.REFS:
            result = ai.preflight(self.metadata(tool), self.observed)
            self.assertEqual(result["status"], "MANUAL_REVIEW_ONLY")
            self.assertEqual(result["execution"], "NOT_RUN")
            self.assertFalse(result["network"])
            self.assertFalse(result["writes"])
            self.assertFalse(result["authorization"])

    def test_all_restricted_classifications_hold(self):
        for tool in ai.REFS:
            for classification in ai.CLASSES[2:]:
                row = self.metadata(tool)
                row["classification"] = classification
                self.assertIn("RESTRICTED_OR_UNKNOWN_DATA", ai.preflight(row, self.observed)["reasons"])

    def test_every_missing_or_false_control_holds(self):
        for tool in ai.REFS:
            for flag in ai.COMMON + ai.CONTROLS[tool]:
                for missing in (True, False):
                    row = self.metadata(tool)
                    if missing:
                        del row["controls"][flag]
                    else:
                        row["controls"][flag] = False
                    self.assertEqual(ai.preflight(row, self.observed)["status"], "HOLD")

    def test_revision_checkpoint_and_provider(self):
        row = self.metadata("omniroute")
        row["revision"] = "b" * 40
        row["allowlist"] = []
        report = ai.preflight(row, {"head": "c" * 40, "dirty": True})
        self.assertEqual(set(report["reasons"]), {"REFERENCE_REVISION_MISMATCH",
                         "STALE_OR_DIRTY_CHECKPOINT", "PROVIDER_NOT_ALLOWLISTED"})
        self.assertNotIn("demo-provider", json.dumps(report))
        self.assertEqual(ai.preflight(self.metadata("headroom"), {"head": "a" * 40})["status"], "HOLD")

    def test_invalid_metadata_and_duplicate_keys(self):
        for raw in (b'{"schema":1,"schema":1}', b'not json', b'x' * (ai.MAX_INPUT + 1)):
            with self.assertRaises(Stop):
                ai.parse(raw)
        for field, value in (("payload", "arbitrary content"), ("schema", True),
                             ("classification", []), ("head", "bad")):
            row = self.metadata("headroom")
            row[field] = value
            with self.assertRaises(Stop):
                ai.preflight(row, self.observed)
        row = self.metadata("claude-mem")
        row["controls"]["cloud_sync_disabled"] = "true"
        with self.assertRaises(Stop):
            ai.preflight(row, self.observed)

    def test_synthetic_exact_benchmark(self):
        result = ai.benchmark()
        self.assertEqual(result["status"], "PASS")
        self.assertTrue(result["roundtrip_exact"])
        self.assertTrue(result["critical_marker_preserved"])
        self.assertGreater(result["bytes_saved"], 0)
        self.assertIsNone(result["token_savings"])
        self.assertEqual(result["upstream_headroom"], "NOT_RUN")
        self.assertEqual(result, ai.benchmark())

    def test_cli_and_dashboard_status(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(rar.main(["ai-intelligence", "status"]), 0)
        status = json.loads(output.getvalue())
        self.assertEqual(status["status"], "NOT_CONFIGURED")
        self.assertEqual(len(status["tools"]), 4)
        self.assertIn("Optional AI Intelligence", render_section())
        for tool in ai.REFS:
            self.assertIn(tool + " — NOT_RUN", render_section())


if __name__ == "__main__":
    unittest.main()
