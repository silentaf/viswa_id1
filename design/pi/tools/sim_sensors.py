"""SIMULATED ultrasonic + pulse-oximeter display (no hardware is read).

Shows how the ultrasonic distance alerts and the oximeter readout are meant to look, with lifelike made-up values:
  - ultrasonic: a walk toward a wall and back (0.25-3.5 m), with sensor-like noise and occasional missed echoes,
    mapped to the same alert zones as the firmware (< 3 m slow pulse, < 2 m fast, < 1 m continuous);
  - oximeter: heart rate drifting around 72-78 bpm, SpO2 96-99 %, and a pulse (PPG) waveform.
Every frame carries a 'SIMULATED' label: these numbers are NOT measurements and must not be presented as such.

  tools/pi-env/bin/python design/pi/tools/sim_sensors.py [--record out.mp4]      q / Esc to quit
"""
import argparse
import collections
import math
import random
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FONT = '/usr/share/fonts/truetype/noto/NotoSans-%s.ttf'
BG, CARD, EDGE, SUNK = (26, 19, 15), (44, 33, 26), (66, 52, 42), (34, 25, 20)
WHITE, MUTED, DIM = (245, 241, 236), (170, 158, 146), (110, 98, 88)
GREEN, RED, AMBER, BLUE, DARK = (94, 197, 34), (68, 68, 239), (11, 158, 245), (248, 189, 56), (20, 20, 20)
ZONES = [(GREEN, 'CLEAR', 'no alert'), (BLUE, '< 3 m', 'slow pulse 2 Hz'), (AMBER, '< 2 m', 'fast pulse 5 Hz'),
         (RED, '< 1 m', 'continuous')]
_fonts = {}


def font(size, w='Regular'):
    if (size, w) not in _fonts:
        _fonts[size, w] = ImageFont.truetype(FONT % w, size)
    return _fonts[size, w]


def card(img, x1, y1, x2, y2, color=CARD):
    cv2.rectangle(img, (x1, y1), (x2, y2), color, -1)
    cv2.rectangle(img, (x1, y1), (x2, y2), EDGE, 1)


class Ultrasonic:
    """Walk toward a wall at ~0.6 m/s, pause, step back; noise ~1 cm, ~3 % missed echoes."""
    def __init__(self):
        self.t0 = time.monotonic()

    def read(self, now):
        t = (now - self.t0) % 16.0
        if t < 5.5:
            d = 3.5 - 0.6 * t                      # walking in
        elif t < 8.0:
            d = 0.2 + 0.05 * math.sin(t * 3)       # standing close
        elif t < 12.0:
            d = 0.2 + 0.8 * (t - 8.0)              # stepping back
        else:
            d = 3.4 + 0.3 * math.sin(t)            # open space
        if random.random() < 0.03:
            return None                            # missed echo: the firmware keeps the last good value
        return max(0.02, d + random.gauss(0, 0.01))


