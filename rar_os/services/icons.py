"""RME-04A PulsoIcon pinned semantic icon registry, strict SVG validator, and WAAPI motion runtime."""
import functools
import hashlib
import html
import json
from pathlib import Path
import re

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets" / "pulsoicon"
SUBSET_PATH = ASSETS_DIR / "subset.json"
LICENSE_PATH = ASSETS_DIR / "LICENSE"

ALLOWED_ELEMENTS = {
    "path": {"d"},
    "rect": {"x", "y", "width", "height", "rx"},
    "circle": {"cx", "cy", "r"},
    "polyline": {"points"},
}

ALLOWED_RECIPES = {
    "draw", "drawBack", "drawOut", "redraw", "pop", "press", "spin", "turn",
    "ring", "beat", "pulse", "slide", "shoot", "bounce", "shake", "tilt",
    "swing", "lift", "blink", "flip", "open", "fold", "fade", "twinkle",
    "float", "grow", "drop", "rise", "stamp", "jelly", "roll", "sway",
    "flicker", "wobble", "growX",
}

DRAW_RECIPES = {"draw", "drawBack", "drawOut", "redraw"}
NUM_RE = re.compile(r"^-?\d+(?:\.\d+)?$")
PATH_D_RE = re.compile(r"^[MmLlHhVvCcSsQqTtAaZz0-9.,\s+-]+$")
POINTS_RE = re.compile(r"^[0-9.,\s+-]+$")
CLASS_RE = re.compile(r"^[A-Za-z0-9 _-]{0,120}$")


def validate_node(node):
    """Strictly validate one SVG geometry node + optional PulsoIcon motion descriptor."""
    if not isinstance(node, dict):
        raise ValueError("Icon node must be an object")
    extra_top = set(node) - {"tag", "attrs", "motion"}
    if extra_top:
        raise ValueError(f"Unexpected node keys: {sorted(extra_top)}")
    tag = node.get("tag")
    if tag not in ALLOWED_ELEMENTS:
        raise ValueError(f"Disallowed SVG element: {tag}")
    attrs = node.get("attrs")
    if not isinstance(attrs, dict) or not attrs:
        raise ValueError(f"Invalid attrs for <{tag}>")
    allowed_attrs = ALLOWED_ELEMENTS[tag]
    for k, v in attrs.items():
        if k not in allowed_attrs:
            raise ValueError(f"Disallowed attribute '{k}' on <{tag}>")
        if not isinstance(v, str) or not v.strip() or len(v) > 2048:
            raise ValueError(f"Invalid attribute value for '{k}' on <{tag}>")
        low = v.lower()
        if any(bad in low for bad in ("javascript:", "url(", "<", ">", "expression(", "data:")):
            raise ValueError(f"Unsafe attribute payload on <{tag} {k}>")
        if k == "d":
            if not PATH_D_RE.fullmatch(v):
                raise ValueError("Invalid SVG path data")
        elif k == "points":
            if not POINTS_RE.fullmatch(v):
                raise ValueError("Invalid SVG polyline points")
        else:
            if not NUM_RE.fullmatch(v):
                raise ValueError(f"Non-numeric geometry attribute '{k}' on <{tag}>")

    motion = node.get("motion")
    if motion is not None:
        if not isinstance(motion, dict):
            raise ValueError("Motion descriptor must be an object")
        extra_m = set(motion) - {"r", "d", "x", "y", "a", "o"}
        if extra_m:
            raise ValueError(f"Unexpected motion keys: {sorted(extra_m)}")
        recipe = motion.get("r")
        if recipe not in ALLOWED_RECIPES:
            raise ValueError(f"Unsupported motion recipe: {recipe}")
        for num_k in ("d", "x", "y", "a"):
            if num_k in motion:
                val = motion[num_k]
                if type(val) not in (int, float) or isinstance(val, bool) or not -1000 <= float(val) <= 1000:
                    raise ValueError(f"Invalid motion numeric parameter: {num_k}")
        if "o" in motion:
            orig = motion["o"]
            if (
                not isinstance(orig, list)
                or len(orig) != 2
                or any(type(c) not in (int, float) or isinstance(c, bool) or not -100 <= float(c) <= 100 for c in orig)
            ):
                raise ValueError("Invalid motion pivot origin")


