"""Offline AI resource panel and accessible roadmap interactions. No provider calls."""
from html import escape

CSS = """
[hidden]{display:none!important}
:root[data-reduced-motion=true]{scroll-behavior:auto}
.resource-pools{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:12px;margin:12px 0}
.resource-summary{margin:12px 0}
.resource-pool{min-width:0;overflow-wrap:anywhere}
.resource-pool progress{width:100%;height:10px;accent-color:var(--accent)}
.resource-hold{color:var(--fail)}.resource-review{color:var(--info)}
#rm-empty{padding:16px;border:1px dashed var(--line);border-radius:12px}
.dag-grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr))}
.cards{grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr))}
.kanban{grid-template-columns:repeat(auto-fit,minmax(min(100%,185px),1fr))}
"""

INTERACTION_JS = """
const filterBtns=[...document.querySelectorAll('[data-rm-filter]')];
const searchInput=document.getElementById('rm-search');
const rmCards=[...document.querySelectorAll('.node-card[data-status]')];
const rmEmpty=document.getElementById('rm-empty');
const rmCount=document.getElementById('rm-count');
let activeFilter='ALL';
function applyRoadmapFilter(){
  const q=(searchInput?searchInput.value:'').trim().toLowerCase();
  let count=0;
  rmCards.forEach(card=>{
    const st=card.dataset.status||'';
    const hay=(card.dataset.search||'').toLowerCase();
    const matchSt=activeFilter==='ALL'||st===activeFilter||(activeFilter==='STALE_UNKNOWN'&&(st==='STALE'||st==='UNKNOWN'));
    card.hidden=!(matchSt&&(!q||hay.includes(q)));
    if(!card.hidden)count++;
  });
  document.querySelectorAll('.stage-col').forEach(col=>{
    col.hidden=!(col.querySelector('.node-card:not([hidden])'));
  });
  if(rmCount)rmCount.textContent=count+' of '+rmCards.length+' nodes shown';
  if(rmEmpty)rmEmpty.hidden=!(rmCards.length>0&&count===0);
}
function selectFilter(value){
  activeFilter=value;
  filterBtns.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.rmFilter===value)));
  applyRoadmapFilter();
}
filterBtns.forEach(btn=>btn.addEventListener('click',()=>selectFilter(btn.dataset.rmFilter||'ALL')));
if(searchInput)searchInput.addEventListener('input',applyRoadmapFilter);
const clear=document.getElementById('rm-clear');
if(clear)clear.addEventListener('click',()=>{
  if(searchInput)searchInput.value='';
  selectFilter('ALL');
  if(searchInput)searchInput.focus();
});
applyRoadmapFilter();
// Horizontal tabs: automatic activation, roving tabindex and linked panels.
const tabGroups=[...document.querySelectorAll('[data-tab-group]')];
tabGroups.forEach(group=>{
  const tabs=[...group.querySelectorAll('[role="tab"][data-tab-target]')];
  function activate(btn,focus){
    tabs.forEach(t=>{
      const selected=t===btn;
      t.setAttribute('aria-selected',String(selected));
      t.tabIndex=selected?0:-1;
      const panel=document.getElementById(t.dataset.tabTarget);
      if(panel&&group.contains(panel))panel.hidden=!selected;
    });
    if(focus)btn.focus();
  }
  tabs.forEach((tab,index)=>{
    tab.addEventListener('click',()=>activate(tab,false));
    tab.addEventListener('keydown',e=>{
      const positions={ArrowRight:(index+1)%tabs.length,ArrowLeft:(index+tabs.length-1)%tabs.length,Home:0,End:tabs.length-1};
      if(!Object.prototype.hasOwnProperty.call(positions,e.key))return;
      e.preventDefault();
      activate(tabs[positions[e.key]],true);
    });
  });
  const selected=tabs.find(t=>t.getAttribute('aria-selected')==='true')||tabs[0];
  if(selected)activate(selected,false);
});
"""


def _e(value):
    return escape(str(value), quote=True)


def _usage_summary(usage):
    if not usage:
        return ''
    if usage.get("status") != "MANUAL_OBSERVATIONS":
        return f'<p class="muted">Usage history: {_e(usage.get("status", "UNAVAILABLE"))}</p>'
    rows = []
    for field, label in (("input_tokens", "Input"), ("output_tokens", "Output")):
        value = usage[field]
        total = "Unknown" if value["known_total"] is None else str(value["known_total"])
        rows.append(f'<li>{label} tokens observed: {_e(total)} ({_e(value["known_records"])} known, {_e(value["unknown_records"])} unknown)</li>')
    outcomes = ", ".join(f'{k}: {v}' for k, v in usage["outcomes"].items() if v) or "None"
    return (f'<div class="card"><h3>Local manual usage history</h3><p>{_e(usage["records"])} receipts · {_e(outcomes)}</p>'
            f'<ul>{"".join(rows)}</ul><p class="muted">Reported outcomes only; not provider telemetry or verified task completion.</p></div>')


