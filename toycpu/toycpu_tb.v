// toycpu_tb.v - testbench: load a program, clock the CPU, press buttons,
// and collect what it shows on the display.
//
//   vvp toycpu_tb.vvp +prog=countdown.hex +expect=FFFEFD...0100   (all 256 values)
//   vvp toycpu_tb.vvp +prog=add.hex +expect=2A
//   vvp toycpu_tb.vvp +prog=buttons.hex +press=GREEN +at=20 +expect=02
//   vvp toycpu_tb.vvp +prog=walk.hex +expect=C0FFEEC0DEF00D
//   vvp toycpu_tb.vvp +prog=countdown.hex +press=RED +at=40 +press2=GREEN +at2=120 +expect=...
//
// +expect is every value DSP sends to the display, in hex, two digits each.
// +press=RED, GREEN or BOTH holds that button down for a few clock cycles,
// starting at cycle +at (default 20); +press2 and +at2 a second time.
// RED is bit 0 of the buttons (BTN reads 01), GREEN bit 1 (02), both 03.
// Prints a trace of every instruction, draws the display, and PASS or FAIL.
//
// Built with -DLOADER (make board) it runs board/board_cpu_loader.v, the board with
// the program loader, whose RAM starts unknown. The testbench then keys the program in as you would
// on the board: LOAD/RUN at LOAD, for each cell set the ADDRESS and DATA
// switches and press WRITE (with contact bounce), then RUN and RESET.
// +order=down keys the cells in from F down to 0.

// Delays: #N waits N units of simulated time before the next statement.
// Only simulation has them; real hardware ignores them, and toycpu.v itself
// reacts only to clock edges. The next line makes a unit 1 ns (and rounds to 1 ns).
`timescale 1ns/1ns
module toycpu_tb;
    reg clk = 0, reset = 1;
    reg  [1:0] btn = 0;
    wire [7:0] disp;
    wire [6:0] seg_hi, seg_lo;
    wire disp_we, halted;

`ifdef LOADER
    reg load = 1, write = 0;                   // LOAD/RUN starts at LOAD
    reg [3:0] sw_addr = 0;
    reg [7:0] sw_data = 0;
    reg [7:0] mem [0:15];                      // the program on paper, not in the CPU
    toycpu cpu (.clk(clk), .reset(reset), .btn(btn), .load(load), .write(write), .sw_addr(sw_addr), .sw_data(sw_data),
                .j_run_n(1'b1), .j_write_n(1'b1), .j_a(4'h0), .j_d(8'h00), .j_halted_n(),   // nothing on the programmer connector
                .disp(disp), .disp_we(disp_we), .halted(halted));
    reg [8*8-1:0] order_s;
    integer k, keyed = 0;
    // One cell, by hand: set the switches, press WRITE. The contacts bounce,
    // which only writes the same byte to the same cell again.
    task key_in(input [3:0] ad, input [7:0] v);
        begin
            sw_addr = ad;  sw_data = v;
            #3 write = 1;  #1 write = 0;  #1 write = 1;  #1 write = 0;  #1 write = 1;   // bounce
            #20 write = 0;
            #3 keyed = keyed + 1;
        end
    endtask
`else
    toycpu cpu (.clk(clk), .reset(reset), .btn(btn), .disp(disp), .disp_we(disp_we), .halted(halted));
`endif

    // The display: one DM9368 decoder per digit.
    hex7seg hi (.hex(disp[7:4]), .seg(seg_hi));
    hex7seg lo (.hex(disp[3:0]), .seg(seg_lo));

    // The clock flips every 5 ns: a 10 ns cycle, rising edges at 5, 15, 25 ns,
    // falling edges at 10, 20, 30 ns.
    always #5 clk = ~clk;                      // 100 MHz, not that it matters

    reg [8*64-1:0] prog;
    reg [8*600-1:0] expect_s;   // up to 300 values
    reg [7:0] got [0:299];
    integer   ngot = 0, i, cycles = 0, press = 0, at = 20, press2 = 0, at2 = 0;
    reg [8*8-1:0] press_s, press2_s;

    // Button names: RED is bit 0, GREEN bit 1.
    function integer mask(input [8*8-1:0] s);
        mask = s == "RED" ? 1 : s == "GREEN" ? 2 : s == "BOTH" ? 3 : 0;
    endfunction
    function [8*9-1:0] bname(input integer m);
        bname = m == 1 ? "RED" : m == 2 ? "GREEN" : "RED+GREEN";
    endfunction
    reg [7:0] want;
    reg ok;

    // Mnemonic of an instruction, for the trace.
    function [8*3-1:0] name(input [3:0] op);
        case (op)
            0: name = "HLT"; 1: name = "LDA"; 2: name = "ADD"; 3: name = "SUB";
            4: name = "STA"; 5: name = "BTN"; 6: name = "JMP"; 7: name = "JZ ";
            8: name = "DSP";
            default: name = "NOP";
        endcase
    endfunction

    // Count clock cycles until the CPU halts, and press buttons on cue.
    always @(posedge clk) if (!reset && !halted) begin
        cycles = cycles + 1;
        if (press != 0 && cycles == at) begin
            btn <= press;
            $display("  -- press: %0s --", bname(press));
        end
        if (press != 0 && cycles == at + 4) btn <= 0;
        if (press2 != 0 && cycles == at2) begin
            btn <= press2;
            $display("  -- press: %0s --", bname(press2));
        end
        if (press2 != 0 && cycles == at2 + 4) btn <= 0;
    end

    // Trace: one line per instruction, printed just after it executes.
    reg [3:0] ipc;  reg [7:0] iir;  reg pending = 0;
    always @(posedge clk) if (!reset && cpu.execute && !halted) begin
        ipc = cpu.pc - 1;  iir = cpu.ir;  pending = 1;
        if (disp_we && ngot < 300) begin got[ngot] = cpu.a; ngot = ngot + 1; end
    end
    always @(negedge clk) if (pending) begin
        pending = 0;
        case (iir[7:4])
            0, 9, 10, 11, 12, 13, 14, 15:
               $display("   %h: %h  %s       A=%3d", ipc, iir, name(iir[7:4]), cpu.a);
            5: $display("   %h: %h  %s       A=%3d   <- buttons", ipc, iir, name(iir[7:4]), cpu.a);
            8: $display("   %h: %h  %s       A=%3d   -> display", ipc, iir, name(iir[7:4]), cpu.a);
            1, 2, 3, 4:                                  // memory operand: [n]
               $display("   %h: %h  %s [%h]   A=%3d", ipc, iir, name(iir[7:4]), iir[3:0], cpu.a);
            default:                                     // JMP n, JZ n
               $display("   %h: %h  %s %h     A=%3d", ipc, iir, name(iir[7:4]), iir[3:0], cpu.a);
        endcase
    end

    initial begin
        if (!$value$plusargs("prog=%s", prog)) prog = "countdown.hex";
        if (!$value$plusargs("expect=%s", expect_s)) expect_s = "";
        if ($value$plusargs("press=%s", press_s)) press = mask(press_s);
        if (!$value$plusargs("at=%d", at)) at = 20;
        if ($value$plusargs("press2=%s", press2_s)) press2 = mask(press2_s);
        if (!$value$plusargs("at2=%d", at2)) at2 = 0;
        $display("program %0s", prog);
