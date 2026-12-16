# The toy CPU: nine instructions, the constant 1 at F doubles as HLT.
# Needs Icarus Verilog (sudo apt install iverilog).
#
#   make         run the example programs and check what they show
#   make board   the same programs on the board's wiring, before and with the loader (board/*.v)
#   make programmer   the programmer (programmer/) boots programs from its EEPROM into that board
#   make pages   regenerate deck/project/modules/*.svg and the encyclopaedia (deck/project/atlas.html) from tools/,
#                and the 🐇 rabbit-hole marks on every page (levels in tools/modlib.py, RABBIT)
#   make clean

# What countdown.hex shows: FF FE FD ... 01 00, as one hex string.
COUNTDOWN := $(shell seq 255 -1 0 | xargs printf %02X)
# What walk.hex shows: the table in its cells 8 to E.
WALK := C0FFEEC0DEF00D

.PHONY: test countdown pause add buttons walk board programmer pages clean
test: countdown pause add buttons walk board programmer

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

# The program rewrites its own LDA to walk through a table.
walk: toycpu_tb.vvp walk.hex
	vvp -n toycpu_tb.vvp +prog=walk.hex +expect=$(WALK) | tee /dev/stderr | tail -1 | grep -q PASS

pages:
	python3 tools/modules.py --deck deck
	python3 tools/gates.py --deck deck
	python3 tools/board.py --deck deck --stage base
	python3 tools/board.py --deck deck --stage loader
	python3 tools/wiring.py --deck deck --stage base --verilog board/board_cpu.v
	python3 tools/wiring.py --deck deck --stage loader --verilog board/board_cpu_loader.v
	python3 tools/rabbit.py --deck deck
	python3 tools/atlas.py --deck deck

clean:
	rm -f toycpu_tb.vvp board/board_tb.vvp board/board_loader_tb.vvp programmer/programmer_tb.vvp

# The board, in two stages, both chip-by-chip models of their wiring lists (generated
# from tools/netlist.py by `make pages`). board_cpu.v is the CPU alone: the testbench
# writes each program straight into its RAM. board_cpu_loader.v adds the program loader:
# its RAM starts unknown, the testbench keys each program in through the loader's
# switches, and the last run keys add.hex in backwards, F down to 0, so the ADDRESS
# switches count too.
board/board_tb.vvp: board/board_cpu.v board/chips.v hex7seg.v toycpu_tb.v
	iverilog -g2005 -o $@ toycpu_tb.v board/board_cpu.v board/chips.v hex7seg.v

board/board_loader_tb.vvp: board/board_cpu_loader.v board/chips.v hex7seg.v toycpu_tb.v
	iverilog -g2005 -DLOADER -o $@ toycpu_tb.v board/board_cpu_loader.v board/chips.v hex7seg.v

board: board/board_tb.vvp board/board_loader_tb.vvp
	vvp -n board/board_tb.vvp +prog=countdown.hex +expect=$(COUNTDOWN) | tail -1 | grep -q PASS
	vvp -n board/board_tb.vvp +prog=countdown.hex +press=RED +at=40 +press2=GREEN +at2=120 +expect=$(COUNTDOWN) | tail -1 | grep -q PASS
	vvp -n board/board_tb.vvp +prog=add.hex +expect=2A | tail -1 | grep -q PASS
	vvp -n board/board_tb.vvp +prog=buttons.hex +press=GREEN +at=20 +expect=02 | tail -1 | grep -q PASS
	vvp -n board/board_tb.vvp +prog=walk.hex +expect=$(WALK) | tail -1 | grep -q PASS
	@echo "board: 5 PASS"
	vvp -n board/board_loader_tb.vvp +prog=countdown.hex +expect=$(COUNTDOWN) | tail -1 | grep -q PASS
	vvp -n board/board_loader_tb.vvp +prog=countdown.hex +press=RED +at=40 +press2=GREEN +at2=120 +expect=$(COUNTDOWN) | tail -1 | grep -q PASS
	vvp -n board/board_loader_tb.vvp +prog=add.hex +expect=2A | tail -1 | grep -q PASS
	vvp -n board/board_loader_tb.vvp +prog=buttons.hex +press=GREEN +at=20 +expect=02 | tail -1 | grep -q PASS
	vvp -n board/board_loader_tb.vvp +prog=walk.hex +expect=$(WALK) | tail -1 | grep -q PASS
	vvp -n board/board_loader_tb.vvp +prog=add.hex +order=down +expect=2A | tail -1 | grep -q PASS
	@echo "board with loader: 6 PASS, every program keyed in through the loader"

# The programmer: a chip-by-chip model plugged into the board's J1 header. Nobody
# touches the switches: it loads the splash (which shows the slot number) and the
# program from its EEPROM image (tools/eeprom.py), and the CPU runs them.
programmer/library.hex: tools/eeprom.py countdown.hex add.hex buttons.hex walk.hex
	python3 tools/eeprom.py >/dev/null

programmer/programmer_tb.vvp: programmer/programmer_tb.v programmer/programmer.v board/board_cpu_loader.v board/chips.v
	iverilog -g2005 -o $@ programmer/programmer_tb.v programmer/programmer.v board/board_cpu_loader.v board/chips.v

programmer: programmer/programmer_tb.vvp programmer/library.hex
	vvp -n programmer/programmer_tb.vvp +slot=00 +expect=00$(COUNTDOWN) | tail -1 | grep -q PASS
	vvp -n programmer/programmer_tb.vvp +slot=01 +slot2=07 +expect=012A07 | tail -1 | grep -q PASS
	vvp -n programmer/programmer_tb.vvp +slot=02 +press=GREEN +expect=0202 | tail -1 | grep -q PASS
	vvp -n programmer/programmer_tb.vvp +slot=03 +expect=03$(WALK) | tail -1 | grep -q PASS
	@echo "programmer: 4 PASS, each program booted from the EEPROM through J1"
