"""The whole CPU laid out on one perfboard, to scale: where each of its chips goes.

    python3 board.py --deck deck --stage base     # board.svg, board-wires.svg: the CPU alone
    python3 board.py --deck deck --stage loader   # board-loader.svg, board-loader-wires.svg: with the program loader

Writes deck/project/modules/. One hole = 2.54 mm (0.1 inch). The two stages are linked
to each other: the first leaves room for a loader, the second fills it.
"""
import os, re, sys, argparse
sys.path.insert(0, os.path.dirname(__file__))
from modlib import *

ap = argparse.ArgumentParser()
ap.add_argument('--deck', required=True)
ap.add_argument('--stage', choices=('base', 'loader'), default='loader')
ARGS = ap.parse_args()
os.environ['TOYCPU_STAGE'] = ARGS.stage     # before netlist is imported
STEM = 'board' if ARGS.stage == 'base' else 'board-loader'
WIRING = 'wiring.html' if ARGS.stage == 'base' else 'wiring-loader.html'
OUT = os.path.join(ARGS.deck, 'project', 'modules')

NX, NY = 91, 63            # 233 × 160 mm double Eurocard: 91 × 63 holes
P = 13                     # px per hole
OX, OY = 60, 236           # top-left corner of the board
BOARD = '#22332B'
COPPER = '#9C7A3C'
BODY = '#0D0F13'
PIN = '#B8BEC8'

# the deck's colours for chips: amber remembers, teal computes, grey is glue
KIND = {'74x161': AMB, '74x377': AMB, '74x189': AMB, '74x74': AMB, 'DM9368': AMB,
        '74x157': TEAL, '74x283': TEAL, '74x154': TEAL}
PINS_ALL = {'555': 8, '74x00': 14, '74x02': 14, '74x04': 14, '74x08': 14, '74x21': 14, '74x86': 14, '74x74': 14,
            '74x157': 16, '74x283': 16, '74x161': 16, '74x189': 16, 'DM9368': 16, '74x154': 24,
            '74x377': 20, '74x244': 20}


def hx(i):
    return OX + P * (i + .5)


def hy(j):
    return OY + P * (j + .5)


import netlist as N
# each row: +5 V rail, ground rail, chips as (type, role, page, x of pin 1, y of the top pin row, ref)
ROWS = [(v, g, [(*N.CHIPS[r], r) for r in refs]) for v, g, refs in N.ROWS]


def hole_pattern():
    return (f'<defs><pattern id="holes" x="{OX}" y="{OY}" width="{P}" height="{P}" patternUnits="userSpaceOnUse">'
            f'<circle cx="{P / 2}" cy="{P / 2}" r="{P * .34:.2f}" fill="{COPPER}" opacity=".55"/>'
            f'<circle cx="{P / 2}" cy="{P / 2}" r="{P * .15:.2f}" fill="#0A0C0F"/></pattern></defs>')


def chip(t, role, link, x, y, ref, v, g):
    n = PINS_ALL[t]
    half = n // 2
    wide = 6 if t == '74x154' else 3            # 0.6 inch or 0.3 inch between the pin rows
    col = KIND.get(t, DIM)
    x0, x1 = hx(x) - P * .5, hx(x + half - 1) + P * .5
    y0, y1 = hy(y) + P * .3, hy(y + wide) - P * .3
    s = f'<rect x="{x0:g}" y="{y0:g}" width="{x1 - x0:g}" height="{y1 - y0:g}" rx="3" fill="{BODY}" stroke="{col}" stroke-width="2"/>'
    s += f'<path d="M{x0:g} {(y0 + y1) / 2 - 5:g}a5 5 0 0 1 0 10" fill="none" stroke="{col}" stroke-width="2"/>'
    for k in range(half):
        for yy in (y, y + wide):
            s += f'<rect x="{hx(x + k) - 3.5:g}" y="{hy(yy) - 3.5:g}" width="7" height="7" fill="{PIN}"/>'
    s += f'<circle cx="{hx(x) + 1:g}" cy="{y1 - 7:g}" r="2.5" fill="{col}"/>'      # pin 1
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    s += mono(cx, cy - 1 if wide == 3 else cy - 8, t + WJ, 13, INK, 'middle', 700)
    s += text(cx, cy + 13 if wide == 3 else cy + 10, role, 11, col, SANS, 'middle')
    s += text(hx(x) - P * .4, hy(y) - P * .8, ref, 11, INK, MONO, weight=700)          # its U number
    # its 100 nF decoupling capacitor, from the +5 V rail to ground, just left of the chip
    cxp = hx(x) - P * 1.5
    s += (f'<path d="M{cxp:g} {hy(v):g}V{hy(g):g}" stroke="#7E8796" stroke-width="1.5"/>'
          f'<rect x="{cxp - 4:g}" y="{(hy(y) + hy(y + wide)) / 2 - 7:g}" width="8" height="14" rx="3" fill="#C9A23A"/>')
    return f'<a href="{link}.svg">{s}</a>'


