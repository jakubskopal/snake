# snake — bare-metal x86 playground

A freestanding x86 program that QEMU boots directly. No OS, no libc, no linker
script: NASM assembles flat binaries and the Makefile concatenates them into a
bootable floppy image.

The CPU stays in **16-bit real mode**, so BIOS services are available — INT 10h
sets the video mode, INT 13h reads the disk and INT 14h drives the serial port,
instead of us programming the hardware by hand.

The screen is **VGA mode 13h**: 320×200, 256 colours, one byte per pixel at
`0xA0000`. Stage 2 switches to it and runs a game of snake on a 20×20 board.

The code uses 32-bit registers (`EAX`, `ECX`, …) through operand-size
prefixes, so it needs a 386 or later — any QEMU CPU qualifies.

## Playing

| Key | Action |
|---|---|
| `w` / `a` / `s` / `d` | turn up / left / down / right |

- The snake starts in the top-left corner heading right and grows to 11
  segments over its first moves.
- An **apple** adds 1 segment; a **cake** (rarer, ~1.2 % chance per tick to
  appear) adds 4.
- The board edges wrap around. Reversing straight into yourself is ignored.
- Running into your own body is game over: the machine halts with the last
  frame on screen. Close QEMU to quit.
- The game ticks every 4 BIOS timer ticks (~220 ms).

## Prerequisite

```sh
sudo apt install nasm
```

Everything else (`qemu-system-i386`, `make`, `truncate`) is already present.

## Quickstart

In a hurry? [`TLDR.md`](TLDR.md) is the run-it-and-go version.

```sh
make          # build build/snake.img
make run      # boot it
make test     # boot it headless, assert the greeting reaches COM1
```

`make run` opens a QEMU window when a display is available and otherwise falls
back to `-display curses`. To quit the curses display: `Esc` then `2` for the
QEMU monitor, then type `quit`.

> **Note** — curses can only draw a *text* screen, so it shows nothing now that
> the guest is in graphics mode. Use `make run-gtk` to play. `make test` is
> unaffected: it checks COM1, not the screen.

| Target | What it does |
|---|---|
| `make` | assemble and build `build/snake.img` |
| `make run` | boot, display auto-detected |
| `make run-gtk` | boot in a graphical window |
| `make run-curses` | boot with the text screen in this terminal |
| `make test` | boot headless, grep COM1 for the greeting |
| `make debug` | boot halted, GDB stub on `:1234` |
| `make web` | build `build/web/`, the browser version and the slide deck |
| `make serve` | build it and serve it on http://localhost:8086 |
| `make clean` | delete `build/` |

## In the browser

Play it online: **https://jakubskopal.github.io/snake/** — rebuilt and
published by [`.github/workflows/pages.yml`](.github/workflows/pages.yml) on
every push to `master`. Locally:

```sh
make serve    # then open http://localhost:8086
```

