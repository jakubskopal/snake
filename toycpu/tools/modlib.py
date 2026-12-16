"""Primitives for the toy CPU module diagrams: gates, latches, chips, text."""
import html
import re

BG = '#12161F'; BOX = '#1E2534'; INK = '#F4F1EA'; TXT = '#C9D1DE'; DIM = '#9AA4B5'
RED = '#FF6B5E'; AMB = '#F2A93B'; TEAL = '#4FB3A9'; PINK = '#E879A6'; BLUE = '#6CB6FF'; GREEN = '#7BD88F'
MONO = 'JetBrains Mono, Courier New, monospace'
SANS = 'Inter, Arial, sans-serif'
HEAD = 'Space Grotesk, Arial, sans-serif'

PINS = {'74x161': 14, '74x157': 14, '74x189': 14, '74x283': 14, 'DM9368': 14, '74x04': 12, '74x86': 12,
        '74x74': 12, '74x00': 12, '74x08': 12, '74x10': 12, '74x02': 12, '74x21': 12, '74x377': 18, '74x244': 18,
        '74x154': 22, '555': 6, '74x27': 12, '28C64': 26}


MN = {'74x00': 'NAND', '74x10': 'NAND-3', '74x02': 'NOR', '74x04': 'NOT', '74x08': 'AND', '74x21': 'AND-4', '74x86': 'XOR',
      '74x74': 'D flip-flop', '74x154': '4→16 decoder', '74x157': '2→1 mux', '74x161': 'counter',
      '74x189': '16×4 RAM', '74x244': 'buffer', '74x283': 'adder', '74x377': 'register',
      'DM9368': 'hex display latch', '555': 'timer', '74x27': 'NOR-3', '28C64': '8K×8 EEPROM'}
# each chip's datasheet (copies in toycpu/datasheets/, fetched by tools/datasheets.sh)
TI = 'https://www.ti.com/lit/ds/symlink/'
DS = {**{c: f'{TI}sn74hc{c[3:]}.pdf' for c in ('74x00', '74x02', '74x04', '74x08', '74x10', '74x21', '74x27', '74x74', '74x86',
                                              '74x157', '74x161', '74x244', '74x377')},
      '74x154': TI + 'cd74hc154.pdf', '74x283': TI + 'cd74hc283.pdf', '555': TI + 'ne555.pdf',
      '74x189': 'https://eater.net/datasheets/74189.pdf', '28C64': 'https://ww1.microchip.com/downloads/en/DeviceDoc/doc0270.pdf',
      'DM9368': 'https://electronicsdatasheets.com/download/53b5064ee34e248313234e7f.pdf?format=pdf'}
WJ = '\u2060'   # marks a chip name that already carries its mnemonic


def add_mnemonics(svg):
    import re
    pat = re.compile(r'\b(74x\d+|DM9368)\b(?!' + WJ + ')')

    def fix(m):
        inner = pat.sub(lambda k: f'{k.group(1)} ({MN[k.group(1)]})', m.group(1))
        return '>' + inner + '<'
    return re.sub(r'>([^<>]+)<', fix, svg).replace(WJ, '')


def wmark(x, y, n, color=AMB, side='up'):
    """Bus width: a short slash across the wire at (x, y) and its width."""
    ty = y - 14 if side == 'up' else y + 30
    return (f'<path d="M{x - 7:g} {y + 9:g}L{x + 7:g} {y - 9:g}" stroke="{color}" stroke-width="3"/>'
            + f'<text x="{x + 9:g}" y="{ty:g}" font-family="{MONO}" font-size="20" font-weight="700" fill="{color}">{n}</text>')


def esc(t):
    return html.escape(t, quote=False)


def text(x, y, t, size=22, fill=TXT, font=SANS, anchor='start', weight=None, extra=''):
    w = f' font-weight="{weight}"' if weight else ''
    return (f'<text x="{x:g}" y="{y:g}" font-family="{font}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}"{w}{extra}>{t}</text>')


def ov(t):
    """Overbar (active-low name)."""
    return f'<tspan text-decoration="overline">{t}</tspan>'


def mono(x, y, t, size=20, fill=TXT, anchor='start', weight=None):
    return text(x, y, t, size, fill, MONO, anchor, weight)


def wire(d, color=DIM, w=2.5, arrow=False, dash=None):
    m = ' marker-end="url(#a-%s)"' % color[1:] if arrow else ''
    da = f' stroke-dasharray="{dash}"' if dash else ''
    return f'<path class="wr" d="{d}" fill="none" stroke="{color}" stroke-width="{w}"{da}{m}/>'


