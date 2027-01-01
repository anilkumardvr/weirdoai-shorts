"""The gate before publishing.

`check_script`  before anything is paid for: is the story new, are its sources there?
`examine`       the finished video: hard checks, score, asset manifest -> out/quality-report.json and out/asset-manifest.json
`allowed`       asked by every publisher: is there an approved report for exactly this file?

Decisions: approved · manual_review (the owner may approve it by hand) · rejected (a hard check failed: it can't be approved, only corrected)."""

import datetime
import json
import re
from pathlib import Path

from . import (
    audio,
    config,
    costs,
    licences,
    originality,
    registry,
    review,
    score,
)  # media needs numpy: only where a video is measured

REPORT, MANIFEST = 'quality-report.json', 'asset-manifest.json'


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def check_script(s, reg):
    out = originality.check(s, reg)
    c = config.settings()
    need = c['sources_needed']['wide' if s['wide'] else 'daily']
    if len([x for x in s['sources'] if 'http' in x]) < need:
        out['problems'].append(f'{need} sources with a link are needed')
    if c['source_kinds'] and not any(k in s['source'].lower() for k in c['source_kinds']):
        out['problems'].append(f'source must say one of: {", ".join(c["source_kinds"])}')
    forms = c['originality'].get('tellings') or {}
    recent = [r.get('telling') for r in latest(reg, s['id'], c['originality']['telling_gap'])]
    if s['telling'] and s['telling'] not in forms:
        out['problems'].append(f'telling must be one of: {", ".join(forms)}')
    elif s['telling'] and s['telling'] in recent:
        out['warnings'].append(f'the telling "{s["telling"]}" was used in one of the last {len(recent)} stories')
    if not s['telling']:
        out['warnings'].append('no `telling:` is noted')
    wants = [w for v in s['sounds'].values() for w in (v[1::2] if isinstance(v, list) else [v])] + [s['music'] or '']
    for w in wants:
        if bad := audio.allowed(w):
            out['problems'].append(f'a sound or the music asks for existing music ("{bad}"): {w[:80]}')
    out['ok'] = not out['problems']
    return out


def latest(reg, but, n):
    """the newest stories first"""
    rows = [r for k, r in reg.items() if k != but]
    return sorted(rows, key=lambda r: (r.get('first_seen', ''), r['id']), reverse=True)[:n]


def disclosure(s, meta):
    """AI labels and the audience. The publishers send them; here is checked that they still would"""
    c, bad = config.settings(), []
    for rule in c['disclosure']:
        text = (config.ROOT / rule['file']).read_text(encoding='utf-8')
        if not re.search(rule['must_have'], text):
            bad.append(rule['why'])
    text = ' '.join(str(meta.get(k) or '') for k in ('title', 'description', 'instagram_caption')) if meta else ''
    tags = re.findall(r'#\w+', text)
    if len(set(t.lower() for t in tags)) > c['most_hashtags']:
        bad.append(
            f'{len(set(tags))} hashtags: YouTube ignores all of them above 60 and calls a pile of them misleading'
        )
    return bad


def technical(s, m, kind):
    """what must be right in every file, before any taste"""
    q, bad = config.settings()['quality'], []
    if m['broken']:
        return ['the file has no picture or no sound']
    f = config.settings()['formats'][kind]
    if (m['width'], m['height']) != tuple(f['size']):
        bad.append(f'{m["width"]}x{m["height"]} instead of {f["size"][0]}x{f["size"][1]}')
    if not f['seconds'][0] <= m['seconds'] <= f['seconds'][1]:
        bad.append(f'{m["seconds"]:.0f} seconds: it must last {f["seconds"][0]} to {f["seconds"][1]}')
    if m['apart'] > 0.2:
        bad.append(f'picture and sound differ by {m["apart"]} s in length')
    if not q['lufs_hard'][0] <= m['lufs'] <= q['lufs_hard'][1]:
        bad.append(f'loudness {m["lufs"]} LUFS')
    if m['peak'] > 0.5:
        bad.append(f'the sound is distorted (peak {m["peak"]} dB)')
    if m['black'] > q['black_seconds']:
        bad.append(f'{m["black"]} s of black')
    if m['frozen'] > q['frozen_seconds']:
        bad.append(f'the picture stands still for {m["frozen"]} s')
    if m['pictures']['sharpness'] < q['sharpness_hard']:
        bad.append(f'the pictures are blurred ({m["pictures"]["sharpness"]})')
    v, t = m['voice'], m['subtitles']
    if v and abs(v['late']) > q['late_seconds']:
        bad.append(f'the voice comes {v["late"]} s away from its picture')
    if v and v['above'] is not None and v['above'] < q['voice_above'] * 0.45:
        bad.append(f'the music covers the voice (only {v["above"]} dB below it)')
    if t:
        if not t['same'] or not t['in_order']:
            bad.append('the spoken lines are not the lines of the script')
        if t['fastest'] > q['pace_hard'][1] or t['slowest'] < q['pace_hard'][0]:
            bad.append(
                f'a line is spoken at {t["slowest"]} to {t["fastest"]} characters a second: something is missing in it or cut off'
            )
    return bad


