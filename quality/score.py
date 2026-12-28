"""100 points in six parts (weights in config.yaml). About half comes from measurements, half from the reviewer. A part that could not
be judged gives no points, so an unreviewed video can never reach the mark. The hard checks are not part of the score at all."""

from . import config


def between(x, low, high):
    """0 at low, 1 at high (or the other way round)"""
    return max(0.0, min(1.0, (x - low) / (high - low)))


def near(x, low, high, soft):
    """1 inside low..high, falling to 0 at a distance of soft"""
    return max(0.0, 1 - max(0, low - x, x - high) / soft)


def parts(s, orig, m, review):
    """{part: [(what, share 0..1 or None = not judged, weight)]}"""
    q = config.settings()['quality']
    p = lambda k: review and review['points'][k]['score'] / 10
    ok = m and not m['broken']
    pic, voice, sub = (m['pictures'], m['voice'], m['subtitles']) if ok else (None, None, None)
    n = len(pic['prints']) if pic else 0
    shot = ok and m['seconds'] / max(1, len(s['lines']))
    return dict(
        originality=[
            ('distance to earlier scripts', near(orig['worst'], 0, 0.6, 0.4), 4),
            ('new idea', p('originality'), 6),
        ],
        value=[('worth watching', p('value'), 10)],
        visual=[
            ('pictures fit and stay consistent', p('pictures'), 5),
            ('sharpness', pic and between(pic['sharpness'], q['sharpness'] * 0.4, q['sharpness']), 2),
            ('different pictures', pic and between(n and 1 - pic['twins'] / n, 0.6, 0.92), 3),
        ],
        narration=[
            ('natural Telugu', p('narration'), 5),
            ('loudness', ok and near(m['lufs'], *q['lufs'], 4), 1),
            (
                'voice above the music',
                voice and voice['above'] is not None and between(voice['above'], 4, q['voice_above']),
                2,
            ),
            ('pace of the voice', sub and near((sub['slowest'] + sub['fastest']) / 2, *q['pace'], 6), 1),
            ('subtitles on the word', sub and between(sub['timed'], 0.6, 0.97), 1),
        ],
        engagement=[
            ('hooks and pacing', p('pacing'), 7),
            ('length of a shot', ok and near(shot, *q['shot_seconds'], 5), 3),
        ],
        accuracy=[('correct and suitable', p('accuracy'), 10)],
    )


def score(s, orig, m, review):
    weights, out, total = config.settings()['quality']['weights'], {}, 0.0
    for name, xs in parts(s, orig, m, review).items():
        got = sum(w * float(x) for _, x, w in xs if x is not None and x is not False)
        full = sum(w for _, _, w in xs)
        points = round(weights[name] * got / full, 1)
        total += points
        out[name] = dict(
            points=points,
            of=weights[name],
            details={k: 'not judged' if x is None or x is False else round(float(x), 2) for k, x, _ in xs},
        )
    return round(total, 1), out
