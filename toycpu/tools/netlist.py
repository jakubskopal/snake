"""The toy CPU as a board netlist: which pin of which part connects to what.

One source for three things: the board drawing (board.py), the wiring list (wiring.py)
and a structural Verilog model of the board (wiring.py), which runs the same test
programs as toycpu.v, so the wiring list is checked by simulation.

Two stages of the board come from this one file: TOYCPU_STAGE=base is the CPU alone
(26 chips, the RAM filled from outside by the simulation), TOYCPU_STAGE=loader (the
default) adds the program loader at the front. The loader's parts and wires are marked
`if LOADER`.

Board positions are in holes (2.54 mm) from the top-left corner of the board.
Chips sit notch-left: pin 1 is bottom left, the last pin top left.
"""
import os
STAGE = os.environ.get('TOYCPU_STAGE', 'loader')
assert STAGE in ('base', 'loader'), STAGE
LOADER = STAGE == 'loader'

# ---------------------------------------------------------------- pinouts (datasheets)
QUAD2 = {'1A': 1, '1B': 2, '1Y': 3, '2A': 4, '2B': 5, '2Y': 6, 'GND': 7,      # 74x00, 08, 86
         '3Y': 8, '3A': 9, '3B': 10, '4Y': 11, '4A': 12, '4B': 13, 'VCC': 14}
