"""Live dashboard for demos and the Stage 3 video: the camera image with the AI's detections, the UNO Q's live
obstacle sensors, the fall detector and pulse add-ons, and every phrase as it is spoken.
It only DISPLAYS what the running system does and passes on the same two requests the board's buttons make
(READ text, change language) plus a voice mute; it never makes a safety decision. It can record itself to MP4
(--record), so no screen-capture tool is needed (the laptop runs Wayland).

Clickable buttons (and keys): READ TEXT (r), LANGUAGE (l), MUTE VOICE (m), quit (q / Esc).
"""
import collections
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = '/usr/share/fonts/truetype/noto/'
W, H = 1280, 720
WIN = 'VisionAid live'

# colours are BGR (OpenCV)
BG, CARD, EDGE, SUNK = (26, 19, 15), (44, 33, 26), (66, 52, 42), (34, 25, 20)
WHITE, MUTED, DIM = (245, 241, 236), (170, 158, 146), (110, 98, 88)
GREEN, RED, AMBER, BLUE = (94, 197, 34), (68, 68, 239), (11, 158, 245), (248, 189, 56)
DARK = (20, 20, 20)
ZONE = [(GREEN, 'clear', 'no alert'), (BLUE, '< 3 m', 'slow pulse 2 Hz'), (AMBER, '< 2 m', 'fast pulse 5 Hz'),
        (RED, '< 1 m', 'continuous')]

CAM = (16, 72, 816, 522)          # x1, y1, x2, y2
FALLC = (16, 534, 816, 704)
COL_X = 832


def zone_of(mm):
    if mm >= 0xFFFF or mm <= 0:
        return 0
    return 3 if mm < 1000 else 2 if mm < 2000 else 1 if mm < 3000 else 0