`ifdef LOADER
        // Power-up with LOAD/RUN at LOAD: the CPU is held in reset and the RAM,
        // which holds nothing yet, listens to the switches. Key in every cell
        // the file sets (the 555 keeps running; it does not matter).
        $readmemh(prog, mem);
        if (!$value$plusargs("order=%s", order_s)) order_s = "up";
        for (k = 0; k < 16; k = k + 1)
            if (order_s == "down" ? ^mem[15 - k] !== 1'bx : ^mem[k] !== 1'bx)
                if (order_s == "down") key_in(15 - k, mem[15 - k]); else key_in(k, mem[k]);
        $display("keyed in %0d cells through the loader's switches (%0s)", keyed, order_s);
        load = 0;                              // LOAD/RUN to RUN; RESET is still held
        // Let go of RESET between a falling and a rising edge, as below.
        @(negedge clk) #2 reset = 0;
`else
        $readmemh(prog, cpu.mem);
        // Hold reset through the first rising edge (5 ns) and let go at 12 ns,
        // between the falling edge at 10 and the rising edge at 15, so reset
        // never changes on an edge; the first real cycle is the edge at 15 ns.
        #12 reset = 0;
`endif
        // wait is not a delay: it blocks until the CPU halts, or gives up
        // after 20000 cycles in case a program never does.
        wait (halted || cycles >= 20000);
        // Then wait just past the next falling edge (5 ns after the rising one),
        // where the trace prints the last instruction, so its line comes
        // before the summary below.
        #6;

        $write("shown  :");
        // A long run shows its first 6 and last 4 values.
        for (i = 0; i < ngot; i = i + 1)
            if (ngot <= 12 || i < 6 || i >= ngot - 4) $write(" %h", got[i]);
            else if (i == 6) $write(" ..");
        if (ngot > 12) $write("   (%0d values)", ngot);
        $display("   (%0d clock cycles)", cycles);

        // Compare with +expect: walk its hex digits from the right.
        ok = halted;
        for (i = 0; i < ngot; i = i + 1) begin
            want = { hexval(expect_s[8*(2*(ngot-1-i)+1) +: 8]),
                     hexval(expect_s[8*(2*(ngot-1-i))   +: 8]) };
            if (got[i] !== want) ok = 0;
        end
        if (expect_s[8*(2*ngot) +: 8] != 0) ok = 0;   // expected more output

        // Draw the two digits from their segments, three text rows each.
        $display("display:");
        $display("   %s  %s", row0(seg_hi), row0(seg_lo));
        $display("   %s  %s", row1(seg_hi), row1(seg_lo));
        $display("   %s  %s", row2(seg_hi), row2(seg_lo));
        if (ok) $display("PASS"); else $display("FAIL");
        $finish;
    end

    // seg is {g, f, e, d, c, b, a}
    function [8*3-1:0] row0(input [6:0] s);
        row0 = {" ", s[0] ? "_" : " ", " "};
    endfunction
    function [8*3-1:0] row1(input [6:0] s);
        row1 = {s[5] ? "|" : " ", s[6] ? "_" : " ", s[1] ? "|" : " "};
    endfunction
    function [8*3-1:0] row2(input [6:0] s);
        row2 = {s[4] ? "|" : " ", s[3] ? "_" : " ", s[2] ? "|" : " "};
    endfunction

    function [3:0] hexval(input [7:0] c);
        hexval = (c >= "a") ? c - "a" + 10 : (c >= "A") ? c - "A" + 10 : c - "0";
    endfunction
endmodule
