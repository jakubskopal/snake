# toycpu-common: shared by both toy CPU variants

The toy CPU comes in two variants that differ only in one design choice:

- [`../toycpu`](../toycpu/): with DEC (opcode 9), ten instructions.
- [`../toycpu-data1`](../toycpu-data1/): no DEC; the constant 1 that the
  countdown subtracts doubles as its HLT. Nine instructions.

Each variant folder keeps what defines it: `toycpu.v`, `countdown.hex`,
`emu.ts`, its README, its `deck/project/datapath-control.svg`, and the slides
that differ. Everything else is here, so a fix lands in both at once.

- `toycpu_tb.v`: the testbench. Opcode 9's name is inside `` `ifdef HAS_DEC ``.
- `hex7seg.v`: the display decoder, what one DM9368 chip does.
- `emu/index.html`: the emulator in the browser, one file for both variants
  (`?dec` or `?data1`): one instruction every two seconds (adjustable), RED and GREEN buttons,
  display, pause, step and reset. On the site at `/toycpu-emu/`.
- `add.hex`, `buttons.hex`: example programs that run on both variants.
- `rules.mk`: the make rules; each variant's Makefile sets `VARIANT` and
  `IVFLAGS` and includes it.
- `tools/modules.py`, `tools/gates.py`, `tools/modlib.py`: generate each
  variant's module and gate pages (`make pages` in a variant folder). Code
  under `if DEC:` draws the DEC variant's hardware; the rest is shared.
- `deck/deck.css`, `deck/index.html` and `deck/slides/*.html`: the parts of the
  slide deck that are the same in both. Each variant's `deck/` links to them
  with symlinks; the site build (`make web`, top level) copies them as files.
