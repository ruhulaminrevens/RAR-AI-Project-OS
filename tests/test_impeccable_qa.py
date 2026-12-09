"""Adapter contract tests; mocked process is not native engine evidence."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("impeccable_qa", ROOT / "template/.rar-ai/impeccable_qa.py")
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)


class ImpeccableTests(unittest.TestCase):
    def test_contract(self):
        for code, payload, status in (
            (0, b"[]", "DETECTOR_CLEAN"),
            (0, b'[{"antipattern":"advisory"}]', "REVIEW"),
            (2, b'[{"antipattern":"stripe"}]', "REVIEW"),
            (2, b"[]", "FAIL"), (1, b"[]", "FAIL"),
            (0, b"{}", "FAIL"), (0, b"not json", "FAIL"),
            (0, b"[{}]", "FAIL"),
        ):
            self.assertEqual(qa.interpret(code, payload)[0], status)

    def test_self_test_failure_precedence(self):
        for clean, positive, expected in (
            ({"status": "DETECTOR_CLEAN"}, {"status": "REVIEW", "exit_code": 2}, "PASS"),
            ({"status": "FAIL"}, {"status": "NOT_RUN"}, "FAIL"),
            ({"status": "NOT_RUN"}, {"status": "FAIL"}, "FAIL"),
            ({"status": "NOT_RUN"}, {"status": "DETECTOR_CLEAN"}, "FAIL"),
            ({"status": "REVIEW"}, {"status": "NOT_RUN"}, "FAIL"),
            ({"status": "NOT_RUN"}, {"status": "REVIEW", "exit_code": 0}, "FAIL"),
            ({"status": "DETECTOR_CLEAN"}, {"status": "NOT_RUN"}, "NOT_RUN"),
            ({"status": "NOT_RUN"}, {"status": "REVIEW", "exit_code": 2}, "NOT_RUN"),
            ({"status": "NOT_RUN"}, {"status": "NOT_RUN"}, "NOT_RUN"),
        ):
            with self.subTest(clean=clean, positive=positive):
                self.assertEqual(qa.self_test_status(clean, positive), expected)

    def test_platform_pins(self):
        self.assertEqual(len(qa.PINS), 5)
        for name, checksum in qa.PINS.values():
            self.assertTrue(name.startswith("impeccable-"))
            self.assertRegex(checksum, r"^[0-9a-f]{64}$")

    def test_explicit_preview_no_process(self):
        # platform.machine() may shell out on first use (Windows, Python 3.11);
        # pin the platform so only an unexpected detector launch trips the mock.
        with patch.object(qa, "pin", return_value=None), patch.object(qa.subprocess, "run") as run:
            self.assertEqual(qa.main([]), 2)
            run.assert_not_called()

    def test_missing_and_tampered_binary(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(qa, "pin", return_value=("engine", "0"*64)), patch.object(qa.subprocess, "run") as run:
            path = Path(tmp) / "engine"
            self.assertEqual(qa.scan(path, b"a{}", ".css")["status"], "NOT_RUN")
            path.write_bytes(b"tampered")
            self.assertEqual(qa.scan(path, b"a{}", ".css")["status"], "FAIL")
            run.assert_not_called()

    def test_verified_copy_and_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "engine"
            path.write_bytes(b"fixture binary")
            with patch.object(qa, "pin", return_value=("engine", qa.digest(path.read_bytes()))), patch.object(qa.subprocess, "run") as run:
                run.return_value = subprocess.CompletedProcess([], 2, b'[{"antipattern":"stripe","snippet":"private"}]', b"private")
                report = qa.scan(path, b".card{}", ".css")
                self.assertEqual(report["status"], "REVIEW")
                self.assertEqual(report["rules"], ["stripe"])
                self.assertNotIn("private", str(report))
                args, kwargs = run.call_args
                self.assertEqual(args[0][1:4], ["detect", "--json", "--no-config"])
                self.assertNotEqual(Path(args[0][0]), path)
                self.assertNotIn("GITHUB_TOKEN", kwargs["env"])
                self.assertFalse(report["release_authorized"])
                run.side_effect = subprocess.TimeoutExpired([], 1)
                self.assertEqual(qa.scan(path, b"a{}", ".css")["status"], "FAIL")

    def test_invalid_fixture_and_managed(self):
        self.assertIn('".rar-ai/impeccable_qa.py"', (ROOT / "rar.py").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty"
            path.touch()
            with self.assertRaises(ValueError):
                qa.read_regular(path, 10)


if __name__ == "__main__":
    unittest.main()