# ---------------------------------------------------------------- crossings
HOP_R = 7
_WIRE = re.compile(r'<path class="wr" d="([^"]*)"')
_DOT = re.compile(r'<circle cx="(-?[\d.]+)" cy="(-?[\d.]+)" r="[\d.]+" fill="[^"]*"/>')
_GRP = re.compile(r'<g transform="[^"]*">(?:(?!<g[ >]).)*?</g>', re.S)
HOP_LOG = []


def _segs(d):
    """Straight segments of a path that uses only M L H V (any case); None for anything else."""
    toks = re.findall(r'[A-Za-z]|-?[\d.]+(?:e-?\d+)?', d)
    segs, x, y, cmd, i = [], 0.0, 0.0, None, 0
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t; i += 1
            if cmd not in 'MLHVmlhv':
                return None
            continue
        c = cmd
        if c in 'Mm':
            nx, ny = float(toks[i]), float(toks[i + 1]); i += 2
            x, y = (nx, ny) if c == 'M' else (x + nx, y + ny)
            if segs or c in 'Mm':
                segs.append(('M', x, y))
            cmd = 'L' if c == 'M' else 'l'
            continue
        if c in 'Ll':
            nx, ny = float(toks[i]), float(toks[i + 1]); i += 2
            nx, ny = (nx, ny) if c == 'L' else (x + nx, y + ny)
        elif c in 'Hh':
            nx, ny = (float(toks[i]) if c == 'H' else x + float(toks[i])), y; i += 1
        else:
            nx, ny = x, (float(toks[i]) if c == 'V' else y + float(toks[i])); i += 1
        segs.append(('L', nx, ny)); x, y = nx, ny
    return segs


def _hop_flat(svg):
    dots = [(float(a), float(b)) for a, b in _DOT.findall(svg)]
    paths = []   # (match text, d, [ (x1,y1,x2,y2) ])
    for m in _WIRE.finditer(svg):
        if 'stroke-dasharray' in svg[m.end():svg.index('/>', m.end())]:
            continue   # dashed guides are not wires
        sg = _segs(m.group(1))
        if not sg:
            continue
        lines, px, py = [], None, None
        for k, X, Y in sg:
            if k == 'L':
                lines.append((px, py, X, Y))
            px, py = X, Y
        paths.append((m.group(0), lines))
    verts = [(pi, si, x1, min(y1, y2), max(y1, y2)) for pi, (_, ls) in enumerate(paths)
             for si, (x1, y1, x2, y2) in enumerate(ls) if x1 == x2 and y1 != y2]
    out = svg
    for pi, (tag, ls) in enumerate(paths):
        new, changed = [], False
        for si, (x1, y1, x2, y2) in enumerate(ls):
            if new == [] or (new and (new[-1][0], new[-1][1]) != (x1, y1)):
                new.append((x1, y1, 'M'))
            if y1 == y2 and x1 != x2:
                lo, hi = min(x1, x2), max(x1, x2)
                xs = []
                for pj, sj, vx, va, vb in verts:
                    if pj == pi and abs(sj - si) <= 1:
                        continue
                    if lo + HOP_R + 2 <= vx <= hi - HOP_R - 2 and va + 3 < y1 < vb - 3:
                        if any(abs(dx - vx) < 6 and abs(dy - y1) < 6 for dx, dy in dots):
                            continue
                        if all(abs(vx - o) > 2 * HOP_R + 2 for o in xs):
                            xs.append(vx)
                sgn = 1 if x2 > x1 else -1
                for vx in sorted(xs, key=lambda v: sgn * v):
                    new.append((vx - sgn * HOP_R, y1, 'L'))
                    new.append((vx + sgn * HOP_R, y1, 'A' + ('1' if sgn > 0 else '0')))
                    changed = True
                    HOP_LOG.append((vx, y1))
            new.append((x2, y2, 'L'))
        if not changed:
            continue
        d, cx, cy = '', None, None
        for X, Y, k in new:
            if k == 'M':
                d += f'M{X:g} {Y:g}'
            elif k.startswith('A'):
                d += f'A{HOP_R} {HOP_R} 0 0 {k[1]} {X:g} {Y:g}'
            elif Y == cy:
                d += f'H{X:g}'
            elif X == cx:
                d += f'V{Y:g}'
            else:
                d += f'L{X:g} {Y:g}'
            cx, cy = X, Y
        old_d = _WIRE.match(tag).group(1)
        out = out.replace(tag, tag.replace(f'd="{old_d}"', f'd="{d}"'), 1)
    return out