PINOUT = {
    '74x00': QUAD2, '74x08': QUAD2, '74x86': QUAD2,
    '74x02': {'1Y': 1, '1A': 2, '1B': 3, '2Y': 4, '2A': 5, '2B': 6, 'GND': 7,
              '3A': 8, '3B': 9, '3Y': 10, '4A': 11, '4B': 12, '4Y': 13, 'VCC': 14},
    '74x04': {'1A': 1, '1Y': 2, '2A': 3, '2Y': 4, '3A': 5, '3Y': 6, 'GND': 7,
              '4Y': 8, '4A': 9, '5Y': 10, '5A': 11, '6Y': 12, '6A': 13, 'VCC': 14},
    '74x21': {'1A': 1, '1B': 2, 'NC1': 3, '1C': 4, '1D': 5, '1Y': 6, 'GND': 7,
              '2Y': 8, '2A': 9, '2B': 10, 'NC2': 11, '2C': 12, '2D': 13, 'VCC': 14},
    '74x74': {'1CLR': 1, '1D': 2, '1CLK': 3, '1PRE': 4, '1Q': 5, '1QN': 6, 'GND': 7,
              '2QN': 8, '2Q': 9, '2PRE': 10, '2CLK': 11, '2D': 12, '2CLR': 13, 'VCC': 14},
    '74x157': {'S': 1, '1A': 2, '1B': 3, '1Y': 4, '2A': 5, '2B': 6, '2Y': 7, 'GND': 8,
               '3Y': 9, '3B': 10, '3A': 11, '4Y': 12, '4B': 13, '4A': 14, 'G': 15, 'VCC': 16},
    '74x161': {'CLR': 1, 'CLK': 2, 'A': 3, 'B': 4, 'C': 5, 'D': 6, 'ENP': 7, 'GND': 8,
               'LOAD': 9, 'ENT': 10, 'QD': 11, 'QC': 12, 'QB': 13, 'QA': 14, 'RCO': 15, 'VCC': 16},
    '74x189': {'A0': 1, 'CS': 2, 'WE': 3, 'D1': 4, 'O1': 5, 'D2': 6, 'O2': 7, 'GND': 8,
               'O3': 9, 'D3': 10, 'O4': 11, 'D4': 12, 'A3': 13, 'A2': 14, 'A1': 15, 'VCC': 16},
    '74x244': {'1G': 1, '1A1': 2, '2Y4': 3, '1A2': 4, '2Y3': 5, '1A3': 6, '2Y2': 7, '1A4': 8, '2Y1': 9, 'GND': 10,
               '2A1': 11, '1Y4': 12, '2A2': 13, '1Y3': 14, '2A3': 15, '1Y2': 16, '2A4': 17, '1Y1': 18, '2G': 19, 'VCC': 20},
    '74x283': {'S2': 1, 'B2': 2, 'A2': 3, 'S1': 4, 'A1': 5, 'B1': 6, 'C0': 7, 'GND': 8,
               'C4': 9, 'S4': 10, 'B4': 11, 'A4': 12, 'S3': 13, 'A3': 14, 'B3': 15, 'VCC': 16},
    '74x377': {'E': 1, '1Q': 2, '1D': 3, '2D': 4, '2Q': 5, '3Q': 6, '3D': 7, '4D': 8, '4Q': 9, 'GND': 10,
               'CLK': 11, '5Q': 12, '5D': 13, '6D': 14, '6Q': 15, '7Q': 16, '7D': 17, '8D': 18, '8Q': 19, 'VCC': 20},
    '74x154': {**{f'Y{i}': i + 1 for i in range(11)}, 'GND': 12, **{f'Y{i}': i + 2 for i in range(11, 16)},
               'G1': 18, 'G2': 19, 'D': 20, 'C': 21, 'B': 22, 'A': 23, 'VCC': 24},
    'DM9368': {'A1': 1, 'A2': 2, 'LE': 3, 'RBO': 4, 'RBI': 5, 'A3': 6, 'A0': 7, 'GND': 8,
               'e': 9, 'd': 10, 'c': 11, 'b': 12, 'a': 13, 'g': 14, 'f': 15, 'VCC': 16},
    '555': {'GND': 1, 'TRIG': 2, 'OUT': 3, 'RESET': 4, 'CTRL': 5, 'THR': 6, 'DIS': 7, 'VCC': 8},
    # a common-cathode 0.56" digit (5161AS style): pins 1–5 along the bottom, 6–10 along the top
    'digit': {'e': 1, 'd': 2, 'K1': 3, 'c': 4, 'DP': 5, 'b': 6, 'a': 7, 'K2': 8, 'f': 9, 'g': 10},
    # a DIP switch: position k joins pin k (bottom row) and the pin across from it (top row)
    'dip8': {str(k): k for k in range(1, 17)}, 'dip4': {str(k): k for k in range(1, 9)},
    # a bussed resistor network (SIP): pin 1 is common to all, one resistor to each other pin
    'rn9': {str(k): k for k in range(1, 10)}, 'rn5': {str(k): k for k in range(1, 6)},
    'toggle': {'1': 1, '2': 2},
    # the programmer connector: a 2 × 10 box header, odd pins on the row nearer the board's edge
    'hdr20': {**{n: k for k, n in enumerate(['5V', 'GND', 'D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'A0', 'A1', 'A2', 'A3',
                                              'WRITE', 'RUN', 'HALTED', 'GND2', '5V2', 'GND3'], 1)}},
    'button': {'1': 1, '2': 2}, 'R': {'1': 1, '2': 2}, 'C': {'+': 1, '-': 2}, 'pot': {'1': 1, 'W': 2},
}
# pins that drive their net (everything else is an input)
OUTPUTS = {
    '74x00': {'1Y', '2Y', '3Y', '4Y'}, '74x08': {'1Y', '2Y', '3Y', '4Y'}, '74x86': {'1Y', '2Y', '3Y', '4Y'},
    '74x02': {'1Y', '2Y', '3Y', '4Y'}, '74x04': {f'{i}Y' for i in range(1, 7)}, '74x21': {'1Y', '2Y'},
    '74x74': {'1Q', '1QN', '2Q', '2QN'}, '74x157': {'1Y', '2Y', '3Y', '4Y'}, '74x161': {'QA', 'QB', 'QC', 'QD', 'RCO'},
    '74x189': {'O1', 'O2', 'O3', 'O4'}, '74x244': {'1Y1', '1Y2', '1Y3', '1Y4', '2Y1', '2Y2', '2Y3', '2Y4'},
    '74x283': {'S1', 'S2', 'S3', 'S4', 'C4'}, '74x377': {f'{i}Q' for i in range(1, 9)},
    '74x154': {f'Y{i}' for i in range(16)}, 'DM9368': {'a', 'b', 'c', 'd', 'e', 'f', 'g', 'RBO'}, '555': {'OUT'},
}

