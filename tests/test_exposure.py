import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import rar
from rar_os.core.paths import Stop
from rar_os.services import exposure

ROOT = Path(__file__).resolve().parents[1]
FAKE = "api_key = '" + "synthetic-value-123456" + "'"


class ExposureScanTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "dist").mkdir()

    def put(self, name, body):
        path = self.root / "dist" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")

    def kinds(self):
        report = exposure.scan(self.root, "dist")
        return report, {(f["kind"], f["severity"]) for f in report["findings"]}

    def test_clean_build_passes_but_server_gate_stays_not_run(self):
        self.put("app.js", "export const a=1;")
        report, _ = self.kinds()
        self.assertEqual((report["status"], report["server_side_gate"]), ("PASS", "NOT_RUN"))

    def test_high_findings_fail_and_never_print_values(self):
        self.put("app.js", FAKE + "\n//# sourceMappingURL=data:application/json;base64,AAAA")
        self.put("app.js.map", "{}")
        self.put(".env", "X=1")
        report, kinds = self.kinds()
        self.assertEqual(report["status"], "FAIL")
        for kind in ("potential-credential", "source-map-file", "inline-source-map", "secret-or-database-file"):
            self.assertIn((kind, "high"), kinds)
        self.assertNotIn("synthetic-value", json.dumps(report) + exposure.markdown(report))

    def test_review_findings(self):
        self.put("app.js", "console.log('x');\n//# sourceMappingURL=app.js.map")
        self.put("openapi.json", "{}")
        self.put("admin/page.html", "<p>ok</p>")
        report, kinds = self.kinds()
        self.assertEqual(report["status"], "REVIEW")
        for kind in ("debug-statement", "source-map-reference", "api-or-internal-document", "admin-or-unreleased-name"):
            self.assertIn((kind, "review"), kinds)

    def test_empty_folder_is_not_a_pass(self):
        self.assertEqual(exposure.scan(self.root, "dist")["status"], "REVIEW")

    def test_unsafe_or_missing_folder_stops(self):
        for bad in ("..", ".", "missing", str(self.root)):
            with self.assertRaises(Stop, msg=bad):
                exposure.scan(self.root, bad)

    def test_cli_exit_code(self):
        self.put("app.js.map", "{}")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = rar.main(["--root", str(self.root), "exposure", "--dir", "dist", "--markdown"])
        self.assertEqual(code, 1)
        self.assertIn("source-map-file", out.getvalue())


class AntiCloneGuidanceTests(unittest.TestCase):
    def read(self, rel):
        return (ROOT / "template" / rel).read_text(encoding="utf-8")

    def test_framework_and_skills_link_the_guidance(self):
        self.assertIn("Anti-clone and client exposure review", self.read(".rar-ai/ENGINEERING_FRAMEWORK.md"))
        self.assertIn("Anti-clone", self.read(".claude/skills/security-engineer/SKILL.md"))
        self.assertIn("Plain-writing checks", self.read(".rar-ai/DESIGN_GUIDE.md"))
        self.assertIn("petergyang/no-ai-slop/tree/000650b156983f5159695b441477f4e63b25dc85",
                      self.read(".rar-ai/SKILL_SOURCES.md"))