def reused(s, m, reg):
    """pictures that already stood in an earlier video"""
    if not m or m['broken']:
        return []
    from . import media

    fixed = set(config.settings()['originality'].get('fixed_pictures') or [])
    out = []
    for k, r in reg.items():
        if k == s['id']:
            continue
        old = [x for x in r.get('pictures') or [] if x not in fixed]
        n = sum(1 for x in m['pictures']['prints'][1:-1] if any(media.distance(x, y) <= 3 for y in old))
        if n:
            out.append((k, n))
    return sorted(out, key=lambda x: -x[1])


def examine(
    sid, video=None, out='out', reg=None, kind=None, dry=False, ask=licences.eleven, extra=(), listen=audio.transcribe
):
    from . import media

    out = Path(out)
    s = config.story(sid)
    reg = registry.sync() if reg is None else reg
    kind = kind or ('wide' if s['wide'] else 'daily')
    q = config.settings()['quality']
    timing = media.timing_of(video) if video else None
    m = media.measure(video, s, timing) if video else None
    meta = out / 'meta.json'
    meta = json.loads(meta.read_text(encoding='utf-8')) if meta.is_file() else None
    script = check_script(s, reg)
    rights = licences.manifest(s, video, ask=ask, extra=extra)
    verdict, unread = review.load(out / 'review.json')

    hard = dict(
        originality=script['problems'],
        rights=rights['problems'],
        disclosure=disclosure(s, meta),
        file=technical(s, m, kind) if m else ['no video'] if not dry else [],
        reviewer=[
            f'{review.MUST[k]}: {v["why"]}' for k, v in verdict['must'].items() if k in review.MUST and not v['ok']
        ]
        if verdict
        else [],
    )
    found = audio.load(out)
    heard = None
    if not dry or found:
        bad, notes = audio.examine(found, sid)
        hard['audio'] = bad
        script['warnings'] += notes
    if (
        m and not m['broken'] and not any(hard.values())
    ):  # listening costs credits: only for a video that may still go out
        heard = audio.listen(video, timing, listen)
    twins = reused(s, m, reg)
    if twins and twins[0][1] > q['reused_pictures']:
        hard['originality'] = [*hard['originality'], f'{twins[0][1]} pictures look like those of {twins[0][0]}']
    if meta and meta.get('narrated') is False:
        hard['file'] = [*hard['file'], 'there is no narration']
    open_ = list(unread)
    if hard['rights'] and all(
        licences.UNKNOWN_USER in x for x in hard['rights']
    ):  # a question to the owner, no fault of the video
        open_, hard['rights'] = [*open_, licences.UNKNOWN_USER], []
    if heard:
        open_ += heard['problems']
        if not heard['checked'] and not dry:
            script['warnings'].append('pronunciation not checked: the key may lack the permission for speech to text')
    if m and not m['broken'] and not timing and not dry:
        open_.append('the renderer left no timing.json: voice and subtitles could not be compared with the script')
    points, detail = score.score(s, script, m, verdict)
    if any(hard.values()):
        decision = 'rejected'
    elif open_ or points < q['pass_mark']:
        decision = 'manual_review'
    else:
        decision = 'approved'
    cost = costs.estimate(s)
    report = dict(
        story=sid,
        title=s['title'],
        kind=kind,
        made=now(),
        dry_run=dry,
        decision=decision,
        score=points,
        pass_mark=q['pass_mark'],
        parts=detail,
        hard=hard,
        open=open_,
        warnings=script['warnings'] + [f'{n} picture(s) look like {k}' for k, n in twins[:3]],
        closest=script['closest'],
        measured=m,
        pronunciation=heard,
        audio_credits=found and found['credits_this_run'],
        video_sha256=rights['video_sha256'],
        cost=cost,
        reviewer=verdict and {k: v for k, v in verdict.items() if k in ('must', 'points', 'summary')},
        note='An automatic first judgement. It proves neither that nobody holds a right nor that YouTube or Instagram will pay.',
    )
    out.mkdir(exist_ok=True)
    yes = approval(sid)
    if yes and decision == 'manual_review':
        report['approved_by_owner'] = yes
    elif standing(report, verdict):
        report['approved_by_owner'] = dict(
            who='standing yes', why=f'{q["standing_yes_why"]} ({points} points)', at=now()
        )
    (out / REPORT).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    rights['audio'] = (found or {}).get('sounds') or []
    (out / MANIFEST).write_text(json.dumps(rights, ensure_ascii=False, indent=1), encoding='utf-8')
    return report


