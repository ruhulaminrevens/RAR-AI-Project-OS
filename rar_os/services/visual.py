"""Optional deterministic screenshot hash comparison on self-contained synthetic HTML."""
import hashlib
import base64
import math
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
                        # Keyboard/focus was checked above. Capture a stable
                        # post-interaction state, not transient native focus animation.
                        page.evaluate("""async () => {
                            document.activeElement?.blur();
                            await Promise.race([document.fonts.ready, new Promise(r=>setTimeout(r,2000))]);
                            await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                        }""")
                        png = page.screenshot(animations="disabled", caret="hide", timeout=10000)
                        sample = page.evaluate("""async (data) => {
                            const im = new Image();
                            im.src = 'data:image/png;base64,' + data;
                            await im.decode();
                            const cv = document.createElement('canvas');
                            cv.width = 64; cv.height = 64;
                            const c = cv.getContext('2d');
                            c.drawImage(im,0,0,64,64);
                            const rgba=c.getImageData(0,0,64,64).data;
                            const rgb=new Uint8Array(64*64*3);
                            for(let i=0,j=0;i<rgba.length;i+=4) {
                                rgb[j++]=rgba[i]; rgb[j++]=rgba[i+1]; rgb[j++]=rgba[i+2];
                            }
                            return btoa(String.fromCharCode(...rgb));
                        }""", base64.b64encode(png).decode("ascii"))
                        if dest is not None:
                            with (dest / (name + ".png")).open("xb") as stream:
                                stream.write(png)
                        rows.append({"profile":name, "sha256":hashlib.sha256(png).hexdigest(),
                                     "sample_rgb64":sample,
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
    return {"schema":2, "status":"BASELINE_ONLY" if all(x["keyboard"] and not x["overflow"] and not x["errors"] and not x["blocked"] for x in rows) else "FAIL",
            "browser":version, "platform":platform.platform(), "profiles":rows,
            "scope":"Synthetic fixture keyboard, status, overflow, exact screenshot hashes; not WCAG certification"}


def compare(before, after, tolerance=0.0):
    if not isinstance(before, dict) or before.get("status") != "BASELINE_ONLY":
        raise Stop("Approved successful baseline report required")
    if not math.isfinite(tolerance) or not 0 <= tolerance <= 5:
        raise Stop("Visual tolerance must be 0..5 percent")
    if after.get("status") != "BASELINE_ONLY":
        return {"status":after.get("status","NOT_RUN"), "reason":"Current capture did not pass fixture checks"}
    if any(before.get(k) != after.get(k) for k in ("schema","browser","platform")):
        return {"status":"NOT_RUN","reason":"Browser/platform/schema mismatch"}
    names = [x[0] for x in PROFILES]
    a,b = before.get("profiles"),after.get("profiles")
    if (not isinstance(a,list) or not isinstance(b,list) or
        not all(isinstance(x,dict) for x in a+b) or
        [x.get("profile") for x in a] != names or [x.get("profile") for x in b] != names):
        raise Stop("Baseline profile mismatch")
    changed, regressions, deltas = [], [], {}
    for x,y in zip(a,b):
        name=x["profile"]
        if x.get("sha256") == y.get("sha256"):
            deltas[name]=0.0
            continue
        changed.append(name)
        if not tolerance:
            regressions.append(name)
            continue
        try:
            left=base64.b64decode(x["sample_rgb64"],validate=True)
            right=base64.b64decode(y["sample_rgb64"],validate=True)
            if len(left)!=64*64*3 or len(right)!=len(left):
                raise ValueError()
        except (KeyError, ValueError, TypeError):
            raise Stop("Invalid visual sample") from None
        diff=100*sum(abs(u-v) for u,v in zip(left,right))/(255*len(left))
        deltas[name]=round(diff,6)
        if diff>tolerance:
            regressions.append(name)
    return {"status":"FAIL" if regressions else "PASS","changed_profiles":changed,
            "regression_profiles":regressions,"mean_rgb_delta_percent":deltas,
            "tolerance_percent":tolerance,
            "note":"Exact PNG hashes by default; optional coarse 64x64 RGB mean delta is not pixel-perfect or accessibility review. No automatic baseline approval."}
