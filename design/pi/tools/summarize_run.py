"""Turn a live-mode log folder into the Stage 3 measured numbers (tables for the deck).
    python tools/summarize_run.py logs/20261208_181500
Prints and saves summary.json: status-frame rate and checksum errors, detection / OCR / pothole times on the Pi 5,
speech synthesis time, and trigger -> audio latency per message type (object named, text read, safety).
"""
import json
import os
import statistics as stx
import sys


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100.0 * (len(xs) - 1))))] if xs else None


def stats(xs):
    return {'n': len(xs), 'mean': round(stx.mean(xs), 1), 'p50': round(pct(xs, 50), 1), 'p95': round(pct(xs, 95), 1),
            'max': round(max(xs), 1)} if xs else {'n': 0}


d = sys.argv[1]
ev = [json.loads(line) for line in open(os.path.join(d, 'events.jsonl'))]
frames = open(os.path.join(d, 'frames.csv')).read().strip().splitlines()[1:]
ts = [float(r.split(',')[0]) for r in frames]
stop = next((e for e in ev if e['type'] == 'stop'), {})
out = {
    'run': os.path.basename(os.path.abspath(d)),
    'status_frames': len(frames),
    'frame_rate_hz': round((len(ts) - 1) / (ts[-1] - ts[0]), 2) if len(ts) > 1 else None,
    'checksum_errors': stop.get('frames_bad'),
    'detect_ms': stats([e['ms'] for e in ev if e['type'] == 'detect']),
    'ocr_ms': stats([e['ms'] for e in ev if e['type'] == 'ocr']),
    'pothole_ms': stats([e['ms'] for e in ev if e['type'] == 'pothole']),
    'tts_synth_ms_uncached': stats([e['synth_ms'] for e in ev if e['type'] == 'speech' and not e['cached']]),
    'object_named_trigger_to_audio_ms': stats([e['trigger_to_audio_ms'] for e in ev if e['type'] == 'speech' and e['prio'] == 1
                                               and ',' in e['text']]),
    'text_read_trigger_to_audio_ms': stats([e['trigger_to_audio_ms'] for e in ev if e['type'] == 'speech' and e['prio'] == 2
                                            and e['text'] not in ('Reading.', 'पढ़ रहा हूँ।')]),
    'safety_trigger_to_audio_ms': stats([e['trigger_to_audio_ms'] for e in ev if e['type'] == 'speech' and e['prio'] == 0]),
    'speech_dropped_late': sum(1 for e in ev if e['type'] == 'speech_dropped'),
    'ai_errors': sum(1 for e in ev if e['type'] == 'ai_error'),
    'labels_seen': sorted({lab for e in ev if e['type'] == 'detect' for lab in (e.get('labels') or [])}),
}
json.dump(out, open(os.path.join(d, 'summary.json'), 'w'), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
