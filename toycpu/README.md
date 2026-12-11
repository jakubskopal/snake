# toycpu: a toy 8-bit CPU

The CPU designed in the slide deck *Build a toy CPU from scratch*: one
accumulator, a 4-bit program counter, 16 bytes of memory, nine instructions
and a two-digit hex display. Each instruction is one byte, a 4-bit opcode and a 4-bit operand.

| Op | Name  | Effect                 |
|----|-------|------------------------|
| 0  | HLT   | stop                   |
| 1  | LDA n | A = mem[n]             |
| 2  | ADD n | A = A + mem[n]         |
| 3  | SUB n | A = A − mem[n]         |
| 4  | STA n | mem[n] = A             |
| 5  | OUT   | out = A                |
| 6  | JMP n | PC = n                 |
| 7  | JZ n  | if A == 0 then PC = n  |
| 8  | DSP   | display = A, in hex    |

Opcodes 9–F do nothing. Every instruction takes two clock cycles, fetch then
execute.

## Files

- `toycpu.v`: the CPU in Verilog: 75 lines, 49 without comments and blank lines.
- `hex7seg.v`: the display decoder, what one DM9368 chip does: 4 bits in,
  7 segments out, 0–9 and A–F.
- `toycpu_tb.v`: the testbench. It loads a program, runs it until `HLT`,
  prints a trace, draws the display in text, and checks the bytes the program
  sent to `OUT` (and, with `+display`, what the display shows).
- `countdown.hex`: prints 5 4 3 2 1 0 (the example from the slides).
- `add.hex`: adds 7 and 35, stores the sum with `STA`, prints 42 and shows
  `2A` on the display.
- `emu.ts`: the same CPU as a TypeScript interpreter loop.

## Run it

Needs [Icarus Verilog](https://steveicarus.github.io/iverilog/)
(`sudo apt install iverilog`).

```sh
make -C toycpu        # runs both programs, fails unless both PASS
node toycpu/emu.ts    # the TypeScript version: prints 5 4 3 2 1 0
```

To run your own program, write a `.hex` file (one byte per line, `@E` jumps to
address 14) and pass the expected output bytes:

```sh
cd toycpu && make toycpu_tb.vvp
vvp -n toycpu_tb.vvp +prog=mine.hex +expect=2A
```
