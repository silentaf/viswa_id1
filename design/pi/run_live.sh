#!/bin/bash
# Start VisionAid live mode on the Pi 5 (extra arguments are passed on, e.g. --lang hi --pothole).
cd "$(dirname "$0")"
export VISIONAID_MODELS="$(pwd)/models"
exec ~/visionaid-venv/bin/python -m visionaid_pi.live --serial /dev/ttyAMA0 --camera picam "$@"
