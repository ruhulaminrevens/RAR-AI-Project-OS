"""Unified offline, CSP-safe Engineering Command Center with interactive Roadmap, Portfolio, GitHub, Security, Governance, Handover, and RME-04A PulsoIcon motion."""
import html
from . import artifacts, icons, ai_resource_ui

CSS = """
:root{color-scheme:light dark;--bg:#f4f6fb;--surface:#ffffff;--surface-2:#eef2f8;--ink:#111c2d;--muted:#4a5a71;--line:#d4deec;--accent:#1d4ed8;--accent-soft:#e8effd;--pass:#087a49;--fail:#b82525;--warn:#9a5b00;--info:#1d4ed8;--shadow:0 4px 18px rgba(17,28,45,.06)}
@media(prefers-color-scheme:dark){:root{--bg:#0d1420;--surface:#151f2e;--surface-2:#1d2a3d;--ink:#ebf1fa;--muted:#a9bad0;--line:#2d3d54;--accent:#8ab8ff;--accent-soft:#1b2c47;--pass:#77e6ad;--fail:#ff9b9b;--warn:#ffd27d;--info:#8ab8ff;--shadow:0 6px 24px rgba(0,0,0,.28)}}
:root[data-theme=light]{color-scheme:light;--bg:#f4f6fb;--surface:#ffffff;--surface-2:#eef2f8;--ink:#111c2d;--muted:#4a5a71;--line:#d4deec;--accent:#1d4ed8;--accent-soft:#e8effd;--pass:#087a49;--fail:#b82525;--warn:#9a5b00;--info:#1d4ed8;--shadow:0 4px 18px rgba(17,28,45,.06)}
:root[data-theme=dark]{color-scheme:dark;--bg:#0d1420;--surface:#151f2e;--surface-2:#1d2a3d;--ink:#ebf1fa;--muted:#a9bad0;--line:#2d3d54;--accent:#8ab8ff;--accent-soft:#1b2c47;--pass:#77e6ad;--fail:#ff9b9b;--warn:#ffd27d;--info:#8ab8ff;--shadow:0 6px 24px rgba(0,0,0,.28)}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:24px}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;font-variant-numeric:tabular-nums}
.layout{display:grid;grid-template-columns:256px minmax(0,1fr);max-width:1520px;margin:0 auto;gap:22px;padding:22px}
aside{position:sticky;top:22px;align-self:start;max-height:calc(100dvh - 44px);overflow:auto;background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:18px;box-shadow:var(--shadow)}
.brand{display:flex;align-items:center;gap:10px;margin-bottom:6px}.brand h2{margin:0;font-size:1.1rem}
nav a{display:flex;align-items:center;gap:9px;padding:9px 11px;margin:3px 0;border-radius:10px;color:var(--ink);text-decoration:none;border-left:3px solid transparent;font-size:.93rem}
nav a:hover{background:var(--surface-2)}
nav a[aria-current=location]{background:var(--accent-soft);border-left-color:var(--accent);color:var(--accent);font-weight:700}
nav .sub{padding-left:26px;font-size:.88rem}nav a.parent-active{border-left-color:var(--accent);font-weight:600}
.side-controls{display:grid;gap:8px;margin-top:14px;padding-top:12px;border-top:1px solid var(--line)}
main{min-width:0}
section{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:22px;margin-bottom:20px;box-shadow:var(--shadow);min-height:140px}
.sec-head{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.sec-title{display:flex;align-items:center;gap:10px}.sec-title h1,.sec-title h2{margin:0;line-height:1.2}
h1{font-size:clamp(1.45rem,2.6vw,2.15rem)}h2{font-size:1.25rem}h3{font-size:1.02rem;margin:0 0 8px}p{margin:.45rem 0 .9rem}.muted{color:var(--muted)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,165px),1fr));gap:10px;margin:12px 0}.stat{background:var(--surface-2);border:1px solid var(--line);border-radius:12px;padding:12px}.stat span{font-size:.78rem;color:var(--muted);text-transform:uppercase;letter-spacing:.03em}.stat b{display:block;font-size:1.55rem;margin-top:2px}
.meter{height:10px;background:var(--surface-2);border:1px solid var(--line);border-radius:999px;overflow:hidden;margin:8px 0}.meter>span{display:block;height:100%;background:var(--accent);border-radius:999px}
.toolbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0}.toolbar input[type=search]{flex:1 1 200px;min-width:160px;padding:8px 11px;border-radius:9px;border:1px solid var(--line);background:var(--bg);color:var(--ink);font:inherit}
.chip,.tab-btn,button{display:inline-flex;align-items:center;gap:7px;font:inherit;font-size:.88rem;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:9px;padding:7px 11px;cursor:pointer}
.chip[aria-pressed=true],.tab-btn[aria-selected=true]{background:var(--accent-soft);border-color:var(--accent);color:var(--accent);font-weight:700}
.dag-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-top:12px}
.stage-col{background:var(--surface-2);border:1px solid var(--line);border-radius:12px;padding:12px}
.node-card{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:11px;margin-top:9px}
.node-card summary{cursor:pointer;list-style:none;display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.node-card summary::-webkit-details-marker{display:none}
.node-meta{font-size:.82rem;color:var(--muted);margin-top:6px;display:grid;gap:4px}
.kanban{display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:10px;margin-top:10px}
.k-col{background:var(--surface-2);border:1px solid var(--line);border-radius:12px;padding:10px}.k-item{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:8px;margin-top:7px;font-size:.86rem}
#system-design summary{cursor:pointer;padding:9px 0;color:var(--accent)}
#system-design .cards{grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));margin:0 0 12px}
#system-design .card p:last-child{margin-bottom:0}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin-top:10px}
.card{background:var(--surface-2);border:1px solid var(--line);border-radius:12px;padding:14px}
.check{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:5px 12px;padding:12px 0;border-bottom:1px solid var(--line)}.check:last-child{border-bottom:0}.check p{grid-column:1/-1;margin:0;overflow-wrap:anywhere}
.status{font-size:.76rem;font-weight:700;border:1px solid var(--line);border-radius:999px;padding:3px 9px;align-self:start;white-space:nowrap}
.PASS,.VERIFIED_DONE,.OK,.ELIGIBLE{color:var(--pass)}.FAIL,.BLOCKED,.HOLD{color:var(--fail)}.STALE,.REVIEW,.REVIEW_RECOMMENDATION,.UNAVAILABLE,.ACTIVE,.PARTIAL,.DEGRADED,.RESTRICTED,.INCOMPLETE{color:var(--info)}.NOT_RUN,.NOT_CONFIGURED,.NOT_STARTED,.OFFLINE_FALLBACK,.NOT_APPLICABLE,.UNKNOWN{color:var(--muted)}
.PASS,.ELIGIBLE{color:#087a49}.FAIL,.BLOCKED,.HOLD{color:#b82525}
@media(prefers-color-scheme:dark){.PASS,.VERIFIED_DONE,.OK,.ELIGIBLE{color:#77e6ad}.FAIL,.BLOCKED,.HOLD{color:#ff9b9b}}
:root[data-theme=dark] .PASS,:root[data-theme=dark] .VERIFIED_DONE,:root[data-theme=dark] .OK,:root[data-theme=dark] .ELIGIBLE{color:#77e6ad}
:root[data-theme=dark] .FAIL,:root[data-theme=dark] .BLOCKED,:root[data-theme=dark] .HOLD{color:#ff9b9b}
:root[data-theme=light] .PASS,:root[data-theme=light] .VERIFIED_DONE,:root[data-theme=light] .OK,:root[data-theme=light] .ELIGIBLE{color:#087a49}
:root[data-theme=light] .FAIL,:root[data-theme=light] .BLOCKED,:root[data-theme=light] .HOLD{color:#b82525}
.pill-row{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.pill{font-size:.78rem;padding:3px 8px;border-radius:999px;border:1px solid var(--line);background:var(--surface)}
.tab-panel[hidden]{display:none}.node-card[hidden]{display:none}
.banner{border:1px solid var(--line);border-left:4px solid var(--fail);background:var(--surface-2);border-radius:10px;padding:10px 14px;margin:10px 0;font-size:.9rem}
.demo-banner{border:2px solid var(--accent);background:var(--accent-soft);color:var(--ink);border-radius:12px;padding:12px 16px;margin-bottom:18px;font-size:.92rem;font-weight:600}
.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:.88rem}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line)}th{color:var(--muted);font-weight:600}
a:focus-visible,button:focus-visible,summary:focus-visible,input:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.mobile{display:none}.skip{position:absolute;left:-10000px}.skip:focus{left:10px;top:10px;z-index:10;background:var(--surface);padding:10px 14px;border-radius:8px;border:2px solid var(--accent)}
code{overflow-wrap:anywhere;background:var(--surface-2);padding:1px 5px;border-radius:5px;font-size:.88em}
@media(max-width:860px){html{scroll-padding-top:72px}.layout{display:block;padding:12px}.mobile{display:flex;position:sticky;top:0;z-index:15;background:var(--bg);padding:8px 0;gap:10px;align-items:center;border-bottom:1px solid var(--line);margin-bottom:12px}
aside{display:none;position:fixed;top:62px;left:12px;right:12px;max-height:calc(100dvh - 76px);z-index:20;box-shadow:0 12px 32px rgba(0,0,0,.35)}aside.open{display:block}section{padding:16px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
/* Apple-style motion polish (owner request 2026-12-21): progressive enhancement only. */
html.js-motion section.reveal{opacity:0;transform:translateY(14px)}
html.js-motion section.reveal.in{opacity:1;transform:none;transition:opacity .6s cubic-bezier(.22,1,.36,1),transform .6s cubic-bezier(.22,1,.36,1)}
.card,.stat,.node-card,.k-item,.stage-col{transition:transform .28s cubic-bezier(.22,1,.36,1),box-shadow .28s cubic-bezier(.22,1,.36,1),border-color .2s ease}
@media(hover:hover){.card:hover,.stat:hover,.node-card:hover,.k-item:hover{transform:translateY(-2px);box-shadow:var(--shadow);border-color:var(--accent)}}
nav a{transition:background-color .2s ease,color .2s ease,border-color .2s ease}
.chip,.tab-btn,button{transition:background-color .18s ease,border-color .18s ease,color .18s ease,transform .12s ease}
.chip:active,.tab-btn:active,button:active{transform:scale(.97)}
.tab-panel:not([hidden]){animation:rar-fade-up .32s cubic-bezier(.22,1,.36,1)}
.meter>span{transform-origin:left center;animation:rar-grow .9s cubic-bezier(.22,1,.36,1)}
aside.open{animation:rar-drop .28s cubic-bezier(.22,1,.36,1)}
@keyframes rar-fade-up{from{opacity:0;transform:translateY(6px)}}
@keyframes rar-grow{from{transform:scaleX(0)}}
@keyframes rar-drop{from{opacity:0;transform:translateY(-8px) scale(.98)}}
@media print{html.js-motion section.reveal{opacity:1;transform:none}}
@media(prefers-reduced-motion:reduce){html.js-motion section.reveal{opacity:1;transform:none}*,*::before,*::after{animation:none!important;transition:none!important}}
:root[data-reduced-motion=true] section.reveal{opacity:1!important;transform:none!important}
:root[data-reduced-motion=true] *,:root[data-reduced-motion=true] *::before,:root[data-reduced-motion=true] *::after{animation:none!important;transition:none!important}
"""

