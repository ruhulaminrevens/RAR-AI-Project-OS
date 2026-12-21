"""Unified Engineering Command Center integration, XSS, contrast, accessibility, and Chromium interaction tests."""
from datetime import datetime, timezone
import os
import re
import time
import unittest

from rar import FRAMEWORK
from rar_os.services import command_center, observability, progress, system_design
from tests.test_roadmap_core import sample_roadmap, NOW, HEAD


def rich_fixtures():
    rm = sample_roadmap()
    rm["nodes"][0]["title"] = 'Schema <img src=x onerror="alert(1)"> Core'
    tasks = {
        "T101": {"id": "T101", "state": "DONE"},
        "T102": {"id": "T102", "state": "ACTIVE"},
        "T103": {"id": "T103", "state": "BLOCKED"},
    }
    evidence = [
        {"check_id": "validation", "repository": "example/demo-app", "head": HEAD, "observed_utc": "2026-12-06T11:30:00Z", "status": "PASS"},
        {"check_id": "security", "repository": "example/demo-app", "head": HEAD, "observed_utc": "2026-12-06T11:35:00Z", "status": "PASS"},
    ]
    rm_proj = progress.project_progress(None, rm, observed_head=HEAD, evidence_records=evidence, task_records=tasks, now=NOW)
    snap = {
        "observed_utc": "2026-12-06T12:00:00Z",
        "head": HEAD,
        "max_age_seconds": 3600,
        "checks": [
            observability.row("git", "PASS", "Clean worktree"),
            observability.row("validation", "FAIL", "Pending browser verification"),
            observability.row("local_stage", "NOT_CONFIGURED", "No stage"),
        ],
        "note": "Point-in-time local snapshot",
    }
    gh = {
        "status": "PARTIAL",
        "repository": "example/demo-app",
        "remote_head": HEAD,
        "head_matches": True,
        "checks_status": "RESTRICTED",
        "issues": [{"number": 19, "title": "PC Action Queue <script>x</script>", "state": "open"}],
        "pull_requests": [{"number": 20, "title": "Design Command Center", "head_ref": "ai/design", "base_ref": "main", "draft": True}],
        "limitations": ["Read-only mode; statusCheckRollup restricted."],
    }
    portfolio = {
        "project_count": 2,
        "available_count": 1,
        "projects": [
            {
                "name": "Demo App",
                "root": "/tmp/demo",
                "status": "OK",
                "risk_tier": "high",
                "git": {"branch": "ai/demo", "head": HEAD},
                "roadmap": {"weights": rm_proj["weights"]},
                "observability_summary": {"pass": 3, "fail": 0, "stale": 0},
                "security": {"status": "PASS"},
            },
            {
                "name": "Offline App",
                "root": "/tmp/missing",
                "status": "UNAVAILABLE",
                "risk_tier": "standard",
                "git": {},
                "roadmap": {},
                "observability_summary": {},
                "security": {"status": "UNAVAILABLE"},
            },
        ],
        "note": "Per-project isolated local snapshot.",
    }
    sec = {
        "status": "REVIEW",
        "findings": [{"path": "rar.py", "line": 420, "rule": "B105", "severity": "LOW"}],
    }
    gov = {
        "status": "BLOCKED",
        "release_authorized": False,
        "gates": [
            {"gate": "clean_exact_head", "status": "PASS", "detail": "Clean exact HEAD"},
            {"gate": "independent_review_and_owner_signoff", "status": "BLOCKED", "detail": "Owner sign-off required"},
        ],
        "note": "Release held pending independent review.",
    }
    handover = {
        "active_task_id": "T102",
        "active_task_state": "ACTIVE",
        "active_task_owner": "engineer-b",
        "active_task_branch": "ai/demo",
        "active_task_goal": "Complete DAG engine and verify evidence",
        "checkpoint_count": 3,
        "latest_checkpoint_summary": "DAG engine tested",
        "latest_checkpoint_next": "Run Playwright acceptance",
        "supported_ai_targets": ["ChatGPT", "Claude", "Gemini", "DeepSeek", "Codex"],
    }
    return snap, rm_proj, gh, portfolio, sec, gov, handover