# ---------------------------------------------------------------- the parts and where they sit
# ref: (type, role, page, x, y); for chips (x, y) is pin 1's column and the top pin row
CHIPS = {
    'U1': ('555', 'clock', 'clock', 7, 4), 'U2': ('74x74', 'fetch, halt', 'control', 18, 4),
    'U3': ('74x154', 'opcode decoder', 'control', 29, 4), 'U4': ('74x00', 'control', 'control', 45, 4),
    'U5': ('74x08', 'control', 'control', 56, 4), 'U6': ('74x04', 'control', 'control', 67, 4),
    'U7': ('74x161', 'PC', 'pc', 4, 16), 'U8': ('74x157', 'address mux', 'addrmux', 15, 16),
    'U9': ('74x189', 'RAM bits 0–3', 'memory', 26, 16), 'U10': ('74x189', 'RAM bits 4–7', 'memory', 37, 16),
    'U11': ('74x04', 'RAM out 0–5', 'memory', 48, 16), 'U12': ('74x04', 'RAM out 6–7', 'memory', 58, 16),
    'U13': ('74x377', 'IR', 'ir', 69, 16),
    'U14': ('74x74', 'B latches', 'buttons', 4, 25), 'U15': ('74x244', 'buttons → data', 'buttons', 15, 25),
    'U16': ('74x157', 'A mux 0–3', 'amux', 29, 25), 'U17': ('74x157', 'A mux 4–7', 'amux', 40, 25),
    'U18': ('74x377', 'A', 'areg', 51, 25), 'U19': ('74x02', 'A = 0 ?', 'zero', 65, 25), 'U20': ('74x21', 'A = 0 ?, write' if LOADER else 'A = 0 ?', 'zero', 76, 25),
    'U21': ('74x86', 'SUB: flip m', 'adder', 4, 34), 'U22': ('74x86', 'SUB: flip m', 'adder', 15, 34),
    'U23': ('74x283', 'adder 0–3', 'adder', 26, 34), 'U24': ('74x283', 'adder 4–7', 'adder', 37, 34),
    'U25': ('DM9368', 'high digit', 'display', 65, 34), 'U26': ('DM9368', 'low digit', 'display', 77, 34),
}
if LOADER:   # the program loader, in the room at the front: switches or CPU onto the RAM's address and data pins
    CHIPS.update({'U27': ('74x157', 'load data 0–3', 'loader', 32, 46), 'U28': ('74x157', 'load data 4–7', 'loader', 43, 46),
                  'U29': ('74x157', 'load address', 'loader', 54, 46)})
ROWS = [(2, 12, ['U1', 'U2', 'U3', 'U4', 'U5', 'U6']), (14, 21, ['U7', 'U8', 'U9', 'U10', 'U11', 'U12', 'U13']),
        (23, 30, ['U14', 'U15', 'U16', 'U17', 'U18', 'U19', 'U20']), (32, 39, ['U21', 'U22', 'U23', 'U24', 'U25', 'U26'])]
if LOADER:
    ROWS.append((44, 51, ['U27', 'U28', 'U29']))
