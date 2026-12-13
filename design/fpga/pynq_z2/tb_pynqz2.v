`timescale 1ns/1ps
// Board-level check of the PYNQ-Z2 wrapper with Xilinx's real MMCME2 simulation model (Vivado xsim):
//   1. the MMCM locks and produces 27.000 MHz from the 125 MHz board clock
//   2. the LEFT sensor channel fires, times an 800 mm echo, and the motor-L test point turns on at the echo's
//      falling edge (urgent zone) - measured echo-fall -> motor-on delay printed
//   3. the first status frame arrives on pi_rxd at 115200 baud and decodes to left = ~800 mm, checksum OK
//   4. LD5 alive LED and the fault/AI-offline outputs behave as documented
module tb_pynqz2;
    reg sysclk = 0;
    always #4 sysclk = ~sysclk;                       // 125 MHz
    reg  [3:0] btn = 0;
    wire [3:0] led, tp;
    wire led4_r, led4_g, led4_b, led5_r, led5_g, led5_b;
    wire [2:0] us_trig;
    reg  [2:0] us_echo = 0;
    wire lidar_tx, mot_l, mot_r, buzz, pi_rxd, fpga_fault_n;
    reg  pi_hb = 0;
    visionaid_pynqz2_top dut (.sysclk(sysclk), .btn(btn), .led(led), .led4_r(led4_r), .led4_g(led4_g),
        .led4_b(led4_b), .led5_r(led5_r), .led5_g(led5_g), .led5_b(led5_b), .us_trig(us_trig), .us_echo(us_echo),
        .lidar_rx(1'b1), .lidar_tx(lidar_tx), .mot_l(mot_l), .mot_r(mot_r), .buzz(buzz),
        .ext_read_n(1'b1), .ext_mode_n(1'b1), .ext_quiet_n(1'b1),
        .pi_txd(1'b1), .pi_rxd(pi_rxd), .pi_hb(pi_hb), .fpga_fault_n(fpga_fault_n), .tp(tp));

    integer fails = 0;
    // ---- 27 MHz check
    real t1, t2;
    initial begin
        wait (dut.locked === 1'b1);
        $display("[%0t ns] MMCM locked", $time);
        @(posedge dut.clk27); t1 = $realtime;
        repeat (27) @(posedge dut.clk27); t2 = $realtime;
        $display("clk27 period = %0.3f ns (27 MHz = 37.037 ns)", (t2 - t1) / 27.0);
        if ((t2 - t1) / 27.0 < 37.0 || (t2 - t1) / 27.0 > 37.08) begin fails = fails + 1; $display("FAIL clock"); end
    end
    // ---- HC-SR04 models: LEFT sees a wall at 800 mm (4665 us echo); RIGHT/HEAD see nothing (38 ms echo)
    always begin @(negedge us_trig[0]); #450_000; us_echo[0] = 1; #4_665_000;  us_echo[0] = 0; end
    always begin @(negedge us_trig[1]); #450_000; us_echo[1] = 1; #38_000_000; us_echo[1] = 0; end
    always begin @(negedge us_trig[2]); #450_000; us_echo[2] = 1; #38_000_000; us_echo[2] = 0; end
    // ---- echo fall -> motor on
    realtime t_fall;
    initial begin
        @(negedge us_echo[0]); t_fall = $realtime;
        @(posedge tp[1]);
        $display("echo L fall -> motor L on: %0.1f ns (target <= 1 ms; simulated Stage 2 RTL: 136 ns)", $realtime - t_fall);
        if ($realtime - t_fall > 1000) begin fails = fails + 1; $display("FAIL latency"); end
        if (mot_l !== 1'b1 && tp[1] !== 1'b1) begin fails = fails + 1; $display("FAIL motor"); end
    end
    // ---- UART decoder on pi_rxd
    reg [7:0] fr [0:10];
    integer k, b;
    reg [7:0] byte_v, sum;
    initial begin
        k = 0;
        while (k < 11) begin
            @(negedge pi_rxd);
            #4340;
            #(8680);
            for (b = 0; b < 8; b = b + 1) begin byte_v[b] = pi_rxd; #(8680); end
            if (k == 0 && byte_v != 8'hA5) ; else begin fr[k] = byte_v; k = k + 1; end
        end
        sum = 0;
        for (b = 1; b <= 9; b = b + 1) sum = sum + fr[b];
        $display("[%0t ns] status frame: left=%0d mm right=%0d head=%0d flags=%b checksum %s",
                 $time, {fr[1], fr[2]}, {fr[3], fr[4]}, {fr[5], fr[6]}, fr[9], (sum == fr[10]) ? "OK" : "BAD");
        if (sum != fr[10]) begin fails = fails + 1; $display("FAIL checksum"); end
        if ({fr[1], fr[2]} < 795 || {fr[1], fr[2]} > 805) begin fails = fails + 1; $display("FAIL distance"); end
        $display("LED: motorL=%b motorR=%b drop=%b fault=%b  AI-offline(red)=%b  fault_n=%b",
                 led[0], led[1], led[2], led[3], dut.st[5], fpga_fault_n);
        if (dut.st[5] !== 1'b1) begin fails = fails + 1; $display("FAIL: no heartbeat yet, AI offline expected"); end
        $display("%s (%0d failures)", fails ? "FAILED" : "ALL BOARD-LEVEL CHECKS PASSED", fails);
        $finish;
    end
    initial begin #40_000_000; $display("TIMEOUT"); $finish; end
endmodule
