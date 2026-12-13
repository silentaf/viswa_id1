#!/bin/bash
# Show the UNO Q safety island's own status lines (1 per second) and save them: Ctrl-C to stop.
ADB=~/.local/share/arduino_applab_workspace/arduino15/data/packages/arduino/tools/adb/32.0.0/adb
OUT="$(dirname "$0")/../../design/pi/results_pi5/board_monitor_$(date +%Y%m%d_%H%M%S).log"
$ADB shell -t -t 'arduino-app-cli monitor' | tr -d '\r' | tee "$OUT"
