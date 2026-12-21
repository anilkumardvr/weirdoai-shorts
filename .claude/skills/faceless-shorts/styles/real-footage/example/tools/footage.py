"""Find and download one real stock clip (or photo) per script line from Pexels.  -> data/clips/, data/footage.json

  python3 tools/footage.py [project=.]            needs PEXELS_API_KEY in the environment
  python3 tools/footage.py . --only 3 5           re-pick lines 3 and 5 (after you change their "search")

Per line in script.json:
  "search": "taj mahal aerial"            English search words for the picture (or a list: tried in order)
  "photo": true                           use a photo with a slow Ken Burns move instead of a video clip
Lines are timed by data/lines.json (run voice_te.py first), so each clip is long enough for its line.
Clips are picked vertical first (9:16), then horizontal (centre-cropped later). The same clip is never used twice.
Pexels content is free to use commercially; credit "Footage: Pexels" in the description (authors in footage.json).
"""
import argparse, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

API = 'https://api.pexels.com'
UA = {'User-Agent': 'faceless-shorts/1.0'}


def key():
    k = os.environ.get('PEXELS_API_KEY', '').strip()
    if not k: sys.exit('PEXELS_API_KEY is not set (free key: https://www.pexels.com/api/)')
    return k


def get(path, **q):
    url = f'{API}{path}?{urllib.parse.urlencode(q)}'
    for attempt in range(3):
        req = urllib.request.Request(url, headers={'Authorization': key(), **UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500: time.sleep(5 * (attempt + 1)); continue
            sys.exit(f'Pexels {e.code} on {path}: {e.read().decode("utf-8", "replace")[:300]}')
    sys.exit(f'Pexels kept failing on {path}')


def download(url, dest):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b)


def best_file(video, portrait):
    """the video file closest to 1080x1920 (portrait) or 1920 wide (landscape), never above 4K"""
    files = [f for f in video.get('video_files', []) if f.get('width') and f.get('height') and f.get('link')
             and f.get('file_type', 'video/mp4') == 'video/mp4' and max(f['width'], f['height']) <= 3840]
    if portrait: files = [f for f in files if f['height'] > f['width']]
    if not files: return None
    target = 1920
    return min(files, key=lambda f: (abs(max(f['width'], f['height']) - target), -f['height']))


def pick_video(queries, need, used):
    for q in queries:
        for orient in ('portrait', 'landscape'):
            res = get('/videos/search', query=q, orientation=orient, size='medium', per_page=20)
            cands = [v for v in res.get('videos', []) if v['id'] not in used and v.get('duration', 0) >= min(need + 0.3, 12)]
            cands.sort(key=lambda v: (v.get('duration', 0) < need + 0.3, abs(v.get('duration', 0) - max(need + 2, 6))))
            for v in cands:
                f = best_file(v, orient == 'portrait')
                if f: return v, f, q, orient
    return None


def pick_photo(queries, used):
    for q in queries:
        for orient in ('portrait', 'landscape'):
            res = get('/v1/search', query=q, orientation=orient, size='large', per_page=20)
            for p in res.get('photos', []):
                if p['id'] not in used: return p, q, orient
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('project', nargs='?', default='.'); ap.add_argument('--only', type=int, nargs='*')
    a = ap.parse_args()
    P = Path(a.project); S = json.loads((P / 'script.json').read_text(encoding='utf-8'))
    L = json.loads((P / 'data/lines.json').read_text(encoding='utf-8'))['lines']
    out_dir = P / 'data/clips'; out_dir.mkdir(parents=True, exist_ok=True)
    fj = P / 'data/footage.json'
    old = {c['i']: c for c in json.loads(fj.read_text(encoding='utf-8'))} if fj.exists() else {}
    items, used = [], {c['id'] for i, c in old.items() if a.only and i not in a.only}
    for i, ln in enumerate(S['lines']):
        if a.only is not None and i not in a.only and i in old:
            items.append(old[i]); continue
        nxt = L[i + 1]['start'] if i + 1 < len(L) else json.loads((P / 'data/lines.json').read_text())['duration']
        need = max(1.5, nxt - (L[i]['start'] if i else 0)) + 0.4
        qs = ln.get('search') or ln.get('en') or S.get('title', '')
        queries = qs if isinstance(qs, list) else [qs]
        queries += [w for w in [S.get('fallback_search')] if w]
        got = None
        if not ln.get('photo'):
            v = pick_video(queries, need, used)
            if v:
                vid, f, q, orient = v
                dest = out_dir / f'{i:02d}.mp4'; download(f['link'], dest)
                got = {'i': i, 'kind': 'video', 'file': str(dest.relative_to(P)), 'id': vid['id'], 'query': q, 'orientation': orient,
                       'w': f['width'], 'h': f['height'], 'duration': vid.get('duration'), 'need': round(need, 2),
                       'author': (vid.get('user') or {}).get('name', ''), 'url': vid.get('url', '')}
        if not got:
            p = pick_photo(queries, used)
            if not p: sys.exit(f'line {i}: nothing on Pexels for {queries}; change its "search"')
            ph, q, orient = p
            dest = out_dir / f'{i:02d}.jpg'; download(ph['src'].get('large2x') or ph['src']['original'], dest)
            got = {'i': i, 'kind': 'photo', 'file': str(dest.relative_to(P)), 'id': ph['id'], 'query': q, 'orientation': orient,
                   'need': round(need, 2), 'author': ph.get('photographer', ''), 'url': ph.get('url', '')}
        used.add(got['id']); items.append(got)
        print(f"{i:2d} {got['kind']:5s} {got.get('orientation', ''):9s} '{got['query']}' -> {got['url']}  ({got['author']})", flush=True)
    fj.write_text(json.dumps(items, indent=1, ensure_ascii=False))
    authors = sorted({c['author'] for c in items if c['author']})
    print(f'data/footage.json: {len(items)} clips · credit: Footage: Pexels ({", ".join(authors)})')


if __name__ == '__main__':
    main()
