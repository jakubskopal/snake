# TLDR — running it

```sh
sudo apt install nasm      # the only prerequisite; qemu/make/truncate are stock
make                       # build build/snake.img
make run-gtk               # boot it in a window
```

**What you should see:** a black 320×200 screen with a **single white pixel in
the top-left corner**. It is one pixel — easy to miss. `Hello, World!` goes to
the serial log (`build/serial.log`), not the screen.

**To quit:** close the QEMU window. QEMU stays open after the guest halts, which
is deliberate — a crash is visible instead of silently rebooting.

## Check it works without a display

```sh
make test                  # boots headless, greps COM1, prints PASS/FAIL
```

This is the quickest confirmation the image boots at all. It asserts on the
serial greeting, so it passes or fails regardless of what the screen is doing.

## Targets

| Command | What it does |
|---|---|
| `make` | assemble `build/snake.img` |
| `make run-gtk` | boot in a graphical window — **use this one** |
| `make run` | boot, display auto-detected (GTK if `$DISPLAY`, else curses) |
| `make run-curses` | text screen in this terminal — see the gotcha below |
| `make test` | boot headless, assert the greeting reaches COM1 |
| `make debug` | boot halted, GDB stub on `:1234` |
| `make clean` | delete `build/` |

## Gotchas

- **`make run-curses` shows a blank screen, and that is expected.** Curses can
  only draw a *text* screen; the guest is in VGA graphics mode 13h. Nothing is
  broken — use `make run-gtk`. (To escape curses anyway: `Esc` then `2`, type
  `quit`.)
- **`make run` picks curses when `$DISPLAY` is unset**, e.g. over plain SSH, and
  you hit the same blank screen. Prefer `make run-gtk` when you want to look at
  the pixel, `make test` when you just want to know it boots.
- **Nothing happens after the pixel.** The program ends in `cli` + `hlt`; there
  is no game loop yet.

## Debugging

```sh
make debug      # QEMU waits for GDB on :1234
# in another terminal:
gdb -ex 'target remote :1234' -ex 'set architecture i8086' \
    -ex 'break *0x7c00' -ex continue
```

To check the pixel really landed, read the framebuffer rather than squinting at
the screen — byte 0 of `0xA0000` should be `0x0f` (white). Stop any other QEMU
on the image first; it takes a write lock and a second one refuses to start:

```sh
qemu-system-i386 -drive format=raw,file=build/snake.img -display none \
  -monitor stdio
(qemu) xp /8xb 0xa0000
(qemu) screendump shot.ppm
```

`screendump` writes 640×400: QEMU renders mode 13h at 2× scaling, so one
logical pixel is a 2×2 block of four.

See `README.md` for how the thing actually works.