JS = """
const menu=document.getElementById('menu'),side=document.getElementById('sidebar');
const links=[...document.querySelectorAll('nav a')],sections=links.map(a=>document.getElementById(a.hash.slice(1))).filter(Boolean);
function drawer(open){side.classList.toggle('open',open);menu.setAttribute('aria-expanded',String(open));}
menu.addEventListener('click',()=>{const open=!side.classList.contains('open');drawer(open);if(open&&links[0])links[0].focus();});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&side.classList.contains('open')){drawer(false);menu.focus();}});
links.forEach(a=>a.addEventListener('click',()=>{if(side.classList.contains('open')){drawer(false);const dest=document.getElementById(a.hash.slice(1));if(dest)dest.focus({preventScroll:true});}}));
function spy(){if(!sections.length)return;let active=0;for(let i=0;i<sections.length;i++){if(sections[i].getBoundingClientRect().top<=140)active=i;}
if(window.scrollY+window.innerHeight>=document.documentElement.scrollHeight-4)active=sections.length-1;
links.forEach((a,i)=>{if(i===active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');a.classList.toggle('parent-active',a.hash==='#checks'&&links[active]&&links[active].classList.contains('sub'));});}
let scheduled=false;function schedule(){if(!scheduled){scheduled=true;requestAnimationFrame(()=>{spy();scheduled=false;});}}
window.addEventListener('scroll',schedule,{passive:true});window.addEventListener('resize',schedule);spy();
document.getElementById('theme').addEventListener('click',()=>{const dark=document.documentElement.dataset.theme?document.documentElement.dataset.theme==='dark':matchMedia('(prefers-color-scheme:dark)').matches;document.documentElement.dataset.theme=dark?'light':'dark';});
const motionBtn=document.getElementById('motion-toggle');
(function(){
  /* Apple-style motion: section reveal on scroll and an eased mouse-wheel glide. Off when the OS asks for
     reduced motion or the Reduce motion button is pressed; everything stays readable without JavaScript. */
  const root=document.documentElement;
  const mq=window.matchMedia?window.matchMedia('(prefers-reduced-motion: reduce)'):null;
  const reduced=()=>Boolean((mq&&mq.matches)||root.dataset.reducedMotion==='true');
  const revealAll=()=>document.querySelectorAll('section.reveal').forEach(s=>s.classList.add('in'));
  if('IntersectionObserver' in window&&!reduced()){
    const io=new IntersectionObserver(entries=>{entries.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target);}});},{rootMargin:'0px 0px -8% 0px',threshold:0.04});
    document.querySelectorAll('main section').forEach((s,i)=>{if(i===0)return;s.classList.add('reveal');io.observe(s);});
    root.classList.add('js-motion');
    window.addEventListener('beforeprint',revealAll);
  }
  let target=0,pos=0,frame=0,last=0;
  const stop=()=>{if(frame)cancelAnimationFrame(frame);frame=0;};
  const tick=now=>{
    if(Math.abs(window.scrollY-Math.round(pos))>3){stop();return;}
    const next=pos+(target-pos)*(1-Math.exp(-Math.max(0,now-last)/90));
    pos=Math.abs(target-next)<0.5?target:next;last=now;
    window.scrollTo({top:pos,behavior:'instant'});
    frame=pos===target?0:requestAnimationFrame(tick);
  };
  const ownScroller=node=>{let el=node instanceof Element?node:null;
    while(el&&el!==document.body&&el!==root){const oy=getComputedStyle(el).overflowY;
      if(/(auto|scroll|overlay)/.test(oy)&&el.scrollHeight>el.clientHeight+1)return true;el=el.parentElement;}
    return false;};
  window.addEventListener('wheel',e=>{
    if(e.defaultPrevented||reduced()||e.ctrlKey||e.metaKey)return;
    if(Math.abs(e.deltaX)>Math.abs(e.deltaY)/2)return;
    let d=null;if(e.deltaMode===1)d=e.deltaY*40;else if(e.deltaMode===0&&Math.abs(e.deltaY)>=50&&Number.isInteger(e.deltaY))d=e.deltaY;
    if(d===null||ownScroller(e.target))return;
    const max=root.scrollHeight-window.innerHeight;if(max<=0)return;
    const from=frame?target:window.scrollY,next=Math.min(Math.max(from+d,0),max);
    if(next===from&&!frame)return;
    e.preventDefault();target=next;
    if(!frame){pos=window.scrollY;last=performance.now();frame=requestAnimationFrame(tick);}
  },{passive:false});
  ['keydown','pointerdown'].forEach(t=>window.addEventListener(t,stop,true));
  window.addEventListener('touchstart',stop,{capture:true,passive:true});
  window.addEventListener('rar:motion-change',()=>{if(reduced()){stop();revealAll();}});
})();
if(motionBtn){motionBtn.addEventListener('click',()=>{const next=document.documentElement.dataset.reducedMotion!=='true';document.documentElement.dataset.reducedMotion=String(next);motionBtn.setAttribute('aria-pressed',String(next));window.dispatchEvent(new Event('rar:motion-change'));});}
"""


