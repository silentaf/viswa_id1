"""Turn a UNO Q bench-monitor log (firmware BENCH=1, one status line per second) into a result file for the deck.
    python tools/board_log_result.py ir   results_pi5/board_monitor_X.log --trials 20 [--note "hand at 5 cm"]
    python tools/board_log_result.py fall results_pi5/board_monitor_X.log --trials 10 --nonfall 10 [--note ...]
ir   -> results_pi5/ir_test_<stamp>.json   : obstacle episodes seen by the board vs passes made, IR edge -> motor time
fall -> results_pi5/fall_test_<stamp>.json : falls the board confirmed vs drops made, false alarms in non-fall moves
--trials / --nonfall are what the team did (counted by a person); the board's own counts come from the log.
For 'fall', record the drops first and the non-fall moves after, in two logs, or pass --nonfall-log.
"""
import argparse
import json
import os
import re
import time

ap = argparse.ArgumentParser()
ap.add_argument('kind', choices=['ir', 'fall'])
ap.add_argument('log')
ap.add_argument('--trials', type=int, required=True, help='passes (ir) or drops (fall) the team made')
ap.add_argument('--nonfall', type=int, default=0, help='non-fall moves made (fall test): shake, sit, tilt, set down')
ap.add_argument('--nonfall-log', default=None, help='separate log recorded during the non-fall moves')
ap.add_argument('--note', default='')
a = ap.parse_args()

lines = [l.strip() for l in open(a.log, errors='replace') if l.startswith('t=')]
out = {'kind': a.kind, 'log': os.path.relpath(a.log, os.path.join(os.path.dirname(__file__), '..', 'results_pi5')),
       'when': time.strftime('%Y-%m-%d %H:%M'), 'status_lines': len(lines), 'note': a.note,
       'method': ''}

if a.kind == 'ir':
    # obstacle episodes: runs of seconds with L=IR-OBSTACLE (1 Hz lines can merge two quick passes: count is a floor)
    states = ['IR-OBSTACLE' in l for l in lines]
    episodes = sum(1 for i, s in enumerate(states) if s and (i == 0 or not states[i - 1]))
    lat = [(int(m.group(1)), int(m.group(2)), int(m.group(3))) for m in
           (re.search(r'IRedge->motor_us max=(\d+) mean=(\d+) n=(\d+)', l) for l in lines) if m]
    ons = [(int(m.group(1)), int(m.group(2))) for m in (re.search(r'IRonsets L=(\d+) R=(\d+)', l) for l in lines) if m]
    if ons:                                      # firmware pass counters (200 ms debounce): exact, not 1 Hz sampled
        episodes = (ons[-1][0] - ons[0][0]) + (ons[-1][1] - ons[0][1])
        out['passes_by_side'] = {'left': ons[-1][0] - ons[0][0], 'right': ons[-1][1] - ons[0][1]}
    isr = [(int(m.group(1)), int(m.group(2))) for m in (re.search(r'IRedge->output_isr_us max=(\d+) n=(\d+)', l) for l in lines) if m]
    if isr:
        out['edge_to_output_isr_us'] = {'max': isr[-1][0], 'n_edges_since_boot': isr[-1][1]}
    out.update({'passes_made': a.trials, 'episodes_logged': episodes,
                'edge_to_motor_us': {'max': max(x[0] for x in lat), 'n': sum(x[2] for x in lat),
                                     'mean': round(sum(x[1] * x[2] for x in lat) / sum(x[2] for x in lat), 1)} if lat else None,
                'method': 'Hand passed in front of the IR module; the board timestamps the IR output edge in an interrupt and '
                          'the motor output write (board micros()). Passes: the firmware\'s own debounced counters when present, '
                          'else 1 Hz status lines. edge_to_output_isr_us: alert output switched inside the IR interrupt.'})
else:
    def falls_in(path):
        f = [int(m.group(1)) for m in (re.search(r'falls=(\d+)', l) for l in open(path, errors='replace')) if m]
        return (max(f) - min(f)) if f else 0
    detected = falls_in(a.log)
    false_alarms = falls_in(a.nonfall_log) if a.nonfall_log else None
    out.update({'drops_made': a.trials, 'falls_detected': detected,
                'nonfall_moves': a.nonfall or None, 'false_alarms': false_alarms,
                'method': 'MPU6050 module dropped onto a pillow and left still; fall = free fall (< 0.6 g, >= 80 ms), '
                          'impact (> 1.6 g within 0.5 s), then lying still for 1.5 s, decided on the UNO Q MCU. '
                          'Counts read from the board\'s own fall counter.'})

dst = os.path.join(os.path.dirname(os.path.abspath(a.log)), '%s_test_%s.json' % (a.kind, time.strftime('%Y%m%d_%H%M%S')))
json.dump(out, open(dst, 'w'), indent=1)
print(json.dumps(out, indent=1))
print('wrote', dst)