def hop(svg):
    """Where a horizontal wire crosses a vertical one with no junction dot, the horizontal hops over it.
    Each <g transform> group is its own coordinate system, handled on its own."""
    store = []
    while True:
        m = _GRP.search(svg)
        if not m:
            break
        g = m.group(0)
        head = g[:g.index('>') + 1]
        store.append(head + _hop_flat(g[len(head):-4]) + '</g>')
        svg = svg[:m.start()] + f'\x00{len(store) - 1}\x00' + svg[m.end():]
    svg = _hop_flat(svg)
    while '\x00' in svg:
        svg = re.sub('\x00(\\d+)\x00', lambda k: store[int(k.group(1))], svg)
    return svg


def dot(x, y, color=DIM, r=5):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r}" fill="{color}"/>'


def bubble(x, y, color=TXT):
    return f'<circle cx="{x + 6:g}" cy="{y:g}" r="6" fill="{BOX}" stroke="{color}" stroke-width="2.5"/>'


# ---------------------------------------------------------------- gates
# Each gate takes its left-middle point (x, y) and returns (svg, inputs, output).
# inputs: list of (x, y) where input wires should end; output: (x, y).

LINK = {'prefix': 'gates/'}   # where gate symbols link to; '' on the gate pages themselves


def glink(kind, svg):
    if LINK['prefix'] is None:
        return svg
    name = {'mux': '2→1 MUX', 'comparator': 'comparator'}.get(kind, kind.upper() + ' gate')
    return f'<a class="gl" href="{LINK["prefix"]}{kind}.svg"><title>Inside a {name}</title>{svg}</a>'


def _ins(x, y, n, h):
    if n == 1:
        return [(x, y)]
    step = (2 * h - 16) / (n - 1)
    return [(x, y - h + 8 + i * step) for i in range(n)]


def op_sym(x, y, sym):
    """The C operator a gate computes, written inside its symbol."""
    return mono(x, y + 5, esc(sym), 16, TXT, 'middle', 700)


def g_and(x, y, n=2, neg=False, color=TXT, label=None):
    h = 22 if n <= 2 else 11 * n
    w = 30
    s = (f'<path d="M{x:g} {y - h:g}h{w}a{h} {h} 0 0 1 0 {2 * h}h{-w}z" fill="{BOX}" '
         f'stroke="{color}" stroke-width="2.5"/>')
    ox = x + w + h
    if neg:
        s += bubble(ox, y, color); ox += 12
    s += op_sym(x + 24, y, '!&' if neg else '&')
    kind = ('nand' if neg else 'and') + ('4' if n == 4 else '3' if n == 3 else '')
    return glink(kind, s), _ins(x, y, n, h), (ox, y)


def g_nand(x, y, n=2, **k):
    return g_and(x, y, n, neg=True, **k)


def g_or(x, y, n=2, neg=False, xor=False, color=TXT, label=None):
    h = 22 if n <= 2 else 11 * n
    s = ''
    if xor:
        s += f'<path d="M{x - 8:g} {y - h:g}Q{x + 8:g} {y:g} {x - 8:g} {y + h:g}" fill="none" stroke="{color}" stroke-width="2.5"/>'
    s += (f'<path d="M{x:g} {y - h:g}Q{x + 16:g} {y:g} {x:g} {y + h:g}Q{x + 38:g} {y + h:g} {x + 58:g} {y:g}'
          f'Q{x + 38:g} {y - h:g} {x:g} {y - h:g}z" fill="{BOX}" stroke="{color}" stroke-width="2.5"/>')
    ox = x + 58
    if neg:
        s += bubble(ox, y, color); ox += 12
    s += op_sym(x + 28, y, '^' if xor else '!|' if neg else '|')
    ins = [(px + (6 if n <= 2 else 9) - (8 if xor else 0), py) for px, py in _ins(x, y, n, h)]
    # input ends sit on the curved back; extend stubs so wires meet it
    kind = 'xor' if xor else ('nor' if neg else 'or')
    return glink(kind, s), ins, (ox, y)


def g_nor(x, y, n=2, **k):
    return g_or(x, y, n, neg=True, **k)


def g_xor(x, y, **k):
    return g_or(x, y, 2, xor=True, **k)


def g_not(x, y, color=TXT):
    s = f'<path d="M{x:g} {y - 18:g}L{x + 34:g} {y:g}L{x:g} {y + 18:g}z" fill="{BOX}" stroke="{color}" stroke-width="2.5"/>'
    s += bubble(x + 34, y, color) + op_sym(x + 11, y, '!')
    return glink('not', s), [(x, y)], (x + 46, y)


