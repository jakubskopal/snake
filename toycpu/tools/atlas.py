"""The encyclopaedia: one page to browse every drawing (and the slides) with zoom and pan.

    python3 atlas.py --deck deck

Writes deck/project/atlas.html. Topics are read from the drawings and slides themselves,
so run it after modules.py and gates.py.
"""
import argparse, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modlib import MN, RH_NUM, RH_COL, RH_WHAT, rabbit

ap = argparse.ArgumentParser()
ap.add_argument('--deck', required=True)
ARGS = ap.parse_args()
PROJ = os.path.join(ARGS.deck, 'project')

# the overview's colours: amber parts remember (most change on clk), teal parts compute (output follows input)
REMEMBER = ['pc', 'ir', 'areg', 'control', 'memory', 'buttons', 'display', 'clock', 'programmer', 'eeprom']   # the programmer: its EEPROM holds the library
# the loader is three muxes and a gate: its output follows its switches, so it computes
COMPUTE = ['addrmux', 'amux', 'adder', 'zero', 'loader']
LATCHES = ['srlatch', 'dlatch', 'dff']
GATES = ['not', 'nand', 'nand3', 'nor', 'and', 'or', 'and4', 'xor', 'mux', 'buffer', 'comparator']


def svg_title(path):
    s = open(os.path.join(PROJ, path), encoding='utf-8').read()
    m = re.search(r'font-size="44"[^>]*>(.*?)</text>', s)
    return html.unescape(re.sub(r'<[^>]+>', '', m.group(1))) if m else path


def svg_chips(path):
    """The chip names in a drawing's header line, e.g. ['74x189', '74x04']."""
    s = open(os.path.join(PROJ, path), encoding='utf-8').read()
    a = s.find('font-size="44"')
    b = s.find('font-size="22"', a)
    if a < 0 or b < 0:
        return []
    out = []
    for c in re.findall(r'>(74x\d+|DM9368|555|28C64)\b', s[a:b]):
        c = f'{c} {MN[c]}' if c in MN else c
        if c not in out:
            out.append(c)
    return out


def slide_title(sid):
    s = open(os.path.join(ARGS.deck, 'slides', sid + '.html'), encoding='utf-8').read()
    s = re.sub(r'<span class="rh[^"]*"[^>]*>[^<]*</span>', '', s)   # its rabbit-hole mark: shown apart
    m = re.search(r'<h[12][^>]*>(.*?)</h[12]>', s, re.S)
    return html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else sid


deck = json.load(open(os.path.join(ARGS.deck, 'deck.json'), encoding='utf-8'))
topics = [{'id': 'datapath-control', 'group': 'Overview', 'title': 'The whole CPU: datapath and control'},
          {'id': 'emulator', 'group': 'Overview', 'title': 'The emulator: run a program, tick by tick', 'page': '../../../toycpu-emu/index.html'}]
def nchips(path):
    """'26' from a board drawing's header line, '26 chips on one perfboard'."""
    return re.search(r'>(\d+) chips on one perfboard', open(os.path.join(PROJ, path), encoding='utf-8').read()).group(1)


# the board in two stages: the CPU alone, then with the program loader that fills its empty RAM
topics += [{'id': 'modules/board', 'group': 'Overview', 'title': f'The board: {nchips("modules/board.svg")} chips on one perfboard'},
           {'id': 'modules/board-wires', 'group': 'Overview', 'title': 'The board, with every wire'},
           {'id': 'wiring', 'group': 'Overview', 'title': 'Wiring list: every wire, pin by pin', 'page': 'wiring.html'},
           {'id': 'modules/board-loader', 'group': 'Overview', 'title': f'Next: the board with the program loader, {nchips("modules/board-loader.svg")} chips'},
           {'id': 'modules/board-loader-wires', 'group': 'Overview', 'title': 'The board with the loader, every wire'},
           {'id': 'wiring-loader', 'group': 'Overview', 'title': 'Wiring list with the loader', 'page': 'wiring-loader.html'}]
