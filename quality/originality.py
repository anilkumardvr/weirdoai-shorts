"""Is this story new? It is compared with everything in history/registry.jsonl, published or not.

copied     runs of five words that stand word for word in an earlier script
wording    how alike the Telugu wording is
storyline  how alike the plot is (the English meaning of the lines, and the scenes)
title      how alike the titles are
topic      how alike the topic, or the moral, is
Every measure has a `reject` and a `warn` limit in config.yaml. Numbers find copies and near-copies. Whether a story is really a new
idea is judged by the reviewer (REVIEW_VIDEO.md): its verdict is a separate, mandatory check."""

from . import config, text

NAMES = ('copied', 'wording', 'storyline', 'title', 'topic')


def bags(s):
    plot = ' '.join(s['english'] or []) + ' ' + ' '.join(s['scenes'])
    return dict(
        wording=text.grams(' '.join(s['own'])),
        storyline=text.words(plot),
        title=text.grams(s['title'], 3),
        topic=text.words(s['topic']),
    )


def compare(new, others):
    """[(story id, {measure: 0..1})], the closest first"""
    mine, theirs = bags(new), {o['id']: bags(o) for o in others}
    weigh = {k: text.weights([mine[k], *(b[k] for b in theirs.values())]) for k in mine}
    out = []
    for o in others:
        b = theirs[o['id']]
        m = {k: text.cosine(mine[k], b[k], weigh[k]) for k in ('wording', 'storyline', 'topic')}
        m['title'] = text.cosine(mine['title'], b['title'])
        m['copied'] = text.copied(new['own'], o['own'])
        out.append((o['id'], {k: round(m[k], 3) for k in NAMES}))
    limits = config.settings()['originality']['limits']
    return sorted(out, key=lambda x: -max(x[1][k] / limits[k]['reject'] for k in NAMES))


def allowed(a, b):
    """two parts of one series may be closer: same people, same village (but never the same story)"""
    for s in config.settings()['originality'].get('series') or []:
        if a in s['stories'] and b in s['stories']:
            return s['factor']
    return 1.0


def check(new, reg):
    """{'ok', 'problems', 'warnings', 'closest', 'worst'}; worst = 0 nothing alike, 1 = at the limit"""
    others = [r for k, r in reg.items() if k != new['id']]
    limits = config.settings()['originality']['limits']
    out = dict(ok=True, problems=[], warnings=[], closest=[], worst=0.0)
    for sid, m in compare(new, others):
        f = allowed(new['id'], sid)
        for k in NAMES:
            r, w = min(0.98, limits[k]['reject'] * f), limits[k]['warn'] * f
            if m[k] >= r:
                out['problems'].append(f'{k} {m[k]:.2f} (limit {r:.2f}) against {sid}: {reg[sid]["title"]}')
            elif m[k] >= w:
                out['warnings'].append(f'{k} {m[k]:.2f} against {sid}: {reg[sid]["title"]}')
            out['worst'] = max(out['worst'], round(m[k] / r, 3))
        if len(out['closest']) < 3:
            out['closest'].append(dict(id=sid, title=reg[sid]['title'], alike=m))
    out['ok'] = not out['problems']
    return out
