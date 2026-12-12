// toycpu.v - a toy 8-bit CPU, small enough to read in one sitting.
//
// One instruction = 8 bits:  [ opcode : 4 bits | operand : 4 bits ]
// 16 memory cells of 8 bits hold both the program and its data.
//
//   op  name    what it does            (n = the operand, 0..F; [n] = the value at address n)
//   0   HLT     stop
//   1   LDA [n] A = mem[n]
//   2   ADD [n] A = A + mem[n]
//   3   SUB [n] A = A - mem[n]
//   4   STA [n] mem[n] = A
//   5   BTN     A = B, then B = 0: read and clear the button latches
//   6   JMP n   PC = n
//   7   JZ  n   if (A == 0) PC = n
//   8   DSP     display = A: two hex digits
//   9   DEC     A = A - 1
//   A-F         spare: do nothing (NOP)
//
// BTN, DSP and DEC ignore their operand.
// Every instruction takes two clock cycles: FETCH, then EXECUTE.

`timescale 1ns/1ns
module toycpu (
    input  wire       clk,
    input  wire       reset,
    input  wire [1:0] btn,      // the two buttons, 1 = pressed: bit 0 RED, bit 1 GREEN
    output reg  [7:0] disp,     // the display latch: two hex digits (2 x 9368)
    output wire       disp_we,  // high during a DSP: "disp changes on this clock"
    output reg        halted
);
    // ---- state: everything the CPU remembers between clock ticks ----
    reg [7:0] mem [0:15];       // 16 x 8-bit RAM (2 x 74x189)
    reg [3:0] pc;               // program counter  (74x161)
    reg [7:0] ir;               // instruction register (74x377)
    reg [7:0] a;                // accumulator (74x377)
    reg [1:0] b;                // button latches (74x74)
    reg       execute;          // 0 = FETCH, 1 = EXECUTE (74x74)

    // ---- decode: just slicing the instruction into two fields ----
    wire [3:0] op = ir[7:4];
    wire [3:0] n  = ir[3:0];
    wire [7:0] m  = mem[n];     // the value at [n], for LDA/ADD/SUB

    // A press sets its latch at once, without waiting for the clock
    // (the 74x74's preset pin), so B as read is "latched or pressed now".
    wire [1:0] b_now = b | btn;

    assign disp_we = execute && op == 4'h8 && !halted;

    always @(posedge clk) begin
        if (reset) begin
            pc      <= 0;
            a       <= 0;
            b       <= 0;
            disp    <= 0;
            execute <= 0;
            halted  <= 0;
        end else begin
            b <= b_now;                 // remember presses, halted or not
            if (!halted) begin
                if (!execute) begin
                    // FETCH: read the instruction PC points at, and step PC on.
                    ir      <= mem[pc];
                    pc      <= pc + 1;
                    execute <= 1;
                end else begin
                    // EXECUTE: do one tiny thing, then go back to FETCH.
                    execute <= 0;
                    case (op)
                        4'h0: halted <= 1;          // HLT
                        4'h1: a      <= m;          // LDA [n]
                        4'h2: a      <= a + m;      // ADD [n]
                        4'h3: a      <= a - m;      // SUB [n]
                        4'h4: mem[n] <= a;          // STA [n]
                        4'h5: begin a <= b_now; b <= btn; end  // BTN: read, clear
                        4'h6: pc     <= n;          // JMP n
                        4'h7: if (a == 0) pc <= n;  // JZ n
                        4'h8: disp   <= a;          // DSP
                        4'h9: a      <= a - 1;      // DEC
                        default: ;                  // A-F: NOP
                    endcase
                end
            end
        end
    end
endmodule