def _intelligence_summary():
    from . import ai_intelligence
    rows = ai_intelligence.status()["tools"]
    items = "".join(f'<li>{_e(row["id"])} — {_e(row["execution"])}</li>' for row in rows)
    return ('<div class="card"><h3>Optional AI Intelligence</h3>'
            '<p>NOT_CONFIGURED — local review only; no provider or plugin execution.</p>'
            f'<ul>{items}</ul><p>Use <code>python rar.py ai-intelligence status</code> or '
            '<code>python rar.py ai-intelligence benchmark</code>. '
            'Preflight blocks restricted or unknown data. A review result does not authorize transfer.</p></div>')


def render_section(report=None, usage=None, *, icon_html=""):
    sec_status = "NOT_CONFIGURED" if not report else report["status"]
    head = (
        '<section id="ai-resources" tabindex="-1"><div class="sec-head">'
        f'<div class="sec-title">{icon_html}<h2>AI Resource Command Center</h2></div>'
        f'<span class="status {_e(sec_status)}">{_e(sec_status)}</span></div>'
    )
    usage_block = _usage_summary(usage)
    if not report:
        if usage_block.startswith('<div class="card">'):
            usage_block = f'<div class="cards resource-summary">{usage_block}</div>'
        return head + '<p class="muted">NOT_CONFIGURED — no explicit manual quota observation provided. No availability assumed.</p>' + usage_block + _intelligence_summary() + '</section>'
    held = report["status"] == "HOLD"
    pools = []
    for pool, windows in sorted(report["pools"].items()):
        meters = []
        for window, row in sorted(windows.items()):
            remaining = row["remaining"]
            status = row["status"]
            fresh = status == "FRESH" and type(remaining) is int and 0 <= remaining <= 100
            label = f'{remaining}% remaining' if fresh else f'{status} — unavailable for routing'
            progress = f'<progress value="{remaining}" max="100" aria-label="{_e(pool)} {_e(window)} remaining quota"></progress>' if fresh else ''
            meters.append(f'<p><strong>{_e(window.title())}</strong> · {_e(label)}<br><small>{_e(row["observed_utc"] or "No observation")}</small></p>{progress}')
        pools.append(f'<div class="card resource-pool"><h3>{_e(pool)}</h3>{"".join(meters)}</div>')
    models = ''.join(
        f'<tr><td>{_e(m["id"])}</td><td>{_e(m["pool"])}</td><td>{_e(m["tier"])}</td>'
        f'<td><span class="status {"ELIGIBLE" if m["eligible"] else "HOLD"}">{"ELIGIBLE" if m["eligible"] else "HOLD"}</span></td>'
        f'<td>{_e(", ".join(m["reasons"]) or "Manual review required")}</td></tr>'
        for m in report["models"]
    )
    policy = ""
    if "context_budget_bytes" in report:
        policy = (
            f'<div class="card"><h3>Engineering resource policy</h3>'
            f'<p>Roadmap: {_e(report["roadmap_readiness"])} · Context cap: {_e(report["context_budget_bytes"])} UTF-8 bytes</p>'
            f'<p>Distinct-pool fallback: {_e(", ".join(report["fallbacks"]) or "None")}</p>'
            f'<p>Same-pool alternatives: {_e(", ".join(report["same_pool_alternatives"]) or "None")}</p>'
            f'<p>Read-only review slots: {_e(report["subagent_budget"])} · High-resource suggestion: {"Yes" if report["turbo_recommended"] else "No"}</p>'
            '<p class="muted">Manual recommendation only; no automatic agent dispatch or provider switching.</p></div>'
        )
    cards = [part for part in (policy, usage_block if usage_block.startswith('<div class="card">') else "") if part]
    summary_html = f'<div class="cards resource-summary">{"".join(cards)}</div>' if cards else ""
    usage_note = "" if usage_block.startswith('<div class="card">') else usage_block
    return (head + f'<p class="resource-{"hold" if held else "review"}"><strong>{_e(report["status"])}</strong> · Effort: {_e(report["effort"])}</p>'
            f'<p>Recommended: <strong>{_e(report["recommended"] or "None")}</strong> · Checkpoint required: <strong>{"Yes" if report["checkpoint_required"] else "No"}</strong></p>'
            f'<p>{_e(report["next"])}</p>{summary_html}{usage_note}<div class="resource-pools">{"".join(pools)}</div>'
            f'<div class="table-wrap"><table><thead><tr><th>Model alias</th><th>Shared pool</th><th>Tier</th><th>State</th><th>Reason</th></tr></thead><tbody>{models}</tbody></table></div>'
            '<p class="muted">Manual observations, not live account telemetry. No provider execution, switching, release permission or automatic quota reset.</p>' + _intelligence_summary() + '</section>')