def _esc(v):
    return html.escape(str(v), quote=True)


def _icon(slot, size=18):
    return icons.render_svg(slot, size=size)


def _unavailable(section_id, icon, title, error):
    return (
        f'<section id="{section_id}" tabindex="-1"><div class="sec-head"><div class="sec-title">'
        f'{_icon(icon, 22)}<h2>{title}</h2></div>'
        f'<span class="status UNAVAILABLE">UNAVAILABLE</span></div>'
        f'<p class="muted"><code>.rar-ai/roadmap.json</code> exists, but progress could not be computed: {_esc(error)}. '
        f'Run <code>python rar.py --root &lt;project&gt; progress</code> to see the error. No progress is assumed.</p></section>'
    )


def _render_roadmap_section(rm, error=None):
    if error:
        return _unavailable("roadmap", "roadmap", "Interactive Roadmap &amp; Dependency DAG", error)
    if not rm:
        return (
            f'<section id="roadmap" tabindex="-1"><div class="sec-head"><div class="sec-title">'
            f'{_icon("roadmap", 22)}<h2>Interactive Roadmap &amp; Dependency DAG</h2></div>'
            f'<span class="status NOT_CONFIGURED">NOT_CONFIGURED</span></div>'
            f'<p class="muted">No opt-in <code>.rar-ai/roadmap.json</code> configured for this snapshot. '
            f'Run <code>python rar.py --root &lt;project&gt; roadmap init</code> on a clean <code>ai/</code> branch to initialize.</p></section>'
        )

    w = rm["weights"]
    pct = w["verified_completion_percent"]
    pct_label = f"{pct:.1f}%" if pct is not None else "UNKNOWN"
    bar_width = max(0, min(100, int(round(pct)))) if pct is not None else 0
    cp = rm.get("critical_path", {})
    cp_text = (
        f'Critical path ({_esc(cp.get("total_estimate_hours"))}h planning estimate): '
        + " → ".join(_esc(x) for x in cp.get("path", []))
        if cp.get("available")
        else _esc(cp.get("reason", "Estimates not provided; no schedule fabricated."))
    )
    frontier = rm.get("ready_frontier", {})
    ready_pills = "".join(f'<span class="pill">{_esc(nid)}</span>' for nid in frontier.get("ready_nodes", [])) or '<span class="muted">None</span>'
    overlaps = frontier.get("scope_overlaps", [])
    overlap_html = (
        '<div class="banner"><strong>Scope overlap warning:</strong> '
        + "; ".join(f'{_esc(" & ".join(o["nodes"]))} share {_esc(", ".join(o["shared_paths"]))}' for o in overlaps)
        + "</div>"
        if overlaps
        else ""
    )

    filters = [
        ("ALL", "All"),
        ("VERIFIED_DONE", "Verified"),
        ("ACTIVE", "Active"),
        ("REVIEW", "Review"),
        ("BLOCKED", "Blocked"),
        ("NOT_STARTED", "Not started"),
        ("STALE_UNKNOWN", "Stale / Unknown"),
    ]
    filter_html = "".join(
        f'<button type="button" class="chip" data-rm-filter="{_esc(code)}" aria-pressed="{"true" if code == "ALL" else "false"}">{_esc(lbl)}</button>'
        for code, lbl in filters
    )

    stages_html = []
    for stage in rm["views"]["timeline"]:
        cards = []
        for n in stage["nodes"]:
            deps_str = ", ".join(n.get("dependencies", [])) or "None"
            blockers_str = ", ".join(n.get("direct_blockers", [])) or "None"
            ev_items = "".join(
                f'<li><code>{_esc(e["check_id"])}</code>: <span class="status {_esc(e["status"])}">{_esc(e["status"])}</span> — {_esc(e["reason"])}</li>'
                for e in n.get("evidence", [])
            ) or "<li>No node evidence attached</li>"
            search_blob = f'{n["id"]} {n["title"]} {n["milestone_id"]} {n.get("owner") or ""} {n["status"]}'
            cards.append(
                f'<details class="node-card" data-status="{_esc(n["status"])}" data-search="{_esc(search_blob)}">'
                f'<summary><div><strong>{_esc(n["id"])}</strong> · {_esc(n["title"])}</div>'
                f'<span class="status {_esc(n["status"])}">{_esc(n["status"])}</span></summary>'
                f'<div class="node-meta">'
                f'<span>Milestone: <code>{_esc(n["milestone_id"])}</code> · Domain: <code>D{_esc(n["domain"])}</code> · Weight: <b>{_esc(n["weight"])}</b></span>'
                f'<span>Dependencies: <code>{_esc(deps_str)}</code> · Blockers: <code>{_esc(blockers_str)}</code></span>'
                f'<span>Reason: {_esc(n.get("status_reason", ""))}</span>'
                f'<ul>{ev_items}</ul></div></details>'
            )
        stages_html.append(
            f'<div class="stage-col"><h3>{_esc(stage["label"])}</h3>{"".join(cards)}</div>'
        )

    return (
        f'<section id="roadmap" tabindex="-1">'
        f'<div class="sec-head"><div class="sec-title">{_icon("roadmap", 22)}<h2>Interactive Roadmap &amp; Dependency DAG</h2></div>'
        f'<span class="pill">Revision r{_esc(rm["revision"])} · Verified {pct_label}</span></div>'
        f'<div class="meter" role="progressbar" aria-label="Verified weighted roadmap completion" aria-valuenow="{bar_width}" aria-valuemin="0" aria-valuemax="100"><span style="width:{bar_width}%"></span></div>'
        f'<div class="stats">'
        f'<div class="stat"><span>Verified weight</span><b>{_esc(w["verified_weight"])}/{_esc(w["eligible_planned_weight"])}</b></div>'
        f'<div class="stat"><span>In progress</span><b>{_esc(w["in_progress_weight"])}</b></div>'
        f'<div class="stat"><span>Blocked weight</span><b>{_esc(w["blocked_weight"])}</b></div>'
        f'<div class="stat"><span>Unverified / Stale</span><b>{_esc(w["unverified_or_stale_weight"])}</b></div>'
        f'</div>'
        f'<p class="muted">{cp_text}</p>'
        f'<div class="pill-row"><strong style="font-size:.85rem">Ready frontier:</strong> {ready_pills}</div>'
        f'{overlap_html}'
        f'<div class="toolbar"><input id="rm-search" type="search" placeholder="Filter roadmap nodes by ID, title, milestone, owner..." aria-label="Filter roadmap nodes">{filter_html}</div>'
        f'<p id="rm-count" role="status" aria-live="polite" class="muted"></p>'
        f'<div id="rm-empty" hidden><p>No roadmap nodes match your search or filter.</p><button type="button" id="rm-clear">Clear filters</button></div>'
        f'<div class="dag-grid">{"".join(stages_html)}</div>'
        f'</section>'
    )


