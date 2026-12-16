"""Gate-level pages for each module of the toy CPU.

    python3 modules.py --deck deck [names]
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(__file__))
from modlib import *

_ap = argparse.ArgumentParser()
_ap.add_argument('--deck', required=True)
_ap.add_argument('only', nargs='*')
ARGS = _ap.parse_args()
OUT = os.path.join(ARGS.deck, 'project', 'modules')
os.makedirs(OUT, exist_ok=True)
MODS = {}


# The page’s logic as basic C, for the “In C” box in the notes. ~X~ is an overbar.
CODE = {
    'memory': r'''
// addr: from the address mux
if (!~CS~ && !~WE~) mem[addr] = data;   // STA
if (!~CS~ && ~WE~)  data = mem[addr];   // read
// ~CS~ high (BTN): the RAM lets go of the lines
// the RAM gives !bit, the 74x04 flips it back:
// data = !(!mem[addr])''',
    'addrmux': r'''
addr = execute ? n : pc;
// the same, bit by bit (S = execute):
addr[i] = pc[i] & !execute | n[i] & execute;''',
    'amux': r'''
a_in = add_or_sub ? sum : data;
// the same, bit by bit (S = add_or_sub):
a_in[i] = data[i] & !s | sum[i] & s;''',
    'ir': r'''
// at every rising clk edge:
if (!~E~) ir = data;     // ~E~ = ⑥ = EXECUTE
// otherwise ir keeps its value
op = ir >> 4;           // bits 4-7
n  = ir & 0xF;          // bits 0-3''',
    'areg': r'''
// at every rising clk edge:
if (!~E~) a = a_in;      // ~E~ = ⑧: LDA ADD SUB BTN
// otherwise a keeps its value''',
    'pc': r'''
// at every rising clk edge:
if (!~LOAD~)           pc = n;        // JMP, JZ
else if (enp && ent) pc = pc + 1;   // FETCH
// the +1, bit by bit (c[0] = enp & ent):
next[i] = pc[i] ^ c[i];
c[i+1]  = pc[i] & c[i];''',
    'srlatch': r'''
// the loop: each gate feeds the other
q  = !(r | qn);
qn = !(s | q);
// in effect:
if (s) q = 1;
if (r) q = 0;
// neither: q stays''',
    'dlatch': r'''
if (open) q = d;   // transparent
// closed: q stays
// inside:
s = d & open;
r = !d & open;     // then the SR latch''',
    'dff': r'''
// at every rising clk edge:
q = d;
// how: two latches in a row
if (!clk) master = d;    // open while clk = 0
if (clk)  q = master;    // open while clk = 1''',
    'adder': r'''
sum = a + (sub ? m ^ 0xFF : m) + sub;
// bit by bit, c[0] = sub:
b[i]   = m[i] ^ sub;                 // 74x86
s[i]   = a[i] ^ b[i] ^ c[i];
c[i+1] = a[i] & b[i] | (a[i] ^ b[i]) & c[i];''',
    'zero': r'''
Z = !(a0 | a1) & !(a2 | a3)
  & !(a4 | a5) & !(a6 | a7);
// the same as Z = (a == 0)''',
    'buttons': r'''
// b0 = RED, b1 = GREEN: one 74x74 half each
if (!~PRE~) b0 = 1;      // pressed: set at once
if (!~CLR~) b0 = 0;      // reset
// when ~BTN~ rises (end of BTN): b0 = D = 0
// during BTN the 74x244 puts b on the lines:
data = b;               // 0, 1, 2 or 3''',
    'display': r'''
if (!~LE~) d = a;        // ~LE~ = ⑨ = ~DSP~
// otherwise the latches hold d
right = font[d & 0xF];  // segments a-g
left  = font[d >> 4];   // font: the table''',
    'clock': r'''
// the SR latch inside the 555:
if (v < VCC / 3)     out = 1;   // charge
if (v > 2 * VCC / 3) out = 0;   // drain
// out flips about once a second''',
    'loader': r'''
// ~reset~ is low while LOAD/RUN is at LOAD
// (and while RESET is held): the CPU waits
addr_pins = ~reset~ ? cpu_addr : sw_addr;   // 74x157
data_pins = ~reset~ ? a : sw_data;          // 2 × 74x157
// WRITE's other leg is on ~reset~, so:
~write~ = !(write && !~reset~);
~WE~ = sta_we_n && ~write~;                 // 74x21
if (!~WE~) mem[addr_pins] = data_pins;''',
    'programmer': r'''
// BOOT or power-up: count = 0. Then, at every
// rising pclk edge:
if (c6 && c7) ;                  // 192: done
else if (c6 && !halted) ;        // wait for HLT
else count++;
cell = (count >> 2) & 0xF;       // c2-c5
run_n = c6;                      // low: loading
if (!c6) {
  addr = cell;                   // the diodes
  data = rom[c7 << 12 | p << 4 | cell];
}
write_n = c0 | c1 | pclk | c6;''',
    'eeprom': r'''
// on the programmer: ~CE~ = 0, ~WE~ = 1, ~OE~ = c6
if (!~CE~ && !~OE~) io = rom[addr];   // read
else io = Z;                          // let go
// burning, in a TL866 (~WE~ low):
// latch addr and data; then up to 10 ms:
// rom[addr] = data;''',
    'control': r'''
// at every rising clk edge:
ex = !ex;                // EXECUTE, FETCH, ...
// the wires, as 1 = on (most are active low):
addr_sel = ex;                            // ①
pc_load  = ex && (op==JMP || op==JZ && Z); // ②
pc_count = !ex;                           // ③
ram_off  = ex && op==BTN;                 // ④
ram_we   = ex && op==STA && !clk          // ⑤
           || write_pressed_in_load;      //   (loader)
ir_load  = !ex;                           // ⑥
a_sel    = ex && (op==ADD || op==SUB);    // ⑦
a_load   = ex && (op==LDA || op==ADD
                  || op==SUB || op==BTN); // ⑧
dsp      = ex && op==DSP;                 // ⑨
sub      = ex && op==SUB;                 // ⑩
btn      = ex && op==BTN;                 // ⑪
if (ex && op==HLT) halted = 1;   // clk stops''',
}


# Each page's truth table: (header, rows, footnote). ↑ = rising clock edge, x = 0 or 1.
_K = '\u2191'
_C = [_K, 'no ' + _K]
def _wires(*on, star=None):
    r = ['·'] * 11
    for k in on: r[k - 1] = 1
    if star: r[star - 1] = '1*'
    return r
TT = {
    'memory': (['~CS~', '~WE~', 'the RAM'], [(1, 'x', 'lets go of the lines'), (0, 0, 'writes data'), (0, 1, 'reads: data = mem')], 'x = 0 or 1'),
    'addrmux': (['execute', 'addr'], [(0, 'pc'), (1, 'n')], None),
    'amux': (['add_or_sub', 'a_in'], [(0, 'data'), (1, 'sum')], None),
    'ir': (['clk', '~E~', 'ir becomes'], [(_C[0], 0, 'data'), (_C[0], 1, 'ir (keeps)'), (_C[1], 'x', 'ir (keeps)')], '↑ = rising edge, x = 0 or 1'),
    'areg': (['clk', '~E~', 'a becomes'], [(_C[0], 0, 'a_in'), (_C[0], 1, 'a (keeps)'), (_C[1], 'x', 'a (keeps)')], '↑ = rising edge, x = 0 or 1'),
    'pc': (['clk', '~LOAD~', 'enp & ent', 'pc becomes'],
           [(_C[0], 0, 'x', 'n'), (_C[0], 1, 1, 'pc + 1'), (_C[0], 1, 0, 'pc (keeps)'), (_C[1], 'x', 'x', 'pc (keeps)')],
           '↑ = rising edge, x = 0 or 1'),
    'dff': (['clk', 'd', 'q becomes'], [(_C[0], 0, 0), (_C[0], 1, 1), (_C[1], 'x', 'q (keeps)')], '↑ = rising edge, x = 0 or 1'),
    'adder': (['a', 'b', 'c', 's', 'c out'],
              [(a, b, c, a ^ b ^ c, (a & b) | ((a ^ b) & c)) for a in (0, 1) for b in (0, 1) for c in (0, 1)],
              'One bit: b = m ^ sub, c comes from the bit below, c out goes to the bit above.'),
    'zero': (['a', 'Z'], [('00000000', 1), ('any other', 0)], None),
    'buttons': (['~PRE~', '~CLR~', '~BTN~', 'b0 becomes'],
                [(0, 1, 'x', 1), (1, 0, 'x', 0), (1, 1, _K, 0), (1, 1, 'no ' + _K, 'b0 (keeps)')],
                '~PRE~ low = RED pressed. ↑ = ~BTN~ rises, at the end of BTN.'),
    'display': (['~LE~', 'd becomes'], [(0, 'a'), (1, 'd (keeps)')], None),
    'srlatch': (['s', 'r', 'q becomes'], [(0, 0, 'q (keeps)'), (1, 0, 1), (0, 1, 0), (1, 1, 'q = qn = 0: avoid')], None),
    'dlatch': (['open', 'd', 'q becomes'], [(1, 0, 0), (1, 1, 1), (0, 'x', 'q (keeps)')], 'x = 0 or 1'),
    'loader': (['LOAD/RUN', 'WRITE', 'the RAM'],
               [('RUN', 'x', 'the CPU’s'), ('LOAD', 'up', 'keeps its cells'), ('LOAD', 'pressed', 'stores DATA at ADDRESS')],
               'x = either'),
    'programmer': (['count', 'c7', 'c6', '~run~', 'the CPU'],
                   [('0–63', 0, 0, 0, 'gets the splash'), ('64–127', 0, 1, 1, 'shows p, halts'),
                    ('128–191', 1, 0, 0, 'gets program p'), ('192', 1, 1, 1, 'runs program p')],
                   'The count waits at 64 until ~halted~ goes low, and stops at 192.'),
    'eeprom': (['~CE~', '~OE~', '~WE~', 'the chip'],
               [(1, 'x', 'x', 'off, lets go'), (0, 1, 1, 'lets go'), (0, 0, 1, 'reads: io = rom'), (0, 1, '↓', 'burns: rom = io')],
               '↓ = a low pulse. The programmer never burns: ~WE~ is on +5 V.'),
    'clock': (['capacitor', 'out'], [('below ⅓ VCC', 1), ('in between', 'out (keeps)'), ('above ⅔ VCC', 0)], None),
    'control': (['step'] + list('①②③④⑤⑥⑦⑧⑨⑩⑪'),
                [['FETCH'] + _wires(3, 6), ['LDA'] + _wires(1, 8), ['STA'] + _wires(1, star=5),
                 ['ADD'] + _wires(1, 7, 8), ['SUB'] + _wires(1, 7, 8, 10), ['JMP'] + _wires(1, 2),
                 ['JZ, Z=0'] + _wires(1), ['JZ, Z=1'] + _wires(1, 2), ['DSP'] + _wires(1, 9),
                 ['BTN'] + _wires(1, 4, 8, 11), ['HLT'] + _wires(1)],
                '1 = on, · = off. Every step but FETCH is EXECUTE. * only while clk = 0. HLT also stops the clock. In LOAD, WRITE turns on ⑤ too.'),
}


def incode(name):
    head = '# Which wires each step turns on' if name == 'control' else '# Truth table'
    return [head, ('table',) + TT[name], '# In C', '```' + CODE[name]]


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
    b.append(arrow_in(60, 290, 236, 'address') + wmark(170, 290, 4) + mono(60, 320, 'via the loader', 16, DIM))
    b.append(box(240, 230, 300, 120, '2 × 74x189', '16 rows × 4 bits each', AMB))
    b.append(wire('M330 178V226', PINK, arrow=True) + text(338, 196, ov('CS'), 20, PINK, MONO, weight=700))
    b.append(wire('M450 178V226', PINK, arrow=True) + text(458, 196, ov('WE'), 20, PINK, MONO, weight=700))
    b.append(wire('M300 410V354', DIM, arrow=True) + mono(60, 432, 'write data: A, via the loader', 19, DIM) + wmark(300, 382, 8))
    b.append(wire('M540 290H640') + mono(552, 280, ov('O'), 19, DIM) + wmark(600, 290, 8))
    b.append(dot(640, 290))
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
        'During BTN, ~CS~ goes high: the buffers let go of ~O~ (high impedance) and the 74x244 drives that node instead, so the buttons reach the data lines through the same inverters.',
        'At power-up every cell holds a random value. The **loader** puts the program in: its muxes sit in front of the address and write-data pins and, while LOAD/RUN is at LOAD, hand them to switches.',
    ]
    notes = notes + incode('memory')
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
             '@clock There is no clock here: the output follows the inputs a few nanoseconds later. Gates compute; only flip-flops and latches remember.']
    notes = notes + incode('addrmux')
    return page('Address mux', [('', '74x157')], 'Picks where the memory address comes from: the PC or the operand.', body, notes)


@module
def amux():
    body = mux_module('A input mux', None, None, 'data lines', 'adder', 7, 'ADD or SUB', '→ A register', 8, '8 bits')
    notes = ['# How it works',
             'The same switch as the address mux, **Y = A & !S | B & S**, eight bits wide: two 74x157 chips side by side, each doing 4 bits, with one shared S.',
             'A is the **data lines** (a value from memory, or the buttons during BTN). B is the **adder** output. S is wire ⑦ from Control: 1 for ADD and SUB, 0 otherwise.',
                'So LDA and BTN put the data lines into A, and ADD and SUB put the sum there. Which one actually gets stored is decided by A’s own load signal ⑧, not by this mux.',
             'Both 74x157 enables ~G~ are tied to ground.']
    notes = notes + incode('amux')
    return page('A input mux', [('2 × ', '74x157')], 'Picks what register A will load: the data lines or the adder.', body, notes)


def latch_inside(title='Inside each D latch', link=True):
    """'Inside each D latch': heading at y 830, drawing to about y 1060. With link, a dashed frame opens the D latch page."""
    b = []
    b.append(text(60, 830, title, 26, INK, HEAD, weight=700))
    if link:
        b.append(latch_frame(40, 856, 760, 1072, 'dlatch.svg', 'a D latch'))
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


def dlink(svg):
    return f'<a class="gl" href="dlatch.svg"><title>Inside a D latch</title>{svg}</a>'


def timing(X0, rows, end, labels=None):
    """Square waves: rows = [(name, y, color, [(x, level), ...])]."""
    b = []
    for name, y, color, pts in rows:
        d = f'M{pts[0][0]} {y - 30 * pts[0][1]}'
        for x, v in pts[1:]:
            d += f'H{x}V{y - 30 * v}'
        b.append(wire(d + f'H{end}', color) + text(X0 - 16, y - 8, name, 18, color, MONO, 'end', 700))
    return ''.join(b)


def ttable(x, y, cols, rows, notes=None, cw=70, rh=36):
    """A small truth table; notes is one comment per row, written to the right."""
    VC = {'1': GREEN, '0': RED}
    w = cw * len(cols)
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{rh * (len(rows) + 1) + 8}" rx="8" fill="{BOX}" stroke="#2A3244" stroke-width="2"/>'
    s += f'<path d="M{x} {y + rh + 4}H{x + w}" stroke="#2A3244" stroke-width="2"/>'
    for j, c in enumerate(cols):
        s += text(x + cw * j + cw / 2, y + rh - 6, c, 19, INK, MONO, 'middle', 700)
    for r, row in enumerate(rows):
        yy = y + rh * (r + 2) - 4
        for j, v in enumerate(row):
            s += text(x + cw * j + cw / 2, yy, str(v), 19, VC.get(str(v), TXT), MONO, 'middle', 700)
        if notes:
            s += text(x + w + 16, yy, notes[r], 17, DIM, SANS)
    return s


# =============================================================== SR latch
@module
def srlatch():
    b = []
    b.append(text(60, 200, 'Two NOR gates in a loop', 26, INK, HEAD, weight=700))
    lt, lp = sr_latch(140, 290, link=False); b.append(lt)
    b.append(wire(f'M60 {lp["S"][1]}H{lp["S"][0]}') + mono(60, lp['S'][1] - 10, 'S', 20, INK, weight=700))
    b.append(wire(f'M60 {lp["R"][1]}H{lp["R"][0]}') + mono(60, lp['R'][1] - 10, 'R', 20, INK, weight=700))
    b.append(wire(f'M{lp["Q"][0]} {lp["Q"][1]}H{lp["Q"][0] + 70}', AMB, arrow=True) + mono(lp['Q'][0] + 80, lp['Q'][1] + 6, 'Q', 20, AMB, weight=700))
    b.append(wire(f'M{lp["Qn"][0]} {lp["Qn"][1]}H{lp["Q"][0] + 70}', DIM, arrow=True) + mono(lp['Q'][0] + 80, lp['Qn'][1] + 6, ov('Q'), 20, DIM, weight=700))
    b.append(mono(60, 500, 'Q = !(R | ' + ov('Q') + ')     ' + ov('Q') + ' = !(S | Q)', 19, TXT))
    b.append(ttable(640, 230, ['S', 'R', 'Q'], [('0', '0', 'Q'), ('1', '0', '1'), ('0', '1', '0'), ('1', '1', '–')],
                    ['holds: the loop keeps it', 'set', 'reset', 'both outputs 0: avoid']))
    # timing
    b.append(text(60, 580, 'Over time', 26, INK, HEAD, weight=700))
    X0 = 160
    b.append(timing(X0, [('S', 650, TXT, [(X0, 0), (300, 1), (360, 0), (700, 1), (740, 0)]),
                         ('R', 730, TXT, [(X0, 0), (520, 1), (580, 0), (900, 1), (960, 0)]),
                         ('Q', 810, AMB, [(X0, 0), (300, 1), (520, 0), (700, 1), (900, 0)])], 1100))
    b.append(mono(X0, 850, 'a short pulse on S sets Q, a pulse on R clears it; in between Q holds', 16, DIM))
    # NAND version
    b.append(text(60, 910, 'The same with NAND gates: inputs active low', 26, INK, HEAD, weight=700))
    lt, lp = sr_latch(140, 960, kind='nand', link=False)
    b.append(f'<g transform="translate(0,0)">{lt}</g>')
    b.append(wire(f'M60 {lp["S"][1]}H{lp["S"][0]}') + text(60, lp['S'][1] - 10, ov('S'), 20, INK, MONO, weight=700))
    b.append(wire(f'M60 {lp["R"][1]}H{lp["R"][0]}') + text(60, lp['R'][1] - 10, ov('R'), 20, INK, MONO, weight=700))
    b.append(wire(f'M{lp["Qn"][0]} {lp["Qn"][1]}H{lp["Q"][0] + 70}', AMB, arrow=True) + mono(lp['Q'][0] + 80, lp['Qn'][1] + 6, 'Q', 20, AMB, weight=700))
    b.append(wire(f'M{lp["Q"][0]} {lp["Q"][1]}H{lp["Q"][0] + 70}', DIM, arrow=True) + text(lp['Q'][0] + 80, lp['Q'][1] + 6, ov('Q'), 20, DIM, MONO, weight=700))
    b.append(ttable(640, 940, [ov('S'), ov('R'), 'Q'], [('1', '1', 'Q'), ('0', '1', '1'), ('1', '0', '0')],
                    ['holds', 'set', 'reset']))
    notes = ['# How it works',
             'The simplest memory: two gates, each feeding the other. Once Q is 1, the bottom gate sees Q̄ = 0 and keeps Q at 1; once Q is 0, the loop keeps that too. With no input active, **the loop holds the bit**.',
             'A 1 on **S** (set) forces Q̄ to 0, and so Q to 1. A 1 on **R** (reset) forces Q to 0. A pulse is enough: the loop remembers after it ends.',
             'S and R both 1 makes both outputs 0, and what stays after they drop depends on which lets go last. Circuits avoid it.',
             'With **NAND** gates the inputs are active low: a 0 sets or resets, both at 1 hold. That is the form inside the 74x74 (its PRE and CLR) and the button latches.',
             '# Where it is in the CPU',
             'Every bit of the **74x189 RAM**, the latch inside the **555** clock, the button latches, and inside every **D latch**, so inside every flip-flop and register. Click a gate to see its transistors.']
    notes = notes + incode('srlatch')
    return page('SR latch', ['inside ', ('', '74x189'), ', ', ('', '555'), ', ', ('', '74x74')],
                'Two gates feeding each other: the smallest thing that remembers.', ''.join(b), notes, H=1240)


# =============================================================== D latch
@module
def dlatch():
    b = []
    b.append(text(60, 200, 'What it does', 26, INK, HEAD, weight=700))
    b.append(box(100, 250, 150, 120, 'D latch', None, TXT, tsize=20))
    b.append(wire('M40 280H100') + mono(40, 272, 'D', 18, INK, weight=700))
    b.append(wire('M40 340H100', BLUE) + mono(40, 332, 'open', 16, BLUE, weight=700))
    b.append(wire('M250 310H310', AMB, arrow=True) + mono(318, 316, 'Q', 20, AMB, weight=700))
    X0, end = 500, 1250
    D = [(X0, 0), (580, 1), (680, 0), (760, 1), (850, 0), (930, 1), (1010, 0), (1110, 1), (1170, 0)]
    OP = [(X0, 0), (620, 1), (800, 0), (1060, 1), (1140, 0)]
    def at(pts, x):
        v = 0
        for xx, vv in pts:
            if xx <= x: v = vv
        return v
    q, last = [(X0, 0)], 0
    for x in range(X0, end):
        v = at(D, x) if at(OP, x) else last
        if v != last: q.append((x, v)); last = v
    b.append(timing(X0, [('open', 260, BLUE, OP), ('D', 330, TXT, D), ('Q', 400, AMB, q)], end))
    for x0, x1 in ((620, 800), (1060, 1140)):
        b.append(f'<rect x="{x0}" y="218" width="{x1 - x0}" height="190" fill="{BLUE}" fill-opacity=".08"/>')
    b.append(mono(X0, 440, 'open = 1 (shaded): Q follows D, every wiggle of it.', 16, DIM)
             + mono(X0, 462, 'open = 0: Q holds whatever D was when it closed.', 16, DIM))
    b.append(ttable(100, 520, ['open', 'D', 'Q'], [('1', '0', '0'), ('1', '1', '1'), ('0', 'x', 'Q')],
                    ['open: Q = D', 'open: Q = D', 'closed: holds (x = either)']))
    b.append(text(560, 560, 'A flip-flop is two of these, opened in turn,', 19, TXT, SANS)
             + text(560, 590, 'so it takes D only at the instant clk rises.', 19, TXT, SANS))
    b.append(f'<a class="gl" href="dff.svg"><title>The D flip-flop</title>' + box(560, 620, 260, 60, None, None, PINK, rx=30)
             + text(690, 657, 'D flip-flop →', 19, PINK, SANS, 'middle', 700) + '</a>')
    b.append(latch_inside('Inside: an SR latch with two AND gates in front', link=False))
    notes = ['# How it works',
             'A **D latch** stores one bit, like an SR latch, but with a single data input D and an **open** (enable) input instead of S and R.',
             'Two AND gates in front of an SR latch: while **open = 1**, S = D and R = !D, so Q follows D. When **open = 0**, S and R are both 0 and the SR latch holds.',
             'It is called **transparent**: while open, D shows straight through to Q, glitches and all. That is why registers use **flip-flops**, two latches opened in turn, which take D only at the clock edge.',
             '# Where it is in the CPU',
             'Two in every **flip-flop**, so in the PC, IR, A and Control. The **DM9368** holds the displayed digit in four plain D latches: open while DSP is low. Each **74x189** RAM bit is the same circuit, with load as open.']
    notes = notes + incode('dlatch')
    return page('D latch', ['inside every flip-flop, ', ('', 'DM9368'), ', ', ('', '74x189')],
                'Q follows D while open, and holds when closed.', ''.join(b), notes)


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
    m1 = box(320, 570, 200, 90, 'D latch', 'open: clk = 0', TXT, tsize=19); b.append(dlink(m1))
    m2 = box(620, 570, 200, 90, 'D latch', 'open: clk = 1', TXT, tsize=19); b.append(dlink(m2))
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
    notes = notes + incode('ir')
    return page('IR: instruction register', [('', '74x377')], 'Holds the instruction being executed: its opcode and its operand n.', body, notes)


@module
def areg():
    body = reg_module('A', 'A input mux', 8, 'LDA, ADD, SUB or BTN', ['→ adder', '→ memory (write data)', '→ display', '→ A = 0 ?'])
    notes = ['# How it works'] + REG_NOTES + [
        'For A, ~E~ is wire ⑧ from Control: low during LDA, ADD, SUB and BTN. At the end of those instructions A stores whatever the A input mux shows; for every other instruction A keeps its value.']
    notes = notes + incode('areg')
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
    notes = notes + incode('pc')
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
    b.append(dlink(box(320, 570, 200, 90, 'D latch', 'open: clk = 0', TXT, tsize=19)))
    b.append(dlink(box(620, 570, 200, 90, 'D latch', 'open: clk = 1', TXT, tsize=19)))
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
    notes = notes + incode('dff')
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
    b.append(wire('M235 440V384', PINK, arrow=True) + wire('M235 440H440V384', PINK, arrow=True) + num(235, 456, 10) + mono(256, 462, 'SUB', 19, PINK))
    b.append(wire('M560 305H680', DIM, arrow=True) + mono(572, 295, 'sum', 19, DIM) + wmark(630, 305, 8) + mono(692, 311, '→ A input mux', 19, DIM))
    # one bit full adder
    b.append(text(60, 530, 'One bit: an XOR, then a full adder', 26, INK, HEAD, weight=700))
    b.append(chip(80, 560, 170, 200, '74x86', '', TEAL))
    b.append(chip(300, 560, 680, 330, '74x283', '(one of its 4 bits)', TEAL))
    b.append(wire('M40 640H120') + mono(40, 630, 'm i', 18, TXT))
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
    b.append(mono(40, 856, 'bit 0: SUB', 15, PINK)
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
    b.append(wire('M1210 998H1164', PINK, arrow=True) + mono(1214, 1004, 'SUB', 17, PINK))
    b.append(mono(1060 - 3 * 125 - 12, 1050, '↑ C4 of the first 74x283 feeds C0 of the second', 16, DIM))
    notes = ['# How it works',
             'A **full adder** adds three bits: a, b and the carry from the bit below. The sum bit is **a ^ b ^ c** (two XORs, ^ is XOR), and it carries when at least two inputs are 1: **a & b | (a ^ b) & c**.',
             'Eight full adders in a chain add two 8-bit numbers. One 74x283 is four of them; two chips make eight, the first one’s carry out feeding the second one’s carry in. (Inside, the chip computes its carries with faster look-ahead logic, but the result is the same.)',
             '**Subtraction** reuses the adder: a − m = a + (inverted m) + 1. With wire ⑩ SUB = 1, each 74x86 XOR flips its m bit, and SUB also goes into the first carry in, giving the + 1. With SUB = 0 the XORs pass m unchanged and it adds.',
                '@clock There is no clock: the sum is always there, a few tens of nanoseconds after a or m change. Only ADD and SUB let A store it.']
    notes = notes + incode('adder')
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
             '@clock No clock: Z follows A continuously. The 74x21 has a second 4-input AND gate: the loader uses it to let WRITE reach ~WE~.']
    notes = notes + incode('zero')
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
    b.append(latch_frame(380, 296, 575, 548, 'srlatch.svg', 'an SR latch'))
    t, ti, to = g_nand(420, 340, 2); b.append(t)
    u, ui, uo = g_nand(420, 500, 3); b.append(u)
    b.append(wire(f'M230 380V{ti[0][1]}H{ti[0][0]}'))
    b.append(wire(f'M{to[0]} 340H620', AMB) + mono(630, 346, 'Q = b0 (RED)', 20, AMB, weight=700))
    b.append(text(620, 492, ov('Q'), 20, TXT, MONO, weight=700))
    b.append(wire(f'M{to[0] + 20} 340V420L400 440V{ui[0][1]}H{ui[0][0]}') + dot(to[0] + 20, 340))
    b.append(wire(f'M{uo[0] + 30} 500V440L390 420V{ti[1][1]}H{ti[1][0]}') + dot(uo[0] + 30, 500))
    b.append(wire(f'M40 684H262V{ui[1][1]}H{ui[1][0]}') + text(48, 676, ov('reset') + ' (' + ov('CLR') + ')', 16, TXT, MONO))
    b.append(wire(f'M300 {ui[2][1]}H{ui[2][0]}', PINK))
    b.append(box(270, 560, 150, 46, None, None, PINK))
    b.append(mono(345, 590, 'edge → 0 pulse', 16, PINK, 'middle'))
    b.append(wire(f'M345 560V{ui[2][1] + 0}H{ui[2][0]}'.replace(f'V{ui[2][1] + 0}', f'V{ui[2][1]}'), PINK))
    b.append(wire('M40 640H345V606', PINK) + num(28, 640, 11) + text(48, 632, 'BTN (CLK = ' + ov('BTN') + ')', 16, PINK, MONO))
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
    rows = [(ov('PRE'), [(0, 1), (2, 0), (2.15, 1), (2.3, 0), (5, 1)]), ('b0 (Q)', [(0, 0), (2, 1), (7.2, 0)]), (ov('BTN'), [(0, 1), (6, 0), (7, 1)])]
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
    b.append(mono(430, 1010, 'press (bounces): latch sets', 16, DIM, 'middle') + mono(980, 1010, 'BTN ends: A got b, latch clears', 16, DIM, 'middle'))
    notes = ['# How it works',
             'The output stage of the 74x74 is an **SR latch made of NAND gates**. Its inputs are active low: a 0 on ~PRE~ forces Q = 1, a 0 on the other side forces Q = 0, and with both at 1 it holds.',
             'RED is bit 0 of B, GREEN bit 1; GREEN has the same circuit in the 74x74’s other half. The button pulls ~PRE~ to 0 while pressed, so **a press sets b0 at once**, no clock needed. A resistor holds ~PRE~ at 1 otherwise. Contact bounce does not matter: setting an already set latch changes nothing.',
             'D is tied to 0 and the clock input is ~BTN~ ⑪. When a BTN instruction ends, ~BTN~ rises, and the flip-flop’s edge circuit (four more NANDs, drawn as a box) pulses the reset side: **b0 clears**. A has already stored b on that same clock tick.',
             'A button still held keeps ~PRE~ low, which wins, so it stays set and reads again next time.',
             '~CLR~ is the chip’s own clear pin. It is wired to ~reset~, the same line that clears the two flip-flops in Control, so reset starts with no press remembered.',
             'During BTN the **74x244** drives ~Q~ onto the memory’s ~O~ node while the RAM lets go of it (~CS~ high). The memory’s 74x04 inverts it, so the data lines carry GREEN in bit 1, RED in bit 0 and zeros above: BTN reads 01 for RED, 02 for GREEN.']
    notes = notes + incode('buttons')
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
    notes = notes + incode('display')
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
    notes = notes + incode('clock')
    return page('Clock', [('', '555')], 'A timer chip wired as an oscillator: the heartbeat.', ''.join(b), notes)


# =============================================================== Loader
def dip_row(x, y, v, n, s=1.0):
    """n switches, bit n-1 on the left; a knob up (amber) is on = 1."""
    o = ''
    for k in range(n):
        on = (v >> (n - 1 - k)) & 1
        xx = x + k * 22 * s
        o += f'<rect x="{xx:g}" y="{y:g}" width="{16 * s:g}" height="{26 * s:g}" rx="2" fill="#6E1E24" stroke="#A8323A" stroke-width="1.5"/>'
        o += f'<rect x="{xx + 2 * s:g}" y="{y + (2 if on else 14) * s:g}" width="{12 * s:g}" height="{10 * s:g}" rx="1.5" fill="{AMB if on else "#C9D1DE"}"/>'
    return o


@module
def loader():
    b = []
    b.append(text(60, 200, 'The module', 26, INK, HEAD, weight=700))
    # front panel, on the left: two DIP switches (on = +5 V, a 10 kΩ network pulls each line to 0)
    b.append(box(130, 340, 160, 80, None, None, '#A8323A') + dip_row(144, 350, 0x1E, 8, .75) + mono(210, 408, 'DATA ×8', 15, INK, 'middle', 700))
    b.append(box(130, 500, 160, 80, None, None, '#A8323A') + dip_row(177, 510, 0x5, 4, .75) + mono(210, 568, 'ADDRESS ×4', 15, INK, 'middle', 700))
    b.append(mono(130, 446, 'on = +5 V, off = 0', 14, DIM) + mono(130, 464, '(10 kΩ pull-downs)', 14, DIM))
    # WRITE button: one leg on write_n (pulled up), the other on reset_n
    b.append('<circle cx="80" cy="300" r="24" fill="#1E2534" stroke="#F2A93B" stroke-width="2.5"/>' + mono(80, 305, 'WRITE', 12, INK, 'middle', 700))
    b.append(wire('M80 276V250H660V302H700', AMB) + text(130, 242, ov('write') + '  (10 kΩ to +5 V)', 16, AMB, MONO))
    b.append(wire('M80 324V700', AMB) + dot(80, 700, PINK))
    # LOAD/RUN: a toggle from reset_n to ground
    b.append(wire('M200 700V740', PINK) + wire('M200 740L228 770', TXT, 3) + dot(200, 740, TXT, 4) + dot(232, 776, TXT, 4))
    b.append(wire('M232 776V800') + wire('M216 800H248') + wire('M222 808H242') + wire('M228 816H236'))
    b.append(text(256, 772, 'LOAD / RUN', 17, INK, SANS, weight=700) + mono(256, 794, 'closed = LOAD', 15, DIM))
    # the reset_n bus: the mux selects
    b.append(wire('M60 700H700', PINK) + dot(200, 700, PINK))
    b.append(text(710, 706, ov('reset') + ' = ' + ov('run'), 18, PINK, MONO, weight=700))
    b.append(mono(420, 732, '0: the RAM listens to the switches', 15, PINK) + mono(420, 752, 'RESET and power-up pull it low too', 15, DIM))
    # data mux
    b.append(box(420, 330, 230, 120, '2 × 74x157' + WJ, 'data', TEAL))
    b.append(wire('M290 370H416', DIM, arrow=True) + wmark(350, 370, 8) + mono(428, 376, 'A', 16, DIM))
    b.append(wire('M330 420H416', TXT, arrow=True) + text(324, 426, 'A reg', 16, TXT, MONO, 'end', 700) + mono(428, 426, 'B', 16, DIM))
    b.append(wire('M670 700V475H535V454', PINK, arrow=True) + mono(545, 470, 'S', 16, PINK) + dot(670, 700, PINK))
    b.append(wire('M650 390H816', DIM, arrow=True) + wmark(740, 390, 8) + mono(664, 380, 'D pins', 15, DIM))
    # address mux
    b.append(box(420, 500, 230, 120, '74x157' + WJ, 'address', TEAL))
    b.append(wire('M290 540H416', DIM, arrow=True) + wmark(350, 540, 4) + mono(428, 546, 'A', 16, DIM))
    b.append(wire('M330 600H416', BLUE, arrow=True) + text(324, 606, 'PC / n', 16, BLUE, MONO, 'end', 700) + mono(428, 606, 'B', 16, DIM))
    b.append(wire('M535 700V624', PINK, arrow=True) + mono(545, 640, 'S', 16, PINK) + dot(535, 700, PINK))
    b.append(wire('M650 560H816', BLUE, arrow=True) + wmark(760, 560, 4, BLUE) + mono(690, 550, 'A0–A3', 15, DIM))
    # write gate: the spare AND-4 of the 74x21
    g, i, o = g_and(700, 290); b.append(g)
    b.append(wire(f'M690 210V{i[0][1]}H{i[0][0]}', PINK) + text(700, 214, ov('WE') + ' from STA ⑤', 15, PINK, MONO))
    b.append(mono(700, 340, '½ 74x21' + WJ, 14, DIM))
    b.append(wire(f'M{o[0]} {o[1]}H930V326', PINK, arrow=True) + text(940, 310, ov('WE'), 18, PINK, MONO, weight=700))
    # the RAM
    b.append('<a href="memory.svg">' + box(820, 330, 220, 290, 'Memory', '2 × 74x189' + WJ, AMB) + '</a>')
    b.append(wire('M1040 475H1110', DIM, arrow=True) + mono(1050, 465, ov('O'), 16, DIM) + mono(1118, 470, '→ data lines', 15, DIM) + mono(1118, 490, '(read)', 15, DIM))
    # what the select does
    tx, ty = 880, 660
    b.append(box(tx, ty, 380, 130, None, None, DIM))
    b.append(text(tx + 20, ty + 36, ov('reset'), 18, PINK, MONO, weight=700) + mono(tx + 100, ty + 36, 'the RAM sees', 18, INK, weight=700))
    b.append(mono(tx + 20, ty + 74, '0', 18, PINK) + mono(tx + 100, ty + 74, 'switches; WRITE writes', 17, TXT))
    b.append(mono(tx + 20, ty + 108, '1', 18, PINK) + mono(tx + 100, ty + 108, 'the CPU, as before', 17, TXT))

    # keying in a program
    rows = [(0x0, 0x1E, 'LDA [E]'), (0x1, 0x2F, 'ADD [F]'), (0x2, 0x4D, 'STA [D]'), (0x3, 0x1D, 'LDA [D]'),
            (0x4, 0x80, 'DSP'), (0x5, 0x00, 'HLT'), (0xE, 0x07, '7'), (0xF, 0x23, '35')]
    y0 = 880
    b.append(text(60, y0, 'Keying in add.hex: one WRITE per cell', 26, INK, HEAD, weight=700))
    b.append(mono(60, y0 + 34, '1. LOAD/RUN to LOAD.  2. For each row: set the switches, press WRITE.  3. RUN, then RESET.', 17, DIM))
    hy = y0 + 76
    for x, t in ((60, 'cell'), (140, 'ADDRESS'), (300, 'DATA'), (540, 'hex'), (620, 'as an instruction')):
        b.append(mono(x, hy, t, 15, DIM, weight=700))
    for k, (ad, v, what) in enumerate(rows):
        y = hy + 18 + k * 36
        b.append(mono(72, y + 20, f'{ad:X}', 18, INK, weight=700))
        b.append(dip_row(140, y, ad, 4, .9) + dip_row(300, y, v, 8, .9))
        b.append(mono(540, y + 20, f'{v:02X}', 18, AMB, weight=700) + mono(620, y + 20, what, 17, TXT))
    b.append(mono(820, hy + 40, 'Cells the program does not use', 16, DIM) + mono(820, hy + 62, 'can stay as they came up.', 16, DIM))
    b.append(mono(820, hy + 102, 'Knob up = on = 1.', 16, DIM))
    b.append('<a href="board-loader.svg">' + text(820, hy + 150, 'where it sits on the board →', 18, PINK, SANS, weight=700) + '</a>')
    b.append('<a href="programmer.svg">' + text(820, hy + 186, 'next: a programmer keys it in for you →', 18, PINK, SANS, weight=700) + '</a>')
    H = hy + 18 + len(rows) * 36 + 40

    notes = ['# How it works',
             'At power-up the RAM holds random bits, so the board needs a way to put a program in. This is the 1970s way, a **front panel**: a switch per bit and a button to store them, as on the Altair 8800 and the PDP-8.',
             '**LOAD / RUN** at LOAD grounds ~reset~, the wire RESET pulls low. The CPU waits in FETCH at address 0 with no instruction decoded, so it never writes the RAM.',
             'Low ~reset~ also flips three **74x157** muxes in front of the RAM: its address pins see the ADDRESS switches, its data pins the DATA switches instead of A.',
             '**WRITE** pulls ~write~ low, and the spare AND-4 of the 74x21 passes that to ~WE~: the RAM stores the switches. WRITE gets its ground through ~reset~, so in RUN it does nothing. Contact bounce only writes the same byte again.',
             'Each switch connects its line to +5 V; a 10 kΩ resistor network pulls it to 0 otherwise, so on = 1. (74LS inputs want 1 kΩ there; 74HC is fine with 10 kΩ.)',
             'Back to RUN and press RESET: ~reset~ rises, the muxes hand the RAM back to the CPU, and it starts at address 0.',
             '# Why this way',
             'Three chips and a spare gate, no programmer, nothing hidden: you watch every bit go in. The cost is 16 cells by hand at each power-up, about a minute, gone at power-off.',
             'An EEPROM that copies itself in would start on its own, but it needs a 28C64, counters and sequencing logic: about six chips. That is the **programmer**, on its own board: it plugs into J1 beside these switches and works them for you.']
    notes = notes + incode('loader')
    return page('Program loader', [('3 × ', '74x157'), ' + ', ('½ ', '74x21')],
                'Switches and a WRITE button that put a program into the empty RAM.', ''.join(b), notes, H=H)


# =============================================================== Programmer
def diode(x, y, back=False, color=TXT):
    """A diode from x to x + 40 on a wire at y; the bar is the cathode: right, or left with back=True."""
    a, k = (x + 10, x + 28) if not back else (x + 30, x + 12)
    return (wire(f'M{x} {y}H{x + 40}', color)
            + f'<path d="M{a} {y - 10}L{k} {y}L{a} {y + 10}z" fill="{BOX}" stroke="{color}" stroke-width="2.5"/>'
            + f'<path d="M{k} {y - 10}V{y + 10}" stroke="{color}" stroke-width="3"/>')


ULINE = ' text-decoration="underline"'


def ds(name, svg):
    """A chip name in the drawing that opens its datasheet, like the ones in the header."""
    return f'<a class="ds" href="{DS[name]}" target="_blank"><title>{name} datasheet (PDF)</title>{svg}</a>'


@module
def programmer():
    import eeprom
    b = []
    b.append(text(60, 200, 'The module', 26, INK, HEAD, weight=700)
             + mono(250, 200, 'a separate small board, on a ribbon to J1', 17, DIM))
    # the clock
    b.append('<a href="clock.svg">' + box(60, 250, 130, 70, '555', '≈ 1 kHz', BLUE) + '</a>')
    b.append(wire('M190 285H236', BLUE, arrow=True) + dot(212, 285, BLUE) + mono(246, 290, 'CLK', 15, DIM))
    b.append(wire('M212 285V222H500V265H535', BLUE) + text(300, 214, 'pclk', 16, BLUE, MONO, weight=700))
    # BOOT: clears the counters; a 10 µF capacitor does the same at power-up
    b.append('<circle cx="110" cy="440" r="26" fill="#1E2534" stroke="#E879A6" stroke-width="2.5"/>' + mono(110, 445, 'BOOT', 12, INK, 'middle', 700))
    b.append(wire('M136 440H236', PINK, arrow=True) + text(150, 430, ov('boot'), 16, PINK, MONO, weight=700) + mono(246, 445, ov('CLR'), 15, DIM))
    b.append(mono(60, 482, '10 kΩ up, 10 µF:', 14, DIM) + mono(60, 498, 'power-up boots too', 14, DIM))
    # the counters: c0..c7
    b.append('<a href="pc.svg">' + box(240, 240, 190, 320, None, None, AMB) + '</a>')
    b.append(ds('74x161', text(335, 540, '2 × 74x161' + WJ, 18, INK, MONO, 'middle', 700, ULINE)) + mono(335, 520, 'the count', 15, DIM, 'middle'))
    outs = [('c0', 290, TXT), ('c1', 315, TXT), ('c2–c5', 380, AMB), ('c6', 440, PINK), ('c7', 490, TXT)]
    for name, y, col in outs:
        b.append(mono(420, y + 5, name, 15, DIM, 'end') + wire(f'M430 {y}H470', col))
    b.append(wmark(452, 380, 4))
    b.append(label_in(240, 520, 'ENP') + label_in(240, 545, 'ENT'))
    # ~write~: step 0 of a cell, while the clock is low, while loading
    g, i, o = g_nor(530, 290, 3); b.append(g + ds('74x27', text(560, 250, '74x27' + WJ, 14, DIM, MONO, extra=ULINE)))
    b.append(wire(f'M470 {i[1][1]}H{i[1][0]}') + wire(f'M470 {i[2][1]}H{i[2][0]}'))
    g, j, p = g_not(590, 345, PINK); b.append(g)
    b.append(wire('M470 440H500V345H590', PINK) + dot(500, 440, PINK))
    g, k, q = g_nand(690, 300); b.append(g + ds('74x00', text(690, 266, '74x00' + WJ, 14, DIM, MONO, extra=ULINE)))
    b.append(wire(f'M{o[0]} {o[1]}H650V{k[0][1]}H{k[0][0]}') + text(600, 280, 'step 0', 14, DIM, MONO))
    b.append(wire(f'M{p[0]} 345H660V{k[1][1]}H{k[1][0]}', PINK) + text(668, 352, 'loading', 14, DIM, MONO))
    b.append(wire(f'M{q[0]} 300H940') + diode(940, 300, back=True, color=PINK) + wire('M980 300H1060', PINK, arrow=True))
    b.append(text(760, 290, ov('write'), 17, PINK, MONO, weight=700))
    # address: the cell, through four diodes
    b.append(wire('M470 380H940', AMB) + diode(940, 380, color=AMB) + wire('M980 380H1060', AMB, arrow=True) + wmark(1010, 380, 4))
    # ~run~: c6 through 220 Ω and a diode
    b.append(wire('M470 440H860', PINK) + text(760, 430, ov('run') + ' = c6', 17, PINK, MONO, weight=700))
    r, ra, rb = resistor(860, 440, horizontal=True, label='220 Ω', color=PINK); b.append(r)
    b.append(wire(f'M{rb[0]} 440H940', PINK) + diode(940, 440, back=True, color=PINK) + wire('M980 440H1060', PINK, arrow=True))
    # the EEPROM
    b.append('<a href="eeprom.svg">' + box(600, 560, 240, 190, None, None, AMB) + '</a>')
    b.append('<a href="eeprom.svg">' + mono(720, 735, 'inside →', 14, PINK, 'middle', 700) + '</a>')
    b.append(ds('28C64', text(720, 650, '28C64' + WJ, 22, INK, HEAD, 'middle', 700, ULINE)) + mono(720, 676, 'the library', 16, DIM, 'middle'))
    b.append(wire('M560 380V590H596', AMB, arrow=True) + dot(560, 380, AMB) + wmark(578, 590, 4) + mono(608, 595, 'A0–3', 14, DIM))
    b.append(wire('M540 490V620H596', TXT, arrow=True) + wire('M470 490H540') + mono(608, 625, 'A12', 14, DIM))
    b.append(wire('M520 440V710H596', PINK, arrow=True) + dot(520, 440, PINK) + mono(608, 715, ov('OE'), 14, DIM))
    b.append(wire('M840 640H940', AMB) + wmark(880, 640, 8) + mono(848, 630, 'D0–7', 14, DIM) + diode(940, 640, color=AMB) + wire('M980 640H1060', AMB, arrow=True) + wmark(1010, 640, 8))
    b.append(mono(900, 680, '14 diodes, BAT85', 14, DIM))
    # SELECT: program p on A4..A11, so p * 16
    b.append(box(620, 800, 200, 70, None, None, '#A8323A') + dip_row(640, 810, 0x01, 8, .75) + mono(720, 858, 'SELECT p', 14, INK, 'middle', 700))
    b.append(wire('M720 800V754', DIM, arrow=True) + wmark(720, 766, 8) + mono(832, 845, 'A4–11: p × 16', 14, DIM))
    # count enables
    g, i1, o1 = g_nand(250, 640); b.append(g + ds('74x00', text(250, 608, '74x00' + WJ, 14, DIM, MONO, extra=ULINE)))
    b.append(label_in(i1[0][0], i1[0][1], 'c6', PINK, 15) + label_in(i1[1][0], i1[1][1], 'c7', TXT, 15))
    b.append(wire(f'M{o1[0]} 640H360') + mono(368, 645, '→ ENT: stop at 192', 15, TXT))
    g, i2, o2 = g_nand(250, 740); b.append(g + ds('74x00', text(250, 708, '74x00' + WJ, 14, DIM, MONO, extra=ULINE)))
    b.append(label_in(i2[0][0], i2[0][1], 'c6', PINK, 15))
    b.append(wire(f'M{o2[0]} 740H360') + mono(368, 745, '→ ENP: wait for HLT', 15, TXT))
    # J1
    b.append('<a href="board-loader.svg">' + box(1064, 240, 210, 560, None, None, PINK) + '</a>')
    b.append(text(1169, 274, 'J1', 24, INK, HEAD, 'middle', 700) + mono(1169, 296, 'to the CPU board', 13, DIM, 'middle'))
    for y, t, n in ((330, 'WRITE', '15'), (390, 'A0–A3', '11–14'), (450, 'RUN', '16'), (650, 'D0–D7', '3–10'), (730, 'HALTED', '17')):
        b.append(text(1080, y, ov(t) if t in ('WRITE', 'RUN', 'HALTED') else t, 16, INK, MONO, weight=700) + mono(1262, y, n, 14, DIM, 'end'))
    b.append(wire(f'M1064 726H990V780H190V{i2[1][1]}H{i2[1][0]}', PINK) + text(850, 804, ov('halted') + ' from the CPU', 15, PINK, MONO))
    b.append(mono(1080, 770, '+5 V, GND: power', 13, DIM))

    # one cell: four counts
    y0 = 960
    b.append(text(60, y0, 'One cell: four counts, one write', 26, INK, HEAD, weight=700))
    X0, U = 220, 70
    xs = [X0 + U * k for k in range(9)]
    clk = [(X0, 1)] + [pt for k in range(8) for pt in ((xs[k] + U / 2, 0), (xs[k + 1], 1))][:-1]
    c0 = [(X0, 0)] + [(xs[k], k % 2) for k in range(1, 8)]
    c1 = [(X0, 0)] + [(xs[k], (k // 2) % 2) for k in range(1, 8)]
    wr = [(X0, 1), (xs[0] + U / 2, 0), (xs[1], 1), (xs[4] + U / 2, 0), (xs[5], 1)]
    rows = [('pclk', y0 + 70, BLUE, clk), ('c0', y0 + 130, TXT, c0), ('c1', y0 + 190, TXT, c1)]
    b.append(timing(X0, rows, xs[8]))
    yc = y0 + 230
    b.append(text(X0 - 16, yc + 6, 'cell', 18, AMB, MONO, 'end', 700))
    for k, lab in ((0, 'cell 0'), (4, 'cell 1')):
        b.append(f'<path d="M{xs[k] + 6} {yc - 14}L{xs[k + 4] - 6} {yc - 14}L{xs[k + 4]} {yc}L{xs[k + 4] - 6} {yc + 14}L{xs[k] + 6} {yc + 14}L{xs[k]} {yc}z" fill="none" stroke="{AMB}" stroke-width="2.5"/>'
                 + mono((xs[k] + xs[k + 4]) / 2, yc + 6, lab, 16, AMB, 'middle'))
    b.append(timing(X0, [(ov('write'), y0 + 310, PINK, wr)], xs[8]))
    for k in range(9):
        b.append(f'<path d="M{xs[k]} {y0 + 30}V{y0 + 320}" stroke="#2A3244" stroke-width="1" stroke-dasharray="3 5"/>')
    b.append(mono(xs[0] + U / 2, y0 + 350, 'writes: the cell moved half a clock ago', 15, PINK)
             + mono(xs[0] + U / 2, y0 + 372, 'and stays three counts more', 15, PINK))
    b.append(mono(xs[8] + 20, y0 + 76, 'counters step on', 15, DIM) + mono(xs[8] + 20, y0 + 96, 'each rising edge,', 15, DIM)
             + mono(xs[8] + 20, y0 + 116, 'with pclk high:', 15, DIM) + mono(xs[8] + 20, y0 + 136, ov('write') + ' stays high', 15, DIM))

    # the library
    y1 = y0 + 440
    b.append(text(60, y1, 'The library in the EEPROM', 26, INK, HEAD, weight=700))
    b.append(mono(60, y1 + 34, '16 bytes a slot, at p × 16; A12 (c7) picks the half. tools/eeprom.py writes it.', 17, DIM))
    rom = eeprom.image()
    rowsl = [(0x0000, 'splash 00: LDA [3], DSP, HLT, 00'), (0x0010, 'splash 01: shows 01'), (None, '… one per slot, to FF'),
             (0x1000, 'program 00: countdown.hex'), (0x1010, 'program 01: add.hex'), (0x1020, 'program 02: buttons.hex'),
             (0x1030, 'program 03: walk.hex'), (0x1040, 'program 04: empty, HLT at once')]
    for k, (ad, what) in enumerate(rowsl):
        y = y1 + 80 + k * 32
        if ad is None:
            b.append(mono(60, y, '…', 17, DIM) + mono(760, y, what, 16, DIM))
            continue
        b.append(mono(60, y, f'{ad:04X}', 17, AMB, weight=700) + mono(130, y, ' '.join(f'{v:02X}' for v in rom[ad:ad + 16]), 17, TXT)
                 + mono(760, y, what, 16, DIM))
    H = y1 + 80 + len(rowsl) * 32 + 20

    notes = ['# How it works',
             'A second front panel that works itself. It plugs into **J1** on the CPU board, whose pins are the same wires as the DATA and ADDRESS switches, WRITE and LOAD/RUN.',
             '**SELECT** picks program p, 00 to FF: eight switches on the EEPROM’s A4–A11, so the program sits at p × 16. **BOOT**, or power-up, clears two **74x161** counters, and the count does the rest.',
             '**Loading.** While c6 = 0 the programmer holds ~run~ low: the CPU waits, and its loader hands the RAM to J1. c2–c5 step through the 16 cells, the EEPROM puts each byte on D0–D7, and ~write~ pulses once per cell.',
             '**The number.** It loads twice. First a splash from the lower half: LDA [3], DSP, HLT, p. It lets go of ~run~; the CPU shows p and halts; ~halted~ lets the count go on. Then program p from the upper half (A12 = c7), and it lets go for good: the count stops at 192, the CPU runs p, and the display shows p until p shows something.',
             '**Diodes, not drivers.** Every line into the CPU goes through a diode. Onto DATA and ADDRESS it can only add 1s, as a switch would; onto ~write~ and ~run~ it can only pull low, as a button would. Idle, it adds nothing, so the switches still work and nothing fights. Leave them at 0 while it loads: a switch at 1 ORs into every byte.',
             '**Timing.** A cell takes four counts. ~write~ is low only in step 0 while the clock is low, so the address moved half a clock earlier and stays three counts after: the slow rise of ~write~ through its 10 kΩ pull-up never meets a new address. The counters change on rising edges, where the clock is high and holds ~write~ high: no glitch.',
             'Schottky diodes (BAT85) keep a low below 0.5 V. 220 Ω on ~run~ lets the gate empty the CPU’s 1 µF reset capacitor without overloading it.',
             '# J1: 2 × 10 pins',
             '1 +5 V · 2 GND · 3–10 D0–D7 · 11–14 A0–A3 · 15 ~write~ · 16 ~run~ · 17 ~halted~ · 18, 20 GND · 19 +5 V. The programmer runs on the CPU’s power.',
             '# Parts',
             'A 555 (with 1 kΩ, 68 kΩ, 10 nF), 2 × 74x161, a 74x27, a 74x00, a 28C64, an 8-way DIP switch and 8 × 10 kΩ, BOOT with 10 kΩ and 10 µF, 14 BAT85, 220 Ω, a 2 × 10 box header and a ribbon. Burn programmer/library.bin into the 28C64 with any EEPROM programmer: a TL866, or an Arduino as in Ben Eater’s build.']
    notes = notes + incode('programmer')
    return page('Programmer', [('', '555'), ' + ', ('2 × ', '74x161'), ' + ', ('', '74x27'), ' + ', ('', '74x00'), ' + ', ('', '28C64')],
                'A boot loader on its own board: it keys a program in from an EEPROM for you.', ''.join(b), notes, H=H)


# =============================================================== EEPROM (the programmer's 28C64)
def gnd(x, y, color=TXT):
    return wire(f'M{x} {y}V{y + 12}', color) + wire(f'M{x - 14} {y + 12}H{x + 14}M{x - 9} {y + 18}H{x + 9}M{x - 4} {y + 24}H{x + 4}', color)


def fg_cell(cx, y, burned):
    """A floating-gate transistor: control gate at cx, floating gate (amber) beside it, channel at cx + 24."""
    s = wire(f'M{cx} {y - 22}V{y + 22}', TXT, 3.5)
    s += f'<path d="M{cx + 11} {y - 22}V{y + 22}" stroke="{AMB}" stroke-width="5"/>'
    s += wire(f'M{cx + 24} {y - 30}V{y + 30}', TXT, 3.5)
    if burned:
        for k in range(4):
            s += f'<circle cx="{cx + 11}" cy="{y - 15 + k * 10}" r="3.2" fill="{BLUE}"/>'
    return s


@module
def eeprom():
    b = []
    b.append(text(60, 200, 'The chip: 28 pins', 26, INK, HEAD, weight=700) + mono(330, 200, 'as the programmer wires it', 17, DIM))
    X0, X1, Y0, Y1 = 180, 1120, 290, 370
    sp = (X1 - X0) / 14
    b.append(f'<rect x="{X0}" y="{Y0}" width="{X1 - X0}" height="{Y1 - Y0}" rx="6" fill="#15171B" stroke="{AMB}" stroke-width="2.5"/>'
             + f'<path d="M{X0} {(Y0 + Y1) / 2 - 12}a12 12 0 0 1 0 24" fill="none" stroke="{AMB}" stroke-width="2.5"/>')
    b.append(ds('28C64', text((X0 + X1) / 2, (Y0 + Y1) / 2 + 8, '28C64' + WJ, 22, INK, HEAD, 'middle', 700, ULINE)))
    pins = {1: ('RDY', 'n.c.', DIM), 2: ('A12', 'c7', TXT), 3: ('A7', 'p3', RED), 4: ('A6', 'p2', RED), 5: ('A5', 'p1', RED),
            6: ('A4', 'p0', RED), 7: ('A3', 'c5', AMB), 8: ('A2', 'c4', AMB), 9: ('A1', 'c3', AMB), 10: ('A0', 'c2', AMB),
            11: ('I/O0', 'D0', AMB), 12: ('I/O1', 'D1', AMB), 13: ('I/O2', 'D2', AMB), 14: ('GND', '0 V', RED),
            15: ('I/O3', 'D3', AMB), 16: ('I/O4', 'D4', AMB), 17: ('I/O5', 'D5', AMB), 18: ('I/O6', 'D6', AMB), 19: ('I/O7', 'D7', AMB),
            20: ('CE', 'GND', PINK), 21: ('A10', 'p6', RED), 22: ('OE', 'c6', PINK), 23: ('A11', 'p7', RED), 24: ('A9', 'p5', RED),
            25: ('A8', 'p4', RED), 26: ('NC', '', DIM), 27: ('WE', '+5 V', PINK), 28: ('VCC', '+5 V', GREEN)}
    for k, (name, to, col) in pins.items():
        bottom = k <= 14
        x = X0 + sp * ((k - 1) if bottom else (28 - k)) + sp / 2
        nm = ov(name) if name in ('CE', 'OE', 'WE') else name
        if bottom:
            b.append(wire(f'M{x:g} {Y1}V{Y1 + 22}', DIM, 5) + mono(x, Y1 - 10, str(k), 12, DIM, 'middle')
                     + text(x, Y1 + 44, nm, 15, INK, MONO, 'middle', 700) + mono(x, Y1 + 66, to, 15, col, 'middle'))
        else:
            b.append(wire(f'M{x:g} {Y0 - 22}V{Y0}', DIM, 5) + mono(x, Y0 + 20, str(k), 12, DIM, 'middle')
                     + text(x, Y0 - 34, nm, 15, INK, MONO, 'middle', 700) + mono(x, Y0 - 56, to, 15, col, 'middle'))
    b.append(mono(X1 + 24, 262, 'c: the count', 15, AMB) + mono(X1 + 24, 284, 'p: SELECT', 15, RED)
             + mono(X1 + 24, 306, 'D: diodes → J1', 15, AMB))
    b.append('<a href="programmer.svg">' + text(X1 + 24, 340, '← the programmer', 16, PINK, SANS, weight=700) + '</a>')

    # inside: one byte of 8192, two of its bits
    y0 = 530
    b.append(text(60, y0, 'Inside: one byte of 8192, two of its eight bits', 26, INK, HEAD, weight=700))
    RW = y0 + 70
    b.append(arrow_in(40, RW + 40, 136, 'A0–A12', DIM) + wmark(100, RW + 40, 13, side='down'))
    b.append(box(140, RW + 5, 170, 70, 'row decoder', '13 → 8192 rows', TXT, tsize=19))
    b.append(wire(f'M310 {RW + 40}H330V{RW}H1110', AMB) + mono(340, RW - 10, 'row k: 1 when the address is k', 16, AMB))
    TY = RW + 150
    for i, (cx, burned) in enumerate(((470, False), (790, True))):
        b.append(wire(f'M{cx - 40} {RW}V{TY}H{cx}', AMB) + dot(cx - 40, RW, AMB))
        b.append(fg_cell(cx, TY, burned))
        bx = cx + 70
        r, ra, rb = resistor(bx, RW + 18); b.append(r + mono(bx, RW + 12, '+5 V', 14, GREEN, 'middle'))
        b.append(wire(f'M{bx} {RW + 78}V{TY - 28}H{cx + 24}') + dot(bx, RW + 96))
        b.append(wire(f'M{cx + 24} {TY + 28}H{bx}V{TY + 56}') + gnd(bx, TY + 56))
        g, gi, go = g_not(bx + 40, RW + 96); b.append(g + wire(f'M{bx} {RW + 96}H{bx + 40}'))
        b.append(mono(bx + 6, RW + 130, 'bit line', 14, DIM))
        gb, ib, ob, eb = g_buf(bx + 110, RW + 96, en_low=False); b.append(gb)
        b.append(wire(f'M{go[0]} {RW + 96}H{ib[0][0]}'))
        b.append(wire(f'M{ob[0]} {RW + 96}H{ob[0] + 20}V{TY + 150}', AMB, arrow=True)
                 + text(ob[0] + 20, TY + 172, f'I/O{i}', 16, AMB, MONO, 'middle', 700))
        b.append(wire(f'M{eb[0]} {TY + 110}V{eb[1]}', PINK) + dot(eb[0], TY + 110, PINK))
    b.append(text(400, TY + 215, 'Bit 0, erased: no charge on its floating gate (amber). Row k on: it conducts, the bit line goes low, I/O0 reads 1.', 16, TXT, SANS)
             + text(400, TY + 240, 'Bit 1, burned: electrons (blue) trapped there cancel the row. It stays off, the line stays high, I/O1 reads 0.', 16, TXT, SANS))
    b.append(box(1150, RW + 40, 130, 200, None, None, DIM, dash='8 6') + mono(1215, RW + 130, '6 more:', 15, DIM, 'middle')
             + mono(1215, RW + 152, 'I/O2–I/O7', 15, DIM, 'middle'))
    # read enable: CE and OE both low
    g, gi, go = g_nor(160, TY + 110); b.append(g)
    b.append(label_in(gi[0][0], gi[0][1], ov('CE'), PINK) + label_in(gi[1][0], gi[1][1], ov('OE'), PINK))
    b.append(wire(f'M{go[0]} {TY + 110}H{1000}', PINK) + mono(go[0] + 10, TY + 100, 'read', 16, PINK))
    b.append(mono(60, TY + 160, ov('CE') + ' = GND, ' + ov('OE') + ' = c6:', 15, DIM) + mono(60, TY + 180, 'drives only while loading', 15, DIM))

    # burning
    y2 = TY + 320
    b.append(text(60, y2, 'Burning a byte: in a TL866, never on the programmer', 26, INK, HEAD, weight=700))
    steps = [('1  ' + ov('WE') + ' pulses low', ['the chip latches the', 'address and the byte']),
             ('2  charge pump', ['about 15–20 V, made', 'from 5 V on the chip;', 'electrons tunnel through', 'a thin oxide, on or off', 'the floating gate']),
             ('3  up to 10 ms', ['then it reads again;', 'until then I/O7 gives', 'the byte’s bit 7 flipped', '(DATA polling)'])]
    for k, (h, lines) in enumerate(steps):
        x = 60 + k * 420
        b.append(box(x, y2 + 30, 380, 190, None, None, AMB if k != 1 else BLUE))
        b.append(text(x + 20, y2 + 66, h, 19, INK, MONO, weight=700))
        for j, ln in enumerate(lines):
            b.append(mono(x + 20, y2 + 100 + j * 22, ln, 16, TXT))
        if k < 2:
            b.append(wire(f'M{x + 380} {y2 + 125}H{x + 416}', DIM, arrow=True))
    H = y2 + 260

    notes = ['# How it works',
             'An **EEPROM** is memory that keeps its bytes with the power off, for ten years or more. The programmer’s **library** lives here: every splash and every program, 8 KB.',
             'Each bit is one **floating-gate transistor**. Its control gate is on the row wire; under it sits a second gate wired to nothing, sealed in insulating oxide. Electrons put there stay there.',
             '**Reading** is quick, about 150 ns. The address picks a row; each transistor in it either conducts and pulls its bit line low, or stays off and leaves the line high. An inverter and a tri-state buffer put the bit on its I/O pin while ~CE~ and ~OE~ are both low.',
             'An **erased** cell has no charge, conducts and reads 1: a blank chip reads FF. Charge on the floating gate cancels the row voltage, so the cell stays off and reads 0.',
             '**Burning** is slow: about 15–20 V, made on the chip, pushes electrons through the thin oxide by tunnelling, up to 10 ms a write (64 bytes at once in page mode). The oxide wears: about 100,000 writes per cell. Reading never wears it.',
             'Drawn here as one row per byte, like the RAM page. The real chip folds its 65,536 cells into a square of rows and columns, and a column mux picks 8 of each row: the same idea, shorter wires.',
             '**On the programmer** ~WE~ is tied to +5 V, so it only reads. ~CE~ is on ground, and ~OE~ = c6 lets it drive the data lines only while the programmer is loading. A0–A3 are the cell, A4–A11 SELECT, A12 splash or program.']
    notes = notes + incode('eeprom')
    return page('EEPROM', [('', '28C64')], 'The programmer’s library: 8192 bytes that stay when the power goes off.',
                ''.join(b), notes, H=H, back=('programmer.svg', '← programmer'))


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
    names = ['HLT', 'LDA', 'ADD', 'SUB', 'STA', 'BTN', 'JMP', 'JZ', 'DSP']
    for i, nm in enumerate(names):
        y = dy + 50 + i * 30
        b.append(text(dx + 142, y + 5, str(i), 14, DIM, MONO, 'end'))
        b.append(wire(f'M{dx + 150} {y}H{dx + 180}') + text(dx + 188, y + 6, ov(nm), 17, INK, MONO, weight=700))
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
    # ④ CS̄ = NOT BTN̄
    g, i, o = g_not(320, 820); b.append(g + tag(320, 796, '74x04') + label_in(320, 820, ov('BTN')))
    b.append(out_num(o[0], 820, 560, 4, 'RAM chip select (' + ov('CS') + ')'))
    # ⑤ WE̅ = NAND(STA, clk̅)
    g, i, o = g_not(240, 886); b.append(g + tag(240, 862, '74x04') + label_in(240, 886, ov('STA')))
    g, j, p = g_nand(380, 900); b.append(g + tag(380, 870, '74x00'))
    b.append(wire(f'M{o[0]} 886H{j[0][0]}') + label_in(j[1][0], j[1][1], ov('clk'), BLUE))
    b.append(out_num(p[0], 900, 560, 5, 'RAM write (' + ov('WE') + ')') + mono(600, 928, '…AND ' + ov('write') + ', the loader’s', 15, DIM))
    # ⑩ SUB = NOT SUB̄
    g, i, o = g_not(320, 990); b.append(g + tag(320, 966, '74x04') + label_in(320, 990, ov('SUB')))
    b.append(out_num(o[0], 990, 560, 10, 'SUB'))
    # ⑦ = NAND(ADD̄, SUB̄)
    X = 830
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
    b.append(label_in(X + 30, 990, ov('DSP')) + out_num(X + 30, 990, 1000, 9, 'Display latch (' + ov('LE') + ')'))
    b.append(label_in(X + 30, 1040, ov('BTN')) + out_num(X + 30, 1040, 1000, 11, 'BTN → B, 74x244'))
    # the same in Boolean algebra, one line per output
    import re
    def eq(t):
        return re.sub(r'~([^~]+)~', lambda m: ov(m.group(1)), html.escape(t, quote=False))
    lines = [(None, '~clk~ = ¬(~halted~ & 555),  clk = ¬~clk~', 'the 555 passes only while not halted'),
             (2, 'PC ~LOAD~ = ~JMP~ & ¬(¬~JZ~ & Z)', 'PC loads on JMP | JZ & Z'),
             (4, 'RAM ~CS~ = ¬~BTN~', '= BTN: RAM off'),
             (5, 'RAM ~WE~ = ¬(¬~STA~ & ~clk~) & ~write~', 'STA while clk is low; WRITE in LOAD'),
             (10, 'SUB = ¬~SUB~', '= SUB'),
             (7, 'A mux S = ¬(~ADD~ & ~SUB~)', '= ADD | SUB'),
             (8, 'A ~E~ = (~LDA~ & ~ADD~) & (~SUB~ & ~BTN~)', 'A loads on LDA | ADD | SUB | BTN'),
             (9, 'display ~LE~ = ~DSP~', 'a plain wire'),
             (11, 'B, 74x244 = ~BTN~', 'a plain wire')]
    y0 = 1110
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
             '**Gates.** The decoder outputs are active low, so “ADD or SUB” is a NAND of ~ADD~ and ~SUB~, and “none of LDA, ADD, SUB, BTN” is an AND of all four.',
             '⑤ ~WE~ is low only while clk is low in a STA tick, so the address is steady before the RAM writes.',
             'Used: 4 NAND, 4 AND, 5 of the 6 NOT gates.',
             '**Loading.** While a program is keyed in, the LOAD/RUN switch holds ~reset~ low, so the CPU waits in FETCH at address 0. ⑤ passes through the **loader**’s AND gate, where WRITE can pull ~WE~ low too.']
    notes = notes + incode('control')
    return page('Control', [('', '74x74'), ' + ', ('', '74x154'), ' + ', ('', '74x00'), ' + ', ('', '74x08'), ' + ', ('', '74x04')],
                'Two flip-flops, a decoder and a handful of gates: the CPU’s conductor.', ''.join(b), notes, H=H)


if __name__ == '__main__':
    only = ARGS.only
    for name, fn in MODS.items():
        if only and name not in only:
            continue
        svg, y = fn()
        stem = name.removesuffix('_page')
        open(os.path.join(OUT, f"{stem}.svg"), 'w').write(rabbit_mark(svg, 'modules/' + stem))
        print(name, 'notes end y', int(y))