# wire colours by what they carry
GROUPS = [('data', AMB, lambda n: re.match(r'(dn?|wd|swd)\d$', n)),
          ('A, adder', TEAL, lambda n: re.match(r'(a|amux|sum|m)\d$', n) or n == 'carry'),
          ('address', BLUE, lambda n: re.match(r'(addr|ma|swa|pc|n|op)\d$', n)),
          ('clock', INK, lambda n: n in ('clk', 'clk_n', 'osc', 'halted_n')),
          ('segments', '#B39DDB', lambda n: n.startswith('DS')),
          ('control', PINK, lambda n: True)]


def group(net):
    return next(c for _n, c, f in GROUPS if f(net))


def wires():
    """Every wire of the wiring list, straight from pin to pin, seen through the board."""
    s = []
    for net, ends in N.NETS.items():
        if len(ends) < 2 or net in ('dis', 'rv', 'thr', 'ctrl'):
            continue
        ch = N.chain(ends)
        c = group(net)
        d = ''.join(f'M{hx(N.pin_xy(*a)[0]):g} {hy(N.pin_xy(*a)[1]):g}L{hx(N.pin_xy(*b)[0]):g} {hy(N.pin_xy(*b)[1]):g}' for a, b in zip(ch, ch[1:]))
        s.append(f'<path d="{d}" stroke="{c}" stroke-width="2" stroke-opacity=".8" fill="none" stroke-linecap="round"/>')
    # inputs tied to a rail: a short green or red stub
    for lvl, ends in N.TIE.items():
        for e in ends:
            x, y = N.pin_xy(*e)
            s.append(f'<circle cx="{hx(x):g}" cy="{hy(y):g}" r="3.5" fill="{GREEN if lvl == "VCC" else RED}"/>')
    return '<g class="wires">' + ''.join(s) + '</g>'


def kind_legend(ly):
    return (f'<rect x="{OX + 400}" y="{ly - 13}" width="26" height="16" rx="3" fill="{BODY}" stroke="{AMB}" stroke-width="2"/>'
            + text(OX + 434, ly, 'remembers', 14, AMB, MONO)
            + f'<rect x="{OX + 540}" y="{ly - 13}" width="26" height="16" rx="3" fill="{BODY}" stroke="{TEAL}" stroke-width="2"/>'
            + text(OX + 574, ly, 'computes', 14, TEAL, MONO)
            + f'<rect x="{OX + 670}" y="{ly - 13}" width="26" height="16" rx="3" fill="{BODY}" stroke="{DIM}" stroke-width="2"/>'
            + text(OX + 704, ly, 'glue', 14, DIM, MONO))


def wire_legend(ly):
    s, x = '', OX + 380
    for name, c, _f in GROUPS:
        s += f'<path d="M{x} {ly - 5}H{x + 22}" stroke="{c}" stroke-width="3" stroke-linecap="round"/>' + text(x + 28, ly, name, 13, c, MONO)
        x += 40 + len(name) * 8
    return s


def toggle(xr, ly, wired):
    """The switch between the two drawings: a pill at the right end of the legend line."""
    label, href = ('hide the wires', f'{STEM}.svg') if wired else ('show the wires', f'{STEM}-wires.svg')
    w = 150
    return (f'<a href="{href}"><rect x="{xr - w}" y="{ly - 20}" width="{w}" height="28" rx="14" fill="{BOX}" stroke="{PINK}" stroke-width="2"/>'
            + text(xr - w / 2, ly - 1, label, 14, PINK, SANS, 'middle', 700) + '</a>')


def rail(j, color, x0=1, x1=NX - 2):
    return f'<path d="M{hx(x0):g} {hy(j):g}H{hx(x1):g}" stroke="{color}" stroke-width="4" stroke-linecap="round"/>'


