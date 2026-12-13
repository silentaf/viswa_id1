"""Measured alert latency on the real hardware (Stage 3 tests T2 and T3), using Pi 5 GPIO edge timestamps.

Wire the PYNQ-Z2 test points (Pmod JA) to free Pi GPIOs (3.3 V both sides, common GND):
    JA1 echo L  -> Pi GPIO22 (pin 15)      JA2 motor L -> Pi GPIO23 (pin 16)      JA4 buzzer -> Pi GPIO24 (pin 18)

T2  echo -> motor:   python tools/latency_probe.py echo --events 30
    Point the LEFT sensor at open space (nothing within 3 m), then quickly put a hand at < 0.9 m; take it away;
    repeat. Each time the zone
    escalates, the FPGA turns the motor on at the echo's falling edge. The script pairs each motor rising edge with
    the echo falling edge just before it and reports the delay.
    Resolution: kernel edge timestamps on the Pi 5 (RP1) are good to a few microseconds, so the true ~0.2 us FPGA
    delay will show as 'below the Pi's resolution'; the measured bound is what we report. A logic analyser on the
    same pins gives the exact figure.
T3  watchdog:        python tools/latency_probe.py watchdog --trials 5
    The script toggles the heartbeat (GPIO17) itself, stops it, and times until the buzzer's 'AI offline' chirp.
    Stop visionaid live first (it owns GPIO17). Design value 750 ms.
Output: results/latency_<test>_<time>.json
"""
import argparse
import json
import os
import statistics as stx
import time

import gpiod
from gpiod.line import Direction, Edge, Value

HERE = os.path.dirname(os.path.abspath(__file__))


def rp1_chip():
    for name in sorted(os.listdir('/dev')):
        if name.startswith('gpiochip'):
            try:
                with gpiod.Chip('/dev/' + name) as c:
                    if 'rp1' in c.get_info().label.lower():
                        return '/dev/' + name
            except OSError:
                pass
    return '/dev/gpiochip0'


def save(test, data):
    os.makedirs(os.path.join(HERE, '..', 'results'), exist_ok=True)
    path = os.path.join(HERE, '..', 'results', 'latency_%s_%s.json' % (test, time.strftime('%Y%m%d_%H%M%S')))
    json.dump(data, open(path, 'w'), indent=1)
    print('saved', path)


def echo_test(chip, n_events, echo_pin=22, motor_pin=23):
    s = gpiod.LineSettings(direction=Direction.INPUT, edge_detection=Edge.BOTH)
    lats, last_echo_fall = [], None
    with gpiod.request_lines(chip, consumer='va-latency', config={(echo_pin, motor_pin): s}) as req:
        print('waiting for %d motor turn-on events (wave a hand in front of the LEFT sensor)...' % n_events)
        while len(lats) < n_events:
            if not req.wait_edge_events(10):
                print('  ...no edges in 10 s')
                continue
            for ev in req.read_edge_events():
                if ev.line_offset == echo_pin and ev.event_type == ev.Type.FALLING_EDGE:
                    last_echo_fall = ev.timestamp_ns
                elif ev.line_offset == motor_pin and ev.event_type == ev.Type.RISING_EDGE and last_echo_fall:
                    dt_us = (ev.timestamp_ns - last_echo_fall) / 1e3
                    if dt_us < 200:          # paired with this echo; start each event from a CLEAR zone (nothing within 3 m)
                        lats.append(dt_us)
                        print('  event %2d: echo fall -> motor on  %.1f us' % (len(lats), dt_us))
                    last_echo_fall = None
    res = {'test': 'echo_to_motor', 'n': len(lats), 'mean_us': round(stx.mean(lats), 2),
           'max_us': round(max(lats), 2), 'min_us': round(min(lats), 2), 'all_us': [round(x, 2) for x in lats],
           'method': 'Pi 5 RP1 GPIO kernel edge timestamps; includes Pi timestamp jitter', 'target': '<= 1000 us'}
    print(res)
    save('echo', res)


def watchdog_test(chip, trials, hb_pin=17, buzz_pin=24):
    out = gpiod.LineSettings(direction=Direction.OUTPUT, output_value=Value.INACTIVE)
    inp = gpiod.LineSettings(direction=Direction.INPUT, edge_detection=Edge.RISING)
    res = []
    with gpiod.request_lines(chip, consumer='va-wd', config={hb_pin: out, buzz_pin: inp}) as req:
        for k in range(trials):
            v = Value.INACTIVE
            t_end = time.monotonic() + 3.0                  # 3 s of healthy heartbeat (100 ms edges)
            while time.monotonic() < t_end:
                v = Value.ACTIVE if v == Value.INACTIVE else Value.INACTIVE
                req.set_value(hb_pin, v)
                time.sleep(0.1)
            req.read_edge_events() if req.wait_edge_events(0) else None    # flush
            t_stop = time.monotonic_ns()                   # last edge was just sent; now stop
            if req.wait_edge_events(3.0):
                ev = req.read_edge_events()[0]
                dt = (ev.timestamp_ns - t_stop) / 1e6 + 100.0   # + the 100 ms since the last heartbeat edge
                res.append(dt)
                print('  trial %d: heartbeat stopped -> AI-offline chirp after %.0f ms' % (k + 1, dt))
            else:
                print('  trial %d: no chirp within 3 s!' % (k + 1))
            time.sleep(1.0)
    data = {'test': 'watchdog', 'n': len(res), 'ms': [round(x, 1) for x in res],
            'mean_ms': round(stx.mean(res), 1) if res else None, 'design_ms': 750, 'target': '<= 1000 ms'}
    print(data)
    save('watchdog', data)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('test', choices=['echo', 'watchdog'])
    ap.add_argument('--events', type=int, default=30)
    ap.add_argument('--trials', type=int, default=5)
    a = ap.parse_args()
    chip = rp1_chip()
    print('GPIO chip', chip)
    echo_test(chip, a.events) if a.test == 'echo' else watchdog_test(chip, a.trials)