def standing(r, verdict):
    """the owner's yes given once for all near misses: judged by the reviewer, every hard check passed, nothing open, only some points short"""
    least = config.settings()['quality'].get('standing_yes')
    return bool(
        least
        and verdict
        and r['decision'] == 'manual_review'
        and not r['dry_run']
        and not r['open']
        and not any(r['hard'].values())
        and r['score'] >= least
    )


def approval(sid):
    """the owner's yes for this story, given after it had been held (history/approvals.jsonl)"""
    get = lambda n: (
        [json.loads(x) for x in f.read_text(encoding='utf-8').splitlines() if x]
        if (f := config.HISTORY / n).is_file()
        else []
    )
    held = max((x['at'] for x in get('manual_review.jsonl') if x['story'] == sid), default='')
    return next((x for x in reversed(get('approvals.jsonl')) if x['story'] == sid and x['at'] > held), None)


def reasons(r):
    return (
        [f'{k}: {x}' for k, xs in r['hard'].items() for x in xs]
        + r['open']
        + ([f'score {r["score"]} of 100, {r["pass_mark"]} are needed'] if r['score'] < r['pass_mark'] else [])
    )


def text(r):
    """the report for people"""
    mark = (
        '🟢 Goes out by the standing yes'
        if (r.get('approved_by_owner') or {}).get('who') == 'standing yes'
        else {'approved': '✅ Approved', 'manual_review': '🟡 Waits for you', 'rejected': '⛔ Rejected'}[r['decision']]
    )
    out = [
        f'## {mark}: {r["title"]} ({r["story"]})',
        '',
        f'**Score {r["score"]} / 100** (needed: {r["pass_mark"]})',
        '',
    ]
    out += ['| part | points | |', '|---|---|---|']
    for k, p in r['parts'].items():
        out.append(
            f'| {k} | {p["points"]} / {p["of"]} | ' + ', '.join(f'{a} {b}' for a, b in p['details'].items()) + ' |'
        )
    out += ['', '| must be right | |', '|---|---|']
    out += [f'| {k} | {"✅" if not v else "⛔ " + "; ".join(v)} |' for k, v in r['hard'].items()]
    if r['open']:
        out += ['', 'Not judged: ' + '; '.join(r['open'])]
    if r['warnings']:
        out += ['', 'Notes: ' + '; '.join(r['warnings'][:6])]
    m = r['measured']
    if m and not m['broken']:
        v = m['voice']
        out += [
            '',
            f'{m["width"]}x{m["height"]}, {m["seconds"]} s, {m["lufs"]} LUFS, peak {m["peak"]} dB'
            + (f', voice {v["above"]} dB above the music, {v["late"]} s off' if v else ''),
        ]
    c = r['cost']
    return '\n'.join(
        [
            *out,
            '',
            f'Cost: about {c["elevenlabs_credits"]} ElevenLabs credits, {c["pictures"]} pictures',
            '',
            f'_{r["note"]}_',
            '',
        ]
    )


def allowed(report, digest, older=False):
    """(may this file go out?, why). digest = the SHA-256 of the video in the release, as GitHub gives it. older = the release was made from
    a version of the code that had no gate yet: such a video is let out once more without a report"""
    if not report:
        if older:
            return True, 'made before there was a quality gate'
        return False, 'it has no quality report'
    if report.get('dry_run'):
        return False, 'its report is from a dry run'
    if report.get('video_sha256') != (digest or '').removeprefix('sha256:'):
        return False, 'the report belongs to another file'
    if report.get('decision') == 'approved':
        return True, f'approved, {report["score"]} points'
    by = report.get('approved_by_owner')
    if report.get('decision') == 'manual_review' and by and not any(report['hard'].values()):
        return True, f'approved by {by["who"]}: {by["why"]}'
    return False, '; '.join(reasons(report))[:600] or report.get('decision', 'unknown')


def approve(report, who, why):
    """the owner says yes to a video that only missed the mark. A failed hard check can't be waved through"""
    if any(report['hard'].values()):
        raise SystemExit('A hard check failed, so it cannot be approved by hand: ' + '; '.join(reasons(report))[:500])
    if report.get('dry_run') or report['decision'] != 'manual_review':
        raise SystemExit(f'Only a video in manual review can be approved (this one: {report["decision"]})')
    if len(why.strip()) < 10:
        raise SystemExit('Say in a few words why it is good enough')
    return report | dict(approved_by_owner=dict(who=who, why=why.strip(), at=now()))
