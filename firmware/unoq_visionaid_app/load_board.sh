#!/bin/bash
# Build + load VisionAid onto the UNO Q over USB (adb) and (re)start it.
#   SENSORS=1 ./load_board.sh      # 1 = LEFT only, 3 = LEFT+RIGHT, 7 = all three (default)
set -e
cd "$(dirname "$0")"
ADB=~/.local/share/arduino_applab_workspace/arduino15/data/packages/arduino/tools/adb/32.0.0/adb
SENSORS=${SENSORS:-7} ./make_app.sh bench
$ADB push build/visionaid/. /home/arduino/ArduinoApps/visionaid/ >/dev/null
$ADB shell 'sync; arduino-app-cli app stop user:vitalguard >/dev/null 2>&1; arduino-app-cli app stop user:visionaid >/dev/null 2>&1; arduino-app-cli app start user:visionaid 2>&1 | tail -1'
echo "board: $($ADB shell "ip -4 -br addr show wlan0" | awk '{print $3}')"
