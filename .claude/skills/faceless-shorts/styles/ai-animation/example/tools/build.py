"""AI Animation / Real Footage: cut the scenes or stock clips to the Telugu narration, add motion, a colour grade,
English captions and the channel branding from brand/brand.yaml, then mux with data/mix.wav.

  python3 tools/build.py cues  [project=.]                   -> data/cues.json (soft whoosh on every cut) for tools/mix.py
  python3 tools/build.py video <out.mp4> [project=.] [--draft]
  python3 tools/build.py sheet <video.mp4> <out.jpg> [step=1]  contact sheet of a rendered video (time-stamped)

Needs data/lines.json + data/words.json (voice_te.py), data/footage.json + data/clips/ (tools/footage.py), data/mix.wav.
script.json keys used: lines[].caps (caption chunks, "*" = highlighted word), lines[].en, "grade" ("warm" default ·
"cool" · "none").
Branding (name, handle, colours, watermark, logo, fonts, end card) comes from brand/brand.yaml, which new_video.sh copies
from the repo's config/brand.yaml together with assets/brand/* and assets/fonts/*. No brand.yaml = no channel branding.
"""

import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

W, H, FPS, XF = 1080, 1920, 30, 0.22  # output size, frame rate, crossfade seconds


def ass_color(hexrgb, alpha=0):
    """'#RRGGBB' -> ASS '&HAABBGGRR&' (alpha 0 = opaque, 255 = invisible)"""
    h = hexrgb.lstrip('#')
    return f'&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}&'.upper()


def load_brand(P):
    import os

    f = P / 'brand/brand.yaml'
    if not f.exists() and os.environ.get('BRAND_FILE'):
        f = Path(os.environ['BRAND_FILE'])
    if not f.exists():
        return None
    import yaml

    B = yaml.safe_load(f.read_text(encoding='utf-8'))
    B['_dir'] = f.parent
    return B


def asset(B, key):
    """brand image from brand.yaml video.<key>, looked up next to the project's brand.yaml"""
    rel = (B or {}).get('video', {}).get(key)
    if not rel:
        return None
    f = B['_dir'] / Path(rel).name
    return f if f.exists() else None


NEUTRAL = {'navy': '#101010', 'blue': '#00BFFF', 'gold': '#FFD700', 'white': '#FFFFFF'}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'ffmpeg failed: {" ".join(cmd[:6])}...\n{r.stderr[-1500:]}')
    return r


def load(P):
    S = json.loads((P / 'script.json').read_text(encoding='utf-8'))
    LJ = json.loads((P / 'data/lines.json').read_text(encoding='utf-8'))
    return S, LJ['lines'], float(LJ['duration'])


def cut_times(L, dur):
    """segment i shows line i: starts a hair before the line (first at 0), ends where the next one starts"""
    starts = [0.0] + [max(0.0, l['start'] - 0.08) for l in L[1:]]
    ends = starts[1:] + [dur]
    return list(zip(starts, ends))


# ---------- captions (ASS) ----------
def letters(s):
    return len(re.sub(r'[^A-Za-z0-9]', '', s)) or 1


def chunks_for(ln):
    caps = ln.get('caps')
    if caps:
        return [c.strip() for c in caps.split('|') if c.strip()]
    ws = (ln.get('en') or '').upper().split()
    out = []
    i = 0
    while i < len(ws):
        n = 2 if len(ws) - i == 4 else min(3, len(ws) - i)
        out.append(' '.join(ws[i : i + n]))
        i += n
    return out


def caption_events(S, L, dur):
    ev = []
    for i, ln in enumerate(S['lines']):
        cs = chunks_for(ln)
        if not cs:
            continue
        lo, hi = L[i]['start'], L[i]['end']
        nxt = L[i + 1]['start'] if i + 1 < len(L) else dur
        wts = [max(letters(c), 7) for c in cs]
        tot = sum(wts)
        t = lo
        for k, (c, w) in enumerate(zip(cs, wts)):
            d = (hi - lo) * w / tot
            end = t + d if k < len(cs) - 1 else min(nxt, hi + 0.6)
            ev.append((t - 0.05, max(end, t + 0.45), c))
            t += d
    # no overlaps: each caption ends when the next starts
    ev.sort()
    return [(s, min(e, ev[k + 1][0]) if k + 1 < len(ev) else e, c) for k, (s, e, c) in enumerate(ev)]


