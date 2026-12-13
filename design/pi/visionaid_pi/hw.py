"""Hardware adapters for live mode on the Raspberry Pi 5.

Every adapter is optional except the UART link: if a camera, IMU or speaker is missing the app still runs
(the FPGA safety island does not need the Pi at all) and says what is missing at start-up.

Wiring (Pi 5 header -> PYNQ-Z2 Pmod JB), see hardware/BRINGUP.md:
    pin 8  GPIO14 TXD -> JB1      pin 10 GPIO15 RXD <- JB2
    pin 11 GPIO17 heartbeat -> JB3   pin 13 GPIO27 <- JB4 FAULT_N     pin 6/9/14 GND -> JB5 GND
"""
import math
import os
import shutil
import subprocess
import threading
import time


class SerialLink:
    """115200 8N1 UART to the FPGA. On the Pi 5 enable it with `dtparam=uart0=on` in /boot/firmware/config.txt;
    it then appears as /dev/ttyAMA0 (GPIO14/15)."""

    def __init__(self, port='/dev/ttyAMA0', baud=115200):
        import serial
        self.ser = serial.Serial(port, baud, timeout=0.02)

    def read(self, n=None):
        return self.ser.read(max(1, self.ser.in_waiting))

    def write(self, b):
        self.ser.write(b)

    def done(self):
        return False


class TcpLink:
    """Single-board UNO Q build: the safety island's status frames arrive over Wi-Fi from the relay running on the
    UNO Q's Linux side (firmware/unoq_visionaid_app). Same 11-byte frames as the UART, so the parser is unchanged.
    Commands go out as b'C<hex>\\n'. It is also the heartbeat: toggle() sends b'H\\n', which the relay passes to the
    MCU watchdog - so if this laptop app, the Wi-Fi or the relay stops, the MCU chirps 'AI offline'."""

    def __init__(self, host, port=5555):
        import socket
        self.sock = socket.create_connection((host, port), timeout=3.0)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.sock.settimeout(0.02)

    def read(self, n=None):
        import socket
        try:
            data = self.sock.recv(4096)
            if not data:
                raise ConnectionError('relay closed the connection')
            return data
        except socket.timeout:
            return b''

    def write(self, b):
        self.sock.sendall(b'C' + bytes(b).hex().encode() + b'\n')

    def toggle(self):
        self.sock.sendall(b'H\n')

    def done(self):
        return False


class ExtrasLink:
    """UNO Q add-ons (firmware EXTRAS=1): the relay sends one text line per update on TCP 5556:
    'falls,hr,spo2,finger,imu_ok,ox_ok,oled_ok'. Reads in a thread; latest() gives a dict or None (absent / stale)."""

    KEYS = ('falls', 'hr', 'spo2', 'finger', 'imu_ok', 'ox_ok', 'oled_ok', 'pitch', 'roll', 'g_lo', 'g_hi', 'fall_st', 'sos', 'sos_left')

    def __init__(self, host, port=5556):
        import threading
        import collections
        self.host, self.port, self.last, self.t = host, port, None, 0.0
        self.g_hist = collections.deque(maxlen=120)          # (t, min |a|, max |a|) per update, ~12 s at 10/s
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        import socket
        while True:
            try:
                s = socket.create_connection((self.host, self.port), timeout=3.0)
                s.settimeout(5.0)
                buf = b''
                while True:
                    chunk = s.recv(1024)
                    if not chunk:
                        break
                    buf += chunk
                    while b'\n' in buf:
                        line, buf = buf.split(b'\n', 1)
                        parts = line.decode('ascii', 'replace').strip().split(',')
                        if len(parts) in (7, 12, len(self.KEYS)):             # 7 / 12 = older firmware (no tilt / no SOS)
                            self.last = dict(zip(self.KEYS, (int(p) for p in parts)))
                            if 'g_hi' in self.last:
                                self.g_hist.append((time.monotonic(), self.last['g_lo'] / 100.0, self.last['g_hi'] / 100.0))
                            self.t = time.monotonic()
            except (OSError, ValueError):
                pass
            time.sleep(2.0)

    def latest(self):
        return self.last if self.last is not None and time.monotonic() - self.t < 3.0 else None


class Heartbeat:
    """Toggles GPIO17. The FPGA watchdog declares 'AI offline' after 750 ms without an edge."""

    def __init__(self, pin=17):
        from gpiozero import DigitalOutputDevice
        self.dev = DigitalOutputDevice(pin)
        self.state = False

    def toggle(self):
        self.state = not self.state
        self.dev.value = self.state


