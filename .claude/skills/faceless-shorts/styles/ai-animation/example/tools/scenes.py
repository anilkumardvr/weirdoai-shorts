"""Generate one animated-film-style scene image per script line.  -> data/clips/NN.png, data/footage.json

  python3 tools/scenes.py [project=.]

Image sources, tried in this order (when one runs out or fails, the remaining scenes come from the next):
  CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_TOKEN  -> Cloudflare Workers AI, Flux 1 Schnell (FREE: 10,000 neurons/day,
                                                    about 23 scenes a day at 8 steps: ~430 neurons each at 864x1536)
  Pollinations (no key needed; POLLINATIONS_API_KEY optional for higher limits)  -> FLUX, free, ~1 image / 16 s
  FAL_KEY                                       -> fal.ai (paid, sharper models; "image_model" picks one)
  POLLINATIONS=on adds the (softer) Pollinations fallback; it is off by default.
  python3 tools/scenes.py . --only 3 5            re-draw lines 3 and 5 (after you change their "scene")
  python3 tools/scenes.py . --cost                images and rough cost, no API calls

script.json:
  "art_style": "<one style sentence used for EVERY scene>"   (default: the look below)
Look (when script.json has no art_style): env ART_STYLE, else video.art_style in brand/brand.yaml, else "pixar".
  Presets: "pixar" (3D animated feature film) · "anime" (2D cel-shaded anime) · or any full style sentence.
  "characters": {"shah jahan": "<fixed look>", ...}          pasted into any scene that names that character
  "image_model": "fal-ai/flux/dev"                           fal only: any fal text-to-image model id
  lines[].scene: "<what this shot shows: subject, action, place, camera angle, light, mood>"
The same seed is used for every scene of a video, which keeps the look and the characters closer together.
"""

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

STYLE = (
    '3D animated feature film still in the style of a modern Pixar or DreamWorks movie, expressive stylised '
    'characters with big eyes, soft cinematic lighting, rich saturated colours, detailed environment, shallow depth '
    'of field, vertical 9:16 composition with the subject in the centre and empty space at the bottom third'
)
LOOKS = {
    'pixar': STYLE,
    'anime': (
        '2D cel-shaded anime illustration, hand-drawn look with clean confident line art, flat cel shading with soft '
        'gradient highlights, vibrant colours, expressive characters with large eyes, beautifully painted detailed '
        'background, cinematic lighting, high quality animation key frame, vertical 9:16 composition with the subject '
        'in the centre and empty space at the bottom third'
    ),
    # retro storybook animation: painterly 2D characters in a softly lit, almost 3D painted world (warm sunbeams,
    # dappled lattice shadows), with a locked palette so every scene of every video matches
    'storybook': (
        'retro hand-painted 2D animated film still, mid-century storybook illustration style, characters with simple '
        'bold shapes, rounded noses and expressive faces drawn with thin warm outlines, painterly gouache texture, '
        'deep three-dimensional painted background with strong perspective, warm golden sunbeams streaming through '
        'tall arched windows, dappled patterned light and long soft shadows on the floor, floating dust in the light, '
        'limited harmonious palette of terracotta red, saffron yellow, indigo blue and warm cream with deep blue '
        'shadows, cinematic wide composition, vertical 9:16 with the subject in the centre and empty space at the '
        'bottom third'
    ),
}
# compact versions for Pollinations, which only reads the start of a long prompt (a long look pushed every scene
# out of it, so all images came out the same): scene first, then one of these
SHORT_LOOKS = {
    'pixar': '3D Pixar-style animated film still, expressive characters, soft cinematic light, rich colours',
    'anime': '2D cel-shaded anime key frame, clean line art, vibrant colours, painted background, cinematic light',
    'storybook': (
        'retro hand-painted 2D storybook animation still, simple bold character shapes, gouache texture, warm '
        'golden sunbeams and dappled shadows, terracotta, saffron, indigo and cream palette'
    ),
}
NEG = 'no text, no letters, no captions, no watermark, no logo, no frame, no split screen'
UA = {'User-Agent': 'faceless-shorts/1.0', 'Content-Type': 'application/json'}
W, H = 864, 1536  # 9:16, multiples of 16; build.py scales it up to 1080x1920
LOOK = STYLE
PRICE = {'fal-ai/flux/schnell': 0.003, 'fal-ai/flux/dev': 0.025}