def validate_subset(data):
    """Validate the entire pinned local PulsoIcon asset manifest."""
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise ValueError("Invalid PulsoIcon subset schema")
    prov = data.get("provenance")
    if not isinstance(prov, dict):
        raise ValueError("Missing provenance metadata")
    for req in ("source_repo", "pinned_commit", "upstream_version", "license_file", "license_blob_sha"):
        if not isinstance(prov.get(req), str) or not prov[req].strip():
            raise ValueError(f"Missing provenance field: {req}")
    if not re.fullmatch(r"[0-9a-f]{40}", prov["pinned_commit"]):
        raise ValueError("pinned_commit must be a 40-char SHA")
    icons = data.get("icons")
    if not isinstance(icons, dict) or not icons:
        raise ValueError("Subset icons map empty")
    for key, entry in icons.items():
        if not isinstance(key, str) or not re.fullmatch(r"[a-z0-9-]+", key):
            raise ValueError(f"Invalid icon key: {key}")
        if not isinstance(entry, dict) or not isinstance(entry.get("nodes"), list) or not entry["nodes"]:
            raise ValueError(f"Icon '{key}' missing geometry nodes")
        if not re.fullmatch(r"[0-9a-f]{40}", str(entry.get("blob_sha", ""))):
            raise ValueError(f"Icon '{key}' missing valid 40-char blob_sha")
        for node in entry["nodes"]:
            validate_node(node)
    sem = data.get("semantic_map")
    if not isinstance(sem, dict) or not sem:
        raise ValueError("Missing semantic_map")
    for slot, target_key in sem.items():
        if target_key not in icons:
            raise ValueError(f"Semantic slot '{slot}' points to unknown icon '{target_key}'")
    return True


@functools.lru_cache(maxsize=1)
def load_subset():
    raw = SUBSET_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    validate_subset(data)
    return data


def verify_license():
    """Verify bundled upstream LICENSE file exists and matches pinned Git blob SHA."""
    if not LICENSE_PATH.is_file():
        return {"ok": False, "reason": "Bundled PulsoIcon LICENSE missing"}
    raw = LICENSE_PATH.read_bytes()
    blob_sha = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw, usedforsecurity=False).hexdigest()
    expected = load_subset()["provenance"]["license_blob_sha"]
    return {
        "ok": blob_sha == expected,
        "blob_sha": blob_sha,
        "expected_blob_sha": expected,
        "bytes": len(raw),
    }


def resolve_key(name):
    """Resolve either a semantic slot name or an exact upstream icon key; returns (key, entry) or (None, None)."""
    data = load_subset()
    if not isinstance(name, str):
        return None, None
    key = data["semantic_map"].get(name, name)
    entry = data["icons"].get(key)
    return (key, entry) if entry is not None else (None, None)


