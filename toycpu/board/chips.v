// chips.v - simulation models of the chips on the board, port for pin.
//
// Each module has one port per pin, p1 .. pN, numbered as in the datasheet,
// so the generated board_cpu.v wires them exactly as the wiring list says.
// Power pins are left out. Small delays (fractions of a nanosecond) keep the
// order of events of real chips: gates before flip-flops, the RAM write
// pulse ending before the address moves on.
`timescale 1ns/10ps

module ic7400 (input p1, p2, p4, p5, p9, p10, p12, p13, output p3, p6, p8, p11);   // 4 × NAND
    assign #0.2 p3 = ~(p1 & p2);   assign #0.2 p6 = ~(p4 & p5);
    assign #0.2 p8 = ~(p9 & p10);  assign #0.2 p11 = ~(p12 & p13);
endmodule

module ic7408 (input p1, p2, p4, p5, p9, p10, p12, p13, output p3, p6, p8, p11);   // 4 × AND
    assign #0.2 p3 = p1 & p2;      assign #0.2 p6 = p4 & p5;
    assign #0.2 p8 = p9 & p10;     assign #0.2 p11 = p12 & p13;
endmodule

module ic7427 (input p1, p2, p3, p4, p5, p9, p10, p11, p13, output p6, p8, p12);   // 3 × NOR-3 (the programmer)
    assign #0.2 p12 = ~(p1 | p2 | p13);
    assign #0.2 p6 = ~(p3 | p4 | p5);
    assign #0.2 p8 = ~(p9 | p10 | p11);
endmodule

module ic7486 (input p1, p2, p4, p5, p9, p10, p12, p13, output p3, p6, p8, p11);   // 4 × XOR
    assign #0.2 p3 = p1 ^ p2;      assign #0.2 p6 = p4 ^ p5;
    assign #0.2 p8 = p9 ^ p10;     assign #0.2 p11 = p12 ^ p13;
endmodule

module ic7402 (input p2, p3, p5, p6, p8, p9, p11, p12, output p1, p4, p10, p13);   // 4 × NOR
    assign #0.2 p1 = ~(p2 | p3);   assign #0.2 p4 = ~(p5 | p6);
    assign #0.2 p10 = ~(p8 | p9);  assign #0.2 p13 = ~(p11 | p12);
endmodule

module ic7404 (input p1, p3, p5, p9, p11, p13, output p2, p4, p6, p8, p10, p12);   // 6 × NOT
    assign #0.2 p2 = ~p1;  assign #0.2 p4 = ~p3;   assign #0.2 p6 = ~p5;
    assign #0.2 p8 = ~p9;  assign #0.2 p10 = ~p11; assign #0.2 p12 = ~p13;
endmodule

module ic7421 (input p1, p2, p4, p5, p9, p10, p12, p13, output p6, p8);    // 2 × AND-4 (pins 3, 11 not connected)
    assign #0.2 p6 = p1 & p2 & p4 & p5;
    assign #0.2 p8 = p9 & p10 & p12 & p13;
endmodule

module dff (input clr_n, d, clk, pre_n, output q, q_n);
    reg r = 0;
    always @(posedge clk or negedge clr_n or negedge pre_n)
        if (!clr_n) r <= 0; else if (!pre_n) r <= 1; else r <= d;
    assign #0.4 q = r;
    assign #0.4 q_n = ~r;
endmodule

module ic7474 (input p1, p2, p3, p4, p10, p11, p12, p13, output p5, p6, p8, p9);    // 2 × D flip-flop
    dff f1 (.clr_n(p1), .d(p2), .clk(p3), .pre_n(p4), .q(p5), .q_n(p6));
    dff f2 (.clr_n(p13), .d(p12), .clk(p11), .pre_n(p10), .q(p9), .q_n(p8));
endmodule

module ic74157 (input p1, p2, p3, p5, p6, p10, p11, p13, p14, p15, output p4, p7, p9, p12);  // 4 × 2→1 mux
    // S = p1, enable G̅ = p15; Y = A when S = 0, B when S = 1
    assign #0.3 p4  = !p15 & (p1 ? p3 : p2);
    assign #0.3 p7  = !p15 & (p1 ? p6 : p5);
    assign #0.3 p9  = !p15 & (p1 ? p10 : p11);
    assign #0.3 p12 = !p15 & (p1 ? p13 : p14);
endmodule

module ic74161 (input p1, p2, p3, p4, p5, p6, p7, p9, p10, output p11, p12, p13, p14, p15);  // 4-bit counter
    reg [3:0] q = 0;
    always @(posedge p2 or negedge p1)
        if (!p1) q <= 0;                         // CLR̄, at once
        else if (!p9) q <= {p6, p5, p4, p3};     // LOAD̄: D C B A
        else if (p7 & p10) q <= q + 1;           // ENP and ENT
    assign #0.4 {p11, p12, p13, p14} = q;        // QD QC QB QA
    assign #0.4 p15 = p10 & (q == 4'hF);         // RCO
endmodule

module ic74189 (input p1, p2, p3, p4, p6, p10, p12, p13, p14, p15, output p5, p7, p9, p11);  // 16 × 4 RAM
    reg [3:0] cells [0:15];
    wire [3:0] addr = {p13, p14, p15, p1};       // A3 A2 A1 A0
    wire [3:0] d = {p12, p10, p6, p4};           // D4 D3 D2 D1
    always @(*) if (!p2 && !p3) cells[addr] = d; // CS̄ and WE̅ low: write
    reg [3:0] rd;
    always @(*) rd = cells[addr];
    // outputs are inverted, and let go (high impedance) unless reading
    assign #0.5 {p11, p9, p7, p5} = (!p2 && p3) ? ~rd : 4'bz;
endmodule

module ic74244 (input p1, p2, p4, p6, p8, p11, p13, p15, p17, p19, output p3, p5, p7, p9, p12, p14, p16, p18);  // 8 × tri-state buffer
    assign #0.3 {p12, p14, p16, p18} = !p1 ? {p8, p6, p4, p2} : 4'bz;      // 1Y4..1Y1 from 1A4..1A1
    assign #0.3 {p3, p5, p7, p9} = !p19 ? {p17, p15, p13, p11} : 4'bz;    // 2Y4..2Y1 from 2A4..2A1
endmodule

module ic74283 (input p2, p3, p5, p6, p7, p11, p12, p14, p15, output p1, p4, p9, p10, p13);  // 4-bit adder
    wire [3:0] a = {p12, p14, p3, p5}, b = {p11, p15, p2, p6};             // A4 A3 A2 A1, B4 B3 B2 B1
    assign #0.6 {p9, p10, p13, p1, p4} = a + b + p7;                        // C4 S4 S3 S2 S1
endmodule

module ic74377 (input p1, p3, p4, p7, p8, p11, p13, p14, p17, p18, output p2, p5, p6, p9, p12, p15, p16, p19);  // 8-bit register
    reg [7:0] q = 0;
    always @(posedge p11) if (!p1) q <= {p18, p17, p14, p13, p8, p7, p4, p3};   // E̅ low: load D8..D1
    assign #0.4 {p19, p16, p15, p12, p9, p6, p5, p2} = q;                       // Q8..Q1
endmodule

module ic74154 (input p18, p19, p20, p21, p22, p23,
                output p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p13, p14, p15, p16, p17);  // 4 → 16 decoder
    wire [3:0] sel = {p20, p21, p22, p23};       // D C B A
    wire [15:0] y = (p18 | p19) ? 16'hFFFF : ~(16'b1 << sel);
    assign #0.4 {p17, p16, p15, p14, p13, p11, p10, p9, p8, p7, p6, p5, p4, p3, p2, p1} = y;
endmodule

module icDM9368 (input p1, p2, p3, p5, p6, p7, output p4, p9, p10, p11, p12, p13, p14, p15);  // latch + hex decoder
    reg [3:0] l = 0;
    always @(*) if (!p3) l = {p6, p2, p1, p7};   // LE̅ low: follow A3 A2 A1 A0
    wire blank = !p5 && l == 0;                  // RBI̅ low blanks a zero
    reg [6:0] s;                                 // {g, f, e, d, c, b, a}
    always @(*) case (l)
        4'h0: s = 7'b0111111; 4'h1: s = 7'b0000110; 4'h2: s = 7'b1011011; 4'h3: s = 7'b1001111;
        4'h4: s = 7'b1100110; 4'h5: s = 7'b1101101; 4'h6: s = 7'b1111101; 4'h7: s = 7'b0000111;
        4'h8: s = 7'b1111111; 4'h9: s = 7'b1101111; 4'hA: s = 7'b1110111; 4'hB: s = 7'b1111100;
        4'hC: s = 7'b0111001; 4'hD: s = 7'b1011110; 4'hE: s = 7'b1111001; default: s = 7'b1110001;
    endcase
    assign #0.4 {p14, p15, p9, p10, p11, p12, p13} = blank ? 7'b0 : s;    // g f e d c b a
    assign p4 = !blank;                                                     // RBO̅
endmodule

module ic28C64 (input p2, p3, p4, p5, p6, p7, p8, p9, p10, p20, p21, p22, p23, p24, p25, p27,
                output p11, p12, p13, p15, p16, p17, p18, p19);  // 8 K × 8 EEPROM (the programmer), read only here
    reg [7:0] rom [0:8191];
    wire [12:0] a = {p2, p23, p21, p24, p25, p3, p4, p5, p6, p7, p8, p9, p10};   // A12 A11 A10 A9 A8 A7 .. A0
    // CE̅ and OE̅ low: drive the byte; otherwise let go. WE̅ (p27) stays high: never written on the board.
    assign #1 {p19, p18, p17, p16, p15, p13, p12, p11} = (!p20 && !p22) ? rom[a] : 8'bz;   // I/O7 .. I/O0
endmodule
