"""Cuts the section clips for make_video.py from our own footage (no generated footage):
  - merged.mp4: the team's phone video of the running prototype (portrait, with sound), 14 Dec 2026;
  - clips/dashboard_005528.mp4: the dashboard's own recording of the same session (screen only, no sound).
Each segment becomes 1920x1080 (portrait video on a blurred copy of itself) with a small tag saying what it is.
Segments avoid the Raspberry Pi Zero shots (not part of the working system).
    tools/pi-env/bin/python video/prepare_sections.py && tools/pi-env/bin/python video/make_video.py
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
PHONE = os.path.join(HERE, '..', 'merged.mp4')
DASH = os.path.join(HERE, 'clips', 'dashboard_005528.mp4')
OUT = os.path.join(HERE, 'clips')
TMP = os.path.join(HERE, 'build', 'seg')
FB = '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'

# section -> [(source, start s, length s, tag)]
SECTIONS = {
    '02_prototype': [(PHONE, 0.0, 9.0, 'LIVE  ·  phone video'), (PHONE, 24.0, 10.0, 'LIVE  ·  phone video')],
    '03_safety':    [(PHONE, 97.0, 6.5, 'LIVE  ·  phone video'), (PHONE, 154.0, 10.0, 'LIVE  ·  phone video'),
                     (PHONE, 125.0, 7.5, 'LIVE  ·  phone video  ·  OLED on the UNO Q')],
    '05_ai':        [(PHONE, 42.0, 22.0, 'LIVE  ·  phone video'),
                     (DASH, 483.0, 9.5, 'LIVE  ·  dashboard screen recording')],
    '06b_fall':     [(PHONE, 69.0, 24.0, 'LIVE  ·  phone video'),
                     (DASH, 688.0, 10.0, 'LIVE  ·  dashboard screen recording')],
}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('ffmpeg failed:\n' + ' '.join(cmd) + '\n' + r.stderr[-1500:])


def has_audio(f):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', f],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def segment(src, start, secs, tag, out):
    tagf = ("drawtext=fontfile=%s:text='%s':x=40:y=36:fontsize=34:fontcolor=white:box=1:boxcolor=0x0F172AC0:boxborderw=14"
            % (FB, tag))
    portrait = ("[0:v]split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=30:3,"
                "eq=brightness=-0.25[bg];[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,%s,fps=30,format=yuv420p[v]" % tagf)
    landscape = "[0:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x0F172A,%s,fps=30,format=yuv420p[v]" % tagf
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(start), '-t', str(secs), '-i', src]
    if has_audio(src):
        amap = ['-map', '0:a']
    else:
        cmd += ['-f', 'lavfi', '-t', str(secs), '-i', 'anullsrc=r=48000:cl=stereo']
        amap = ['-map', '1:a']
    fc = portrait if src == PHONE else landscape
    cmd += ['-filter_complex', fc, '-map', '[v]'] + amap + ['-c:v', 'libx264', '-crf', '20', '-preset', 'medium',
                                                             '-c:a', 'aac', '-ar', '48000', '-ac', '2', '-shortest', out]
    run(cmd)


def main():
    os.makedirs(TMP, exist_ok=True)
    for name, segs in SECTIONS.items():
        parts = []
        for i, (src, st, secs, tag) in enumerate(segs):
            p = os.path.join(TMP, '%s_%d.mp4' % (name, i))
            segment(src, st, secs, tag, p)
            parts.append(p)
        lst = os.path.join(TMP, name + '.txt')
        open(lst, 'w').write(''.join("file '%s'\n" % p for p in parts))
        out = os.path.join(OUT, name + '.mp4')
        run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out])
        print('wrote', os.path.relpath(out, HERE), '%.1f s' % sum(s[2] for s in segs))


if __name__ == '__main__':
    main()
