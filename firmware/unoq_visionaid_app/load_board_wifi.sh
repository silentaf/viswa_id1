#!/bin/bash
# Same as load_board.sh, over Wi-Fi (SSH key set up once with: ssh-copy-id arduino@<board-ip>), so the board can run
# from a charger / power bank instead of the laptop's USB port.
#   BOARD=192.168.0.59 IR=2 SENSORS=3 EXTRAS=1 ./load_board_wifi.sh
set -e
cd "$(dirname "$0")"
B=arduino@${BOARD:-192.168.0.59}
SENSORS=${SENSORS:-7} ./make_app.sh bench
ssh -o BatchMode=yes $B 'mkdir -p /home/arduino/ArduinoApps/visionaid'
scp -q -r build/visionaid/. $B:/home/arduino/ArduinoApps/visionaid/
ssh -o BatchMode=yes $B 'sync; arduino-app-cli app stop user:vitalguard >/dev/null 2>&1; arduino-app-cli app stop user:visionaid >/dev/null 2>&1; arduino-app-cli app start user:visionaid 2>&1 | tail -1'
