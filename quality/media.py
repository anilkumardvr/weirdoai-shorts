"""What can be measured in a finished video: picture, sound, timing. FFmpeg and numpy only.

timing.json (written by the renderer next to the video) says when each line and word should be heard. Without it, an older video, the
three checks of the voice against the script are "not measured"."""

import json
import re
import subprocess as sp
from pathlib import Path

import numpy as np

from . import config


def run(*cmd):
    return sp.run([str(x) for x in cmd], capture_output=True, text=True, errors='replace')


def probe(video):
    r = run('ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', video)
    if r.returncode:
        return None
    d = json.loads(r.stdout)
    v = next((s for s in d['streams'] if s['codec_type'] == 'video'), None)
    a = next((s for s in d['streams'] if s['codec_type'] == 'audio'), None)
    if not v or not a:
        return None
    up, down = map(int, v['avg_frame_rate'].split('/'))
    return dict(
        width=v['width'],
        height=v['height'],
        fps=round(up / max(1, down), 2),
        seconds=round(float(d['format']['duration']), 2),
        apart=round(abs(float(v.get('duration') or 0) - float(a.get('duration') or 0)), 3),
        video_codec=v['codec_name'],
        audio_codec=a['codec_name'],
    )


def loudness(video):
    t = run(
        'ffmpeg', '-hide_banner', '-nostats', '-i', video, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'
    ).stderr
    t = t[t.rfind('Summary:') :]
    get = lambda p: next(iter(re.findall(p, t)), None)
    i, r, p = get(r'I:\s+(-?[\d.]+|-inf) LUFS'), get(r'LRA:\s+(-?[\d.]+) LU'), get(r'Peak:\s+(-?[\d.]+|-inf) dBFS')
    return dict(lufs=float(i or '-inf'), range=float(r or 0), peak=float(p or '-inf'))


def stuck(video):
    """seconds of black and of a picture that stands still"""
    t = run(
        'ffmpeg', '-hide_banner', '-nostats', '-i', video, '-an', '-vf',
        'fps=5,scale=180:-2,blackdetect=d=0.8:pix_th=0.06,freezedetect=n=-62dB:d=5', '-f', 'null', '-',
    ).stderr  # fmt: skip
    return dict(
        black=round(sum(map(float, re.findall(r'black_duration:([\d.]+)', t))), 2),
        frozen=round(sum(map(float, re.findall(r'freeze_duration: ([\d.]+)', t))), 2),
    )


def frame(video, at, w=270, gray=True):
    kind, n = ('gray', 1) if gray else ('rgb24', 3)
    r = sp.run(
        ['ffmpeg', '-v', 'error', '-ss', f'{at:.2f}', '-i', str(video), '-frames:v', '1', '-vf', f'scale={w}:-2', '-pix_fmt', kind,
         '-f', 'rawvideo', '-'], capture_output=True,
    )  # fmt: skip
    x = np.frombuffer(r.stdout, np.uint8)
    return x.reshape(-1, w, n).squeeze() if len(x) and len(x) % (w * n) == 0 else None


def sharp(x):
    x = x.astype(np.float32)
    return float(np.var(4 * x[1:-1, 1:-1] - x[:-2, 1:-1] - x[2:, 1:-1] - x[1:-1, :-2] - x[1:-1, 2:]))


