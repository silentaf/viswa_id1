#!/bin/bash
# One-time setup of the Raspberry Pi 5 (Raspberry Pi OS 64-bit, Bookworm or Trixie) for VisionAid live mode.
#   cd design/pi && bash setup_pi5.sh
# Then reboot (the UART change needs it) and run:  bash run_live.sh
set -e
cd "$(dirname "$0")"

echo "== apt packages (camera, GPIO, I2C, audio)"
sudo apt-get update
sudo apt-get install -y python3-venv python3-picamera2 python3-gpiozero python3-lgpio python3-smbus2 \
    python3-serial python3-opencv i2c-tools alsa-utils pipewire-audio libportaudio2

echo "== UART0 on GPIO14/15 (-> /dev/ttyAMA0) and I2C for the IMU"
CFG=/boot/firmware/config.txt
grep -q '^dtparam=uart0=on' $CFG || echo 'dtparam=uart0=on' | sudo tee -a $CFG
sudo raspi-config nonint do_i2c 0 || true
sudo raspi-config nonint do_serial_cons 1 || true      # no login console on the UART
sudo usermod -aG dialout,gpio,i2c,video "$USER"

echo "== Python venv (uses the apt picamera2 / gpiozero via system site packages)"
python3 -m venv --system-site-packages ~/visionaid-venv
~/visionaid-venv/bin/pip install --upgrade pip
~/visionaid-venv/bin/pip install onnxruntime piper-tts pyserial "gpiod>=2.1" matplotlib
# OCR: the 1.4.x package supports Python <= 3.12 (Bookworm); on Trixie (Python 3.13) use the newer 'rapidocr'
if python3 -c 'import sys; sys.exit(0 if sys.version_info < (3, 13) else 1)'; then
    ~/visionaid-venv/bin/pip install rapidocr-onnxruntime
else
    ~/visionaid-venv/bin/pip install rapidocr
fi

echo "== models (copy from the laptop's tools/models if this fails: no internet needed after this step)"
mkdir -p models
for f in yolov5n.onnx en_US-lessac-medium.onnx en_US-lessac-medium.onnx.json hi_IN-pratham-medium.onnx hi_IN-pratham-medium.onnx.json; do
    [ -f models/$f ] || echo "  MISSING models/$f  -> scp it from the laptop: tools/models/$f"
done
cp -n training/results/pothole_yolo11n.onnx models/ 2>/dev/null || true

echo "== done. Reboot now, then: bash run_live.sh"
