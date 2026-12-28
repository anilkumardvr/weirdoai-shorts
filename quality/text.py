"""How alike are two texts? Plain statistics, no model and no download: the same input always gives the same number."""

import collections
import math
import unicodedata

STOP = set(
    'a an the and or but of to in on at for with from by as is are was were be been it its this that these those he she they his her their him them you your we our i '
    'my me not no so then than too very who what when where why how do does did done have has had will would can could one two up out into over under after before all '
    'each every there here just only also if while about more most some any said asked went came see saw look looks stands sits holds shot wide medium close light warm '
    'soft from side front behind view low high angle'.split()
)


def clean(text):
    """words only. Telugu vowel signs are marks (M), not letters: \\w would cut every word at them"""
    t = unicodedata.normalize('NFC', text).lower().replace('\u200c', '').replace('\u200d', '')
    return ' '.join(''.join(c if unicodedata.category(c)[0] in 'LMN' else ' ' for c in t).split())


def grams(text, n=4):
    """pieces of n characters: Telugu words change their endings, pieces stay alike"""
    t = f' {clean(text)} '
    return collections.Counter(t[i : i + n] for i in range(max(0, len(t) - n + 1)))


def stem(w):
    for end in ('ingly', 'edly', 'ing', 'ied', 'ies', 'ed', 'es', 'ly', 's'):
        if w.endswith(end) and len(w) - len(end) >= 3:
            return w[: -len(end)]
    return w


def words(text):
    """the English words that carry meaning"""
    return collections.Counter(stem(w) for w in clean(text).split() if w not in STOP and len(w) > 2)


def weights(bags):
    """rare pieces count more than the ones that every story has"""
    df = collections.Counter(k for b in bags for k in b)
    n = len(bags)
    return lambda k: math.log((1 + n) / (1 + df.get(k, 0))) + 0.05


def cosine(a, b, weigh=lambda k: 1):
    va = {k: (1 + math.log(c)) * weigh(k) for k, c in a.items()}
    vb = {k: (1 + math.log(c)) * weigh(k) for k, c in b.items()}
    dot = sum(v * vb[k] for k, v in va.items() if k in vb)
    size = math.sqrt(sum(v * v for v in va.values()) * sum(v * v for v in vb.values()))
    return dot / size if size else 0.0


def shingles(lines, n=5):
    """runs of n words inside a line: the same run in two stories is copied text"""
    out = set()
    for x in lines:
        w = clean(x).split()
        out |= {tuple(w[i : i + n]) for i in range(len(w) - n + 1)}
    return out


def copied(a, b):
    """which part of the first text stands word for word in the second"""
    a, b = shingles(a), shingles(b)
    return len(a & b) / len(a) if a else 0.0
