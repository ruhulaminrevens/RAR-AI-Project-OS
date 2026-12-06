"""RME-04A PulsoIcon provenance, SVG allowlist, XSS, byte-budget, and Chromium motion tests."""
import os
import unittest

from rar_os.services import icons


class PulsoIconRegistryTests(unittest.TestCase):
    def test_provenance_license_and_pinned_subset_valid(self):
        subset = icons.load_subset()
        self.assertEqual(subset["provenance"]["source_repo"], "CityPulso/PulsoIcon-Package")
        self.assertEqual(subset["provenance"]["pinned_commit"], "b13f966ab49104e7be6d4392ec8f9c55cc6bc32d")
        self.assertEqual(subset["provenance"]["upstream_version"], "6.2.1")
        lic = icons.verify_license()
        self.assertTrue(lic["ok"], lic)
        # All 7 required §4.1 slots plus unified dashboard slots present
        for slot in ("overview", "roadmap", "repository", "security", "milestone", "github", "health", "tasks", "release", "portfolio", "handover", "testing", "blocker"):
            svg = icons.render_svg(slot)
            self.assertIn("pulsoicon-", svg)
            self.assertIn('stroke="currentColor"', svg)
            self.assertIn('aria-hidden="true"', svg)
            self.assertIn("data-pulso-motion=", svg)

    def test_unknown_key_renders_safe_fallback_and_label_mode(self):
        fb = icons.render_svg("does-not-exist-<script>", label="Status indicator")
        self.assertIn('data-pulso-fallback="true"', fb)
        self.assertIn('role="img" aria-label="Status indicator"', fb)
        self.assertNotIn("<script>", fb)

    def test_strict_geometry_allowlist_rejects_untrusted_svg(self):
        bad_nodes = [
            {"tag": "script", "attrs": {"d": "M0 0"}},
            {"tag": "foreignObject", "attrs": {"x": "0"}},
            {"tag": "path", "attrs": {"d": "M0 0", "onload": "alert(1)"}},
            {"tag": "path", "attrs": {"d": "javascript:alert(1)"}},
            {"tag": "rect", "attrs": {"x": "0", "y": "0", "width": "10", "height": "10", "href": "https://evil.example"}},
            {"tag": "path", "attrs": {"d": "M0 0", "d2": "x"}},
            {"tag": "circle", "attrs": {"cx": "12", "cy": "12", "r": "10"}, "motion": {"r": "unknown-recipe"}},
        ]
        for node in bad_nodes:
            with self.subTest(node=node), self.assertRaises(ValueError):
                icons.validate_node(node)

    def test_byte_budget_stays_lightweight(self):
        rep = icons.byte_budget_report()
        self.assertGreaterEqual(rep["icon_count"], 20)
        self.assertLessEqual(rep["subset_json_bytes"], 32 * 1024)
        self.assertLessEqual(rep["inline_runtime_total_bytes"], 10 * 1024)
        self.assertLessEqual(rep["rendered_all_svg_bytes"], 24 * 1024)

    @unittest.skipUnless(os.environ.get("RAR_BROWSER_SMOKE") == "1", "optional Chromium fixture")
    def test_chromium_csp_motion_and_reduced_motion(self):
        from playwright.sync_api import sync_playwright

        page_html = (
            '<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'; connect-src \'none\'">'
            f'<style>{icons.motion_css()}</style></head><body>'
            f'<button id="btn-overview" type="button">{icons.render_svg("overview")}<span>Overview</span></button>'
            f'<button id="btn-roadmap" type="button">{icons.render_svg("roadmap")}<span>Roadmap</span></button>'
            f'<button id="btn-security" type="button">{icons.render_svg("security")}<span>Security</span></button>'
            f'<script>{icons.motion_player_js()}</script></body></html>'
        )
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                # 1. Normal motion preference: focus/hover triggers genuine WAAPI animations on SVG children
                page = browser.new_page(viewport={"width": 800, "height": 600}, reduced_motion="no-preference")
                errors = []
                requests = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                page.on("request", lambda r: requests.append(r.url))
                page.set_content(page_html)
                page.locator("#btn-roadmap").focus()
                anim_count = page.evaluate(
                    "() => [...document.querySelectorAll('#btn-roadmap svg [data-pulso-motion]')]"
                    ".reduce((acc, el) => acc + el.getAnimations().length, 0)"
                )
                self.assertGreater(anim_count, 0, "Expected PulsoIcon per-element WAAPI animations to run on focus")
                self.assertEqual(errors, [])
                self.assertFalse(any(u.startswith(("http:", "https:")) for u in requests))
                page.close()

                # 2. Reduced motion preference: zero animations triggered
                page_red = browser.new_page(viewport={"width": 800, "height": 600}, reduced_motion="reduce")
                page_red.set_content(page_html)
                page_red.locator("#btn-roadmap").focus()
                red_count = page_red.evaluate(
                    "() => [...document.querySelectorAll('#btn-roadmap svg [data-pulso-motion]')]"
                    ".reduce((acc, el) => acc + el.getAnimations().length, 0)"
                )
                self.assertEqual(red_count, 0, "Reduced motion must suppress nonessential icon animations")
                page_red.close()
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
