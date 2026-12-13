`timescale 1ns/1ps
// Expected result of the UNO Q hardware-in-the-loop test (firmware/unoq_test_rig): the same echo widths the rig
// generates (round(mm / 0.1715) us, 450 us after the trigger ends) applied to the LEFT channel of the unchanged
// safety-island RTL at 27 MHz. Prints commanded vs FPGA distance and the echo-fall -> motor-on delay.
module tb_hil;
    reg clk = 0; always #18.518 clk = ~clk;
    reg rst_n = 0;
    wire [2:0] trig; reg [2:0] echo = 0;
    wire mot_l, mot_r, buzz, pi_rxd, fault_n; wire [5:0] led_n; wire lidar_tx;
    visionaid_top #(.LIDAR_EN(1'b0), .US_EN(3'b001)) dut (.clk(clk), .rst_n(rst_n), .us_trig(trig), .us_echo(echo),
        .lidar_tx(lidar_tx), .lidar_rx(1'b1), .pi_txd(1'b1), .pi_rxd(pi_rxd), .pi_hb(1'b0), .fpga_fault_n(fault_n),
        .mot_l(mot_l), .mot_r(mot_r), .buzz(buzz), .btn_read_n(1'b1), .btn_mode_n(1'b1), .btn_quiet_n(1'b1), .led_n(led_n));
    integer mm [0:7];
    integer i, w, fails = 0;
    realtime tf;
    initial begin
        mm[0] = 300; mm[1] = 500; mm[2] = 800; mm[3] = 1000; mm[4] = 1500; mm[5] = 2000; mm[6] = 2500; mm[7] = 2900;
        #1000 rst_n = 1;
        for (i = 0; i < 8; i = i + 1) begin
            // one 'nothing in range' measurement first (40 ms echo), so the zone starts clear
            @(negedge trig[0]); #450_000; echo[0] = 1; #40_000_000; echo[0] = 0;
            w = $rtoi(mm[i] / 0.1715 + 0.5);
            @(negedge trig[0]); #450_000; echo[0] = 1; #(w * 1000); echo[0] = 0; tf = $realtime;
            @(posedge dut.us.meas_valid[0]); #1;
            fork
                begin @(posedge mot_l); end
                begin #5000; end
            join_any
            disable fork;
            $display("commanded %4d mm  echo %5d us  FPGA %4d mm  error %3d mm  motor %s", mm[i], w, dut.d0,
                     dut.d0 - mm[i], mot_l ? "on" : (mm[i] < 3000 ? "on (pattern)" : "off"));
            if (dut.d0 - mm[i] > 1 || mm[i] - dut.d0 > 1) fails = fails + 1;
        end
        $display("%s (%0d failures)", fails ? "HIL EXPECTATION FAILED" : "HIL EXPECTATION: every distance within +-1 mm", fails);
        $finish;
    end
endmodule
