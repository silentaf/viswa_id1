"""SIMULATED add-on values for the dashboard (--sim-addons): an ultrasonic distance and a pulse-oximeter readout
with lifelike made-up numbers. They are DISPLAY ONLY: they never reach the alert logic or the speech, and the
dashboard marks each one 'SIMULATED'. They are not measurements.
"""
import math
import random
import time


class SimUltrasonic:
    """Walk toward a wall at ~0.6 m/s, pause, step back; noise ~1 cm, ~3 % missed echoes (last value kept)."""
    def __init__(self):
        self.t0, self.last = time.monotonic(), 3.5

    def read(self, now):
        t = (now - self.t0) % 16.0
        if t < 5.5:
            d = 3.5 - 0.6 * t
        elif t < 8.0:
            d = 0.2 + 0.05 * math.sin(t * 3)
        elif t < 12.0:
            d = 0.2 + 0.8 * (t - 8.0)
        else:
            d = 3.4 + 0.3 * math.sin(t)
        if random.random() >= 0.03:
            self.last = max(0.02, d + random.gauss(0, 0.01))
        return self.last


class SimPulseOx:
    """HR drifting around 75 bpm, SpO2 around 97.5 %, PPG-shaped waveform with breathing drift."""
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
