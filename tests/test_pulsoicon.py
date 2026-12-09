"""RME-04A PulsoIcon provenance, SVG allowlist, XSS, byte-budget, and Chromium motion tests."""
import os
import unittest

from rar_os.services import icons


class PulsoIconRegistryTests(unittest.TestCase):
    def test_gitattributes_keeps_vendored_assets_byte_exact(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, ".gitattributes"), encoding="utf-8") as stream:
            rules = [line.split() for line in stream if line.strip() and not line.startswith("#")]
        self.assertIn(["rar_os/assets/**", "-text"], rules)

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
        self.assertLessEqual(rep["inline_runtime_total_bytes"], 12 * 1024)
        self.assertLessEqual(rep["rendered_all_svg_bytes"], 24 * 1024)

    @unittest.skipUnless(os.environ.get("RAR_BROWSER_SMOKE") == "1", "optional Chromium fixture")
    def test_chromium_csp_motion_and_reduced_motion(self):
        from playwright.sync_api import sync_playwright

        subset = icons.load_subset()
        all_slots = sorted(subset["semantic_map"])
        buttons = "".join(
            f'<button id="btn-{slot}" data-slot="{slot}" type="button">{icons.render_svg(slot)}<span>{slot}</span></button>'
            for slot in all_slots
        )
        page_html = (
            '<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'; connect-src \'none\'">'
            f'<style>{icons.motion_css()}</style></head><body>{buttons}'
            f'<script>{icons.motion_player_js()}</script></body></html>'
        )
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                # 1. Normal motion preference: verify ALL 20 icons animate on focus, dual-track draw timing, reset on blur, and touch playback
                page = browser.new_page(viewport={"width": 1000, "height": 700}, reduced_motion="no-preference")
                errors = []
                requests = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                page.on("request", lambda r: requests.append(r.url))
                page.set_content(page_html)

                for slot in all_slots:
                    page.locator(f"#btn-{slot}").focus()
                    anim_count = page.evaluate(
                        f"() => [...document.querySelectorAll('#btn-{slot} svg [data-pulso-motion]')]"
                        ".reduce((acc, el) => acc + el.getAnimations().length, 0)"
                    )
                    self.assertGreater(anim_count, 0, f"Expected WAAPI animations on focus for slot '{slot}'")

                # Verify dual-track draw+opacity timing on 'check' (1 draw node -> 2 WAAPI animations: 550ms + 100ms)
                page.locator("#btn-check").focus()
                check_durations = page.evaluate(
                    "() => [...document.querySelectorAll('#btn-check svg [data-pulso-motion]')]"
                    ".flatMap(el => el.getAnimations().map(a => a.effect.getTiming().duration))"
                )
                self.assertEqual(sorted(check_durations), [100, 550], f"Unexpected draw track durations: {check_durations}")

                # Verify blur triggers smooth reset and spin resets immediately without lingering animations
                page.locator("#btn-refresh").focus()
                page.evaluate("() => document.activeElement.blur()")
                spin_after_blur = page.evaluate(
                    "() => [...document.querySelectorAll('#btn-refresh svg [data-pulso-motion]')]"
                    ".reduce((acc, el) => acc + el.getAnimations().length, 0)"
                )
                self.assertEqual(spin_after_blur, 0, "Spin icon must reset cleanly with 0ms transition on blur")

                # Verify touch pointerdown triggers motion
                page.evaluate(
                    "() => document.querySelector('#btn-roadmap').dispatchEvent(new PointerEvent('pointerdown', {bubbles:true, pointerType:'touch'}))"
                )
                touch_anims = page.evaluate(
                    "() => [...document.querySelectorAll('#btn-roadmap svg [data-pulso-motion]')]"
                    ".reduce((acc, el) => acc + el.getAnimations().length, 0)"
                )
                self.assertGreater(touch_anims, 0, "Touch pointerdown must trigger finite icon motion")

                # Verify live reduced-motion event immediately cancels running animations
                page.evaluate("() => { document.documentElement.dataset.reducedMotion='true'; window.dispatchEvent(new Event('rar:motion-change')); }")
                after_toggle = page.evaluate(
                    "() => [...document.querySelectorAll('svg [data-pulso-motion]')]"
                    ".reduce((acc, el) => acc + el.getAnimations().length, 0)"
                )
                self.assertEqual(after_toggle, 0, "Live reduced-motion toggle must cancel running animations immediately")

                self.assertEqual(errors, [])
                self.assertFalse(any(u.startswith(("http:", "https:")) for u in requests))
                page.close()

                # 2. System prefers-reduced-motion: reduce -> zero animations triggered across all 20 icons
                page_red = browser.new_page(viewport={"width": 1000, "height": 700}, reduced_motion="reduce")
                page_red.set_content(page_html)
                page_red.locator("#btn-roadmap").focus()
                page_red.evaluate(
                    "() => document.querySelector('#btn-check').dispatchEvent(new PointerEvent('pointerdown', {bubbles:true, pointerType:'touch'}))"
                )
                red_count = page_red.evaluate(
                    "() => [...document.querySelectorAll('svg [data-pulso-motion]')]"
                    ".reduce((acc, el) => acc + el.getAnimations().length, 0)"
                )
                self.assertEqual(red_count, 0, "Reduced motion must suppress all icon animations")
                page_red.close()
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()