def ass_time(t):
    t = max(0, t)
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'


def ass_text(chunk, HI, TX):
    out = []
    for w in chunk.split():
        w = w.replace('{', '(').replace('}', ')')
        out.append(f'{{\\c{HI}}}{w[1:]}{{\\c{TX}}}' if w.startswith('*') else w)
    return ' '.join(out)


# ---------- "pro" captions: small sentence-case phrases, words light up as spoken, key word on a blue box ----------
PRO = dict(
    em=0.699,
    size=68,
    max_w=880,
    y=1390,
    line_h=1.32,
    max_chars=30,
    max_words=6,
    pad_x=14,
    pad_y=6,
    rise=26,
    rise_ms=260,
)  # each phrase glides up this many px while it fades in


def pro_words(P, S, L):
    """English words with times: data/words.json (spread over each Telugu line by voice_te.py), else an even split"""
    f = P / 'data/words.json'
    if f.exists():
        W = json.loads(f.read_text(encoding='utf-8'))
        if W:
            return [(w['line'], w['w'], w['s'], w['e']) for w in W]
    out = []
    for i, ln in enumerate(S['lines']):
        ws = (ln.get('en') or ln.get('text') or '').split()
        if not ws or i >= len(L):
            continue
        lo, hi = L[i]['start'], L[i]['end']
        d = (hi - lo) / len(ws)
        out += [(i, w, lo + k * d, lo + (k + 1) * d) for k, w in enumerate(ws)]
    return out


def norm(w):
    return re.sub(r'[^\w]', '', w.lower())


def pro_phrases(P, S, L):
    keys = {
        i: {norm(w[1:]) for c in chunks_for(ln) for w in c.split() if w.startswith('*')}
        for i, ln in enumerate(S['lines'])
    }
    phrases, cur = [], []
    for li, w, s0, e0 in pro_words(P, S, L):
        if cur and (
            cur[0][0] != li
            or len(' '.join([x[1] for x in cur] + [w])) > PRO['max_chars']
            or len(cur) >= PRO['max_words']
        ):
            phrases.append(cur)
            cur = []
        cur.append((li, w, s0, e0))
        if re.search(r'[.!?;:]$', w) and len(cur) >= 2:
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)
    merged = []  # no single word left hanging at the end of a line
    for ph in phrases:
        if (
            merged
            and len(ph) == 1
            and merged[-1][0][0] == ph[0][0]
            and len(' '.join(x[1] for x in merged[-1] + ph)) <= PRO['max_chars'] + 8
        ):
            merged[-1] = merged[-1] + ph
        else:
            merged.append(ph)
    return merged, keys