def g_buf(x, y, en=None, en_low=True, invert=False, color=TXT, en_color=PINK):
    """Tri-state buffer; enable enters from the top. Returns (svg, in, out, enable_pin)."""
    s = f'<path d="M{x:g} {y - 18:g}L{x + 34:g} {y:g}L{x:g} {y + 18:g}z" fill="{BOX}" stroke="{color}" stroke-width="2.5"/>'
    ox = x + 34
    if invert:
        s += bubble(ox, y, color); ox += 12
    ep = (x + 17, y - 9)
    if en_low:
        s += f'<circle cx="{x + 17:g}" cy="{y - 15:g}" r="5" fill="{BOX}" stroke="{color}" stroke-width="2.5"/>'
        ep = (x + 17, y - 20)
    return glink('buffer', s), [(x, y)], (ox, y), ep


# ---------------------------------------------------------------- blocks

def box(x, y, w, h, title=None, sub=None, color=TXT, fill=BOX, tsize=22, rx=8, dash=None):
    da = f' stroke-dasharray="{dash}"' if dash else ''
    s = f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx}" fill="{fill}" stroke="{color}" stroke-width="2.5"{da}/>'
    if title:
        s += text(x + w / 2, y + (h / 2 + 8 if not sub else h / 2 - 4), title, tsize, INK, HEAD, 'middle', 700)
    if sub:
        s += mono(x + w / 2, y + h / 2 + 22, sub, 17, DIM, 'middle')
    return s


def chip_icon(x, y):
    o = [f'<rect x="{x + 3:g}" y="{y:g}" width="12" height="22" rx="2" fill="{BG}" stroke="{DIM}" stroke-width="2"/>',
         f'<path d="M{x + 6.5:g} {y:g}a2.5 2.5 0 0 0 5 0" fill="none" stroke="{DIM}" stroke-width="2"/>']
    for k in range(4):
        py = y + 4.5 + k * 4.5
        o.append(f'<path d="M{x:g} {py:g}H{x + 3:g}M{x + 15:g} {py:g}H{x + 18:g}" stroke="{DIM}" stroke-width="2"/>')
    return ''.join(o)


def chip_label(x, y, name, prefix='', color=TXT):
    """'2 × ▯14 74x189' starting at x, baseline y."""
    s = ''
    if prefix:  # how many of this chip: a red superscript, '2×'
        cnt = prefix.replace(' ', '')
        s += mono(x, y - 9, cnt, 14, RED, weight=700); x += len(cnt) * 8.5 + 3
    s += chip_icon(x, y - 17)
    s += mono(x + 20, y + 5, str(PINS[name]), 15, TEAL, weight=700)
    x += 20 + 10 * len(str(PINS[name])) + 4
    s += (f'<a class="ds" href="{DS[name]}" target="_blank"><title>{name} datasheet (PDF)</title>'
          + text(x, y, name + WJ, 20, color, MONO, extra=' text-decoration="underline"') + '</a>')
    s += mono(x + 12 * len(name) + 10, y, MN[name], 18, DIM)
    return s


def chip(x, y, w, h, name, note='', color=AMB):
    """Dashed outline around the gates that live inside one chip, with its name."""
    s = f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="12" fill="none" stroke="{color}" stroke-width="2" stroke-dasharray="10 6"/>'
    s += f'<rect x="{x + 10:g}" y="{y - 14:g}" width="{40 + 12 * (len(name) + len(note.strip())) + 11 * len(MN[name]) + 60:g}" height="28" fill="{BG}"/>'
    s += chip_label(x + 18, y + 7, name)
    if note:
        s += mono(x + 18 + 24 + 10 * len(str(PINS[name])) + 12 * len(name) + 10 + 11 * len(MN[name]) + 14, y + 7, note.strip(), 18, DIM)
    return s


def latch_frame(x0, y0, x1, y1, href, what):
    """A dashed frame behind a latch drawing that opens the latch's own page; the gates on top keep their links."""
    return (f'<a class="gl" href="{href}"><title>Inside {what}</title>'
            f'<rect x="{x0:g}" y="{y0:g}" width="{x1 - x0:g}" height="{y1 - y0:g}" rx="10" fill="#FFFFFF" fill-opacity=".02" '
            f'stroke="{DIM}" stroke-width="1.5" stroke-dasharray="6 5" pointer-events="all"/></a>')