# other parts: ref: (type, value, {pin: (x, y)})
PARTS = {
    'DS1': ('digit', 'high digit', None), 'DS2': ('digit', 'low digit', None),
    'SW1': ('button', 'RED', {'1': (4, 47), '2': (6, 49)}), 'SW2': ('button', 'GREEN', {'1': (12, 47), '2': (14, 49)}),
    'SW3': ('button', 'RESET', {'1': (21, 47), '2': (23, 49)}),
    'R1': ('R', '10 kΩ', {'1': (9, 44), '2': (9, 48)}), 'R2': ('R', '10 kΩ', {'1': (17, 44), '2': (17, 48)}),
    'R3': ('R', '10 kΩ', {'1': (26, 44), '2': (26, 48)}),
    'C30': ('C', '1 µF', {'+': (28, 48), '-': (28, 50)}),
    'R4': ('R', '1 kΩ', {'1': (12, 2), '2': (12, 6)}), 'R5': ('R', '1 kΩ', {'1': (14, 3), '2': (14, 7)}),
    'RV1': ('pot', '100 kΩ', {'1': (3, 7), 'W': (4, 7)}),
    'C28': ('C', '10 µF', {'+': (13, 9), '-': (13, 11)}), 'C29': ('C', '10 nF', {'+': (11, 9), '-': (11, 11)}),
}
# the loader's front panel: DATA and ADDRESS DIP switches (their top pins are the signals,
# the bottom pins go to +5 V), a pull-down network above each, WRITE and the LOAD/RUN switch
def _dip(x, n, y=56):
    return {**{str(k): (x + k - 1, y + 3) for k in range(1, n + 1)}, **{str(2 * n + 1 - k): (x + k - 1, y) for k in range(1, n + 1)}}


def _sip(x1, n, y=53):
    """Pin 1 at x1, the others leftwards, one above each switch."""
    return {str(k): (x1 - k + 1, y) for k in range(1, n + 1)}


