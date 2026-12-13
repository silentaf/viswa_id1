## VisionAid safety island - TUL PYNQ-Z2 pin constraints.
## Pin numbers checked against the official PYNQ-Z2 base overlay constraints
## (github.com/Xilinx/PYNQ, tag v3.0.1, boards/Pynq-Z2/base/vivado/constraints/base.xdc)
## and the PYNQ-Z2 reference manual (125 MHz PL clock on H16).
## ALL PL I/O on this board is 3.3 V LVCMOS. Never connect a 5 V signal directly.

## 125 MHz clock
set_property -dict {PACKAGE_PIN H16 IOSTANDARD LVCMOS33} [get_ports sysclk]
create_clock -name sysclk -period 8.000 [get_ports sysclk]

## On-board buttons, LEDs
set_property -dict {PACKAGE_PIN D19 IOSTANDARD LVCMOS33} [get_ports {btn[0]}]
set_property -dict {PACKAGE_PIN D20 IOSTANDARD LVCMOS33} [get_ports {btn[1]}]
set_property -dict {PACKAGE_PIN L20 IOSTANDARD LVCMOS33} [get_ports {btn[2]}]
set_property -dict {PACKAGE_PIN L19 IOSTANDARD LVCMOS33} [get_ports {btn[3]}]
set_property -dict {PACKAGE_PIN R14 IOSTANDARD LVCMOS33} [get_ports {led[0]}]
set_property -dict {PACKAGE_PIN P14 IOSTANDARD LVCMOS33} [get_ports {led[1]}]
set_property -dict {PACKAGE_PIN N16 IOSTANDARD LVCMOS33} [get_ports {led[2]}]
set_property -dict {PACKAGE_PIN M14 IOSTANDARD LVCMOS33} [get_ports {led[3]}]
set_property -dict {PACKAGE_PIN L15 IOSTANDARD LVCMOS33} [get_ports led4_b]
set_property -dict {PACKAGE_PIN G17 IOSTANDARD LVCMOS33} [get_ports led4_g]
set_property -dict {PACKAGE_PIN N15 IOSTANDARD LVCMOS33} [get_ports led4_r]
set_property -dict {PACKAGE_PIN G14 IOSTANDARD LVCMOS33} [get_ports led5_b]
set_property -dict {PACKAGE_PIN L14 IOSTANDARD LVCMOS33} [get_ports led5_g]
set_property -dict {PACKAGE_PIN M15 IOSTANDARD LVCMOS33} [get_ports led5_r]

## Arduino header D0..D13
set_property -dict {PACKAGE_PIN T14 IOSTANDARD LVCMOS33 PULLUP true} [get_ports lidar_rx]
set_property -dict {PACKAGE_PIN U12 IOSTANDARD LVCMOS33} [get_ports lidar_tx]
set_property -dict {PACKAGE_PIN U13 IOSTANDARD LVCMOS33 DRIVE 8} [get_ports {us_trig[0]}]
set_property -dict {PACKAGE_PIN V13 IOSTANDARD LVCMOS33 PULLDOWN true} [get_ports {us_echo[0]}]
set_property -dict {PACKAGE_PIN V15 IOSTANDARD LVCMOS33 DRIVE 8} [get_ports {us_trig[1]}]
set_property -dict {PACKAGE_PIN T15 IOSTANDARD LVCMOS33 PULLDOWN true} [get_ports {us_echo[1]}]
set_property -dict {PACKAGE_PIN R16 IOSTANDARD LVCMOS33 DRIVE 8} [get_ports {us_trig[2]}]
set_property -dict {PACKAGE_PIN U17 IOSTANDARD LVCMOS33 PULLDOWN true} [get_ports {us_echo[2]}]
set_property -dict {PACKAGE_PIN V17 IOSTANDARD LVCMOS33 DRIVE 8} [get_ports mot_l]
set_property -dict {PACKAGE_PIN V18 IOSTANDARD LVCMOS33 DRIVE 8} [get_ports mot_r]
set_property -dict {PACKAGE_PIN T16 IOSTANDARD LVCMOS33 DRIVE 8} [get_ports buzz]
set_property -dict {PACKAGE_PIN R17 IOSTANDARD LVCMOS33 PULLUP true} [get_ports ext_read_n]
set_property -dict {PACKAGE_PIN P18 IOSTANDARD LVCMOS33 PULLUP true} [get_ports ext_mode_n]
set_property -dict {PACKAGE_PIN N17 IOSTANDARD LVCMOS33 PULLUP true} [get_ports ext_quiet_n]

## Pmod JB (pins 1-4) : Raspberry Pi 5 link.  JB pin 5 = GND, pin 6 = 3.3 V (do NOT connect to the Pi)
set_property -dict {PACKAGE_PIN W14 IOSTANDARD LVCMOS33 PULLUP true}   [get_ports pi_txd]
set_property -dict {PACKAGE_PIN Y14 IOSTANDARD LVCMOS33}               [get_ports pi_rxd]
set_property -dict {PACKAGE_PIN T11 IOSTANDARD LVCMOS33 PULLDOWN true} [get_ports pi_hb]
set_property -dict {PACKAGE_PIN T10 IOSTANDARD LVCMOS33}               [get_ports fpga_fault_n]

## Pmod JA (pins 1-4) : test points
set_property -dict {PACKAGE_PIN Y18 IOSTANDARD LVCMOS33} [get_ports {tp[0]}]
set_property -dict {PACKAGE_PIN Y19 IOSTANDARD LVCMOS33} [get_ports {tp[1]}]
set_property -dict {PACKAGE_PIN Y16 IOSTANDARD LVCMOS33} [get_ports {tp[2]}]
set_property -dict {PACKAGE_PIN Y17 IOSTANDARD LVCMOS33} [get_ports {tp[3]}]

## Asynchronous inputs: every one goes through a 2-flop synchroniser inside the island.
set_false_path -from [get_ports {us_echo[*] lidar_rx pi_txd pi_hb ext_*_n btn[*]}]
set_false_path -to   [get_ports {us_trig[*] lidar_tx mot_l mot_r buzz pi_rxd fpga_fault_n led[*] led4_* led5_* tp[*]}]

set_property BITSTREAM.GENERAL.COMPRESS TRUE [current_design]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