class FaultInput:
    """GPIO27 <- FPGA FAULT_N (low = sensor fault). Informational only; the status frame carries the detail."""

    def __init__(self, pin=27):
        from gpiozero import DigitalInputDevice
        self.dev = DigitalInputDevice(pin, pull_up=True)

    def fault(self):
        return self.dev.value == 0


class PiCamera:
    """Raspberry Pi Camera via picamera2. Format 'RGB888' gives B,G,R byte order = what OpenCV expects."""

    def __init__(self, size=(1280, 720)):
        from picamera2 import Picamera2
        self.cam = Picamera2()
        cfg = self.cam.create_video_configuration(main={'size': size, 'format': 'RGB888'}, buffer_count=4)
        self.cam.configure(cfg)
        self.cam.start()
        time.sleep(1.0)                                    # auto-exposure settles

    def capture(self):
        return self.cam.capture_array('main')


class CvCamera:
    """USB webcam fallback (OpenCV / V4L2)."""

    def __init__(self, index=0, size=(1280, 720)):
        import cv2
        self.cap = cv2.VideoCapture(index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, size[0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, size[1])
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not self.cap.isOpened():
            raise RuntimeError('camera %d not found' % index)

    def capture(self):
        for _ in range(2):                                 # drop the buffered (old) frame
            self.cap.grab()
        ok, img = self.cap.read()
        if not ok:
            raise RuntimeError('camera read failed')
        return img


class LatestFrame:
    """Grabs frames continuously in a thread so the AI always gets the newest image without waiting."""

    def __init__(self, camera):
        self.camera = camera
        self.frame, self.t = None, 0.0
        self.lock = threading.Lock()
        self.alive = True
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while self.alive:
            try:
                img = self.camera.capture()
                with self.lock:
                    self.frame, self.t = img, time.monotonic()
            except Exception:
                time.sleep(0.2)

    def get(self):
        with self.lock:
            return self.frame, self.t

    def age(self):
        return time.monotonic() - self.t if self.t else 1e9


class MPU6050:
    """Chest pitch from the accelerometer (I2C bus 1, address 0x68). Pitch is measured RELATIVE to the
    posture at start-up (stand upright and still for 2 s), which is what the floor-baseline model assumes."""

    def __init__(self, bus=1, addr=0x68, axis='x'):
        from smbus2 import SMBus
        self.bus, self.addr, self.axis = SMBus(bus), addr, axis
        self.bus.write_byte_data(addr, 0x6B, 0x00)          # wake up
        self.bus.write_byte_data(addr, 0x1A, 0x04)          # DLPF ~20 Hz: removes footstep vibration
        self.zero = 0.0
        self.zero = sum(self._raw() for _ in range(50)) / 50.0

    def _raw(self):
        d = self.bus.read_i2c_block_data(self.addr, 0x3B, 6)
        ax, ay, az = [(((d[i] << 8) | d[i + 1]) ^ 0x8000) - 0x8000 for i in (0, 2, 4)]
        a = {'x': ax, 'y': ay}[self.axis]
        b = ay if self.axis == 'x' else ax
        return math.degrees(math.atan2(-a, math.hypot(b, az)))

    def pitch_deg(self):
        return self._raw() - self.zero


class AudioOut:
    """Plays WAV files through PipeWire / PulseAudio (works with a paired Bluetooth bone-conduction headset)
    or ALSA. Playback can be interrupted so a safety message can cut into a long text read-out."""

    def __init__(self):
        self.cmd = next((c for c in ('pw-play', 'paplay', 'aplay') if shutil.which(c)), None)
        self.proc = None

    def play(self, wav):
        if not self.cmd:
            return
        args = [self.cmd, '-q', wav] if self.cmd == 'aplay' else [self.cmd, wav]
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def busy(self):
        return self.proc is not None and self.proc.poll() is None

    def stop(self):
        if self.busy():
            self.proc.terminate()


def try_make(name, factory, log):
    try:
        obj = factory()
        log('%-10s OK' % name)
        return obj
    except Exception as e:                                  # missing hardware or library: run without it
        log('%-10s NOT AVAILABLE (%s)' % (name, e))
        return None


def models_dir():
    here = os.path.dirname(os.path.abspath(__file__))
    for d in (os.environ.get('VISIONAID_MODELS'), os.path.join(here, '..', 'models'),
              os.path.join(here, '..', '..', '..', 'tools', 'models'), '/tmp/visionaid-tools/models'):
        if d and os.path.exists(os.path.join(d, 'yolov5n.onnx')):
            return os.path.abspath(d)
    return os.path.join(here, '..', 'models')
