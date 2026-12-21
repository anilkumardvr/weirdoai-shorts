"""Real Footage: cut the stock clips to the Telugu narration, add motion, a colour grade, English captions and the
@Weirdo_4I branding, then mux with data/mix.wav.

  python3 tools/build.py cues  [project=.]                   -> data/cues.json (soft whoosh on every cut) for tools/mix.py
  python3 tools/build.py video <out.mp4> [project=.] [--draft]
  python3 tools/build.py sheet <video.mp4> <out.jpg> [step=1]  contact sheet of a rendered video (time-stamped)

Needs data/lines.json + data/words.json (voice_te.py), data/footage.json + data/clips/ (tools/footage.py), data/mix.wav.
script.json keys used: lines[].caps (caption chunks, "*" = yellow word), lines[].en, "handle" (default @Weirdo_4I),
"cta_caption" (default "FOLLOW @Weirdo_4I"), "grade" ("warm" default · "cool" · "none").
"""
import json, math, re, subprocess, sys, tempfile
from pathlib import Path

W, H, FPS, XF = 1080, 1920, 30, 0.22          # output size, frame rate, crossfade seconds
YELLOW, WHITE, INK = '&H0000D7FF&', '&H00FFFFFF&', '&H00101010&'   # ASS colours are &HAABBGGRR


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(f'ffmpeg failed: {" ".join(cmd[:6])}...\n{r.stderr[-1500:]}')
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
def letters(s): return len(re.sub(r'[^A-Za-z0-9]', '', s)) or 1


def chunks_for(ln):
    caps = ln.get('caps')
    if caps: return [c.strip() for c in caps.split('|') if c.strip()]
    ws = (ln.get('en') or '').upper().split(); out = []
    i = 0
    while i < len(ws):
        n = 2 if len(ws) - i == 4 else min(3, len(ws) - i); out.append(' '.join(ws[i:i + n])); i += n
    return out


def caption_events(S, L, dur):
    ev = []
    for i, ln in enumerate(S['lines']):
        cs = chunks_for(ln)
        if not cs: continue
        lo, hi = L[i]['start'], L[i]['end']
        nxt = L[i + 1]['start'] if i + 1 < len(L) else dur
        wts = [max(letters(c), 7) for c in cs]; tot = sum(wts); t = lo
        for k, (c, w) in enumerate(zip(cs, wts)):
            d = (hi - lo) * w / tot
            end = t + d if k < len(cs) - 1 else min(nxt, hi + 0.6)
            ev.append((t - 0.05, max(end, t + 0.45), c)); t += d
    # no overlaps: each caption ends when the next starts
    ev.sort()
    return [(s, min(e, ev[k + 1][0]) if k + 1 < len(ev) else e, c) for k, (s, e, c) in enumerate(ev)]