class PulseOx:
    """PPG-like waveform (systolic peak + dicrotic notch) with breathing drift; HR / SpO2 wander slowly."""
    def __init__(self):
        self.phase, self.hr, self.spo2, self.t = 0.0, 74.0, 97.6, time.monotonic()

    def step(self, now):
        dt, self.t = now - self.t, now
        self.hr += random.gauss(0, 0.15) + (75 - self.hr) * 0.01
        self.spo2 += random.gauss(0, 0.03) + (97.5 - self.spo2) * 0.02
        self.phase = (self.phase + dt * self.hr / 60.0) % 1.0
        p = self.phase
        v = math.exp(-((p - 0.2) / 0.13) ** 2) + 0.4 * math.exp(-((p - 0.55) / 0.14) ** 2)
        return v + 0.06 * math.sin(now * 2 * math.pi * 0.25) + random.gauss(0, 0.01)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--record', default=None)
    ap.add_argument('--seconds', type=float, default=0, help='stop after N s (0 = until q)')
    a = ap.parse_args()
    us, ox = Ultrasonic(), PulseOx()
    wave, dist_hist = collections.deque(maxlen=150), collections.deque(maxlen=300)
    last_d = 3.5
    writer = cv2.VideoWriter(a.record, cv2.VideoWriter_fourcc(*'mp4v'), 30, (W, H)) if a.record else None
    cv2.namedWindow('VisionAid SIMULATION', cv2.WINDOW_NORMAL)
    cv2.resizeWindow('VisionAid SIMULATION', W, H)
    t_start = time.monotonic()
    while not a.seconds or time.monotonic() - t_start < a.seconds:
        now = time.monotonic()
        d = us.read(now)
        last_d = d if d is not None else last_d
        dist_hist.append(last_d)
        wave.append(ox.step(now))
        z = 3 if last_d < 1 else 2 if last_d < 2 else 1 if last_d < 3 else 0
        img = np.full((H, W, 3), BG, np.uint8)
        T = []                                                 # (x, y, text, size, colour, weight, anchor)

        # banner
        cv2.rectangle(img, (0, 0), (W, 64), RED, -1)
        T.append((W // 2, 32, 'SIMULATED DATA  ·  not from hardware  ·  shows the planned ultrasonic + oximeter readout',
                  22, WHITE, 'Bold', 'mm'))

        # ultrasonic card
        card(img, 16, 80, 632, 704)
        T.append((32, 92, 'ULTRASONIC DISTANCE  ·  HC-SR04 (SIMULATED)', 13, MUTED, 'SemiBold', 'la'))
        col, zname, zdesc = ZONES[z]
        cv2.rectangle(img, (32, 124), (616, 300), col, -1)
        fg = DARK if col != RED else WHITE
        T.append((324, 200, '%.2f m' % last_d, 72, fg, 'Bold', 'mm'))
        T.append((324, 268, 'zone %s  ·  alert: %s' % (zname, zdesc), 20, fg, 'Medium', 'mm'))
        # distance graph
        gx, gy, gw, gh = 72, 330, 528, 300
        cv2.rectangle(img, (gx, gy), (gx + gw, gy + gh), SUNK, -1)
        ypx = lambda m: int(gy + gh - min(m, 4.0) / 4.0 * gh)
        for m, c in ((1, RED), (2, AMBER), (3, BLUE)):
            cv2.line(img, (gx, ypx(m)), (gx + gw, ypx(m)), c, 1)
            T.append((gx - 8, ypx(m), '%d m' % m, 12, c, 'Regular', 'rm'))
        pts = [(int(gx + i * gw / 300), ypx(v)) for i, v in enumerate(dist_hist)]
        if len(pts) > 1:
            cv2.polylines(img, [np.array(pts, np.int32)], False, WHITE, 2, cv2.LINE_AA)
        T.append((gx, gy + gh + 10, 'distance over the last 10 s', 12, DIM, 'Regular', 'la'))
        T.append((32, 672, 'Zones match the firmware: < 3 m slow pulse  ·  < 2 m fast pulse  ·  < 1 m continuous', 12, DIM, 'Regular', 'la'))

        # oximeter card
        card(img, 648, 80, W - 16, 704)
        T.append((664, 92, 'PULSE OXIMETER  ·  MAX30100 (SIMULATED)', 13, MUTED, 'SemiBold', 'la'))
        cv2.rectangle(img, (664, 124), (956, 300), SUNK, -1)
        cv2.rectangle(img, (972, 124), (W - 32, 300), SUNK, -1)
        beat = ox.phase < 0.12
        T.append((680, 136, 'HEART RATE', 13, MUTED, 'SemiBold', 'la'))
        T.append((810, 212, '%d' % round(ox.hr), 72, RED if beat else WHITE, 'Bold', 'mm'))
        T.append((810, 272, 'bpm', 18, MUTED, 'Medium', 'mm'))
        T.append((988, 136, 'SpO₂', 13, MUTED, 'SemiBold', 'la'))
        T.append((1120, 212, '%d %%' % round(ox.spo2), 72, WHITE, 'Bold', 'mm'))
        T.append((1120, 272, 'oxygen saturation', 18, MUTED, 'Medium', 'mm'))
        if beat:
            cv2.circle(img, (930, 150), 9, RED, -1, cv2.LINE_AA)
        # PPG waveform
        wx, wy, ww, wh = 664, 330, W - 32 - 664, 300
        cv2.rectangle(img, (wx, wy), (wx + ww, wy + wh), SUNK, -1)
        vals = np.array(wave)
        if len(vals) > 1:
            lo, hi = vals.min(), vals.max() + 1e-6
            pts = [(int(wx + i * ww / 150), int(wy + wh - 20 - (v - lo) / (hi - lo) * (wh - 40))) for i, v in enumerate(vals)]
            cv2.polylines(img, [np.array(pts, np.int32)], False, RED, 2, cv2.LINE_AA)
        T.append((wx, wy + wh + 10, 'pulse waveform (PPG), last 5 s', 12, DIM, 'Regular', 'la'))
        T.append((664, 672, 'Simulated values  ·  a real oximeter add-on would be uncalibrated, not a medical device', 12, DIM, 'Regular', 'la'))

        pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        dr = ImageDraw.Draw(pil)
        for x, y, s, size, c, w, anc in T:
            dr.text((x, y), s, font=font(size, w), fill=(c[2], c[1], c[0]), anchor=anc)
        img = cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)
        if writer is not None:
            writer.write(img)
        cv2.imshow('VisionAid SIMULATION', img)
        k = cv2.waitKey(max(1, int(1000 / 30 - (time.monotonic() - now) * 1000))) & 0xFF
        if k in (27, ord('q')):
            break
    if writer is not None:
        writer.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
