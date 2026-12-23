"""Make the cover picture (thumbnail) for a finished Short.

    python ci/thumbnail.py out/short.mp4 out/meta.json out/thumbnail.jpg

Picks the clearest, most colourful frame from the middle of the video (not the end card), darkens the bottom, and
writes meta.json "thumb" (or else the Telugu half of the title) big in the brand's display font with the gold "Did you know?" badge on top.
1080x1920 JPEG: Instagram uses it as the Reel cover; on YouTube pick it in the app (Shorts covers come from there).
"""
import io
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'ci'))
import brand  # noqa: E402

W, H = 1080, 1920


def duration(video):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def frame(video, t):
    png = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', video, '-frames:v', '1', '-f', 'image2pipe',
                          '-c:v', 'png', 'pipe:1'], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert('RGB').resize((W, H))


def score(im):
    """sharp + colourful + not too dark: edges in the upper 70 % (the bottom has captions), saturation, brightness"""
    top = im.crop((int(W * .12), int(H * .12), int(W * .88), int(H * .62))).resize((228, 300))
    grey = top.convert('L')
    edges = ImageStat.Stat(grey.filter(ImageFilter.FIND_EDGES)).mean[0]
    contrast = ImageStat.Stat(grey).stddev[0]
    hsv = ImageStat.Stat(top.convert('HSV'))
    bright = hsv.mean[2]
    glare = max(0, bright - 150) * 1.2 + max(0, 60 - bright)                 # blown-out light or near-black
    return edges * 1.2 + contrast * .8 + hsv.mean[1] * .15 + hsv.stddev[0] * .3 - glare


def clean(text):
    """the Telugu font has no emoji: anything that isn't a letter, digit or plain punctuation would print as a box"""
    return ' '.join(re.sub(r"[^\u0C00-\u0C7F\u200C\u200D\u2018-\u201D\u2013\u2014\u2026\u20B9\x20-\x7E]", ' ', str(text)).split())


def line_times(M, d):
    """moments inside the scene of meta.json "thumb_line", from its [start, end] in "thumb_span" (seconds)"""
    span = M.get('thumb_span')
    if not (isinstance(span, list) and len(span) == 2): return []
    try: a, b = max(2.7, float(span[0])), min(d - 3, float(span[1]))          # after the badge, before the end card
    except (TypeError, ValueError): return []
    return [a + (b - a) * f for f in (.35, .5, .65)] if b - a > .6 else []


def best_frame(video, M=None):
    d = duration(video)
    times = line_times(M or {}, d) or [d * f for f in (.12, .2, .28, .36, .44, .52, .6, .68)]   # skip badge and end card
    shots = [(score(im), t, im) for t in times for im in [frame(video, t)]]
    return max(shots, key=lambda s: s[0])[2]


def font(path, size):
    return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.RAQM)


def wrap(draw, text, f, width):
    words, lines, cur = text.split(), [], ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if draw.textlength(test, font=f) <= width or not cur: cur = test
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def make(video, meta, out):
    B = brand.load()
    M = json.loads(Path(meta).read_text(encoding='utf-8'))
    title = clean(M.get('thumb') or '') or clean(M['title'].split('|')[0])
    fonts = ROOT / B['fonts']['dir']
    display = next(fonts.glob('Ramabhadra*.ttf'))
    bold = next(fonts.glob('NotoSansTelugu-Bold*.ttf'))
    gold, blue, navy = B['colors']['gold'], B['colors']['blue'], B['colors']['navy']

    im = best_frame(video, M)
    # navy from the bottom up to ~45 %: hides the burned-in subtitles and makes room for the title
    grad = Image.linear_gradient('L').resize((W, H)).point(lambda v: 0 if v < 105 else min(250, int((v - 105) * 2.6)))
    im = Image.composite(Image.new('RGB', (W, H), navy), im, grad)
    d = ImageDraw.Draw(im)

    size = 128
    while True:                                                             # biggest size that fits in 4 lines
        f = font(display, size)
        lines = wrap(d, title, f, W - 140)
        if len(lines) <= 4 or size <= 80: break
        size -= 8
    lh = int(size * 1.32)
    y = int(H * .84) - lh * len(lines)
    for i, line in enumerate(lines):
        colour = gold if i == len(lines) - 1 else '#FFFFFF'
        d.text((W // 2, y + i * lh), line, font=f, fill=colour, anchor='ma', stroke_width=10, stroke_fill=navy)

    badge = B['script']['hook']                                             # the "Did you know?" pill at the top
    bf = font(bold, 64)
    tw = d.textlength(badge, font=bf)
    bx, by = (W - tw) // 2 - 46, 150
    d.rounded_rectangle((bx, by, bx + tw + 92, by + 120), radius=60, fill=gold, outline=navy, width=6)
    d.text((W // 2, by + 60), badge, font=bf, fill=navy, anchor='mm')

    hf = font(next(fonts.glob('Inter*Black*')) if list(fonts.glob('Inter*Black*')) else bold, 46)                                                     # handle at the bottom
    d.text((W // 2, H - 120), B['handle'], font=hf, fill=blue, anchor='mm', stroke_width=4, stroke_fill=navy)

    logo = ROOT / B['video']['logo']
    if logo.exists():
        lg = Image.open(logo).convert('RGBA').resize((150, 150))
        im.paste(lg, (W - 190, 40), lg)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out, 'JPEG', quality=90)
    print(f'thumbnail: {out} ({len(lines)} lines at {size}px)')


if __name__ == '__main__':
    make(*sys.argv[1:4])
