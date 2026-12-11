# toycpu: a toy 8-bit CPU

The CPU designed in the slide deck *Build a toy CPU from scratch*: one
accumulator, a 4-bit program counter, 16 memory cells of 8 bits, nine instructions,
two buttons and a two-digit hex display. Each instruction is 8 bits, a 4-bit opcode and a 4-bit operand.

| Op | Name    | Effect                 |
|----|---------|------------------------|
| 0  | HLT     | stop                   |
| 1  | LDA [n] | A = mem[n]             |
| 2  | ADD [n] | A = A + mem[n]         |
| 3  | SUB [n] | A = A − mem[n]         |
| 4  | STA [n] | mem[n] = A             |
| 5  | BTN     | A = B, then B = 0      |
| 6  | JMP n   | PC = n                 |
| 7  | JZ n    | if A == 0 then PC = n  |
| 8  | DSP     | display = A, in hex    |

B is two latches, one per button: a press sets its latch at any time, and
BTN reads both and clears them on the same clock tick, so no press is lost.
A button still held when BTN clears it stays set. Opcodes 9–F do nothing. Every instruction takes two clock cycles, fetch then
execute.

## Files

- `toycpu.v`: the CPU in Verilog.
- `hex7seg.v`: the display decoder, what one DM9368 chip does: 4 bits in,
  7 segments out, 0–9 and A–F.
- `toycpu_tb.v`: the testbench. It loads a program, runs it until `HLT`,
  can press the buttons at a chosen clock cycle, prints a trace, draws the
  display in text, and checks every value the program sent to it.
- `countdown.hex`: counts down from FF to 00; button 0 pauses it, button 1
  resumes (the example from the slides).
- `add.hex`: adds 7 and 35, stores the sum with `STA`, shows `2A`.
- `buttons.hex`: waits for a button press and shows which: 01, 02 or 03.
- `emu.ts`: the same CPU as a TypeScript interpreter loop.
- `deck/project/datapath-control.svg`: the datapath with all eleven control lines drawn in; open it in a browser and zoom. Click a box to open `deck/project/modules/<name>.svg`, a gate-level page for that module.
- `tools/modules.py` and `tools/gates.py` (both use `tools/modlib.py`): generate the module SVGs and, under `modules/gates/`, a CMOS transistor-level page per gate type; gate symbols in the module pages link there.

## Run it

Needs [Icarus Verilog](https://steveicarus.github.io/iverilog/)
(`sudo apt install iverilog`).

```sh
make -C toycpu        # runs the four tests, fails unless all PASS
node toycpu/emu.ts    # the TypeScript version: prints ff fe fd ... 01 00
```

To run your own program, write a `.hex` file (one 8-bit value per line in hex,
`@E` jumps to address E) and pass the values it should show, and optionally a button press:

```sh
cd toycpu && make toycpu_tb.vvp
vvp -n toycpu_tb.vvp +prog=mine.hex +expect=2A +press=1 +at=20
# a second press: +press2=2 +at2=120
```