def render_svg(name, *, size=18, stroke_width=2, class_name="", label=None, animated=True):
    """Render an audited, CSP-safe, accessible SVG resting frame with per-element PulsoIcon motion metadata."""
    if not isinstance(size, int) or not 12 <= size <= 96:
        size = 18
    if type(stroke_width) not in (int, float) or isinstance(stroke_width, bool) or not 1 <= float(stroke_width) <= 4:
        stroke_width = 2
    if not isinstance(class_name, str) or not CLASS_RE.fullmatch(class_name):
        class_name = ""

    key, entry = resolve_key(name)
    a11y = (
        f'role="img" aria-label="{html.escape(label, quote=True)}"'
        if isinstance(label, str) and label.strip()
        else 'aria-hidden="true"'
    )

    if entry is None:
        cls = ("pulsoicon pulsoicon-fallback " + class_name).strip()
        return (
            f'<svg {a11y} focusable="false" class="{html.escape(cls, quote=True)}" '
            f'data-pulso-fallback="true" width="{size}" height="{size}" viewBox="0 0 24 24" '
            f'fill="none" stroke="currentColor" stroke-width="{stroke_width}" '
            f'stroke-linecap="round" stroke-linejoin="round" xmlns="http://www.w3.org/2000/svg">'
            f'<circle cx="12" cy="12" r="9"/><path d="M12 8v4"/><path d="M12 16h.01"/></svg>'
        )

    cls = (f"pulsoicon pulsoicon-{key} " + class_name).strip()
    parts = []
    for node in entry["nodes"]:
        tag = node["tag"]
        attr_str = "".join(
            f' {k}="{html.escape(v, quote=True)}"'
            for k, v in node["attrs"].items()
        )
        motion = node.get("motion")
        extra = ""
        if motion and animated:
            ox, oy = motion.get("o", [12, 12])
            extra += f' style="transform-box:view-box;transform-origin:{ox}px {oy}px 0"'
            if motion["r"] in DRAW_RECIPES:
                extra += ' pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="0"'
            compact = json.dumps(motion, separators=(",", ":"))
            extra += f' data-pulso-motion="{html.escape(compact, quote=True)}"'
        parts.append(f"<{tag}{attr_str}{extra}/>")

    return (
        f'<svg {a11y} focusable="false" class="{html.escape(cls, quote=True)}" '
        f'data-pulso-key="{html.escape(key, quote=True)}" '
        f'data-pulso-animated="{"true" if animated else "false"}" '
        f'width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round" '
        f'style="overflow:visible" xmlns="http://www.w3.org/2000/svg">'
        + "".join(parts)
        + "</svg>"
    )


def motion_css():
    """CSS rules for PulsoIcon alignment, theme inheritance, and reduced-motion compliance."""
    return (
        ".pulsoicon{display:inline-block;vertical-align:middle;flex-shrink:0;overflow:visible}"
        "@media(prefers-reduced-motion:reduce){.pulsoicon,.pulsoicon *{animation:none!important;transition:none!important}}"
    )


