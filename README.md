# snake — bare-metal x86 playground

A freestanding x86 program that QEMU boots directly. No OS, no libc, no linker
script: NASM assembles flat binaries and the Makefile concatenates them into a
bootable floppy image.

The CPU stays in **16-bit real mode**, so BIOS services are available — INT 10h
sets the video mode, INT 13h reads the disk and INT 14h drives the serial port,
instead of us programming the hardware by hand.

The screen is **VGA mode 13h**: 320×200, 256 colours, one byte per pixel at
`0xA0000`. Stage 2 switches to it and lights the top-left pixel white.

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
> the guest is in graphics mode. Use `make run-gtk` to see the pixel. `make
> test` is unaffected: it checks COM1, not the screen.

| Target | What it does |
|---|---|
| `make` | assemble and build `build/snake.img` |
| `make run` | boot, display auto-detected |
| `make run-gtk` | boot in a graphical window |
| `make run-curses` | boot with the text screen in this terminal |
| `make test` | boot headless, grep COM1 for the greeting |
| `make debug` | boot halted, GDB stub on `:1234` |
| `make clean` | delete `build/` |

## Layout

```
src/boot.asm        stage 1: the 512-byte boot sector
src/main.asm        stage 2: the program (hello world, then halt)
src/lib/vga.inc     mode 13h setup
src/lib/serial.inc  COM1 output via BIOS INT 14h
Makefile            build, run, test
run.sh              every QEMU flag lives here
```

## How it boots

1. The BIOS reads sector 0 of the image to `0x7C00` and jumps to it, having
   checked for the `0xAA55` signature in its last two bytes.
2. `boot.asm` sets up a stack, then uses **INT 13h AH=42h** (extended LBA read)
   to load stage 2 from sector 1 onward to `0x7E00`, and jumps there.
3. `main.asm` initialises COM1, switches to mode 13h, prints `Hello, World!` to
   the serial port, writes a white pixel straight to `A000:0000`, then halts
   with `cli` + `hlt` in a loop.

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
| `0x07E00`– | stage 2, code and data (room to `0x9FBFF`) |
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

## Growing this into the game

`main.asm` prints and halts; the game replaces that with a loop. The pieces not
written yet:

- **Keyboard** — poll bit 0 of port `0x64`, then read the scancode from `0x60`.
  Polling avoids having to install an interrupt handler. BIOS INT 16h AH=01h is
  the lazier alternative, but it drops key-release events.
- **Timing** — read the BIOS tick counter at `0x0040:0x006C` for coarse frame
  pacing, or program PIT channel 0 via ports `0x43`/`0x40` for something finer.
- **Drawing** — `vga.inc` establishes the mode; nothing draws yet beyond the
  one pixel `main.asm` pokes in directly. A game wants more than a pixel at a
  time, so the routines to add there are a filled rectangle (a snake segment
  is a block, not a point) and a back buffer to compose a whole frame in
  before copying it over, so the screen never shows a half-drawn one.
- **Score** — INT 10h AH=0Eh keeps rendering 8x8 ROM-font glyphs after the
  switch to mode 13h, with BL as the palette index, so on-screen text needs
  no embedded font and no glyph blitter. Pair it with AH=02h to place the
  cursor. Verified working in mode 13h, so it is a sound basis for a score.
- **Game code** — add `src/snake.asm`, `%include` it from `main.asm`, and call
  into it instead of `puts`. The Makefile picks up new `src/lib/*.inc` files
  automatically; a new top-level `.asm` include needs no change either.
