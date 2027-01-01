"""python -m quality COMMAND

sync                         bring history/registry.jsonl up to date
brief ID                     out/writer-brief.md for the writer of story ID
script ID                    is this script new enough, and are its sources there? Ends with 3 when not (reasons in out/rewrite.md)
guard ID [tracked]           after a step of Claude: put back every other file it may have changed
reel ID                      reel/short.mp4, the first half of a weekend story: is the file right? Ends with 5 when not
frames ID [VIDEO]            out/frames.jpg and out/review-input.md for the reviewer
verdict                      is out/review.json complete? Ends with 3 when not
draft                        what the strict reader found weak in a script: out/improve.md. Ends with 3 when something has to be better
gate ID [VIDEO]              the finished video: out/quality-report.json, out/asset-manifest.json. Ends with 0 approved, 4 manual review, 5 rejected
dry-run ID [VIDEO]           the same without consequences; always ends with 0 when the checks themselves work
remember ID                  after the gate: score, cost and picture prints go into the registry
allowed REPORT DIGEST OLDER  may this release be published? Ends with 3 when not. OLDER = yes when it was made before there was a gate
approve REPORT WHO WHY       the owner's yes for a video in manual review
queue ID TAG                 a line for history/manual_review.jsonl
secrets [history]            keys in the files (or in the whole Git history)
analytics                    today's numbers from YouTube and Instagram
"""

import json
import os
import sys
from pathlib import Path

from . import analytics, audio, brief, config, costs, gate, guard, licences, registry, review, secrets

OUT = Path('out')


def summary(text):
    print(text)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write(text + '\n')


def video(rest):
    return rest[1] if len(rest) > 1 else 'out/short.mp4'


def script(sid):
    reg = registry.sync()
    r = gate.check_script(config.story(sid), reg)
    for w in r['warnings']:
        print('note:', w)
    near = r['closest'][0] if r['closest'] else None
    print(
        f'{sid}: {"OK" if r["ok"] else "NOT NEW ENOUGH"}'
        + (f', closest {near["id"]} ({near["title"]})' if near else '')
    )
    if r['ok']:
        return 0
    OUT.mkdir(exist_ok=True)
    text = '\n'.join(f'- {p}' for p in r['problems'])
    (OUT / 'rewrite.md').write_text(
        f'# This script was not accepted\n\n{text}\n\nTell another story: other people, another problem, another turn and end. Changing names, places or words is not enough.\n',
        encoding='utf-8',
    )
    summary(f'### The script of {sid} was not accepted\n{text}')
    return 3


