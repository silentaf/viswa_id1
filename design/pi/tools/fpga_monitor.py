"""Bring-up step 1: watch the FPGA status stream live. Proves the UART link, the sensors and the fault flags.
    python tools/fpga_monitor.py [/dev/ttyAMA0]
Shows each sensor's distance, the LiDAR, the flags, frames/s (expect 50) and the bad-checksum count (expect 0).
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import serial                                                    # noqa: E402
from visionaid_pi.protocol import StatusParser                   # noqa: E402

port = sys.argv[1] if len(sys.argv) > 1 else '/dev/ttyAMA0'
ser = serial.Serial(port, 115200, timeout=0.05)
p = StatusParser()
t0, n0, last = time.monotonic(), 0, None
fmt = lambda mm: '  ---  ' if mm == 0xFFFF else '%5d mm' % mm
while True:
    for st in p.feed(ser.read(max(1, ser.in_waiting))):
        last = st
    now = time.monotonic()
    if now - t0 >= 0.25:
        fps = (p.good - n0) / (now - t0)
        t0, n0 = now, p.good
        if last is None:
            line = 'no frames yet (check JB1/JB2/GND, bitstream loaded, LD5 blinking?)'
        else:
            fl = [n for b, n in ((0, 'FAULT-L'), (1, 'FAULT-R'), (2, 'FAULT-H'), (3, 'LIDAR-STALE'), (4, 'DROP'),
                                 (5, 'READ'), (6, 'MODE'), (7, 'QUIET')) if last.flags >> b & 1]
            line = 'L %s  R %s  H %s  floor %4d cm  %-30s %4.1f fr/s  good %d bad %d' % (
                fmt(last.left_mm), fmt(last.right_mm), fmt(last.head_mm), last.lidar_cm, ' '.join(fl), fps,
                p.good, p.bad)
        print('\r' + line + ' ' * 5, end='', flush=True)
