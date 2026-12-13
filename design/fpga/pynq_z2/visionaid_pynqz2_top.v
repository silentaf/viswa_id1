`timescale 1ns/1ps
// VisionAid safety island on the TUL PYNQ-Z2 (Zynq-7020, xc7z020clg400-1): board wrapper.
//
// The safety island is the SAME verified RTL as the Tang Nano 9K design (../rtl/visionaid_top.v),
// clocked at the SAME 27 MHz, so every simulated timing number carries over unchanged.
// The wrapper only adds:
//   * MMCM: 125 MHz board oscillator (H16) -> 27.000 MHz (125 / 5 x 40.5 / 37.5); the safety island
//     is held in reset until the MMCM locks. It uses programmable logic (PL) only; the ARM cores
//     (PS) are not in the alert path.
//   * on-board buttons BTN0..BTN2 (active high) OR'd with the external strap buttons (active low);
//     BTN3 = reset.
//   * on-board LEDs: LD0 motor L, LD1 motor R, LD2 drop-off, LD3 fault; LD4 red = AI offline,
//     LD4 blue = quiet mode; LD5 green blinks 1 Hz = "27 MHz clock alive and MMCM locked".
//   * test points on Pmod JA (echo L, motor L / R on-envelope, buzzer) for latency measurement with a
//     logic analyser or the Pi 5 (see ../../../hardware/BRINGUP.md).
module visionaid_pynqz2_top #(
    parameter [2:0] US_EN    = 3'b111,
    parameter       LIDAR_EN = 1'b1
) (
    input  wire       sysclk,         // H16, 125 MHz
    input  wire [3:0] btn,            // on-board BTN0..3, active high
    output wire [3:0] led,            // on-board LD0..3, active high
    output wire       led4_r, led4_g, led4_b,
    output wire       led5_r, led5_g, led5_b,
    // Arduino header (3.3 V only! HC-SR04 echo lines need a 5 V -> 3.3 V divider)
    output wire [2:0] us_trig,        // D2, D4, D6  (L, R, H)
    input  wire [2:0] us_echo,        // D3, D5, D7
    input  wire       lidar_rx,       // D0  <- TF-Luna TXD
    output wire       lidar_tx,       // D1  -> TF-Luna RXD (idle high)
    output wire       mot_l,          // D8  -> motor driver L
    output wire       mot_r,          // D9  -> motor driver R
    output wire       buzz,           // D10 -> buzzer driver
    input  wire       ext_read_n,     // D11 strap button READ  (to GND, internal pull-up)
    input  wire       ext_mode_n,     // D12 strap button MODE
    input  wire       ext_quiet_n,    // D13 strap button QUIET
    // Pmod JB: Raspberry Pi 5 link (3.3 V both sides, common GND on JB pin 5)
    input  wire       pi_txd,         // JB1 <- Pi GPIO14 (header pin 8)
    output wire       pi_rxd,         // JB2 -> Pi GPIO15 (header pin 10)
    input  wire       pi_hb,          // JB3 <- Pi GPIO17 (header pin 11)
    output wire       fpga_fault_n,   // JB4 -> Pi GPIO27 (header pin 13)
    // Pmod JA: test points
    output wire [3:0] tp              // JA1 echo L, JA2 motor L, JA3 motor R, JA4 buzzer
);
    // ---------------- 125 MHz -> 27 MHz
    wire clk125, clkfb, clk27_u, clk27, locked;
    IBUF ibuf_clk (.I(sysclk), .O(clk125));
    MMCME2_BASE #(
        .CLKIN1_PERIOD   (8.000),
        .DIVCLK_DIVIDE   (5),       // PFD 25 MHz
        .CLKFBOUT_MULT_F (40.500),  // VCO 1012.5 MHz
        .CLKOUT0_DIVIDE_F(37.500)   // 27.000 MHz exactly
    ) mmcm (
        .CLKIN1(clk125), .CLKFBIN(clkfb), .CLKFBOUT(clkfb), .CLKOUT0(clk27_u), .LOCKED(locked),
        .RST(1'b0), .PWRDWN(1'b0),
        .CLKOUT0B(), .CLKOUT1(), .CLKOUT1B(), .CLKOUT2(), .CLKOUT2B(), .CLKOUT3(), .CLKOUT3B(),
        .CLKOUT4(), .CLKOUT5(), .CLKOUT6(), .CLKFBOUTB()
    );
    BUFG bufg27 (.I(clk27_u), .O(clk27));

    // ---------------- the safety island (unchanged RTL)
    wire [5:0] led_n;   // {ai_offline, any_fault, drop, quiet, mot_r, mot_l}, active low
    visionaid_top #(.CLK_HZ(27_000_000), .US_EN(US_EN), .LIDAR_EN(LIDAR_EN)) island (
        .clk(clk27), .rst_n(locked & ~btn[3]),
        .us_trig(us_trig), .us_echo(us_echo), .lidar_tx(lidar_tx), .lidar_rx(lidar_rx),
        .pi_txd(pi_txd), .pi_rxd(pi_rxd), .pi_hb(pi_hb), .fpga_fault_n(fpga_fault_n),
        .mot_l(mot_l), .mot_r(mot_r), .buzz(buzz),
        .btn_read_n (ext_read_n  & ~btn[0]),
        .btn_mode_n (ext_mode_n  & ~btn[1]),
        .btn_quiet_n(ext_quiet_n & ~btn[2]),
        .led_n(led_n)
    );
    wire [5:0] st = ~led_n;

    // ---------------- LEDs: 1 Hz alive blink; RGB LEDs dimmed to 1/8 duty (they are very bright)
    reg [24:0] cnt = 0;
    reg        alive = 1'b0;
    always @(posedge clk27) begin
        if (cnt == 25'd13_499_999) begin cnt <= 0; alive <= ~alive; end
        else cnt <= cnt + 1'b1;
    end
    wire dim = (cnt[2:0] == 3'd0);
    assign led    = {st[4], st[3], st[1], st[0]};      // fault, drop, motor R, motor L
    assign led4_r = st[5] & dim;                        // AI offline
    assign led4_b = st[2] & dim;                        // quiet mode
    assign led4_g = 1'b0;
    assign led5_g = alive & locked & dim;
    assign led5_r = 1'b0;
    assign led5_b = 1'b0;

    // Test points. The motor outputs are PWM-limited (~105 kHz), which would flood a GPIO edge timer, so the motor
    // test points carry the PWM ENVELOPE: it rises combinationally with the motor pin (no added delay) and falls
    // 48 clocks (1.8 us) after the last PWM pulse. The PWM off-time is 24 clocks, so it is steady while the motor is on.
    reg [5:0] hold_l = 0, hold_r = 0;
    always @(posedge clk27) begin
        hold_l <= mot_l ? 6'd48 : (hold_l != 0 ? hold_l - 1'b1 : 6'd0);
        hold_r <= mot_r ? 6'd48 : (hold_r != 0 ? hold_r - 1'b1 : 6'd0);
    end
    assign tp = {buzz, mot_r | (hold_r != 0), mot_l | (hold_l != 0), us_echo[0]};
endmodule
