// toycpu_tb.v - testbench: load a program, clock the CPU, collect its output.
//
//   vvp toycpu_tb.vvp +prog=countdown.hex +expect=050403020100
//   vvp toycpu_tb.vvp +prog=add.hex +expect=2A +display=2A
//
// +expect is the OUT bytes we should see, in hex, two digits each.
// +display, if given, is what the two-digit display should show at the end.
// Prints a trace of every instruction, draws the display, and PASS or FAIL.

`timescale 1ns/1ns
module toycpu_tb;
    reg clk = 0, reset = 1;
    wire [7:0] out, disp;
    wire [6:0] seg_hi, seg_lo;
    wire out_we, halted;

    toycpu cpu (.clk(clk), .reset(reset), .out(out), .out_we(out_we), .disp(disp), .halted(halted));

    // The display: one DM9368 decoder per digit.
    hex7seg hi (.hex(disp[7:4]), .seg(seg_hi));
    hex7seg lo (.hex(disp[3:0]), .seg(seg_lo));

    always #5 clk = ~clk;                      // 100 MHz, not that it matters

    reg [8*64-1:0] prog;
    reg [8*64-1:0] expect_s;
    reg [8*8-1:0]  display_s;
    reg [7:0]      want_disp;
    reg [7:0] got [0:31];
    integer   ngot = 0, i, cycles = 0;
    reg [8*32-1:0] expect_hex;
    reg [7:0] want;
    reg ok;

    // Mnemonic of an instruction byte, for the trace.
    function [8*3-1:0] name(input [3:0] op);
        case (op)
            0: name = "HLT"; 1: name = "LDA"; 2: name = "ADD"; 3: name = "SUB";
            4: name = "STA"; 5: name = "OUT"; 6: name = "JMP"; 7: name = "JZ ";
            8: name = "DSP";
            default: name = "NOP";
        endcase
    endfunction

    // Count clock cycles until the CPU halts.
    always @(posedge clk) if (!reset && !halted) cycles = cycles + 1;

    // Trace: one line per instruction, printed just after it executes.
    reg [3:0] ipc;  reg [7:0] iir;  reg pending = 0;
    always @(posedge clk) if (!reset && cpu.execute && !halted) begin
        ipc = cpu.pc - 1;  iir = cpu.ir;  pending = 1;
        if (out_we) begin got[ngot] = cpu.a; ngot = ngot + 1; end
    end
    always @(negedge clk) if (pending) begin
        pending = 0;
        if (iir[7:4] == 5)
            $display("  %2d: %h  %s      A=%3d   -> out", ipc, iir, name(iir[7:4]), cpu.a);
        else if (iir[7:4] == 8)
            $display("  %2d: %h  %s      A=%3d   -> display", ipc, iir, name(iir[7:4]), cpu.a);
        else if (iir[7:4] == 0)
            $display("  %2d: %h  %s      A=%3d", ipc, iir, name(iir[7:4]), cpu.a);
        else
            $display("  %2d: %h  %s %2d   A=%3d", ipc, iir, name(iir[7:4]), iir[3:0], cpu.a);
    end

    initial begin
        if (!$value$plusargs("prog=%s", prog)) prog = "countdown.hex";
        if (!$value$plusargs("expect=%s", expect_s)) expect_s = "050403020100";
        $readmemh(prog, cpu.mem);
        $display("program %0s", prog);

        #12 reset = 0;
        wait (halted || cycles >= 1000);
        #6;

        $write("output :");
        for (i = 0; i < ngot; i = i + 1) $write(" %0d", got[i]);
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
        if ($value$plusargs("display=%s", display_s)) begin
            want_disp = { hexval(display_s[15:8]), hexval(display_s[7:0]) };
            if (disp !== want_disp) ok = 0;
        end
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
