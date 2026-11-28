#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Boot build/snake.img under QEMU.
#
#   ./run.sh            pick a display automatically (GTK window, else curses)
#   ./run.sh --gtk      force a graphical window
#   ./run.sh --curses   force VGA text mode rendered in this terminal
#   ./run.sh --serial   no display at all; the guest's COM1 goes to stdout
#   ./run.sh --debug    start halted with a GDB stub on :1234
#
# In the curses display, quit QEMU with Esc then 2 to reach the monitor and
# type `quit`.  In --serial mode, Ctrl-C is enough.
# ---------------------------------------------------------------------------
set -euo pipefail

unset GTK_PATH
export GDK_BACKEND=x11

cd "$(dirname "$0")"
IMG=build/snake.img

[ -f "$IMG" ] || { echo "$IMG missing - run make first" >&2; exit 1; }

QEMU=qemu-system-i386
command -v "$QEMU" >/dev/null || { echo "$QEMU not found" >&2; exit 1; }

# -no-reboot/-no-shutdown keep a crashing guest from silently looping, which
# is the difference between seeing a triple fault and wondering why the
# screen is blank.
args=(-drive format=raw,file="$IMG" -no-reboot -no-shutdown)
mode=${1:-auto}

case "$mode" in
  auto)
    if [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; then
      args+=(-display gtk -serial file:build/serial.log)
    else
      args+=(-display curses -serial file:build/serial.log)
    fi
    ;;
  --gtk)    args+=(-display gtk -serial file:build/serial.log) ;;
  --curses) args+=(-display curses -serial file:build/serial.log) ;;
  --serial) args+=(-display none -serial stdio) ;;
  --debug)  args+=(-display none -serial stdio -s -S)
            echo "waiting for gdb on :1234 - attach with:" >&2
            echo "  gdb -ex 'target remote :1234' -ex 'break *0x7c00'" >&2 ;;
  *) echo "unknown option: $mode" >&2; exit 1 ;;
esac

exec "$QEMU" "${args[@]}"
