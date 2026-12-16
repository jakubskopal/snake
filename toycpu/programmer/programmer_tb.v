// programmer_tb.v - the programmer plugged into the board with the loader.
//
//   vvp programmer_tb.vvp +rom=programmer/library.hex +slot=01 +expect=012A
//   vvp programmer_tb.vvp +rom=... +slot=01 +slot2=07 +expect=012A07      (BOOT again, after it halts)
//   vvp programmer_tb.vvp +rom=... +slot=02 +press=GREEN +expect=0202
//   vvp programmer_tb.vvp +rom=... +slot=03 +expect=03C0FFEEC0DEF00D   (walk.hex, which rewrites itself)
//
// Both models are chip by chip: board/board_cpu_loader.v (from the wiring list)
// and programmer/programmer.v. Nobody touches the CPU's switches: its RAM starts
// unknown, power-up pulses BOOT, and the programmer loads and runs the splash
// (which shows the slot number) and then the program. +expect is every value
// DSP sends to the display, two hex digits each, splash included.
`timescale 1ns/10ps
module programmer_tb;
    reg clk = 0, pclk = 0, boot = 1;
    reg [1:0] btn = 0;
    reg [7:0] select = 0;
    wire [7:0] disp, j_d;
    wire [3:0] j_a;
    wire disp_we, halted, j_run_n, j_write_n, j_halted_n, done;

    toycpu cpu (.clk(clk), .reset(1'b0), .btn(btn), .load(1'b0), .write(1'b0), .sw_addr(4'h0), .sw_data(8'h00),
                .j_run_n(j_run_n), .j_write_n(j_write_n), .j_a(j_a), .j_d(j_d), .j_halted_n(j_halted_n),
                .disp(disp), .disp_we(disp_we), .halted(halted));
    programmer prog (.pclk(pclk), .boot(boot), .select(select), .j_halted_n(j_halted_n),
                     .j_run_n(j_run_n), .j_write_n(j_write_n), .j_a(j_a), .j_d(j_d), .done(done));

    always #5 clk = ~clk;      // the CPU's 555
    always #7 pclk = ~pclk;    // the programmer's: a different speed, it does not matter

    reg [8*200-1:0] rom;
    reg [8*600-1:0] expect_s;
    reg [8*8-1:0] press_s;
    reg [7:0] got [0:299];
    reg [7:0] want;
    integer ngot = 0, i, slot = 0, slot2 = -1, press = 0, t;
    reg ok;

    always @(posedge clk) if (cpu.execute && disp_we && ngot < 300) begin
        got[ngot] = cpu.a;  ngot = ngot + 1;
    end
    // what the programmer is doing, as it changes
    always @(j_run_n) $display("%8.0f ns  ~run~ %0s", $realtime, j_run_n ? "released: the CPU runs" : "low: the programmer has the RAM");

    function [3:0] hexval(input [7:0] c);
        hexval = c >= "a" ? c - "a" + 10 : c >= "A" ? c - "A" + 10 : c - "0";
    endfunction

    task boot_and_wait;
        begin
            boot = 1;  #40 boot = 0;              // the power-on pulse, or BOOT pressed
            t = 0;
            while (!(done && halted) && t < 200000) begin
                @(posedge clk) t = t + 1;
                if (press != 0 && done && t > 0 && btn == 0) begin   // press once the program runs
                    repeat (10) @(posedge clk);
                    btn = press;  repeat (4) @(posedge clk);  btn = 0;  press = 0;
                end
            end
        end
    endtask

    initial begin
        if (!$value$plusargs("rom=%s", rom)) rom = "programmer/library.hex";
        if (!$value$plusargs("expect=%s", expect_s)) expect_s = "";
        if (!$value$plusargs("slot=%h", slot)) slot = 0;
        if (!$value$plusargs("slot2=%h", slot2)) slot2 = -1;
        if ($value$plusargs("press=%s", press_s)) press = press_s == "RED" ? 1 : press_s == "GREEN" ? 2 : 3;
        $readmemh(rom, prog.U6.rom);
        select = slot;
        $display("power-up, SELECT = %h", select);
        boot_and_wait;
        if (slot2 >= 0) begin
            select = slot2;
            $display("BOOT pressed, SELECT = %h", select);
            boot_and_wait;
        end
        $write("shown  :");
        for (i = 0; i < ngot; i = i + 1)
            if (ngot <= 12 || i < 6 || i >= ngot - 4) $write(" %h", got[i]);
            else if (i == 6) $write(" ..");
        if (ngot > 12) $write("   (%0d values)", ngot);
        $display("");
        ok = done && halted;
        for (i = 0; i < ngot; i = i + 1) begin
            want = {hexval(expect_s[8*(2*(ngot-1-i)+1) +: 8]), hexval(expect_s[8*(2*(ngot-1-i)) +: 8])};
            if (got[i] !== want) ok = 0;
        end
        if (expect_s[8*(2*ngot) +: 8] != 0) ok = 0;
        $display("%0s", ok ? "PASS" : "FAIL");
        $finish;
    end
endmodule
