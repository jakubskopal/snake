# Simulate the toy CPU with Icarus Verilog (sudo apt install iverilog).
#
#   make        run both example programs and check their output
#   make clean

.PHONY: test countdown add clean
test: countdown add

toycpu_tb.vvp: toycpu.v hex7seg.v toycpu_tb.v
	iverilog -g2005 -Wall -o $@ toycpu_tb.v toycpu.v hex7seg.v

countdown: toycpu_tb.vvp countdown.hex
	vvp -n toycpu_tb.vvp +prog=countdown.hex +expect=050403020100 | tee /dev/stderr | tail -1 | grep -q PASS

add: toycpu_tb.vvp add.hex
	vvp -n toycpu_tb.vvp +prog=add.hex +expect=2A +display=2A | tee /dev/stderr | tail -1 | grep -q PASS

clean:
	rm -f toycpu_tb.vvp