topics += [{'id': 'slide/' + sid, 'group': 'Slides', 'title': f'{i + 1}. {slide_title(sid)}', 'n': i + 1}
           for i, sid in enumerate(deck['order'])]
topics += [{'id': 'modules/' + m, 'group': grp, 'gc': gc, 'title': svg_title(f'modules/{m}.svg'), 'chips': svg_chips(f'modules/{m}.svg')}
           for grp, gc, ms in (('Parts that remember', '#F2A93B', REMEMBER),
                               ('Parts that compute', '#4FB3A9', COMPUTE)) for m in ms]
topics += [{'id': 'modules/' + m, 'group': 'Latches and flip-flops', 'title': svg_title(f'modules/{m}.svg'), 'chips': svg_chips(f'modules/{m}.svg')} for m in LATCHES]
topics += [{'id': 'modules/gates/' + g, 'group': 'Gates, transistor by transistor', 'title': svg_title(f'modules/gates/{g}.svg'), 'chips': svg_chips(f'modules/gates/{g}.svg')} for g in GATES]
for t in topics:
    if rabbit(t['id']):
        t['rh'] = rabbit(t['id'])
RHJS = json.dumps({'num': RH_NUM, 'col': RH_COL, 'what': RH_WHAT}, ensure_ascii=False)
fonts = ''.join(f'<link rel="stylesheet" href="{f["href"]}">' for f in deck['faces'].values())