def _render_tasks_section(rm, error=None):
    if error:
        return _unavailable("tasks", "tasks", "Milestones, Kanban &amp; Timeline", error)
    if not rm:
        return (
            f'<section id="tasks" tabindex="-1"><div class="sec-head"><div class="sec-title">'
            f'{_icon("tasks", 22)}<h2>Milestones, Kanban &amp; Timeline</h2></div>'
            f'<span class="status NOT_CONFIGURED">NOT_CONFIGURED</span></div>'
            f'<p class="muted">Configure <code>.rar-ai/roadmap.json</code> to view unified milestones, sprints, Kanban board, dependency timeline, and blockers.</p></section>'
        )

    views = rm["views"]
    by_id = {n["id"]: n for n in rm["nodes"]}

    # Tab 1: Milestones & Sprints
    ms_cards = []
    for ms in views["milestones"]:
        mpct = f'{ms["verified_percent"]:.1f}%' if ms["verified_percent"] is not None else "UNKNOWN"
        bw = int(round(ms["verified_percent"])) if ms["verified_percent"] is not None else 0
        ms_aria_vt = ' aria-valuetext="UNKNOWN"' if ms["verified_percent"] is None else ""
        ms_cards.append(
            f'<div class="card"><h3>{_icon("milestone", 16)} {_esc(ms["id"])} — {_esc(ms["title"])}</h3>'
            f'<p class="muted">{_esc(ms.get("description", ""))}</p>'
            f'<div class="meter" role="progressbar" aria-label="{_esc(ms["id"])} verified completion" aria-valuenow="{bw}" aria-valuemin="0" aria-valuemax="100"{ms_aria_vt}><span style="width:{bw}%"></span></div>'
            f'<p>Verified: <b>{mpct}</b> ({_esc(ms["verified_count"])}/{_esc(ms["node_count"])} nodes · Blocked: {_esc(ms["blocked_count"])})</p></div>'
        )
    sp_rows = "".join(
        f'<tr><td><code>{_esc(s["id"])}</code></td><td>{_esc(s["title"])}</td><td><code>{_esc(s["milestone_id"])}</code></td>'
        f'<td><span class="status {_esc(s["status"])}">{_esc(s["status"])}</span></td><td>{_esc(s["verified_count"])}/{_esc(s["node_count"])}</td></tr>'
        for s in views["sprints"]
    )
    sprints_tbl = (
        f'<div class="table-wrap" style="margin-top:12px"><table><thead><tr><th>Sprint</th><th>Title</th><th>Milestone</th><th>Status</th><th>Verified</th></tr></thead><tbody>{sp_rows}</tbody></table></div>'
        if sp_rows else ""
    )

    # Tab 2: Kanban
    k_cols = []
    for col_key, label in (
        ("NOT_STARTED", "Not Started"),
        ("ACTIVE", "Active"),
        ("BLOCKED", "Blocked"),
        ("REVIEW", "Review"),
        ("VERIFIED_DONE", "Verified Done"),
        ("STALE_OR_UNKNOWN", "Stale / Unknown"),
    ):
        items = "".join(
            f'<div class="k-item"><strong>{_esc(nid)}</strong><div>{_esc(by_id[nid]["title"])}</div><span class="muted">W={_esc(by_id[nid]["weight"])} · {_esc(by_id[nid]["milestone_id"])}</span></div>'
            for nid in views["kanban"].get(col_key, [])
            if nid in by_id
        ) or '<p class="muted" style="font-size:.82rem">Empty</p>'
        k_cols.append(f'<div class="k-col"><h3>{_esc(label)} ({len(views["kanban"].get(col_key, []))})</h3>{items}</div>')

    # Tab 3: Timeline (dependency order, zero fabricated dates)
    tl_rows = "".join(
        f'<tr><td><strong>{_esc(st["label"])}</strong></td><td>{", ".join(_esc(n["id"] + " (" + n["status"] + ")") for n in st["nodes"])}</td></tr>'
        for st in views["timeline"]
    )

    # Tab 4: Blockers
    bl_rows = "".join(
        f'<tr><td><code>{_esc(b["node_id"])}</code></td><td>{_esc(b["title"])}</td>'
        f'<td><span class="status {_esc(b["status"])}">{_esc(b["status"])}</span></td>'
        f'<td>{_esc(", ".join(b.get("direct_blockers", [])) or "Direct/Evidence")}</td><td>{_esc(b.get("reason") or b.get("blocker_note") or "")}</td></tr>'
        for b in views["blockers"]
    ) or '<tr><td colspan="5" class="muted">No active blockers detected in current projection.</td></tr>'

    return (
        f'<section id="tasks" tabindex="-1" data-tab-group="tasks">'
        f'<div class="sec-head"><div class="sec-title">{_icon("tasks", 22)}<h2>Milestones, Kanban &amp; Timeline</h2></div>'
        f'<div role="tablist" aria-label="Task views" class="toolbar">'
        f'<button type="button" role="tab" class="tab-btn" id="tab-button-milestones" aria-controls="tab-milestones" aria-selected="true" tabindex="0" data-tab-target="tab-milestones">Milestones &amp; Sprints</button>'
        f'<button type="button" role="tab" class="tab-btn" id="tab-button-kanban" aria-controls="tab-kanban" aria-selected="false" tabindex="-1" data-tab-target="tab-kanban">Kanban Board</button>'
        f'<button type="button" role="tab" class="tab-btn" id="tab-button-timeline" aria-controls="tab-timeline" aria-selected="false" tabindex="-1" data-tab-target="tab-timeline">Dependency Timeline</button>'
        f'<button type="button" role="tab" class="tab-btn" id="tab-button-blockers" aria-controls="tab-blockers" aria-selected="false" tabindex="-1" data-tab-target="tab-blockers">Blockers ({len(views["blockers"])})</button>'
        f'</div></div>'
        f'<div id="tab-milestones" class="tab-panel" role="tabpanel" aria-labelledby="tab-button-milestones" tabindex="0"><div class="cards">{"".join(ms_cards)}</div>{sprints_tbl}</div>'
        f'<div id="tab-kanban" class="tab-panel" role="tabpanel" aria-labelledby="tab-button-kanban" tabindex="0" hidden><div class="kanban">{"".join(k_cols)}</div></div>'
        f'<div id="tab-timeline" class="tab-panel" role="tabpanel" aria-labelledby="tab-button-timeline" tabindex="0" hidden><div class="table-wrap"><table><thead><tr><th>Stage</th><th>Nodes (Ordered by DAG Dependency)</th></tr></thead><tbody>{tl_rows}</tbody></table></div><p class="muted">Dependency-ordered projection only; no fabricated calendar dates.</p></div>'
        f'<div id="tab-blockers" class="tab-panel" role="tabpanel" aria-labelledby="tab-button-blockers" tabindex="0" hidden><div class="table-wrap"><table><thead><tr><th>Node</th><th>Title</th><th>Status</th><th>Blocked By</th><th>Reason</th></tr></thead><tbody>{bl_rows}</tbody></table></div></div>'
        f'</section>'
    )


