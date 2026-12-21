"""Generate one animated-film-style scene image per script line with fal.ai.  -> data/clips/NN.png, data/footage.json

  python3 tools/scenes.py [project=.]             needs FAL_KEY in the environment
  python3 tools/scenes.py . --only 3 5            re-draw lines 3 and 5 (after you change their "scene")
  python3 tools/scenes.py . --cost                images and rough cost, no API calls

script.json:
  "art_style": "<one style sentence used for EVERY scene>"   (default: STYLE below)
  "characters": {"shah jahan": "<fixed look>", ...}          pasted into any scene that names that character
  "image_model": "fal-ai/flux/dev"                           any fal text-to-image model id
  lines[].scene: "<what this shot shows: subject, action, place, camera angle, light, mood>"
The same seed is used for every scene of a video, which keeps the look and the characters closer together.
"""
import argparse, hashlib, json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path

STYLE = ("3D animated feature film still in the style of a modern Pixar or DreamWorks movie, expressive stylised "
         "characters with big eyes, soft cinematic lighting, rich saturated colours, detailed environment, shallow depth "
         "of field, vertical 9:16 composition with the subject in the centre and empty space at the bottom third")
NEG = "no text, no letters, no captions, no watermark, no logo, no frame, no split screen"
UA = {'User-Agent': 'faceless-shorts/1.0', 'Content-Type': 'application/json'}
W, H = 864, 1536            # 9:16, multiples of 16; build.py scales it up to 1080x1920
PRICE = {'fal-ai/flux/schnell': 0.003, 'fal-ai/flux/dev': 0.025}


def key():
    k = os.environ.get('FAL_KEY', '').strip()
    if not k: sys.exit('FAL_KEY is not set (https://fal.ai/dashboard/keys)')
    return k


def post(model, body):
    req = urllib.request.Request(f'https://fal.run/{model}', data=json.dumps(body).encode(),
                                 headers={**UA, 'Authorization': f'Key {key()}'}, method='POST')
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read().decode('utf-8', 'replace')[:400]
            if e.code in (429, 500, 502, 503, 504) and attempt < 3: time.sleep(8 * (attempt + 1)); continue
            sys.exit(f'fal.ai {e.code} on {model}: {msg}')
        except urllib.error.URLError as e:
            if attempt < 3: time.sleep(8); continue
            sys.exit(f'fal.ai unreachable: {e}')


def download(url, dest):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA['User-Agent']}), timeout=300) as r:
        dest.write_bytes(r.read())


def prompt_for(S, ln):
    scene = ln.get('scene') or ln.get('en', '')
    chars = S.get('characters', {})
    extra = [f'{name}: {look}' for name, look in chars.items() if re.search(re.escape(name), scene, re.I)]
    return f"{scene}. {' '.join(extra)} {S.get('art_style', STYLE)}. {NEG}".replace('  ', ' ').strip()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('project', nargs='?', default='.')
    ap.add_argument('--only', type=int, nargs='*'); ap.add_argument('--cost', action='store_true')
    a = ap.parse_args()
    P = Path(a.project); S = json.loads((P / 'script.json').read_text(encoding='utf-8'))
    model = S.get('image_model', 'fal-ai/flux/dev')
    todo = [i for i in range(len(S['lines'])) if a.only is None or i in a.only]
    if a.cost:
        print(f'{len(todo)} images with {model} ≈ ${len(todo) * PRICE.get(model, 0.03):.2f}'); return
    seed = int(hashlib.sha1((S.get('title', '') + model).encode()).hexdigest()[:8], 16) % 2_000_000_000
    out = P / 'data/clips'; out.mkdir(parents=True, exist_ok=True)
    fj = P / 'data/footage.json'
    old = {c['i']: c for c in json.loads(fj.read_text(encoding='utf-8'))} if fj.exists() else {}
    items = []
    for i, ln in enumerate(S['lines']):
        if i not in todo and i in old: items.append(old[i]); continue
        pr = prompt_for(S, ln)
        body = {'prompt': pr, 'image_size': {'width': W, 'height': H}, 'num_images': 1, 'seed': seed + (i if a.only else 0),
                'enable_safety_checker': True, 'output_format': 'png'}
        res = post(model, body)
        imgs = res.get('images') or []
        if not imgs: sys.exit(f'line {i}: no image returned ({str(res)[:200]})')
        dest = out / f'{i:02d}.png'; download(imgs[0]['url'], dest)
        items.append({'i': i, 'kind': 'photo', 'source': 'fal', 'model': model, 'file': str(dest.relative_to(P)),
                      'id': f'scene-{i}', 'prompt': pr, 'move': ln.get('move'), 'author': '', 'url': ''})
        print(f'{i:2d} {dest.name}  {ln.get("scene", "")[:90]}', flush=True)
    fj.write_text(json.dumps(items, indent=1, ensure_ascii=False))
    print(f'data/footage.json: {len(items)} scenes ({model}, seed {seed})')


if __name__ == '__main__':
    main()