class UnifiedCommandCenterTests(unittest.TestCase):
    def test_unified_render_sections_xss_escaping_and_byte_budget(self):
        snap, rm_proj, gh, portfolio, sec, gov, handover = rich_fixtures()
        t0 = time.perf_counter()
        doc = command_center.render(
            snap,
            roadmap_projection=rm_proj,
            github_evidence=gh,
            portfolio=portfolio,
            security_report=sec,
            release_governance=gov,
            handover=handover,
            system_design_report=system_design.review(
                FRAMEWORK.read_text(encoding="utf-8"),
                dict(head=HEAD, dirty=False, traits=["api", "db"], files_scanned=2, truncated=False)),
        )
        elapsed = time.perf_counter() - t0
        self.assertLess(elapsed, 1.0, "HTML render should complete well under 1 second")
        self.assertLess(len(doc.encode("utf-8")), 250 * 1024, "Unified HTML export should remain lightweight (<250 KB)")
        # All unified sections present
        for sec_id in ("overview", "roadmap", "tasks", "portfolio", "github", "checks", "validation", "reliability", "system-design", "ai-resources", "handover", "limitations"):
            self.assertIn(f'id="{sec_id}"', doc)
        # Strict XSS and offline CSP guarantees
        self.assertNotIn("<img src=x", doc)
        self.assertNotIn("<script>x</script>", doc)
        self.assertNotIn("https://", doc)
        self.assertIn("Content-Security-Policy", doc)
        self.assertIn("pulsoicon-route", doc)
        self.assertIn("b13f966ab491", doc)
        self.assertIn("release_authorized=false", doc)

    def test_motion_polish_is_progressive_and_respects_reduced_motion(self):
        doc = command_center.render(*rich_fixtures()[:1])
        # Reveal hides sections only after JavaScript opts in, and print/reduced motion always show them.
        self.assertIn("html.js-motion section.reveal{opacity:0", doc)
        self.assertIn("@media print{html.js-motion section.reveal{opacity:1", doc)
        self.assertIn(":root[data-reduced-motion=true] section.reveal{opacity:1!important", doc)
        self.assertIn("@media(prefers-reduced-motion:reduce){html.js-motion section.reveal{opacity:1", doc)
        # Wheel glide gives way to native scrolling for zoom, trackpads and inner scrollers.
        self.assertIn("e.ctrlKey||e.metaKey", doc)
        self.assertIn("Number.isInteger(e.deltaY)", doc)
        self.assertIn("ownScroller(e.target)", doc)
        self.assertNotRegex(doc, r"https?://(?!www\.w3\.org)")

    @unittest.skipUnless(os.environ.get("RAR_BROWSER_SMOKE") == "1", "optional Chromium fixture")
    def test_chromium_motion_reveal_glide_and_reduced_motion(self):
        from playwright.sync_api import sync_playwright

        snap, rm_proj, gh, portfolio, sec, gov, handover = rich_fixtures()
        doc = command_center.render(snap, roadmap_projection=rm_proj, github_evidence=gh, portfolio=portfolio,
                                    security_report=sec, release_governance=gov, handover=handover)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 800}, reduced_motion="no-preference")
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.set_content(doc)
                self.assertEqual(page.locator("html.js-motion").count(), 1)
                self.assertEqual(page.locator("#overview.reveal").count(), 0)
                last = page.locator("main section").last
                self.assertEqual(last.evaluate("el=>el.classList.contains('in')"), False)
                last.scroll_into_view_if_needed()
                page.wait_for_function("()=>document.querySelector('main section:last-of-type').classList.contains('in')")
                # One wheel notch glides: not there on the next frame, there within a second.
                page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
                page.mouse.move(700, 400)
                page.mouse.wheel(0, 100)
                page.wait_for_function("()=>Math.abs(window.scrollY-100)<1", timeout=2000)
                # Reduce motion shows every section at once and turns the glide off.
                page.locator("#motion-toggle").click()
                hidden = page.evaluate("()=>[...document.querySelectorAll('section.reveal')].filter(s=>getComputedStyle(s).opacity!=='1').length")
                self.assertEqual(hidden, 0)
                before = page.evaluate("window.scrollY")
                page.mouse.move(700, 400)  # off the sidebar button, back over the page
                page.mouse.wheel(0, 100)
                page.wait_for_function(f"()=>Math.abs(window.scrollY-{before}-100)<1", timeout=2000)
                self.assertEqual(errors, [])

                reduced = browser.new_page(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
                reduced.set_content(doc)
                self.assertEqual(reduced.locator("html.js-motion").count(), 0)
                self.assertEqual(reduced.locator("section.reveal").count(), 0)
                reduced.close()
            finally:
                browser.close()

    @unittest.skipUnless(os.environ.get("RAR_BROWSER_SMOKE") == "1", "optional Chromium fixture")
    def test_chromium_unified_interactions_tabs_filters_motion_and_contrast(self):
        from playwright.sync_api import sync_playwright

        snap, rm_proj, gh, portfolio, sec, gov, handover = rich_fixtures()
        doc = command_center.render(
            snap,
            roadmap_projection=rm_proj,
            github_evidence=gh,
            portfolio=portfolio,
            security_report=sec,
            release_governance=gov,
            handover=handover,
            system_design_report=system_design.review(
                FRAMEWORK.read_text(encoding="utf-8"),
                dict(head=HEAD, dirty=False, traits=["api", "db"], files_scanned=2, truncated=False)),
        )

        def luminance(rgb):
            channels = [int(v) / 255 for v in re.findall(r"\d+", rgb)[:3]]
            linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
            return sum(v * w for v, w in zip(linear, (0.2126, 0.7152, 0.0722)))

        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 800}, color_scheme="light", reduced_motion="no-preference")
                errors, requests = [], []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                page.on("request", lambda r: requests.append(r.url))
                page.set_content(doc)

                # Zero XSS imgs, zero network requests, sticky sidebar, no horizontal overflow
                self.assertEqual(page.locator("img").count(), 0)
                self.assertEqual(page.locator("#sidebar").evaluate("el=>getComputedStyle(el).position"), "sticky")
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 1280)
                self.assertFalse(any(u.startswith(("http:", "https:")) for u in requests))

                # Roadmap interactive status filter & search
                self.assertEqual(page.locator(".node-card:not([hidden])").count(), 3)
                page.locator('button[data-rm-filter="BLOCKED"]').click()
                self.assertEqual(page.locator(".node-card:not([hidden])").count(), 1)
                page.locator('button[data-rm-filter="ALL"]').click()
                page.locator("#rm-search").fill("DAG")
                self.assertEqual(page.locator(".node-card:not([hidden])").count(), 1)
                page.locator("#rm-search").fill("unmatched sentinel")
                self.assertTrue(page.locator("#rm-empty").is_visible())
                self.assertIn("0 of 3", page.locator("#rm-count").inner_text())
                page.locator("#rm-clear").click()
                self.assertTrue(page.locator("#rm-empty").is_hidden())
                self.assertEqual(page.locator(".node-card:not([hidden])").count(), 3)

                # Milestones / Kanban / Timeline / Blockers tabs
                page.locator('button[data-tab-target="tab-kanban"]').click()
                self.assertFalse(page.locator("#tab-kanban").is_hidden())
                self.assertTrue(page.locator("#tab-milestones").is_hidden())
                page.locator('button[data-tab-target="tab-blockers"]').click()
                self.assertFalse(page.locator("#tab-blockers").is_hidden())

                page.locator("#tab-button-blockers").focus()
                page.keyboard.press("Home")
                self.assertEqual(page.locator("#tab-button-milestones").get_attribute("aria-selected"), "true")
                page.keyboard.press("ArrowRight")
                self.assertEqual(page.locator("#tab-button-kanban").get_attribute("tabindex"), "0")
                self.assertTrue(page.locator("#tab-kanban").is_visible())

                # PulsoIcon WAAPI animations fire on focus in normal motion, suppressed after Reduce motion toggle
                page.locator('nav a[href="#roadmap"]').focus()
                anim_count = page.evaluate(
                    "() => [...document.querySelectorAll('nav a[href=\"#roadmap\"] svg [data-pulso-motion]')]"
                    ".reduce((acc, el) => acc + el.getAnimations().length, 0)"
                )
                self.assertGreater(anim_count, 0)
                page.locator("#motion-toggle").click()
                self.assertEqual(page.locator("html").get_attribute("data-reduced-motion"), "true")

                # WCAG AA contrast (>= 4.5:1) across both themes on PASS, FAIL, BLOCKED badges
                for _ in range(2):
                    for cls in ("PASS", "FAIL", "BLOCKED"):
                        loc = page.locator(f".status.{cls}").first
                        fg, bg = loc.evaluate('el=>[getComputedStyle(el).color,getComputedStyle(el.closest("section")).backgroundColor]')
                        a, b = sorted((luminance(fg), luminance(bg)))
                        self.assertGreaterEqual((b + 0.05) / (a + 0.05), 4.5, (cls, page.locator("html").get_attribute("data-theme")))
                    page.get_by_role("button", name="Toggle theme").click()

                self.assertEqual(errors, [])

                # Milestone progress meters expose accessible progressbar semantics
                ms_meter = page.locator("#tasks .meter").first
                self.assertEqual(ms_meter.get_attribute("role"), "progressbar")
                self.assertTrue(ms_meter.get_attribute("aria-label"))
                self.assertIsNotNone(ms_meter.get_attribute("aria-valuenow"))

                # AI Resource section header includes PulsoIcon, .sec-title, and .status badge
                self.assertGreater(page.locator("#ai-resources .sec-head .sec-title svg").count(), 0)
                self.assertEqual(page.locator("#ai-resources .sec-head .status").count(), 1)

                # Zero-node roadmap does not display misleading filter-empty banner
                empty_rm = dict(rm_proj, nodes=[], views=dict(rm_proj["views"], timeline=[]))
                empty_doc = command_center.render(snap, roadmap_projection=empty_rm)
                empty_page = browser.new_page(viewport={"width": 1280, "height": 800})
                empty_page.set_content(empty_doc)
                self.assertTrue(empty_page.locator("#rm-empty").is_hidden())
                empty_page.close()

                # Mobile viewport check (390px)
                mobile = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark", reduced_motion="reduce")
                mobile.set_content(doc)
                menu = mobile.get_by_role("button", name="Navigation")
                menu.click()
                self.assertEqual(menu.get_attribute("aria-expanded"), "true")
                mobile.keyboard.press("Escape")
                self.assertEqual(menu.get_attribute("aria-expanded"), "false")
                menu.click()
                mobile.locator('nav a[href="#system-design"]').click()
                mobile.wait_for_selector('nav a[href="#system-design"][aria-current="location"]', state="attached")
                self.assertEqual(menu.get_attribute("aria-expanded"), "false")
                mobile.locator("#system-design summary").last.focus()
                mobile.keyboard.press("Enter")
                self.assertEqual(mobile.locator("#system-design article:visible").count(), 25)
                self.assertLessEqual(mobile.evaluate("document.documentElement.scrollWidth"), 390)
                mobile.close()
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
