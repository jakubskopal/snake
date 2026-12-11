// toycpu_tb.v - testbench: load a program, clock the CPU, collect its output.
//
//   vvp toycpu_tb.vvp +prog=countdown.hex +expect=050403020100
//
// +expect is the OUT bytes we should see, in hex, two digits each.
// Prints a trace of every instruction and PASS or FAIL at the end.

`timescale 1ns/1ns
module toycpu_tb;
    reg clk = 0, reset = 1;
    wire [7:0] out;
    wire out_we, halted;

    toycpu cpu (.clk(clk), .reset(reset), .out(out), .out_we(out_we), .halted(halted));

    always #5 clk = ~clk;                      // 100 MHz, not that it matters

    reg [8*64-1:0] prog;
    reg [8*64-1:0] expect_s;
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
        if (ok) $display("PASS"); else $display("FAIL");
        $finish;
    end

    function [3:0] hexval(input [7:0] c);
        hexval = (c >= "a") ? c - "a" + 10 : (c >= "A") ? c - "A" + 10 : c - "0";
    endfunction
endmodule
