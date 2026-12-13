"""Stage 3 result figures, drawn only from our logged data (design/pi/results_pi5).

Run from the ppt folder:  ../tools/pi-env/bin/python make_stage3_figures.py
Writes PNGs to ppt/figs_stage3/.
"""
import csv
import glob
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, '..', 'design', 'pi', 'results_pi5')
OUT = os.path.join(HERE, 'figs_stage3')
os.makedirs(OUT, exist_ok=True)

INK, BODY, MUTED, GRID = '#0F172A', '#334155', '#94A3B8', '#E2E8F0'
BLUE, ORANGE, GREEN, RED = '#0369A1', '#D97706', '#15803D', '#B91C1C'
fam = 'Carlito' if any('Carlito' in f.name for f in font_manager.fontManager.ttflist) else 'DejaVu Sans'
plt.rcParams.update({'font.family': fam, 'font.size': 12, 'axes.edgecolor': MUTED, 'axes.labelcolor': BODY,
                     'xtick.color': BODY, 'ytick.color': BODY, 'axes.spines.top': False, 'axes.spines.right': False,
                     'figure.dpi': 200})


def runs():
    for d in sorted(glob.glob(os.path.join(RES, 'unoq_live', '*', 'events.jsonl'))):
        ev = [json.loads(l) for l in open(d) if l.strip()]
        cfg = next((e for e in ev if e.get('type') == 'config'), {})
        if str(cfg.get('serial', '')).startswith('tcp:') and cfg.get('camera') not in (None, 'none'):
            yield os.path.basename(os.path.dirname(d)), cfg, ev


def pct(v, p):
    v = sorted(v); k = (len(v) - 1) * p / 100; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('wrote', name)


# 1. speech latency: object names and READ, every logged event (same selection as collect_results.py, v2 runs)
obj, rd = [], []
for _, cfg, ev in runs():
    if not cfg.get('speech_read_priority'):
        continue
    sp = [e for e in ev if e.get('type') == 'speech']
    obj += [e['trigger_to_audio_ms'] / 1000 for e in sp if e['prio'] == 1 and ',' in e['text']]
    rd += [e['trigger_to_audio_ms'] / 1000 for e in sp if e['prio'] == 2 and e['text'] not in ('Reading.', 'पढ़ रहा हूँ।')]
fig, ax = plt.subplots(figsize=(6.4, 3.0))
import random
random.seed(1)
for y, vals, target, col, lab in ((1, obj, 1.0, ORANGE, 'Obstacle → object name'), (0, rd, 3.0, BLUE, 'READ → text spoken')):
    ax.scatter(vals, [y + random.uniform(-0.17, 0.17) for _ in vals], s=11, color=col, alpha=0.55, linewidths=0)
    p50, p95 = pct(vals, 50), pct(vals, 95)
    ax.plot([target, target], [y - 0.3, y + 0.3], color=INK, lw=1.6)
    ax.text(target, y + 0.33, f'target {target:g} s', ha='center', va='bottom', fontsize=10, color=INK)
    ax.plot([p95, p95], [y - 0.25, y + 0.25], color=col, lw=2.2, ls=(0, (2, 1.5)))
    ax.text(p95 + 0.06, y - 0.36, f'p95 {p95:.2f} s', fontsize=10, color=col, fontweight='bold', va='center')
    ax.text(-0.05, y, f'{lab}\n(n = {len(vals)})', ha='right', va='center', fontsize=11, color=BODY,
            transform=ax.get_yaxis_transform())
ax.set_yticks([]); ax.spines['left'].set_visible(False)
ax.set_ylim(-0.6, 1.6); ax.set_xlim(0, max(max(obj), max(rd)) * 1.05)
ax.set_xlabel('time from trigger to audio starting (s)')
ax.grid(axis='x', color=GRID, lw=0.8); ax.set_axisbelow(True)
save(fig, 'fig_latency.png')
print('obj n', len(obj), 'p95', round(pct(obj, 95), 3), 'read n', len(rd), 'p95', round(pct(rd, 95), 3))