def button(i, j, name, color):
    x, y = hx(i), hy(j)
    return (f'<rect x="{x - P * .5:g}" y="{y - P * .5:g}" width="{P * 3:g}" height="{P * 3:g}" rx="3" fill="#2A2F38" stroke="{DIM}" stroke-width="1.5"/>'
            f'<circle cx="{x + P:g}" cy="{y + P:g}" r="{P * .9:g}" fill="{color}"/>'
            + text(x + P, y + P * 3.6, name, 13, INK, SANS, 'middle', 700))


def resistor(i, j, label='10k'):
    x, y = hx(i), hy(j)
    return (f'<path d="M{x:g} {y:g}V{hy(j + 4):g}" stroke="#7E8796" stroke-width="1.5"/>'
            f'<rect x="{x - 4:g}" y="{y + P * 1.1:g}" width="8" height="{P * 1.8:g}" rx="3" fill="#C8B79A"/>'
            + text(x + 8, y + P * 2.4, label, 10, DIM, MONO))


def dip(i, j, n, name):
    """A DIP switch of n positions, pins in rows j and j + 3; on is up, towards the chips."""
    x0, x1 = hx(i) - P * .5, hx(i + n - 1) + P * .5
    y0, y1 = hy(j) + P * .3, hy(j + 3) - P * .3
    s = f'<rect x="{x0:g}" y="{y0:g}" width="{x1 - x0:g}" height="{y1 - y0:g}" rx="2" fill="#A8323A" stroke="#D0545C" stroke-width="1.5"/>'
    for k in range(n):
        for yy in (j, j + 3):
            s += f'<rect x="{hx(i + k) - 3.5:g}" y="{hy(yy) - 3.5:g}" width="7" height="7" fill="{PIN}"/>'
        s += (f'<rect x="{hx(i + k) - 4:g}" y="{y0 + 4:g}" width="8" height="14" rx="1.5" fill="#6E1E24"/>'
              f'<rect x="{hx(i + k) - 3:g}" y="{y0 + 5:g}" width="6" height="6" rx="1" fill="#F4F1EA"/>')
    s += text((x0 + x1) / 2, y1 - 3, name, 10, INK, SANS, 'middle', 700)
    return s


def sip(i1, n, j, label):
    """A bussed resistor network standing in one row of holes, pin 1 (marked) at column i1."""
    x0, x1 = hx(i1 - n + 1) - P * .45, hx(i1) + P * .45
    s = f'<rect x="{x0:g}" y="{hy(j) - P * .42:g}" width="{x1 - x0:g}" height="{P * .84:g}" rx="3" fill="#C9A23A"/>'
    s += f'<circle cx="{hx(i1):g}" cy="{hy(j):g}" r="2.2" fill="{BODY}"/>'
    return s + text((x0 + x1) / 2 - P * .5, hy(j) + 4, label, 9.5, BODY, MONO, 'middle', 700)


def toggle_switch(i, j, name):
    """A panel toggle switch: lever up is LOAD."""
    x, y = hx(i), hy(j)
    return (f'<rect x="{x - P * 1.5:g}" y="{y - P * .5:g}" width="{P * 3:g}" height="{P * 3:g}" rx="3" fill="#2A2F38" stroke="{DIM}" stroke-width="1.5"/>'
            f'<circle cx="{x:g}" cy="{y + P:g}" r="{P * .7:g}" fill="#7E8796"/>'
            f'<path d="M{x:g} {y + P:g}V{y - P * .2:g}" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>'
            + text(x, y + P * 3.6, name, 13, INK, SANS, 'middle', 700))


def header(i, j, n, name):
    """A 2-row box header, n pins a row, in rows j and j + 1; the key gap faces the board's edge, pin 1 is bottom left."""
    x0, x1 = hx(i) - P * .9, hx(i + n - 1) + P * .9
    y0, y1 = hy(j) - P * .9, hy(j + 1) + P * .9
    s = f'<rect x="{x0:g}" y="{y0:g}" width="{x1 - x0:g}" height="{y1 - y0:g}" rx="2" fill="#2A2F38" stroke="{PINK}" stroke-width="2"/>'
    xm = (x0 + x1) / 2
    s += f'<rect x="{xm - P:g}" y="{y1 - 4:g}" width="{P * 2:g}" height="4" fill="{BOARD}"/>'
    for k in range(n):
        for yy in (j, j + 1):
            s += f'<rect x="{hx(i + k) - 3.5:g}" y="{hy(yy) - 3.5:g}" width="7" height="7" fill="{PIN}"/>'
    s += f'<path d="M{x0 + 2:g} {y1 - 2:g}l7 0l-7 -7z" fill="{PINK}"/>'
    return s + text(xm, y0 - 5, name, 11, PINK, SANS, 'middle', 700)


