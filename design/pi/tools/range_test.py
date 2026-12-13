"""Measured range accuracy of the FPGA ultrasonic channels (Stage 3 test T1).

Set up a flat target (a large book / box / wall) square to the sensor at known distances measured with a
tape from the sensor's front face. For each distance the script records 3 s of status frames (~30 readings
per channel) and saves the raw data, then makes a table and a plot.
    python tools/range_test.py --channel left --distances 300 500 1000 1500 2000 2500 3000
Output: results/range_<channel>_<time>.csv, .json (mean / sd / error per distance) and .png
"""
import argparse
import json
import os
import statistics as stx
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from visionaid_pi.protocol import StatusParser   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--port', default='/dev/ttyAMA0', help='UART device, or tcp:<host>[:port] for the UNO Q build')
ap.add_argument('--outdir', default=os.path.join(HERE, '..', 'results'))
ap.add_argument('--channel', default='left', choices=['left', 'right', 'head'])
ap.add_argument('--distances', type=int, nargs='+', default=[300, 500, 1000, 1500, 2000, 2500, 3000])
ap.add_argument('--seconds', type=float, default=3.0)
a = ap.parse_args()

if a.port.startswith('tcp:'):                    # UNO Q build: status frames from the Wi-Fi relay
    from visionaid_pi.hw import TcpLink          # noqa: E402

    class _Tcp:
        def __init__(self, host, port):
            self.l = TcpLink(host, port); self.in_waiting = 0
        def read(self, n=1):
            return self.l.read()
        def reset_input_buffer(self):
            t = time.monotonic() + 0.3
            while time.monotonic() < t:
                self.l.read()
    h, _, pt = a.port[4:].partition(':')
    ser = _Tcp(h, int(pt or 5555))
else:
    import serial                                # noqa: E402
    ser = serial.Serial(a.port, 115200, timeout=0.05)
p = StatusParser()
key = {'left': 'left_mm', 'right': 'right_mm', 'head': 'head_mm'}[a.channel]
stamp = time.strftime('%Y%m%d_%H%M%S')
os.makedirs(a.outdir, exist_ok=True)
base = os.path.join(a.outdir, 'range_%s_%s' % (a.channel, stamp))
rows, summary = [], []
for true_mm in a.distances:
    input('\nPlace the target at %d mm from the %s sensor, then press Enter...' % (true_mm, a.channel))
    ser.reset_input_buffer()
    p.feed(b'')
    vals, last, t_end = [], None, time.monotonic() + a.seconds
    while time.monotonic() < t_end:
        for st in p.feed(ser.read(max(1, ser.in_waiting))):
            v = getattr(st, key)
            if v != last:                          # a new measurement (the frame repeats it until the next one)
                vals.append(v)
                rows.append((true_mm, v))
            last = v
    ok = [v for v in vals if v != 0xFFFF]
    if ok:
        m, sd = stx.mean(ok), (stx.stdev(ok) if len(ok) > 1 else 0.0)
        s = {'true_mm': true_mm, 'n': len(ok), 'no_echo': len(vals) - len(ok), 'mean_mm': round(m, 1),
             'sd_mm': round(sd, 1), 'error_mm': round(m - true_mm, 1), 'error_pct': round(100 * (m - true_mm) / true_mm, 2)}
    else:
        s = {'true_mm': true_mm, 'n': 0, 'no_echo': len(vals)}
    summary.append(s)
    print(s)
with open(base + '.csv', 'w') as f:
    f.write('true_mm,measured_mm\n' + ''.join('%d,%d\n' % r for r in rows))
json.dump({'channel': a.channel, 'port': a.port, 'when': stamp, 'results': summary}, open(base + '.json', 'w'), indent=1)
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    good = [s for s in summary if s.get('n')]
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.plot([0, max(a.distances)], [0, max(a.distances)], color='#999', lw=1, label='ideal')
    ax.errorbar([s['true_mm'] for s in good], [s['mean_mm'] for s in good], yerr=[s['sd_mm'] for s in good],
                fmt='o', color='#1f5fa8', capsize=3, label='measured (mean ± sd)')
    ax.set_xlabel('true distance (mm, tape)')
    ax.set_ylabel('FPGA distance (mm)')
    ax.set_title('Ultrasonic range, %s channel (measured)' % a.channel)
    ax.legend()
    fig.tight_layout()
    fig.savefig(base + '.png', dpi=150)
except ImportError:
    pass
print('\nsaved', base + '.{csv,json,png}')