def pro_events(P, S, L, dur, fonts, C):
    """one ASS event per word, laid out with the real font metrics, so each word can light up on its own"""
    from PIL import ImageFont

    reg, bold = fonts / 'InterCaption-SemiBold.ttf', fonts / 'InterCaption-Bold.ttf'
    if not (reg.exists() and bold.exists()):
        return None
    k = PRO['em']  # libass sizes by the font's OS/2 win ascent+descent: em = size * upm / (winAsc + winDesc)
    fr = ImageFont.truetype(str(reg), round(PRO['size'] * k))
    fb = ImageFont.truetype(str(bold), round(PRO['size'] * k))
    sp = fr.getlength(' ')
    phrases, keys = pro_phrases(P, S, L)
    ev = []
    for n, ph in enumerate(phrases):
        start = ph[0][2] - 0.08
        nxt = phrases[n + 1][0][2] - 0.08 if n + 1 < len(phrases) else dur
        end = nxt if n + 1 < len(phrases) and phrases[n + 1][0][0] == ph[0][0] else min(ph[-1][3] + 0.5, nxt)
        end = max(end, start + 0.4)
        items = [(w, norm(w) in keys.get(li, set()), s0) for li, w, s0, e0 in ph]
        gap = PRO['pad_x'] + 6  # room for the key word's box
        items = [(w, key, (fb if key else fr).getlength(w) + (2 * gap if key else 0), s0) for w, key, s0 in items]
        rows, row, rw = [], [], 0  # wrap to rows by measured width
        for it in items:
            add = it[2] + (sp if row else 0)
            if row and rw + add > PRO['max_w']:
                rows.append(row)
                row, rw, add = [], 0, it[2]
            row.append(it)
            rw += add
        rows.append(row)
        rise = f'{PRO["rise_ms"]}'
        lh = PRO['size'] * PRO['line_h']
        top = PRO['y'] - lh * (len(rows) - 1) / 2
        t0, t1 = ass_time(start), ass_time(end)
        for r, row in enumerate(rows):
            x = W / 2 - (sum(it[2] for it in row) + sp * (len(row) - 1)) / 2
            y = top + r * lh
            for w, key, wd, s0 in row:
                on = max(0, int((s0 - start) * 1000))
                txt = w.replace('{', '(').replace('}', ')')
                if key:
                    x += gap
                    wd -= 2 * gap
                    bw, bh, rr = wd + 2 * PRO['pad_x'], PRO['size'] * 1.18 + 2 * PRO['pad_y'], 10
                    box = (
                        f'm {rr} 0 l {bw - rr:.0f} 0 b {bw:.0f} 0 {bw:.0f} 0 {bw:.0f} {rr} l {bw:.0f} {bh - rr:.0f} '
                        f'b {bw:.0f} {bh:.0f} {bw:.0f} {bh:.0f} {bw - rr:.0f} {bh:.0f} l {rr} {bh:.0f} b 0 {bh:.0f} 0 {bh:.0f} 0 {bh - rr:.0f} '
                        f'l 0 {rr} b 0 0 0 0 {rr} 0'
                    )
                    ev.append(
                        f'Dialogue: 5,{t0},{t1},ProBox,,0,0,0,,{{\\an7\\pos({x - PRO["pad_x"]:.0f},{y - bh / 2:.0f})'
                        f'\\alpha&HFF&\\clip({x - PRO["pad_x"]:.0f},{y - bh / 2:.0f},{x - PRO["pad_x"] + 1:.0f},{y + bh / 2:.0f})'
                        f'\\t({on},{on + 60},\\alpha&H0A&)\\t({on},{on + 240},0.5,\\clip({x - PRO["pad_x"]:.0f},{y - bh / 2:.0f},'
                        f'{x - PRO["pad_x"] + bw:.0f},{y + bh / 2:.0f}))\\p1}}{box}{{\\p0}}'
                    )
                    ev.append(
                        f'Dialogue: 6,{t0},{t1},ProKey,,0,0,0,,{{\\an4\\move({x:.0f},{y + PRO["rise"]:.0f},{x:.0f},{y:.0f},0,{rise})'
                        f'\\fad({rise},110)\\1a&H48&\\t({on},{on + 200},\\1a&H00&)}}{txt}'
                    )
                else:
                    ev.append(
                        f'Dialogue: 6,{t0},{t1},Pro,,0,0,0,,{{\\an4\\move({x:.0f},{y + PRO["rise"]:.0f},{x:.0f},{y:.0f},0,{rise})'
                        f'\\fad({rise},110)\\blur1.5\\1a&H48&\\3a&HB0&\\t({on},{on + 200},\\1a&H00&\\3a&H70&)}}{txt}'
                    )
                x += wd + sp + (gap if key else 0)
    return ev


