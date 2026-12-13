#!/bin/bash
# Builds the single-board VisionAid app for the UNO Q: the REAL safety-island firmware with LINK_BRIDGE=1
# (no Pi wires) + the Linux relay (main.py) that forwards status to the AI computer (laptop) over Wi-Fi.
#   ./make_app.sh            -> build/visionaid/   (copy to the board's ~/ArduinoApps/, see README.md)
#   ./make_app.sh bench      -> same, plus BENCH=1 status lines on the serial monitor
#   SENSORS=1 ./make_app.sh  -> only LEFT fitted (bit0 LEFT, bit1 RIGHT, bit2 HEAD; 3 = left+right; default 7 = all)
#   IR=1 SENSORS=1 ./make_app.sh bench  -> LEFT is an IR obstacle module on D3 (on/off, no distance)
#   IR=2 SENSORS=3 ./make_app.sh bench  -> LEFT + RIGHT IR modules (OUT on D3 and D5)
#   EXTRAS=1 ...                          -> also the I2C add-ons (MPU6050 fall, MAX30102 pulse ox, SSD1306 OLED)
set -e
cd "$(dirname "$0")"
APP=build/visionaid
rm -rf "$APP"; mkdir -p "$APP/sketch" "$APP/python"
{ echo "#define LINK_BRIDGE 1   // set by make_app.sh"
  echo "#define SENSOR_MASK ${SENSORS:-7}"
  [ "$1" = bench ] && echo "#define BENCH 1"
  [ "${IR:-0}" != 0 ] && echo "#define IR_MASK $([ "${IR}" = 2 ] && echo 3 || echo 1)   // IR obstacle modules (on/off): 1 = LEFT, 3 = LEFT + RIGHT"
  [ "${EXTRAS:-0}" = 1 ] && echo "#define EXTRAS 1    // I2C add-ons: fall detection, pulse oximeter, OLED"
  cat ../unoq_safety_island/unoq_safety_island.ino; } > "$APP/sketch/sketch.ino"
cp ../unoq_safety_island/island_logic.h ../unoq_safety_island/extras.h sketch.yaml "$APP/sketch/"
cp app.yaml "$APP/"
cp main.py "$APP/python/"
echo "built $APP"