def digit(i, j, link):
    """A 0.56 inch 7-segment digit: 5 pins top and bottom, 0.6 inch apart."""
    x0, y0 = hx(i) - P * .5, hy(j) - P * .5
    w, h = P * 5, P * 8
    s = f'<rect x="{x0:g}" y="{y0:g}" width="{w:g}" height="{h:g}" rx="2" fill="#15171B" stroke="{DIM}" stroke-width="1.5"/>'
    # the segments of an 8, lit amber
    sx, sy, sw, sh = x0 + w * .3, y0 + h * .18, w * .42, h * .3
    for d in (f'M{sx} {sy}h{sw}', f'M{sx} {sy + sh}h{sw}', f'M{sx} {sy + 2 * sh}h{sw}',
              f'M{sx} {sy}v{sh}', f'M{sx + sw} {sy}v{sh}', f'M{sx} {sy + sh}v{sh}', f'M{sx + sw} {sy + sh}v{sh}'):
        s += f'<path d="{d}" stroke="{AMB}" stroke-width="5" stroke-linecap="round"/>'
    return f'<a href="{link}.svg">{s}</a>'


def draw(wired):
    b = [hole_pattern()]
    W, H = NX * P, NY * P
    b.append(f'<rect x="{OX - 6}" y="{OY - 6}" width="{W + 12}" height="{H + 12}" rx="10" fill="{BOARD}" stroke="#3B5446" stroke-width="2"/>')
    b.append(f'<rect x="{OX}" y="{OY}" width="{W}" height="{H}" fill="url(#holes)"/>')
    # mounting holes in the corners
    for i, j in ((1, 1), (NX - 2, 1), (1, NY - 2), (NX - 2, NY - 2)):
        b.append(f'<circle cx="{hx(i):g}" cy="{hy(j):g}" r="{P * .9:g}" fill="#0A0C0F" stroke="{COPPER}" stroke-width="2"/>')
    # power: a +5 V rail above each row of chips and a ground rail below it,
    # joined by a +5 V bus down the left edge and a ground bus down the right edge
    vtop, vbot = ROWS[0][0], ROWS[-1][0]
    b.append(f'<path d="M{hx(1):g} {hy(vtop):g}V{hy(60 if N.LOADER else 44):g}" stroke="{GREEN}" stroke-width="4"/>')
    b.append(f'<path d="M{hx(NX - 2):g} {hy(ROWS[0][1]):g}V{hy(55):g}" stroke="{RED}" stroke-width="4"/>')
    for v, g, _ in ROWS[:4]:
        b.append(rail(v, GREEN, 1, NX - 4) + rail(g, RED, 3, NX - 2))
    if N.LOADER:
        # the front: +5 V along row 44 (pull-ups and the loader's chips), ground along row 55,
        # the loader's own ground rail on row 51 joining it, and +5 V for the switches on row 60
        b.append(rail(44, GREEN, 1, 62) + rail(55, RED, 3, NX - 2) + rail(51, RED, 30, 62) + rail(60, GREEN, 1, 46))
        b.append(f'<path d="M{hx(62):g} {hy(51):g}V{hy(55):g}" stroke="{RED}" stroke-width="4"/>')
    else:
        b.append(rail(44, GREEN, 1, 28) + rail(55, RED, 3, NX - 2))
    for v, g, chips in ROWS:
        for c in chips:
            b.append(chip(*c, v, g))
    # clock parts around the 555: speed pot, resistor, timing capacitor
    b.append(f'<a href="clock.svg"><circle cx="{hx(3.5):g}" cy="{hy(6):g}" r="{P * 1.4:g}" fill="#2A3A5A" stroke="{BLUE}" stroke-width="2"/>'
             f'<path d="M{hx(3.5):g} {hy(6):g}l{P * .9:g} {-P * .9:g}" stroke="{INK}" stroke-width="2.5" stroke-linecap="round"/>'
             + text(hx(3.5), hy(9), 'speed', 11, BLUE, SANS, 'middle', 700) + '</a>')
    b.append(f'<circle cx="{hx(13):g}" cy="{hy(9):g}" r="{P * .9:g}" fill="#1D3B57" stroke="{DIM}" stroke-width="1.5"/>'
             + text(hx(13), hy(11) + 2, '10 µF', 10, DIM, MONO, 'middle'))
    b.append(resistor(12, 2, '1k') + resistor(14, 3, '1k'))
    b.append(f'<circle cx="{hx(11):g}" cy="{hy(9.5):g}" r="{P * .6:g}" fill="#C9A23A"/>' + text(hx(10.4), hy(11) + 2, '10n', 10, DIM, MONO, 'middle'))
    # power in, top right, with its bulk capacitor
    b.append(f'<rect x="{hx(80) - P / 2:g}" y="{hy(4) - P / 2:g}" width="{P * 8:g}" height="{P * 5:g}" rx="4" fill="#2A2F38" stroke="{GREEN}" stroke-width="2"/>'
             + text(hx(83.5), hy(6) + 2, '5 V in', 14, INK, SANS, 'middle', 700) + text(hx(83.5), hy(7.5) + 2, 'USB-C', 11, DIM, SANS, 'middle'))
    b.append(f'<circle cx="{hx(77):g}" cy="{hy(6.5):g}" r="{P * 1.3:g}" fill="#1D3B57" stroke="{DIM}" stroke-width="1.5"/>'
             + text(hx(77), hy(9.6), '100 µF', 10, DIM, MONO, 'middle'))
    # the front edge: buttons with their pull-ups, the two digits under their DM9368 drivers
    b.append(f'<a href="buttons.svg">{button(4, 47, "RED", RED)}{resistor(9, 44)}{button(12, 47, "GREEN", GREEN)}{resistor(17, 44)}</a>')
    b.append(f'<a href="control.svg">{button(21, 47, "RESET", "#5A6273")}{resistor(26, 44)}</a>')
    b.append(f'<circle cx="{hx(28):g}" cy="{hy(49):g}" r="{P * .8:g}" fill="#1D3B57" stroke="{DIM}" stroke-width="1.5"/>' + text(hx(28), hy(51) + 2, '1 µF', 10, DIM, MONO, 'middle'))
    b.append(digit(66, 43, 'display') + digit(78, 43, 'display'))
    if N.LOADER:
        # the program loader: the RAM is empty at power-up, so the front panel keys a program in
        pt = lambda r, k: N.PARTS[r][2][k]
        b.append('<a href="loader.svg">'
                 + sip(pt('RN1', '1')[0], 9, 53, '8 × 10k') + sip(pt('RN2', '1')[0], 5, 53, '4×10k')
                 + dip(31, 56, 8, 'DATA  7 … 0') + dip(42, 56, 4, 'ADDR')
                 + button(49, 56, 'WRITE', AMB) + resistor(53, 52)
                 + toggle_switch(57, 56, 'LOAD / RUN') + '</a>')
        # the programmer plugs in beside them and works the same lines
        b.append('<a href="programmer.svg">' + header(N.J1_X, 58, 10, 'PROGRAMMER') + '</a>')
    else:
        # free room: the RAM starts empty, so a real board needs a way to load the program
        fx0, fy0, fx1, fy1 = hx(31) - P / 2, hy(43) - P / 2, hx(61) + P / 2, hy(52) + P / 2
        b.append(f'<rect x="{fx0:g}" y="{fy0:g}" width="{fx1 - fx0:g}" height="{fy1 - fy0:g}" rx="6" fill="none" stroke="{PINK}" stroke-width="2" stroke-dasharray="8 6"/>'
                 + text((fx0 + fx1) / 2, fy0 + 34, 'free: room for a program loader', 16, PINK, SANS, 'middle', 700)
                 + text((fx0 + fx1) / 2, fy0 + 58, 'the RAM is empty at power-up (not designed yet)', 13, DIM, SANS, 'middle'))
    if wired:
        b.append(wires())
    # the wiring list, below the board's left corner
    b.append(f'<a href="../{WIRING}"><rect x="{OX}" y="{OY + H + 26}" width="190" height="30" rx="15" fill="{BOX}" stroke="{PINK}" stroke-width="2"/>'
             + text(OX + 95, OY + H + 46, 'wiring list, pin by pin', 14, PINK, SANS, 'middle', 700) + '</a>')
    # the other stage: the board before the loader, or the next step that adds it
    sl, sh = ('next: add the program loader →', 'board-loader.svg') if not N.LOADER else ('← before the loader', 'board.svg')
    if wired:
        sh = sh.replace('.svg', '-wires.svg')
    sw = 12 + len(sl) * 8.4
    b.append(f'<a href="{sh}"><rect x="{OX + W - sw:g}" y="{OY + H + 66}" width="{sw:g}" height="30" rx="15" fill="{BOX}" stroke="{PINK}" stroke-width="2"/>'
             + text(OX + W - sw / 2, OY + H + 86, sl, 14, PINK, SANS, 'middle', 700) + '</a>')
    # dimensions and a scale bar
    b.append(f'<path d="M{OX + 210} {OY + H + 30}H{OX + W}M{OX + 210} {OY + H + 22}v16M{OX + W} {OY + H + 22}v16" stroke="{DIM}" stroke-width="1.5"/>'
             + mono(OX + W / 2, OY + H + 52, '233 mm · 91 holes', 15, DIM, 'middle'))
    b.append(f'<path d="M{OX + W + 30} {OY}V{OY + H}M{OX + W + 22} {OY}h16M{OX + W + 22} {OY + H}h16" stroke="{DIM}" stroke-width="1.5"/>'
             + f'<text transform="translate({OX + W + 52} {OY + H / 2}) rotate(90)" font-family="{MONO}" font-size="15" fill="{DIM}" text-anchor="middle">160 mm · 63 holes</text>')
    # legend
    ly = OY - 24
    b.append(f'<path d="M{OX} {ly - 5}H{OX + 30}" stroke="{GREEN}" stroke-width="4" stroke-linecap="round"/>'
             + text(OX + 38, ly, '+5 V', 14, GREEN, MONO, weight=700)
             + f'<path d="M{OX + 100} {ly - 5}H{OX + 130}" stroke="{RED}" stroke-width="4" stroke-linecap="round"/>'
             + text(OX + 138, ly, 'ground', 14, RED, MONO, weight=700)
             + f'<rect x="{OX + 225}" y="{ly - 12}" width="8" height="14" rx="3" fill="#C9A23A"/>'
             + text(OX + 240, ly, '100 nF per chip', 14, DIM, MONO)
             + (wire_legend(ly) if wired else kind_legend(ly))
             + toggle(OX + W, ly, wired))
    return ''.join(b)


