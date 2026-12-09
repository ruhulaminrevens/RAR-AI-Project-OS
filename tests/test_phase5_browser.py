"""Actual Chromium desktop/mobile offline report acceptance."""
import os
from pathlib import Path
import tempfile
import unittest
from rar_os.services import command_center, observability

@unittest.skipUnless(os.environ.get("RAR_BROWSER_SMOKE")=="1","optional Chromium fixture")
class Dashboard(unittest.TestCase):
    def test_sidebar_scrollspy_mobile_theme_and_xss(self):
        from playwright.sync_api import sync_playwright, expect
        checks=[observability.row("git","PASS","Clean"),observability.row("validation","STALE",'<img src=x onerror="alert(1)">')]
        checks.extend(observability.row("local_stage","NOT_CONFIGURED","No stage") for _ in range(12))
        snapshot={"observed_utc":"2026-12-04T00:00:00+00:00","head":"a"*40,"max_age_seconds":3600,
                  "checks":checks,"note":"Local only"}
        page_html=command_center.render(snapshot)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"report.html"
            path.write_text(page_html,encoding="utf-8")
            with sync_playwright() as p:
                browser=p.chromium.launch()
                try:
                    page=browser.new_page(viewport={"width":1280,"height":800},color_scheme="light",reduced_motion="reduce")
                    requests=[]
                    page.on("request",lambda req: requests.append(req.url))
                    page.goto(path.as_uri())
                    self.assertEqual(page.locator("#sidebar").evaluate("el=>getComputedStyle(el).position"),"sticky")
                    self.assertEqual(page.locator("img").count(),0)
                    page.locator('nav a[href="#validation"]').click()
                    expect(page.locator('nav a[href="#validation"]')).to_have_attribute("aria-current","location",timeout=5000)
                    self.assertIn("parent-active",page.locator('nav a[href="#checks"]').get_attribute("class"))
                    page.get_by_role("button",name="Toggle theme").click()
                    self.assertEqual(page.locator("html").get_attribute("data-theme"),"dark")
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),1280)
                    self.assertFalse(any(x.startswith(("http:","https:")) for x in requests))
                    mobile=browser.new_page(viewport={"width":390,"height":844},color_scheme="dark",reduced_motion="reduce")
                    mobile.goto(path.as_uri())
                    menu=mobile.get_by_role("button",name="Navigation")
                    menu.click()
                    self.assertEqual(menu.get_attribute("aria-expanded"),"true")
                    mobile.keyboard.press("Escape")
                    self.assertEqual(menu.get_attribute("aria-expanded"),"false")
                    self.assertTrue(menu.evaluate("el=>el===document.activeElement"))
                    menu.click()
                    mobile.locator('nav a[href="#reliability"]').click()
                    self.assertEqual(menu.get_attribute("aria-expanded"),"false")
                    self.assertLessEqual(mobile.evaluate("document.documentElement.scrollWidth"),390)
                finally:
                    browser.close()

    def test_status_contrast_after_theme_override(self):
        from playwright.sync_api import sync_playwright
        import re
        def luminance(rgb):
            channels=[int(v)/255 for v in re.findall(r"\d+",rgb)[:3]]
            linear=[v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in channels]
            return sum(v*w for v,w in zip(linear,(0.2126,0.7152,0.0722)))
        snapshot={"observed_utc":"2026-12-05T00:00:00+00:00","head":"a"*40,"max_age_seconds":3600,
                  "checks":[observability.row("git","PASS","Clean"),observability.row("validation","FAIL","Failed")],"note":"Local only"}
        with sync_playwright() as p:
            browser=p.chromium.launch()
            try:
                for scheme in ("light","dark"):
                    page=browser.new_page(viewport={"width":1280,"height":800},color_scheme=scheme,reduced_motion="reduce")
                    try:
                        page.set_content(command_center.render(snapshot))
                        for _ in range(3):
                            for status in ("PASS","FAIL"):
                                fg,bg=page.locator(".status."+status).first.evaluate('el=>[getComputedStyle(el).color,getComputedStyle(el.closest("section")).backgroundColor]')
                                a,b=sorted((luminance(fg),luminance(bg)))
                                self.assertGreaterEqual((b+0.05)/(a+0.05),4.5,(scheme,page.locator("html").get_attribute("data-theme"),status))
                            page.get_by_role("button",name="Toggle theme").click()
                    finally:
                        page.close()
            finally:
                browser.close()