def rrect(img, x1, y1, x2, y2, color, r=10, fill=True, thick=1):
    """Rounded rectangle (filled or outline)."""
    r = max(0, min(r, (x2 - x1) // 2, (y2 - y1) // 2))
    if fill:
        cv2.rectangle(img, (x1 + r, y1), (x2 - r, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + r), (x2, y2 - r), color, -1)
        for cx, cy in ((x1 + r, y1 + r), (x2 - r, y1 + r), (x1 + r, y2 - r), (x2 - r, y2 - r)):
            cv2.circle(img, (cx, cy), r, color, -1, cv2.LINE_AA)
    else:
        for a, b in (((x1 + r, y1), (x2 - r, y1)), ((x1 + r, y2), (x2 - r, y2)),
                     ((x1, y1 + r), (x1, y2 - r)), ((x2, y1 + r), (x2, y2 - r))):
            cv2.line(img, a, b, color, thick, cv2.LINE_AA)
        for cx, cy, ang in ((x1 + r, y1 + r, 180), (x2 - r, y1 + r, 270), (x1 + r, y2 - r, 90), (x2 - r, y2 - r, 0)):
            cv2.ellipse(img, (cx, cy), (r, r), ang, 0, 90, color, thick, cv2.LINE_AA)


def is_hindi(s):
    return any('ऀ' <= c <= 'ॿ' for c in s)


class _Text:
    """Text is collected while the shapes are drawn with OpenCV, then drawn in one pass with PIL (Noto fonts,
    real Devanagari shaping)."""
    _fonts = {}

    def __init__(self):
        self.ops = []

    @classmethod
    def font(cls, size, weight, hindi):
        key = (size, weight, hindi)
        if key not in cls._fonts:
            name = {'r': 'Regular', 'm': 'Medium', 'b': 'SemiBold', 'B': 'Bold'}[weight]
            path = FONT_DIR + ('NotoSansDevanagari-%s.ttf' if hindi else 'NotoSans-%s.ttf') % name
            try:
                cls._fonts[key] = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
            except Exception:
                try:
                    cls._fonts[key] = ImageFont.truetype(path, size)
                except Exception:
                    cls._fonts[key] = ImageFont.load_default()
        return cls._fonts[key]

    def add(self, x, y, s, size=16, color=WHITE, weight='r', anchor='la'):
        self.ops.append((x, y, str(s), size, color, weight, anchor))

    def width(self, s, size=16, weight='r'):
        return self.font(size, weight, is_hindi(s)).getlength(s)

    def draw(self, img):
        if not self.ops:
            return img
        pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        dr = ImageDraw.Draw(pil)
        for x, y, s, size, c, w, anchor in self.ops:
            hi = is_hindi(s)
            f, rgb = self.font(size, w, hi), (c[2], c[1], c[0])
            try:
                dr.text((x, y), s, font=f, fill=rgb, anchor=anchor, **({'language': 'hi'} if hi else {}))
            except Exception:
                dr.text((x, y), s, font=f, fill=rgb, anchor=anchor)
        return cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)


def fit(ts, s, size, weight, maxw):
    """Shorten s with an ellipsis until it fits maxw pixels."""
    if ts.width(s, size, weight) <= maxw:
        return s
    while s and ts.width(s + '…', size, weight) > maxw:
        s = s[:-1]
    return s + '…'


def card(img, box, title=None, ts=None):
    x1, y1, x2, y2 = box
    rrect(img, x1, y1, x2, y2, CARD, 12)
    rrect(img, x1, y1, x2, y2, EDGE, 12, fill=False)
    if title and ts is not None:
        ts.add(x1 + 16, y1 + 10, title.upper(), 12, MUTED, 'b')


class Dashboard:
    def __init__(self, show=True, record=None, fps=15, build='UNO Q safety island + laptop AI', simulated=False,
                 ir_left=False, fitted=7, ir_right=False, sim_addons=False):
        self.show, self.fps, self.build, self.sim = show, fps, build, simulated
        self.fitted = fitted                # bit0 LEFT, bit1 RIGHT, bit2 HEAD: unfitted channels say so
        self.ir_left = ir_left or ir_right  # any IR on/off module fitted: show OBSTACLE / clear, never a distance
        self.ir_keys = {k for k, on in (('left_mm', ir_left), ('right_mm', ir_right)) if on}
        self.spoken = collections.deque(maxlen=4)
        self.xs, self.fall_t, self.g_hist = None, -99.0, None
        self.sos_prev, self.ok_t = 0, -99.0
        self.dets, self.dets_t, self.ocr, self.ocr_t = [], 0.0, None, 0.0
        self.last_seen, self.last_seen_t = None, 0.0
        self.t_last, self.t0 = 0.0, time.monotonic()
        self.lang, self.muted = 'en', False
        self.actions, self.pressed, self.buttons = [], {}, []
        self.sim_us = self.sim_ox = None                 # --sim-addons: made-up pulse values, marked SIMULATED
        self.ppg = collections.deque(maxlen=36)
        if sim_addons:
            from .sim_addons import SimPulseOx
            self.sim_ox = SimPulseOx()                  # (simulated ultrasonic removed: only the pulse row is simulated)
        self.writer = None
        if record:
            self.writer = cv2.VideoWriter(record, cv2.VideoWriter_fourcc(*'mp4v'), fps, (W, H))
        if show:
            cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(WIN, W, H)
            cv2.setMouseCallback(WIN, self._mouse)

    # ---- inputs from the live loop
    def said(self, text_, lang):
        self.spoken.appendleft((time.strftime('%H:%M:%S'), text_, lang))

    def extras(self, xs, g_hist=None):
        self.xs, self.g_hist = xs, g_hist

    def fall(self):
        self.fall_t = time.monotonic()

    def detections(self, dets):
        self.dets, self.dets_t = dets, time.monotonic()
        if dets:
            d = max(dets, key=lambda d: d['score'])
            self.last_seen, self.last_seen_t = '%s  ·  %s' % (d['label'], d['side']), self.dets_t

    def read_text(self, s):
        self.ocr, self.ocr_t = s, time.monotonic()

    def state(self, lang=None, muted=None):
        if lang is not None:
            self.lang = lang
        if muted is not None:
            self.muted = muted

    def pop_actions(self):
        a, self.actions = self.actions, []
        return a

    # ---- clicks / keys
    def _press(self, act):
        self.actions.append(act)
        self.pressed[act] = time.monotonic()

    def _mouse(self, ev, x, y, flags, param):
        if ev != cv2.EVENT_LBUTTONUP:
            return
        for (x1, y1, x2, y2), act in self.buttons:
            if x1 <= x <= x2 and y1 <= y <= y2:
                self._press(act)

    # ---- drawing
    def _header(self, img, ts, now, link_ok, ai_busy):
        ts.add(24, 12, 'VisionAid', 26, WHITE, 'B')
        ts.add(170, 18, self.build, 14, MUTED, 'm')
        if self.sim:
            ts.add(170, 40, 'TEST ONLY: sensor data replayed from simulation, not for the submission video', 12, RED, 'b')
        else:
            ts.add(170, 40, 'Live capture of the running prototype  ·  values tagged SIMULATED are made up' if self.sim_ox
                   else 'Live capture of the running prototype, not simulated', 12, AMBER if self.sim_ox else DIM)
        chips = [('BOARD LINK', GREEN if link_ok else RED, 'OK' if link_ok else 'NO DATA'),
                 ('AI', AMBER if ai_busy else GREEN, 'working' if ai_busy else 'ready'),
                 ('VOICE', RED if self.muted else GREEN, ('muted' if self.muted else ('हिंदी' if self.lang == 'hi' else 'English')))]
        if self.writer is not None:
            el = int(now - self.t0)
            chips.append(('REC', RED, '%02d:%02d' % (el // 60, el % 60)))
        x = W - 16
        for label, col, val in reversed(chips):
            wl, wv = ts.width(label, 11, 'b'), ts.width(val, 13, 'm')
            x1 = int(x - (wl + wv + 46))
            rrect(img, x1, 16, x, 50, SUNK, 17)
            rrect(img, x1, 16, x, 50, EDGE, 17, fill=False)
            on = not (label == 'REC' and int(now * 2) % 2)
            cv2.circle(img, (x1 + 17, 33), 5, col if on else DIM, -1, cv2.LINE_AA)
            ts.add(x1 + 29, 33, label, 11, MUTED, 'b', 'lm')
            ts.add(x1 + 35 + wl, 33, val, 13, WHITE, 'm', 'lm')
            x = x1 - 8

    def _camera(self, img, ts, frame, now):
        x1, y1, x2, y2 = CAM
        card(img, CAM)
        cw, chh = x2 - x1 - 16, y2 - y1 - 16
        if frame is None:
            ts.add((x1 + x2) // 2, (y1 + y2) // 2, 'no camera', 22, DIM, 'm', 'mm')
        else:
            fh, fw = frame.shape[:2]
            s = min(cw / fw, chh / fh)
            w, h = int(fw * s), int(fh * s)
            ox, oy = x1 + 8 + (cw - w) // 2, y1 + 8 + (chh - h) // 2
            cam = cv2.resize(frame, (w, h))
            for k in (1, 2):                                 # left / ahead / right thirds used for 'side'
                cv2.line(cam, (w * k // 3, 0), (w * k // 3, h), (150, 150, 150), 1, cv2.LINE_AA)
            img[oy:oy + h, ox:ox + w] = cam
            for i, lab in enumerate(('LEFT', 'AHEAD', 'RIGHT')):
                cx = ox + w * (2 * i + 1) // 6
                rrect(img, cx - 34, oy + h - 30, cx + 34, oy + h - 8, (0, 0, 0), 11)
                ts.add(cx, oy + h - 19, lab, 11, (225, 225, 225), 'b', 'mm')
            if now - self.dets_t < 1.5:                      # boxes kept 1.5 s after each AI run
                for d in self.dets:
                    bx1, by1, bx2, by2 = [int(v * s) for v in d['box']]
                    bx1, bx2, by1, by2 = bx1 + ox, bx2 + ox, by1 + oy, by2 + oy
                    cv2.rectangle(img, (bx1, by1), (bx2, by2), AMBER, 3, cv2.LINE_AA)
                    lab = '%s  %d%%  ·  %s' % (d['label'], round(100 * d['score']), d['side'])
                    lw = int(ts.width(lab, 15, 'b')) + 18
                    ly = max(oy + 4, by1 - 30)
                    rrect(img, bx1, ly, bx1 + lw, ly + 26, AMBER, 7)
                    ts.add(bx1 + 9, ly + 13, lab, 15, DARK, 'b', 'lm')
            lab = 'CAMERA  ·  object & text recognition (runs on the laptop)'
            if not ((self.xs or {}).get('sos', 1 if now - self.fall_t < 10 else 0) or now - self.ok_t < 4):
                rrect(img, ox + 10, oy + 10, ox + 34 + int(ts.width(lab, 12, 'b')), oy + 38, (0, 0, 0), 14)
            banner = (self.xs or {}).get('sos', 1 if now - self.fall_t < 10 else 0) or now - self.ok_t < 4
            if not banner:
                ts.add(ox + 22, oy + 24, lab, 12, WHITE, 'b', 'lm')
        xs = self.xs or {}
        sos = xs.get('sos', 1 if now - self.fall_t < 10 else 0)            # older firmware: 10 s banner
        if sos == 0 and self.sos_prev:
            self.ok_t = now
        self.sos_prev = sos
        blink = int(now * 2.5) % 2 == 0
        if sos == 2:                                                           # no answer: SOS
            rrect(img, x1 + 8, y1 + 8, x2 - 8, y1 + 104, RED if blink else (40, 40, 170), 10)
            ts.add((x1 + x2) // 2, y1 + 42, 'SOS  ·  HELP NEEDED', 36, WHITE, 'B', 'mm')
            ts.add((x1 + x2) // 2, y1 + 82, 'fall, no answer in 20 s  ·  board sounds S-O-S  ·  press a button to stop', 15, WHITE, 'm', 'mm')
        elif sos == 1:                                                         # asking 'are you OK?'
            left = xs.get('sos_left', 0)
            rrect(img, x1 + 8, y1 + 8, x2 - 8, y1 + 104, RED if blink else AMBER, 10)
            ts.add((x1 + x2) // 2, y1 + 40, 'FALL DETECTED  ·  are you okay?', 32, WHITE, 'B', 'mm')
            ts.add((x1 + x2) // 2, y1 + 80, ('press a button to cancel  ·  SOS in %d s' % left) if left else 'decided on the UNO Q',
                   16, WHITE, 'm', 'mm')
        elif now - self.ok_t < 4:
            rrect(img, x1 + 8, y1 + 8, x2 - 8, y1 + 70, GREEN, 10)
            ts.add((x1 + x2) // 2, y1 + 39, 'User is OK  ·  alert cancelled', 26, DARK, 'B', 'mm')

    def _fall(self, img, ts, now):
        x1, y1, x2, y2 = FALLC
        card(img, FALLC, 'Fall detection  ·  decided on the UNO Q (MPU6050)', ts)
        xs = self.xs
        if not xs or 'g_hi' not in xs or not xs.get('imu_ok'):
            ts.add((x1 + x2) // 2, (y1 + y2) // 2 + 8, 'gyroscope not connected' if xs else 'waiting for the board…',
                   18, DIM, 'm', 'mm')
            return
        gx, gy, gw, gh = x1 + 52, y1 + 36, 400, 104         # |a| 0..3 g over the last 12 s
        rrect(img, gx, gy, gx + gw, gy + gh, SUNK, 6)
        ypx = lambda g: int(gy + gh - min(max(g, 0), 3.0) / 3.0 * gh)
        for g, lab, col in ((0.6, 'free fall 0.6 g', BLUE), (1.0, '', DIM), (1.6, 'impact 1.6 g', AMBER)):
            for xx in range(gx, gx + gw, 8):
                cv2.line(img, (xx, ypx(g)), (min(xx + 4, gx + gw), ypx(g)), col, 1)
            ts.add(gx + gw - 6, ypx(g) - 2, lab, 11, col, 'm', 'rb')
        for g in (0, 1, 2, 3):
            ts.add(gx - 8, ypx(g), '%d g' % g, 11, DIM, 'r', 'rm')
        for t, lo, hi in list(self.g_hist or []):
            age = now - t
            if age > 12:
                continue
            px = int(gx + gw - age / 12.0 * gw)
            col = RED if hi > 1.6 else (BLUE if lo < 0.6 else GREEN)
            cv2.line(img, (px, ypx(lo)), (px, ypx(hi)), col, 2, cv2.LINE_AA)
        ts.add(gx, gy + gh + 6, 'acceleration |a|, last 12 s', 11, DIM)
        st, fallen = xs.get('fall_st', 0), xs.get('sos', 1 if now - self.fall_t < 10 else 0) > 0      # detector stages
        steps = [('1  Free fall', '< 0.6 g'), ('2  Impact', '> 1.6 g'), ('3  Lying still', '1.5 s'), ('FALL', 'SOS in 20 s')]
        sx = gx + gw + 24
        for i, (a, b) in enumerate(steps):
            yy = gy + i * 27
            on = fallen or (i < 3 and st > i)
            col = RED if (fallen and i == 3) else (AMBER if on else SUNK)
            rrect(img, sx, yy, sx + 176, yy + 23, col, 11)
            ts.add(sx + 12, yy + 11, a, 13, DARK if on and col == AMBER else (WHITE if on else MUTED), 'b' if on else 'm', 'lm')
            ts.add(sx + 164, yy + 11, b, 11, DARK if on and col == AMBER else (WHITE if on else DIM), 'r', 'rm')
        status = ('SOS' if xs.get('sos') == 2 else 'FALL: waiting for a button') if fallen else ('checking…' if st else 'watching')
        ts.add(sx, gy + gh + 6, status, 12, RED if fallen else (AMBER if st else GREEN), 'b')
        cx, cy, r = x2 - 62, y1 + 86, 34                    # tilt
        p, ro = xs.get('pitch', 0), xs.get('roll', 0)
        cv2.circle(img, (cx, cy), r, SUNK, -1, cv2.LINE_AA)
        off = int(max(-r, min(r, p / 90.0 * r)))
        a = np.deg2rad(ro)
        dx, dy = int(r * np.cos(a)), int(r * np.sin(a))
        cv2.line(img, (cx - dx, cy + off - dy), (cx + dx, cy + off + dy), BLUE, 3, cv2.LINE_AA)
        cv2.circle(img, (cx, cy), r, EDGE, 1, cv2.LINE_AA)
        cv2.circle(img, (cx, cy), 3, WHITE, -1, cv2.LINE_AA)
        ts.add(cx, y1 + 40, 'TILT', 11, MUTED, 'b', 'mm')
        ts.add(cx, cy + r + 16, 'pitch %+d°   roll %+d°' % (p, ro), 11, WHITE, 'r', 'mm')

    def _sensors(self, img, ts, st):
        box = (COL_X, 72, W - 16, 262)
        card(img, box, 'Obstacle sensors  ·  UNO Q safety island', ts)
        tw = (box[2] - box[0] - 32 - 12) // 2
        for i, (name, key, fbit) in enumerate((('LEFT', 'left_mm', 1), ('RIGHT', 'right_mm', 2))):
            tx, ty = COL_X + 16 + i * (tw + 12), 102
            if st is None:
                col, big, small = None, 'waiting…', ''
            elif not self.fitted & fbit:
                col, big, small = None, 'not fitted', 'in this build'
            elif st.flags & fbit:
                col, big, small = RED, 'CHECK DEVICE', 'sensor not answering'
            else:
                mm = getattr(st, key)
                z = zone_of(mm)
                if key in self.ir_keys:
                    col, big, small = (RED, 'OBSTACLE', 'IR on/off  ·  alert ON') if z else (GREEN, 'CLEAR', 'IR on/off  ·  no alert')
                else:
                    col = ZONE[z][0]
                    big = 'CLEAR' if z == 0 else '%.2f m' % (mm / 1000)
                    small = 'ultrasonic  ·  ' + ZONE[z][2]
            rrect(img, tx, ty, tx + tw, ty + 94, col or SUNK, 10)
            fg = DARK if col in (GREEN, AMBER, BLUE) else (WHITE if col else MUTED)
            ts.add(tx + 14, ty + 10, name, 12, fg, 'b')
            ts.add(tx + 14, ty + 50, big, 26 if len(big) < 10 else 19, fg, 'B', 'lm')
            ts.add(tx + 14, ty + 74, small, 12, fg if col else DIM, 'm')
        y = 210                                              # ultrasonic row
        ts.add(COL_X + 16, y + 14, 'ULTRASONIC', 12, MUTED, 'b', 'lm')
        bx1, bx2 = COL_X + 112, W - 32
        rrect(img, bx1, y, bx2, y + 28, SUNK, 8)
        if self.sim_us is not None:                          # display only: never reaches the alerts or the speech
            m = self.sim_us.read(time.monotonic())
            z = 3 if m < 1 else 2 if m < 2 else 1 if m < 3 else 0
            col = ZONE[z][0]
            frac = max(0.04, 1 - min(m, 4.0) / 4.0)
            rrect(img, bx1, y, bx1 + int((bx2 - bx1) * frac), y + 28, col, 8)
            ts.add(bx1 + 10, y + 14, '%.2f m  ·  %s' % (m, ZONE[z][2]), 14, WHITE, 'b', 'lm')
            self._badge(img, ts, bx2 - 6, y + 14)
        else:
            head = 'wired  ·  not used in this demo'
            if st is not None and self.fitted & 4:
                head = 'CHECK DEVICE' if st.flags & 4 else ('clear' if zone_of(st.head_mm) == 0 else '%.2f m' % (st.head_mm / 1000))
            ts.add(bx1 + 10, y + 14, head, 13, DIM, 'm', 'lm')

    def _badge(self, img, ts, x_right, y_mid, text='SIMULATED'):
        w = int(ts.width(text, 10, 'B')) + 14
        rrect(img, x_right - w, y_mid - 9, x_right, y_mid + 9, AMBER, 9)
        ts.add(x_right - w // 2, y_mid, text, 10, DARK, 'B', 'mm')

    def _ai(self, img, ts, st, ai_busy, now):
        box = (COL_X, 272, W - 16, 374)
        card(img, box, 'Camera assistant  ·  names objects, reads text  ·  laptop', ts)
        idle = st is None or min(st.left_mm, st.right_mm, st.head_mm) >= 3000
        s, c = ('Looking…', AMBER) if ai_busy else (('Waiting for an obstacle', MUTED) if idle else ('Obstacle near: naming it', WHITE))
        ts.add(COL_X + 16, 296, s, 16, c, 'm')
        fresh = self.last_seen and now - self.last_seen_t < 20
        ts.add(COL_X + 16, 325, 'Last seen', 12, DIM)
        ts.add(COL_X + 100, 322, fit(ts, self.last_seen if fresh else '–', 15, 'm', 316), 15, WHITE, 'm')
        fresh = self.ocr and now - self.ocr_t < 20
        ts.add(COL_X + 16, 350, 'Read', 12, DIM)
        ts.add(COL_X + 100, 347, fit(ts, self.ocr if fresh else '–   press READ TEXT', 15, 'm', 316), 15,
               AMBER if fresh else DIM, 'm')

    def _wellbeing(self, img, ts):
        box = (COL_X, 384, W - 16, 494)
        card(img, box, 'Wellbeing add-ons  ·  UNO Q', ts)
        xs = self.xs
        ts.add(COL_X + 16, 412, 'Fall watch', 12, DIM)
        if xs is None:
            ts.add(COL_X + 110, 409, 'not connected', 15, DIM, 'm')
        else:
            fw = ('ON  ·  %d fall%s detected' % (xs['falls'], '' if xs['falls'] == 1 else 's')) if xs['imu_ok'] else 'gyroscope not connected'
            ts.add(COL_X + 110, 409, fw, 15, WHITE if xs['imu_ok'] else DIM, 'm')
        ts.add(COL_X + 16, 442, 'Pulse', 12, DIM)
        if self.sim_ox is not None:                          # display only, marked SIMULATED
            now = time.monotonic()
            self.ppg.append(self.sim_ox.step(now))
            beat = self.sim_ox.phase < 0.15
            ts.add(COL_X + 110, 439, '%d bpm   SpO₂ %d %%' % (round(self.sim_ox.hr), round(self.sim_ox.spo2)), 15,
                   WHITE, 'b')
            if beat:
                cv2.circle(img, (COL_X + 100, 449), 4, RED, -1, cv2.LINE_AA)
            vals = list(self.ppg)
            gx1, gx2, gy1, gy2 = COL_X + 280, W - 110, 432, 462
            if len(vals) > 1:
                lo, hi = min(vals), max(vals) + 1e-6
                pts = [(int(gx1 + i * (gx2 - gx1) / (self.ppg.maxlen - 1)), int(gy2 - (v - lo) / (hi - lo) * (gy2 - gy1)))
                       for i, v in enumerate(vals)]
                cv2.polylines(img, [np.array(pts, np.int32)], False, RED, 2, cv2.LINE_AA)
            self._badge(img, ts, W - 32, 449)
        elif xs is not None:
            if not xs['ox_ok']:
                ox, oc = 'oximeter not detected  ·  check its wires', DIM
            elif xs['ox_ok'] == 2:
                ox, oc = 'oximeter wired  ·  not demonstrated', DIM
            elif not xs['finger']:
                ox, oc = 'place a finger on the sensor', MUTED
            elif xs['hr']:
                ox, oc = '%d bpm    SpO₂ %s' % (xs['hr'], ('%d %%' % xs['spo2']) if xs['spo2'] else '–'), WHITE
            else:
                ox, oc = 'measuring…', AMBER
            ts.add(COL_X + 110, 439, ox, 15, oc, 'm')
        ts.add(COL_X + 16, 472, 'uncalibrated wellbeing add-on  ·  not a medical device', 11, DIM)

    def _spoken(self, img, ts):
        box = (COL_X, 504, W - 16, 632)
        card(img, box, 'Spoken to the user', ts)
        if not self.spoken:
            ts.add(COL_X + 16, 532, 'nothing yet', 14, DIM)
        for i, (t, s, lang) in enumerate(list(self.spoken)[:3]):
            y = 528 + i * 31
            ts.add(COL_X + 16, y + 4, t, 11, DIM)
            w8 = 'm' if i == 0 else 'r'
            ts.add(COL_X + 84, y, fit(ts, s, 15, w8, 330), 15, WHITE if i == 0 else MUTED, w8)

    def _buttons(self, img, ts, now):
        y1, y2 = 644, 704
        labels = [('read', 'READ TEXT', 'what is in front', 'R'),
                  ('lang', 'हिंदी' if self.lang == 'en' else 'ENGLISH', 'switch language', 'L'),
                  ('mute', 'UNMUTE' if self.muted else 'MUTE VOICE', 'laptop voice only', 'M')]
        bw = (W - 16 - COL_X - 20) // 3
        self.buttons = []
        for i, (act, lab, sub, key) in enumerate(labels):
            x1 = COL_X + i * (bw + 10)
            x2 = x1 + bw
            hot = now - self.pressed.get(act, -9) < 0.35
            base = BLUE if act == 'read' else (RED if act == 'mute' and self.muted else (74, 60, 50))
            col = WHITE if hot else base
            rrect(img, x1, y1, x2, y2, col, 12)
            fg = DARK if col in (BLUE, WHITE) else WHITE
            ts.add((x1 + x2) // 2, y1 + 24, lab, 16, fg, 'B', 'mm')
            ts.add((x1 + x2) // 2, y1 + 45, '%s  ·  %s' % (sub, key), 11, fg, 'r', 'mm')
            self.buttons.append(((x1, y1, x2, y2), act))

    def tick(self, frame, st, link_ok, ai_busy):
        """Draw at most self.fps times a second. Returns False if the window was closed (q / Esc)."""
        now = time.monotonic()
        if now - self.t_last < 1.0 / self.fps:
            return True
        self.t_last = now
        img = np.full((H, W, 3), BG, np.uint8)
        ts = _Text()
        self._header(img, ts, now, link_ok, ai_busy)
        self._camera(img, ts, frame, now)
        self._fall(img, ts, now)
        self._sensors(img, ts, st)
        self._ai(img, ts, st, ai_busy, now)
        self._wellbeing(img, ts)
        self._spoken(img, ts)
        self._buttons(img, ts, now)
        img = ts.draw(img)
        if self.writer is not None:
            self.writer.write(img)
        if self.show:
            cv2.imshow(WIN, img)
            k = cv2.waitKey(1) & 0xFF
            if k in (27, ord('q')):
                return False
            for ch, act in ((ord('r'), 'read'), (ord('l'), 'lang'), (ord('m'), 'mute')):
                if k == ch:
                    self._press(act)
        return True

    def close(self):
        if self.writer is not None:
            self.writer.release()
        if self.show:
            cv2.destroyAllWindows()
