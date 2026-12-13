"""VisionAid live mode: the real-time Pi 5 application (Stage 3 prototype).

    python -m visionaid_pi.live --serial /dev/ttyAMA0 --camera picam            # on the Pi 5
    python -m visionaid_pi.live --serial replay:../fpga/sim/fpga_to_pi_bytes.hex --camera usb0   # laptop test

Threads:
  main    : reads FPGA status frames (every 20 ms), logs them, sends floor-baseline commands, decides what the AI
            should do, toggles the heartbeat while the AI path is healthy
  camera  : keeps the newest frame (hw.LatestFrame)
  ai      : one job at a time: hazard detection (event-triggered), OCR (READ button), pothole check (optional)
  speech  : priority queue -> Piper TTS (cached) -> headset. Safety (P0) interrupts text read-out (P2);
            stale messages are dropped rather than spoken late.
The Pi never drives the motors or the buzzer: the FPGA does that on its own.

Every run writes logs/<time>/frames.csv (all status frames) and events.jsonl (detections, OCR, speech with
timings). These are the measured Stage 3 numbers; scripts in ../tools turn them into tables and plots.
"""
import argparse
import csv
import hashlib
import json
import os
import queue
import threading
import time
import wave

from . import hw, phrases
from .alerts import AlertManager, ZONE_SPEAK_MM
from .floor import FloorBaseline
from .protocol import StatusParser
from .vision import Detector, PotholeDetector, hazards

HB_PERIOD_S = 0.1           # heartbeat edge every 100 ms (watchdog timeout 750 ms)
AI_STUCK_S = 15.0           # an AI job running longer than this = AI path unhealthy -> stop the heartbeat
CAM_STALE_S = 3.0           # no new camera frame for this long = unhealthy
LINK_LOST_S = 1.0           # no status frame for this long = safety unit not responding
READING_PROMPTS = (phrases.SYSTEM['reading']['en'], phrases.SYSTEM['reading']['hi'])
MAX_AGE_S = {0: 5.0, 1: 2.0, 2: 30.0}   # speak-by deadline per priority; older messages are dropped


class EventLog:
    def __init__(self, folder):
        os.makedirs(folder, exist_ok=True)
        self.folder = folder
        self.f = open(os.path.join(folder, 'events.jsonl'), 'a', buffering=1)
        self.lock = threading.Lock()
        self.t0 = time.monotonic()

    def __call__(self, kind, **kw):
        kw.update(t=round(time.monotonic() - self.t0, 4), type=kind)
        with self.lock:
            self.f.write(json.dumps(kw, ensure_ascii=False) + '\n')

    def say(self, msg):
        print(msg, flush=True)
        self('info', msg=msg)


class ReplayLink:
    """Laptop test: plays the FPGA bytes from the Verilog simulation in real time (11 bytes per 20 ms), looping."""

    def __init__(self, hexfile):
        self.data = bytes(int(x, 16) for x in open(hexfile).read().split())
        self.pos, self.t_next = 0, None

    def read(self, n=None):
        now = time.monotonic()
        if self.t_next is None:
            self.t_next = now
        if now < self.t_next:
            time.sleep(min(0.005, self.t_next - now))
            return b''
        self.t_next += 0.020
        if self.pos + 11 > len(self.data):
            self.pos = 0
        chunk = self.data[self.pos:self.pos + 11]
        self.pos += 11
        return chunk

    def write(self, b):
        pass


