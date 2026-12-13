"""Builds the Stage 3 video (max 2:30) from your own clips + title cards. Nothing is generated except the cards.

Put the clips in video/clips/ named by section (any of .mp4 .mov .mkv .webm; portrait phone video is fine):
    01_problem      re-enactment: cane sweeps the floor, head-level sign (the card says "re-enactment")
    02_prototype    the worn / bench prototype, slow pan, parts close up
    03_safety       AI computer OFF: hand in front of the IR sensor -> board LED alert (OLED shows it too)
    04_fault        ultrasonic channel enabled but silent -> "check device" (board LED + laptop voice)
    05_ai           AI path: dashboard recording (run_demo.sh) and/or phone video: object named, READ, Hindi
    06_ai_offline   laptop app stopped (q) -> "AI offline", the board LED still reacts to the hand
    06b_fall        IMU module dropped on a pillow -> board beeps + dashboard FALL banner + spoken alert
    07_team         team with the prototype + ID cards
The section '08_design' needs no clip: it shows our own Stage 2 design / simulation images (labelled, ~11 s),
allowed by the organisers ("whatever is complete you show", WhatsApp group, 11 Dec). Skip it with --no-design.
Missing sections are skipped. Each clip is trimmed to its slot (MAX below); use '--start 01_problem=4.5' to skip
the first seconds of a clip. Output: video/VisionAid_Stage3_Video.mp4
    tools/pi-env/bin/python video/make_video.py [--start NAME=SECONDS ...]
"""
import argparse
import glob
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.environ.get('VIDEO_CLIPS', os.path.join(HERE, 'clips'))
BUILD = os.environ.get('VIDEO_BUILD', os.path.join(HERE, 'build'))
OUT = os.environ.get('VIDEO_OUT', os.path.join(HERE, 'VisionAid_Stage3_Video.mp4'))
LIMIT = 149.0
W, H, FPS = 1920, 1080, 30
FB = '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'
FR = '/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf'
NAVY, WHITE, CYAN, GREY = (15, 23, 42), (255, 255, 255), (56, 189, 248), (148, 163, 184)

# (section, card title, card lines, card seconds, max clip seconds)
PLAN = [
    ('00_title', 'VisionAid', ['Working prototype  ·  Vishwakarma Awards 2026-27, Stage 3',
                               'VK26-IITI-HT-0261  ·  Health Tech  ·  Team SVNIT Surat'], 3.0, 0),
    ('01_problem', 'A white cane only finds what it touches', ['13 % of cane users hit their head at least once a month',
                   'Cited: Manduchi & Kurniawan, 2011 (307 respondents)'], 3.5, 0),
    ('02_prototype', 'Our working prototype', ['Two IR obstacle sensors + gyroscope + OLED > Arduino UNO Q (safety microcontroller)',
                     'Camera + laptop AI (stand-in for the Raspberry Pi 5): names objects, reads text, offline',
                     'Ultrasonic sensor wired, not used in this demo'], 3.0, 19),
    ('03_safety', 'Test 1: obstacle alerts on the UNO Q', ['Left / right IR sensor > alert decided by the microcontroller itself',
                  'Measured: IR edge > alert output within 1.4 ms  ·  board LED stands in for the vibration motor'], 2.5, 24),
    ('04_fault', 'Test: a sensor fails', ['The device says "check device" instead of going silent'], 2.0, 8),
    ('05_ai', 'Test 2: the AI path (laptop)', ['Names the object and its side  ·  READ reads text aloud  ·  English / Hindi',
              'AI runs only when a sensor sees something'], 2.5, 32),
    ('06_ai_offline', 'Test: the AI computer stops', ['"AI offline" alert - every safety alert keeps working'], 2.0, 13),
    ('06b_fall', 'Test 3: fall detection', ['Free fall > impact > lying still: decided on the UNO Q (MPU6050)',
                 'Asks "Are you okay?"  ·  a button press cancels  ·  no answer in 20 s > SOS alarm'], 3.0, 34),
    ('08_design', 'Designed, not yet built', ['Final hardware from our Stage 2 design - shown as design and simulation',
                  'Not part of the working prototype above'], 2.5, 0),
    ('07_team', 'Team SVNIT Surat', ['Jayant Kumawat (lead) · Sneha Ahir · Aman Gupta',
                'Source code and raw test logs: github.com/silentaf/viswa_id1'], 3.0, 0),
]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit('ffmpeg failed:\n' + ' '.join(cmd) + '\n' + r.stderr[-1500:])
    return r.stdout