def _render_portfolio_section(portfolio):
    if not portfolio or not portfolio.get("projects"):
        return (
            f'<section id="portfolio" tabindex="-1"><div class="sec-head"><div class="sec-title">'
            f'{_icon("portfolio", 22)}<h2>Multi-Project Portfolio</h2></div>'
            f'<span class="status NOT_CONFIGURED">SINGLE_PROJECT</span></div>'
            f'<p class="muted">Single-project snapshot. Pass <code>--include-portfolio</code> or run <code>rar.py lifecycle --use-registry</code> to aggregate isolated multi-project states.</p></section>'
        )
    rows = []
    for p in portfolio["projects"]:
        rm = p.get("roadmap") or {}
        w = rm.get("weights") or {}
        pct = f'{w["verified_completion_percent"]:.1f}%' if w.get("verified_completion_percent") is not None else "N/A"
        git_info = p.get("git") or {}
        obs = p.get("observability_summary") or {}
        sec = p.get("security") or {}
        rows.append(
            f'<tr><td><strong>{_esc(p["name"])}</strong><div class="muted" style="font-size:.78rem">{_esc(p["root"])}</div></td>'
            f'<td><span class="status {_esc(p["status"])}">{_esc(p["status"])}</span></td>'
            f'<td><code>{_esc(p.get("risk_tier", "standard"))}</code></td>'
            f'<td><code>{_esc(git_info.get("branch") or "N/A")}</code> · <code>{_esc((git_info.get("head") or "")[:8] or "NONE")}</code></td>'
            f'<td>{_esc(pct)}</td>'
            f'<td>P:{_esc(obs.get("pass", 0))} / F:{_esc(obs.get("fail", 0))} / S:{_esc(obs.get("stale", 0))}</td>'
            f'<td><span class="status {_esc(sec.get("status", "UNAVAILABLE"))}">{_esc(sec.get("status", "UNAVAILABLE"))}</span></td></tr>'
        )
    return (
        f'<section id="portfolio" tabindex="-1"><div class="sec-head"><div class="sec-title">'
        f'{_icon("portfolio", 22)}<h2>Multi-Project Portfolio</h2></div>'
        f'<span class="pill">{_esc(portfolio["available_count"])}/{_esc(portfolio["project_count"])} available</span></div>'
        f'<div class="table-wrap"><table><thead><tr><th>Project</th><th>State</th><th>Risk</th><th>Branch / HEAD</th><th>Roadmap</th><th>Probes</th><th>Security</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
        f'<p class="muted">{_esc(portfolio.get("note", ""))}</p></section>'
    )