def fingerprint(x):
    """64 bits: is the left neighbour brighter? Alike pictures have alike bits"""
    h, w = x.shape
    x = x[int(h * 0.12) : int(h * 0.62)]  # without the logo's row and the subtitles
    h = x.shape[0]
    small = np.array(
        [[x[h * r // 8 : h * (r + 1) // 8, w * c // 9 : w * (c + 1) // 9].mean() for c in range(9)] for r in range(8)]
    )
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    return f'{int("".join("1" if b else "0" for b in bits), 2):016x}'


def distance(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count('1')


def moments(seconds, timing=None):
    """one moment in the middle of every shot, or evenly spread"""
    if timing and timing.get('cuts'):
        c = [shift(x, timing) for x in timing['cuts']]
        return [(a + b) / 2 for a, b in zip(c, c[1:]) if b - a > 0.5]
    n = max(6, min(24, int(seconds // 7)))
    return [seconds * (i + 0.5) / n for i in range(n)]


def shift(t, timing):
    """the renderer's time -> the time in the finished file, where the notice stands before it (videos made before 2027-01-01 also had a logo intro in between)"""
    return t + timing.get('before', 0) + (timing.get('intro', 0) if t >= timing.get('intro_at', 1e9) - 1e-6 else 0)


def pictures(video, seconds, timing=None):
    ats = moments(seconds, timing)
    xs = [(t, frame(video, t)) for t in ats]
    xs = [(t, x) for t, x in xs if x is not None]
    marks = [fingerprint(x) for _, x in xs]
    twins = sum(1 for i, a in enumerate(marks) for b in marks[:i] if distance(a, b) <= 5)
    s = sorted(sharp(x[int(len(x) * 0.12) : int(len(x) * 0.62)]) for _, x in xs)  # the subtitles are always sharp
    return dict(
        moments=[round(t, 2) for t, _ in xs],
        sharpness=round(s[len(s) // 2], 1) if s else 0,
        dullest=round(s[0], 1) if s else 0,
        prints=marks,
        twins=twins,
    )


def sheet(video, ats, out, cell=300):
    """one picture with a frame of every shot, for the reviewer"""
    from PIL import Image

    fs = [x for x in (frame(video, t, cell, gray=False) for t in ats) if x is not None]
    if not fs:
        return None
    cols = 5 if fs[0].shape[0] > cell else 4
    h = fs[0].shape[0]
    page = Image.new('RGB', (cols * cell, h * -(-len(fs) // cols)))
    for i, x in enumerate(fs):
        page.paste(Image.fromarray(x), (i % cols * cell, i // cols * h))
    page.save(out, quality=82)
    return out


def sound(video, rate=16000):
    r = sp.run(
        ['ffmpeg', '-v', 'error', '-i', str(video), '-vn', '-ac', '1', '-ar', str(rate), '-af', 'highpass=250,lowpass=3600', '-f', 's16le', '-'],
        capture_output=True,
    )  # fmt: skip
    x = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    n = len(x) // (rate // 50)
    return 10 * np.log10(np.mean(x[: n * (rate // 50)].reshape(n, -1) ** 2, axis=1) + 1e-9)  # the level every 20 ms


def voice(video, timing):
    """does the voice come when it should, and does it stand clearly above the music?"""
    level = sound(video)
    n = len(level)
    speaks = np.zeros(n, bool)
    for a, b in timing['lines']:
        speaks[int(shift(a, timing) * 50) : int(shift(b, timing) * 50)] = True
    if speaks.sum() < 50 or (~speaks).sum() < 25:
        return None
    loud = (level > np.percentile(level[speaks], 35)).astype(np.float32) - 0.5
    want = speaks.astype(np.float32) - speaks.mean()
    lags = range(-75, 76)
    fit = [float(np.dot(loud[max(0, k) : n + min(0, k)], want[max(0, -k) : n - max(0, k)])) for k in lags]
    late = lags[int(np.argmax(fit))] / 50
    gaps = ~speaks
    gaps[:25] = gaps[-75:] = False
    speech = float(np.percentile(level[speaks], 75))
    return dict(
        late=round(late, 2), above=round(speech - float(np.median(level[gaps])), 1) if gaps.sum() > 10 else None
    )


def subtitles(timing, lines):
    """is every line there, in its order, and does every word of it have its own moment?"""
    text = timing.get('text') or []
    said = iter(config.plain(x) for x in text)
    same = (
        all(x in said for x in lines) and len(text) - len(lines) <= 2
    )  # besides the script only the subscribe line and the goodbye
    words = timing.get('words') or []
    timed = [w for w in words if w]
    right = sum(
        1 for w, x in zip(words, text) if w and len(w) == len(config.plain(x).split()) and all(p[1] >= p[0] for p in w)
    )
    order = all(a[1] <= b[0] + 0.05 for a, b in zip(timing['lines'], timing['lines'][1:]))
    pace = [len(config.plain(x)) / max(0.2, b - a) for x, (a, b) in zip(text, timing['lines'])]
    return dict(
        same=same,
        timed=round(right / max(1, len(text)), 3),
        lines_with_words=len(timed),
        in_order=order,
        slowest=round(min(pace), 1) if pace else 0,
        fastest=round(max(pace), 1) if pace else 0,
    )


def measure(video, story=None, timing=None):
    p = probe(video)
    if not p:
        return dict(broken=True)
    m = dict(broken=False, **p, **loudness(video), **stuck(video), pictures=pictures(video, p['seconds'], timing))
    m['voice'] = voice(video, timing) if timing else None
    m['subtitles'] = subtitles(timing, story['lines']) if timing and story else None
    return m


def timing_of(video):
    f = Path(video).with_name('timing.json')
    return json.loads(f.read_text(encoding='utf-8')) if f.is_file() else None
