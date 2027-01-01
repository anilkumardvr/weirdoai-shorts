"""The reviewer's verdict (out/review.json), written by Claude after REVIEW_VIDEO.md. It judges what no measurement can: is it a new idea,
does it make sense, is it true, is it fit for its viewers. It is another run than the one that wrote the script."""

import json

from . import config

# yes/no questions. A single "no" stops the video, whatever its score
MUST = {
    'original_idea': 'it tells a new story or a new subject, not an earlier one with other names',
    'facts_supported': 'every claim is supported by a listed source that was opened; legend and theory are called that',
    'title_honest': 'title and thumbnail promise only what the video gives',
    'age_fit': 'it is fit for its viewers, with nothing cruel, frightening for small children, or risky to imitate',
    'no_harm': 'no medical, legal or money advice in the voice of an expert, and nothing that mocks a group of people',
    'no_borrowed_characters': 'no character, logo, brand figure or real person is shown or imitated',
    'not_realistic_fake': 'nobody could take a picture for a photo of a real event or person',
}
# 0 to 10 points each
POINTS = {
    'originality': 'the idea, the turns, the way it is told',
    'value': 'what the viewer learns, or the story with a beginning, a middle, an end and a meaning',
    'pictures': 'the pictures fit their lines, the people look the same in every one, and they are not all alike',
    'narration': 'natural spoken Telugu with correct endings, easy to follow by ear',
    'pacing': 'the hooks work, something happens in every line, nothing is stretched',
    'accuracy': 'correct, sensible and suitable for these viewers',
}


def load(path):
    try:
        d = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None, ['there is no readable verdict of the reviewer']
    bad = []
    for k in MUST:
        v = (d.get('must') or {}).get(k)
        if not isinstance(v, dict) or not isinstance(v.get('ok'), bool) or not str(v.get('why') or '').strip():
            bad.append(f'must.{k} needs ok (true or false) and why')
    for k in POINTS:
        v = (d.get('points') or {}).get(k)
        n = v.get('score') if isinstance(v, dict) else None
        if (
            isinstance(n, bool)
            or not isinstance(n, (int, float))
            or not 0 <= n <= 10
            or not str(v.get('why') or '').strip()
        ):
            bad.append(f'points.{k} needs a score from 0 to 10 and why')
    return (None if bad else d), bad


# what a script has to reach before it is drawn and spoken. All sevens make about 78 points, and 80 are needed
DRAFT = {'originality': 7, 'value': 8, 'pictures': 7, 'narration': 8, 'pacing': 8, 'accuracy': 8}


def weak(d):
    """what the strict reader of a script found too weak: the work list of the editor"""
    return [f'MUST BE PUT RIGHT, {MUST[k]}: {d["must"][k]["why"]}' for k in MUST if not d['must'][k]['ok']] + [
        f'{k}: {d["points"][k]["score"]} of 10, {n} are needed. {d["points"][k]["why"]}'
        for k, n in DRAFT.items()
        if d['points'][k]['score'] < n
    ]


def brief(s, seen, report):
    """what the reviewer gets to read: out/review-input.md"""
    kids = config.settings()['audience']
    who = kids['wide'] if s['wide'] and s.get('audience') == 'everyone' else kids['daily']
    near = '\n'.join(f'- {c["id"]}: {c["title"]}' for c in report['closest']) or '- none'
    lines = '\n'.join(f'{i}. {x}' for i, x in enumerate(s['lines'], 1))
    return (
        f'# To review: {s["title"]} ({s["id"]})\n\nFor: {who}\n\nStory file: `{config.settings()["stories"]}/{s["id"]}.yaml`\n'
        f'Frames of the video, one per shot: {"`out/frames.jpg`" if seen else "none (dry run without a video)"}\n\n'
        f'## The script\n{lines}\n\n## The closest earlier stories by numbers (read their files)\n{near}\n\n## Sources\n'
        + ('\n'.join(f'- {x}' for x in s['sources']) or f'- {s["source"] or "none listed"}')
        + '\n'
    )
