"""Make the cover picture (thumbnail) of a Short.

    python ci/thumbnail.py out/cover-art.png out/meta.json out/thumbnail.jpg

The first file is the drawing made for the thumbnail (or a finished video: then its best frame is used). The Telugu half
of the title goes over the lower part in two colours, with the tilted gold "Did you know?" sticker.
1080x1920 JPEG: Instagram uses it as the Reel cover; on YouTube pick it in the app (Shorts covers come from there).
"""

import io
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'ci'))
import brand  # noqa: E402

W, H = 1080, 1920


def duration(video):
    out = subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return float(out.strip())


def frame(video, t):
    png = subprocess.run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-ss',
            f'{t:.2f}',
            '-i',
            video,
            '-frames:v',
            '1',
            '-f',
            'image2pipe',
            '-c:v',
            'png',
            'pipe:1',
        ],
        capture_output=True,
        check=True,
    ).stdout
    return Image.open(io.BytesIO(png)).convert('RGB').resize((W, H))


def score(im):
    """sharp + colourful + not too dark: edges in the upper 70 % (the bottom has captions), saturation, brightness"""
    top = im.crop((int(W * 0.12), int(H * 0.12), int(W * 0.88), int(H * 0.62))).resize((228, 300))
    grey = top.convert('L')
    edges = ImageStat.Stat(grey.filter(ImageFilter.FIND_EDGES)).mean[0]
    contrast = ImageStat.Stat(grey).stddev[0]
    hsv = ImageStat.Stat(top.convert('HSV'))
    bright = hsv.mean[2]
    glare = max(0, bright - 150) * 1.2 + max(0, 60 - bright)  # blown-out light or near-black
    return edges * 1.2 + contrast * 0.8 + hsv.mean[1] * 0.15 + hsv.stddev[0] * 0.3 - glare


def clean(text):
    """the Telugu font has no emoji: anything that isn't a letter, digit or plain punctuation would print as a box"""
    return ' '.join(
        re.sub(r'[^\u0C00-\u0C7F\u200C\u200D\u2018-\u201D\u2013\u2014\u2026\u20B9\x20-\x7E]', ' ', str(text)).split()
    )


def line_times(M, d):
    """moments inside meta.json "thumb_span" ([start, end] seconds of the scene that best shows the topic), if given"""
    span = M.get('thumb_span')
    if not (isinstance(span, list) and len(span) == 2):
        return []
    try:
        a, b = max(2.7, float(span[0])), min(d - 3, float(span[1]))  # after the badge, before the end card
    except (TypeError, ValueError):
        return []
    return [a + (b - a) * f for f in (0.35, 0.5, 0.65)] if b - a > 0.6 else []


def best_frame(video, M=None):
    d = duration(video)
    times = line_times(M or {}, d) or [
        d * f for f in (0.12, 0.2, 0.28, 0.36, 0.44, 0.52, 0.6, 0.68)
    ]  # skip the opening badge and end card
    shots = [(score(im), t, im) for t in times for im in [frame(video, t)]]
    return max(shots, key=lambda s: s[0])[2]


def font(path, size):
    return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.RAQM)


def two_tone(draw, title, display, width):
    """the title on two or three even lines, as big as fits -> [(line, font), ...]"""
    words = title.split()
    best = None
    n = len(words)
    splits = [()] + [(i,) for i in range(1, n)] + [(i, j) for i in range(1, n) for j in range(i + 1, n)]
    for cuts in splits:
        lines = [' '.join(words[a:b]) for a, b in zip((0,) + cuts, cuts + (n,))]
        size = min(190, int(100 * width / max(draw.textlength(ln, font=font(display, 100)) for ln in lines)))
        size = min(size, 175 if len(lines) == 2 else 150 if len(lines) == 3 else 190)
        if best is None or size > best[0] + 12:
            best = (size, lines)  # fewer lines unless more are clearly bigger
    return [(ln, font(display, best[0])) for ln in best[1]]