def sr_latch(x, y, kind='nor', color=TXT, link=True):
    """Cross-coupled latch. Inputs S (top) and R (bottom) on the left at x; Q, Q̄ on the right.
    Returns svg, {'S':(x,y), 'R':(x,y), 'Q':(x,y), 'Qn':(x,y)}. With link, a dashed frame opens the SR latch page."""
    g = g_nor if kind == 'nor' else g_nand
    top, ti, to = g(x + 40, y, 2, color=color)
    bot, bi, bo = g(x + 40, y + 90, 2, color=color)
    s = latch_frame(x + 12, y - 42, bo[0] + 42, y + 132, 'srlatch.svg', 'an SR latch') if link else ''
    s += top + bot
    # NOR latch: S goes into the gate that makes Q̄ (top), R into the gate that makes Q (bottom)
    s += wire(f'M{x:g} {ti[0][1]:g}H{ti[0][0]:g}', color)
    s += wire(f'M{x:g} {bi[1][1]:g}H{bi[1][0]:g}', color)
    # cross coupling
    s += wire(f'M{to[0]:g} {to[1]:g}H{to[0] + 18:g}V{y + 40:g}L{x + 22:g} {y + 52:g}V{bi[0][1]:g}H{bi[0][0]:g}', color)
    s += wire(f'M{bo[0]:g} {bo[1]:g}H{bo[0] + 30:g}V{y + 52:g}L{x + 30:g} {y + 38:g}V{ti[1][1]:g}H{ti[1][0]:g}', color)
    s += dot(to[0] + 18, to[1], color, 4) + dot(bo[0] + 30, bo[1], color, 4)
    return s, {'S': (x, ti[0][1]), 'R': (x, bi[1][1]), 'Qn': (to[0] + 18, to[1]), 'Q': (bo[0] + 30, bo[1])}


def dff(x, y, w=130, h=130, pins=('D',), outs=('Q',), pre=False, clr=False, clk=True, color=TXT, title=None, link=True):
    """D flip-flop box, linking to the D flip-flop page. Returns svg and pin dict."""
    s = box(x, y, w, h, color=color)
    p = {}
    n = len(pins)
    for i, name in enumerate(pins):
        py = y + h * (i + 1) / (n + (2 if clk else 1))
        s += mono(x + 10, py + 7, name, 18, TXT)
        p[name] = (x, py)
    if clk:
        cy = y + h - 30
        s += f'<path d="M{x:g} {cy - 10:g}L{x + 14:g} {cy:g}L{x:g} {cy + 10:g}" fill="none" stroke="{TXT}" stroke-width="2"/>'
        p['CLK'] = (x, cy)
    for i, name in enumerate(outs):
        py = y + h * (i + 1) / (len(outs) + 1)
        lab = ov('Q') if name == 'Qn' else name
        s += text(x + w - 12, py + 7, lab, 18, TXT, MONO, 'end')
        p[name] = (x + w, py)
    if pre:
        s += text(x + w / 2, y + 22, ov('PRE'), 16, TXT, MONO, 'middle'); p['PRE'] = (x + w / 2, y)
    if clr:
        s += text(x + w / 2, y + h - 8, ov('CLR'), 16, TXT, MONO, 'middle'); p['CLR'] = (x + w / 2, y + h)
    if title:
        s += mono(x + w / 2, y - 10, title, 18, DIM, 'middle')
    if link:
        s = f'<a class="gl" href="dff.svg"><title>Inside a D flip-flop</title>{s}</a>'
    return s, p


def mux2(x, y, color=TXT, h=110, w=60, labels=('0', '1'), sel_top=False):
    """2:1 multiplexer trapezoid. Returns svg, in0, in1, sel (bottom), out."""
    s = (f'<path d="M{x:g} {y:g}L{x + w:g} {y + 22:g}V{y + h - 22:g}L{x:g} {y + h:g}z" fill="{BOX}" '
         f'stroke="{color}" stroke-width="2.5"/>')
    s += mono(x + 10, y + 34, labels[0], 18, DIM) + mono(x + 10, y + h - 20, labels[1], 18, DIM)
    sel = (x + w / 2, y + 11) if sel_top else (x + w / 2, y + h - 11)
    return glink('mux', s), (x, y + 28), (x, y + h - 26), sel, (x + w, y + h / 2)


def para(x, y, t, width=46, size=22, fill=TXT, lh=1.4, font=SANS):
    """Simple word-wrapped paragraph; **bold** spans in INK. Returns svg, next y."""
    words = t.split(' ')
    lines, cur = [], ''
    plain = lambda s: s.replace('**', '').replace('~', '').replace(WJ, '')
    for wd in words:
        cand = (cur + ' ' + wd).strip()
        if len(plain(cand)) > width and cur:
            lines.append(cur); cur = wd
        else:
            cur = cand
    if cur:
        lines.append(cur)
    out = []
    bold = False
    for i, ln in enumerate(lines):
        parts = ln.split('**')
        spans = ''
        for j, part in enumerate(parts):
            if j > 0:
                bold = not bold
            part = esc(part)
            # ~X~ → overbar
            segs = part.split('~')
            pt = ''.join(ov(sg) if k % 2 else sg for k, sg in enumerate(segs))
            spans += f'<tspan font-weight="700" fill="{INK}">{pt}</tspan>' if bold else pt
        out.append(f'<text x="{x:g}" y="{y + i * size * lh:g}" font-family="{font}" font-size="{size}" fill="{fill}">{spans}</text>')
    return ''.join(out), y + len(lines) * size * lh


