"""Contract and safety tests for the hardened consolidated one-click Windows acceptance runner."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PS1 = ROOT / "scripts/windows_acceptance.ps1"
CMD = ROOT / "scripts/run_windows_acceptance.cmd"
DOC = ROOT / "docs/v3/WINDOWS_ONE_CLICK_ACCEPTANCE.md"


class WindowsAcceptanceSuiteTests(unittest.TestCase):
    def test_ci_browser_lane_includes_unified_and_pulsoicon(self):
        workflow = (ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8")
        browser = workflow.split("  browser-smoke:", 1)[1].split("  php-smoke:", 1)[0]
        self.assertIn("RAR_BROWSER_SMOKE: '1'", browser)
        self.assertIn("test_pulsoicon.py", browser)
        self.assertIn("test_command_center_unified.py", browser)

    def test_files_exist(self):
        for p in (PS1, CMD, DOC):
            self.assertTrue(p.is_file(), f"Missing {p}")

    def test_cmd_invokes_ps1_safely(self):
        text = CMD.read_text(encoding="utf-8")
        self.assertIn("windows_acceptance.ps1", text)
        self.assertIn("-NoProfile", text)
        self.assertIn("exit /b %ERRORLEVEL%", text)
        self.assertNotIn("git push", text.lower())

    def test_ps1_enforces_fail_closed_incomplete_evidence_and_no_false_pass(self):
        text = PS1.read_text(encoding="utf-8")
        for token in (
            "ExpectedHead",
            "rev-parse",
            "status --porcelain --untracked-files=all",
            "OutputDir must be outside the repository root",
            "Parse-UnittestLog",
            "ForbidSkips",
            "windows_batch_fixture",
            "test_fixed_flutter_batch_only",
            "release_security_review",
            "release_candidate",
            "Get-FileHash -LiteralPath $candZipPath -Algorithm SHA256",
            "test_phase5_browser.py",
            "test_visual_qa.py",
            "test_pulsoicon.py",
            "test_command_center_unified.py",
            "RAR_BROWSER_SMOKE",
            "core_skip_coverage",
            "rar_os.services.acceptance_coverage",
            "09-core-skip-coverage.json",
            "release_authorized   = $false",
            "INCOMPLETE_EVIDENCE",
            "$overallExit = 3",
            "Sanitize-Text",
            'ErrorActionPreference = "Continue"',
            "summary.json",
            "summary.md",
        ):
            self.assertIn(token, text, f"Missing contract token: {token}")
        # Must remain strictly offline and read-only on repo/GitHub
        for forbidden in ("Invoke-WebRequest", "Invoke-RestMethod", "curl ", "wget ", "pip install", "npm install", "git push", "git commit"):
            self.assertNotIn(forbidden, text, f"Forbidden network/mutation token found: {forbidden}")
        self.assertEqual(text.count("{"), text.count("}"))
        self.assertIsNotNone(re.search(r"exit\s+\$overallExit", text))


if __name__ == "__main__":
    unittest.main()