def ass_time(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'


def ass_text(chunk):
    out = []
    for w in chunk.split():
        w = w.replace('{', '(').replace('}', ')')
        out.append(f'{{\\c{YELLOW}}}{w[1:]}{{\\c{WHITE}}}' if w.startswith('*') else w)
    return ' '.join(out)


def write_ass(P, S, L, dur, path):
    handle = S.get('handle', '@Weirdo_4I'); cta = S.get('cta_caption', f'FOLLOW {handle}')
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,104,{WHITE},{WHITE},{INK},&H96000000&,0,0,0,0,100,100,-1,0,1,9,5,5,70,70,0,1
Style: Handle,Inter ExtraBold,40,&H40FFFFFF&,&H40FFFFFF&,&H80000000&,&H00000000&,0,0,0,0,100,100,1,0,1,3,0,8,40,40,110,1
Style: Cta,Inter Black,92,{WHITE},{WHITE},{INK},&H96000000&,0,0,0,0,100,100,-1,0,1,9,5,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for s, e, c in caption_events(S, L, dur):
        pop = '{\\fscx78\\fscy78\\t(0,110,\\fscx104\\fscy104)\\t(110,170,\\fscx100\\fscy100)}'
        lines.append(f'Dialogue: 2,{ass_time(s)},{ass_time(e)},Cap,,0,0,0,,{{\\pos({W // 2},1390)}}{pop}{ass_text(c)}')
    lines.append(f'Dialogue: 1,{ass_time(0.6)},{ass_time(dur)},Handle,,0,0,0,,{{\\fad(400,0)}}{handle}')
    cs = max(0.0, dur - 2.6)                                         # end card: follow call-to-action
    parts = cta.split(' ', 1)
    cta_txt = f'{parts[0]}\\N{{\\c{YELLOW}}}{parts[1]}' if len(parts) == 2 else cta
    lines.append(f'Dialogue: 3,{ass_time(cs)},{ass_time(dur)},Cta,,0,0,0,,{{\\pos({W // 2},760)\\fad(250,0)\\fscx80\\fscy80\\t(0,200,\\fscx100\\fscy100)}}{cta_txt}')
    path.write_text(head + '\n'.join(lines) + '\n', encoding='utf-8')


# ---------- video ----------
def grade(S):
    g = S.get('grade', 'warm')
    if g == 'none': return 'null'
    tint = 'colorbalance=rs=0.04:gs=0.01:bs=-0.04' if g == 'warm' else 'colorbalance=rs=-0.03:bs=0.05'
    return f'eq=contrast=1.06:saturation=1.12:brightness=0.005,{tint},vignette=PI/5'


def render_segment(P, clip, d, i, out, draft):
    """one clip -> exactly d seconds of 1080x1920 @30 with a slow push-in (video) or Ken Burns (photo)"""
    src = str(P / clip['file']); n = max(1, round(d * FPS))
    zin = 'in' if i % 2 == 0 else 'out'
    if clip['kind'] == 'photo':
        # eased camera move over a still: push in, pull out, tilt up/down, pan left/right, diagonal drift
        p = f"((1-cos(PI*on/{n}))/2)"
        moves = {
            'in':    (f"1+0.18*{p}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
            'out':   (f"1.18-0.18*{p}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
            'up':    ("1.16", "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*(1-{p})"),
            'down':  ("1.16", "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*{p}"),
            'left':  ("1.16", f"(iw-iw/zoom)*(1-{p})", "ih/2-(ih/zoom/2)"),
            'right': ("1.16", f"(iw-iw/zoom)*{p}", "ih/2-(ih/zoom/2)"),
            'drift': (f"1.06+0.12*{p}", f"(iw-iw/zoom)*(0.35+0.3*{p})", f"(ih-ih/zoom)*(0.55-0.25*{p})"),
        }
        order = ['in', 'up', 'right', 'out', 'drift', 'down', 'left']
        mv = clip.get('move') or order[i % len(order)]
        z, x, y = moves.get(mv, moves['in'])
        vf = (f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
              f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={FPS}")
        cmd = ['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', src, '-vf', vf, '-frames:v', str(n)]
    else:
        info = json.loads(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', src]).stdout)
        cd = float(info['format']['duration']); ss = min(1.0, max(0.0, (cd - d) / 3)) if cd > d + 0.5 else 0.0
        z = f"1+0.06*on/{n}" if zin == 'in' else f"1.06-0.06*on/{n}"
        vf = (f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,"
              f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}")
        loop = ['-stream_loop', '-1'] if cd < d + 0.1 else []
        cmd = ['ffmpeg', '-v', 'error', '-y', *loop, '-ss', f'{ss:.2f}', '-i', src, '-an', '-vf', vf, '-frames:v', str(n)]
    cmd += ['-c:v', 'libx264', '-preset', 'ultrafast' if draft else 'veryfast', '-crf', '28' if draft else '17', '-pix_fmt', 'yuv420p', str(out)]
    run(cmd)


def video(P, out, draft=False):
    S, L, dur = load(P)
    F = {c['i']: c for c in json.loads((P / 'data/footage.json').read_text(encoding='utf-8'))}
    segs = cut_times(L, dur)
    tmp = Path(tempfile.mkdtemp(prefix='rf-'))
    files = []
    for i, (s, e) in enumerate(segs):
        d = (e - s) + (XF if i < len(segs) - 1 else 0)      # each segment overlaps the next by the crossfade
        f = tmp / f'{i:02d}.mp4'; render_segment(P, F[i], d, i, f, draft); files.append((f, d))
        print(f'segment {i:2d} {s:6.2f}-{e:6.2f} ({F[i]["kind"]})', flush=True)
    ass = tmp / 'captions.ass'; write_ass(P, S, L, dur, ass)
    # crossfade chain
    inputs, chain, last, acc = [], [], '[0:v]', 0.0
    for k, (f, d) in enumerate(files): inputs += ['-i', str(f)]
    for k in range(1, len(files)):
        acc += files[k - 1][1] - XF
        trans = 'fade' if k % 3 else 'smoothleft'
        chain.append(f'{last}[{k}:v]xfade=transition={trans}:duration={XF}:offset={acc:.3f}[x{k}]'); last = f'[x{k}]'
    fonts = str((P / 'fonts').resolve())
    chain.append(f"{last}{grade(S)},ass='{ass}':fontsdir='{fonts}',format=yuv420p[v]")
    mix = P / 'data/mix.wav'
    aud = ['-i', str(mix)] if mix.exists() else ['-f', 'lavfi', '-t', f'{dur}', '-i', 'anullsrc=r=48000:cl=stereo']
    na = len(files)
    run(['ffmpeg', '-v', 'error', '-y', *inputs, *aud, '-filter_complex', ';'.join(chain), '-map', '[v]', '-map', f'{na}:a',
         '-t', f'{dur:.3f}', '-c:v', 'libx264', '-preset', 'ultrafast' if draft else 'veryfast', '-crf', '26' if draft else '19',
         '-r', str(FPS), '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(out)])
    print(f'{out} ({dur:.2f} s, {len(files)} shots{", draft" if draft else ""})')


def cues(P):
    S, L, dur = load(P)
    cj = [{'t': 0.05, 'type': 'whoosh', 'gain': 0.5}]
    for s, _ in cut_times(L, dur)[1:]: cj.append({'t': round(max(0, s - 0.12), 3), 'type': 'whoosh', 'gain': 0.35})
    cj.append({'t': round(max(0, dur - 2.6), 3), 'type': 'pop', 'gain': 0.6})
    (P / 'data/cues.json').write_text(json.dumps({'duration': dur, 'cues': cj}, indent=1))
    print(f'data/cues.json: {len(cj)} cues')


def sheet(src, out, step=1.0):
    info = json.loads(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', src]).stdout)
    dur = float(info['format']['duration']); n = int(dur / step) + 1; cols = 6; rows = math.ceil(n / cols)
    run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf',
         f"fps=1/{step},scale=270:480,drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=22:fontcolor=white:box=1:boxcolor=black,tile={cols}x{rows}:padding=4",
         '-frames:v', '1', '-q:v', '3', out])
    print(f'{out} ({n} frames, every {step} s)')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == 'cues': cues(Path(a[1] if len(a) > 1 else '.'))
    elif a[0] == 'video':
        rest = [x for x in a[2:] if not x.startswith('--')]
        video(Path(rest[0] if rest else '.'), Path(a[1]).resolve(), '--draft' in a)
    elif a[0] == 'sheet': sheet(a[1], a[2], float(a[3]) if len(a) > 3 else 1.0)
    else: sys.exit(__doc__)
