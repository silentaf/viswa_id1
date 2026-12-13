"""Laptop stand-in for the UNO Q relay (firmware/unoq_visionaid_app), to test the AI app's TCP link with no board.
Sends the FPGA-simulation status frames at the UNO Q bridge rate (20/s) and runs the same watchdog rule as the
MCU (750 ms without a heartbeat edge = 'AI offline'), printing every change.
    python tools/fake_unoq_relay.py [--port 5555] [--seconds 30]
"""
import argparse
import os
import socket
import threading
import time

ap = argparse.ArgumentParser()
ap.add_argument('--port', type=int, default=5555)
ap.add_argument('--seconds', type=float, default=30)
ap.add_argument('--hex', default=os.path.join(os.path.dirname(__file__), '..', '..', 'fpga', 'sim', 'fpga_to_pi_bytes.hex'))
a = ap.parse_args()
data = bytes(int(x, 16) for x in open(a.hex).read().split())
frames = [data[i:i + 11] for i in range(0, len(data) - 10, 11)]

srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(('127.0.0.1', a.port)); srv.listen(1); srv.settimeout(a.seconds)
print('fake relay on 127.0.0.1:%d, %d frames to loop' % (a.port, len(frames)), flush=True)
conn, _ = srv.accept()
state = {'last_hb': None, 'hb': 0, 'cmd': 0, 'offline': True, 'events': []}
t0 = time.monotonic()


def rx():
    buf = b''
    while True:
        try:
            c = conn.recv(256)
        except OSError:
            return
        if not c:
            return
        buf += c
        while b'\n' in buf:
            line, buf = buf.split(b'\n', 1)
            if line == b'H':
                state['hb'] += 1; state['last_hb'] = time.monotonic()
            elif line[:1] == b'C':
                state['cmd'] += 1


threading.Thread(target=rx, daemon=True).start()
i = 0
while time.monotonic() - t0 < a.seconds:
    try:
        conn.sendall(frames[i % len(frames)])
    except OSError:
        pass
    i += 1
    now = time.monotonic()
    off = state['last_hb'] is None or now - state['last_hb'] > 0.75
    if off != state['offline']:
        state['offline'] = off
        msg = 't=%.2fs  %s' % (now - t0, 'AI OFFLINE (chirp)' if off else 'AI ok (heartbeat present)')
        state['events'].append(msg); print(msg, flush=True)
    time.sleep(0.05)
print('summary: sent %d frames, got %d heartbeats, %d commands' % (i, state['hb'], state['cmd']), flush=True)
