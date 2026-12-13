#!/bin/bash
# Board-level simulation of the PYNQ-Z2 wrapper with the real Xilinx MMCM model (Vivado xsim). ~1-3 min.
cd "$(dirname "$0")"
V=/opt/Xilinx/2026.1/2026.1/Vivado
mkdir -p xsim_work && cd xsim_work
"$V/bin/xvlog" ../../rtl/*.v ../visionaid_pynqz2_top.v ../tb_pynqz2.v "$V/data/verilog/src/glbl.v" > xvlog.log || { cat xvlog.log; exit 1; }
"$V/bin/xelab" -L unisims_ver tb_pynqz2 glbl -s tb_pynqz2 -timescale 1ns/1ps > xelab.log || { cat xelab.log; exit 1; }
"$V/bin/xsim" tb_pynqz2 -R | tee ../out/sim_pynqz2.log