def defs():
    m = ''
    for c in (DIM, PINK, BLUE, AMB, TEAL, GREEN, TXT):
        m += (f'<marker id="a-{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" '
              f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>')
    return f'<defs>{m}</defs>'


def _sub_mn(t):
    return re.sub(r'\b(74x\d+|DM9368)\b', lambda k: f'{k.group(1)}{WJ} ({MN[k.group(1)]})', t)


def no_clock_icon(cx, cy, r=19):
    """A clock face struck through: this part has no clock, it just follows its inputs."""
    return (f'<circle cx="{cx:g}" cy="{cy:g}" r="{r}" fill="none" stroke="{AMB}" stroke-width="3"/>'
            f'<path d="M{cx:g} {cy - r + 6:g}V{cy:g}H{cx + r - 8:g}" fill="none" stroke="{AMB}" stroke-width="3" stroke-linecap="round"/>'
            f'<path d="M{cx - r - 3:g} {cy + r + 3:g}L{cx + r + 3:g} {cy - r - 3:g}" stroke="{PINK}" stroke-width="3.5" stroke-linecap="round"/>')


def _cell(t):
    """Table cell text: escaped, ~X~ is an overbar."""
    segs = esc(str(t)).split('~')
    return ''.join(ov(sg) if k % 2 else sg for k, sg in enumerate(segs))


def truth_table(x, y, header, rows, foot=None, size=18):
    """A truth table, top-left at (x, y - 26). 1 is green, 0 red; x, · and words like keeps are dim."""
    CH, RH = size * 0.6, 30
    plain = lambda v: len(str(v).replace('~', ''))
    cw = [max(plain(c) for c in col) * CH + 26 for col in zip(header, *rows)]
    tw = sum(cw)
    th = (len(rows) + 1) * RH + 16
    top = y - 26
    o = [f'<rect x="{x:g}" y="{top:g}" width="{tw:g}" height="{th:g}" rx="8" fill="{BOX}" stroke="#2A3244" stroke-width="2"/>',
         f'<path d="M{x + 8:g} {top + RH + 6:g}H{x + tw - 8:g}" stroke="#2A3244" stroke-width="2"/>']
    VC = {1: GREEN, 0: RED}
    cx = x
    for j, w in enumerate(cw):
        if 0 < j:
            o.append(f'<path d="M{cx:g} {top + 8:g}V{top + th - 8:g}" stroke="#2A3244" stroke-width="1"/>')
        o.append(text(cx + w / 2, y, _cell(header[j]), size, INK, MONO, 'middle', 700))
        for r, row in enumerate(rows):
            v = row[j]
            col = GREEN if v == '1*' else VC.get(v, DIM if str(v) in ('x', '·', '–') or 'keeps' in str(v) else TXT)
            o.append(text(cx + w / 2, y + RH * (r + 1) + 4, _cell(v), size, col, MONO, 'middle', 700 if v in (0, 1) else None))
        cx += w
    y = top + th
    if foot:
        frag, y2 = para(x + 14, y + 26, foot, width=46, size=17, fill=DIM)
        o.append(frag); return ''.join(o), y2
    return ''.join(o), y + 26


def page(title, chips_line, sub, body, notes, W=1920, H=1080, notes_x=1340, back=('../datapath-control.svg', '← whole CPU')):
    """Whole SVG: header, diagram body, notes column, back link."""
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
         f'<rect width="{W}" height="{H}" fill="{BG}"/>', defs(),
         text(60, 72, esc(title), 44, INK, HEAD, weight=700)]
    x = 60
    for item in chips_line:  # list of (prefix, name) or plain strings
        if isinstance(item, str):
            s.append(mono(x + 8, 112, esc(item.strip()), 20, DIM)); x += 12 * len(item.strip()) + 16
        else:
            pre, name = item
            s.append(chip_label(x, 112, name, pre)); x += (len(pre.replace(' ', '')) * 8.5 + 3 if pre else 0) + 24 + 10 * len(str(PINS[name])) + 12 * len(name) + 10 + 11 * len(MN[name]) + 8
    s.append(text(60, 148, esc(sub), 22, DIM))
    s.append(f'<style>a.gl{{cursor:pointer}}a.gl:hover path,a.gl:hover circle,a.gl:hover rect{{stroke:{PINK}}}a.ds{{cursor:pointer}}a.ds:hover text{{fill:{PINK}}}</style>')
    s.append(f'<a href="{back[0]}">' + text(W - 60, 72, back[1], 24, PINK, SANS, 'end', 700) + '</a>')
    s.append(body)
    y = 200
    for t in notes:
        if isinstance(t, str) and t.startswith('```'):  # a code block: monospace lines, spaces kept, ~X~ is an overbar
            lines = t[3:].strip('\n').split('\n')
            # trailing // comments line up in one column (lines too long for it keep two spaces)
            plain = lambda u: len(u.replace('~', ''))
            parts = [ln.partition('//') for ln in lines]
            col = max([plain(c.rstrip()) for c, sep, _ in parts if sep and c.strip()] or [0]) + 2
            lines = [ln if not (sep and c.strip()) else
                     c.rstrip() + ' ' * ((col - plain(c.rstrip())) if col + plain(sep + com) <= 50 else 2) + sep + com
                     for ln, (c, sep, com) in zip(lines, parts)]
            s.append(f'<rect x="{notes_x - 14}" y="{y - 26}" width="{W - 60 - notes_x + 28}" height="{len(lines) * 25 + 22}" rx="8" fill="{BOX}" stroke="#2A3244" stroke-width="2"/>')
            CH = 16 * 0.6   # monospace advance: every piece is placed at its column, so nothing drifts
            for i, ln in enumerate(lines):
                code, sep, com = ln.partition('//')
                pieces, col = [], 0
                for part, colour in ((code, None), (sep + com, DIM)):
                    for k, seg in enumerate(part.split('~')):
                        attrs = (' text-decoration="overline"' if k % 2 else '') + (f' fill="{colour}"' if colour else '')
                        for word in re.split(r'( +)', seg):   # each word at its own column: runs of spaces can render wider
                            if word.strip():
                                t = re.sub(r'\b(74x\d+|DM9368)\b', lambda m: m.group(1) + WJ, word)   # no mnemonics added in code
                                pieces.append(f'<tspan x="{notes_x + col * CH:g}"{attrs}>{esc(t)}</tspan>')
                            col += len(word)
                s.append(f'<text y="{y + i * 25:g}" font-family="{MONO}" font-size="16" fill="{INK}" xml:space="preserve" style="white-space:pre">{"".join(pieces)}</text>')
            y += len(lines) * 25 + 24
            continue
        if isinstance(t, tuple):  # ('table', header, rows, footnote): a truth table, 1 green, 0 red
            frag, y = truth_table(notes_x - 14, y, t[1], t[2], t[3] if len(t) > 3 else None)
            s.append(frag); y += 30
            continue
        if t.startswith('#'):
            s.append(text(notes_x, y, esc(t[1:].strip()), 26, INK, HEAD, weight=700)); y += 40
            continue
        if t.startswith('@clock '):  # a callout: no clock here, it just follows its inputs
            t = _sub_mn(t[7:])
            frag, y2 = para(notes_x + 58, y, t, width=int((W - 60 - notes_x - 58) / 11.2))
            s.append(f'<rect x="{notes_x - 14}" y="{y - 30}" width="{W - 60 - notes_x + 28}" height="{y2 - y + 28}" rx="8" fill="#2A2416" stroke="{AMB}" stroke-width="2"/>')
            s.append(no_clock_icon(notes_x + 20, y - 30 + (y2 - y + 28) / 2))
            s.append(frag); y = y2 + 24
            continue
        t = _sub_mn(t)
        frag, y = para(notes_x, y, t, width=int((W - 60 - notes_x) / 11.2))
        s.append(frag); y += 14
    if y + 30 > H:  # the notes run past the bottom: make the page taller
        H2 = int(y + 30)
        s[0] = s[0].replace(f'0 0 {W} {H}"', f'0 0 {W} {H2}"').replace(f'height="{H}"', f'height="{H2}"')
        s[1] = s[1].replace(f'height="{H}"', f'height="{H2}"')
    s.append('</svg>')
    return add_mnemonics(hop(''.join(s))), y


