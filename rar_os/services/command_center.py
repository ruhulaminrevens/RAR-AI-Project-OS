"""Offline, escaped point-in-time evidence dashboard; no external assets."""
import html
from . import artifacts

CSS="""
:root{color-scheme:light dark;--bg:#f5f7fb;--panel:#fff;--ink:#182339;--muted:#54647b;--line:#d7e0eb;--accent:#2458a6}
@media(prefers-color-scheme:dark){:root{--bg:#101722;--panel:#192434;--ink:#e8eef8;--muted:#b7c5d9;--line:#344359;--accent:#9cc5ff}}
:root[data-theme=light]{color-scheme:light;--bg:#f5f7fb;--panel:#fff;--ink:#182339;--muted:#54647b;--line:#d7e0eb;--accent:#2458a6}
:root[data-theme=dark]{color-scheme:dark;--bg:#101722;--panel:#192434;--ink:#e8eef8;--muted:#b7c5d9;--line:#344359;--accent:#9cc5ff}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:24px}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
.layout{display:grid;grid-template-columns:230px minmax(0,1fr);max-width:1500px;margin:auto;gap:24px;padding:24px}
aside{position:sticky;top:24px;align-self:start;max-height:calc(100dvh - 48px);overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px}
nav a{display:block;padding:10px 12px;margin:4px 0;border-radius:8px;color:var(--ink);text-decoration:none;border-left:3px solid transparent}
nav a[aria-current=location]{background:var(--bg);border-left-color:var(--accent);color:var(--accent);font-weight:700}
nav .sub{padding-left:24px;font-size:.92rem}nav a.parent-active{border-left-color:var(--accent);font-weight:600}
main{min-width:0}section{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:24px;margin-bottom:20px;min-height:180px}
h1,h2,h3{line-height:1.2;margin:0 0 14px}h1{font-size:clamp(1.6rem,3vw,2.4rem)}h2{font-size:1.3rem}p{margin:.5rem 0 1rem}.muted{color:var(--muted)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:12px}.stat{border:1px solid var(--line);border-radius:12px;padding:14px}.stat b{display:block;font-size:1.8rem}
.check{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:5px 12px;padding:14px 0;border-bottom:1px solid var(--line)}.check p{grid-column:1/-1;margin:0;overflow-wrap:anywhere}
.status{font-size:.78rem;font-weight:700;border:1px solid var(--line);border-radius:999px;padding:4px 9px;align-self:start}.PASS{color:#087a49}.FAIL{color:#c33535}.STALE,.REVIEW,.UNAVAILABLE{color:var(--accent)}
@media(prefers-color-scheme:dark){.PASS{color:#77e6ad}.FAIL{color:#ff9b9b}}:root[data-theme=dark] .PASS{color:#77e6ad}:root[data-theme=dark] .FAIL{color:#ff9b9b}:root[data-theme=light] .PASS{color:#087a49}:root[data-theme=light] .FAIL{color:#c33535}
button{font:inherit;color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:8px 12px;cursor:pointer}
a:focus-visible,button:focus-visible{outline:3px solid var(--accent);outline-offset:3px}.mobile{display:none}.skip{position:absolute;left:-10000px}.skip:focus{left:10px;top:10px;z-index:10;background:var(--panel);padding:12px}code{overflow-wrap:anywhere}
@media(max-width:760px){html{scroll-padding-top:72px}.layout{display:block;padding:12px}.mobile{display:flex;position:sticky;top:0;z-index:5;background:var(--bg);padding:8px 0;gap:10px;align-items:center}
aside{display:none;position:fixed;top:64px;left:12px;right:12px;max-height:calc(100dvh - 76px);z-index:6;box-shadow:0 10px 30px #0003}aside.open{display:block}section{padding:18px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""
JS="""
const menu=document.getElementById('menu'),side=document.getElementById('sidebar');
const links=[...document.querySelectorAll('nav a')],sections=links.map(a=>document.getElementById(a.hash.slice(1)));
function drawer(open){side.classList.toggle('open',open);menu.setAttribute('aria-expanded',String(open));}
menu.addEventListener('click',()=>{const open=!side.classList.contains('open');drawer(open);if(open)links[0].focus();});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&side.classList.contains('open')){drawer(false);menu.focus();}});
links.forEach(a=>a.addEventListener('click',()=>{if(side.classList.contains('open')){drawer(false);const dest=document.getElementById(a.hash.slice(1));dest.focus({preventScroll:true});}}));
function spy(){let active=0;for(let i=0;i<sections.length;i++){if(sections[i].getBoundingClientRect().top<=130)active=i;}
if(window.scrollY+window.innerHeight>=document.documentElement.scrollHeight-4)active=sections.length-1;
links.forEach((a,i)=>{if(i===active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');a.classList.toggle('parent-active',a.hash==='#checks'&&links[active].classList.contains('sub'));});}
let scheduled=false;function schedule(){if(!scheduled){scheduled=true;requestAnimationFrame(()=>{spy();scheduled=false;});}}
window.addEventListener('scroll',schedule,{passive:true});window.addEventListener('resize',schedule);spy();
document.getElementById('theme').addEventListener('click',()=>{const dark=document.documentElement.dataset.theme?document.documentElement.dataset.theme==='dark':matchMedia('(prefers-color-scheme:dark)').matches;document.documentElement.dataset.theme=dark?'light':'dark';});
"""


def render(snapshot):
    def esc(v):
        return html.escape(str(v),quote=True)
    checks=snapshot["checks"]
    counts={s:sum(x["status"]==s for x in checks) for s in ("PASS","FAIL","STALE","REVIEW","UNAVAILABLE","NOT_RUN","NOT_CONFIGURED")}
    cards="".join(f'<div class="stat"><span>{esc(s.replace("_"," "))}</span><b>{n}</b></div>' for s,n in counts.items())
    def rows(items):
        return "".join(f'<div class="check"><strong>{esc(x["name"].replace("_"," ").title())}</strong><span class="status {esc(x["status"])}">{esc(x["status"])}</span><p class="muted">{esc(x["detail"])}</p></div>' for x in items)
    links=[("overview","Overview"),("checks","Health checks"),("validation","Validation evidence"),("reliability","Reliability"),("limitations","Limitations")]
    nav="".join(f'<a href="#{id}" class="{ "sub" if id=="validation" else ""}">{label}</a>' for id,label in links)
    val=[x for x in checks if x["name"]=="validation"]
    ops=[x for x in checks if x["name"] in ("local_stage","loopback_tcp","remote_monitoring","production_backup","financial_sync")]
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; connect-src 'none'">
<title>RAR OS · Engineering Command Center</title><style>{CSS}</style></head><body>
<a class="skip" href="#main">Skip to content</a><div class="layout"><div class="mobile"><button id="menu" aria-controls="sidebar" aria-expanded="false">Navigation</button><strong>RAR OS</strong></div>
<aside id="sidebar"><h2>RAR OS</h2><p class="muted">Engineering Command Center</p><nav aria-label="Report navigation">{nav}</nav><button id="theme" type="button">Toggle theme</button></aside>
<main id="main" tabindex="-1"><section id="overview" tabindex="-1"><h1>Engineering Command Center</h1><p class="muted">Observed {esc(snapshot["observed_utc"])} · Point-in-time local snapshot</p><p>Commit <code>{esc(snapshot["head"] or "UNAVAILABLE")}</code></p><div class="stats">{cards}</div><p>Counts reflect only the probes in this report; no production readiness score.</p></section>
<section id="checks" tabindex="-1"><h2>Health checks</h2>{rows(checks)}</section><section id="validation" tabindex="-1"><h2>Validation evidence</h2>{rows(val)}<p>Maximum evidence age: {esc(snapshot["max_age_seconds"])} seconds. Local evidence is not signed attestation.</p></section>
<section id="reliability" tabindex="-1"><h2>Reliability</h2>{rows(ops)}<p>Financial ambiguity: stop retry, reconcile, obtain authorized correction.</p></section>
<section id="limitations" tabindex="-1"><h2>Limitations & next actions</h2><p>{esc(snapshot["note"])}</p><p>No background monitoring, external telemetry or deployment. Review unavailable, stale and failed checks before further work. Refresh by running the command again.</p></section></main></div><script>{JS}</script></body></html>"""


def export(root,kit,snapshot,out,apply,expected,writer,*,options):
    dest=artifacts.external_path(out,root,kit)
    if dest.exists() or dest.suffix.lower()!=".html":
        from ..core.paths import Stop
        raise Stop("Use a new local .html output")
    # Snapshot timestamps are observations, not stable preview identity. Bind
    # output and source head; collect fresh snapshot at explicitly approved apply.
    body={"status":"PREVIEW","output":str(dest),"head":snapshot["head"],
          "source_root":str(root.resolve()),"source_identity":snapshot["source_identity"],
          "probe_options":options,"operation":"fresh-local-command-center","scope":"sanitized probe snapshot"}
    body["plan_digest"]=artifacts.fingerprint(body)
    if apply:
        if not snapshot["head"] or expected!=body["plan_digest"]:
            from ..core.paths import Stop
            raise Stop("Exact output/source preview digest required")
        writer(dest,render(snapshot).encode("utf-8"),create=True)
        body["status"]="CREATED"
    return body