# 2. IR test: 20 Hz detections per side during the 10-pass test (run 20261214_022412)
rows = list(csv.DictReader(open(os.path.join(RES, 'unoq_live', '20261214_022412', 'frames.csv'))))
t = [float(r['t_s']) for r in rows]
L = [int(r['left_mm']) < 65535 for r in rows]
R = [int(r['right_mm']) < 65535 for r in rows]
fig, ax = plt.subplots(figsize=(7.6, 1.75))
for y, on, col, lab in ((1, L, BLUE, 'LEFT IR'), (0, R, ORANGE, 'RIGHT IR')):
    start = None; n = 0
    for ti, o in zip(t, on):
        if not (18 <= ti <= 64):
            continue
        if o and start is None:
            start = ti
        if not o and start is not None:
            ax.broken_barh([(start, max(ti - start, 0.08))], (y - 0.3, 0.6), color=col); n += 1; start = None
    ax.text(17.2, y, f'{lab}  ', ha='right', va='center', fontsize=11, color=BODY)
    late = sum(1 for k in range(1, len(t)) if on[k] and not on[k - 1] and 64 < t[k] <= 440)
    ax.text(64.5, y, f'  {n}' + (f' + {late}' if late else ''), ha='left', va='center', fontsize=12, color=col, fontweight='bold')
ax.axvspan(18, 42, color='#F1F5F9', zorder=0); ax.axvspan(42, 64, color='#FFF7ED', zorder=0)
ax.text(30, 1.55, '7 passes at the left sensor', ha='center', fontsize=10, color=BODY)
ax.text(53, 1.55, 'right sensor (7th pass came later, at 436 s)', ha='center', fontsize=10, color=BODY)
ax.set_xlim(17.5, 64); ax.set_ylim(-0.55, 1.85); ax.set_yticks([]); ax.spines['left'].set_visible(False)
ax.set_xlabel('time (s) · AI-side log, 20 status frames / s · count = detections')
save(fig, 'fig_ir.png')

# 3. fall test timeline: every alarm, its button cancel, and the unanswered fall that became SOS
ev = [json.loads(l) for l in open(os.path.join(RES, 'unoq_live', '20261214_022412', 'events.jsonl')) if l.strip()]
falls = [e['t'] for e in ev if e.get('type') == 'fall']
canc = [e for e in ev if e.get('type') == 'fall_cancelled']
sos = [e['t'] for e in ev if e.get('type') == 'sos']
fig, ax = plt.subplots(figsize=(7.4, 2.25))
t0 = falls[0] - 8
for i, f in enumerate(falls):
    c = next((e for e in canc if e['t'] > f), None)
    if sos and abs(sos[0] - f) < 30:
        ax.broken_barh([(f - t0, sos[0] - f)], (0.72, 0.28), color='#FCA5A5')
        ax.broken_barh([(sos[0] - t0, c['t'] - sos[0])], (0.72, 0.28), color=RED)
        ax.annotate('no answer → SOS at +20 s', (sos[0] - t0, 1.02), (sos[0] - t0 - 52, 1.42), fontsize=10, color=RED,
                    arrowprops=dict(arrowstyle='-', color=RED, lw=0.8))
    elif c:
        ax.broken_barh([(f - t0, c['t'] - f)], (0.72, 0.28), color=ORANGE)
    ax.plot([f - t0], [0.4], marker='v', color=INK, ms=6)
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
ax.legend(handles=[Line2D([], [], marker='v', ls='', color=INK, label=f'fall detected on the MCU ({len(falls)})'),
                   Patch(color=ORANGE, label='"are you okay?" until a button press'), Patch(color=RED, label='SOS')],
          loc='lower left', ncol=3, frameon=False, fontsize=9.5, handlelength=1.2, columnspacing=1.2, bbox_to_anchor=(0, -0.04))
ax.set_ylim(0, 1.7); ax.set_yticks([]); ax.spines['left'].set_visible(False)
ax.set_xlim(0, (max(e['t'] for e in canc) - t0) + 6)
ax.set_xlabel('time (s) · 14 Dec bench test · 11 drops made, 9 detected')
save(fig, 'fig_falls.png')

# 4. watchdog: AI heartbeat stopped 5 times, board timer to "AI offline"
wd = json.load(open(os.path.join(HERE, 'stage3_results.json')))['watchdog']['ms']
fig, ax = plt.subplots(figsize=(3.2, 2.3))
ax.bar(range(1, len(wd) + 1), wd, color=BLUE, width=0.6)
ax.axhline(1000, color=INK, lw=1.4); ax.text(0.55, 1025, 'target ≤ 1,000 ms', va='bottom', fontsize=9.5, color=INK)
for i, v in enumerate(wd, 1):
    ax.text(i, v + 25, f'{v}', ha='center', fontsize=9.5, color=BODY)
ax.set_ylim(0, 1200); ax.set_xticks(range(1, len(wd) + 1)); ax.set_xlabel('trial'); ax.set_ylabel('ms to "AI offline"')
ax.grid(axis='y', color=GRID, lw=0.8); ax.set_axisbelow(True)
save(fig, 'fig_watchdog.png')
