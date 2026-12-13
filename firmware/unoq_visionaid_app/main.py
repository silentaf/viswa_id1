# VisionAid on the UNO Q, Linux side: a thin relay between the safety island (MCU) and the AI computer.
#   MCU --"va_status" (hex frame, 20/s)--> this relay --raw 11-byte frames over TCP :5555--> AI computer
#   AI computer --"H\n" heartbeat / "C<hex>\n" command--> this relay --"va_hb" / "va_cmd"--> MCU
# The relay never decides anything about safety. If the AI computer, the Wi-Fi or this relay stops,
# the MCU stops getting heartbeats and sounds 'AI offline' while every vibration alert keeps working.
import socket
import threading
import time

from arduino.app_utils import App, Bridge

PORT = 5555
EXTRA_PORT = 5556          # add-on readings (fall count, HR, SpO2) as text lines, so the 11-byte frames stay unchanged
clients, lock = [], threading.Lock()
xclients, xlock = [], threading.Lock()
stats = {'frames': 0, 'hb': 0}


def on_status(hexframe):
    data = bytes.fromhex(hexframe)
    stats['frames'] += 1
    with lock:
        for c in list(clients):
            try:
                c.sendall(data)
            except OSError:
                clients.remove(c)


def on_extra(line):
    data = (line + '\n').encode()
    with xlock:
        for c in list(xclients):
            try:
                c.sendall(data)
            except OSError:
                xclients.remove(c)


def extra_server():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('0.0.0.0', EXTRA_PORT))
    s.listen(2)
    while True:
        conn, addr = s.accept()
        with xlock:
            xclients.append(conn)


def serve_client(conn, addr):
    print('AI computer connected from %s:%d' % addr, flush=True)
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    with lock:
        clients.append(conn)
    buf = b''
    try:
        while True:
            chunk = conn.recv(256)
            if not chunk:
                break
            buf += chunk
            while b'\n' in buf:
                line, buf = buf.split(b'\n', 1)
                if line == b'H':
                    stats['hb'] += 1
                    Bridge.notify('va_hb')
                elif line[:1] == b'C' and len(line) > 1:
                    Bridge.notify('va_cmd', line[1:].decode('ascii'))
    except OSError:
        pass
    with lock:
        if conn in clients:
            clients.remove(conn)
    conn.close()
    print('AI computer disconnected', flush=True)


def server():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('0.0.0.0', PORT))
    s.listen(2)
    print('VisionAid relay listening on TCP %d' % PORT, flush=True)
    while True:
        conn, addr = s.accept()
        threading.Thread(target=serve_client, args=(conn, addr), daemon=True).start()


def report():
    while True:
        time.sleep(5)
        print('relay: %d status frames, %d heartbeats in the last 5 s, %d client(s)'
              % (stats['frames'], stats['hb'], len(clients)), flush=True)
        stats['frames'] = stats['hb'] = 0


Bridge.provide('va_status', on_status)
Bridge.provide('va_extra', on_extra)
threading.Thread(target=extra_server, daemon=True).start()
threading.Thread(target=server, daemon=True).start()
threading.Thread(target=report, daemon=True).start()
App.run(user_loop=lambda: time.sleep(1))
