// programmer.v - the programmer (boot loader), chip by chip, as drawn in
// deck/project/modules/programmer.svg. It plugs into the CPU board's J1 header
// and works the loader's lines for you: DATA, ADDRESS, WRITE and LOAD/RUN.
//
// Six chips: a 555 clock (the port pclk here), two 74x161 counters, a 74x27,
// a 74x00 and a 28C64 EEPROM holding the program library (tools/eeprom.py).
// SELECT, eight DIP switches on the EEPROM's A4..A11, picks program p: it sits
// at p * 16. BOOT (and power-up) clears the counters, and the count steps the
// whole sequence by itself:
//
//   count     c7 c6   ~run~      what happens
//   0-63       0  0   low        load the splash (A12 = 0): 16 cells, 4 counts each
//   64-127     0  1   released   the CPU runs the splash: it shows p and halts;
//                                the count waits at 64 for ~halted~, then runs on
//   128-191    1  0   low        load program p (A12 = 1)
//   192        1  1   released   the CPU runs program p; the count stops here
//
// c2..c5 are the cell, 0..F, to the CPU's ADDRESS lines and the EEPROM's A0..A3.
// c0, c1 are the step within a cell. ~write~ is low only in step 0, while the
// clock is low, and only while loading (c6 = 0):
//
//   ~write~ = c0 | c1 | pclk | c6
//
// so the address moves (at a rising edge into step 0) half a clock before the
// write starts, and stays put for three counts after it ends: the slow rise of
// ~write~ through its pull-up never meets a new address. Every rising edge,
// where the counters change, has pclk high, which holds ~write~ high: no glitch.
//
// Every line into the CPU goes through a diode, so the programmer only adds
// what a switch or a button would: 1s onto DATA and ADDRESS (the CPU's 10 kΩ
// pull-downs make the 0s), lows onto ~write~ and ~run~ (their pull-ups make
// the highs). Left idle, it adds nothing, and the CPU's own switches still work.
`timescale 1ns/10ps
module programmer (input wire pclk,          // the programmer's 555, about 1 kHz
                   input wire boot,          // BOOT pressed (or the power-on pulse)
                   input wire [7:0] select,  // SELECT switches: on = 1
                   input wire j_halted_n,    // J1.17 from the CPU
                   output wire j_run_n, output wire j_write_n,    // J1.16, J1.15: pulled low or let go
                   output wire [3:0] j_a, output wire [7:0] j_d,  // J1.11-14, J1.3-10: 1s through the diodes
                   output wire done);        // for the testbench: the count has stopped at 192
    wire boot_n = ~boot;                     // BOOT pulls ~boot~ to ground; 10 kΩ up, 10 µF for power-on
    wire c0, c1, c2, c3, c4, c5, c6, c7, rco, ent, enp, step0, c6_n, w_n;
    wire [7:0] q;                            // the EEPROM's data pins

    ic74161 U2 (.p1(boot_n), .p2(pclk), .p3(1'b0), .p4(1'b0), .p5(1'b0), .p6(1'b0), .p7(enp), .p9(1'b1), .p10(ent),
                .p11(c3), .p12(c2), .p13(c1), .p14(c0), .p15(rco));                  // count bits 0-3
    ic74161 U3 (.p1(boot_n), .p2(pclk), .p3(1'b0), .p4(1'b0), .p5(1'b0), .p6(1'b0), .p7(enp), .p9(1'b1), .p10(rco),
                .p11(c7), .p12(c6), .p13(c5), .p14(c4), .p15());                     // count bits 4-7
    ic7427 U4 (.p1(c0), .p2(c1), .p13(pclk), .p12(step0),                // step 0, clock low: ¬(c0 | c1 | pclk)
               .p3(1'b0), .p4(1'b0), .p5(1'b0), .p9(1'b0), .p10(1'b0), .p11(1'b0));
    ic7400 U5 (.p1(c6), .p2(c7), .p3(ent),                               // stop at 192: ENT = ¬(c6 & c7)
               .p4(c6), .p5(j_halted_n), .p6(enp),                       // wait for the halt: ENP = ¬(c6 & ~halted~)
               .p9(c6), .p10(c6), .p8(c6_n),                             // loading
               .p12(step0), .p13(c6_n), .p11(w_n));                      // ~write~ = ¬(step 0 & loading)
    ic28C64 U6 (.p10(c2), .p9(c3), .p8(c4), .p7(c5),                     // A0-A3: the cell
                .p6(select[0]), .p5(select[1]), .p4(select[2]), .p3(select[3]),
                .p25(select[4]), .p24(select[5]), .p21(select[6]), .p23(select[7]),   // A4-A11: p, so p * 16
                .p2(c7),                                                 // A12: splash or program
                .p20(1'b0), .p22(c6), .p27(1'b1),                        // CE̅ on, OE̅ = c6: drive only while loading
                .p11(q[0]), .p12(q[1]), .p13(q[2]), .p15(q[3]), .p16(q[4]), .p17(q[5]), .p18(q[6]), .p19(q[7]));

    // the diodes: a 1 passes, a 0 or a let-go pin adds nothing
    genvar i;
    for (i = 0; i < 8; i = i + 1) begin : dd
        assign j_d[i] = q[i] === 1'b1;
    end
    assign j_a = {c5, c4, c3, c2};
    assign j_write_n = w_n;                  // a diode the other way: pulls ~write~ low, never high
    assign j_run_n = c6;                     // the same, through 220 Ω: low while loading
    assign done = c6 & c7;
endmodule
