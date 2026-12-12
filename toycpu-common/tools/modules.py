"""Gate-level pages for each module of the toy CPU.

    python3 modules.py --variant dec|data1 --deck <variant>/deck [names]

dec is toycpu/ (with DEC, opcode 9); data1 is toycpu-data1/ (no DEC, the
constant 1 at F doubles as HLT). Code under `if DEC:` is the DEC variant's
hardware; everything else is shared.
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(__file__))
from modlib import *

_ap = argparse.ArgumentParser()
_ap.add_argument('--variant', choices=['dec', 'data1'], required=True)
_ap.add_argument('--deck', required=True)
_ap.add_argument('only', nargs='*')
ARGS = _ap.parse_args()
DEC = ARGS.variant == 'dec'
OUT = os.path.join(ARGS.deck, 'project', 'modules')
os.makedirs(OUT, exist_ok=True)
MODS = {}


def module(fn):
    MODS[fn.__name__] = fn
    return fn


def arrow_in(x1, y, x2, label, color=DIM, above=True, size=19):
    return wire(f'M{x1} {y}H{x2}', color, arrow=True) + mono(x1, y - 10 if above else y + 24, label, size, color)


# =============================================================== MEMORY
@module
def memory():
    b = []
    # ---- block view
    b.append(text(60, 200, 'The module', 26, INK, HEAD, weight=700))
    b.append(arrow_in(60, 290, 236, 'address') + wmark(170, 290, 4))
    b.append(box(240, 230, 300, 120, '2 × 74x189', '16 rows × 4 bits each', AMB))
    b.append(wire('M330 178V226', PINK, arrow=True) + text(338, 196, ov('CS'), 20, PINK, MONO, weight=700))
    b.append(wire('M450 178V226', PINK, arrow=True) + text(458, 196, ov('WE'), 20, PINK, MONO, weight=700))
    b.append(wire('M300 410V354', DIM, arrow=True) + mono(110, 432, 'write data from A', 19, DIM) + wmark(300, 382, 8))
    b.append(wire('M540 290H640') + mono(552, 280, ov('O'), 19, DIM) + wmark(600, 290, 8))
    b.append(dot(640, 290))
    if DEC:
        r, r0, r1 = resistor(676, 196, label='8 × 10 kΩ'); b.append(r)
        b.append(wire('M676 256V290') + dot(676, 290) + mono(676, 186, '+5 V', 16, DIM, 'middle'))
    b.append(wire('M640 410V296', DIM, arrow=True) + mono(560, 432, '74x244 from B · buttons', 19, DIM) + wmark(640, 372, 8))
    b.append(wire('M640 290H716', arrow=True))
    b.append(box(720, 250, 220, 80, '2 × 74x04', '8 inverters', TEAL))
    b.append(wire('M940 290H1010', arrow=True) + wmark(975, 290, 8))
    b.append(mono(1016, 284, '→ IR', 19, DIM) + mono(1016, 308, '→ A input mux', 19, DIM) + mono(1016, 332, '→ adder', 19, DIM))

    # ---- one bit, gate level
    b.append(text(60, 500, 'One bit of one row, inside a 74x189', 26, INK, HEAD, weight=700))
    b.append(chip(80, 530, 1035, 500, '74x189', '(one of its 64 cells)'))
    ROW = 568
    # address → row decoder; its row-k output runs along the top lane
    b.append(arrow_in(40, 620, 116, 'address', DIM) + wmark(95, 620, 4, side='down'))
    b.append(box(120, 585, 150, 70, 'row decoder', '4 → 16 rows', TXT, tsize=19))
    b.append(wire(f'M270 620H290V{ROW}H880', AMB) + mono(296, ROW - 8, 'row k (1 when address = k)', 17, AMB))
    # CS̄ / WĒ → cs, we → write, read
    b.append(wire('M40 740H130', PINK) + text(40, 730, ov('CS'), 20, PINK, MONO, weight=700))
    b.append(wire('M40 840H130', PINK) + text(40, 830, ov('WE'), 20, PINK, MONO, weight=700))
    n1, i1, o1 = g_not(130, 740); b.append(n1)
    n2, i2, o2 = g_not(130, 840); b.append(n2)
    gw, iw, ow = g_and(250, 790); b.append(gw)
    b.append(wire(f'M{o1[0]} 740H215V{iw[0][1]}H{iw[0][0]}') + wire(f'M{o2[0]} 840H215V{iw[1][1]}H{iw[1][0]}'))
    b.append(mono(o1[0] + 2, 732, 'cs', 16, DIM) + mono(o2[0] + 2, 862, 'we', 16, DIM))
    gr, ir_, or_ = g_and(250, 930); b.append(gr)
    b.append(wire(f'M200 740V{ir_[0][1]}H{ir_[0][0]}') + dot(200, 740))
    b.append(wire(f'M100 840V{ir_[1][1]}H{ir_[1][0]}') + dot(100, 840))
    b.append(mono(ow[0] + 6, 780, 'write', 17, TXT) + mono(or_[0] + 6, 920, 'read', 17, TXT))
    # load = row · write
    gl, il, ol = g_and(380, 700); b.append(gl)
    b.append(wire(f'M350 {ROW}V{il[0][1]}H{il[0][0]}') + dot(350, ROW, AMB))
    b.append(wire(f'M{ow[0]} {ow[1]}H350V{il[1][1]}H{il[1][0]}'))
    b.append(mono(ol[0] + 2, 690, 'load', 17, TXT))
    # D in from below
    b.append(wire('M40 1000H470') + mono(40, 990, 'D: bit i of A (write data)', 17, DIM))
    gs, is_, os_ = g_and(540, 640); b.append(gs)
    gR, iR, oR = g_and(540, 760); b.append(gR)
    nd, ind, ond = g_not(430, 830); b.append(nd)
    b.append(wire(f'M{ol[0]} {ol[1]}H500V{is_[1][1]}H{is_[1][0]}') + wire(f'M500 {ol[1]}V{iR[0][1]}H{iR[0][0]}') + dot(500, ol[1]))
    b.append(wire(f'M470 1000V900H520V{is_[0][1]}H{is_[0][0]}'.replace('M470 1000V900H520', 'M470 1000V880H410V625H520')))
    b.append(wire(f'M410 830H430') + dot(410, 830))
    b.append(wire(f'M{ond[0]} 830H520V{iR[1][1]}H{iR[1][0]}'))
    b.append(mono(os_[0] + 4, 630, 'S', 18, TXT) + mono(oR[0] + 4, 750, 'R', 18, TXT))
    lt, lp = sr_latch(640, 630); b.append(lt)
    b.append(wire(f'M{os_[0]} {os_[1]}H620V{lp["S"][1]}H{lp["S"][0]}'))
    b.append(wire(f'M{oR[0]} {oR[1]}H620V{lp["R"][1]}H{lp["R"][0]}'))
    b.append(text(720, 800, 'SR latch', 19, AMB, SANS, 'middle', 700) + text(720, 824, 'the stored bit', 17, AMB, SANS, 'middle'))
    b.append(mono(lp['Q'][0] + 4, lp['Q'][1] - 8, 'Q', 18, AMB))
    # read: row · Q → OR (16 rows) → inverting tri-state → Ō
    ga, ia, oa = g_and(860, 740); b.append(ga)
    b.append(wire(f'M{lp["Q"][0]} {lp["Q"][1]}H{ia[1][0]}'.replace(f'H{ia[1][0]}', f'H830V{ia[1][1]}H{ia[1][0]}')))
    b.append(wire(f'M880 {ROW}H840V{ia[0][1]}H{ia[0][0]}'.replace('M880', 'M820')) + dot(820, ROW, AMB))
    go, io, oo = g_or(950, 780); b.append(go)
    b.append(wire(f'M{oa[0]} {oa[1]}H930V{io[0][1]}H{io[0][0]}'))
    b.append(wire(f'M900 {io[1][1]}H{io[1][0]}', DIM, dash='4 4') + mono(860, 836, '15 other rows', 16, DIM))
    gb, ib, ob, eb = g_buf(1035, 780, en_low=False, invert=True); b.append(gb)
    b.append(wire(f'M{oo[0]} {oo[1]}H{ib[0][0]}'))
    b.append(wire(f'M{or_[0]} {or_[1]}H1052V{eb[1]}', TXT, arrow=True))
    b.append(mono(1088, 770, ov('O'), 20, TXT))
    b.append(wire(f'M{ob[0]} 780H1160') + dot(1160, 780))
    b.append(wire('M1160 1000V786', DIM, arrow=True) + mono(1150, 1024, 'from 74x244', 17, DIM, 'middle'))
    gi, ii, oi = g_not(1180, 780, TEAL); b.append(gi)
    b.append(wire(f'M{oi[0]} 780H1300', DIM, arrow=True) + mono(1236, 770, 'data i', 17, DIM))
    b.append(chip(1140, 720, 130, 110, '74x04', '', TEAL))

    notes = [
        '# How it works',
        'Each bit is an **SR latch**: two NOR gates feeding each other. S=1 makes it 1, R=1 makes it 0, and with both 0 it keeps what it had. That loop is the memory.',
        'The **row decoder** lights exactly one of 16 row wires, the one whose number is on the address lines. Only that row’s cells take part.',
        '**Write** (STA): ~CS~ and ~WE~ both low. The selected row gets **load**, and S or R follows D, so the latch takes the bit from A.',
        '**Read**: ~CS~ low, ~WE~ high. The selected row’s bit passes the AND, the OR collects the one active row, and the tri-state buffer drives the ~O~ pin.',
        'The 74x189 gives the bit back **inverted** (~O~), so a 74x04 inverter turns it right way round onto the data lines. Two chips side by side make 8 bits: same address, ~CS~ and ~WE~, bits 0–3 and 4–7.',
        *(['In BTN and DEC, ~CS~ is high and the RAM lets go of ~O~. In BTN the 74x244 drives it; in DEC nothing does, so eight 10 kΩ **pull-ups** hold it at 1 and the data lines read 0.']
          if DEC else ['During BTN, ~CS~ goes high: the buffers let go of ~O~ (high impedance) and the 74x244 drives that node instead, so the buttons reach the data lines through the same inverters.']),
    ]
    return page('Memory', [('2 × ', '74x189'), ' + ', ('2 × ', '74x04')],
                'Sixteen 8-bit cells you can write and read back, addressed by 4 bits.', ''.join(b), notes)


# =============================================================== shared: 74x157 mux
def mux_module(title, chips, sub, a_from, b_from, s_num, s_when, out_to, bits, chip_note):
    b = []
    b.append(text(60, 200, 'The module', 26, INK, HEAD, weight=700))
    b.append(arrow_in(60, 270, 296, f'A: {a_from}') + wmark(270, 270, bits, side='down'))
    b.append(arrow_in(60, 350, 296, f'B: {b_from}') + wmark(270, 350, bits, side='down'))
    b.append(glink('mux', box(300, 230, 240, 160, title.split(' (')[0], chip_note, TEAL, tsize=22)))
    b.append(wire('M420 450V394', PINK, arrow=True) + num(420, 466, s_num) + mono(442, 472, f'{title} select: {s_when}', 19, PINK))
    b.append(wire('M540 310H700', DIM, arrow=True) + mono(552, 300, 'Y', 19, DIM) + wmark(620, 310, bits) + mono(712, 316, out_to, 19, DIM))
    # one bit
    b.append(text(60, 560, 'One bit, inside a 74x157', 26, INK, HEAD, weight=700))
    b.append(chip(80, 590, 1060, 400, '74x157', f'(one of its 4 bits; S and {ov("G")} are shared)'))
    b.append(wire('M40 680H330') + mono(40, 670, 'A i', 18, TXT))
    b.append(wire('M40 880H330') + mono(40, 870, 'B i', 18, TXT))
    b.append(wire('M40 950H140', PINK) + num(30, 950, s_num) + mono(50, 975, f'{title} select', 18, PINK))
    n, i_, o_ = g_not(160, 780, PINK); b.append(n)
    b.append(wire('M140 950V780H160', PINK) + dot(140, 950, PINK))
    b.append(mono(o_[0] + 4, 770, 'S̄', 18, PINK))
    a1, ia1, oa1 = g_and(350, 700); b.append(a1)
    a2, ia2, oa2 = g_and(350, 860); b.append(a2)
    b.append(wire(f'M330 680V{ia1[0][1]}H{ia1[0][0]}') + wire(f'M330 880V{ia2[1][1]}H{ia2[1][0]}'))
    b.append(wire(f'M{o_[0]} 780H300V{ia1[1][1]}H{ia1[1][0]}', PINK))
    b.append(wire(f'M140 950H300V{ia2[0][1]}H{ia2[0][0]}', PINK))
    go, io, oo = g_or(560, 780); b.append(go)
    b.append(wire(f'M{oa1[0]} {oa1[1]}H520V{io[0][1]}H{io[0][0]}') + wire(f'M{oa2[0]} {oa2[1]}H520V{io[1][1]}H{io[1][0]}'))
    b.append(wire(f'M{oo[0]} 780H760', DIM, arrow=True) + mono(780, 786, 'Y i', 20, INK, weight=700))
    b.append(mono(oa1[0] + 8, 690, 'A &amp; !S', 17, DIM) + mono(oa2[0] + 8, 850, 'B &amp; S', 17, DIM))
    # truth table
    tx = 880
    b.append(box(tx, 660, 220, 150, None, None, DIM))
    b.append(mono(tx + 20, 700, 'S   Y', 20, INK, weight=700))
    b.append(mono(tx + 20, 740, '0   A', 20, TXT) + mono(tx + 20, 780, '1   B', 20, TXT))
    b.append(mono(tx + 110, 740, f'({a_from.split()[0]})', 16, DIM) + mono(tx + 110, 780, f'({b_from.split()[0]})', 16, DIM))
    return ''.join(b)


@module
def addrmux():
    body = mux_module('Address mux', None, None, 'PC', 'operand n', 1, 'EXECUTE', '→ memory address', 4, '4 bits')
    notes = ['# How it works',
             'A multiplexer is a switch made of gates: **Y = A & !S | B & S**. When S is 0 the top AND passes A and the bottom one is shut; when S is 1 it is the other way round. The OR joins the two.',
             'Here A is the **PC** and B is the **operand n** from the IR. S is wire ① from Control, which is simply the EXECUTE flip-flop: in FETCH the memory sees the PC, in EXECUTE it sees n.',
             'One 74x157 has four of these bits with a shared S, exactly the 4 address bits we need. Its enable ~G~ is tied to ground, so it is always on.',
             'There is no clock here: the output follows the inputs a few nanoseconds later. Gates compute; only flip-flops and latches remember.']
    return page('Address mux', [('', '74x157')], 'Picks where the memory address comes from: the PC or the operand.', body, notes)


@module
def amux():
    if DEC:
        body = mux_module('A input mux', None, None, 'data lines', 'adder', 7, 'ADD, SUB or DEC', '→ A register', 8, '8 bits')
    else:
        body = mux_module('A input mux', None, None, 'data lines', 'adder', 7, 'ADD or SUB', '→ A register', 8, '8 bits')
    notes = ['# How it works',
             'The same switch as the address mux, **Y = A & !S | B & S**, eight bits wide: two 74x157 chips side by side, each doing 4 bits, with one shared S.',
             *(['A is the **data lines** (a value from memory, or the buttons during BTN). B is the **adder** output. S is wire ⑦ from Control: 1 for ADD, SUB and DEC, 0 otherwise.',
                'So LDA and BTN put the data lines into A, and ADD, SUB and DEC put the adder’s result there. Which one actually gets stored is decided by A’s own load signal ⑧, not by this mux.']
               if DEC else ['A is the **data lines** (a value from memory, or the buttons during BTN). B is the **adder** output. S is wire ⑦ from Control: 1 for ADD and SUB, 0 otherwise.',
                'So LDA and BTN put the data lines into A, and ADD and SUB put the sum there. Which one actually gets stored is decided by A’s own load signal ⑧, not by this mux.']),
             'Both 74x157 enables ~G~ are tied to ground.']
    return page('A input mux', [('2 × ', '74x157')], 'Picks what register A will load: the data lines or the adder.', body, notes)


def latch_inside():
    """'Inside each D latch': heading at y 830, drawing to about y 1060."""
    b = []
    b.append(text(60, 830, 'Inside each D latch', 26, INK, HEAD, weight=700))
    b.append(wire('M60 900H150') + mono(60, 890, 'D', 18, TXT))
    b.append(wire('M60 1000H290', BLUE) + mono(60, 990, 'open', 18, BLUE))
    gs, is_, os_ = g_and(320, 900); b.append(gs)
    gr, ir_, or_ = g_and(320, 1000); b.append(gr)
    nd, ind, ond = g_not(180, 960); b.append(nd)
    b.append(wire(f'M150 900V960H180') + dot(150, 900) + wire(f'M150 900H{is_[0][0]}'))
    b.append(wire(f'M{ond[0]} 960H255V{ir_[0][1]}H{ir_[0][0]}'))
    # open rises at x 310 to the top AND and hops over the not-D wire on its way
    yx = ir_[0][1]
    b.append(wire(f'M290 1000V{yx + 9}a9 9 0 0 0 0 -18V{is_[1][1]}H{is_[1][0]}', BLUE)
             + wire(f'M290 1000V{ir_[1][1]}H{ir_[1][0]}', BLUE) + dot(290, 1000, BLUE))
    lt, lp = sr_latch(440, 880); b.append(lt)
    b.append(wire(f'M{os_[0]} {os_[1]}H420V{lp["S"][1]}H{lp["S"][0]}'))
    b.append(wire(f'M{or_[0]} {or_[1]}H420V{lp["R"][1]}H{lp["R"][0]}'))
    b.append(wire(f'M{lp["Q"][0]} {lp["Q"][1]}H700', DIM, arrow=True) + mono(710, lp['Q'][1] + 6, 'Q', 20, INK, weight=700))
    b.append(mono(os_[0] + 6, os_[1] - 8, 'S', 16, DIM) + mono(or_[0] + 6, or_[1] - 8, 'R', 16, DIM))
    b.append(mono(lp['Qn'][0] + 8, lp['Qn'][1] + 6, ov('Q'), 16, DIM))
    eq = [(880, 'S = D &amp; open'), (910, 'R = !D &amp; open'),
          (948, ov('Q') + ' = !(S | Q)'), (984, 'Q = !(R | ' + ov('Q') + ')')]
    for y, t in eq:
        b.append(mono(800, y, t, 19, TXT))
    b.append(mono(800, 1022, 'Q = D &amp; open | Q &amp; !open', 19, INK, weight=700))
    b.append(mono(800, 1052, 'open = 1: Q = D', 16, DIM) + mono(990, 1052, 'open = 0: Q holds', 16, DIM))
    return ''.join(b)


# =============================================================== shared: 74x377 register
def reg_module(name, d_from, e_num, e_when, q_to, extra_out=''):
    b = []
    b.append(text(60, 200, 'The module', 26, INK, HEAD, weight=700))
    b.append(arrow_in(60, 300, 296, f'D: {d_from}') + wmark(270, 300, 8, side='down'))
    b.append(box(300, 240, 240, 120, '74x377', '8 flip-flops', AMB))
    b.append(wire('M380 178V236', PINK, arrow=True) + num(380, 196, e_num) + text(402, 202, f'{name} load (' + ov('E') + f'): {e_when}', 19, PINK, MONO))
    b.append(wire('M470 420V364', BLUE, arrow=True) + mono(482, 432, 'clk', 19, BLUE, weight=700))
    b.append(wire('M540 300H660', DIM, arrow=True) + mono(552, 290, 'Q', 19, DIM) + wmark(610, 300, 8))
    for i, t in enumerate(q_to):
        b.append(mono(672, 296 + i * 24, t, 19, DIM))
    # one bit
    b.append(text(60, 500, 'One bit: hold or load, then a flip-flop', 26, INK, HEAD, weight=700))
    b.append(chip(80, 530, 1110, 220, '74x377', '(one of its 8 bits)'))
    b.append(wire('M40 590H200') + mono(40, 580, 'D i', 18, TXT))
    mx, i0, i1, sel, mo = mux2(200, 560); b.append(mx)
    b.append(wire(f'M40 720H{sel[0]}V{sel[1]}', PINK, arrow=True) + num(28, 720, e_num) + text(48, 712, f'{name} load (' + ov('E') + ')', 18, PINK, MONO))
    b.append(wire(f'M{mo[0]} {mo[1]}H320') + mono(mo[0] + 8, mo[1] - 8, 'd', 17, DIM))
    m1 = box(320, 570, 200, 90, 'D latch', 'open: clk = 0', TXT, tsize=19); b.append(m1)
    m2 = box(620, 570, 200, 90, 'D latch', 'open: clk = 1', TXT, tsize=19); b.append(m2)
    b.append(wire('M520 615H616', arrow=True))
    b.append(mono(415, 560, 'master', 16, DIM, 'middle') + mono(705, 560, 'slave', 16, DIM, 'middle'))
    b.append(wire('M820 615H1000', arrow=True) + mono(1010, 621, 'Q i', 20, INK, weight=700))
    b.append(wire('M900 615V700H180V' + str(i1[1]) + 'H' + str(i1[0]), DIM) + dot(900, 615))
    b.append(mono(370, 692, 'Q fed back', 16, DIM, 'middle'))
    b.append(wire('M40 770H720V664', BLUE) + wire('M420 770V664', BLUE) + mono(40, 762, 'clk', 18, BLUE, weight=700) + dot(420, 770, BLUE))
    b.append(latch_inside())
    return ''.join(b)


REG_NOTES = [
    'A **flip-flop** stores one bit and changes only at the moment the clock rises. It is two **D latches** in a row. The first (master) is open while clk is 0 and follows d; the second (slave) is open while clk is 1. When clk rises, the master closes on the value it had and the slave passes that value to Q. So Q changes once per tick, never in between.',
    'Each latch is the same **SR latch** as in memory, two NOR gates in a loop, with two AND gates that let D through only while the latch is open.',
    'In front of each flip-flop, a **mux** picks what to store: the new D when ~E~ is low, or its own Q when ~E~ is high. Feeding Q back is how “don’t load this tick” works.',
]


@module
def ir():
    body = reg_module('IR', 'data lines', 6, 'EXECUTE', ['bits 4–7: opcode → Control', 'bits 0–3: n → PC, address mux'])
    notes = ['# How it works'] + REG_NOTES + [
        'For the IR, ~E~ is wire ⑥: the EXECUTE flip-flop itself. It is low in FETCH, so at the end of FETCH the IR loads the instruction; in EXECUTE it holds it.']
    return page('IR: instruction register', [('', '74x377')], 'Holds the instruction being executed: its opcode and its operand n.', body, notes)


@module
def areg():
    if DEC:
        body = reg_module('A', 'A input mux', 8, 'LDA, ADD, SUB, BTN or DEC', ['→ adder', '→ memory (write data)', '→ display', '→ A = 0 ?'])
    else:
        body = reg_module('A', 'A input mux', 8, 'LDA, ADD, SUB or BTN', ['→ adder', '→ memory (write data)', '→ display', '→ A = 0 ?'])
    notes = ['# How it works'] + REG_NOTES + [
        *(['For A, ~E~ is wire ⑧ from Control: low during LDA, ADD, SUB, BTN and DEC. At the end of those instructions A stores whatever the A input mux shows; for every other instruction A keeps its value.']
          if DEC else ['For A, ~E~ is wire ⑧ from Control: low during LDA, ADD, SUB and BTN. At the end of those instructions A stores whatever the A input mux shows; for every other instruction A keeps its value.'])]
    return page('A: the accumulator', [('', '74x377')], 'The one register the program works with.', body, notes)


# =============================================================== PC: 74x161
@module
def pc():
    b = []
    b.append(text(60, 200, 'The module', 26, INK, HEAD, weight=700))
    b.append(arrow_in(60, 290, 276, 'D: operand n from IR') + wmark(250, 290, 4, side='down'))
    b.append(box(280, 230, 240, 120, '74x161', '4-bit counter', AMB))
    b.append(wire('M340 178V226', PINK, arrow=True) + num(340, 196, 2) + text(362, 202, 'PC load (' + ov('LOAD') + '): JMP, JZ if Z', 19, PINK, MONO))
    b.append(wire('M460 410V354', PINK, arrow=True) + num(460, 426, 3) + mono(482, 432, 'PC count (ENP, ENT): FETCH', 19, PINK))
    b.append(wire('M330 410V354', BLUE, arrow=True) + mono(300, 432, 'clk', 19, BLUE, weight=700, anchor='end') )
    b.append(wire('M520 290H640', DIM, arrow=True) + mono(532, 280, 'Q', 19, DIM) + wmark(590, 290, 4) + mono(652, 296, '→ address mux', 19, DIM))
    # all 4 bits
    b.append(text(60, 470, 'All four bits, inside the 74x161', 26, INK, HEAD, weight=700))
    b.append(chip(80, 500, 1100, 550, '74x161'))
    ys = [600, 720, 840, 960]
    BUS_L, BUS_C = 610, 645
    b.append(num(28, ys[0], 3) + mono(48, ys[0] - 10, 'PC count (= c0)', 16, PINK))
    b.append(wire(f'M{BUS_L} 532V{ys[-1] - 50}', PINK) + wire(f'M700 532H{BUS_L}', PINK) + num(714, 532, 2) + text(734, 538, 'PC load (' + ov('LOAD') + ')', 16, PINK, MONO))
    b.append(wire(f'M{BUS_C} 1040V{ys[0] + 15}', BLUE) + wire(f'M300 1040H{BUS_C}', BLUE) + mono(300, 1032, 'clk', 16, BLUE, weight=700))
    for i, y in enumerate(ys):
        gx, ix, ox = g_xor(390, y); b.append(gx)
        if i > 0:
            ga, ia, oa = g_and(240, y); b.append(ga)
            yp = ys[i - 1]
            # c_{i-1}: branch down from the previous carry line
            cc = PINK if i == 1 else DIM   # c0 is the count enable itself
            b.append(wire(f'M310 {yp}V{y - 40}H215V{ia[0][1]}H{ia[0][0]}', cc) + dot(310, yp, cc))
            # Q_{i-1}: from the previous feedback line
            b.append(wire(f'M340 {yp + 56}H205V{ia[1][1]}H{ia[1][0]}') + dot(340, yp + 56))
            b.append(wire(f'M{oa[0]} {y}H{ix[0][0]}'.replace(f'H{ix[0][0]}', f'H370V{ix[0][1]}H{ix[0][0]}')))
            b.append(mono(oa[0] + 2, y - 8, f'c{i}', 15, DIM))
        else:
            b.append(wire(f'M40 {y}H370V{ix[0][1]}H{ix[0][0]}', PINK))
        mx, i0, i1, sel, mo = mux2(530, y - 55, h=110, labels=('D', '+1'), sel_top=True); b.append(mx)
        b.append(wire(f'M{ox[0]} {y}H500V{i1[1]}H{i1[0]}'))
        b.append(wire(f'M480 {i0[1]}H{i0[0]}') + mono(474, i0[1] + 6, f'D{i}', 16, DIM, 'end'))
        b.append(wire(f'M{BUS_L} {y - 50}H{sel[0]}V{sel[1]}', PINK) + (dot(BUS_L, y - 50, PINK) if i < 3 else ''))
        f, p = dff(670, y - 45, 110, 90, pins=('D',), outs=('Q',)); b.append(f)
        b.append(wire(f'M{mo[0]} {y}H630V{p["D"][1]}H670'))
        b.append(wire(f'M{BUS_C} {p["CLK"][1]}H670', BLUE) + dot(BUS_C, p['CLK'][1], BLUE))
        b.append(wire(f'M780 {y}H960', DIM, arrow=True) + mono(970, y + 6, f'Q{i}', 20, INK, weight=700))
        b.append(wire(f'M820 {y}V{y + 56}H340V{ix[1][1]}H{ix[1][0]}') + dot(820, y))
    notes = ['# How it works',
             'Four **flip-flops** hold the number; click one to see what is inside. On every clock tick each one stores its next value.',
             'Counting is **binary +1**: a bit flips when all the bits below it are 1. The AND chain on the left computes exactly that “carry” for each bit, starting from the count enable ③, and the **XOR** flips the bit when its carry is 1.',
             'The **mux** in front of each flip-flop chooses: when ~LOAD~ ② is low, take D (the jump target n) instead of the +1 value.',
             'So in FETCH (③ = 1) the PC steps to the next instruction; in EXECUTE it holds, unless JMP, or JZ with Z = 1, pulls ~LOAD~ low and it jumps.',
             '**ENP and ENT** are the chip’s two count enables: it counts only when both are 1. Two, so 74x161s can be chained into a wider counter: ENT also gates the carry out (RCO), which feeds the next chip’s ENT. One chip is enough for our 4-bit PC, so both are tied to FETCH ③.',
             'The real chip builds this from J-K flip-flops and a few more gates (it also has ~CLR~ for reset), but it computes the same thing.']
    return page('PC: program counter', [('', '74x161')], 'Holds the address of the next instruction, and counts.', ''.join(b), notes)


# =============================================================== D flip-flop
@module
def dff_page():
    b = []
    b.append(text(60, 200, 'What it does', 26, INK, HEAD, weight=700))
    f, p = dff(80, 250, 130, 120, pins=('D',), outs=('Q',), link=False); b.append(f)
    b.append(wire(f'M40 {p["D"][1]}H80') + wire(f'M40 {p["CLK"][1]}H80', BLUE) + mono(36, p['CLK'][1] + 6, 'clk', 16, BLUE, 'end', 700))
    b.append(wire(f'M210 {p["Q"][1]}H270', DIM, arrow=True))
    # timing: Q takes D at each rising clock edge, and holds in between
    X0, P, N = 420, 100, 8
    rows = {'clk': 260, 'D': 330, 'Q': 400}
    def wave(y, pts, color):
        d = f'M{pts[0][0]} {y - 30 * pts[0][1]}'
        for x, v in pts[1:]:
            d += f'H{x}V{y - 30 * v}'
        return wire(d + f'H{X0 + N * P}', color)
    clk = [(X0, 0)] + [(X0 + P // 2 + k * P + h * P // 2, 1 - h) for k in range(N) for h in (0, 1)]
    dch = [(X0, 0), (X0 + 120, 1), (X0 + 330, 0), (X0 + 380, 1), (X0 + 430, 0), (X0 + 610, 1)]
    def dval(x):
        v = 0
        for xx, vv in dch:
            if xx <= x: v = vv
        return v
    q, last = [(X0, 0)], 0
    for k in range(N):
        e = X0 + P // 2 + k * P
        v = dval(e)
        if v != last: q.append((e, v)); last = v
    for name, y in rows.items():
        b.append(mono(X0 - 16, y - 8, name, 18, BLUE if name == 'clk' else INK, 'end', 700))
    b.append(wave(rows['clk'], clk, BLUE) + wave(rows['D'], dch, TXT) + wave(rows['Q'], q, PINK))
    for k in range(N):
        e = X0 + P // 2 + k * P
        b.append(wire(f'M{e} 222V{rows["Q"] + 8}', DIM, w=1, dash='3 5'))
    b.append(mono(X0, 440, 'Q copies D at each rising edge of clk (dotted lines)', 16, DIM)
             + mono(X0, 462, 'and holds in between: the short pulse on D never reaches Q.', 16, DIM))
    # master and slave
    b.append(text(60, 520, 'Two D latches: master and slave', 26, INK, HEAD, weight=700))
    b.append(wire('M40 615H316', arrow=True) + mono(40, 605, 'D', 18, TXT))
    b.append(box(320, 570, 200, 90, 'D latch', 'open: clk = 0', TXT, tsize=19))
    b.append(box(620, 570, 200, 90, 'D latch', 'open: clk = 1', TXT, tsize=19))
    b.append(wire('M520 615H616', arrow=True))
    b.append(mono(415, 560, 'master', 16, DIM, 'middle') + mono(705, 560, 'slave', 16, DIM, 'middle'))
    b.append(wire('M820 615H1000', arrow=True) + mono(1010, 621, 'Q', 20, INK, weight=700))
    b.append(wire('M40 720H720V664', BLUE) + wire('M420 720V664', BLUE) + mono(40, 712, 'clk', 18, BLUE, weight=700) + dot(420, 720, BLUE))
    b.append(mono(40, 752, 'clk = 0: the master follows D, the slave holds Q. clk rises: the master freezes and the slave shows it.', 16, DIM))
    # inside each latch (the same drawing as on the register pages)
    b.append(f'<g transform="translate(0,-20)">{latch_inside()}</g>')
    notes = ['# How it works',
             'A **flip-flop** stores one bit and changes only at the moment the clock rises. Every register in the CPU is a row of them: the PC, IR and A, and the phase and halt bits in Control.',
             'It is two **D latches** in a row. While clk is 0 the first (master) is open and follows D, and the second (slave) is closed and holds Q. When clk rises, the master closes on the value D had at that instant and the slave opens and passes it to Q. So Q changes once per tick, never in between.',
             'Each latch is an **SR latch**, two NOR gates feeding each other, with two AND gates that let D through only while the latch is open. Click a gate to see its transistors.',
             'Real chips differ in detail: the 74x74 is built from NAND gates, and the 74x161 uses J-K flip-flops. They all behave like this one.']
    return page('D flip-flop', [('', '74x74'), ' · also inside ', ('', '74x161'), ', ', ('', '74x377')],
                'Stores one bit, and changes it only when the clock rises.', ''.join(b), notes)


# =============================================================== Adder
@module
def adder():
    b = []
    b.append(text(60, 200, 'The module', 26, INK, HEAD, weight=700))
    b.append(arrow_in(60, 260, 316, 'a: from A') + wmark(270, 260, 8))
    b.append(arrow_in(60, 340, 156, 'm: data') + wmark(130, 340, 8, side='down'))
    b.append(box(160, 300, 150, 80, '2 × 74x86', '8 XOR gates', TEAL, tsize=16))
    b.append(wire('M310 340H316', arrow=True))
    b.append(box(320, 230, 240, 150, '2 × 74x283', '8-bit adder', TEAL, tsize=19))
    if DEC:
        b.append(wire('M235 440V384', PINK, arrow=True) + num(235, 456, 10) + mono(256, 462, 'INV', 19, PINK))
        b.append(wire('M440 440V384', PINK, arrow=True) + num(440, 456, 12) + mono(461, 462, 'carry in', 19, PINK))
    else:
        b.append(wire('M235 440V384', PINK, arrow=True) + wire('M235 440H440V384', PINK, arrow=True) + num(235, 456, 10) + mono(256, 462, 'SUB', 19, PINK))
    b.append(wire('M560 305H680', DIM, arrow=True) + mono(572, 295, 'sum', 19, DIM) + wmark(630, 305, 8) + mono(692, 311, '→ A input mux', 19, DIM))
    # one bit full adder
    b.append(text(60, 530, 'One bit: an XOR, then a full adder', 26, INK, HEAD, weight=700))
    b.append(chip(80, 560, 170, 200, '74x86', '', TEAL))
    b.append(chip(300, 560, 680, 330, '74x283', '(one of its 4 bits)', TEAL))
    b.append(wire('M40 640H120') + mono(40, 630, 'm i', 18, TXT))
    if DEC:
        b.append(wire('M40 720H120', PINK) + num(28, 720, 10) + mono(48, 710, 'INV', 16, PINK))
    else:
        b.append(wire('M40 720H120', PINK) + num(28, 720, 10) + mono(48, 710, 'SUB', 16, PINK))
    gx0, ix0, ox0 = g_xor(130, 680); b.append(gx0)
    b.append(wire(f'M120 640V{ix0[0][1]}H{ix0[0][0]}') + wire(f'M120 720V{ix0[1][1]}H{ix0[1][0]}', PINK))
    b.append(mono(ox0[0] + 6, 670, 'b i', 17, DIM))
    b.append(wire('M40 600H330') + mono(40, 590, 'a i', 18, TXT))
    # p = a ^ b ; s = p ^ c ; cout = a & b | p & c
    gp, ip, op = g_xor(380, 640); b.append(gp)
    b.append(wire(f'M330 600V{ip[0][1]}H{ip[0][0]}') + wire(f'M{ox0[0]} 680H340V{ip[1][1]}H{ip[1][0]}'))
    gs, is_, os_ = g_xor(560, 660); b.append(gs)
    b.append(wire(f'M{op[0]} {op[1]}H{is_[0][0]}'.replace(f'H{is_[0][0]}', f'H520V{is_[0][1]}H{is_[0][0]}')))
    b.append(wire('M40 830H500V' + str(is_[1][1]) + 'H' + str(is_[1][0])) + mono(40, 820, 'carry in', 18, TXT))
    b.append(mono(40, 856, 'bit 0: wire 12' if DEC else 'bit 0: SUB', 15, PINK)
             + mono(40, 878, 'else: bit i−1’s carry out', 15, DIM))
    b.append(wire(f'M{os_[0]} 660H1000', DIM, arrow=True) + mono(1010, 666, 'sum i', 20, INK, weight=700))
    gab, iab, oab = g_and(560, 760); b.append(gab)
    b.append(wire(f'M310 600V{iab[0][1]}H{iab[0][0]}'.replace('M310 600', 'M330 600').replace('V', 'V', 1)) + dot(330, 600))
    b.append(wire(f'M340 680V{iab[1][1]}H{iab[1][0]}') + dot(340, 680))
    gpc, ipc, opc = g_and(560, 830); b.append(gpc)
    b.append(wire(f'M520 {op[1]}V{ipc[0][1]}H{ipc[0][0]}') + dot(520, op[1]))
    b.append(wire(f'M500 {ipc[1][1]}H{ipc[1][0]}') + dot(500, 830))
    gc, ic, oc = g_or(720, 795); b.append(gc)
    b.append(wire(f'M{oab[0]} {oab[1]}H690V{ic[0][1]}H{ic[0][0]}') + wire(f'M{opc[0]} {opc[1]}H690V{ic[1][1]}H{ic[1][0]}'))
    b.append(wire(f'M{oc[0]} 795H1000', DIM, arrow=True) + mono(1010, 801, 'carry out → bit i+1', 18, INK, weight=700))
    b.append(mono(400, 620, 'a ^ b', 15, DIM) + mono(610, 750, 'a &amp; b', 15, DIM) + mono(620, 872, '(a ^ b) &amp; c', 15, DIM))
    # chain strip
    b.append(text(60, 940, 'Eight of them in a chain', 26, INK, HEAD, weight=700))
    x = 60
    for i in range(8):
        bx = 1060 - i * 125
        b.append(box(bx, 970, 100, 56, f'bit {i}', None, TEAL, tsize=18))
        if i < 7:
            b.append(wire(f'M{bx} 998H{bx - 21}', DIM, arrow=True))
    if DEC:
        b.append(wire('M1210 998H1164', PINK, arrow=True) + num(1228, 998, 12) + mono(1248, 1004, 'carry in', 17, PINK))
    else:
        b.append(wire('M1210 998H1164', PINK, arrow=True) + mono(1214, 1004, 'SUB', 17, PINK))
    b.append(mono(1060 - 3 * 125 - 12, 1050, '↑ C4 of the first 74x283 feeds C0 of the second', 16, DIM))
    notes = ['# How it works',
             'A **full adder** adds three bits: a, b and the carry from the bit below. The sum bit is **a ^ b ^ c** (two XORs, ^ is XOR), and it carries when at least two inputs are 1: **a & b | (a ^ b) & c**.',
             'Eight full adders in a chain add two 8-bit numbers. One 74x283 is four of them; two chips make eight, the first one’s carry out feeding the second one’s carry in. (Inside, the chip computes its carries with faster look-ahead logic, but the result is the same.)',
             *(['**Subtraction** reuses the adder: a − m = a + (inverted m) + 1. For SUB, wire ⑩ INV = 1 makes each 74x86 XOR flip its m bit, and ⑫ carry in = 1 gives the + 1.',
                '**DEC** sets ⑩ but not ⑫, and the data lines are 0 then: a + 1111 1111 + 0 = a − 1. For ADD both are 0 and the XORs pass m unchanged.',
                'There is no clock: the sum is always there, a few tens of nanoseconds after a or m change. Only ADD, SUB and DEC let A store it.']
               if DEC else ['**Subtraction** reuses the adder: a − m = a + (inverted m) + 1. With wire ⑩ SUB = 1, each 74x86 XOR flips its m bit, and SUB also goes into the first carry in, giving the + 1. With SUB = 0 the XORs pass m unchanged and it adds.',
                'There is no clock: the sum is always there, a few tens of nanoseconds after a or m change. Only ADD and SUB let A store it.'])]
    if DEC:
        return page('Adder', [('2 × ', '74x283'), ' + ', ('2 × ', '74x86')], 'Always computing a + m; with the inputs flipped and a carry in, a − m or a − 1.', ''.join(b), notes)
    else:
        return page('Adder', [('2 × ', '74x283'), ' + ', ('2 × ', '74x86')], 'Always computing a + m, or a − m when SUB is on.', ''.join(b), notes)


# =============================================================== A = 0 ?
@module
def zero():
    b = []
    b.append(text(60, 200, 'All of it', 26, INK, HEAD, weight=700))
    b.append(chip(140, 240, 300, 720, '74x02', '(all 4 NOR gates)', TEAL))
    b.append(chip(470, 420, 330, 260, '74x21', '(one of its 2 gates)', TEAL))
    outs = []
    for k in range(4):
        y = 330 + k * 170
        g, ins, o = g_nor(220, y); b.append(g)
        for j in range(2):
            bit = 2 * k + j
            b.append(wire(f'M60 {ins[j][1]}H{ins[j][0]}') + mono(60, ins[j][1] - 6, f'a{bit}', 18, TXT))
        outs.append(o)
        b.append(mono(o[0] + 6, y - 10, f'a{2*k}, a{2*k+1} both 0', 15, DIM))
    ga, ia, oa = g_and(560, 550, 4); b.append(ga)
    for k, o in enumerate(outs):
        vx = (515, 495, 495, 515)[k]   # outer pairs turn later, so no two routes cross
        b.append(wire(f'M{o[0]} {o[1]}H{vx}V{ia[k][1]}H{ia[k][0]}'))
    b.append(wire(f'M{oa[0]} 550H980', DIM, arrow=True) + mono(870, 540, 'Z', 24, INK, weight=700) + mono(990, 556, '→ Control (JZ)', 19, DIM))
    b.append(box(880, 700, 300, 190, None, None, DIM))
    b.append(mono(900, 740, 'NOR(x, y) = 1', 20, INK, weight=700) + mono(900, 768, 'only when x = y = 0', 18, TXT))
    b.append(mono(900, 820, 'AND(4 inputs) = 1', 20, INK, weight=700) + mono(900, 848, 'only when all are 1', 18, TXT))
    notes = ['# How it works',
             'Z must be 1 exactly when all eight bits of A are 0.',
             'A **NOR** gate gives 1 only when both its inputs are 0. One 74x02 has four of them, so each checks a pair of bits: a0 and a1, a2 and a3, and so on.',
             'A **4-input AND** gives 1 only when all four NORs say “both zero”. That is Z.',
             'Control uses Z for JZ: wire ② loads the PC only when the instruction is JZ and Z = 1.',
             'No clock: Z follows A continuously. The 74x21 has a second 4-input AND gate that stays unused.']
    return page('A = 0 ? (zero detector)', [('', '74x02'), ' + ', ('', '74x21')], 'One wire that says whether A is zero.', ''.join(b), notes)


# =============================================================== B · buttons
@module
def buttons():
    b = []
    b.append(text(60, 200, 'The RED button, its latch, and the way onto the data lines', 26, INK, HEAD, weight=700))
    # button + pull-up
    b.append(mono(80, 262, '+5 V', 18, DIM))
    r, r0, r1 = resistor(110, 270, label='10 kΩ'); b.append(r)
    b.append(wire('M110 330V380'))
    b.append(dot(110, 380))
    b.append('<circle cx="110" cy="470" r="22" fill="#1E2534" stroke="#C9D1DE" stroke-width="2.5"/>' + mono(110, 476, 'RED', 14, INK, 'middle', 700))
    b.append(wire('M110 380V448') + wire('M110 492V540') + wire('M90 540H130') + wire('M96 548H124') + wire('M103 556H117'))
    b.append(mono(140, 466, 'press', 16, DIM) + mono(140, 486, '→ 0 V', 16, DIM))
    b.append(wire('M110 380H230') + text(150, 370, ov('PRE'), 18, TXT, MONO))
    # NAND SR latch: output stage of the 74x74
    b.append(chip(250, 260, 540, 360, '74x74', '(one of its 2 flip-flops)'))
    t, ti, to = g_nand(420, 340, 2); b.append(t)
    u, ui, uo = g_nand(420, 500, 3); b.append(u)
    b.append(wire(f'M230 380V{ti[0][1]}H{ti[0][0]}'))
    b.append(wire(f'M{to[0]} 340H620', AMB) + mono(630, 346, 'Q = b0 (RED)', 20, AMB, weight=700))
    b.append(text(620, 492, ov('Q'), 20, TXT, MONO, weight=700))
    b.append(wire(f'M{to[0] + 20} 340V420L400 440V{ui[0][1]}H{ui[0][0]}') + dot(to[0] + 20, 340))
    b.append(wire(f'M{uo[0] + 30} 500V440L390 420V{ti[1][1]}H{ti[1][0]}') + dot(uo[0] + 30, 500))
    b.append(wire(f'M300 {ui[1][1]}H{ui[1][0]}') + text(296, ui[1][1] + 6, ov('CLR'), 16, TXT, MONO, 'end'))
    b.append(wire(f'M300 {ui[2][1]}H{ui[2][0]}', PINK))
    b.append(box(270, 560, 150, 46, None, None, PINK))
    b.append(mono(345, 590, 'edge → 0 pulse', 16, PINK, 'middle'))
    b.append(wire(f'M345 560V{ui[2][1] + 0}H{ui[2][0]}'.replace(f'V{ui[2][1] + 0}', f'V{ui[2][1]}'), PINK))
    b.append(wire('M40 640H345V606', PINK) + num(28, 640, 11) + text(48, 632, 'BTN (CLK = ' + ov('BTN') + ', D = 0)', 16, PINK, MONO))
    # 74x244 and node
    g, gi, go, ge = g_buf(900, 500, en_low=True); b.append(g)
    b.append(chip(850, 420, 220, 140, '74x244', '', TEAL))
    b.append(wire(f'M{uo[0]} 500H{gi[0][0]}'))
    b.append(wire(f'M{go[0]} 500H1120') + dot(1120, 500))
    b.append(wire(f'M990 455H{ge[0]}V{ge[1]}', PINK, arrow=True) + num(1004, 455, 11) + text(1024, 462, 'BTN (' + ov('BTN') + ')', 16, PINK, MONO))
    b.append(mono(1090, 540, 'memory’s Ō node:', 16, DIM) + mono(1090, 562, 'its 74x04 inverts,', 16, DIM) + mono(1090, 584, 'data bit 0 = b0', 16, DIM))
    b.append(mono(850, 660, 'bits 2–7: inputs tied to +5 V → data bits 2–7 = 0', 15, DIM))
    # timeline
    b.append(text(60, 740, 'What happens over time', 26, INK, HEAD, weight=700))
    rows = [('button', [(0, 1), (2, 0), (5, 1)]), ('b0 (Q)', [(0, 0), (2, 1), (7.2, 0)]), (ov('BTN'), [(0, 1), (6, 0), (7, 1)])]
    for k, (lab, ev) in enumerate(rows):
        y = 800 + k * 70
        b.append(text(190, y + 6, lab, 18, PINK if k == 2 else (AMB if k == 1 else TXT), MONO, 'end', 700))
        d = ''
        for j, (t0, v) in enumerate(ev):
            t1 = ev[j + 1][0] if j + 1 < len(ev) else 9
            yy = y - 20 if v else y + 20
            x0, x1 = 210 + t0 * 110, 210 + t1 * 110
            d += (f'M{x0} {yy}' if j == 0 else f'V{yy}') + f'H{x1}'
        b.append(wire(d, PINK if k == 2 else (AMB if k == 1 else TXT)))
    b.append(mono(430, 1010, 'press: latch sets', 16, DIM, 'middle') + mono(980, 1010, 'BTN ends: A got b, latch clears', 16, DIM, 'middle'))
    notes = ['# How it works',
             'The output stage of the 74x74 is an **SR latch made of NAND gates**. Its inputs are active low: a 0 on ~PRE~ forces Q = 1, a 0 on the other side forces Q = 0, and with both at 1 it holds.',
             'RED is bit 0 of B, GREEN bit 1; GREEN has the same circuit in the 74x74’s other half. The button pulls ~PRE~ to 0 while pressed, so **a press sets b0 at once**, no clock needed. A resistor holds ~PRE~ at 1 otherwise. Contact bounce does not matter: setting an already set latch changes nothing.',
             'D is tied to 0 and the clock input is ~BTN~ ⑪. When a BTN instruction ends, ~BTN~ rises, and the flip-flop’s edge circuit (four more NANDs, drawn as a box) pulses the reset side: **b0 clears**. A has already stored b on that same clock tick.',
             'A button still held keeps ~PRE~ low, which wins, so it stays set and reads again next time.',
             'During BTN the **74x244** drives ~Q~ onto the memory’s ~O~ node while the RAM lets go of it (~CS~ high). The memory’s 74x04 inverts it, so the data lines carry GREEN in bit 1, RED in bit 0 and zeros above: BTN reads 01 for RED, 02 for GREEN.']
    return page('B · buttons', [('', '74x74'), ' + ', ('', '74x244')], 'Two latches that remember a button press until BTN reads it.', ''.join(b), notes)


# =============================================================== Display
SEG = {0: 0x3F, 1: 0x06, 2: 0x5B, 3: 0x4F, 4: 0x66, 5: 0x6D, 6: 0x7D, 7: 0x07, 8: 0x7F, 9: 0x6F,
       10: 0x77, 11: 0x7C, 12: 0x39, 13: 0x5E, 14: 0x79, 15: 0x71}


def glyph(x, y, v, s=1.0, on=AMB, off='#2A3244'):
    """7-segment digit, top-left at x,y, 40x70 at s=1."""
    w, h, t = 40 * s, 70 * s, 7 * s
    segs = {'a': (x + t, y, w - 2 * t, t), 'b': (x + w - t, y + t, t, h / 2 - 1.5 * t), 'c': (x + w - t, y + h / 2 + t / 2, t, h / 2 - 1.5 * t),
            'd': (x + t, y + h - t, w - 2 * t, t), 'e': (x, y + h / 2 + t / 2, t, h / 2 - 1.5 * t), 'f': (x, y + t, t, h / 2 - 1.5 * t),
            'g': (x + t, y + h / 2 - t / 2, w - 2 * t, t)}
    s_ = ''
    for i, k in enumerate('abcdefg'):
        X, Y, W_, H_ = segs[k]
        s_ += f'<rect x="{X:g}" y="{Y:g}" width="{W_:g}" height="{H_:g}" rx="{t / 3:g}" fill="{on if SEG[v] >> i & 1 else off}"/>'
    return s_


@module
def display():
    b = []
    b.append(text(60, 200, 'One digit', 26, INK, HEAD, weight=700))
    b.append(chip(170, 230, 1080, 400, 'DM9368', '(one per digit)'))
    b.append(wire('M40 300H190') + wmark(150, 300, 4, side='down') + mono(40, 290, 'A bits 0–3', 18, TXT) + mono(40, 360, '(left digit:', 15, DIM) + mono(40, 380, ' bits 4–7)', 15, DIM))
    b.append(box(190, 270, 170, 150, '4 latches', 'D latches', AMB, tsize=20))
    b.append(wire('M275 480V424', PINK, arrow=True) + num(275, 496, 9) + text(296, 502, 'Display latch (' + ov('LE') + ' = ' + ov('DSP') + ')', 17, PINK, MONO))
    b.append(wire('M360 345H420', arrow=True) + wmark(390, 345, 4))
    # decode table
    tx, ty = 430, 280
    b.append(text(tx, ty - 12, 'decoder: which segments light for each value', 17, DIM))
    for v in range(16):
        b.append(mono(tx + 60 + v * 30, ty + 20, '0123456789AbCdEF'[v], 17, INK, 'middle', 700))
    for i, k in enumerate('abcdefg'):
        y = ty + 50 + i * 30
        b.append(mono(tx + 20, y + 6, k, 17, DIM, 'middle'))
        for v in range(16):
            on = SEG[v] >> i & 1
            b.append(f'<circle cx="{tx + 60 + v * 30}" cy="{y}" r="8" fill="{AMB if on else "#2A3244"}"/>')
    for v in range(16):
        b.append(glyph(tx + 51 + v * 30, ty + 262, v, 0.45, off=BOX))
    b.append(wmark(1130, 400, 7) + wire(f'M{tx + 545} 400H1160', AMB, arrow=True) + mono(tx + 560, 390, '7 segment lines,', 15, DIM) + mono(tx + 560, 430, 'constant current', 15, DIM))
    b.append(glyph(1170, 350, 5, 1.2))
    # latch timing
    b.append(text(60, 830, 'Why a latch, and when it closes', 26, INK, HEAD, weight=700))
    rows = [('clk', None), (ov('DSP'), [(0, 1), (2, 0), (4, 1)]), ('shown', None)]
    y = 890
    d = 'M210 910' + ''.join(f'H{210 + k * 110}V{870 if k % 2 == 0 else 910}' for k in range(1, 9)) + 'H1200'
    b.append(text(190, 896, 'clk', 18, BLUE, MONO, 'end', 700) + wire(d, BLUE))
    b.append(text(190, 966, ov('DSP'), 18, PINK, MONO, 'end', 700) + wire('M210 950H430V990H650V950H1200', PINK))
    b.append(text(190, 1036, 'digit', 18, AMB, MONO, 'end', 700))
    b.append(box(210, 1010, 220, 40, None, None, DIM) + mono(320, 1036, 'old value', 16, DIM, 'middle'))
    b.append(box(430, 1010, 770, 40, None, None, AMB) + mono(815, 1036, 'follows A, then holds it', 16, AMB, 'middle'))
    notes = ['# How it works',
             'Each DM9368 is three things in one chip: **4 latches**, a **decoder** and **segment drivers**.',
             'The latches are D latches (an SR latch plus two gates, see the IR page). With ~LE~ low they are open and follow A; with ~LE~ high they hold. ~LE~ is wire ⑨, ~DSP~ itself: low only while a DSP instruction executes, so the digit takes A then and keeps it afterwards, while A goes on changing.',
             'The **decoder** turns 4 bits into 7 segment on/off lines. It is just this table built from gates: for example segment **a** is off only for 1, 4, b and d.',
             'The outputs drive the LED segments with a set current, so no resistors are needed. Two chips, two digits: bits 0–3 on the right, bits 4–7 on the left.',
             'Wiring: common-cathode digits; ~RBI~ is tied high so a leading 0 is shown, as in 05.']
    return page('Display', [('2 × ', 'DM9368')], 'Two hex digits that show A when the program says DSP.', ''.join(b), notes)


# =============================================================== Clock: 555
@module
def clock():
    b = []
    b.append(text(60, 200, 'Inside the 555, wired to tick on its own', 26, INK, HEAD, weight=700))
    b.append(chip(330, 240, 760, 640, '555', '', BLUE))
    b.append(mono(470, 278, '+5 V', 18, DIM, 'middle') + wire('M470 284V300'))
    # divider: 3 × 5k from +5V to GND at x 470
    for k, ry in enumerate((300, 460, 700)):   # the last one sits below TRIG, which crosses a plain wire
        r, r0, r1 = resistor(470, ry, label='5 kΩ'); b.append(r)
        b.append(wire(('M470 360V460', 'M470 520V700', 'M470 760V800')[k]))
    b.append(wire('M450 800H490') + wire('M456 808H484') + wire('M463 816H477'))
    b.append(dot(470, 400) + mono(390, 395, '⅔', 22, INK) + dot(470, 560) + mono(390, 555, '⅓', 22, INK))
    c1, p1, m1, o1 = comparator(600, 420); b.append(c1)
    c2, p2, m2, o2 = comparator(600, 620); b.append(c2)
    b.append(wire(f'M470 400H520V{m1[1]}H{m1[0]}'))
    b.append(wire(f'M470 560H560V{p2[1]}H{p2[0]}'))
    # latch
    lt, lp = sr_latch(780, 440); b.append(lt)
    b.append(wire(f'M{o1[0]} {o1[1]}H760V{lp["R"][1]}H{lp["R"][0]}'.replace('V', 'V', 1)))
    b.append(wire(f'M{o2[0]} {o2[1]}H740V{lp["S"][1]}H{lp["S"][0]}'))
    b.append(mono(o1[0] + 6, o1[1] - 10, 'R', 16, DIM) + mono(o2[0] + 6, o2[1] - 10, 'S', 16, DIM))
    b.append(wire(f'M{lp["Q"][0]} {lp["Q"][1]}H1060', BLUE) + mono(lp['Q'][0] + 6, lp['Q'][1] - 8, 'Q', 18, BLUE))
    # discharge switch from Q̄
    b.append(wire(f'M{lp["Qn"][0]} {lp["Qn"][1]}H960V720', TXT) + box(920, 720, 80, 60, None, None, TXT) + mono(960, 756, 'switch', 15, TXT, 'middle'))
    # external pins
    b.append(wire(f'M1060 {lp["Q"][1]}H1240', BLUE, arrow=True) + mono(1100, lp['Q'][1] - 10, 'OUT', 18, BLUE, weight=700) + mono(1100, lp['Q'][1] + 24, '→ Control: clk', 16, DIM))
    # external R1, R2, C on the left
    b.append(mono(120, 280, '+5 V', 18, DIM))
    r, a, z = resistor(160, 290, label='R1 1 kΩ'); b.append(r)
    b.append(wire('M160 350V380H300V850H1020V750H1000') + dot(160, 380) + mono(180, 374, 'DIS', 16, DIM))
    r, a, z = resistor(160, 380, label='R2 68 kΩ'); b.append(r)
    b.append(wire(f'M160 440V450H540V{p1[1]}H{p1[0]}') + dot(160, 450))
    b.append(wire(f'M160 450V640H600') + dot(160, 640) + mono(180, 444, 'THR', 16, DIM) + mono(180, 634, 'TRIG', 16, DIM))
    b.append(wire('M160 640V700') + wire('M130 700H190') + wire('M130 712H190') + wire('M160 712V760') + mono(200, 712, 'C 10 µF', 16, DIM))
    b.append(wire('M140 760H180') + wire('M148 768H172'))
    b.append(wire('M960 780V820') + wire('M945 820H975'))
    b.append(text(60, 930, 'The capacitor voltage, and OUT', 26, INK, HEAD, weight=700))
    d = 'M200 1010' + ''.join(f'L{200 + 120 * k + 90} 960L{200 + 120 * k + 120} 1010' for k in range(7))
    b.append(wire('M200 960H1060', DIM, dash='4 4') + wire('M200 1010H1060', DIM, dash='4 4') + mono(1070, 966, '⅔', 18, DIM) + mono(1070, 1016, '⅓', 18, DIM))
    b.append(wire(d, TXT) + text(190, 990, 'C', 18, TXT, MONO, 'end', 700))
    d2 = 'M200 1060' + ''.join(f'V1040H{200 + 120 * k + 90}V1060H{200 + 120 * k + 120}' for k in range(7))
    b.append(wire(d2, BLUE) + text(190, 1056, 'OUT', 18, BLUE, MONO, 'end', 700))
    notes = ['# How it works',
             'Three equal resistors split 5 V into **⅓ and ⅔**. Two **comparators** watch the capacitor: one says “above ⅔”, the other “below ⅓”.',
             'They drive an **SR latch**: below ⅓ sets it (OUT goes high), above ⅔ resets it (OUT goes low). In between, the latch holds, which is what makes it oscillate instead of settling in the middle.',
             'While OUT is high, the capacitor **charges** through R1 and R2. When it reaches ⅔, the latch resets, the discharge switch closes, and it **drains** through R2 until it falls to ⅓. Then again, for ever.',
             'Tick rate ≈ 1.44 / ((R1 + 2·R2)·C) ≈ **1 Hz** with these parts: slow enough to watch the display. A smaller C makes it faster.',
             'In Control, one NAND gate combines OUT with the halt flip-flop: after HLT the clock stops.']
    return page('Clock', [('', '555')], 'A timer chip wired as an oscillator: the heartbeat.', ''.join(b), notes)


# =============================================================== Control
def tag(x, y, name):
    return mono(x, y, name, 14, DIM)


def out_num(x0, y, x1, n, label):
    return wire(f'M{x0} {y}H{x1}', PINK, arrow=True) + num(x1 + 18, y, n) + text(x1 + 38, y + 6, label, 17, PINK, MONO)


@module
def control():
    b = []
    b.append(text(60, 200, 'Clock and phase', 26, INK, HEAD, weight=700))
    b.append(chip(80, 250, 480, 230, '74x74', '(both flip-flops)'))
    hf, hp = dff(110, 310, 140, 130, pins=('D',), outs=('Q', 'Qn'), pre=True, clr=True, clk=False, title=None); b.append(hf)
    pf, pp = dff(380, 310, 140, 130, pins=('D',), outs=('Q', 'Qn'), clr=True, title=None); b.append(pf)
    b.append(mono(120, 334, 'halt', 16, DIM) + mono(390, 334, 'phase', 16, DIM))
    b.append(label_in(110, hp['D'][1], '1'))
    # HLT̄ → PRE̅
    b.append(wire(f'M{hp["PRE"][0]} 268V{hp["PRE"][1]}', PINK, arrow=True) + text(hp['PRE'][0] + 10, 282, ov('HLT'), 16, PINK, MONO))
    # reset
    b.append(wire(f'M{hp["CLR"][0]} {hp["CLR"][1]}V495H{pp["CLR"][0]}V{pp["CLR"][1]}') + text(hp['CLR'][0] - 6, 501, ov('reset'), 16, TXT, MONO, 'end'))
    # phase toggles: D ← Q̄
    b.append(wire(f'M{pp["Qn"][0]} {pp["Qn"][1]}H550V290H360V{pp["D"][1]}H{pp["D"][0]}') + dot(550, pp['Qn'][1]))
    # clock gate
    n1, i1, o1 = g_nand(310, 560); b.append(n1 + tag(310, 530, '74x00'))
    b.append(wire(f'M{hp["Qn"][0]} {hp["Qn"][1]}H280V{i1[0][1]}H{i1[0][0]}') + text(288, 470, ov('halted'), 15, DIM, MONO))
    b.append(label_in(i1[1][0], i1[1][1], '555 OUT', BLUE))
    n2, i2, o2 = g_not(430, 560, BLUE); b.append(n2 + tag(430, 534, '74x04'))
    b.append(wire(f'M{o1[0]} 560H430', BLUE) + dot(400, 560, BLUE) + text(396, 588, ov('clk'), 16, BLUE, MONO, 'end', 700))
    b.append(wire(f'M{o2[0]} 560H500V515H350V{pp["CLK"][1]}H{pp["CLK"][0]}', BLUE) + dot(500, 560, BLUE))
    b.append(wire(f'M500 560H640', BLUE, arrow=True) + mono(650, 566, 'clk → PC, IR, A', 17, BLUE, weight=700))
    b.append(wire('M400 560V600H640', BLUE, arrow=True) + text(650, 606, ov('clk') + ' → memory, ⑤', 17, BLUE, MONO, weight=700))
    # phase outputs
    b.append(wire(f'M{pp["Q"][0]} {pp["Q"][1]}H640', PINK, arrow=True) + mono(650, pp['Q'][1] + 6, 'EXECUTE', 17, PINK, weight=700) + num(760, pp['Q'][1], 1) + num(792, pp['Q'][1], 6))
    b.append(wire(f'M550 {pp["Qn"][1]}H640', PINK, arrow=True) + mono(650, pp['Qn'][1] + 6, 'FETCH', 17, PINK, weight=700) + num(728, pp['Qn'][1], 3))
    # decoder
    dx, dy = 900, 230
    b.append(box(dx, dy, 150, 330, None, None, AMB))
    b.append(mono(dx, dy - 12, '74x154', 18, INK, weight=700))
    b.append(label_in(dx, 290, 'opcode') + wmark(dx - 14, 290, 4))
    b.append(text(dx + 8, 296, 'A', 15, TXT, MONO))
    b.append(label_in(dx, 390, 'FETCH', PINK) + text(dx + 8, 396, ov('G1'), 15, TXT, MONO))
    b.append(label_in(dx, 430, 'GND') + text(dx + 8, 436, ov('G2'), 15, TXT, MONO))
    if DEC:
        names = ['HLT', 'LDA', 'ADD', 'SUB', 'STA', 'BTN', 'JMP', 'JZ', 'DSP', 'DEC']
    else:
        names = ['HLT', 'LDA', 'ADD', 'SUB', 'STA', 'BTN', 'JMP', 'JZ', 'DSP']
    for i, nm in enumerate(names):
        y = dy + 50 + i * 30
        b.append(text(dx + 142, y + 5, str(i), 14, DIM, MONO, 'end'))
        b.append(wire(f'M{dx + 150} {y}H{dx + 180}') + text(dx + 188, y + 6, ov(nm), 17, INK, MONO, weight=700))
    if DEC:
        b.append(mono(dx + 150 + 38, dy + 50 + 10 * 30 + 6, 'A–F: unused', 15, DIM))
    else:
        b.append(mono(dx + 150 + 38, dy + 50 + 9 * 30 + 6, '9–F: unused', 15, DIM))
    # gates
    b.append(text(60, 650, 'The gates: one output wire each', 26, INK, HEAD, weight=700))
    # ② PC LOAD̄ = AND(JMP̄, NAND(JZ, Z))
    g, i, o = g_not(190, 706); b.append(g + tag(190, 682, '74x04') + label_in(190, 706, ov('JZ')))
    g, j, p = g_nand(320, 720); b.append(g + tag(320, 690, '74x00'))
    b.append(wire(f'M{o[0]} 706H{j[0][0]}') + label_in(j[1][0], j[1][1], 'Z'))
    g, k, q = g_and(480, 734); b.append(g + tag(480, 704, '74x08'))
    b.append(wire(f'M{p[0]} 720H455V{k[0][1]}H{k[0][0]}') + label_in(k[1][0], k[1][1], ov('JMP')))
    b.append(out_num(q[0], 734, 560, 2, 'PC load (' + ov('LOAD') + ')'))
    if DEC:
        # ④ CS̄ = NAND(BTN̄, DEC̄): RAM off in BTN and DEC
        g, j, p = g_nand(320, 820); b.append(g + tag(320, 790, '74x00'))
        b.append(label_in(j[0][0], j[0][1], ov('BTN')) + label_in(j[1][0], j[1][1], ov('DEC')))
        b.append(out_num(p[0], 820, 560, 4, 'RAM chip select (' + ov('CS') + ')'))
    else:
        # ④ CS̄ = NOT BTN̄
        g, i, o = g_not(320, 820); b.append(g + tag(320, 796, '74x04') + label_in(320, 820, ov('BTN')))
        b.append(out_num(o[0], 820, 560, 4, 'RAM chip select (' + ov('CS') + ')'))
    # ⑤ WE̅ = NAND(STA, clk̅)
    if DEC:
        g, i, o = g_not(240, 906); b.append(g + tag(240, 882, '74x04') + label_in(240, 906, ov('STA')))
        g, j, p = g_nand(380, 920); b.append(g + tag(380, 890, '74x00'))
        b.append(wire(f'M{o[0]} 906H{j[0][0]}') + label_in(j[1][0], j[1][1], ov('clk'), BLUE))
        b.append(out_num(p[0], 920, 560, 5, 'RAM write (' + ov('WE') + ')'))
        # ⑩ INV = NAND3(SUB̄, DEC̄, 1)
        g, j, p = g_nand(320, 1010, n=3); b.append(g + tag(320, 970, '74x10'))
        b.append(label_in(j[0][0], j[0][1], ov('SUB')) + label_in(j[1][0], j[1][1], ov('DEC')) + label_in(j[2][0], j[2][1], '1'))
        b.append(out_num(p[0], 1010, 560, 10, 'INV'))
        # ⑫ carry in = NOT SUB̄
        g, i, o = g_not(320, 1090); b.append(g + tag(320, 1066, '74x04') + label_in(320, 1090, ov('SUB')))
        b.append(out_num(o[0], 1090, 560, 12, 'carry in'))
        # ⑦ = NAND3(ADD̄, SUB̄, DEC̄)
    else:
        g, i, o = g_not(240, 886); b.append(g + tag(240, 862, '74x04') + label_in(240, 886, ov('STA')))
        g, j, p = g_nand(380, 900); b.append(g + tag(380, 870, '74x00'))
        b.append(wire(f'M{o[0]} 886H{j[0][0]}') + label_in(j[1][0], j[1][1], ov('clk'), BLUE))
        b.append(out_num(p[0], 900, 560, 5, 'RAM write (' + ov('WE') + ')'))
        # ⑩ SUB = NOT SUB̄
        g, i, o = g_not(320, 990); b.append(g + tag(320, 966, '74x04') + label_in(320, 990, ov('SUB')))
        b.append(out_num(o[0], 990, 560, 10, 'SUB'))
        # ⑦ = NAND(ADD̄, SUB̄)
    X = 830
    if DEC:
        g, j, p = g_nand(X, 720, n=3); b.append(g + tag(X, 680, '74x10'))
        b.append(label_in(j[0][0], j[0][1], ov('ADD')) + label_in(j[1][0], j[1][1], ov('SUB')) + label_in(j[2][0], j[2][1], ov('DEC')))
        b.append(out_num(p[0], 720, 1040, 7, 'A input mux select'))
        # ⑧ A Ē = AND(NOT ⑦, AND(LDA̅, BTN̅))
        bx = p[0] + 16
        b.append(dot(bx, 720) + wire(f'M{bx} 720V800'))
        g, i, o = g_not(bx, 800); b.append(g + tag(bx + 52, 790, '74x04'))
        g, j1, p1 = g_and(X, 900); b.append(g + tag(X, 940, '74x08'))
        b.append(label_in(j1[0][0], j1[0][1], ov('LDA')) + label_in(j1[1][0], j1[1][1], ov('BTN')))
        g, j3, p3 = g_and(X + 160, 850); b.append(g + tag(X + 160, 820, '74x08'))
        b.append(wire(f'M{o[0]} 800H{X + 140}V{j3[0][1]}H{j3[0][0]}') + wire(f'M{p1[0]} 900H{X + 140}V{j3[1][1]}H{j3[1][0]}'))
        b.append(out_num(p3[0], 850, 1080, 8, 'A load (' + ov('E') + ')'))
    else:
        g, j, p = g_nand(X, 720); b.append(g + tag(X, 690, '74x00'))
        b.append(label_in(j[0][0], j[0][1], ov('ADD')) + label_in(j[1][0], j[1][1], ov('SUB')))
        b.append(out_num(p[0], 720, 1000, 7, 'A input mux select'))
        # ⑧ = AND(AND(LDA̅, ADD̅), AND(SUB̅, BTN̅))
        g, j1, p1 = g_and(X, 810); b.append(g + tag(X, 780, '74x08'))
        b.append(label_in(j1[0][0], j1[0][1], ov('LDA')) + label_in(j1[1][0], j1[1][1], ov('ADD')))
        g, j2, p2 = g_and(X, 890); b.append(g + tag(X, 936, '74x08'))
        b.append(label_in(j2[0][0], j2[0][1], ov('SUB')) + label_in(j2[1][0], j2[1][1], ov('BTN')))
        g, j3, p3 = g_and(X + 110, 850); b.append(g + tag(X + 110, 820, '74x08'))
        b.append(wire(f'M{p1[0]} 810H{X + 85}V{j3[0][1]}H{j3[0][0]}') + wire(f'M{p2[0]} 890H{X + 85}V{j3[1][1]}H{j3[1][0]}'))
        b.append(out_num(p3[0], 850, 1040, 8, 'A load (' + ov('E') + ')'))
    # direct wires
    if DEC:
        b.append(label_in(X + 30, 1010, ov('DSP')) + out_num(X + 30, 1010, 1040, 9, 'Display latch (' + ov('LE') + ')'))
        b.append(label_in(X + 30, 1090, ov('BTN')) + out_num(X + 30, 1090, 1040, 11, 'BTN → B, 74x244'))
    else:
        b.append(label_in(X + 30, 990, ov('DSP')) + out_num(X + 30, 990, 1000, 9, 'Display latch (' + ov('LE') + ')'))
        b.append(label_in(X + 30, 1040, ov('BTN')) + out_num(X + 30, 1040, 1000, 11, 'BTN → B, 74x244'))
    # the same in Boolean algebra, one line per output
    import re
    def eq(t):
        return re.sub(r'~([^~]+)~', lambda m: ov(m.group(1)), html.escape(t, quote=False))
    lines = [(None, '~clk~ = ¬(~halted~ & 555),  clk = ¬~clk~', 'the 555 passes only while not halted'),
             (2, 'PC ~LOAD~ = ~JMP~ & ¬(¬~JZ~ & Z)', 'PC loads on JMP | JZ & Z'),
             *([(4, 'RAM ~CS~ = ¬(~BTN~ & ~DEC~)', '= BTN | DEC: RAM off')] if DEC else [(4, 'RAM ~CS~ = ¬~BTN~', '= BTN: RAM off')]),
             (5, 'RAM ~WE~ = ¬(¬~STA~ & ~clk~)', 'writes on STA while clk is low'),
             *([(10, 'INV = ¬(~SUB~ & ~DEC~ & 1)', '= SUB | DEC'),
                (12, 'carry in = ¬~SUB~', '= SUB'),
                (7, 'A mux S = ¬(~ADD~ & ~SUB~ & ~DEC~)', '= ADD | SUB | DEC'),
                (8, 'A ~E~ = ¬⑦ & ~LDA~ & ~BTN~', 'A loads on LDA | ADD | SUB | DEC | BTN')]
               if DEC else
               [(10, 'SUB = ¬~SUB~', '= SUB'),
                (7, 'A mux S = ¬(~ADD~ & ~SUB~)', '= ADD | SUB'),
                (8, 'A ~E~ = (~LDA~ & ~ADD~) & (~SUB~ & ~BTN~)', 'A loads on LDA | ADD | SUB | BTN')]),
             (9, 'display ~LE~ = ~DSP~', 'a plain wire'),
             (11, 'B, 74x244 = ~BTN~', 'a plain wire')]
    y0 = 1170 if DEC else 1110
    b.append(text(60, y0, 'The same in Boolean algebra', 26, INK, HEAD, weight=700))
    b.append(text(60, y0 + 36, 'A bar marks an active-low wire; ¬ is NOT, &amp; is AND, | is OR. A name without a bar means that instruction is running: ADD = ¬' + ov('ADD') + '.', 18, DIM))
    for k, (n, t, c) in enumerate(lines):
        y = y0 + 84 + k * 36
        if n:
            b.append(num(74, y - 6, n))
        b.append(text(100, y, eq(t), 19, TXT, MONO) + text(640, y, eq(c), 19, DIM, MONO))
    H = y0 + 84 + len(lines) * 36 + 10
    notes = ['# How it works',
             '**Phase.** One flip-flop of the 74x74 feeds its ~Q~ back to D, so it flips every tick: FETCH, EXECUTE, FETCH… Q is EXECUTE (① ⑥), ~Q~ is FETCH (③).',
             '**Halt.** The other is set at once by ~HLT~ on ~PRE~. Its ~Q~ goes low, the NAND stops passing the 555, and the clock stops. ~reset~ clears both.',
             '**Decode.** The 74x154 makes one of 16 wires low for the opcode. It is enabled only in EXECUTE (~G1~ = FETCH), so in FETCH no instruction acts.',
             *(['**Gates.** Decoder outputs are active low, so OR becomes NAND: ⑦ “ADD, SUB or DEC” is a 3-input NAND. ⑧ adds LDA and BTN: NOT ⑦, AND ~LDA~, AND ~BTN~.',
                '**DEC.** The RAM ④ and the 74x244 are both off, so pull-ups make the data lines 0. ⑩ INV flips that to 1111 1111, ⑫ carry in stays 0: A + 255 = A − 1.']
               if DEC else ['**Gates.** The decoder outputs are active low, so “ADD or SUB” is a NAND of ~ADD~ and ~SUB~, and “none of LDA, ADD, SUB, BTN” is an AND of all four.']),
             '⑤ ~WE~ is low only while clk is low in a STA tick, so the address is steady before the RAM writes.',
             *(['Used: 4 NAND, 2 of the 3 three-input NANDs, 3 AND, 5 of the 6 NOT gates.']
               if DEC else ['Used: 4 NAND, 4 AND, 5 of the 6 NOT gates.'])]
    if DEC:
        return page('Control', [('', '74x74'), ' + ', ('', '74x154'), ' + ', ('', '74x00'), ' + ', ('', '74x10'), ' + ', ('', '74x08'), ' + ', ('', '74x04')],
                    'Two flip-flops, a decoder and a handful of gates: the CPU’s conductor.', ''.join(b), notes, H=H)
    else:
        return page('Control', [('', '74x74'), ' + ', ('', '74x154'), ' + ', ('', '74x00'), ' + ', ('', '74x08'), ' + ', ('', '74x04')],
                    'Two flip-flops, a decoder and a handful of gates: the CPU’s conductor.', ''.join(b), notes, H=H)


if __name__ == '__main__':
    only = ARGS.only
    for name, fn in MODS.items():
        if only and name not in only:
            continue
        svg, y = fn()
        open(os.path.join(OUT, f"{name.removesuffix('_page')}.svg"), 'w').write(svg)
        print(name, 'notes end y', int(y))