def _render_github_section(gh):
    if not gh:
        return (
            f'<section id="github" tabindex="-1"><div class="sec-head"><div class="sec-title">'
            f'{_icon("github", 22)}<h2>GitHub Evidence</h2></div>'
            f'<span class="status OFFLINE_FALLBACK">OFFLINE_DEFAULT</span></div>'
            f'<p class="muted">Offline by default. Use <code>rar.py github-evidence --repo owner/repo --allow-repo owner/repo --live</code> for explicit read-only refresh.</p></section>'
        )
    issues_html = "".join(
        f'<li>#{_esc(i["number"])} — {_esc(i["title"])} ({_esc(i["state"])})</li>'
        for i in gh.get("issues", [])
    ) or '<li class="muted">No open issues captured</li>'
    prs_html = "".join(
        f'<li>#{_esc(pr["number"])} — {_esc(pr["title"])} (<code>{_esc(pr.get("head_ref", ""))}</code> → <code>{_esc(pr.get("base_ref", ""))}</code>{" · draft" if pr.get("draft") else ""})</li>'
        for pr in gh.get("pull_requests", [])
    ) or '<li class="muted">No open pull requests captured</li>'
    lim_html = "".join(f'<li>{_esc(x)}</li>' for x in gh.get("limitations", []))
    return (
        f'<section id="github" tabindex="-1"><div class="sec-head"><div class="sec-title">'
        f'{_icon("github", 22)}<h2>GitHub Evidence</h2></div>'
        f'<span class="status {_esc(gh["status"])}">{_esc(gh["status"])}</span></div>'
        f'<p>Repository: <code>{_esc(gh["repository"])}</code> · Checks: <span class="status {_esc(gh.get("checks_status", "UNAVAILABLE"))}">{_esc(gh.get("checks_status", "UNAVAILABLE"))}</span> · '
        f'Remote HEAD: <code>{_esc(gh.get("remote_head") or "UNAVAILABLE")}</code> (matches local: <b>{_esc(gh.get("head_matches", False))}</b>)</p>'
        f'<div class="cards"><div class="card"><h3>Open Issues ({len(gh.get("issues", []))})</h3><ul>{issues_html}</ul></div>'
        f'<div class="card"><h3>Open Pull Requests ({len(gh.get("pull_requests", []))})</h3><ul>{prs_html}</ul></div></div>'
        + (f'<ul class="muted">{lim_html}</ul>' if lim_html else "")
        + "</section>"
    )


def _render_handover_section(handover):
    if not handover:
        return (
            f'<section id="handover" tabindex="-1"><div class="sec-head"><div class="sec-title">'
            f'{_icon("handover", 22)}<h2>Multi-AI Handover &amp; Continuity</h2></div>'
            f'<span class="status NOT_CONFIGURED">NO_ACTIVE_TASK</span></div>'
            f'<p class="muted">Start a tracked task with <code>rar.py task-start</code> and record checkpoints with <code>rar.py checkpoint</code> to enable verified cross-AI and cross-device handovers.</p></section>'
        )
    ai_pills = "".join(f'<span class="pill">{_esc(a)}</span>' for a in handover.get("supported_ai_targets", []))
    st = handover.get("active_task_state") or "NOT_CONFIGURED"
    return (
        f'<section id="handover" tabindex="-1"><div class="sec-head"><div class="sec-title">'
        f'{_icon("handover", 22)}<h2>Multi-AI Handover &amp; Continuity</h2></div>'
        f'<span class="status {_esc(st)}">{_esc(st)}</span></div>'
        f'<div class="cards">'
        f'<div class="card"><h3>Active Task Contract</h3>'
        f'<p>Task ID: <code>{_esc(handover.get("active_task_id") or "NONE")}</code> · Owner: <code>{_esc(handover.get("active_task_owner") or "UNASSIGNED")}</code></p>'
        f'<p>Branch: <code>{_esc(handover.get("active_task_branch") or "N/A")}</code> · Checkpoints: <b>{_esc(handover.get("checkpoint_count", 0))}</b></p>'
        f'<p class="muted">{_esc(handover.get("active_task_goal") or "No active task goal recorded.")}</p></div>'
        f'<div class="card"><h3>Latest Checkpoint &amp; Next Safe Action</h3>'
        f'<p><strong>Summary:</strong> {_esc(handover.get("latest_checkpoint_summary") or "None recorded")}</p>'
        f'<p><strong>Next:</strong> {_esc(handover.get("latest_checkpoint_next") or "Verify remote HEAD before starting work.")}</p>'
        f'<div class="pill-row">{ai_pills}</div></div></div></section>'
    )


def _render_system_design(report):
    head = (f'<section id="system-design" tabindex="-1"><div class="sec-head"><div class="sec-title">'
            f'{_icon("roadmap", 22)}<h2>System Design</h2></div></div>')
    if not report:
        return (head + '<p class="muted">Review unavailable. Run '
                '<code>python rar.py --root PROJECT system-design</code> for details.</p></section>')
    groups = []
    for priority, title in (("REVIEW_FIRST", "Review first"), ("CONDITIONAL", "Conditional")):
        rows = [r for r in report["concepts"] if r["priority"] == priority]
        if not rows:
            continue
        opened = " open" if priority == "REVIEW_FIRST" else ""
        cards = "".join(
            f'<article class="card"><h3><code>{_esc(r["id"])}</code> {_esc(r["name"])}</h3>'
            f'<p>{_esc(r["trigger"])}</p><p class="muted">{_esc(r["check"])}</p></article>'
            for r in rows)
        groups.append(f'<details{opened}><summary><strong>{title} ({len(rows)})</strong></summary>'
                      f'<div class="cards">{cards}</div></details>')
    hint = "Scan limit reached. " if report["truncated"] else ""
    return (head + f'<p>{hint}{_esc(report["note"])}</p>'
            f'<p class="muted">Project traits — {_esc(", ".join(report["traits"]) or "none detected")} '
            '· Checks NOT_RUN</p>' + "".join(groups) + '</section>')


def _render_performance_section(report):
    head = (f'<section id="performance" tabindex="-1"><div class="sec-head"><div class="sec-title">{_icon("health", 22)}'
            f'<h2>Performance Readiness</h2></div>')
    if not report:
        return head + '<span class="status NOT_CONFIGURED">NOT_CONFIGURED</span></div><p class="muted">Run <code>python rar.py --root PROJECT performance audit</code>. No performance result is assumed.</p></section>'
    sm = report["summary"]
    ready = "n/a" if sm["readiness_percent"] is None else f'{sm["readiness_percent"]}%'
    cards = "".join(f'<div class="stat"><span>{_esc(label)}</span><b>{_esc(value)}</b></div>' for label, value in (
        ("Total techniques", sm["total"]), ("Applicable", sm["applicable"]), ("Verified", sm["verified"]),
        ("Pending", sm["pending"]), ("Not measured", sm["not_measured"]), ("Not applicable", sm["not_applicable"]),
        ("Readiness", ready)))
    rows = "".join(
        f'<tr><td><code>{_esc(t["id"])}</code></td><td>{_esc(t["name"])}</td>'
        f'<td><span class="status {_esc(t["status"])}">{_esc(t["status"].replace("_", " "))}</span></td>'
        f'<td>{_esc(t["implementation"])}</td></tr>'
        for t in report["techniques"] if t["status"] != "NOT_APPLICABLE")
    nxt = "".join(f'<li><code>{_esc(x["id"])}</code> {_esc(x["name"])} — {_esc(x["status"].replace("_", " "))}, impact {_esc(x["impact"])}</li>'
                  for x in report["roadmap"][:5]) or '<li class="muted">No pending applicable techniques.</li>'
    from .performance import _describe_failure
    gates = "".join(f'<li>Benchmark <code>{_esc(b["benchmark"])}</code> latest run: <span class="status FAIL">FAIL</span> '
                    f'{_esc(_describe_failure(b))}</li>' for b in report.get("benchmarks", []) if b["status"] == "FAIL")
    gates += "".join(f'<li>Budget <code>{_esc(b["benchmark"])}</code> {_esc(b["statistic"])} &le; {_esc(b["max_ms"])} ms: '
                     f'<span class="status {_esc(b["status"])}">{_esc(b["status"])}</span></li>' for b in report["budgets"])
    gates += "".join(f'<li>Regression <code>{_esc(x["benchmark"])}</code>: <span class="status {_esc(x["status"])}">{_esc(x["status"])}</span></li>'
                     for x in report["regressions"])
    return (head + f'<span class="status {_esc(report["status"])}">{_esc(report["status"])}</span></div>'
            f'<p class="muted">Readiness = verified / applicable techniques at <code>{_esc(report["head"][:12])}</code>. '
            'Static detection is a hint, not proof; lab timings are not real-user or production results.</p>'
            f'<div class="stats">{cards}</div>'
            f'<div class="card"><h3>Next optimizations</h3><ul>{nxt}</ul></div>'
            f'<div class="card"><h3>Budgets &amp; regressions</h3><ul>{gates or "<li class=muted>No benchmarks configured (NOT_MEASURED).</li>"}</ul></div>'
            f'<div class="table-wrap"><table><thead><tr><th>ID</th><th>Applicable technique</th><th>Status</th><th>Implementation</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div></section>')