def num(x, y, n, color=PINK):
    return (f'<circle cx="{x:g}" cy="{y:g}" r="14" fill="{color}"/>'
            + text(x, y + 6, str(n), 17, BG, SANS, 'middle', 700))


def label_in(x, y, t, color=TXT, size=18, gap=8):
    """Net label ending at (x,y) with a short stub: 't ──▶' ."""
    return wire(f'M{x - 26} {y}H{x}', color) + text(x - 26 - gap, y + 6, t, size, color, MONO, 'end', 700)


def comparator(x, y, color=TXT):
    """Op-amp style comparator: + input top, − input bottom, output right."""
    s = f'<path d="M{x:g} {y - 40:g}L{x + 70:g} {y:g}L{x:g} {y + 40:g}z" fill="{BOX}" stroke="{color}" stroke-width="2.5"/>'
    s += mono(x + 6, y - 14, '+', 20, color) + mono(x + 6, y + 26, '−', 20, color)
    return glink('comparator', s), (x, y - 20), (x, y + 20), (x + 70, y)


def resistor(x, y, horizontal=False, label=None, color=TXT):
    if horizontal:
        d = f'M{x} {y}h10' + ''.join(f'l5 {-8 if i % 2 == 0 else 8}' for i in range(0)) + \
            f'l4 -8l8 16l8 -16l8 16l8 -16l4 8h10'
        s = wire(d, color)
        if label: s += mono(x + 30, y - 14, label, 16, DIM, 'middle')
        return s, (x, y), (x + 60, y)
    d = f'M{x} {y}v10l-8 4l16 8l-16 8l16 8l-16 8l8 4v10'
    s = wire(d, color)
    if label: s += mono(x + 14, y + 34, label, 16, DIM)
    return s, (x, y), (x, y + 60)


