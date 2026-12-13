# Safety island on the PYNQ-Z2 (Stage 3 prototype board)

The Stage 2 RTL (`../rtl/`) runs **unchanged** on the PYNQ-Z2's Zynq-7020 programmable logic. The only additions are:
- a board wrapper: an MMCM turns the 125 MHz board clock into the **same 27 MHz**, so every simulated timing number still holds; plus on-board buttons, LEDs and test points;
- two build parameters for sensors that are not fitted.

The ARM cores (PS) are not used and are not in the alert path.

| File | What |
|---|---|
| `visionaid_pynqz2_top.v` | Wrapper: MMCM 125 → 27.000 MHz; buttons, LEDs, test points |
| `visionaid_pynqz2.xdc` | Pins, checked against the official PYNQ-Z2 constraints (Xilinx/PYNQ v3.0.1 `base.xdc`); 125 MHz on H16 |
| `build_pynqz2.tcl` | Non-project Vivado build → `out/visionaid_pynqz2.bit` + reports. `-tclargs <US_EN> <LIDAR_EN>` |
| `program_pynqz2.tcl` | Load the bitstream over USB-JTAG |
| `tb_pynqz2.v`, `sim_pynqz2.sh` | Board-level simulation with Xilinx's real MMCM model (xsim) |

## Results so far (laptop: Vivado 2026.1; **not yet on hardware**)

| Check | Result | Source |
|---|---|---|
| Timing at 27 MHz | **met, WNS +29.5 ns** | `out/timing_summary.rpt` |
| Resources | 679 LUT (1.3 %), 612 FF (0.6 %), 1 DSP, 1 MMCM | `out/utilization.rpt` |
| Estimated on-chip power | 0.24 W (Vivado estimate, not measured) | `out/power.rpt` |
| MMCM output | 37.037 ns = 27.000 MHz | `out/sim_pynqz2.log` |
| Echo fall → motor on (through the wrapper) | **117 ns** (simulated) | `out/sim_pynqz2.log` |
| First status frame on the Pi UART | left = 800 mm for an 800 mm echo; checksum OK | `out/sim_pynqz2.log` |
| HC-SR04 38 ms "no echo" pulse | read as "nothing in range" | `out/sim_pynqz2.log` |
| Tang Nano 9K regression after adding `US_EN` / `LIDAR_EN` | identical log, ALL TESTS PASSED | `../sim/sim_results.log` |

Pin map, wiring, loading and bring-up: [`../../../hardware/BRINGUP.md`](../../../hardware/BRINGUP.md).
