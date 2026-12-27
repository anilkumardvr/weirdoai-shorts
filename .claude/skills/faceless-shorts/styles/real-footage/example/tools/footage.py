"""Find and download one real stock clip (or photo) per script line from Pixabay or Pexels.  -> data/clips/, data/footage.json

  python3 tools/footage.py [project=.]            needs PIXABAY_API_KEY (or PEXELS_API_KEY) in the environment
  python3 tools/footage.py . --only 3 5           re-pick lines 3 and 5 (after you change their "search")

Per line in script.json:
  "search": "taj mahal aerial"            English search words for the picture (or a list: tried in order)
  "photo": true                           use a photo with a slow Ken Burns move instead of a video clip
Lines are timed by data/lines.json (run voice_te.py first), so each clip is long enough for its line.
Clips are picked vertical first (9:16), then horizontal (centre-cropped later). The same clip is never used twice.
Both libraries are free for commercial use; credit "Footage: Pixabay" (or Pexels) in the description (authors in footage.json).
Pixabay asks API users to cache results and not mass-download: one search per line (plus fallbacks) is fine.
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = 'https://api.pexels.com'
PIXABAY = 'https://pixabay.com/api'
UA = {'User-Agent': 'faceless-shorts/1.0'}


def provider():
    if os.environ.get('PIXABAY_API_KEY', '').strip():
        return 'pixabay'
    if os.environ.get('PEXELS_API_KEY', '').strip():
        return 'pexels'
    sys.exit('No footage key: set PIXABAY_API_KEY (free: https://pixabay.com/api/docs/) or PEXELS_API_KEY')


def key():
    return os.environ.get('PEXELS_API_KEY', '').strip()


def get(path, **q):
    if path.startswith('pixabay'):
        url = f'{PIXABAY}{path[len("pixabay") :]}?{urllib.parse.urlencode({"key": os.environ["PIXABAY_API_KEY"].strip(), **q})}'
        hdr = UA
    else:
        url = f'{API}{path}?{urllib.parse.urlencode(q)}'
        hdr = {'Authorization': key(), **UA}
    for attempt in range(3):
        req = urllib.request.Request(url, headers=hdr)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(5 * (attempt + 1))
                continue
            sys.exit(
                f'{"Pixabay" if path.startswith("pixabay") else "Pexels"} {e.code} on {path.split("?")[0]}: {e.read().decode("utf-8", "replace")[:300]}'
            )
    sys.exit(f'footage API kept failing on {path}')


def download(url, dest):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)


def best_file(video, portrait):
    """the video file closest to 1080x1920 (portrait) or 1920 wide (landscape), never above 4K"""
    files = [
        f
        for f in video.get('video_files', [])
        if f.get('width')
        and f.get('height')
        and f.get('link')
        and f.get('file_type', 'video/mp4') == 'video/mp4'
        and max(f['width'], f['height']) <= 3840
    ]
    if portrait:
        files = [f for f in files if f['height'] > f['width']]
    if not files:
        return None
    target = 1920
    return min(files, key=lambda f: (abs(max(f['width'], f['height']) - target), -f['height']))


def pick_video(queries, need, used):
    for q in queries:
        for orient in ('portrait', 'landscape'):
            res = get('/videos/search', query=q, orientation=orient, size='medium', per_page=20)
            cands = [
                v for v in res.get('videos', []) if v['id'] not in used and v.get('duration', 0) >= min(need + 0.3, 12)
            ]
            cands.sort(key=lambda v: (v.get('duration', 0) < need + 0.3, abs(v.get('duration', 0) - max(need + 2, 6))))
            for v in cands:
                f = best_file(v, orient == 'portrait')
                if f:
                    return v, f, q, orient
    return None


def pick_video_pixabay(queries, need, used):
    for q in queries:
        res = get('pixabay/videos/', q=q[:100], video_type='film', safesearch='true', per_page=30, min_width=720)
        cands = []
        for v in res.get('hits', []):
            if v['id'] in used:
                continue
            sizes = [v['videos'].get(k) for k in ('medium', 'large', 'small')]
            sizes = [f for f in sizes if f and f.get('url') and f.get('width') and max(f['width'], f['height']) <= 3840]
            if not sizes:
                continue
            vert = [f for f in sizes if f['height'] > f['width']]
            f = min(vert or sizes, key=lambda f: abs(max(f['width'], f['height']) - 1920))
            long_enough = v.get('duration', 0) >= min(need + 0.3, 12)
            cands.append((not vert, not long_enough, abs(v.get('duration', 0) - max(need + 2, 6)), v, f))
        cands.sort(key=lambda c: c[:3])
        if cands:
            _, _, _, v, f = cands[0]
            return (
                {
                    'id': v['id'],
                    'duration': v.get('duration'),
                    'url': v.get('pageURL', ''),
                    'user': {'name': v.get('user', '')},
                },
                {'link': f['url'], 'width': f['width'], 'height': f['height']},
                q,
                'portrait' if f['height'] > f['width'] else 'landscape',
            )
    return None


def pick_photo_pixabay(queries, used):
    for q in queries:
        for orient in ('vertical', 'horizontal'):
            res = get(
                'pixabay/',
                q=q[:100],
                image_type='photo',
                orientation=orient,
                safesearch='true',
                per_page=30,
                min_height=1000,
            )
            for p in res.get('hits', []):
                if p['id'] not in used:
                    return (
                        {
                            'id': p['id'],
                            'photographer': p.get('user', ''),
                            'url': p.get('pageURL', ''),
                            'src': {'large2x': p.get('fullHDURL') or p.get('largeImageURL')},
                        },
                        q,
                        'portrait' if orient == 'vertical' else 'landscape',
                    )
    return None


def pick_photo(queries, used):
    for q in queries:
        for orient in ('portrait', 'landscape'):
            res = get('/v1/search', query=q, orientation=orient, size='large', per_page=20)
            for p in res.get('photos', []):
                if p['id'] not in used:
                    return p, q, orient
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?', default='.')
    ap.add_argument('--only', type=int, nargs='*')
    a = ap.parse_args()
    src = provider()
    print(f'footage source: {src}')
    P = Path(a.project)
    S = json.loads((P / 'script.json').read_text(encoding='utf-8'))
    L = json.loads((P / 'data/lines.json').read_text(encoding='utf-8'))['lines']
    out_dir = P / 'data/clips'
    out_dir.mkdir(parents=True, exist_ok=True)
    fj = P / 'data/footage.json'
    old = {c['i']: c for c in json.loads(fj.read_text(encoding='utf-8'))} if fj.exists() else {}
    items, used = [], {c['id'] for i, c in old.items() if a.only and i not in a.only}
    for i, ln in enumerate(S['lines']):
        if a.only is not None and i not in a.only and i in old:
            items.append(old[i])
            continue
        nxt = L[i + 1]['start'] if i + 1 < len(L) else json.loads((P / 'data/lines.json').read_text())['duration']
        need = max(1.5, nxt - (L[i]['start'] if i else 0)) + 0.4
        qs = ln.get('search') or ln.get('en') or S.get('title', '')
        queries = qs if isinstance(qs, list) else [qs]
        queries += [w for w in [S.get('fallback_search')] if w]
        got = None
        pv, pp = (pick_video_pixabay, pick_photo_pixabay) if src == 'pixabay' else (pick_video, pick_photo)
        if not ln.get('photo'):
            v = pv(queries, need, used)
            if v:
                vid, f, q, orient = v
                dest = out_dir / f'{i:02d}.mp4'
                download(f['link'], dest)
                got = {
                    'i': i,
                    'kind': 'video',
                    'source': src,
                    'file': str(dest.relative_to(P)),
                    'id': vid['id'],
                    'query': q,
                    'orientation': orient,
                    'w': f['width'],
                    'h': f['height'],
                    'duration': vid.get('duration'),
                    'need': round(need, 2),
                    'author': (vid.get('user') or {}).get('name', ''),
                    'url': vid.get('url', ''),
                }
        if not got:
            p = pp(queries, used)
            if not p:
                sys.exit(f'line {i}: nothing on {src} for {queries}; change its "search"')
            ph, q, orient = p
            dest = out_dir / f'{i:02d}.jpg'
            download(ph['src'].get('large2x') or ph['src']['original'], dest)
            got = {
                'i': i,
                'kind': 'photo',
                'source': src,
                'file': str(dest.relative_to(P)),
                'id': ph['id'],
                'query': q,
                'orientation': orient,
                'need': round(need, 2),
                'author': ph.get('photographer', ''),
                'url': ph.get('url', ''),
            }
        used.add(got['id'])
        items.append(got)
        print(
            f"{i:2d} {got['kind']:5s} {got.get('orientation', ''):9s} '{got['query']}' -> {got['url']}  ({got['author']})",
            flush=True,
        )
    fj.write_text(json.dumps(items, indent=1, ensure_ascii=False))
    authors = sorted({c['author'] for c in items if c['author']})
    print(f'data/footage.json: {len(items)} clips · credit: Footage: {src.capitalize()} ({", ".join(authors)})')


if __name__ == '__main__':
    main()
