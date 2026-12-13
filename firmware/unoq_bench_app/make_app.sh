#!/bin/bash
# Builds an Arduino App (App Lab / arduino-app-cli layout) that runs the REAL backup firmware
# (../unoq_safety_island) in BENCH mode, so the UNO Q can be tested with no sensors attached.
#   ./make_app.sh [bench_level]     (default 2: self-echo on A2, needs one jumper wire A2 -> D3)
# Output: build/visionaid-bench/  -> copy to the board's ~/ArduinoApps/ (see README.md)
set -e
cd "$(dirname "$0")"
LEVEL="${1:-2}"
APP=build/visionaid-bench
rm -rf "$APP"; mkdir -p "$APP/sketch" "$APP/python"
{ echo "#define BENCH $LEVEL   // set by make_app.sh"; cat ../unoq_safety_island/unoq_safety_island.ino; } > "$APP/sketch/sketch.ino"
cp ../unoq_safety_island/island_logic.h "$APP/sketch/"
cp sketch.yaml "$APP/sketch/"
cp app.yaml "$APP/"
cp main.py "$APP/python/"
echo "built $APP (BENCH=$LEVEL)"
