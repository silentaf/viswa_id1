#!/bin/bash
# Live VisionAid on the laptop with the dashboard, connected to the UNO Q; records the dashboard for the video.
#   ./run_demo.sh [board-ip] [camera: usb0 | usb1]      q / Esc in the window stops it
#   SIM_ADDONS=1 ./run_demo.sh adds a SIMULATED pulse row (tagged); off by default
#   LEFT + RIGHT are IR obstacle modules by default (firmware IR=2 SENSORS=3); IR_FLAG=--ir-left SENSORS=1 for one IR
cd "$(dirname "$0")"
IP=${1:-192.168.0.59}; CAM=${2:-usb0}
mkdir -p ../../video/clips
exec ../../tools/pi-env/bin/python -m visionaid_pi.live --serial tcp:$IP --camera $CAM --no-imu ${IR_FLAG---ir-left --ir-right} --sensors ${SENSORS:-3} $([ "${SIM_ADDONS:-0}" = 1 ] && echo --sim-addons) --show \
     --record ../../video/clips/dashboard_$(date +%H%M%S).mp4 --logs results_pi5/unoq_live