# ---------------------------------------------------------------- rabbit holes
# How deep each page goes, marked 🐇Ⅰ to 🐇Ⅴ beside its title (drawings, slides, the atlas).
# Keys are the atlas's topic ids; every gate page (modules/gates/...) is Ⅳ.
RH_NUM = ['', 'Ⅰ', 'Ⅱ', 'Ⅲ', 'Ⅳ', 'Ⅴ']
RH_COL = ['', GREEN, BLUE, AMB, RED, PINK]
RH_WHAT = ['', 'RAM and instructions', 'decoding, the controller, the chips', 'gates', 'transistors',
           'the whole loop: an instruction from fetch to execute']
RABBIT = {
    **{f'slide/{s}': 1 for s in ('loop', 'state', 'encoding', 'isa', 'program', 'selfmod', 'emulator')},
    'modules/memory': 1, 'emulator': 1,
    **{f'slide/{s}': 2 for s in ('chips', 'datapath', 'control', 'display', 'buttons')},
    **{f'modules/{m}': 2 for m in ('pc', 'ir', 'areg', 'addrmux', 'amux', 'adder', 'zero', 'buttons', 'display', 'clock',
                                   'control', 'loader', 'programmer', 'eeprom',
                                   'board', 'board-wires', 'board-loader', 'board-loader-wires')},
    'wiring': 2, 'wiring-loader': 2,
    'slide/gates': 3, 'modules/srlatch': 3, 'modules/dlatch': 3, 'modules/dff': 3,
    'slide/verilog': 5, 'slide/execute': 5, 'slide/sim': 5, 'datapath-control': 5,
}


def rabbit(tid):
    """The rabbit hole of a topic id, 1-5, or 0 for none."""
    return 4 if tid.startswith('modules/gates/') else RABBIT.get(tid, 0)


def _title_w(t, size):
    """Rough width of a bold Space Grotesk title."""
    w = 0
    for c in t:
        w += .3 if c in "iljftrI .,:'’()" else .85 if c in 'mwMW' else .7 if c.isupper() or c.isdigit() else .56
    return w * size


def rabbit_mark(svg, tid):
    """Put the 🐇 pill right of the drawing's 44 px title (again, if it is there already)."""
    svg = re.sub(r'<g class="rh">.*?</g>', '', svg)
    n = rabbit(tid)
    m = re.search(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*font-size="44"[^>]*>(.*?)</text>', svg)
    if not n or not m:
        return svg
    x = float(m.group(1)) + _title_w(html.unescape(re.sub(r'<[^>]+>', '', m.group(3))), 44) + 22
    y = float(m.group(2)) - 15
    pill = (f'<g class="rh"><title>Rabbit hole {RH_NUM[n]}: {RH_WHAT[n]}</title>'
            f'<rect x="{x:g}" y="{y - 21:g}" width="92" height="42" rx="21" fill="{BOX}" stroke="{RH_COL[n]}" stroke-width="2.5"/>'
            f'<text x="{x + 46:g}" y="{y + 9:g}" font-family="{SANS}" font-size="25" fill="{INK}" text-anchor="middle">🐇{RH_NUM[n]}</text></g>')
    return svg[:m.end()] + pill + svg[m.end():]
