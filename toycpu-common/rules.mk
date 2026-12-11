# Shared rules for both toy CPU variants, included by toycpu/Makefile and
# toycpu-data1/Makefile. Each sets COMMON, VARIANT (dec or data1) and
# IVFLAGS before including this. Needs Icarus Verilog (sudo apt install iverilog).
#
#   make         run the example programs and check what they show
#   make pages   regenerate deck/project/modules/*.svg from $(COMMON)/tools
#   make clean

# What countdown.hex shows: FF FE FD ... 01 00, as one hex string.
COUNTDOWN := $(shell seq 255 -1 0 | xargs printf %02X)

.PHONY: test countdown pause add buttons pages clean
test: countdown pause add buttons

toycpu_tb.vvp: toycpu.v $(COMMON)/hex7seg.v $(COMMON)/toycpu_tb.v
	iverilog -g2005 -Wall $(IVFLAGS) -o $@ $(COMMON)/toycpu_tb.v toycpu.v $(COMMON)/hex7seg.v

countdown: toycpu_tb.vvp countdown.hex
	vvp -n toycpu_tb.vvp +prog=countdown.hex +expect=$(COUNTDOWN) | tee /dev/stderr | tail -1 | grep -q PASS

# The countdown again: button 0 at cycle 40 pauses it, button 1 at cycle 120 resumes.
pause: toycpu_tb.vvp countdown.hex
	vvp -n toycpu_tb.vvp +prog=countdown.hex +press=1 +at=40 +press2=2 +at2=120 +expect=$(COUNTDOWN) | tee /dev/stderr | tail -1 | grep -q PASS

add: toycpu_tb.vvp $(COMMON)/add.hex
	vvp -n toycpu_tb.vvp +prog=$(COMMON)/add.hex +expect=2A | tee /dev/stderr | tail -1 | grep -q PASS

# Button 1 is pressed at clock cycle 20, while the program is waiting.
buttons: toycpu_tb.vvp $(COMMON)/buttons.hex
	vvp -n toycpu_tb.vvp +prog=$(COMMON)/buttons.hex +press=2 +at=20 +expect=02 | tee /dev/stderr | tail -1 | grep -q PASS

pages:
	python3 $(COMMON)/tools/modules.py --variant $(VARIANT) --deck deck
	python3 $(COMMON)/tools/gates.py --variant $(VARIANT) --deck deck

clean:
	rm -f toycpu_tb.vvp