PAGE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Toy CPU encyclopaedia</title>
<link rel="preconnect" href="https://fonts.googleapis.com">__FONTS__
<style>
:root { --bg:#12161F; --box:#1E2534; --line:#2A3244; --ink:#F4F1EA; --txt:#C9D1DE; --dim:#9AA4B5; --pink:#E879A6; }
* { box-sizing: border-box; }
html, body { margin: 0; height: 100%; background: var(--bg); color: var(--txt); font: 15px/1.4 Inter, Arial, sans-serif; overflow: hidden; }
#app { display: grid; grid-template-columns: 300px 1fr; height: 100%; }
#app.closed { grid-template-columns: 0 1fr; }
nav { background: var(--box); border-right: 1px solid var(--line); overflow: auto; padding: 14px 0 30px; }
#app.closed nav { visibility: hidden; }
nav h1 { font: 700 19px 'Space Grotesk', Arial, sans-serif; color: var(--ink); margin: 0 16px 10px; }
nav h1 a { color: inherit; text-decoration: none; }
#q { width: calc(100% - 32px); margin: 0 16px 8px; padding: 7px 10px; border-radius: 6px; border: 1px solid var(--line); background: var(--bg); color: var(--ink); font: inherit; }
nav h2 { font: 600 11px Inter, Arial, sans-serif; letter-spacing: .08em; text-transform: uppercase; color: var(--dim); margin: 4px 0 0; padding: 8px 16px; cursor: pointer; user-select: none; display: flex; align-items: center; gap: 6px; }
nav h2:hover { background: #20283A; }
nav h2 .car { display: inline-block; width: 10px; transition: transform .15s; }
nav h2 .n { margin-left: auto; font-weight: 400; opacity: .7; }
nav .grp.shut h2 .car { transform: rotate(-90deg); }
nav .grp.shut .items { display: none; }
nav a.t { display: block; padding: 5px 16px 5px 20px; color: var(--txt); text-decoration: none; border-left: 3px solid transparent; }
nav a.t:hover { background: #262E40; color: var(--ink); }
nav a.t .c { display: block; font: 12px 'JetBrains Mono', 'Courier New', monospace; color: #4FB3A9; margin-top: 1px; }
nav a.t .rh { display: inline-block; margin-left: 6px; padding: 0 7px; border: 2px solid; border-radius: 999px; font-size: 11px; line-height: 16px; white-space: nowrap; vertical-align: 1px; }
nav a.t.cur { border-left-color: var(--pink); background: #2A2234; color: var(--ink); }
nav a.t.sl { padding: 8px 16px 8px 28px; font-size: 13px; }
nav a.t .th { display: block; width: 236px; height: 133px; overflow: hidden; border-radius: 4px; margin-bottom: 5px; background: #F4F1EA; outline: 2px solid transparent; outline-offset: 2px; }
nav a.t.sl:hover .th { outline-color: #4FB3A9; }
nav a.t.cur .th { outline-color: var(--pink); }
main { position: relative; overflow: hidden; }
#stage { position: absolute; inset: 0; overflow: hidden; cursor: grab; touch-action: none; }
#stage.drag { cursor: grabbing; }
#zoomer { position: absolute; left: 0; top: 0; transform-origin: 0 0; }
#zoomer svg { display: block; }
#slide { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; display: none; background: var(--bg); }
#bar { position: absolute; top: 10px; left: 10px; right: 10px; display: flex; gap: 6px; align-items: center; pointer-events: none; }
#bar > * { pointer-events: auto; }
#bar button, #bar a.b { background: rgba(30,37,52,.92); color: var(--ink); border: 1px solid var(--line); border-radius: 6px; height: 32px; min-width: 32px; padding: 0 9px; font: 600 14px Inter, Arial, sans-serif; cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; justify-content: center; }
#bar button:hover, #bar a.b:hover { border-color: var(--pink); }
#title { margin-left: 6px; color: var(--dim); font-size: 13px; background: rgba(18,22,31,.75); padding: 4px 8px; border-radius: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sp { flex: 1; }
#pct { min-width: 52px; text-align: center; }
#help { position: absolute; bottom: 10px; left: 10px; font-size: 12px; color: var(--dim); background: rgba(18,22,31,.75); padding: 4px 8px; border-radius: 6px; pointer-events: none; }
.zonly { }
body.slidemode .zonly { display: none !important; }
@media (max-width: 760px) { #app { grid-template-columns: 0 1fr; } #app.open { grid-template-columns: 82vw 1fr; } #app:not(.open) nav { visibility: hidden; } #help { display: none; } }
</style>
</head>
<body>
<div id="app">
  <nav>
    <h1><a href="../index.html" title="Back to the slides">Toy CPU encyclopaedia</a></h1>
    <input id="q" type="search" placeholder="Filter topics or chips (74x04)…" autocomplete="off">
    <div id="list"></div>
  </nav>
  <main>
    <div id="stage"><div id="zoomer"></div></div>
    <iframe id="slide" title="Slide"></iframe>
    <div id="bar">
      <button id="menu" title="Topics (T)">☰</button>
      <button id="prev" title="Previous topic ([)">‹</button>
      <button id="next" title="Next topic (])">›</button>
      <span id="title"></span>
      <span class="sp"></span>
      <button class="zonly" id="out" title="Zoom out (−)">−</button>
      <button class="zonly" id="pct" title="Fit to window (0)">100%</button>
      <button class="zonly" id="in" title="Zoom in (+)">+</button>
      <button class="zonly" id="one" title="Actual size (1)">1:1</button>
      <a class="b" id="raw" target="_blank" rel="noopener" title="Open this drawing or slide on its own">↗</a>
    </div>
    <div id="help" class="zonly">Drag to pan · scroll or pinch to zoom · double-click to zoom in · click a part to open it</div>
  </main>
</div>
<script>
const TOPICS = __TOPICS__;
const RH = __RH__;   // rabbit holes: numeral, colour, what each one is
const $ = s => document.querySelector(s);
const app = $('#app'), stage = $('#stage'), zoomer = $('#zoomer'), frame = $('#slide');
let cur = null, svgEl = null, W = 0, H = 0, k = 1, tx = 0, ty = 0, fitK = 1;

// ---- topic list
let openGroups = new Set(), lastGroup = null;   // only the group being viewed is open, unless toggled
function buildList(filter) {
  const f = (filter || '').toLowerCase();
  const groups = [];
  for (const t of TOPICS) {
    const chips = (t.chips || []).join(' · ');
    if (f && !(t.title + ' ' + chips).toLowerCase().includes(f)) continue;
    let g = groups[groups.length - 1];
    if (!g || g.name !== t.group) groups.push(g = { name: t.group, gc: t.gc, items: '' , n: 0 });
    g.n++;
    const rh = t.rh ? `<span class="rh" style="border-color:${RH.col[t.rh]}" title="Rabbit hole ${RH.num[t.rh]}: ${RH.what[t.rh]}">🐇${RH.num[t.rh]}</span>` : '';
    g.items += `<a class="t${t.n ? ' sl' : ''}" href="#${t.id}" data-id="${t.id}"${t.n ? ` data-n="${t.n}"` : ''}>${t.title.replace(/&/g, '&amp;').replace(/</g, '&lt;')}${rh}${chips ? `<span class="c">${chips}</span>` : ''}</a>`;
  }
  $('#list').innerHTML = groups.map(g => {
    const shut = !f && !openGroups.has(g.name);
    return `<div class="grp${shut ? ' shut' : ''}" data-g="${g.name}"><h2${g.gc ? ` style="color:${g.gc}"` : ''}><span class="car">▾</span>${g.name}<span class="n">${g.n}</span></h2><div class="items">${g.items}</div></div>`;
  }).join('');
  if (typeof placeThumbs === 'function') placeThumbs();
  mark();
}
$('#list').addEventListener('click', e => {
  const h = e.target.closest('h2'); if (!h) return;
  const box = h.parentElement, name = box.dataset.g;
  box.classList.toggle('shut');
  if (box.classList.contains('shut')) openGroups.delete(name); else openGroups.add(name);
  e.stopPropagation();
});
function mark() {
  document.querySelectorAll('nav a.t').forEach(a => a.classList.toggle('cur', cur && a.dataset.id === cur.id));
  const c = document.querySelector('nav a.t.cur'); if (c) c.scrollIntoView({ block: 'nearest' });
}
$('#q').addEventListener('input', e => buildList(e.target.value));
$('#list').addEventListener('click', () => { if (matchMedia('(max-width: 760px)').matches) app.classList.remove('open'); });

// ---- routing
const urlOf = id => id + '.svg';
function idOfUrl(u) {  // an absolute URL of a drawing -> topic id, or null
  const base = new URL('./', location.href).href;
  const path = u.startsWith(base) ? u.slice(base.length).split(/[?#]/)[0] : null;
  if (!path) return null;
  const pg = TOPICS.find(t => t.page === path);
  if (pg) return pg.id;
  if (!/\.svg$/.test(path)) return null;
  const id = path.replace(/\.svg$/, '');
  return TOPICS.some(t => t.id === id) ? id : null;
}
function route() {
  const id = decodeURIComponent(location.hash.slice(1)) || TOPICS[0].id;
  const t = TOPICS.find(t => t.id === id) || TOPICS[0];
  show(t);
}
window.addEventListener('hashchange', route);

async function show(t) {
  cur = t;
  if (t.group !== lastGroup) {          // moved to another group: open it, close the rest
    lastGroup = t.group; openGroups = new Set([t.group]);
    if (!$('#q').value) buildList();
  }
  mark();
  $('#title').textContent = t.title;
  document.title = t.title + ' · Toy CPU encyclopaedia';
  if (t.n || t.page) {
    document.body.classList.add('slidemode');
    stage.style.display = 'none'; frame.style.display = 'block';
    const src = t.page || '../index.html?embed#' + t.n;
    // the deck is already loaded: just move it to the slide, no reload
    if (t.n && /index\.html\?embed#/.test(frame.getAttribute('src') || '') && frame.contentWindow) {
      if (frame.contentWindow.location.hash !== '#' + t.n) frame.contentWindow.location.hash = '#' + t.n;
    } else if (frame.getAttribute('src') !== src) frame.setAttribute('src', src);
    $('#raw').href = t.page || '../index.html#' + t.n;
    return;
  }
  document.body.classList.remove('slidemode');
  frame.style.display = 'none'; stage.style.display = 'block';
  $('#raw').href = urlOf(t.id);
  const r = await fetch(urlOf(t.id));
  const txt = await r.text();
  if (cur !== t) return;
  zoomer.innerHTML = txt;
  svgEl = zoomer.querySelector('svg');
  W = +svgEl.getAttribute('width'); H = +svgEl.getAttribute('height');
  fit();
}

// ---- zoom and pan
function apply() {
  zoomer.style.transform = `translate(${tx}px,${ty}px) scale(${k})`;
  $('#pct').textContent = Math.round(k * 100) + '%';
}
function fit() {
  const r = stage.getBoundingClientRect(), top = 52;
  fitK = Math.min(r.width / W, (r.height - top) / H) * 0.98;
  k = fitK; tx = (r.width - W * k) / 2; ty = top + (r.height - top - H * k) / 2;
  apply();
}
function zoomAt(f, cx, cy) {
  const nk = Math.min(Math.max(k * f, fitK * 0.5), 12);
  f = nk / k; tx = cx - (cx - tx) * f; ty = cy - (cy - ty) * f; k = nk; apply();
}
const centre = () => { const r = stage.getBoundingClientRect(); return [r.width / 2, r.height / 2]; };
stage.addEventListener('wheel', e => {
  e.preventDefault();
  const r = stage.getBoundingClientRect();
  zoomAt(Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0015) * (e.deltaMode ? 30 : 1)), e.clientX - r.left, e.clientY - r.top);
}, { passive: false });

const ptrs = new Map(); let moved = 0, pinch = null;
stage.addEventListener('pointerdown', e => {
  ptrs.set(e.pointerId, [e.clientX, e.clientY]); moved = 0;
  if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); }
});
stage.addEventListener('pointermove', e => {
  if (!ptrs.has(e.pointerId)) return;
  const [px, py] = ptrs.get(e.pointerId), dx = e.clientX - px, dy = e.clientY - py;
  ptrs.set(e.pointerId, [e.clientX, e.clientY]);
  moved += Math.abs(dx) + Math.abs(dy);
  if (moved > 4 && !stage.classList.contains('drag')) { stage.classList.add('drag'); stage.setPointerCapture(e.pointerId); }
  if (ptrs.size === 2) {
    const [a, b] = [...ptrs.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), r = stage.getBoundingClientRect();
    if (pinch) zoomAt(d / pinch, (a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top);
    pinch = d;
  } else if (moved > 4) { tx += dx; ty += dy; apply(); }
});
const up = e => { ptrs.delete(e.pointerId); if (ptrs.size < 2) pinch = null; if (!ptrs.size) setTimeout(() => stage.classList.remove('drag'), 0); };
stage.addEventListener('pointerup', up); stage.addEventListener('pointercancel', up);
stage.addEventListener('dblclick', e => { if (e.target.closest('a')) return; const r = stage.getBoundingClientRect(); zoomAt(2, e.clientX - r.left, e.clientY - r.top); });

// links inside a drawing: another drawing opens here, anything else in a new tab
stage.addEventListener('click', e => {
  const a = e.target.closest('a'); if (!a) return;
  e.preventDefault();
  if (moved > 4) return;            // that was a drag, not a click
  const href = a.getAttribute('href') || a.getAttribute('xlink:href');
  const u = new URL(href, new URL(urlOf(cur.id), location.href)).href;
  const id = idOfUrl(u);
  if (id) location.hash = id; else window.open(u, '_blank', 'noopener');
});

// links inside a slide that point back into the encyclopaedia switch topics here instead of nesting it
frame.addEventListener('load', () => {
  let doc; try { doc = frame.contentDocument; } catch (_) { return; }
  if (!doc) return;
  doc.addEventListener('click', e => {
    const a = e.target.closest && e.target.closest('a'); if (!a) return;
    const u = new URL(a.getAttribute('href') || '', doc.baseURI);
    if (u.pathname === location.pathname && u.hash) { e.preventDefault(); location.hash = u.hash.slice(1); return; }
    const id = idOfUrl(u.href);
    if (id) { e.preventDefault(); location.hash = id; }
  }, true);
});

// the deck says which slide it shows (its own arrows, clicks and keys): follow it here
addEventListener('message', e => {
  const n = e.data && e.data.deckSlide;
  if (!n || e.source !== frame.contentWindow || !cur || !cur.n || cur.n === n) return;
  const t = TOPICS.find(t => t.n === n); if (!t) return;
  history.replaceState(null, '', '#' + t.id);
  frame.setAttribute('src', '../index.html?embed#' + n);   // what the frame shows now, without reloading it
  cur = t; mark(); $('#title').textContent = t.title; document.title = t.title + ' · Toy CPU encyclopaedia';
  $('#raw').href = '../index.html#' + n;
});

// ---- slide thumbnails in the sidebar: each slide drawn small in its own shadow root with the deck's styles
const SLIDES = {};
const thumbs = fetch('../deck.json').then(r => r.json()).then(d => Promise.all(d.order.map(id => fetch('../slides/' + id + '.html').then(r => r.text()))))
  .then(hs => hs.forEach((h, n) => {
    const box = document.createElement('span'); box.className = 'th';
    const root = box.attachShadow({ mode: 'open' });
    root.innerHTML = `<link rel="stylesheet" href="../deck.css"><style>:host{display:block}.m{width:1920px;height:1080px;transform:scale(${THW / 1920});transform-origin:0 0;pointer-events:none}.m>section{width:1920px;height:1080px;box-sizing:border-box;position:relative;overflow:hidden}aside{display:none}*,*::before,*::after{animation:none!important;transition:none!important}</style><div class="m">${h}</div>`;
    SLIDES[n + 1] = box;
  })).then(placeThumbs);
const THW = 236;
function placeThumbs() {
  document.querySelectorAll('nav a.t[data-n]').forEach(a => { const b = SLIDES[a.dataset.n]; if (b) a.prepend(b); });
  const c = document.querySelector('nav a.t.cur'); if (c) c.scrollIntoView({ block: 'nearest' });
}

// ---- buttons and keys
function step(d) {
  const vis = [...document.querySelectorAll('nav a.t')].map(a => a.dataset.id);
  const i = vis.indexOf(cur.id), j = i < 0 ? 0 : (i + d + vis.length) % vis.length;
  location.hash = vis[j];
}
$('#menu').onclick = () => app.classList.toggle(matchMedia('(max-width: 760px)').matches ? 'open' : 'closed');
$('#prev').onclick = () => step(-1); $('#next').onclick = () => step(1);
$('#in').onclick = () => zoomAt(1.25, ...centre()); $('#out').onclick = () => zoomAt(0.8, ...centre());
$('#pct').onclick = fit;
$('#one').onclick = () => { const [cx, cy] = centre(); zoomAt(1 / k, cx, cy); };
addEventListener('resize', () => { if (svgEl && !cur.n && !cur.page) fit(); });
addEventListener('keydown', e => {
  if (e.target.matches('input')) { if (e.key === 'Escape') e.target.blur(); return; }
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const slide = cur && (cur.n || cur.page);
  const m = { '[': () => step(-1), ']': () => step(1), 't': () => $('#menu').click(), '/': () => { e.preventDefault(); $('#q').focus(); } };
  if (!slide) Object.assign(m, { '+': () => $('#in').click(), '=': () => $('#in').click(), '-': () => $('#out').click(), '0': fit, '1': () => $('#one').click(),
    'ArrowLeft': () => { tx += 80; apply(); }, 'ArrowRight': () => { tx -= 80; apply(); }, 'ArrowUp': () => { ty += 80; apply(); }, 'ArrowDown': () => { ty -= 80; apply(); } });
  if (m[e.key]) { m[e.key](); }
});

buildList();
route();
</script>
</body>
</html>
'''

out = PAGE.replace('__TOPICS__', json.dumps(topics, ensure_ascii=False)).replace('__FONTS__', fonts).replace('__RH__', RHJS)
open(os.path.join(PROJ, 'atlas.html'), 'w', encoding='utf-8').write(out)
print('atlas:', len(topics), 'topics')
