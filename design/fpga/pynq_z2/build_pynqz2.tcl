# Build the VisionAid safety-island bitstream for the PYNQ-Z2 (non-project flow).
#   vivado -mode batch -source build_pynqz2.tcl -tclargs [US_EN] [LIDAR_EN]
#   e.g. -tclargs 111 1   (default: 3 ultrasonic fitted (L,R,H) + LiDAR)
#        -tclargs 011 0   (L and R ultrasonic only, no LiDAR)
# Outputs in ./out/: visionaid_pynqz2.bit, utilisation / timing / DRC reports, build_info.txt
# Vivado splits file arguments at spaces and the project path contains one, so work in relative paths.
cd [file dirname [file normalize [info script]]]
set here .
set out  out
file mkdir $out
set us_en "111"; set lidar_en 1
if {[llength $argv] >= 1} { set us_en [lindex $argv 0] }
if {[llength $argv] >= 2} { set lidar_en [lindex $argv 1] }
puts "VisionAid build: US_EN=3'b$us_en LIDAR_EN=$lidar_en"

foreach f [lsort [glob ../rtl/*.v]] { read_verilog $f }
read_verilog [file join $here visionaid_pynqz2_top.v]
read_xdc     [file join $here visionaid_pynqz2.xdc]
synth_design -top visionaid_pynqz2_top -part xc7z020clg400-1 \
    -generic "US_EN=3'b$us_en" -generic "LIDAR_EN=1'b$lidar_en"
opt_design
place_design
phys_opt_design
route_design
report_utilization    -file [file join $out utilization.rpt]
report_timing_summary -file [file join $out timing_summary.rpt] -max_paths 10
report_clocks         -file [file join $out clocks.rpt]
report_drc            -file [file join $out drc.rpt]
report_power          -file [file join $out power.rpt]
write_bitstream -force [file join $out visionaid_pynqz2.bit]
set wns [get_property SLACK [get_timing_paths -max_paths 1 -nworst 1 -setup]]
set f [open [file join $out build_info.txt] w]
puts $f "part xc7z020clg400-1 (PYNQ-Z2)"
puts $f "US_EN=3'b$us_en LIDAR_EN=$lidar_en"
puts $f "worst setup slack (ns): $wns"
puts $f "built: [clock format [clock seconds] -format {%Y-%m-%d %H:%M:%S}]"
puts $f "vivado: [version -short]"
close $f
puts "DONE: WNS $wns ns"