def write_ass(P, S, L, dur, path, B=None):
    C = {**NEUTRAL, **((B or {}).get('colors') or {})}
    F = (B or {}).get('fonts') or {}
    V = (B or {}).get('video') or {}
    TX, HI, NV, BL = ass_color(C['white']), ass_color(C['gold']), ass_color(C['navy']), ass_color(C['blue'])
    cap_font = F.get('caption', 'Inter Black')
    te_font = F.get('telugu', 'Noto Sans Telugu')
    disp_font = F.get('telugu_display', te_font)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{cap_font},104,{TX},{TX},{NV},{ass_color(C['navy'], 0x60)},0,0,0,0,100,100,-1,0,1,9,5,5,70,70,0,1
Style: Badge,{te_font},64,{HI},{HI},{ass_color(C['navy'], 0x20)},&HFF000000&,-1,0,0,0,100,100,0,0,3,20,0,5,0,0,0,1
Style: Dim,{cap_font},10,{ass_color(C['navy'], 0x40)},{TX},{NV},&HFF000000&,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Name,{disp_font},150,{HI},{HI},{NV},&HFF000000&,0,0,0,0,100,100,0,0,1,8,0,5,0,0,0,1
Style: Handle,{cap_font},58,{TX},{TX},{NV},&HFF000000&,0,0,0,0,100,100,1,0,1,5,0,5,0,0,0,1
Style: Pro,Inter Caption SemiBold,{PRO['size']},{TX},{TX},{ass_color(C['navy'], 0x70)},{ass_color(C['navy'], 0xA0)},0,0,0,0,100,100,0,0,1,3,2,4,0,0,0,1
Style: ProKey,Inter Caption Bold,{PRO['size']},{TX},{TX},{ass_color(C['navy'], 0xFF)},&HFF000000&,-1,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1
Style: ProBox,{cap_font},10,{ass_color(C['blue'])},{ass_color(C['blue'])},&HFF000000&,&HFF000000&,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Button,{cap_font},62,{NV},{NV},{BL},&HFF000000&,0,0,0,0,100,100,2,0,3,26,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    pro = pro_events(P, S, L, dur, P / 'fonts', C) if V.get('caption_style', 'pro') == 'pro' else None
    if pro is not None:
        lines += pro
    for s, e, c in [] if pro is not None else caption_events(S, L, dur):
        pop = '{\\fscx78\\fscy78\\t(0,110,\\fscx104\\fscy104)\\t(110,170,\\fscx100\\fscy100)}'
        lines.append(
            f'Dialogue: 5,{ass_time(s)},{ass_time(e)},Cap,,0,0,0,,{{\\pos({W // 2},1390)}}{pop}{ass_text(c, HI, TX)}'
        )
    if B and V.get('intro_badge', True) and B.get('script', {}).get('hook'):  # brand hook badge, first 2.5 s
        lines.append(
            f'Dialogue: 4,{ass_time(0.15)},{ass_time(2.5)},Badge,,0,0,0,,{{\\move({W // 2},225,{W // 2},250,0,400)\\fad(400,350)}}{B["script"]["hook"]}'
        )
    if B:  # end card: name, handle, button
        cs = max(0.0, dur - float(V.get('end_card_seconds', 2.8)))
        t0, t1 = ass_time(cs), ass_time(dur)
        lines.append(
            f'Dialogue: 3,{t0},{t1},Dim,,0,0,0,,{{\\pos(0,0)\\fad(450,0)\\p1}}m 0 0 l {W} 0 {W} {H} 0 {H}{{\\p0}}'
        )
        rise = lambda y, ms=520: f'\\move({W // 2},{y + 46},{W // 2},{y},0,{ms})\\fad({ms},0)'  # glide up, no pop
        if not asset(B, 'logo'):  # the profile picture already has the name
            lines.append(f'Dialogue: 4,{t0},{t1},Name,,0,0,0,,{{{rise(900)}}}{B["name"]}')
        lines.append(f'Dialogue: 4,{ass_time(cs + 0.55)},{t1},Handle,,0,0,0,,{{{rise(1090)}}}{B["handle"]}')
        btn = V.get('end_card_button', 'SUBSCRIBE')
        lines.append(f'Dialogue: 4,{ass_time(cs + 0.8)},{t1},Button,,0,0,0,,{{{rise(1225)}}}{btn}')
    path.write_text(head + '\n'.join(lines) + '\n', encoding='utf-8')


