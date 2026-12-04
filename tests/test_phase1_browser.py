"""Real Chromium interaction smoke for the original static starter."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import tempfile
import threading
import unittest

import rar
from rar_os.services import scaffold


@unittest.skipUnless(os.environ.get("RAR_BROWSER_SMOKE") == "1", "optional Chromium fixture")
class StarterBrowser(unittest.TestCase):
    def test_static_starter_click(self):
        from playwright.sync_api import sync_playwright
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            preview = scaffold.scaffold(root, rar.KIT, "static-web", apply=False,
                                        expected_digest=None, writer=rar.atomic)
            scaffold.scaffold(root, rar.KIT, "static-web", apply=True,
                              expected_digest=preview["plan_digest"], writer=rar.atomic)
            handler = functools.partial(SimpleHTTPRequestHandler, directory=str(root))
            with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    with sync_playwright() as p:
                        browser = p.chromium.launch()
                        try:
                            page = browser.new_page(viewport={"width": 390, "height": 844},
                                                    reduced_motion="reduce")
                            page.goto(f"http://127.0.0.1:{server.server_port}/")
                            page.get_by_role("button", name="Start").click()
                            self.assertEqual(page.get_by_role("status").inner_text(), "Ready")
                            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
                        finally:
                            browser.close()
                finally:
                    server.shutdown()
                    thread.join(timeout=5)
