"""The memory of the channel: history/registry.jsonl has one line for every story ever written, with its full text, so a story is
remembered even when its file is gone. `python -m quality sync` brings it up to date; it never forgets a line."""

import datetime
import hashlib
import json

from . import config

FILE = config.HISTORY / 'registry.jsonl'
KEEP = ('id', 'title', 'title_en', 'topic', 'about', 'own', 'english', 'scenes', 'cover', 'kind', 'wide', 'telling')
ORDER = ('written', 'made', 'published')


def load(path=None):
    path = path or FILE
    if not path.is_file():
        return {}
    rows = [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]
    return {r['id']: r for r in rows}


def save(reg, path=None):
    path = path or FILE
    path.parent.mkdir(exist_ok=True)
    text = ''.join(json.dumps(reg[k], ensure_ascii=False, sort_keys=True) + '\n' for k in sorted(reg))
    path.write_text(text, encoding='utf-8')


def digest(s):
    return hashlib.sha256('\n'.join(s['own']).encode()).hexdigest()[:16]


def states():
    """{story: made or published}, read from the lists that the pipeline itself keeps"""
    out, c = {}, config.settings()['states']
    for what in ('made', 'published'):
        for f in c.get(what) or []:
            p = config.ROOT / f['file']
            for line in p.read_text(encoding='utf-8').splitlines() if p.is_file() else []:
                part = [x.strip() for x in line.split('|')]
                if line.startswith('#') or not line.strip() or len(part) <= f.get('column', 0):
                    continue
                if f.get('need') and f['need'] not in part:
                    continue
                out[part[f.get('column', 0)]] = what
    return out


def sync(reg=None, today=None):
    reg = load() if reg is None else reg
    today = today or datetime.date.today().isoformat()
    state = states()
    for s in config.stories():
        old = reg.get(s['id'], {})
        new = {k: s[k] for k in KEEP} | {'hash': digest(s)}
        new['first_seen'] = old.get('first_seen', today)
        new['state'] = old.get('state', 'written')
        for k in ('links', 'pictures', 'score', 'cost'):  # added later by the gate and the analytics
            if k in old:
                new[k] = old[k]
        reg[s['id']] = new
    for sid, r in reg.items():  # by its id, or by its title where the pipeline only notes titles
        now = max(
            (state.get(k, 'written') for k in (sid, r['title'], f'{r["title"]} / {r["title_en"]}')), key=ORDER.index
        )
        r['state'] = max(r['state'], now, key=ORDER.index)
    return reg
