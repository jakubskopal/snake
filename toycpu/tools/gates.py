"""Transistor-level (CMOS) pages for each gate type.

    python3 gates.py --deck deck [names]
"""
import os, sys, argparse
from modlib import *

_ap = argparse.ArgumentParser()
_ap.add_argument('--deck', required=True)
_ap.add_argument('only', nargs='*')
ARGS = _ap.parse_args()
OUT = os.path.join(ARGS.deck, 'project', 'modules', 'gates')
OFF = '#4A5366'
FS = {'n': 22}
st_ = {'s': None}          # current state: None (plain drawing) or dict of signal values


def on(kind, sig):
    s = st_['s']
    if s is None:
        return None
    v = s[sig]
    return v == 1 if kind == 'N' else v == 0


# In the small pictures every wire is coloured by the level of its net:
# connected to +5 V green, to ground red, to neither (floating) black.
LV = {1: GREEN, 0: RED, 'Z': '#000000', 'M': '#E8C547'}   # M: pulled both ways, sits in between
ANALOG = [False]


def level(net):
    """Level of a net in the current state: 1, 0 or 'Z'."""
    if net == 'VDD':
        return 1
    if net == 'GND':
        return 0
    lv = st_.get('lv') or {}
    if net in lv:
        return lv[net]
    v = st_['s'].get(net, 'Z')
    return v if v in (0, 1) else 'Z'


def ncol(net):
    return LV[level(net)]


