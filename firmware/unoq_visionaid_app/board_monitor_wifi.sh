#!/bin/bash
# The safety island's status lines over Wi-Fi (Ctrl-C to stop), saved to design/pi/results_pi5/.
OUT="$(dirname "$0")/../../design/pi/results_pi5/board_monitor_$(date +%Y%m%d_%H%M%S).log"
ssh -t -t -o BatchMode=yes arduino@${BOARD:-192.168.0.59} 'arduino-app-cli monitor' | tr -d '\r' | tee "$OUT"
