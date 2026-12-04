"""Policy and managed integration tests; browser smoke is explicit opt-in."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "template/.rar-ai/visual_qa.py"
SPEC = importlib.util.spec_from_file_location("visual_qa", RUNNER)
qa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(qa)


class PolicyTests(unittest.TestCase):
    def test_target_policy(self):
        self.assertTrue(qa.valid_target("http://127.0.0.1:4173/"))
        for url in ("https://127.0.0.1:4173/", "http://localhost:4173/",
                    "http://127.0.0.1/", "http://127.0.0.1:4173/?secret=x",
                    "http://user@127.0.0.1:4173/", "http://127.0.0.1:4173/#x",
                    "http://127.0.0.1:99999/", "http://example.com:4173/",
                    "http://127.0.0.1:4173/a\\b"):
            with self.subTest(url=url):
                self.assertFalse(qa.valid_target(url))

    def test_requests(self):
        target = "http://127.0.0.1:4173/"
        self.assertTrue(qa.allowed_request(target + "style.css", "GET", target))
        self.assertFalse(qa.allowed_request(target, "POST", target))
        self.assertFalse(qa.allowed_request("http://127.0.0.1:4174/", "GET", target))
        self.assertFalse(qa.allowed_request("https://example.com/", "GET", target))

    def test_preview_never_creates_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(qa.main(["--url", "http://127.0.0.1:4173/", "--out", str(out)]), 2)
            self.assertFalse(out.exists())

    def test_managed_and_skill_mirrors(self):
        self.assertIn('".rar-ai/visual_qa.py"', (ROOT / "rar.py").read_text(encoding="utf-8"))
        for role in ("ui-designer", "ux-designer", "qa-engineer", "speed-engineer"):
            a = (ROOT / f"template/.agents/skills/{role}/SKILL.md").read_bytes()
            b = (ROOT / f"template/.claude/skills/{role}/SKILL.md").read_bytes()
            self.assertEqual(a, b)
            self.assertIn(b"section 6", a)

    @unittest.skipUnless(os.environ.get("RAR_BROWSER_SMOKE") == "1", "optional installed-browser smoke")
    def test_real_browser_fixture(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                body = (b'<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">'
                        b'<title>Fixture</title><h1>Visual QA fixture</h1>')
                if self.path == "/broken":
                    body += b'<script>console.error("fixture error")</script>'
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    for path, expected in (("/", 0), ("/broken", 1)):
                        out = Path(tmp) / ("good" if expected == 0 else "bad")
                        code = qa.main(["--url", f"http://127.0.0.1:{server.server_port}{path}",
                                        "--out", str(out), "--run"])
                        self.assertEqual(code, expected)
                        report = json.loads((out / "report.json").read_text(encoding="utf-8"))
                        self.assertEqual(len(report["profiles"]), 4)
                        for profile in report["profiles"]:
                            self.assertTrue((out / profile["screenshot"]).is_file())
            finally:
                server.shutdown()
                thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