class Speech(threading.Thread):
    def __init__(self, voices, audio, cache_dir, log):
        super().__init__(daemon=True)
        self.voices, self.audio, self.cache, self.log = voices, audio, cache_dir, log
        os.makedirs(cache_dir, exist_ok=True)
        self.q = queue.PriorityQueue()
        self.seq = 0
        self.playing_prio = None
        self.lock = threading.Lock()
        self.hold_info_until = 0.0     # READ pending: object names wait (are dropped) until the text is spoken

    def say(self, prio, text, lang='en', t_trigger=None):
        with self.lock:
            self.seq += 1
            self.q.put((prio, self.seq, text, lang, t_trigger or time.monotonic()))
            if prio == 0 and self.playing_prio is not None and self.playing_prio > 0:
                self.audio.stop()                       # safety cuts into object names / text read-out

    def _one(self, text, lang):
        voice = self.voices.get(lang) or self.voices.get('en')
        key = hashlib.sha1(('%s|%s' % (lang, text)).encode()).hexdigest()[:16]
        path = os.path.join(self.cache, key + '.wav')
        if os.path.exists(path):
            return path, 0.0, True
        ms, _ = voice.synth(text, path + '.tmp')
        os.replace(path + '.tmp', path)
        return path, ms, False

    def wav(self, text, lang):
        """Object phrases ('person, left, 1.6 metres') are built from cached parts joined with a short pause,
        so after the warm-up no synthesis is needed when an object is named (saves ~0.3-0.6 s per new phrase)."""
        parts = text.split(', ')
        if len(parts) == 1:
            return self._one(text, lang)
        key = hashlib.sha1(('%s|%s' % (lang, text)).encode()).hexdigest()[:16]
        path = os.path.join(self.cache, key + '.wav')
        if os.path.exists(path):
            return path, 0.0, True
        total_ms, frames, params = 0.0, [], None
        for p in parts:
            pp, ms, _ = self._one(p, lang)
            total_ms += ms
            with wave.open(pp, 'rb') as w:
                params = w.getparams()
                frames.append(w.readframes(w.getnframes()))
        gap = b'\x00' * (params.sampwidth * params.nchannels * int(params.framerate * 0.08))
        with wave.open(path + '.tmp', 'wb') as w:
            w.setparams(params)
            w.writeframes(gap.join(frames))
        os.replace(path + '.tmp', path)
        return path, total_ms, total_ms == 0.0

    def warm_up(self):
        """Pre-render every object name, side and distance (0.5-3.0 m) in each language: once, kept on disk."""
        from .vision import HAZARDS
        t0, n = time.monotonic(), 0
        for lang in self.voices:
            texts = [phrases.drop_off(lang)] + list(phrases.SYSTEM[k][lang] for k in phrases.SYSTEM)
            for name in list(HAZARDS.values()) + ['pothole']:
                texts.append(phrases.obstacle(name, 'ahead', 1000, lang).split(', ')[0])
            texts += [phrases.HI_SIDES[s] if lang == 'hi' else s for s in ('left', 'right', 'ahead')]
            texts += [phrases.metres(mm, lang) for mm in [400] + list(range(500, 3001, 100))]
            texts += [('पास में' if lang == 'hi' else 'close')]
            for t in texts:
                n += 0 if self._one(t, lang)[2] else 1
        self.log('speech_warmup', synthesised=n, s=round(time.monotonic() - t0, 1))

    def run(self):
        while True:
            prio, _, text, lang, t0 = self.q.get()
            if time.monotonic() - t0 > MAX_AGE_S.get(prio, 10.0):
                self.log('speech_dropped', prio=prio, text=text, age_s=round(time.monotonic() - t0, 2))
                continue
            if prio == 1 and ',' in text and time.monotonic() < self.hold_info_until:
                self.log('speech_held_for_read', text=text)              # object name skipped: user asked to read
                continue
            try:
                path, synth_ms, cached = self.wav(text, lang)
            except Exception as e:
                self.log('speech_error', text=text, err=str(e))
                continue
            t_play = time.monotonic()
            self.audio.play(path)
            self.playing_prio = prio
            if getattr(self, 'on_play', None):
                self.on_play(text, lang)
            self.log('speech', prio=prio, text=text, lang=lang, synth_ms=round(synth_ms, 1), cached=cached,
                     trigger_to_audio_ms=round((t_play - t0) * 1e3, 1))
            while self.audio.busy():
                time.sleep(0.02)
            self.playing_prio = None
            if prio == 2 and text not in READING_PROMPTS:
                self.hold_info_until = 0.0                              # text read out: object names resume

    def interrupt_info(self):
        """READ pressed: cut an object name that is playing now (safety messages, prio 0, are never cut)."""
        if self.playing_prio == 1:
            self.audio.stop()