J1_X = 64
if LOADER:
    PARTS.update({
      'SW4': ('dip8', 'DATA', _dip(31, 8)), 'RN1': ('rn9', '8 × 10 kΩ', _sip(39, 9)),
      'SW5': ('dip4', 'ADDRESS', _dip(42, 4)), 'RN2': ('rn5', '4 × 10 kΩ', _sip(46, 5)),
      'SW6': ('button', 'WRITE', {'1': (49, 56), '2': (51, 58)}), 'R6': ('R', '10 kΩ', {'1': (53, 52), '2': (53, 56)}),
      'SW7': ('toggle', 'LOAD / RUN', {'1': (57, 56), '2': (57, 58)}),
      # the programmer plugs in here and works the same switches and buttons
      'J1': ('hdr20', 'PROGRAMMER', {n: (J1_X + (k - 1) // 2, 59 if k % 2 else 58) for n, k in PINOUT['hdr20'].items()}),
    })
DIGIT_AT = {'DS1': (66, 43), 'DS2': (78, 43)}
for d, (x, y) in DIGIT_AT.items():
    pins = {**{n: (x + n - 1, y + 7) for n in range(1, 6)}, **{n: (x + 10 - n, y) for n in range(6, 11)}}
    PARTS[d] = ('digit', PARTS[d][1], {k: pins[v] for k, v in PINOUT['digit'].items()})


def pin_xy(ref, pin):
    """Board position (in holes) of a pin."""
    if ref in CHIPS:
        t, _, _, x, y = CHIPS[ref]
        n = max(PINOUT[t].values())
        wide = 6 if t == '74x154' else 3
        p = PINOUT[t][pin]
        return (x + p - 1, y + wide) if p <= n // 2 else (x + n - p, y)
    return PARTS[ref][2][pin]


def ptype(ref):
    return CHIPS[ref][0] if ref in CHIPS else PARTS[ref][0]


# ---------------------------------------------------------------- the connections
NETS = {}       # name -> [(ref, pin)]
DESC = {}       # name -> what the wire carries


def con(net, *ends, desc=None):
    for e in ends:
        ref, pin = e.split('.')
        assert pin in PINOUT[ptype(ref)], e
        NETS.setdefault(net, []).append((ref, pin))
    if desc:
        DESC[net] = desc


def bus(fmt, n, ends, desc):
    """n parallel wires: ends are format strings with {i}, or lists of n pins."""
    for i in range(n):
        con(fmt.format(i=i), *[e[i] if isinstance(e, list) else e.format(i=i) for e in ends], desc=desc.format(i=i))


Q377 = [f'{i}Q' for i in range(1, 9)]
D377 = [f'{i}D' for i in range(1, 9)]
MUXA, MUXB, MUXY = ['1A', '2A', '3A', '4A'], ['1B', '2B', '3B', '4B'], ['1Y', '2Y', '3Y', '4Y']
X86A, X86B, X86Y = ['1A', '2A', '3A', '4A'], ['1B', '2B', '3B', '4B'], ['1Y', '2Y', '3Y', '4Y']
P = lambda ref, pins: [f'{ref}.{p}' for p in pins]

# power: every chip's VCC and GND pins go to the rails
POWER = {'VCC': [], 'GND': []}
for ref, (t, *_r) in CHIPS.items():
    POWER['VCC'].append((ref, 'VCC'))
    POWER['GND'].append((ref, 'GND'))
TIE = {'VCC': [], 'GND': []}   # inputs held at a fixed level


def tie(level, *ends):
    for e in ends:
        ref, pin = e.split('.')
        assert pin in PINOUT[ptype(ref)], e
        TIE[level].append((ref, pin))


# clock: the 555 astable, gated by halt
con('osc', 'U1.OUT', 'U4.2A', desc='555 output: the free-running clock')
con('dis', 'U1.DIS', 'R4.2', 'R5.1', desc='555 discharge, between the two timing resistors')
con('rv', 'R5.2', 'RV1.1', desc='1 kΩ to the speed pot')
con('thr', 'U1.THR', 'U1.TRIG', 'RV1.W', 'C28.+', desc='555 threshold and trigger, on the timing capacitor')
con('ctrl', 'U1.CTRL', 'C29.+', desc='555 control voltage, decoupled')
tie('VCC', 'U1.RESET', 'R4.1')
tie('GND', 'C28.-', 'C29.-')
con('halted_n', 'U2.2QN', 'U4.2B', desc='~halted~: high while running')
con('clk_n', 'U4.2Y', 'U6.1A', 'U4.3B', desc='~clk~: the gated clock, inverted')
con('clk', 'U6.1Y', 'U2.1CLK', 'U7.CLK', 'U13.CLK', 'U18.CLK', desc='clk: PC, IR, A and the phase flip-flop step on its rising edge')
# phase and halt flip-flops
if LOADER:
    con('reset_n', 'SW3.1', 'R3.2', 'C30.+', 'U2.1CLR', 'U2.2CLR', 'U7.CLR', 'U14.1CLR', 'U14.2CLR',
        'SW7.1', 'SW6.2', 'U27.S', 'U28.S', 'U29.S',
        desc='~reset~ (= ~run~): low while RESET is pressed, LOAD/RUN is at LOAD, the programmer pulls it (and briefly at power-up); low also hands the RAM to the loader')
else:
    con('reset_n', 'SW3.1', 'R3.2', 'C30.+', 'U2.1CLR', 'U2.2CLR', 'U7.CLR', 'U14.1CLR', 'U14.2CLR',
        desc='~reset~: low while RESET is pressed (and briefly at power-up)')
tie('VCC', 'R3.1')
tie('GND', 'SW3.2', 'C30.-')
con('execute', 'U2.1Q', 'U8.S', 'U13.E', desc='EXECUTE ① ⑥: address mux select, IR load (~E~)')
con('fetch', 'U2.1QN', 'U2.1D', 'U3.G1', 'U7.ENP', 'U7.ENT', desc='FETCH ③: phase toggle, decoder enable, PC count')
tie('VCC', 'U2.1PRE', 'U2.2D')
tie('GND', 'U2.2CLK')
con('halted', 'U2.2Q', desc='halted (only the simulation reads it)')
# decoder
bus('op{i}', 4, [['U13.5Q', 'U13.6Q', 'U13.7Q', 'U13.8Q'], ['U3.A', 'U3.B', 'U3.C', 'U3.D']], 'opcode bit {i}: IR to the decoder')
tie('GND', 'U3.G2')
con('HLT_n', 'U3.Y0', 'U2.2PRE', desc='~HLT~: sets the halt flip-flop')
con('LDA_n', 'U3.Y1', 'U5.2A', desc='~LDA~')
con('ADD_n', 'U3.Y2', 'U5.2B', 'U4.4A', desc='~ADD~')
con('SUB_n', 'U3.Y3', 'U5.3A', 'U4.4B', 'U6.4A', desc='~SUB~')
con('STA_n', 'U3.Y4', 'U6.3A', desc='~STA~')
con('BTN_n', 'U3.Y5', 'U5.3B', 'U6.2A', 'U14.1CLK', 'U14.2CLK', 'U15.1G', 'U15.2G',
    desc='~BTN~ ⑪: buffer on, button latches clear when it ends')
con('JMP_n', 'U3.Y6', 'U5.1A', desc='~JMP~')
con('JZ_n', 'U3.Y7', 'U6.5A', desc='~JZ~')
con('DSP_n', 'U3.Y8', 'U25.LE', 'U26.LE', desc='~DSP~ ⑨: display latch')
# control gates
con('JZ', 'U6.5Y', 'U4.1A', desc='JZ')
con('Z', 'U20.1Y', 'U4.1B', desc='Z: A is zero')
con('jz_take_n', 'U4.1Y', 'U5.1B', desc='¬(JZ & Z)')
con('LOAD_n', 'U5.1Y', 'U7.LOAD', desc='~LOAD~ ②: PC loads n')
con('CS_n', 'U6.2Y', 'U9.CS', 'U10.CS', desc='~CS~ ④: RAM off during BTN')
con('STA', 'U6.3Y', 'U4.3A', desc='STA')
if LOADER:
    con('sta_we_n', 'U4.3Y', 'U20.2A', desc='~WE~ from STA')
    con('WE_n', 'U20.2Y', 'U9.WE', 'U10.WE', desc='~WE~ ⑤: RAM write, from STA or the WRITE button')
else:
    con('WE_n', 'U4.3Y', 'U9.WE', 'U10.WE', desc='~WE~ ⑤: RAM write')
con('SUB', 'U6.4Y', 'U23.C0', *[f'U21.{p}' for p in X86B], *[f'U22.{p}' for p in X86B], desc='SUB ⑩: flip m, carry in')
con('amux_s', 'U4.4Y', 'U16.S', 'U17.S', desc='⑦ A input mux select: ADD or SUB')
con('lda_add_n', 'U5.2Y', 'U5.4A', desc='~LDA~ & ~ADD~')
con('sub_btn_n', 'U5.3Y', 'U5.4B', desc='~SUB~ & ~BTN~')
con('A_E_n', 'U5.4Y', 'U18.E', desc='⑧ A load (~E~)')
tie('GND', 'U6.6A')
# PC and the address mux
bus('n{i}', 4, [['U13.1Q', 'U13.2Q', 'U13.3Q', 'U13.4Q'], ['U7.A', 'U7.B', 'U7.C', 'U7.D'], P('U8', MUXB)],
    'operand n bit {i}: IR to the PC and the address mux')
bus('pc{i}', 4, [['U7.QA', 'U7.QB', 'U7.QC', 'U7.QD'], P('U8', MUXA)], 'PC bit {i}')
RAM_A = [['U9.A0', 'U9.A1', 'U9.A2', 'U9.A3'], ['U10.A0', 'U10.A1', 'U10.A2', 'U10.A3']]
RAM_D = ['U9.D1', 'U9.D2', 'U9.D3', 'U9.D4', 'U10.D1', 'U10.D2', 'U10.D3', 'U10.D4']
if LOADER:
    bus('addr{i}', 4, [P('U8', MUXY), P('U29', MUXB)], 'address mux bit {i}: to the loader')
    bus('ma{i}', 4, [P('U29', MUXY), *RAM_A], 'memory address bit {i}: the CPU’s, or the ADDRESS switches while loading')
else:
    bus('addr{i}', 4, [P('U8', MUXY), *RAM_A], 'memory address bit {i}')
tie('GND', 'U8.G')
# memory: its inverted outputs, shared with the button buffer, through the inverters onto the data lines
ON = ['U9.O1', 'U9.O2', 'U9.O3', 'U9.O4', 'U10.O1', 'U10.O2', 'U10.O3', 'U10.O4']
BUFY = ['U15.1Y1', 'U15.1Y2', 'U15.1Y3', 'U15.1Y4', 'U15.2Y1', 'U15.2Y2', 'U15.2Y3', 'U15.2Y4']
INVA = ['U11.1A', 'U11.2A', 'U11.3A', 'U11.4A', 'U11.5A', 'U11.6A', 'U12.1A', 'U12.2A']
INVY = ['U11.1Y', 'U11.2Y', 'U11.3Y', 'U11.4Y', 'U11.5Y', 'U11.6Y', 'U12.1Y', 'U12.2Y']
bus('dn{i}', 8, [ON, BUFY, INVA], 'data bit {i}, inverted: RAM ~O~ or the button buffer')
bus('d{i}', 8, [INVY, P('U13', D377), P('U16', MUXA) + P('U17', MUXA),
                P('U21', X86A) + P('U22', X86A)], 'data bit {i}: to IR, A input mux, adder')
tie('GND', 'U12.3A', 'U12.4A', 'U12.5A', 'U12.6A')
# buttons
con('red_n', 'SW1.1', 'R1.2', 'U14.1PRE', desc='RED button: low while pressed')
con('green_n', 'SW2.1', 'R2.2', 'U14.2PRE', desc='GREEN button: low while pressed')
tie('VCC', 'R1.1', 'R2.1', 'U15.1A3', 'U15.1A4', 'U15.2A1', 'U15.2A2', 'U15.2A3', 'U15.2A4')
tie('GND', 'SW1.2', 'SW2.2', 'U14.1D', 'U14.2D')
con('b0_n', 'U14.1QN', 'U15.1A1', desc='~b0~: RED latch, inverted')
con('b1_n', 'U14.2QN', 'U15.1A2', desc='~b1~: GREEN latch, inverted')
# adder
bus('m{i}', 8, [P('U21', X86Y) + P('U22', X86Y), ['U23.B1', 'U23.B2', 'U23.B3', 'U23.B4', 'U24.B1', 'U24.B2', 'U24.B3', 'U24.B4']],
    'm bit {i}, flipped for SUB')
con('carry', 'U23.C4', 'U24.C0', desc='carry from bit 3 to bit 4')
bus('sum{i}', 8, [['U23.S1', 'U23.S2', 'U23.S3', 'U23.S4', 'U24.S1', 'U24.S2', 'U24.S3', 'U24.S4'], P('U16', MUXB) + P('U17', MUXB)],
    'adder bit {i}')
# A register
bus('amux{i}', 8, [P('U16', MUXY) + P('U17', MUXY), P('U18', D377)], 'A input mux bit {i}')
tie('GND', 'U16.G', 'U17.G')
NORIN = ['U19.1A', 'U19.1B', 'U19.2A', 'U19.2B', 'U19.3A', 'U19.3B', 'U19.4A', 'U19.4B']
bus('a{i}', 8, [P('U18', Q377), ['U23.A1', 'U23.A2', 'U23.A3', 'U23.A4', 'U24.A1', 'U24.A2', 'U24.A3', 'U24.A4'],
                P('U27', MUXB) + P('U28', MUXB) if LOADER else RAM_D, NORIN,
                ['U26.A0', 'U26.A1', 'U26.A2', 'U26.A3', 'U25.A0', 'U25.A1', 'U25.A2', 'U25.A3']],
    'A bit {i}: to adder, loader (RAM write data), zero detector, display' if LOADER else 'A bit {i}: to adder, RAM, zero detector, display')
# zero detector
for k, (y, a) in enumerate([('1Y', '1A'), ('2Y', '1B'), ('3Y', '1C'), ('4Y', '1D')]):
    con(f'nor{k}', f'U19.{y}', f'U20.{a}', desc=f'a{2 * k}, a{2 * k + 1} both 0')
if LOADER:
    tie('VCC', 'U20.2C', 'U20.2D')     # its second AND-4 is the loader's write gate
else:
    tie('GND', 'U20.2A', 'U20.2B', 'U20.2C', 'U20.2D')
# display
for u, ds in (('U25', 'DS1'), ('U26', 'DS2')):
    for s in 'abcdefg':
        con(f'{ds}_{s}', f'{u}.{s}', f'{ds}.{s}', desc=f'segment {s}, {PARTS[ds][1]}')
    tie('VCC', f'{u}.RBI')
    tie('GND', f'{ds}.K1', f'{ds}.K2')

# the program loader
if LOADER:
    bus('wd{i}', 8, [P('U27', MUXY) + P('U28', MUXY), RAM_D], 'RAM write data bit {i}: A, or the DATA switches while loading')
    bus('swd{i}', 8, [[f'SW4.{16 - (7 - i)}' for i in range(8)], [f'RN1.{i + 2}' for i in range(8)], P('U27', MUXA) + P('U28', MUXA)],
      'DATA switch {i}: high when on')
    bus('swa{i}', 4, [[f'SW5.{8 - (3 - i)}' for i in range(4)], [f'RN2.{i + 2}' for i in range(4)], P('U29', MUXA)],
      'ADDRESS switch {i}: high when on')
    tie('VCC', *[f'SW4.{k}' for k in range(1, 9)], *[f'SW5.{k}' for k in range(1, 5)], 'R6.1')
    tie('GND', 'RN1.1', 'RN2.1', 'SW7.2', 'U27.G', 'U28.G', 'U29.G')
    con('write_n', 'SW6.1', 'R6.2', 'U20.2B', desc='~write~: low while WRITE is pressed in LOAD (its other leg is on ~reset~)')
    # the programmer connector J1: the same lines the switches and buttons work, plus ~halted~
    for i in range(8):
        con(f'swd{i}', f'J1.D{i}')
    for i in range(4):
        con(f'swa{i}', f'J1.A{i}')
    con('write_n', 'J1.WRITE')
    con('reset_n', 'J1.RUN')
    con('halted_n', 'J1.HALTED', desc='~halted~: high while running; the programmer waits for it to go low')
    tie('VCC', 'J1.5V', 'J1.5V2')
    tie('GND', 'J1.GND', 'J1.GND2', 'J1.GND3')


def chain(ends):
    """Daisy-chain order for wiring a net: from the pin that drives it, always on to the nearest pin left."""
    def drives(e):
        r, p = e
        return r in CHIPS and p in OUTPUTS.get(CHIPS[r][0], ())
    rest = list(ends)
    first = next((e for e in rest if drives(e)), rest[0])
    rest.remove(first)
    out = [first]
    while rest:
        x, y = pin_xy(*out[-1])
        nxt = min(rest, key=lambda e: abs(pin_xy(*e)[0] - x) + abs(pin_xy(*e)[1] - y))
        rest.remove(nxt)
        out.append(nxt)
    return out