[`web/index.html`](web/index.html) boots the very same `snake.img` in
[v86](https://github.com/copy/v86), an x86 emulator compiled to WebAssembly.
v86 (0.5.494) and its SeaBIOS/VGA BIOS come from jsDelivr, pinned to the
same release, so `build/web/` holds only the page and the image; any static
host can serve it. It must be served over HTTP: a `file://` page cannot fetch
the image.

The page adds on-screen direction buttons for touch screens and a
**Restart** button, since game over halts the machine. The status line under
the screen shows what the guest writes to COM1.

## Slides

**https://jakubskopal.github.io/snake/deck/** — a talk that teaches 8086
assembly to TypeScript/Dart/Kotlin/Java developers, using this game's source
as the examples. Arrow keys or click to move, **N** shows speaker notes,
**F** goes full screen. The deck lives in [`deck/`](deck/): `deck.json` sets
the order, each slide is a fragment in `deck/slides/`, and
[`deck/index.html`](deck/index.html) is a small standalone viewer.

**https://jakubskopal.github.io/snake/toycpu/deck/** — the follow-up: design
a toy CPU with an 8-instruction machine code, build it from 74xx logic chips,
then write it in Verilog. The deck is in [`toycpu/deck/`](toycpu/deck/), the
Verilog and its testbench in [`toycpu/`](toycpu/).

## Layout

```
src/boot.asm        stage 1: the 512-byte boot sector
src/main.asm        stage 2: init, then the game loop
src/lib/vga.inc     mode 13h setup
src/lib/serial.inc  COM1 output via BIOS INT 14h
src/lib/drawing.inc board matrix and 8×8 sprite renderer
src/lib/snake.inc   game logic: movement, turning, apple/cake spawning
src/lib/kb.inc      keyboard (INT 16h), tick pacing (INT 1Ah), RNG
web/index.html      browser version, booted by v86
deck/               slide deck (served at /deck/)
toycpu/             toy CPU in Verilog; its deck in toycpu/deck/
Makefile            build, run, test, web
run.sh              every QEMU flag lives here
```

## How it boots

1. The BIOS reads sector 0 of the image to `0x7C00` and jumps to it, having
   checked for the `0xAA55` signature in its last two bytes.
2. `boot.asm` sets up a stack, then uses **INT 13h AH=42h** (extended LBA read)
   to load stage 2 from sector 1 onward to `0x7E00`, and jumps there. Not
   every BIOS supports AH=42h on a floppy (v86's SeaBIOS does not), so if it
   fails the boot sector falls back to **AH=02h** CHS reads, one sector at a
   time, using the geometry from AH=08h.
3. `main.asm` initialises COM1, switches to mode 13h, prints `Hello, World!` to
   the serial port, seeds the RNG from the BIOS clock and enters the game
   loop (below). On game over it halts with `cli` + `hlt` in a loop.

   The greeting no longer goes to the screen: BIOS teletype output still works
   in mode 13h, but it renders an 8×8 glyph into the framebuffer, which is not
   something to have underneath a game. The serial port is the better console
   anyway, and it is what `make test` already watched.

Stage 2's size is not fixed. The Makefile measures `build/main.bin`, rounds up
to whole sectors, and writes `build/main_sectors.inc` for `boot.asm` to include —
so stage 2 can grow to hundreds of KB without touching the boot sector.

### Memory map

| Range | Use |
|---|---|
| `0x00000`–`0x004FF` | real-mode interrupt vector table, BIOS data area |
| `0x00500`–`0x07BFF` | free; the stack grows down from `0x7C00` |
| `0x07C00`–`0x07DFF` | stage 1 (boot sector) |
| `0x07E00`– | stage 2, code and data, then its `.bss` (tail array, board matrix); room to `0x9FBFF` |
| `0xA0000` | VGA mode 13h framebuffer, 320×200, 1 byte per pixel |
| `0xB8000` | VGA text buffer, 80×25, 2 bytes per cell (text mode only) |

Segment registers are all zero, so a label's offset is also its physical
address and `[si]`-style addressing needs no segment arithmetic.

## Why `hlt` appears in a loop

A bare `hlt` parks the CPU only until the next interrupt — and in real mode the
BIOS timer tick is still firing, so execution would run off the end of the
program. Clearing the interrupt flag first and looping back on wake-up is what
actually stops the machine for good.

## Debugging

```sh
make debug      # QEMU waits for GDB
# in another terminal:
gdb -ex 'target remote :1234' -ex 'set architecture i8086' -ex 'break *0x7c00' -ex continue
```

Useful QEMU additions when something boots to a blank screen — add them to
`run.sh`:

- `-d cpu_reset,guest_errors -D qemu.log` — a triple fault shows up as repeated
  `CPU Reset` entries in the log.
- `-monitor stdio` then `xp /160xb 0xb8000` — dump the text screen as raw bytes.

## The game loop

One iteration of the loop in `main.asm` is one tick:

1. `snake_step` moves the head one cell (wrapping at the edges) and returns
   the code of the cell it landed in, read from last tick's matrix.
2. Body → halt. Apple/cake → mark it eaten and owe 1 or 4 segments of growth.
3. The board `matrix` (one byte per cell) is rebuilt: cleared, then the snake
   and any fruit are written in. Doing this *before* spawning means new fruit
   never lands on the snake or on other fruit.
4. `ensure_apple` places an apple if there is none; `maybe_cake` occasionally
   places a cake.
5. `draw_board` renders the matrix to the framebuffer: each cell code is also
   a sprite index into an 8×8 sprite table, with a 1-pixel gap between cells,
   so the board is 179×179 pixels, centred horizontally at the top.
6. `check_key_or_wait` polls INT 16h for 4 timer ticks; the first key pressed
   goes to `snake_turn`.

Cell codes (`snake.inc`): 0 empty, 1–4 head facing up/down/left/right, 5 body,
6 apple, 7 cake.

Drawing goes straight to the visible framebuffer; there is no back buffer.

## Ideas not done yet

- **Score** — INT 10h AH=0Eh keeps rendering 8x8 ROM-font glyphs in mode
  13h, with BL as the palette index, so on-screen text needs no embedded font.
  Pair it with AH=02h to place the cursor.
- **Restart** — game over currently halts the machine; it could wait for a key
  and reset the state instead.
- **Speed-up** — shorten the 4-tick wait as the snake grows, or program PIT
  channel 0 via ports `0x43`/`0x40` for finer pacing than 18.2 Hz.
