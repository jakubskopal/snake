# The toy CPU: nine instructions, the constant 1 at F doubles as HLT.
# Needs Icarus Verilog (sudo apt install iverilog).
#
#   make         run the example programs and check what they show
#   make pages   regenerate deck/project/modules/*.svg and the encyclopaedia (deck/project/atlas.html) from tools/
#   make clean

# What countdown.hex shows: FF FE FD ... 01 00, as one hex string.
COUNTDOWN := $(shell seq 255 -1 0 | xargs printf %02X)

.PHONY: test countdown pause add buttons pages clean
test: countdown pause add buttons

toycpu_tb.vvp: toycpu.v hex7seg.v toycpu_tb.v
	iverilog -g2005 -Wall -o $@ toycpu_tb.v toycpu.v hex7seg.v

countdown: toycpu_tb.vvp countdown.hex
	vvp -n toycpu_tb.vvp +prog=countdown.hex +expect=$(COUNTDOWN) | tee /dev/stderr | tail -1 | grep -q PASS

# The countdown again: RED at cycle 40 pauses it, GREEN at cycle 120 resumes.
pause: toycpu_tb.vvp countdown.hex
	vvp -n toycpu_tb.vvp +prog=countdown.hex +press=RED +at=40 +press2=GREEN +at2=120 +expect=$(COUNTDOWN) | tee /dev/stderr | tail -1 | grep -q PASS

add: toycpu_tb.vvp add.hex
	vvp -n toycpu_tb.vvp +prog=add.hex +expect=2A | tee /dev/stderr | tail -1 | grep -q PASS

# GREEN is pressed at clock cycle 20, while the program is waiting.
buttons: toycpu_tb.vvp buttons.hex
	vvp -n toycpu_tb.vvp +prog=buttons.hex +press=GREEN +at=20 +expect=02 | tee /dev/stderr | tail -1 | grep -q PASS

pages:
	python3 tools/modules.py --deck deck
	python3 tools/gates.py --deck deck
	python3 tools/board.py --deck deck
	python3 tools/atlas.py --deck deck

clean:
	rm -f toycpu_tb.vvp