CF_MODEL = '@cf/black-forest-labs/flux-1-schnell'


class Unavailable(Exception):
    """this image source can't make more images right now (daily limit, outage): use the next one"""


def sources():
    out = []
    if os.environ.get('CLOUDFLARE_ACCOUNT_ID', '').strip() and os.environ.get('CLOUDFLARE_API_TOKEN', '').strip():
        out.append('cloudflare')
    # Pollinations' free images are much softer than Cloudflare's: only when asked for (POLLINATIONS=on)
    if os.environ.get('POLLINATIONS', '').strip().lower() in ('on', '1', 'true'):
        out.append('pollinations')
    if os.environ.get('FAL_KEY', '').strip():
        out.append('fal')
    if not out:
        sys.exit(
            'No image source: set CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_TOKEN (free) or FAL_KEY, or allow Pollinations'
        )
    return out


def source():
    return sources()[0]


POLL_LAST = [0.0]


def unbrand(data):
    """keyless Pollinations stamps a small "pollinations.ai" mark in the bottom-left corner: crop the bottom 5 % off
    and scale back to W x H (the scene keeps its framing; the bottom third is empty by design anyway)"""
    try:
        import io

        from PIL import Image

        im = Image.open(io.BytesIO(data)).convert('RGB')
        w, h = im.size
        im = im.crop((int(w * 0.03), 0, w - int(w * 0.03), int(h * 0.95))).resize((W, H), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, 'JPEG', quality=93)
        return b.getvalue()
    except Exception:
        return data


def pollinations(prompt, seed):
    """FLUX on Pollinations -> raw image bytes. Keyless: 1 image per 45 s per IP (Dec 2026), so calls are spaced out."""
    keyed = os.environ.get('POLLINATIONS_API_KEY', '').strip()
    base = os.environ.get('POLLINATIONS_URL') or (
        'https://gen.pollinations.ai/image' if keyed else 'https://image.pollinations.ai/prompt'
    )
    q = urllib.parse.urlencode(
        {
            'width': W,
            'height': H,
            'seed': seed,
            'model': 'flux',
            'nologo': 'true',
            'private': 'true',
            'referrer': 'meeku-telusa-shorts',
        }
    )
    url = f'{base}/{urllib.parse.quote(prompt[:1800], safe="")}?{q}'
    hdr = {'User-Agent': UA['User-Agent'], **({'Authorization': f'Bearer {keyed}'} if keyed else {})}
    gap = float(os.environ.get('POLLINATIONS_GAP', '3' if keyed else '47'))
    last = ''
    for attempt in range(5):
        wait = POLL_LAST[0] + gap - time.time()
        if wait > 0:
            time.sleep(wait)
        POLL_LAST[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=240) as r:
                data, ctype = r.read(), r.headers.get('Content-Type', '')
            if ctype.startswith('image/') and len(data) > 20000:
                return unbrand(data)
            last = f'not an image ({ctype}, {len(data)} bytes)'
        except urllib.error.HTTPError as e:
            last = f'{e.code}: ' + e.read().decode('utf-8', 'replace')[:200]
            if e.code in (402, 429) and re.search(r'second|rate|wait|slow|queue', last, re.I):
                time.sleep(gap + 5)
                continue  # rate limit, not a payment wall: wait and retry
            if e.code in (401, 402, 403):
                raise Unavailable(f'Pollinations refused: {last}')
        except (urllib.error.URLError, TimeoutError) as e:
            last = str(e)
        time.sleep(10 * (attempt + 1))
    raise Unavailable(f'Pollinations failed: {last}')


def key():
    return os.environ.get('FAL_KEY', '').strip()