def solve():
    """Join nets through the transistors that are on; each group takes the level of what drives it."""
    par = {}

    def f(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    seed = {}
    pulls = []
    for kind, sig, a, b in st_['tr']:
        for n in (a, b):
            if n not in ('VDD', 'GND'):
                f(n)
        if not on(kind, sig):
            continue
        if a in ('VDD', 'GND') or b in ('VDD', 'GND'):   # a rail drives the other end
            rail_, node = (a, b) if a in ('VDD', 'GND') else (b, a)
            pulls.append((node, 1 if rail_ == 'VDD' else 0))
        else:
            par[f(a)] = f(b)
    for node, v in pulls:
        seed.setdefault(f(node), set()).add(v)
    for n in par:
        v = st_['s'].get(n)
        if v in (0, 1):
            seed.setdefault(f(n), set()).add(v)
    lv = {}
    for n in par:
        vs = seed.get(f(n), set())
        assert len(vs) <= 1 or ANALOG[0], (n, vs)    # only an analog circuit may pull a wire both ways
        lv[n] = 'M' if len(vs) > 1 else next(iter(vs)) if vs else 'Z'
    st_['lv'] = lv


def lab(sig):
    return ov(sig[:-1]) if sig.endswith('_') else sig


def mos(x, y, kind, sig, lead=True, show=True, top=None, bot=None):
    """MOSFET centred at x,y: drain (x, y-40) on net top, source (x, y+40) on net bot, gate lead from x-40."""
    o = on(kind, sig)
    base = AMB if kind == 'P' else TEAL
    if o is None:
        c = ct = cb = cg = base
        w, wc = 3, 5
    else:
        if st_.get('tr') is not None:
            st_['tr'].append((kind, sig, top, bot))
        ct, cb, cg = ncol(top), ncol(bot), ncol(sig)
        c = ct if o else OFF       # the channel: the level it passes when on, dim when off
        w, wc = 6, 8
    s = (f'<path d="M{x - 4} {y - 24}V{y + 24}" stroke="{c}" stroke-width="{wc}"/>'
         f'<path d="M{x - 4} {y - 16}H{x}V{y - 40}" fill="none" stroke="{ct}" stroke-width="{w}"/>'
         f'<path d="M{x - 4} {y + 16}H{x}V{y + 40}" fill="none" stroke="{cb}" stroke-width="{w}"/>'
         f'<path d="M{x - 14} {y - 20}V{y + 20}" stroke="{cg}" stroke-width="{w}"/>')
    if kind == 'P':
        s += f'<circle cx="{x - 20}" cy="{y}" r="5" fill="{BG}" stroke="{cg}" stroke-width="{w * .8:g}"/>'
        s += f'<path d="M{x - 40} {y}H{x - 25}" stroke="{cg}" stroke-width="{w}"/>' if lead else ''
    else:
        s += f'<path d="M{x - 40} {y}H{x - 14}" stroke="{cg}" stroke-width="{w}"/>' if lead else ''
    s += text(x + 10, y + 7, kind, FS['n'] - 4, base, MONO, weight=700)
    if sig and show:
        s += text(x - 46, y + 8, lab(sig), FS['n'], TXT, MONO, 'end', 700)
    return s


def W(d, net=None):
    """A wire on net: plain in the big drawing, coloured by level in the small pictures."""
    if st_['s'] is None or net is None:
        return wire(d, TXT, 3)
    return wire(d, ncol(net), 7)


def V(d, sig):
    return W(d, sig)


def D(x, y, net):
    return dot(x, y, TXT if st_['s'] is None else ncol(net), 5 if st_['s'] is None else 9)


def vdd(x, y, w=40):
    return W(f'M{x - w} {y}H{x + w}', 'VDD') + text(x, y - 12, '+5 V', FS['n'] - 4, AMB, MONO, 'middle')


def gnd(x, y):
    return W(f'M{x - 22} {y}H{x + 22}M{x - 14} {y + 9}H{x + 14}M{x - 6} {y + 18}H{x + 6}', 'GND')


def outp(x, y, x2, name='Y'):
    s = W(f'M{x} {y}H{x2}', name) + D(x, y, name) + text(x2 + 10, y + 8, name, FS['n'] + 2, INK, MONO, weight=700)
    v = None if st_['s'] is None else st_['s'][name]
    if v is not None:
        col = LV[v]
        s += (f'<circle cx="{x2 + 46 + FS["n"]}" cy="{y}" r="{FS["n"] + 6}" fill="{col}" stroke="{DIM if v == "Z" else col}" stroke-width="3"/>'
              + text(x2 + 46 + FS["n"], y + FS['n'] * .38, str(v), FS['n'] + 8, INK if v == 'Z' else BG, MONO, 'middle', 700))
    return s


# ---------------------------------------------------------------- building blocks
def inverter(x, yp, yn, insig, outsig, wire_in=True, out_to=None):
    """CMOS inverter: P at yp, N at yn, node at the midpoint. Returns svg, node."""
    ny = (yp + yn) / 2
    s = vdd(x, yp - 90) + W(f'M{x} {yp - 40}V{yp - 90}', 'VDD')
    s += mos(x, yp, 'P', insig, show=not wire_in, top='VDD', bot=outsig) + mos(x, yn, 'N', insig, show=not wire_in, top=outsig, bot='GND')
    s += W(f'M{x} {yp + 40}V{yn - 40}', outsig) + W(f'M{x} {yn + 40}V{yn + 90}', 'GND') + gnd(x, yn + 90)
    return s, (x, ny)


def nand_part(xs, cx, y_p, n_top, sigs, out='Y'):
    """Parallel P's at xs (row y_p), series N's at cx from n_top down. Returns svg, node y, bottom."""
    s = vdd((xs[0] + xs[-1]) / 2, y_p - 90, (xs[-1] - xs[0]) / 2 + 30)
    ny = y_p + 110
    for x, g in zip(xs, sigs):
        s += mos(x, y_p, 'P', g, top='VDD', bot=out) + W(f'M{x} {y_p - 40}V{y_p - 90}', 'VDD') + W(f'M{x} {y_p + 40}V{ny}', out)
    s += W(f'M{xs[0]} {ny}H{xs[-1]}', out)
    y = n_top
    s += W(f'M{cx} {ny}V{y - 40}', out) + D(cx, ny, out)
    up = out
    for i, g in enumerate(sigs):
        dn = 'GND' if i == len(sigs) - 1 else f'_n{i}'
        s += mos(cx, y, 'N', g, top=up, bot=dn)
        if i < len(sigs) - 1:
            s += W(f'M{cx} {y + 40}V{y + 70}', dn)
        up = dn
        y += 110
    s += W(f'M{cx} {y - 70}V{y - 40}', 'GND') + gnd(cx, y - 40)
    return s, ny, y


def nor_part(x, xs, p_top, sigs, out='Y'):
    """Series P's at x from p_top, parallel N's at xs. Returns svg, node y."""
    s = vdd(x, p_top - 90) + W(f'M{x} {p_top - 40}V{p_top - 90}', 'VDD')
    y = p_top
    up = 'VDD'
    for i, g in enumerate(sigs):
        dn = out if i == len(sigs) - 1 else f'_p{i}'
        s += mos(x, y, 'P', g, top=up, bot=dn)
        if i < len(sigs) - 1:
            s += W(f'M{x} {y + 40}V{y + 70}', dn)
        up = dn
        y += 110
    ny = y - 110 + 40 + 60
    s += W(f'M{x} {y - 70}V{ny}', out) + D(x, ny, out) + W(f'M{xs[0]} {ny}H{xs[-1]}', out)
    yn = ny + 90
    for xx, g in zip(xs, sigs):
        s += (mos(xx, yn, 'N', g, top=out, bot='GND') + W(f'M{xx} {ny}V{yn - 40}', out)
              + W(f'M{xx} {yn + 40}V{yn + 80}', 'GND'))
    s += W(f'M{xs[0]} {yn + 80}H{xs[-1]}', 'GND') + W(f'M{x} {yn + 80}V{yn + 100}', 'GND') + gnd(x, yn + 100)
    return s, ny, yn + 130


def feed(xn, yn, x_inv, yp, yn2, label):
    """Wire node (xn, yn) into both gates of an inverter at x_inv."""
    bx = x_inv - 110
    return (W(f'M{xn} {yn}H{bx}V{yp}H{x_inv - 40}M{bx} {yn}V{yn2}H{x_inv - 40}', label) + D(bx, yn, label)
            + text(bx - 10, yn - 12, label, FS['n'] - 2, DIM, MONO, 'end'))


# ---------------------------------------------------------------- the gates
def c_not():
    s, (x, y) = inverter(260, 170, 390, 'A', 'Y')
    s += W(f'M60 {y}H150V170H220M150 {y}V390H220', 'A') + D(150, y, 'A') + text(60, y - 14, 'A', FS['n'] + 2, INK, MONO, weight=700)
    s += outp(x, y, 400)
    return s, 520, 560


def c_nand():
    s, ny, _ = nand_part([160, 380], 270, 170, 390, ['A', 'B'])
    s += outp(380, ny, 470)
    return s, 600, 700


def c_nand3():
    s, ny, _ = nand_part([140, 300, 460], 300, 170, 390, ['A', 'B', 'C'])
    s += outp(460, ny, 560)
    return s, 690, 810


def c_nor():
    s, ny, _ = nor_part(270, [160, 380], 170, ['A', 'B'])
    s += outp(380, ny, 470)
    return s, 600, 740


def c_and():
    s, ny, _ = nand_part([160, 380], 270, 170, 390, ['A', 'B'], 'X')
    t, (x, y) = inverter(680, 170, 390, 'X', 'Y'); s += t
    s += feed(380, ny, 680, 170, 390, 'X')
    s += outp(x, y, 800)
    return s, 930, 700


def c_or():
    s, ny, _ = nor_part(270, [160, 380], 170, ['A', 'B'], 'X')
    t, (x, y) = inverter(680, ny - 110, ny + 110, 'X', 'Y'); s += t
    s += feed(380, ny, 680, ny - 110, ny + 110, 'X')
    s += outp(x, y, 800)
    return s, 930, 740


def c_and4():
    s, ny, _ = nand_part([120, 260, 400, 540], 330, 170, 390, ['A', 'B', 'C', 'D'], 'X')
    t, (x, y) = inverter(860, 170, 390, 'X', 'Y'); s += t
    s += feed(540, ny, 860, 170, 390, 'X')
    s += outp(x, y, 980)
    return s, 1110, 930


def hmos(x, y, kind, sig, gate_up, left, right):
    """Horizontal MOSFET centred at x,y: terminals (x-40, y) on net left and (x+40, y) on net right, gate lead from above or below."""
    # rotate(90) turns the drain (top) to the right, rotate(-90) to the left
    top, bot = (right, left) if gate_up else (left, right)
    inner = mos(x, y, kind, sig, show=False, top=top, bot=bot).replace(f'>{kind}</text>', '></text>')
    rot = 90 if gate_up else -90
    ly = y - 50 if gate_up else y + 50 + FS['n']
    return (f'<g transform="rotate({rot} {x} {y})">{inner}</g>'
            + text(x, ly, lab(sig), FS['n'], TXT, MONO, 'middle', 700)
            + text(x + 26, y + (-12 if gate_up else 26), kind, FS['n'] - 4, AMB if kind == 'P' else TEAL, MONO, weight=700))


def tg(cx, cy, ns, ps, left, right):
    """Transmission gate between (cx-40, cy) on net left and (cx+40, cy) on net right: N above (gate up), P below (gate down)."""
    s = hmos(cx, cy - 50, 'N', ns, True, left, right) + hmos(cx, cy + 50, 'P', ps, False, left, right)
    s += W(f'M{cx - 40} {cy - 50}V{cy + 50}', left) + W(f'M{cx + 40} {cy - 50}V{cy + 50}', right)
    return s


def c_xor():
    LINK['prefix'] = ''
    s = ''
    s += text(40, 136, 'A', FS['n'] + 2, INK, MONO, weight=700) + V('M40 150H340', 'A') + V('M100 150V430H140', 'A') + D(100, 150, 'A')
    g, i, o = g_not(140, 430); s += g
    s += V(f'M{o[0]} 430H340', 'A_') + text(o[0] + 14, 418, ov('A'), FS['n'], TXT, MONO, weight=700)
    s += tg(380, 150, 'B_', 'B', 'A', 'Y') + tg(380, 430, 'B', 'B_', 'A_', 'Y')
    s += V('M420 150H500V430H420', 'Y')
    s += outp(500, 290, 560)
    s += text(40, 596, 'B', FS['n'] + 2, INK, MONO, weight=700) + V('M40 610H140', 'B')
    g, i, o = g_not(140, 610); s += g + V(f'M{o[0]} 610H230', 'B_') + text(240, 618, ov('B'), FS['n'], TXT, MONO, weight=700)
    LINK['prefix'] = 'gates/'
    return s, 700, 660


def c_mux():
    LINK['prefix'] = ''
    s = ''
    s += text(40, 136, 'A', FS['n'] + 2, INK, MONO, weight=700) + V('M40 150H340', 'A')
    s += text(40, 416, 'B', FS['n'] + 2, INK, MONO, weight=700) + V('M40 430H340', 'B')
    s += tg(380, 150, 'S_', 'S', 'A', 'Y') + tg(380, 430, 'S', 'S_', 'B', 'Y')
    s += V('M420 150H500V430H420', 'Y')
    s += outp(500, 290, 560)
    s += text(40, 596, 'S', FS['n'] + 2, INK, MONO, weight=700) + V('M40 610H140', 'S')
    g, i, o = g_not(140, 610); s += g + V(f'M{o[0]} 610H230', 'S_') + text(240, 618, ov('S'), FS['n'], TXT, MONO, weight=700)
    LINK['prefix'] = 'gates/'
    return s, 700, 660


def c_buffer():
    LINK['prefix'] = ''
    s = ''
    x = 560
    s += vdd(x, 60) + W(f'M{x} 110V60', 'VDD')
    s += mos(x, 150, 'P', 'OE_', top='VDD', bot='_u') + W(f'M{x} 190V230', '_u') + mos(x, 270, 'P', 'A_', top='_u', bot='Y') + W(f'M{x} 310V390', 'Y')
    s += mos(x, 430, 'N', 'A_', top='Y', bot='_d') + W(f'M{x} 470V510', '_d') + mos(x, 550, 'N', 'OE', top='_d', bot='GND') + W(f'M{x} 590V630', 'GND') + gnd(x, 630)
    # OE̅ input straight to the top P, and through a NOT to the bottom N
    s += text(40, 136, ov('OE'), FS['n'] + 2, INK, MONO, weight=700) + W('M40 150H320', 'OE_') + W('M100 150V550H160', 'OE_') + D(100, 150, 'OE_')
    g, i, o = g_not(160, 550); s += g + text(o[0] + 10, 538, 'OE', FS['n'] - 2, DIM, MONO)
    # A through a NOT
    s += text(40, 336, 'A', FS['n'] + 2, INK, MONO, weight=700) + W('M40 350H160', 'A')
    g, i, o = g_not(160, 350); s += g + text(o[0] + 10, 338, ov('A'), FS['n'] - 2, DIM, MONO)
    s += outp(x, 350, 680)
    LINK['prefix'] = 'gates/'
    return s, 820, 680


def c_comp():
    """A two-stage CMOS comparator: a differential pair with a current-mirror load, then an inverter."""
    LINK['prefix'] = ''
    s = ''
    xl, xr = 200, 420
    s += vdd((xl + xr) / 2, 60, (xr - xl) / 2 + 30)
    # the current mirror: P3 diode-connected, P4 copies its current
    s += mos(xl, 150, 'P', 'X', show=False, top='VDD', bot='X') + mos(xr, 150, 'P', 'X', show=False, top='VDD', bot='Y')
    s += W(f'M{xl} 110V60', 'VDD') + W(f'M{xr} 110V60', 'VDD')
    s += W(f'M{xl} 190V290', 'X') + W(f'M{xr} 190V290', 'Y')
    s += W(f'M{xl} 240H300V150H{xr - 40}M300 150V105H130V150H{xl - 40}', 'X') + D(xl, 240, 'X') + D(300, 150, 'X')
    s += text(xl + 14, 232, 'X', FS['n'] - 2, DIM, MONO)
    # the differential pair: IN− on the left, IN+ on the right
    s += mos(xl, 330, 'N', 'IN−', top='X', bot='T') + mos(xr, 330, 'N', 'IN+', top='Y', bot='T')
    s += W(f'M{xl} 370V410H{xr}V370', 'T') + text(xl + 14, 402, 'tail', FS['n'] - 4, DIM, MONO)
    # the tail current source, held half on by a bias voltage
    s += mos(310, 450, 'N', 'BIAS', top='T', bot='GND') + W('M310 490V520', 'GND') + gnd(310, 520)
    # the output stage: an inverter makes OUT a clean 0 or 1
    t, (x, y) = inverter(680, 150, 370, 'Y', 'OUT'); s += t
    s += feed(xr, 240, 680, 150, 370, 'Y') + D(xr, 240, 'Y')
    s += outp(x, y, 790, 'OUT')
    LINK['prefix'] = 'gates/'
    return s, 920, 620


def ev(fn, ins):
    return fn(ins)


GATES = {
    'not': dict(c_expr='Y = !A', title='NOT gate (inverter)', chips=[('', '74x04')], c=c_not, ins=['A'],
                f=lambda s: {**s, 'Y': 1 - s['A']},
                sub='Two transistors: the smallest CMOS circuit, and the building block of all the others.',
                notes=['The two transistors share their input. When A is 0 the **P** transistor is on and connects Y to +5 V, so Y = 1. When A is 1 the **N** transistor is on and connects Y to ground, so Y = 0.',
                       'Exactly one of them conducts at any time, so the output is always driven firmly, and no current flows from +5 V to ground except for a moment while A switches.']),
    'nand': dict(c_expr='Y = !(A & B)', title='NAND gate', chips=[('', '74x00')], c=c_nand, ins=['A', 'B'],
                 f=lambda s: {**s, 'Y': 1 - (s['A'] & s['B'])},
                 sub='Two P transistors side by side, two N transistors in a row.',
                 notes=['The two **N** transistors are **in series**: Y reaches ground only if A **and** B are both 1. Then Y = 0.',
                        'The two **P** transistors are **in parallel**: either one, with its input 0, connects Y to +5 V. So Y = 1 unless both inputs are 1.',
                        'NAND is the cheapest useful gate in CMOS (four transistors). AND costs six: NAND plus a NOT.']),
    'nand3': dict(c_expr='Y = !(A & B & C)', title='3-input NAND gate', chips=[('', '74x10')], c=c_nand3, ins=['A', 'B', 'C'],
                  combos=[(1, 1, 1), (0, 1, 1), (1, 0, 1), (0, 0, 0)],
                  tt=[(1, 1, 1, 0), (0, 'x', 'x', 1), ('x', 0, 'x', 1), ('x', 'x', 0, 1)],
                  f=lambda s: {**s, 'Y': 1 - (s['A'] & s['B'] & s['C'])},
                  sub='Three P transistors side by side, three N transistors in a row.',
                  notes=['The NAND idea with three inputs: ground is reached only through **all three** N transistors, so Y = 0 only when A, B and C are all 1.',
                         'Any input at 0 turns its P transistor on and pulls Y to +5 V.',
                         'A 74x74 holds each button press. Inside, it is NAND gates, some with three inputs: the buttons page shows one in its output latch.']),
    'nor': dict(c_expr='Y = !(A | B)', title='NOR gate', chips=[('', '74x02')], c=c_nor, ins=['A', 'B'],
                f=lambda s: {**s, 'Y': 1 - (s['A'] | s['B'])},
                sub='The mirror image of NAND: P transistors in a row, N transistors side by side.',
                notes=['The two **N** transistors are **in parallel**: if A **or** B is 1, Y is pulled to ground, Y = 0.',
                       'The two **P** transistors are **in series**: Y reaches +5 V only when both inputs are 0.',
                       'Two NOR gates feeding each other make the **SR latch** that stores each bit in the memory, the registers and the 555.']),
    'and': dict(c_expr='Y = A & B', title='AND gate', chips=[('', '74x08')], c=c_and, ins=['A', 'B'],
                f=lambda s: {**s, 'X': 1 - (s['A'] & s['B']), 'Y': s['A'] & s['B']},
                sub='A NAND followed by a NOT: six transistors.',
                notes=['CMOS cannot build AND directly: a transistor network pulling up with P’s and down with N’s always inverts. So AND is a **NAND** (left) whose output X goes into a **NOT** (right).',
                       'X = 0 only when A and B are both 1; the inverter turns that into Y = 1.']),
    'or': dict(c_expr='Y = A | B', title='OR gate', chips=['inside the', ('', '74x157'), ' and ', ('', '74x283')], c=c_or, ins=['A', 'B'],
               f=lambda s: {**s, 'X': 1 - (s['A'] | s['B']), 'Y': s['A'] | s['B']},
               sub='A NOR followed by a NOT: six transistors.',
               notes=['Like AND, OR is a NOR gate (left) plus an inverter (right).',
                      'Our CPU has no separate OR chip: OR gates sit inside the multiplexers, the adders and the RAM, and the control logic uses NAND on active-low signals instead, which is the same thing.']),
    'and4': dict(c_expr='Y = A & B & C & D', title='4-input AND gate', chips=[('', '74x21')], c=c_and4, ins=['A', 'B', 'C', 'D'],
                 combos=[(1, 1, 1, 1), (0, 1, 1, 1), (1, 1, 0, 1), (0, 0, 0, 0)],
                 tt=[(1, 1, 1, 1, 1), (0, 'x', 'x', 'x', 0), ('x', 0, 'x', 'x', 0), ('x', 'x', 0, 'x', 0), ('x', 'x', 'x', 0, 0)],
                 f=lambda s: {**s, 'X': 1 - (s['A'] & s['B'] & s['C'] & s['D']), 'Y': s['A'] & s['B'] & s['C'] & s['D']},
                 sub='A 4-input NAND (four P side by side, four N in a row) and a NOT.',
                 notes=['The same idea as the 2-input AND, with four transistors in each network. Ground is reached only through **all four** N transistors in a row, so X = 0 only when every input is 1.',
                        'Any single 0 turns its P transistor on and pulls X back to +5 V. Then the NOT makes Y = 0.',
                        'In the zero detector, the four inputs are the four NOR outputs.']),
    'xor': dict(c_expr='Y = A ^ B', title='XOR gate', chips=[('', '74x86')], c=c_xor, ins=['A', 'B'],
                f=lambda s: {**s, 'A_': 1 - s['A'], 'B_': 1 - s['B'], 'Y': s['A'] ^ s['B']},
                sub='Two switches pick either A or not-A, depending on B.',
                notes=['A **transmission gate** is an N and a P transistor side by side, driven by opposite signals: both on or both off, a switch that passes 0s and 1s alike.',
                       'XOR is a choice: **Y = A when B = 0, and Y = Ā when B = 1**. The top switch passes A while B = 0; the bottom one passes Ā (from a NOT) while B = 1. A second NOT makes B̄ for the switches’ other gates.',
                       'In all 8 transistors. In the adder, XOR flips the bits of m for SUB and makes each sum bit.']),
    'mux': dict(c_expr='Y = (A & !S) | (B & S)', title='2→1 multiplexer', chips=[('', '74x157')], c=c_mux, ins=['S', 'A', 'B'],
                combos=[(0, 0, 1), (0, 1, 0), (1, 0, 1), (1, 1, 0)],
                tt=[(0, 0, 'x', 0), (0, 1, 'x', 1), (1, 'x', 0, 0), (1, 'x', 1, 1)],
                f=lambda s: {**s, 'S_': 1 - s['S'], 'Y': s['B'] if s['S'] else s['A']},
                sub='Two switches: one passes A while S = 0, the other passes B while S = 1.',
                notes=['Each switch is a **transmission gate**, an N and a P transistor side by side with opposite gate signals, so it passes 0s and 1s alike. The NOT makes S̄ for the other gates.',
                       'S = 0: the top switch is on and Y = A. S = 1: the bottom one is on and Y = B. Exactly one is on at a time, so the two inputs never fight.',
                       'This is how a CMOS designer draws it: 6 transistors. The 74x157 datasheet shows the same choice as two ANDs and an OR per bit, **Y = A & !S | B & S**, plus an enable.']),
    'buffer': dict(c_expr='Y = !' + ov('OE') + ' ? A : Z', title='Tri-state buffer', chips=[('', '74x244')], c=c_buffer, ins=['OE_', 'A'],
                   combos=[(0, 0), (0, 1), (1, 0), (1, 1)],
                   f=lambda s: {**s, 'A_': 1 - s['A'], 'OE': 1 - s['OE_'], 'Y': s['A'] if s['OE_'] == 0 else 'Z'},
                   sub='An inverter with an on/off switch above and below it: the output can let go.',
                   notes=['The middle two transistors are an inverter of Ā, so Y = A. Above and below them sit two more switches, driven by ~OE~ and its inverse.',
                          'With ~OE~ = 0 both switches are on and Y follows A. With ~OE~ = 1 both are off: Y is connected to neither +5 V nor ground. This third state is **Z, high impedance**: as if the wire were cut, so something else can drive it.',
                          'That is how the RAM and the 74x244 take turns on the memory’s output node. The RAM’s own output buffer lacks the first NOT, so it inverts.']),
}

GATES['comparator'] = dict(
    title='Comparator', chips=['inside the', ('', '555')], c=c_comp, ins=['IN+', 'IN−'], out='OUT', analog=True,
    combos=[(1, 0), (0, 1)],
    f=lambda s: {**s, 'BIAS': 1, 'X': 1 if s['IN+'] else 0, 'Y': 0 if s['IN+'] else 1, 'OUT': s['IN+']},
    tt=[(1, 0, 1), (0, 1, 0)], tt_note='1 = the higher input',
    c_expr='OUT = (in_plus > in_minus)',
    sub='Which of two voltages is higher? Seven transistors answer with a clean 0 or 1.',
    notes=['A comparator is **analog** inside: IN+ and IN− are any voltages between 0 and 5 V, and OUT says which is higher. In the small pictures the higher input is drawn as 1 and the lower as 0, and the bias as 1. **Yellow** marks a wire pulled both ways at once: current flows straight through and the wire sits in between.',
           'The **tail** transistor, held half on by a bias voltage, lets a fixed current flow. The **differential pair** splits it: most goes through whichever input is higher.',
           'The two P transistors are a **current mirror**: P4 copies the current of P3. When IN− wins, the mirror pulls **Y** up; when IN+ wins, IN+’s transistor pulls Y down.',
           'The inverter turns Y into a clean OUT: 1 when IN+ is higher. The 555 has two of these, comparing the capacitor with ⅓ and ⅔ of the supply.'])

COMMON = ['# Transistors as switches',
          'An **N** transistor (teal) conducts when its gate is 1; a **P** transistor (amber, with the little circle) conducts when its gate is 0. In the small pictures each wire shows its level: green when it connects to +5 V, red to ground, black when it connects to neither and floats. A transistor that is on carries the colour through; one that is off is grey.',
          'Every CMOS gate has P transistors to +5 V and N transistors to ground; for every input exactly one side conducts.',
          '# This gate']
TAIL = ['Drawn as CMOS, the 74HC family. The older 74LS chips do the same logic with bipolar transistors.']


def render(name):
    g = GATES[name]
    FS['n'] = 22
    st_['s'] = None
    body, cw, ch = g['c']()
    # truth table under the drawing: every input combination, or the short form in 'tt' (x = either)
    ins = g['ins']
    if 'tt' in g:
        rows = g['tt']
    else:
        rows = []
        for i in range(2 ** len(ins)):
            cb = tuple(int(b) for b in format(i, f'0{len(ins)}b'))
            rows.append(cb + (g['f'](dict(zip(ins, cb)))[g.get('out', 'Y')],))
    RH = 30
    th = (len(rows) + 1) * RH + 20
    sc = min(600 / cw, (1000 - 200 - th - 90) / ch, 1.25)
    big = f'<g transform="translate({60 + (600 - cw * sc) / 2:.1f} 200) scale({sc:.3f})">{body}</g>'
    cols = [lab(n) for n in ins] + [g.get('out', 'Y')]
    CW = 74
    tw = CW * len(cols)
    tx, ty = 60 + (600 - tw) / 2, 1000 - th
    big += f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th - 10}" rx="8" fill="{BOX}" stroke="#2A3244" stroke-width="2"/>'
    big += f'<path d="M{tx + CW * len(ins)} {ty + 8}V{ty + th - 18}" stroke="#2A3244" stroke-width="2"/>'
    big += f'<path d="M{tx + 8} {ty + RH + 6}H{tx + tw - 8}" stroke="#2A3244" stroke-width="2"/>'
    for j, c in enumerate(cols):
        big += text(tx + CW * j + CW / 2, ty + RH - 2, c, 20, INK, MONO, 'middle', 700)
    VC = {1: GREEN, 0: RED, 'Z': DIM, 'x': DIM}
    for r, row in enumerate(rows):
        for j, v in enumerate(row):
            big += text(tx + CW * j + CW / 2, ty + RH * (r + 2) + 2, str(v), 20, VC.get(v, TXT), MONO, 'middle', 700)
    if 'tt' in g:
        big += text(tx + tw + 16, ty + RH - 2, g.get('tt_note', 'x = 0 or 1'), 17, DIM, MONO)
    big += text(360, ty - 22, g['c_expr'].replace('& ', '&amp; '), 24, INK, MONO, 'middle', 700)
    big += (text(60, 1052, 'P', 18, AMB, MONO, weight=700) + text(78, 1052, ': on when its gate is 0', 18, DIM, MONO)
            + text(400, 1052, 'N', 18, TEAL, MONO, weight=700) + text(418, 1052, ': on when its gate is 1', 18, DIM, MONO))
    combos = g.get('combos') or [tuple(int(b) for b in format(i, f'0{len(g["ins"])}b')) for i in range(2 ** len(g['ins']))]
    cols = 2
    rows = (len(combos) + 1) // 2
    cw2, ch2 = 300, 420
    minis = text(700, 200, 'Every input, and what is on', 22, INK, HEAD, weight=700)
    minis += (wire('M995 193H1019', GREEN, 6) + text(1025, 199, '+5 V', 15, GREEN, MONO, weight=700)
              + wire('M1080 193H1104', RED, 6) + text(1110, 199, 'ground', 15, RED, MONO, weight=700)
              + wire('M1183 193H1207', '#000000', 6) + text(1213, 199, 'floating', 15, DIM, MONO, weight=700))
    ANALOG[0] = bool(g.get('analog'))
    for k, cb in enumerate(combos):
        s0 = dict(zip(g['ins'], cb))
        st_['s'] = g['f'](s0)
        FS['n'] = 40
        st_['tr'], st_['lv'] = [], None
        g['c']()                       # first pass: collect the transistors
        solve()
        st_['tr'] = None
        b2, _, _ = g['c']()
        s2 = min((cw2 - 20) / cw, (ch2 - 70) / ch)
        x0 = 700 + (k % cols) * cw2
        y0 = 220 + (k // cols) * ch2
        minis += f'<rect x="{x0}" y="{y0}" width="{cw2 - 14}" height="{ch2 - 14}" rx="8" fill="{BOX}" stroke="#2A3244" stroke-width="2"/>'
        minis += f'<g transform="translate({x0 + 4} {y0 + 10}) scale({s2:.3f})">{b2}</g>'
        cap = '  '.join(f'{lab(n)}={v}' for n, v in s0.items()) + f'  →  {g.get("out", "Y")}={st_["s"][g.get("out", "Y")]}'
        minis += text(x0 + (cw2 - 14) / 2, y0 + ch2 - 30, cap, 18, INK, MONO, 'middle', 700)
    if ANALOG[0]:
        ly = 220 + rows * ch2 + 20
        minis += wire(f'M700 {ly - 6}H724', LV['M'], 6) + text(732, ly, 'in between: pulled both ways, current flows through', 15, LV['M'], MONO, weight=700)
    st_['s'] = None
    FS['n'] = 22
    notes = COMMON + g['notes'] + TAIL
    svg, y = page(g['title'], g['chips'], g['sub'], big + minis, notes, back=('../../datapath-control.svg', '← whole CPU'))
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, name + '.svg'), 'w').write(rabbit_mark(svg, 'modules/gates/' + name))
    print(name, 'notes end y', round(y))


if __name__ == '__main__':
    for n in (ARGS.only or GATES):
        render(n)