DOODLE_ICONS = (
    'question',
    'exclaim',
    'arrow',
    'arrow-down',
    'star',
    'sparkle',
    'heart',
    'circle',
    'underline',
    'bulb',
    'spiral',
    'bubble',
    'lines',
)


def doodle_file(P, d):
    """'💡' (an emoji) or an icon name ('bulb', 'icon:bulb') -> PNG in brand/doodles/, or None"""
    d = str(d).strip()
    if not d:
        return None
    name = d[5:] if d.startswith('icon:') else d
    if name in DOODLE_ICONS:
        f = P / 'brand/doodles/icons' / f'{name}.png'
    else:
        f = P / 'brand/doodles/emoji' / ('_'.join(f'{ord(c):x}' for c in d if ord(c) != 0xFE0F) + '.png')
    return f if f.exists() else None


def doodle_overlays(P, S, L, dur, first_input):
    """small doodle icons / emojis that glide in beside the caption for their line, with a gentle bob.
    script.json lines[].doodle: "💡", "bulb", or a list of up to two. Missing files are skipped with a note."""
    inputs, steps, k = [], [], first_input
    for i, ln in enumerate(S['lines']):
        ds = ln.get('doodle')
        if not ds or i >= len(L):
            continue
        ds = ds if isinstance(ds, list) else [ds]
        for j, d in enumerate(ds[:2]):
            f = doodle_file(P, d)
            if not f:
                print(f'  doodle "{d}" (line {i}) not found: skipped')
                continue
            s0 = max(0.0, L[i]['start'] + 0.1 + j * 0.35)
            e0 = min(dur - 0.05, L[i]['end'] + 0.25)
            if e0 - s0 < 0.4:
                continue
            icon = 'doodles/icons' in str(f)
            size = 200 if icon else 185
            side = (i + j) % 2  # alternate right / left of the caption block
            x = 820 if side == 0 else 110
            y = 1150 - j * 40
            rad = -0.14 if side else 0.14
            inputs += ['-loop', '1', '-framerate', str(FPS), '-t', f'{dur:.3f}', '-i', str(f)]
            steps.append(
                (
                    f'[{k}:v]format=rgba,scale={size}:-1,rotate={rad}:c=none:ow=rotw({rad}):oh=roth({rad}),'
                    f'fade=in:st={s0:.2f}:d=0.35:alpha=1,fade=out:st={e0 - 0.25:.2f}:d=0.25:alpha=1[dd{k}]',
                    f"overlay=x={x}:y='{y}+60*exp(-7*(t-{s0:.2f}))+7*sin(2*PI*0.6*(t-{s0:.2f}))':enable='between(t,{s0:.2f},{e0:.2f})'",
                    f'[dd{k}]',
                )
            )
            k += 1
    return inputs, steps