class AIWorker(threading.Thread):
    def __init__(self, frames, detector, pothole, reader, results, log):
        super().__init__(daemon=True)
        self.frames, self.det, self.pot, self.reader = frames, detector, pothole, reader
        self.results, self.log = results, log
        self.jobs = queue.Queue(maxsize=2)
        self.busy_since = None

    def submit(self, kind, t_trigger):
        if kind != 'ocr' and (self.busy_since is not None or not self.jobs.empty()):
            return False                                # detection is skipped if the AI is busy: never queue up
        try:
            self.jobs.put_nowait((kind, t_trigger))
            return True
        except queue.Full:
            return False

    def stuck(self):
        return self.busy_since is not None and time.monotonic() - self.busy_since > AI_STUCK_S

    def run(self):
        while True:
            kind, t_trig = self.jobs.get()
            self.busy_since = time.monotonic()
            try:
                img, t_img = self.frames.get()
                if img is None:
                    raise RuntimeError('no camera frame yet')
                if kind == 'detect':
                    dets, tm = self.det.detect(img)
                    out = hazards(dets)
                elif kind == 'pothole':
                    out, tm = self.pot.detect(img)
                else:
                    text, ms = self.reader.read(img)
                    out, tm = text, {'total_ms': ms}
                self.results.put((kind, out, tm, t_trig))
                self.log(kind, ms=round(tm['total_ms'], 1),
                         n=(len(out) if kind != 'ocr' else len(out or '')),
                         labels=[d['label'] for d in out][:5] if kind != 'ocr' else None,
                         text=out if kind == 'ocr' else None,
                         img_age_ms=round((self.busy_since - t_img) * 1e3, 1))
            except Exception as e:
                self.log('ai_error', job=kind, err=str(e))
                self.results.put((kind, None, {}, t_trig))
            finally:
                self.busy_since = None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--serial', default='/dev/ttyAMA0', help="UART device, tcp:<host>[:port] for the UNO Q single-board build, or replay:<hexfile> for a laptop test")
    ap.add_argument('--camera', default='picam', help='picam | usb<N> | none')
    ap.add_argument('--no-imu', action='store_true')
    ap.add_argument('--sensors', type=int, default=7, help='fitted channels, as firmware SENSOR_MASK (1 = LEFT only)')
    ap.add_argument('--sim-addons', action='store_true', help='dashboard shows SIMULATED pulse values (display only, marked)')
    ap.add_argument('--ir-right', action='store_true', help='RIGHT channel is an IR on/off module (firmware IR=2)')
    ap.add_argument('--ir-left', action='store_true', help='LEFT channel is an IR on/off module (firmware IR_LEFT=1): no distance')
    ap.add_argument('--imu-axis', default='x', choices=['x', 'y'], help='accelerometer axis pointing forward')
    ap.add_argument('--lang', default='en', choices=['en', 'hi'])
    ap.add_argument('--pothole', action='store_true', help='also run the pothole model every --pothole-period s')
    ap.add_argument('--pothole-period', type=float, default=1.0)
    ap.add_argument('--no-audio', action='store_true')
    ap.add_argument('--no-gpio', action='store_true', help='no heartbeat / fault GPIO (laptop test)')
    ap.add_argument('--height', type=float, default=1.30, help='LiDAR height above the floor, m (re-measured at start)')
    ap.add_argument('--logs', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'logs'))
    ap.add_argument('--duration', type=float, default=0, help='stop after N s (0 = run forever)')
    ap.add_argument('--show', action='store_true', help='live dashboard window (camera, detections, sensors, speech)')
    ap.add_argument('--record', default=None, help='also save the dashboard to this MP4 file (for the video)')
    a = ap.parse_args()
    if a.ir_left or a.ir_right:
        phrases.IR_MM = 300                         # firmware IR_MM

    run_dir = os.path.join(a.logs, time.strftime('%Y%m%d_%H%M%S'))
    log = EventLog(run_dir)
    log.say('VisionAid live - logging to %s' % os.path.abspath(run_dir))
    models = hw.models_dir()
    log('config', **{k: v for k, v in vars(a).items()}, models=models, speech_read_priority=True)   # v2: READ holds object names

    # ---- hardware (only the link is mandatory)
    extras = None
    if a.serial.startswith('replay:'):
        link = ReplayLink(a.serial[7:])
        log.say('link       REPLAY %s' % a.serial[7:])
    elif a.serial.startswith('tcp:'):
        host, _, port = a.serial[4:].partition(':')
        link = hw.TcpLink(host, int(port or 5555))
        log.say('link       UNO Q relay %s:%s (heartbeat over the same link)' % (host, port or 5555))
        extras = hw.ExtrasLink(host)                           # add-ons, if the firmware has them (EXTRAS=1)
    else:
        link = hw.SerialLink(a.serial)
        log.say('link       %s @115200' % a.serial)
    if a.serial.startswith('tcp:'):
        hb, fault_in = link, None                              # fault detail is in the status frame flags
    else:
        hb = None if a.no_gpio else hw.try_make('heartbeat', hw.Heartbeat, log.say)
        fault_in = None if a.no_gpio else hw.try_make('fault_in', hw.FaultInput, log.say)
    cam = None
    if a.camera == 'picam':
        cam = hw.try_make('camera', hw.PiCamera, log.say)
    elif a.camera.startswith('usb'):
        cam = hw.try_make('camera', lambda: hw.CvCamera(int(a.camera[3:] or 0)), log.say)
    imu = None if a.no_imu else hw.try_make('imu', lambda: hw.MPU6050(axis=a.imu_axis), log.say)
    audio = hw.AudioOut() if not a.no_audio else type('NoAudio', (), {'play': lambda s, w: None,
                                                                         'busy': lambda s: False,
                                                                         'stop': lambda s: None})()
    log.say('audio      %s' % (getattr(audio, 'cmd', None) or 'off'))
    muted = [False]                                    # dashboard MUTE VOICE: the laptop voice only (board alerts stay)
    _play = audio.play
    audio.play = lambda wav: None if muted[0] else _play(wav)

    # ---- AI + speech
    from .speech import Reader, Speaker
    voices = {'en': Speaker(os.path.join(models, 'en_US-lessac-medium.onnx'))}
    hi_model = os.path.join(models, 'hi_IN-pratham-medium.onnx')
    if os.path.exists(hi_model):
        voices['hi'] = Speaker(hi_model)
    speech = Speech(voices, audio, os.path.join(models, '..', 'speech_cache'), log)
    dash = None
    if a.show or a.record:
        from .dashboard import Dashboard
        dash = Dashboard(show=a.show, record=a.record, simulated=a.serial.startswith('replay:'), ir_left=a.ir_left, ir_right=a.ir_right, fitted=a.sensors, sim_addons=a.sim_addons)
        speech.on_play = dash.said
    speech.start()
    threading.Thread(target=speech.warm_up, daemon=True).start()
    frames, ai, results = None, None, queue.Queue()
    if cam:
        frames = hw.LatestFrame(cam)
        det = Detector(os.path.join(models, 'yolov5n.onnx'), conf=0.30)
        pot = None
        if a.pothole:
            here = os.path.dirname(os.path.abspath(__file__))
            for p in (os.path.join(models, 'pothole_yolo11n.onnx'),
                      os.path.join(here, '..', 'training', 'results', 'pothole_yolo11n.onnx')):
                if os.path.exists(p):
                    pot = PotholeDetector(p, conf=0.40)
                    break
            log.say('pothole    %s' % ('ON' if pot else 'model not found'))
        ai = AIWorker(frames, det, pot, Reader(), results, log)
        ai.start()

    lang = a.lang
    alerts = AlertManager(cooldown_s=4.0, lang=lang)
    floor = FloorBaseline(height_m=a.height)
    parser = StatusParser()
    fcsv = open(os.path.join(run_dir, 'frames.csv'), 'w', newline='')
    fw = csv.writer(fcsv)
    fw.writerow(['t_s', 'left_mm', 'right_mm', 'head_mm', 'lidar_cm', 'flags', 'gpio_fault'])

    t0 = time.monotonic()
    last_frame = last_hb = last_floor = 0.0
    last_det = last_pot = -1e9
    link_lost, latest = False, None
    calib, calibrated = [], False
    pot_last_said = -1e9
    speech.say(1, phrases.SYSTEM['ready'][lang], lang)
    last_falls, last_vitals_log = None, 0.0
    last_sos, last_sos_say = 0, -1e9

    import signal
    stop = threading.Event()                           # SIGINT / SIGTERM: leave the loop so the MP4 is closed properly
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    try:
        while not stop.is_set() and (not a.duration or time.monotonic() - t0 < a.duration):
            data = link.read()
            now = time.monotonic()
            for st in parser.feed(data):
                latest, last_frame = st, now
                fw.writerow([round(now - t0, 3), st.left_mm, st.right_mm, st.head_mm, st.lidar_cm, st.flags,
                             int(fault_in.fault()) if fault_in else ''])
                if link_lost:
                    link_lost = False
                    speech.say(1, phrases.SYSTEM['link_back'][lang], lang)
                    log('link', ok=True)

                # floor baseline: calibrate over the first 2 s of valid LiDAR, then follow the IMU pitch
                if not st.lidar_stale and st.lidar_cm > 0:
                    pitch = imu.pitch_deg() if imu else 0.0
                    if not calibrated:
                        calib.append((st.lidar_cm, pitch))
                        if len(calib) >= 100:
                            cm = sorted(c for c, _ in calib)[len(calib) // 2]
                            h = floor.calibrate(cm, sum(p for _, p in calib) / len(calib))
                            calibrated = True
                            log('floor_calibrated', lidar_cm=cm, height_m=round(h, 3))
                            speech.say(1, phrases.SYSTEM['calibrated'][lang], lang)
                    elif now - last_floor >= 0.05:
                        cmd = floor.command(pitch)
                        if cmd:
                            link.write(cmd)
                        last_floor = now

                if st.mode_pressed:
                    lang = 'hi' if lang == 'en' and 'hi' in voices else 'en'
                    alerts.lang = lang
                    speech.say(1, phrases.SYSTEM['lang'][lang], lang)
                    log('mode', lang=lang)
                if st.read_pressed and ai:
                    speech.hold_info_until = now + 8.0                   # object names wait until the text is read
                    speech.interrupt_info()
                    speech.say(2, phrases.SYSTEM['reading'][lang], lang)
                    ai.submit('ocr', now)

                nearest = min(st.left_mm, st.right_mm, st.head_mm)
                if ai and nearest < ZONE_SPEAK_MM and now - last_det >= 0.5:      # event-triggered AI
                    if ai.submit('detect', now):
                        last_det = now
                if ai and ai.pot and now - last_pot >= a.pothole_period:
                    if ai.submit('pothole', now):
                        last_pot = now

                for prio, phrase in alerts.update(st):
                    speech.say(prio, phrase, lang, now)

            # ---- AI results
            while not results.empty():
                kind, out, tm, t_trig = results.get()
                if out is None:
                    continue
                if dash and kind == 'detect':
                    dash.detections(out)
                if dash and kind == 'ocr':
                    dash.read_text(out or '(no text found)')
                if kind == 'detect' and latest is not None:
                    for prio, phrase in alerts.update(latest, out):
                        if prio == 1:
                            speech.say(1, phrase, lang, t_trig)
                elif kind == 'pothole' and out and now - pot_last_said > 4.0:
                    speech.say(1, phrases.pothole(out[0]['side'], lang), lang, t_trig)
                    pot_last_said = now
                elif kind == 'ocr':
                    if out:
                        speech.say(2, out[:200], 'en', t_trig)           # OCR model reads Latin script
                    else:
                        speech.say(2, phrases.SYSTEM['no_text'][lang], lang, t_trig)

            # ---- safety unit alive?
            if last_frame and now - last_frame > LINK_LOST_S and not link_lost:
                link_lost = True
                speech.say(0, phrases.SYSTEM['link_lost'][lang], lang)
                log('link', ok=False)
            if not last_frame and now - t0 > 3.0 and not link_lost:
                link_lost = True
                log.say('NO STATUS FRAMES from the FPGA: check wiring JB1/JB2/GND and that the bitstream is loaded')
                speech.say(0, phrases.SYSTEM['link_lost'][lang], lang)

            # ---- UNO Q add-ons: the fall decision is made on the MCU (it beeps by itself); here we only speak / show it
            xs = extras.latest() if extras else None
            if xs is not None:
                if last_falls is None:
                    last_falls = xs['falls']
                elif xs['falls'] > last_falls:
                    last_falls = xs['falls']
                    speech.say(0, phrases.SYSTEM['fall'][lang], lang)
                    log('fall', count=xs['falls'])
                    if dash:
                        dash.fall()
                sos = xs.get('sos', 0)                         # decided on the MCU: 1 = asking 'are you OK', 2 = SOS
                if sos != last_sos:
                    if sos == 2:
                        log('sos', count=xs['falls'])
                    elif sos == 0 and last_sos:
                        speech.say(0, phrases.SYSTEM['fall_ok'][lang], lang)
                        log('fall_cancelled', after_sos=last_sos == 2)
                    last_sos, last_sos_say = sos, -1e9
                if sos == 2 and now - last_sos_say >= 10:      # call people nearby until a button is pressed
                    speech.say(0, phrases.SYSTEM['sos'][lang], lang)
                    last_sos_say = now
                if xs['hr'] and now - last_vitals_log >= 5:
                    log('vitals', hr=xs['hr'], spo2=xs['spo2'], note='uncalibrated, not medical')
                    last_vitals_log = now
            # ---- dashboard buttons: the same READ / language requests as the board's buttons, plus voice mute
            for act in (dash.pop_actions() if dash else []):
                if act == 'lang' and 'hi' in voices:
                    lang = 'hi' if lang == 'en' else 'en'
                    alerts.lang = lang
                    speech.say(1, phrases.SYSTEM['lang'][lang], lang)
                    log('mode', lang=lang, src='dashboard')
                elif act == 'read' and ai:
                    speech.hold_info_until = now + 8.0
                    speech.interrupt_info()
                    speech.say(2, phrases.SYSTEM['reading'][lang], lang)
                    ai.submit('ocr', now)
                    log('read_request', src='dashboard')
                elif act == 'mute':
                    muted[0] = not muted[0]
                    if muted[0]:
                        audio.stop()
                    log('mute', on=muted[0])
            if dash:
                dash.state(lang=lang, muted=muted[0])
                dash.extras(xs, extras.g_hist if extras else None)
            if dash and not dash.tick(frames.get()[0] if frames else None, latest,
                                      bool(last_frame) and not link_lost, bool(ai and ai.busy_since)):
                break
            # ---- heartbeat only while the AI path is healthy (else the FPGA chirps 'AI offline')
            healthy = not (ai and ai.stuck()) and not (frames and frames.age() > CAM_STALE_S)
            if hb and healthy and now - last_hb >= HB_PERIOD_S:
                hb.toggle()
                last_hb = now
    except KeyboardInterrupt:
        pass
    finally:
        fcsv.close()
        if dash:
            dash.close()
        log('stop', frames_good=parser.good, frames_bad=parser.bad)
        log.say('stopped: %d good frames, %d bad' % (parser.good, parser.bad))
        if frames:
            frames.alive = False
        audio.stop()
        os._exit(0)          # daemon threads hold native resources (camera, ONNX); skip their teardown


if __name__ == '__main__':
    main()