def wide(source, meta, out):
    """1280x720 for a widescreen story: the drawing with its subject on the right, two to four big Telugu words on the left"""
    B = brand.load()
    M = json.loads(Path(meta).read_text(encoding='utf-8'))
    w, h = 1280, 720
    fonts = ROOT / B['fonts']['dir']
    display, bold = next(fonts.glob('Ramabhadra*.ttf')), next(fonts.glob('NotoSansTelugu-Bold*.ttf'))
    gold, navy = B['colors']['gold'], B['colors']['navy']
    im = ImageOps.fit(Image.open(source).convert('RGB'), (w, h), Image.LANCZOS)
    dark = (
        Image.linear_gradient('L')
        .rotate(90, expand=True)
        .resize((w, h))
        .point(lambda v: max(0, min(225, int(300 - v * 2.1))))
    )
    im = Image.composite(Image.new('RGB', (w, h), navy), im, dark)
    d = ImageDraw.Draw(im)
    lines = two_tone(d, clean(M.get('thumb') or M['title'].split('|')[0]), display, 640)
    size = lines[0][1].size
    pitch = int(size * 1.2)
    y = 385 - pitch * (len(lines) - 1) // 2
    for i, (line, f) in enumerate(lines):
        d.text(
            (52, y + i * pitch),
            line,
            font=f,
            fill=gold if i == len(lines) - 1 else '#FFFFFF',
            anchor='lm',
            stroke_width=10,
            stroke_fill=navy,
        )
    hook = B['script']['hook']
    bf = font(bold, 44)
    tw = int(d.textlength(hook, font=bf))
    d.rounded_rectangle((44, 40, 44 + tw + 60, 122), radius=41, fill=gold, outline=navy, width=4)
    d.text((44 + tw // 2 + 30, 78), hook, font=bf, fill=navy, anchor='mm')
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out, 'JPEG', quality=90)
    print(f'thumbnail: {out} ({len(lines)} lines at {size}px)')


def make(source, meta, out):
    """source: the drawing made for the thumbnail (.png/.jpg), or a finished video. Everything important stays inside the
    middle 3:4 part (y 240 to 1680), which is what the Instagram profile grid shows."""
    B = brand.load()
    M = json.loads(Path(meta).read_text(encoding='utf-8'))
    if M.get('wide'):
        return wide(source, meta, out)
    title = clean(M['title'].split('|')[0])
    fonts = ROOT / B['fonts']['dir']
    display, bold = next(fonts.glob('Ramabhadra*.ttf')), next(fonts.glob('NotoSansTelugu-Bold*.ttf'))
    gold, blue, navy = B['colors']['gold'], B['colors']['blue'], B['colors']['navy']

    if str(source).lower().endswith(('.png', '.jpg', '.jpeg')):
        im = Image.open(source).convert('RGB').resize((W, H), Image.LANCZOS)
    else:
        im = best_frame(source, M)
    grad = Image.linear_gradient('L').resize((W, H)).point(lambda v: 0 if v < 122 else min(255, int((v - 122) * 6.5)))
    im = Image.composite(Image.new('RGB', (W, H), navy), im, grad)
    d = ImageDraw.Draw(im)

    lines = two_tone(d, title, display, W - 110)
    size = lines[0][1].size
    pitch = int(size * 1.18)
    y = 1330 - pitch * (len(lines) - 1) // 2
    for i, (line, f) in enumerate(lines):
        d.text(
            (W // 2, y + i * pitch),
            line,
            font=f,
            fill=gold if i == len(lines) - 1 else '#FFFFFF',
            anchor='mm',
            stroke_width=13,
            stroke_fill=navy,
        )
    rule = y + pitch * (len(lines) - 1) + int(size * 0.78)
    d.rounded_rectangle((W // 2 - 300, rule, W // 2 + 300, rule + 13), radius=6, fill=blue)
    hf = font(next(iter(fonts.glob('Inter*Black*')), bold), 46)
    d.text((W // 2, rule + 72), B['handle'], font=hf, fill=blue, anchor='mm', stroke_width=4, stroke_fill=navy)

    hook = B['script']['hook']
    bf = font(bold, 60)  # the tilted "Did you know?" sticker
    tw = int(d.textlength(hook, font=bf))
    pill = Image.new('RGBA', (tw + 100, 126), (0, 0, 0, 0))
    p = ImageDraw.Draw(pill)
    p.rounded_rectangle((3, 10, tw + 96, 124), radius=57, fill=navy)
    p.rounded_rectangle((3, 1, tw + 96, 114), radius=57, fill=gold, outline=navy, width=5)
    p.text(((tw + 100) // 2, 58), hook, font=bf, fill=navy, anchor='mm')
    pill = pill.rotate(4, Image.BICUBIC, expand=True)
    im.paste(pill, (W - pill.width - 30, 200) if M.get('sticker') == 'right' else (40, 265), pill)

    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out, 'JPEG', quality=92)
    print(f'thumbnail: {out} ({len(lines)} lines at {size}px)')


if __name__ == '__main__':
    make(*sys.argv[1:4])