def motion_player_js():
    """Zero-dependency Web Animations API player faithful to PulsoIcon recipes.ts, frame.ts & dom.ts."""
    return r"""
(function(){
  const TRIGGER='button, a, label, summary, [role="button"], [role="menuitem"], [role="tab"], [role="link"], [data-icon-trigger]';
  const mql=typeof window!=='undefined'&&window.matchMedia?window.matchMedia('(prefers-reduced-motion: reduce)'):null;
  const reduced=()=>Boolean((mql&&mql.matches)||document.documentElement.dataset.reducedMotion==='true');
  function tf(x,y,rot,sc,sx,sy,sk){
    const parts=[];
    if(x||y)parts.push(`translate(${x||0}px,${y||0}px)`);
    if(rot)parts.push(`rotate(${rot}deg)`);
    if(sc!==undefined&&sc!==1)parts.push(`scale(${sc})`);
    if(sx!==undefined&&sx!==1)parts.push(`scaleX(${sx})`);
    if(sy!==undefined&&sy!==1)parts.push(`scaleY(${sy})`);
    if(sk)parts.push(`skewY(${sk}deg)`);
    return parts.length?parts.join(' '):'none';
  }
  function recipeTracks(m){
    const r=m.r,d=(m.d||0)*1000,x=m.x||0,y=m.y||0,a=m.a||0;
    const tr=(kf,dur,easing='ease-in-out',delay=d)=>({kf,opts:{duration:dur,delay,easing,fill:'both'}});
    switch(r){
      case 'draw':
        return [
          tr([{strokeDasharray:'0 1',strokeDashoffset:0},{strokeDasharray:'1 1',strokeDashoffset:0}],550),
          tr([{opacity:0},{opacity:1}],100,'ease-in-out',d)
        ];
      case 'drawBack':
        return [
          tr([{strokeDasharray:'0 1',strokeDashoffset:-1},{strokeDasharray:'1 1',strokeDashoffset:0}],550),
          tr([{opacity:0},{opacity:1}],100,'ease-in-out',d)
        ];
      case 'drawOut':
        return [
          tr([{strokeDasharray:'0 1',strokeDashoffset:-0.5},{strokeDasharray:'1 1',strokeDashoffset:0}],550),
          tr([{opacity:0},{opacity:1}],100,'ease-in-out',d)
        ];
      case 'redraw':
        return [tr([{strokeDasharray:'1 1',strokeDashoffset:0},{strokeDasharray:'0 1',strokeDashoffset:-1},{strokeDasharray:'1 1',strokeDashoffset:0}],700)];
      case 'pop':
        return [tr([{transform:tf(0,0,0,0),opacity:0},{transform:tf(0,0,0,1+(a||0.25)),opacity:1},{transform:tf(0,0,0,1),opacity:1}],450)];
      case 'press':
        return [tr([{transform:tf(0,0,0,1)},{transform:tf(0,0,0,1-(a||0.15))},{transform:tf(0,0,0,1.05)},{transform:tf(0,0,0,1)}],400)];
      case 'spin':
        return [tr([{transform:tf(0,0,0)},{transform:tf(0,0,a||360)}],800)];
      case 'turn':
        return [tr([{transform:tf(0,0,0)},{transform:tf(0,0,a||90)},{transform:tf(0,0,0)}],700)];
      case 'ring':{
        const v=a||14;
        return [tr([0,-v,v*0.85,-v*0.55,v*0.3,0].map(deg=>({transform:tf(0,0,deg)})),700)];
      }
      case 'beat':{
        const v=a||0.16;
        return [tr([1,1+v,1-v*0.3,1+v*0.6,1].map(s=>({transform:tf(0,0,0,s)})),650)];
      }
      case 'pulse':
        return [tr([{transform:tf(0,0,0,1)},{transform:tf(0,0,0,1+(a||0.08))},{transform:tf(0,0,0,1)}],600)];
      case 'slide':{
        const v=a||2.5;
        return [tr([{transform:tf(0,0)},{transform:tf(x*v,y*v)},{transform:tf(0,0)}],500)];
      }
      case 'shoot':{
        const v=a||7;
        return [tr([{transform:tf(0,0),opacity:1,offset:0},{transform:tf(x*v,y*v),opacity:0,offset:0.4},{transform:tf(-x*v,-y*v),opacity:0,offset:0.41},{transform:tf(0,0),opacity:1,offset:1}],600)];
      }
      case 'bounce':{
        const v=a||3;
        return [tr([[0,0],[x*v,y*v],[0,0],[x*v*0.4,y*v*0.4],[0,0]].map(([dx,dy])=>({transform:tf(dx,dy)})),600)];
      }
      case 'shake':{
        const v=a||1.5;
        return [tr([0,-v,v,-v*0.6,v*0.6,0].map(dx=>({transform:tf(dx,0)})),500)];
      }
      case 'tilt':{
        const v=a||12;
        return [tr([0,-v,v*0.6,-v*0.3,0].map(deg=>({transform:tf(0,0,deg)})),700)];
      }
      case 'swing':{
        const v=a||10;
        return [tr([0,v,-v*0.75,v*0.4,0].map(deg=>({transform:tf(0,0,deg)})),800)];
      }
      case 'lift':
        return [tr([{transform:tf(0,0,0)},{transform:tf(x*2.5,(y||-1)*2.5,a)},{transform:tf(0,0,0)}],550)];
      case 'blink':
        return [tr([{transform:tf(0,0,0,1,1,1)},{transform:tf(0,0,0,1,1,0.1)},{transform:tf(0,0,0,1,1,1)}],350)];
      case 'flip':
        return [tr([{transform:tf(0,0,0,1,1,1)},{transform:tf(0,0,0,1,-1,1)},{transform:tf(0,0,0,1,1,1)}],600)];
      case 'open':
        return [tr([{transform:tf(0,0,0,1,1,1,0)},{transform:tf(0,0,0,1,1-(a||0.35),1,-(y||6))},{transform:tf(0,0,0,1,1,1,0)}],600)];
      case 'fold':
        return [tr([{transform:tf(0,0,0,1,1,1)},{transform:tf(0,0,0,1,1,-1)},{transform:tf(0,0,0,1,1,1)}],600)];
      case 'fade':
        return [tr([{opacity:1},{opacity:0.15},{opacity:1}],500)];
      case 'twinkle':{
        const v=a||18;
        return [tr([{transform:tf(0,0,0,1)},{transform:tf(0,0,-v,0.85)},{transform:tf(0,0,v,1.1)},{transform:tf(0,0,0,1)}],700)];
      }
      case 'float':
        return [tr([{transform:tf(0,0)},{transform:tf(0,-(a||1.5))},{transform:tf(0,0)}],600)];
      case 'grow':
        return [tr([{transform:tf(0,0,0,1,1,0)},{transform:tf(0,0,0,1,1,1)}],450)];
      case 'growX':
        return [tr([{transform:tf(0,0,0,1,0,1)},{transform:tf(0,0,0,1,1,1)}],450)];
      case 'drop':{
        const v=a||6;
        return [tr([{transform:tf(x*v,(y||-1)*v),opacity:0},{transform:tf(0,0),opacity:1}],450,'cubic-bezier(0.34,1.56,0.64,1)')];
      }
      case 'rise':
        return [tr([{transform:tf(0,a||3),opacity:0},{transform:tf(0,0),opacity:1}],500,'cubic-bezier(0.22,1,0.36,1)')];
      case 'stamp':
        return [tr([{transform:tf(0,0,0,1+(a||0.6)),opacity:0},{transform:tf(0,0,0,0.92),opacity:1},{transform:tf(0,0,0,1),opacity:1}],450)];
      case 'jelly':{
        const v=a||0.18;
        return [tr([[1,1],[1+v,1-v],[1-v*0.6,1+v*0.6],[1+v*0.3,1-v*0.3],[1,1]].map(([sx,sy])=>({transform:tf(0,0,0,1,sx,sy)})),700)];
      }
      case 'roll':{
        const v=a||3,dir=x||1;
        return [tr([{transform:tf(0,0,0)},{transform:tf(dir*v,0,dir*180)},{transform:tf(0,0,360*dir)}],800)];
      }
      case 'sway':{
        const v=a||6;
        return [tr([0,v,-v,v*0.5,0].map(deg=>({transform:tf(0,0,deg)})),1000)];
      }
      case 'flicker':
        return [tr([{opacity:1,offset:0},{opacity:0.3,offset:0.2},{opacity:1,offset:0.4},{opacity:0.5,offset:0.6},{opacity:1,offset:1}],600)];
      case 'wobble':{
        const v=a||8;
        return [tr([{transform:tf(0,0,0,1)},{transform:tf(0,0,-v,1.08)},{transform:tf(0,0,v,1.08)},{transform:tf(0,0,0,1)}],600)];
      }
      default:
        return [];
    }
  }
  const players=[];
  function bindPulsoIcons(){
    const svgs=document.querySelectorAll('svg.pulsoicon[data-pulso-animated="true"]');
    svgs.forEach(svg=>{
      if(svg.dataset.pulsoBound==='1')return;
      svg.dataset.pulsoBound='1';
      const nodes=[...svg.querySelectorAll('[data-pulso-motion]')].map(el=>{
        try{return {el,m:JSON.parse(el.getAttribute('data-pulso-motion'))};}catch(_){return null;}
      }).filter(Boolean);
      if(!nodes.length)return;
      const trigger=svg.closest(TRIGGER)||svg;
      let active=[];
      const cancelAll=()=>{active.forEach(an=>{try{an.cancel();}catch(_){}});active=[];};
      const reset=(immediate)=>{
        if(immediate||reduced()||typeof Element.prototype.animate!=='function'){cancelAll();return;}
        const prev=active;active=[];
        nodes.forEach(({el,m})=>{
          if(m.r==='spin'){return;}
          const cs=getComputedStyle(el);
          const curTf=cs.transform&&cs.transform!=='none'?cs.transform:'none';
          const curOp=cs.opacity||'1';
          const isDraw=m.r==='draw'||m.r==='drawBack'||m.r==='drawOut'||m.r==='redraw';
          const from=isDraw?{strokeDasharray:cs.strokeDasharray||'1 1',strokeDashoffset:cs.strokeDashoffset||'0',opacity:curOp}:{transform:curTf,opacity:curOp};
          const to=isDraw?{strokeDasharray:'1 1',strokeDashoffset:0,opacity:1}:{transform:'none',opacity:1};
          try{active.push(el.animate([from,to],{duration:250,easing:'ease-out',fill:'none'}));}catch(_){}
        });
        prev.forEach(an=>{try{an.cancel();}catch(_){}});
      };
      const start=(autoReset)=>{
        if(reduced()||typeof Element.prototype.animate!=='function')return;
        cancelAll();
        const spawned=[];
        nodes.forEach(({el,m})=>{
          recipeTracks(m).forEach(spec=>{
            try{spawned.push(el.animate(spec.kf,spec.opts));}catch(_){}
          });
        });
        active=spawned;
        if(autoReset&&spawned.length){
          Promise.allSettled(spawned.map(a=>a.finished)).then(()=>{
            if(active===spawned)reset(true);
          });
        }
      };
      trigger.addEventListener('pointerenter',e=>{if(e.pointerType!=='touch')start(false);});
      trigger.addEventListener('pointerleave',e=>{if(e.pointerType!=='touch')reset(false);});
      trigger.addEventListener('focusin',()=>start(false));
      trigger.addEventListener('focusout',()=>reset(false));
      trigger.addEventListener('pointerdown',e=>{if(e.pointerType==='touch')start(true);});
      players.push({cancelAll,start,reset});
    });
  }
  function stopAllIfReduced(){if(reduced())players.forEach(p=>p.cancelAll());}
  if(mql&&mql.addEventListener)mql.addEventListener('change',stopAllIfReduced);
  window.addEventListener('rar:motion-change',stopAllIfReduced);
  window.__rarBindPulsoIcons=bindPulsoIcons;
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',bindPulsoIcons);
  else bindPulsoIcons();
})();
""".strip()


def byte_budget_report():
    """Measure exact local byte budget of the pinned PulsoIcon subset and runtime."""
    data = load_subset()
    subset_bytes = SUBSET_PATH.stat().st_size
    license_bytes = LICENSE_PATH.stat().st_size if LICENSE_PATH.is_file() else 0
    rendered_all = "".join(render_svg(slot) for slot in sorted(data["semantic_map"]))
    js_bytes = len(motion_player_js().encode("utf-8"))
    css_bytes = len(motion_css().encode("utf-8"))
    return {
        "icon_count": len(data["icons"]),
        "semantic_slot_count": len(data["semantic_map"]),
        "subset_json_bytes": subset_bytes,
        "license_bytes": license_bytes,
        "rendered_all_svg_bytes": len(rendered_all.encode("utf-8")),
        "motion_js_bytes": js_bytes,
        "motion_css_bytes": css_bytes,
        "inline_runtime_total_bytes": js_bytes + css_bytes,
        "pinned_commit": data["provenance"]["pinned_commit"],
    }
