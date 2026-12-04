"""Real Chromium baseline and intentional visual/keyboard regression."""
import os
from pathlib import Path
import tempfile
import unittest
from rar_os.services import visual

HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<style>:root{color-scheme:light dark}body{font:20px sans-serif;margin:20px}
button{padding:8px}</style><title>Fixture</title></head>
<body><button id="action">Start</button><p role="status" id="status"></p>
<script>document.querySelector('#action').onclick=()=>document.querySelector('#status').textContent='Ready';</script>
</body></html>"""

@unittest.skipUnless(os.environ.get("RAR_BROWSER_SMOKE")=="1","optional Chromium fixture")
class VisualRegression(unittest.TestCase):
    def test_actual_capture_and_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            p=root/"page.html"
            p.write_text(HTML,encoding="utf-8")
            a=visual.capture(root,"page.html",root/"screenshots")
            self.assertEqual(a["status"],"BASELINE_ONLY",a)
            self.assertEqual(len(list((root/"screenshots").glob("*.png"))),4)
            b=visual.capture(root,"page.html")
            self.assertEqual(visual.compare(a,a)["status"],"PASS")
            self.assertEqual(visual.compare(a,b,0.5)["status"],"PASS",visual.compare(a,b,0.5))
            p.write_text(HTML.replace("margin:20px","margin:65px;background:#cc2244"),encoding="utf-8")
            c=visual.capture(root,"page.html")
            self.assertEqual(c["status"],"BASELINE_ONLY",c)
            self.assertEqual(visual.compare(a,c)["status"],"FAIL")
            self.assertEqual(visual.compare(a,c,0.5)["status"],"FAIL",visual.compare(a,c,0.5))
            p.write_text(HTML.replace("textContent='Ready'","textContent='Wrong'"),encoding="utf-8")
            d=visual.capture(root,"page.html")
            self.assertEqual(d["status"],"FAIL",d)