def end_card_frames(logo, folder, seconds, C):
    """the channel's profile picture arriving: eases in from slightly small, a gold ring draws itself around it, one soft
    light sweep, then it floats gently. -> folder/%03d.png (transparent, 760x760)"""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    N, D = 760, 560  # canvas, picture diameter
    rgb = lambda h: tuple(int(h.lstrip('#')[i : i + 2], 16) for i in (0, 2, 4))
    gold, blue = rgb(C['gold']), rgb(C['blue'])
    ease = lambda t, a, b: 1 - (1 - min(1, max(0, (t - a) / (b - a)))) ** 3
    pic = Image.open(logo).convert('RGBA').resize((D, D), Image.LANCZOS)
    g = Image.new('L', (N // 4, N // 4), 0)
    q = (N - D) // 8
    ImageDraw.Draw(g).ellipse((q - 6, q - 6, N // 4 - q + 6, N // 4 - q + 6), fill=255)
    halo = g.filter(ImageFilter.GaussianBlur(11)).resize((N, N), Image.BICUBIC)
    band = Image.new('L', (D, D), 0)  # the light sweep: a slanted soft stripe
    ImageDraw.Draw(band).polygon([(D * 0.42, 0), (D * 0.56, 0), (D * 0.44, D), (D * 0.30, D)], fill=95)
    band = band.filter(ImageFilter.GaussianBlur(22))
    folder.mkdir(parents=True, exist_ok=True)
    for n in range(math.ceil(seconds * FPS) + 3):
        t = n / FPS
        show, size = ease(t, 0.05, 0.65), 0.84 + 0.16 * ease(t, 0.05, 0.95)
        fr = Image.new('RGBA', (N, N), (*blue, 0))
        glow = 0.30 * ease(t, 0.4, 1.1) * (1 + 0.22 * math.sin(2 * math.pi * 0.5 * t))
        fr.putalpha(halo.point(lambda v: int(v * glow)))
        p = pic.copy()
        sweep = (t - 1.05) / 0.85
        if 0 < sweep < 1:
            shine = Image.new('L', (D, D), 0)
            shine.paste(band, (int((sweep * 2 - 1) * D), 0))
            white = Image.new('RGBA', (D, D), (255, 255, 255, 0))
            white.putalpha(ImageChops.multiply(shine, pic.getchannel('A')))
            p = Image.alpha_composite(p, white)
        d = max(2, round(D * size))
        p = p.resize((d, d), Image.LANCZOS)
        p.putalpha(p.getchannel('A').point(lambda v: int(v * show)))
        fr.alpha_composite(p, ((N - d) // 2, (N - d) // 2))
        turn = ease(t, 0.25, 1.15)
        if turn > 0:  # the ring, drawn at double size for smooth edges
            r = d / 2 + 16
            ring = Image.new('L', (N * 2, N * 2), 0)
            ImageDraw.Draw(ring).arc(
                [N - 2 * r, N - 2 * r, N + 2 * r, N + 2 * r], -90, -90 + 360 * turn, fill=255, width=16
            )
            layer = Image.new('RGBA', (N, N), (*gold, 0))
            layer.putalpha(ring.resize((N, N), Image.LANCZOS))
            fr.alpha_composite(layer)
        fr.save(folder / f'{n:03d}.png', compress_level=1)


def brand_overlays(B, dur, first_input, tmp):
    """extra ffmpeg inputs + filter steps for the watermark (whole video) and the end-card logo"""
    V = (B or {}).get('video') or {}
    inputs, steps, k = [], [], first_input
    logo = asset(B, 'logo')
    if logo:
        cs = max(0.0, dur - float(V.get('end_card_seconds', 2.8)))
        end_card_frames(logo, tmp / 'endcard', dur - cs, {**NEUTRAL, **((B or {}).get('colors') or {})})
        inputs += ['-framerate', str(FPS), '-i', str(tmp / 'endcard' / '%03d.png')]
        steps.append(
            (
                f'[{k}:v]format=rgba,setpts=PTS+{cs:.3f}/TB[lg]',
                f"overlay=x=(W-w)/2:y='300+5*sin(2*PI*0.35*(t-{cs:.2f}))':eof_action=repeat:enable='gte(t,{cs:.2f})'",
                '[lg]',
            )
        )
        k += 1
    wm = asset(B, 'watermark')
    if wm:
        size, m, op = (
            int(V.get('watermark_width', 150)),
            int(V.get('watermark_margin', 40)),
            float(V.get('watermark_opacity', 0.8)),
        )
        pos = V.get('watermark_position', 'bottom-right')
        x = f'W-w-{m}' if 'right' in pos else str(m)
        y = f'H-h-{m}' if 'bottom' in pos else str(m)
        inputs += ['-i', str(wm)]
        steps.append(
            (f'[{k}:v]format=rgba,scale={size}:-1,colorchannelmixer=aa={op}[wm]', f'overlay=x={x}:y={y}', '[wm]')
        )
        k += 1
    return inputs, steps


# ---------- video ----------
def grade(S):
    g = S.get('grade', 'warm')
    if g == 'none':
        return 'null'
    tint = 'colorbalance=rs=0.04:gs=0.01:bs=-0.04' if g == 'warm' else 'colorbalance=rs=-0.03:bs=0.05'
    return f'eq=contrast=1.06:saturation=1.12:brightness=0.005,{tint},vignette=PI/5'


def render_segment(P, clip, d, i, out, draft):
    """one clip -> exactly d seconds of 1080x1920 @30 with a slow push-in (video) or Ken Burns (photo)"""
    src = str(P / clip['file'])
    n = max(1, round(d * FPS))
    zin = 'in' if i % 2 == 0 else 'out'
    if clip['kind'] == 'photo':
        # eased camera move over a still: push in, pull out, tilt up/down, pan left/right, diagonal drift
        p = f'((1-cos(PI*on/{n}))/2)'
        moves = {
            'in': (f'1+0.18*{p}', 'iw/2-(iw/zoom/2)', 'ih/2-(ih/zoom/2)'),
            'out': (f'1.18-0.18*{p}', 'iw/2-(iw/zoom/2)', 'ih/2-(ih/zoom/2)'),
            'up': ('1.16', 'iw/2-(iw/zoom/2)', f'(ih-ih/zoom)*(1-{p})'),
            'down': ('1.16', 'iw/2-(iw/zoom/2)', f'(ih-ih/zoom)*{p}'),
            'left': ('1.16', f'(iw-iw/zoom)*(1-{p})', 'ih/2-(ih/zoom/2)'),
            'right': ('1.16', f'(iw-iw/zoom)*{p}', 'ih/2-(ih/zoom/2)'),
            'drift': (f'1.06+0.12*{p}', f'(iw-iw/zoom)*(0.35+0.3*{p})', f'(ih-ih/zoom)*(0.55-0.25*{p})'),
        }
        order = ['in', 'up', 'right', 'out', 'drift', 'down', 'left']
        mv = clip.get('move') or order[i % len(order)]
        z, x, y = moves.get(mv, moves['in'])
        vf = (
            f'scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},'
            f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={FPS}"
        )
        cmd = ['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', src, '-vf', vf, '-frames:v', str(n)]
    else:
        info = json.loads(
            run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', src]).stdout
        )
        cd = float(info['format']['duration'])
        ss = min(1.0, max(0.0, (cd - d) / 3)) if cd > d + 0.5 else 0.0
        z = f'1+0.06*on/{n}' if zin == 'in' else f'1.06-0.06*on/{n}'
        vf = (
            f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,'
            f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}"
        )
        loop = ['-stream_loop', '-1'] if cd < d + 0.1 else []
        cmd = [
            'ffmpeg',
            '-v',
            'error',
            '-y',
            *loop,
            '-ss',
            f'{ss:.2f}',
            '-i',
            src,
            '-an',
            '-vf',
            vf,
            '-frames:v',
            str(n),
        ]
    cmd += [
        '-c:v',
        'libx264',
        '-preset',
        'ultrafast' if draft else 'veryfast',
        '-crf',
        '28' if draft else '17',
        '-pix_fmt',
        'yuv420p',
        str(out),
    ]
    run(cmd)


def video(P, out, draft=False):
    S, L, dur = load(P)
    F = {c['i']: c for c in json.loads((P / 'data/footage.json').read_text(encoding='utf-8'))}
    segs = cut_times(L, dur)
    tmp = Path(tempfile.mkdtemp(prefix='rf-'))
    files = []
    for i, (s, e) in enumerate(segs):
        d = (e - s) + (XF if i < len(segs) - 1 else 0)  # each segment overlaps the next by the crossfade
        f = tmp / f'{i:02d}.mp4'
        render_segment(P, F[i], d, i, f, draft)
        files.append((f, d))
        print(f'segment {i:2d} {s:6.2f}-{e:6.2f} ({F[i]["kind"]})', flush=True)
    B = load_brand(P)
    ass = tmp / 'captions.ass'
    write_ass(P, S, L, dur, ass, B)
    # crossfade chain
    inputs, chain, last, acc = [], [], '[0:v]', 0.0
    for k, (f, d) in enumerate(files):
        inputs += ['-i', str(f)]
    for k in range(1, len(files)):
        acc += files[k - 1][1] - XF
        trans = 'fade' if k % 3 else 'smoothleft'
        chain.append(f'{last}[{k}:v]xfade=transition={trans}:duration={XF}:offset={acc:.3f}[x{k}]')
        last = f'[x{k}]'
    fonts = str((P / 'fonts').resolve())
    mix = P / 'data/mix.wav'
    aud = ['-i', str(mix)] if mix.exists() else ['-f', 'lavfi', '-t', f'{dur}', '-i', 'anullsrc=r=48000:cl=stereo']
    na = len(files)
    dextra, dsteps = doodle_overlays(P, S, L, dur, na + 1)
    extra, steps = brand_overlays(B, dur, na + 1 + len(dsteps), tmp)
    extra, steps = dextra + extra, dsteps + steps
    chain.append(f"{last}{grade(S)},ass='{ass}':fontsdir='{fonts}':shaping=complex[c0]")
    last = '[c0]'
    for k, (prep, ov, lab) in enumerate(steps):
        chain.append(prep)
        chain.append(f'{last}{lab}{ov}[o{k}]')
        last = f'[o{k}]'
    chain.append(f'{last}format=yuv420p[v]')
    run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-y',
            *inputs,
            *aud,
            *extra,
            '-filter_complex',
            ';'.join(chain),
            '-map',
            '[v]',
            '-map',
            f'{na}:a',
            '-t',
            f'{dur:.3f}',
            '-c:v',
            'libx264',
            '-preset',
            'ultrafast' if draft else 'veryfast',
            '-crf',
            '26' if draft else '19',
            '-r',
            str(FPS),
            '-c:a',
            'aac',
            '-b:a',
            '160k',
            '-movflags',
            '+faststart',
            str(out),
        ]
    )
    print(f'{out} ({dur:.2f} s, {len(files)} shots{", draft" if draft else ""})')


def cues(P):
    S, L, dur = load(P)
    cj = [{'t': 0.05, 'type': 'whoosh', 'gain': 0.5}]
    for s, _ in cut_times(L, dur)[1:]:
        cj.append({'t': round(max(0, s - 0.12), 3), 'type': 'whoosh', 'gain': 0.35})
    B = load_brand(P)
    ec = float(((B or {}).get('video') or {}).get('end_card_seconds', 2.8))
    cj.append({'t': round(max(0, dur - ec), 3), 'type': 'whoosh', 'gain': 0.45})
    (P / 'data/cues.json').write_text(json.dumps({'duration': dur, 'cues': cj}, indent=1))
    print(f'data/cues.json: {len(cj)} cues')


def sheet(src, out, step=1.0):
    info = json.loads(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', src]).stdout)
    dur = float(info['format']['duration'])
    n = int(dur / step) + 1
    cols = 6
    rows = math.ceil(n / cols)
    run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-y',
            '-i',
            src,
            '-vf',
            f"fps=1/{step},scale=270:480,drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=22:fontcolor=white:box=1:boxcolor=black,tile={cols}x{rows}:padding=4",
            '-frames:v',
            '1',
            '-q:v',
            '3',
            out,
        ]
    )
    print(f'{out} ({n} frames, every {step} s)')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == 'cues':
        cues(Path(a[1] if len(a) > 1 else '.'))
    elif a[0] == 'video':
        rest = [x for x in a[2:] if not x.startswith('--')]
        video(Path(rest[0] if rest else '.'), Path(a[1]).resolve(), '--draft' in a)
    elif a[0] == 'sheet':
        sheet(a[1], a[2], float(a[3]) if len(a) > 3 else 1.0)
    else:
        sys.exit(__doc__)