def card(name, title, lines, secs):
    img = Image.new('RGB', (W, H), NAVY)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=(14, 165, 233))
    ft, fl = ImageFont.truetype(FB, 84), ImageFont.truetype(FR, 44)
    tw = d.textlength(title, font=ft)
    y = H // 2 - 60 - 32 * len(lines)
    d.text(((W - tw) / 2, y), title, font=ft, fill=WHITE)
    for i, l in enumerate(lines):
        col = CYAN if i == 0 else GREY
        d.text(((W - d.textlength(l, font=fl)) / 2, y + 140 + i * 66), l, font=fl, fill=col)
    png = os.path.join(BUILD, name + '_card.png')
    img.save(png)
    out = os.path.join(BUILD, name + '_card.mp4')
    run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-t', str(secs), '-i', png, '-f', 'lavfi', '-t', str(secs),
         '-i', 'anullsrc=r=48000:cl=stereo', '-r', str(FPS), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
         '-shortest', out])
    return out, secs


ASSETS = os.path.join(HERE, '..', 'ppt', 'assets')
STILLS = [('waveform_latency_zoom.png', 'SIMULATION', 'FPGA safety island (Verilog testbench): echo edge to motor-on in 136 ns'),
          ('pcb_3d_iso.png', 'DESIGN', 'Carrier PCB (KiCad): Tang Nano 9K FPGA, sensors and motor drivers on one board'),
          ('pod_assembled_iso.png', 'DESIGN', 'Chest pod (FreeCAD), checked by FEA: safety factor at least 8.6')]


def stills():
    outs = []
    for i, (f, tag, cap) in enumerate(STILLS):
        img = Image.new('RGB', (W, H), NAVY)
        d = ImageDraw.Draw(img)
        im = Image.open(os.path.join(ASSETS, f)).convert('RGB')
        im.thumbnail((W - 200, H - 300))
        img.paste(im, ((W - im.width) // 2, 140 + (H - 300 - im.height) // 2))
        ft, fc = ImageFont.truetype(FB, 40), ImageFont.truetype(FR, 42)
        col = (245, 158, 11) if tag == 'SIMULATION' else (56, 189, 248)
        d.rounded_rectangle([60, 40, 60 + d.textlength(tag, font=ft) + 50, 105], 30, fill=col)
        d.text((85, 45), tag, font=ft, fill=NAVY)
        d.text(((W - d.textlength(cap, font=fc)) / 2, H - 120), cap, font=fc, fill=WHITE)
        png = os.path.join(BUILD, 'still_%d.png' % i)
        img.save(png)
        out = os.path.join(BUILD, 'still_%d.mp4' % i)
        run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-t', '3', '-i', png, '-f', 'lavfi', '-t', '3',
             '-i', 'anullsrc=r=48000:cl=stereo', '-r', str(FPS), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
             '-shortest', out])
        outs.append((out, 3.0))
    return outs


def duration(f):
    return float(json.loads(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', f]))['format']['duration'])


def has_audio(f):
    return bool(run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', f]).strip())


def clip(name, src, start, secs):
    out = os.path.join(BUILD, name + '_clip.mp4')
    vf = 'scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:color=0x0F172A,fps=%d,format=yuv420p' % (W, H, W, H, FPS)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(start), '-t', str(secs), '-i', src]
    if not has_audio(src):
        cmd += ['-f', 'lavfi', '-t', str(secs), '-i', 'anullsrc=r=48000:cl=stereo', '-map', '0:v', '-map', '1:a']
    cmd += ['-vf', vf, '-c:v', 'libx264', '-crf', '20', '-c:a', 'aac', '-ar', '48000', '-ac', '2', '-shortest', out]
    run(cmd)
    return out, duration(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--start', nargs='*', default=[], help='NAME=SECONDS to skip at the start of a clip')
    ap.add_argument('--no-design', action='store_true', help='leave out the labelled design / simulation section')
    a = ap.parse_args()
    starts = dict((k, float(v)) for k, v in (s.split('=') for s in a.start))
    os.makedirs(BUILD, exist_ok=True)
    parts, total, used = [], 0.0, []
    for name, title, lines, csecs, cmax in PLAN:
        srcs = sorted(f for f in glob.glob(os.path.join(CLIPS, name + '*')) if f.lower().endswith(('.mp4', '.mov', '.mkv', '.webm')))
        if cmax and not srcs:
            print('skip %-14s (no clip in video/clips/)' % name)
            continue
        if name == '08_design' and a.no_design:
            continue
        p, d = card(name, title, lines, csecs)
        parts.append(p); total += d
        if name == '08_design':
            for p, d in stills():
                parts.append(p); total += d
            used.append('design/simulation stills (9 s)')
        if srcs:
            st = starts.get(name, 0.0)
            secs = min(cmax, duration(srcs[0]) - st)
            p, d = clip(name, srcs[0], st, secs)
            parts.append(p); total += d; used.append('%s (%.1f s)' % (os.path.basename(srcs[0]), d))
    lst = os.path.join(BUILD, 'list.txt')
    open(lst, 'w').write(''.join("file '%s'\n" % p for p in parts))
    run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', OUT])
    t = duration(OUT)
    print('clips used:', ', '.join(used) or 'none')
    print('wrote %s: %d:%04.1f' % (OUT, int(t // 60), t % 60))
    if t > LIMIT:
        print('TOO LONG (limit 2:30): shorten MAX values in PLAN or trim clips')


if __name__ == '__main__':
    main()
