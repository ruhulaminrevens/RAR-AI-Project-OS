"""Optional deterministic screenshot hash comparison on self-contained synthetic HTML."""
import hashlib
import json
from .quality import read
from ..core.paths import Stop
from .context import DENY_TEXT, DENY_PATH
from ..core.paths import linked
from pathlib import Path

PROFILES = (("desktop-light",1440,900,"light","no-preference"),
            ("desktop-dark",1440,900,"dark","no-preference"),
            ("mobile-light",390,844,"light","reduce"),
            ("mobile-dark",390,844,"dark","reduce"))


def capture(root, fixture, screenshots=None):
    raw = read(root, fixture)
    if raw is None or not fixture.endswith(".html") or DENY_PATH.search(fixture) or DENY_TEXT.search(raw.decode("utf-8")):
        raise Stop("Trusted self-contained synthetic HTML only")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"status": "NOT_RUN", "reason": "Optional Playwright unavailable"}
    dest = None
    if screenshots is not None:
        dest = Path(screenshots).expanduser().absolute()
        if any(linked(x) for x in (dest, *dest.parents)) or dest.exists() or not dest.parent.is_dir():
            raise Stop("Screenshot directory must be new with existing real parent")
        dest.mkdir()
    rows = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                for name,w,h,theme,motion in PROFILES:
                    ctx = browser.new_context(viewport={"width":w,"height":h}, color_scheme=theme,
                                              reduced_motion=motion, service_workers="block")
                    try:
                        page = ctx.new_page()
                        errors, blocked = [], []
                        page.on("pageerror", lambda _: errors.append(1))
                        page.on("console", lambda msg: errors.append(1) if msg.type == "error" else None)
                        def route(r):
                            blocked.append(1)
                            r.abort()
                        ctx.route("**/*", route)
                        def websocket(ws):
                            blocked.append(1)
                            ws.close()
                        ctx.route_web_socket("**/*", websocket)
                        page.set_content(raw.decode("utf-8"), wait_until="load", timeout=10000)
                        # Fixture contract: one accessible button and live status.
                        button = page.get_by_role("button", name="Start", exact=True)
                        page.keyboard.press("Tab")
                        focused = button.evaluate("(el) => el === document.activeElement")
                        page.keyboard.press("Enter")
                        ready = page.get_by_role("status").inner_text(timeout=3000) == "Ready"
                        overflow = page.evaluate("document.documentElement.scrollWidth") > w
                        png = page.screenshot(animations="disabled", timeout=10000)
                        if dest is not None:
                            with (dest / (name + ".png")).open("xb") as stream:
                                stream.write(png)
                        rows.append({"profile":name, "sha256":hashlib.sha256(png).hexdigest(),
                                     "keyboard":bool(focused and ready), "overflow":overflow,
                                     "errors":len(errors), "blocked":len(blocked)})
                    finally:
                        ctx.close()
                version = browser.version
            finally:
                browser.close()
    except Exception:
        return {"status":"NOT_RUN", "reason":"Browser or fixture contract unavailable; inspect locally"}
    import platform
    return {"schema":1, "status":"BASELINE_ONLY" if all(x["keyboard"] and not x["overflow"] and not x["errors"] and not x["blocked"] for x in rows) else "FAIL",
            "browser":version, "platform":platform.platform(), "profiles":rows,
            "scope":"Synthetic fixture keyboard, status, overflow, exact screenshot hashes; not WCAG certification"}


def compare(before, after):
    if not isinstance(before, dict) or before.get("status") != "BASELINE_ONLY":
        raise Stop("Approved successful baseline report required")
    if after.get("status") != "BASELINE_ONLY":
        return {"status":after.get("status","NOT_RUN"), "reason":"Current capture did not pass fixture checks"}
    if any(before.get(k) != after.get(k) for k in ("schema","browser","platform")):
        return {"status":"NOT_RUN","reason":"Browser/platform mismatch"}
    names = [x[0] for x in PROFILES]
    a,b = before.get("profiles"),after.get("profiles")
    if not isinstance(a,list) or [x.get("profile") for x in a] != names or [x.get("profile") for x in b] != names:
        raise Stop("Baseline profile mismatch")
    changed = [x["profile"] for x,y in zip(a,b) if x.get("sha256") != y.get("sha256")]
    return {"status":"FAIL" if changed else "PASS","changed_profiles":changed,
            "note":"Exact hash comparison; no automatic baseline approval or pixel tolerance."}