NOTES = [
    '# The board',
    'A **plated-through perfboard**, 233 × 160 mm, a hole every 2.54 mm. That is “two-sided” at home: parts on top, wires underneath, solder on either side.',
    'Chips sit in **sockets**, notch left. Each row has a **+5 V rail** above and a **ground rail** below, which meets every 74xx chip’s power pins (top left and bottom right). A 100 nF capacitor sits by each chip.',
    '# The wires',
    'Signals are **point-to-point wires** on the back, a few hundred of them. Wire-wrap is the 1970s way: tall-pin sockets, 30 AWG wire, a hand tool, no solder per wire.',
    'Etching a double-sided board at home is not worth it: every via drilled by hand. No soldering at all? About six big breadboards hold the same, as in Ben Eater’s build.',
    '# Beyond the chips',
    f'Sockets, {len(N.CHIPS)} × 100 nF, 100 µF and a USB-C 5 V input; a 100 kΩ pot and 10 µF for the clock; three buttons with 10 kΩ pull-ups; two common-cathode digits (the DM9368 needs no resistors). One family throughout: **74HC** or **74LS**.',
]
if N.LOADER:
    NOTES += ['# The loader',
              'The RAM is empty at power-up. At the front, an 8-way and a 4-way **DIP switch**, a **WRITE** button and a **LOAD / RUN** switch key a program in, cell by cell, through three 74x157 muxes: see the loader’s page.',
              'Beside them, a 20-pin **programmer** header (J1) carries the same lines, plus ~halted~: the programmer, a separate small board with an EEPROM, plugs in there and works the switches for you.']
else:
    NOTES += ['# Next',
              'The RAM is empty at power-up, and this board has no way to fill it: the simulation writes the program straight into the RAM. The next stage adds a **program loader** in the free room at the front.']


def main():
    title = 'The board' if not N.LOADER else 'The board, with the program loader'
    for wired, name, sub in ((False, STEM, 'Where each chip goes on a board you can build at home. Click a chip to open its page.'),
                             (True, STEM + '-wires', 'Every wire of the wiring list, straight from pin to pin, as if you could see through the board.')):
        svg, y = page(title, [f'{len(N.CHIPS)} chips on one perfboard, to scale'], sub, draw(wired), NOTES, H=1150)
        os.makedirs(OUT, exist_ok=True)
        open(os.path.join(OUT, name + '.svg'), 'w').write(rabbit_mark(svg, 'modules/' + name))
        print(name, 'notes end y', round(y))


main()