def cloudflare(prompt, seed):
    """Flux 1 Schnell on Workers AI -> raw image bytes. Tries width/height + seed, then seed only, then the prompt alone."""
    acct = os.environ['CLOUDFLARE_ACCOUNT_ID'].strip()
    url = f'https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{CF_MODEL}'
    hdr = {**UA, 'Authorization': f'Bearer {os.environ["CLOUDFLARE_API_TOKEN"].strip()}'}
    bodies = [
        {'prompt': prompt[:2048], 'steps': 8, 'seed': seed, 'width': W, 'height': H},
        {'prompt': prompt[:2048], 'steps': 8, 'seed': seed},
        {'prompt': prompt[:2048], 'steps': 4},
    ]  # some accounts refuse seed/size: plain request last
    last = ''
    for body in bodies:
        for attempt in range(4):
            req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=hdr, method='POST')
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    res = json.loads(r.read())
                img = (res.get('result') or {}).get('image')
                if img:
                    return base64.b64decode(img)
                last = str(res)[:300]
                break
            except urllib.error.HTTPError as e:
                last = f'{e.code}: ' + e.read().decode('utf-8', 'replace')[:300]
                if e.code == 429 and 'neuron' in last.lower():
                    raise Unavailable(f'Cloudflare free daily limit reached ({last})')
                if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                    time.sleep(8 * (attempt + 1))
                    continue
                if e.code in (401, 403):
                    raise Unavailable(f'Cloudflare refused the token ({last}): it needs the "Workers AI" permission')
                break
            except urllib.error.URLError as e:
                last = str(e)
                if attempt < 3:
                    time.sleep(8)
                    continue
                break
    raise Unavailable(f'Cloudflare Workers AI failed: {last}')


def trim_bars(src):
    """the model sometimes paints cinema-style black bars at the top and bottom: cut them off, or a pull-out shows them"""
    try:
        import io

        from PIL import Image, ImageStat

        im = Image.open(io.BytesIO(Path(src).read_bytes())).convert('RGB')
    except Exception:
        return False
    w, h = im.size
    g = im.convert('L')
    lit = [ImageStat.Stat(g.crop((0, y, w, y + 1))).mean[0] for y in range(h)]

    def bar(rows):
        n = next((k for k, v in enumerate(rows) if v > 10), h)
        inside = rows[n + 3 : n + 9]
        return (
            n if h * 0.01 <= n <= h * 0.2 and inside and sum(inside) / len(inside) > 18 else 0
        )  # a hard edge, not a dark sky

    a, b = bar(lit), bar(lit[::-1])
    if not (a and b):
        return False
    im.crop((0, a + 3, w, h - b - 3)).save(src, 'PNG')
    print(f'   cut black bars ({a} + {b} px)', flush=True)
    return True


def to_vertical(src, dest):
    """any size/aspect -> 1080x1920 PNG: centre crop to 9:16, Lanczos scale, light sharpen"""
    r = subprocess.run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-y',
            '-i',
            str(src),
            '-vf',
            "crop='min(iw,ih*9/16)':'min(ih,iw*16/9)',scale=1080:1920:flags=lanczos,unsharp=5:5:0.6",
            '-frames:v',
            '1',
            str(dest),
        ],
        capture_output=True,
        text=True,
    )
    if r.returncode:
        sys.exit(f'could not convert {src}: {r.stderr[-300:]}')