def main(what, *rest):
    if what == 'sync':
        reg = registry.sync()
        registry.save(reg)
        print(len(reg), 'stories remembered')
    elif what == 'brief':
        OUT.mkdir(exist_ok=True)
        (OUT / 'writer-brief.md').write_text(brief.make(registry.sync(), rest[0]), encoding='utf-8')
    elif what == 'script':
        return script(rest[0])
    elif what == 'guard':
        for f in guard.clean(rest[0], tracked=rest[1:] == ('tracked',)):
            print(f'::warning::the writer had changed {f}: put back')
    elif what == 'frames':
        from . import media

        s, v = config.story(rest[0]), Path(video(rest))
        OUT.mkdir(exist_ok=True)
        seen = None
        if v.is_file():
            t = media.timing_of(v)
            seen = media.sheet(v, media.moments(media.probe(v)['seconds'], t), OUT / 'frames.jpg')
        near = gate.check_script(s, registry.sync())
        (OUT / 'review-input.md').write_text(review.brief(s, seen, near), encoding='utf-8')
    elif what == 'verdict':
        bad = review.load(OUT / 'review.json')[1]
        print('The verdict is complete' if not bad else 'Verdict: ' + '; '.join(bad))
        return 3 if bad else 0
    elif what == 'draft':
        d, bad = review.load(OUT / 'review.json')
        found = review.weak(d) if d else []
        (OUT / 'improve.md').write_text('\n'.join(f'- {x}' for x in found) + '\n', encoding='utf-8')
        summary(
            '### The strict reader\n'
            + ('\n'.join(f'- {x}' for x in found or bad) or 'Good enough to be drawn and spoken')
        )
        return 3 if found else 0  # without a verdict the script stays as it is: the finished video is judged anyway
    elif what in ('gate', 'dry-run'):
        v = Path(video(rest))
        r = gate.examine(rest[0], v if v.is_file() else None, OUT, dry=what == 'dry-run')
        summary(gate.text(r))
        if (
            os.environ.get('GITHUB_OUTPUT')
            and r['decision'] == 'rejected'
            and [k for k, v in r['hard'].items() if v] == ['file']
        ):
            with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
                f.write('again=yes\n')  # only the file is wrong: making it once more may help
        return (
            0
            if what == 'dry-run'
            else 0
            if r.get('approved_by_owner')
            else {'approved': 0, 'manual_review': 4, 'rejected': 5}[r['decision']]
        )
    elif what == 'reel':
        from . import media

        v, s = Path('reel/short.mp4'), config.story(rest[0])
        n = config.read(config.story_file(rest[0]))['teaser']
        m = media.measure(v, s | dict(lines=s['lines'][:n]), media.timing_of(v))
        bad = gate.technical(s, m, 'reel')
        print('The Reel is right' if not bad else 'The Reel is not kept: ' + '; '.join(bad))
        return 5 if bad else 0
    elif what == 'remember':
        reg, r = registry.sync(), json.loads((OUT / gate.REPORT).read_text(encoding='utf-8'))
        x, m = reg[rest[0]], r['measured'] or {}
        x |= dict(score=r['score'], cost=r['cost'], pictures=(m.get('pictures') or {}).get('prints') or [])
        registry.save(reg)
        sure = not r['hard']['rights'] and licences.UNKNOWN_USER not in r['open']
        audio.remember(audio.load(OUT), rest[0], r['video_sha256'], sure, r['made'][:10])
        spent, plan = (
            max(audio.month(r['made'][:10]), costs.month(reg, r['made'][:10])),
            config.settings()['costs']['monthly_credits'],
        )
        summary(f'ElevenLabs this month: about {spent} of {plan} credits (an estimate)')
        if spent > 0.8 * plan:
            print(f'::warning::about {spent} of {plan} ElevenLabs credits are used this month')
    elif what == 'allowed':
        f = Path(rest[0])
        r = json.loads(f.read_text(encoding='utf-8')) if f.is_file() else None
        ok, why = gate.allowed(r, rest[1], rest[2:] == ('yes',))
        print(('May be published: ' if ok else 'NOT published: ') + why)
        return 0 if ok else 3
    elif what == 'approve':
        f = Path(rest[0])
        r = gate.approve(json.loads(f.read_text(encoding='utf-8')), rest[1], rest[2])
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
        config.HISTORY.mkdir(exist_ok=True)
        with open(config.HISTORY / 'approvals.jsonl', 'a', encoding='utf-8') as g:
            g.write(
                json.dumps(dict(story=r['story'], score=r['score']) | r['approved_by_owner'], ensure_ascii=False) + '\n'
            )
        print('Approved by', rest[1])
    elif what == 'queue':
        r = json.loads((OUT / gate.REPORT).read_text(encoding='utf-8'))
        config.HISTORY.mkdir(exist_ok=True)
        row = dict(
            story=rest[0],
            release=rest[1],
            at=r['made'],
            decision=r['decision'],
            score=r['score'],
            reasons=gate.reasons(r),
            file=licences.sha(config.story_file(rest[0])),
        )
        with open(config.HISTORY / 'manual_review.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    elif what == 'secrets':
        found = secrets.history() if rest == ('history',) else secrets.files()
        for kind, where in found:
            print(f'::error::{kind} in {where}: make a new one and revoke this one now')
        print('No keys found' if not found else f'{len(found)} found')
        return 1 if found else 0
    elif what == 'analytics':
        new, notes = analytics.collect(registry.sync())
        for n in notes:
            print('::warning::' + n)
        lines = [
            f'| {x["story"]} | {(x.get("youtube") or {}).get("views", "")} | {(x.get("instagram") or {}).get("views", "")} |'
            for x in new
        ]
        summary(
            '\n'.join(['### Numbers of today', '| story | YouTube views | Instagram views |', '|---|---|---|', *lines])
        )
    else:
        raise SystemExit(__doc__)
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    sys.exit(main(*sys.argv[1:]))