def render(
    snapshot,
    *,
    roadmap_projection=None,
    github_evidence=None,
    portfolio=None,
    security_report=None,
    release_governance=None,
    handover=None,
    ai_resource_report=None,
    ai_usage_summary=None,
    demo_banner=None,
    performance_report=None,
    system_design_report=None,
    roadmap_error=None,
):
    checks = snapshot["checks"]
    # The header counts every probe this report shows, including the security scan
    # and the performance audit; leaving them out showed "FAIL 0" beside a failing scan.
    probes = [x["status"] for x in checks]
    if security_report:
        probes.append(((security_report.get("triage") or {}).get("effective_status")
                       or security_report.get("status", "UNKNOWN")))
    if performance_report:
        probes.append(performance_report.get("status", "UNKNOWN"))
    if roadmap_error:
        probes.append("UNAVAILABLE")
    counts = {
        s: sum(p == s for p in probes)
        for s in ("PASS", "FAIL", "STALE", "REVIEW", "UNAVAILABLE", "NOT_RUN", "NOT_CONFIGURED")
    }
    cards = "".join(
        f'<div class="stat"><span>{_esc(s.replace("_", " "))}</span><b>{n}</b></div>'
        for s, n in counts.items()
    )

    def rows(items):
        return "".join(
            f'<div class="check"><strong>{_esc(x["name"].replace("_", " ").title())}</strong>'
            f'<span class="status {_esc(x["status"])}">{_esc(x["status"])}</span>'
            f'<p class="muted">{_esc(x["detail"])}</p></div>'
            for x in items
        )

    nav_items = [
        ("overview", "Overview", "overview", False),
        ("roadmap", "Roadmap DAG", "roadmap", False),
        ("tasks", "Milestones & Kanban", "tasks", False),
        ("portfolio", "Portfolio", "portfolio", False),
        ("github", "GitHub evidence", "github", False),
        ("checks", "Security & quality", "security", False),
        ("validation", "Validation evidence", "testing", True),
        ("reliability", "Release & reliability", "release", False),
        ("system-design", "System Design", "roadmap", False),
        ("performance", "Performance", "health", False),
        ("ai-resources", "AI resources", "health", False),
        ("handover", "AI handover", "handover", False),
        ("limitations", "Limitations", "check", False),
    ]
    nav = "".join(
        f'<a href="#{nid}" class="{"sub" if is_sub else ""}">{_icon(ic, 16)}<span>{_esc(label)}</span></a>'
        for nid, label, ic, is_sub in nav_items
    )

    val = [x for x in checks if x["name"] == "validation"]
    ops = [x for x in checks if x["name"] in ("local_stage", "loopback_tcp", "remote_monitoring", "production_backup", "financial_sync")]

    sec_block = ""
    if security_report:
        sec_status = security_report.get("status", "UNKNOWN")
        triage = security_report.get("triage") or {}
        eff_status = triage.get("effective_status") or sec_status
        sec_findings = security_report.get("findings", [])
        sec_findings = [f for f in sec_findings if isinstance(f, dict)] if isinstance(sec_findings, list) else []
        # High findings first, so a long review list cannot hide them.
        sec_findings.sort(key=lambda f: 0 if str(f.get("severity", "")).lower() == "high" else 1)
        shown = sec_findings[:20]

        def where(f):
            path = f.get("path") or "[path withheld]"
            return f'{path}:{f["line"]}' if f.get("line") else path

        sec_rows = "".join(
            f'<li><code>{_esc(where(f))}</code> — {_esc(f.get("rule", f.get("kind", "finding")))} ({_esc(f.get("severity", "INFO"))})'
            + (f' · <span class="pill">{_esc(f["disposition"].replace("_", " "))}</span>' if f.get("disposition") else "")
            + '</li>'
            for f in shown
        ) or '<li class="muted">No findings reported in this scoped scan.</li>'
        high_n, review_n = security_report.get("high"), security_report.get("review")
        sec_total = (f'<p class="muted">{_esc(high_n)} high · {_esc(review_n)} review · showing {len(shown)} '
                     f'(high first). Run <code>python rar.py --root PROJECT security</code> for the full list.</p>'
                     if isinstance(high_n, int) and isinstance(review_n, int) else "")
        triage_html = ""
        if triage:
            signoff = triage.get("owner_signoff") or {}
            sign_txt = (f'owner sign-off by {_esc(signoff.get("by"))} on {_esc(signoff.get("date"))}'
                        + ("" if signoff.get("matches_current_findings") else " (does not match the current findings)")
                        if signoff else "no owner sign-off")
            triage_html = (
                f'<p class="muted">Triage <code>{_esc(triage.get("state", "UNTRIAGED"))}</code> · '
                f'raw scan <span class="status {_esc(sec_status)}">{_esc(sec_status)}</span> · '
                f'effective <span class="status {_esc(eff_status)}">{_esc(eff_status)}</span> · '
                f'{_esc(triage.get("triaged_high", 0))} high and {_esc(triage.get("triaged_review", 0))} review dispositioned, '
                f'{_esc(triage.get("untriaged_high", 0))} high and {_esc(triage.get("untriaged_review", 0))} review open · {sign_txt}. '
                f'Source: committed <code>{_esc(triage.get("source"))}</code> ({_esc(triage.get("record"))}).</p>'
            )
        sec_block = (
            f'<div class="card" style="margin-bottom:14px">'
            f'<div class="sec-head"><h3>{_icon("security_alert", 16)} Scoped Security Scan</h3>'
            f'<span class="status {_esc(eff_status)}">{_esc(eff_status)}</span></div>'
            f'<p class="muted">Locations and rule IDs only; raw secret values are never rendered.</p>'
            f'{triage_html}{sec_total}<ul>{sec_rows}</ul></div>'
        )

    gov_block = ""
    if release_governance:
        gov_rows = "".join(
            f'<div class="check"><strong>{_esc(g["gate"].replace("_", " ").title())}</strong>'
            f'<span class="status {_esc(g["status"])}">{_esc(g["status"])}</span>'
            f'<p class="muted">{_esc(g["detail"])}</p></div>'
            for g in release_governance.get("gates", [])
        )
        gov_block = (
            f'<div class="banner"><strong>Release Governance Status:</strong> '
            f'<span class="status {_esc(release_governance["status"])}">{_esc(release_governance["status"])}</span> · '
            f'<code>release_authorized=false</code> — {_esc(release_governance.get("note", ""))}</div>'
            f'{gov_rows}'
        )

    demo_html = (
        f'<div class="demo-banner" role="note">{_icon("blocker", 18)} {_esc(demo_banner)}</div>'
        if demo_banner else ""
    )

    prov = icons.load_subset()["provenance"]
    combined_css = CSS + "\n" + icons.motion_css() + "\n" + ai_resource_ui.CSS
    combined_js = JS + "\n" + ai_resource_ui.INTERACTION_JS + "\n" + icons.motion_player_js()

    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'; connect-src \'none\'">'
        f'<title>RAR OS · Engineering Command Center{" (DEMO)" if demo_banner else ""}</title><style>{combined_css}</style></head><body>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<div class="layout">'
        f'<div class="mobile"><button id="menu" type="button" aria-controls="sidebar" aria-expanded="false">{_icon("menu", 18)}<span>Navigation</span></button><strong>RAR OS</strong></div>'
        f'<aside id="sidebar">'
        f'<div class="brand">{_icon("overview", 22)}<h2>RAR OS</h2></div>'
        f'<p class="muted" style="margin-top:0;font-size:.85rem">Engineering Command Center</p>'
        f'<nav aria-label="Report navigation">{nav}</nav>'
        f'<div class="side-controls">'
        f'<button id="theme" type="button">{_icon("theme_light", 16)}<span>Toggle theme</span></button>'
        f'<button id="motion-toggle" type="button" aria-pressed="false">{_icon("health", 16)}<span>Reduce motion</span></button>'
        f'</div></aside>'
        f'<main id="main" tabindex="-1">'
        f'{demo_html}'
        f'<section id="overview" tabindex="-1">'
        f'<div class="sec-head"><div class="sec-title">{_icon("overview", 24)}<h1>Engineering Command Center</h1></div>'
        f'<span class="pill">{_icon("repository", 14)} <code>{_esc(snapshot["head"] or "UNAVAILABLE")}</code></span></div>'
        f'<p class="muted">Observed {_esc(snapshot["observed_utc"])} · Point-in-time offline local snapshot · Release authorization held (<code>false</code>)</p>'
        f'<div class="stats">{cards}</div>'
        f'<p class="muted">Counts reflect only the probes in this report; no production readiness score or automatic release approval.</p>'
        f'</section>'
        f'{_render_roadmap_section(roadmap_projection, roadmap_error)}'
        f'{_render_tasks_section(roadmap_projection, roadmap_error)}'
        f'{_render_portfolio_section(portfolio)}'
        f'{_render_github_section(github_evidence)}'
        f'<section id="checks" tabindex="-1">'
        f'<div class="sec-head"><div class="sec-title">{_icon("security", 22)}<h2>Security &amp; Quality Center</h2></div></div>'
        f'{sec_block}{rows(checks)}</section>'
        f'<section id="validation" tabindex="-1">'
        f'<div class="sec-head"><div class="sec-title">{_icon("testing", 22)}<h2>Testing &amp; Validation Evidence</h2></div></div>'
        f'{rows(val)}<p class="muted">Maximum evidence age: {_esc(snapshot["max_age_seconds"])} seconds. Local evidence is not signed attestation.</p></section>'
        f'<section id="reliability" tabindex="-1">'
        f'<div class="sec-head"><div class="sec-title">{_icon("release", 22)}<h2>Release Governance &amp; Reliability</h2></div></div>'
        f'{gov_block}{rows(ops)}<p class="muted">Financial ambiguity: stop retry, reconcile, obtain authorized correction.</p></section>'
        f'{_render_system_design(system_design_report)}'
        f'{_render_performance_section(performance_report)}'
        f'{ai_resource_ui.render_section(ai_resource_report, ai_usage_summary, icon_html=_icon("health", 22))}'
        f'{_render_handover_section(handover)}'
        f'<section id="limitations" tabindex="-1">'
        f'<div class="sec-head"><div class="sec-title">{_icon("check", 22)}<h2>Limitations &amp; Provenance</h2></div></div>'
        f'<p>{_esc(snapshot["note"])}</p>'
        f'<p class="muted">No background monitoring, external telemetry, or deployment. Refresh by running the CLI command again. '
        f'Icons: pinned local subset from {_esc(prov["source_repo"])} @ <code>{_esc(prov["pinned_commit"][:12])}</code> (v{_esc(prov["upstream_version"])}, {_esc(prov["license"])}; full notice in <code>{_esc(prov["license_file"])}</code>). '
        f'Motion runtime: {_esc(prov["motion_runtime"])}</p></section>'
        f'</main></div><script>{combined_js}</script></body></html>'
    )


def export(root, kit, snapshot, out, apply, expected, writer, *, options, context=None):
    dest = artifacts.external_path(out, root, kit)
    if dest.exists() or dest.suffix.lower() != ".html":
        from ..core.paths import Stop
        raise Stop("Use a new local .html output")
    # Snapshot timestamps are observations, not stable preview identity. Bind
    # output and source head; collect fresh snapshot at explicitly approved apply.
    body = {
        "status": "PREVIEW",
        "output": str(dest),
        "head": snapshot["head"],
        "source_root": str(root.resolve()),
        "source_identity": snapshot["source_identity"],
        "probe_options": options,
        "operation": "fresh-local-command-center",
        "scope": "sanitized probe snapshot",
    }
    body["plan_digest"] = artifacts.fingerprint(body)
    if apply:
        if not snapshot["head"] or expected != body["plan_digest"]:
            from ..core.paths import Stop
            raise Stop("Exact output/source preview digest required")
        ctx = context or {}
        writer(dest, render(snapshot, **ctx).encode("utf-8"), create=True)
        body["status"] = "CREATED"
    return body
