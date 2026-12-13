# Load the bitstream into the PYNQ-Z2 over its USB-JTAG port (micro-USB "PROG/UART", J8).
#   vivado -mode batch -source program_pynqz2.tcl
# Volatile: the FPGA forgets it at power-off. For stand-alone power-up see hardware/BRINGUP.md (step 3b).
cd [file dirname [file normalize [info script]]]
open_hw_manager
connect_hw_server -allow_non_jtag
open_hw_target
set dev [lindex [get_hw_devices xc7z020*] 0]
current_hw_device $dev
set_property PROGRAM.FILE out/visionaid_pynqz2.bit $dev
program_hw_devices $dev
refresh_hw_device $dev
puts "PROGRAMMED: [get_property NAME $dev]  DONE=[get_property REGISTER.CONFIG_STATUS.BIT14_DONE_PIN $dev]"
close_hw_manager