def post(model, body):
    req = urllib.request.Request(
        f'https://fal.run/{model}',
        data=json.dumps(body).encode(),
        headers={**UA, 'Authorization': f'Key {key()}'},
        method='POST',
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read().decode('utf-8', 'replace')[:400]
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(8 * (attempt + 1))
                continue
            sys.exit(f'fal.ai {e.code} on {model}: {msg}')
        except urllib.error.URLError as e:
            if attempt < 3:
                time.sleep(8)
                continue
            sys.exit(f'fal.ai unreachable: {e}')


def download(url, dest):
    with urllib.request.urlopen(
        urllib.request.Request(url, headers={'User-Agent': UA['User-Agent']}), timeout=300
    ) as r:
        dest.write_bytes(r.read())


def short_look(S):
    if S.get('art_style'):
        return S['art_style'][:220]
    name = next((k for k, v in LOOKS.items() if v == LOOK), None)
    return SHORT_LOOKS.get(name, LOOK[:220])


def prompt_for(S, ln, compact=False):
    scene = ln.get('scene') or ln.get('en', '')
    chars = S.get('characters', {})
    extra = [f'{name}: {look}' for name, look in chars.items() if re.search(re.escape(name), scene, re.I)]
    if compact:
        p = f'{scene}. {" ".join(extra)}'[:520].rstrip(' .,')
        return f'{p}. {short_look(S)}, vertical, no text'
    # the same order the sharp chewing-gum video was drawn with: scene, characters, look, negatives
    return f'{scene}. {" ".join(extra)} {S.get("art_style") or LOOK}. {NEG}'.replace('  ', ' ').strip()


def pick_look(P):
    want = os.environ.get('ART_STYLE', '').strip()
    if not want or want in ('brand default', 'default'):
        f = P / 'brand/brand.yaml'
        if f.exists():
            try:
                import yaml

                want = str(
                    ((yaml.safe_load(f.read_text(encoding='utf-8')) or {}).get('video') or {}).get('art_style') or ''
                )
            except Exception:
                want = ''
    return LOOKS.get(want.lower(), want) if want else STYLE


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?', default='.')
    ap.add_argument('--only', type=int, nargs='*')
    ap.add_argument('--cost', action='store_true')
    a = ap.parse_args()
    P = Path(a.project)
    S = json.loads((P / 'script.json').read_text(encoding='utf-8'))
    global LOOK
    LOOK = pick_look(P)
    if not S.get('art_style'):
        print('look:', next((k for k, v in LOOKS.items() if v == LOOK), 'custom'))
    chain = sources()
    src = chain[0]
    MODELS = {
        'cloudflare': CF_MODEL,
        'pollinations': 'pollinations/flux',
        'fal': S.get('image_model', 'fal-ai/flux/dev'),
    }
    model = MODELS[src]
    todo = [i for i in range(len(S['lines'])) if a.only is None or i in a.only]
    if a.cost:
        if src == 'cloudflare':
            print(
                f'{len(todo)} images with {model} on Cloudflare: free (about {len(todo) * 215} of 10,000 daily neurons)'
                + (f'; if that runs out: {", ".join(chain[1:])}' if chain[1:] else '')
            )
        elif src == 'pollinations':
            print(f'{len(todo)} images on Pollinations: free, about {len(todo) * 47 // 60 + 1} min')
        else:
            print(f'{len(todo)} images with {model} ≈ ${len(todo) * PRICE.get(model, 0.03):.2f}')
        return
    seed = int(hashlib.sha1((S.get('title', '') + model).encode()).hexdigest()[:8], 16) % 2_000_000_000
    out = P / 'data/clips'
    out.mkdir(parents=True, exist_ok=True)
    fj = P / 'data/footage.json'
    old = {c['i']: c for c in json.loads(fj.read_text(encoding='utf-8'))} if fj.exists() else {}
    items = []
    for i, ln in enumerate(S['lines']):
        if i not in todo and i in old:
            items.append(old[i])
            continue
        pr = prompt_for(S, ln)
        sd = seed + (i if a.only else 0)
        raw = out / f'{i:02d}.raw'
        while True:
            try:
                if src == 'cloudflare':
                    raw.write_bytes(cloudflare(pr, sd))
                elif src == 'pollinations':
                    raw.write_bytes(pollinations(prompt_for(S, ln, compact=True), sd + i))
                else:
                    body = {
                        'prompt': pr,
                        'image_size': {'width': W, 'height': H},
                        'num_images': 1,
                        'seed': sd,
                        'enable_safety_checker': True,
                        'output_format': 'png',
                    }
                    res = post(MODELS['fal'], body)
                    imgs = res.get('images') or []
                    if not imgs:
                        raise Unavailable(f'fal returned no image ({str(res)[:200]})')
                    download(imgs[0]['url'], raw)
                break
            except Unavailable as e:
                k = chain.index(src)
                if k + 1 >= len(chain):
                    fj.write_text(json.dumps(items, indent=1, ensure_ascii=False))
                    sys.exit(
                        f'ALL IMAGE SOURCES FAILED at line {i} ({e}). Scenes done so far are saved; '
                        'per CLAUDE.md switch this video to the real-footage style.'
                    )
                src = chain[k + 1]
                model = MODELS[src]
                print(f'!! {e}\n!! switching to {src} for the remaining scenes', flush=True)
        dest = out / f'{i:02d}.png'
        trim_bars(raw)
        to_vertical(raw, dest)
        raw.unlink()
        items.append(
            {
                'i': i,
                'kind': 'photo',
                'source': src,
                'model': model,
                'file': str(dest.relative_to(P)),
                'id': f'scene-{i}',
                'prompt': pr,
                'move': ln.get('move'),
                'author': '',
                'url': '',
            }
        )
        print(f'{i:2d} {dest.name}  {ln.get("scene", "")[:90]}', flush=True)
    fj.write_text(json.dumps(items, indent=1, ensure_ascii=False))
    print(f'data/footage.json: {len(items)} scenes ({model}, seed {seed})')


if __name__ == '__main__':
    main()
