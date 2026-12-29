"""Where every part of a video comes from and whether it may earn money. The result is out/asset-manifest.json.

It fails closed: an asset without a source in licences.yaml, a source that doesn't allow paid use, a free ElevenLabs plan or an unknown voice
stops the video. It is a record of what is known, never a proof that no one can claim a right."""

import datetime
import hashlib
import json
import os
import re
import urllib.error
import urllib.request

from . import audio, config

API = 'https://api.elevenlabs.io/v1/'


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for part in iter(lambda: f.read(1 << 20), b''):
            h.update(part)
    return h.hexdigest()


def eleven(path):
    """a reading call; None when there is no key or it may not read this. Nothing of the key is ever shown"""
    key = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    if not key:
        return None
    try:
        with urllib.request.urlopen(urllib.request.Request(API + path, headers={'xi-api-key': key}), timeout=30) as r:
            return json.loads(r.read())
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def plan(today, ask=eleven):
    """(is the ElevenLabs plan a paid one?, how we know)"""
    c = config.licences()['elevenlabs']
    d = ask('user/subscription')
    if d and d.get('tier'):
        tier = str(d['tier']).lower()
        return any(p in tier for p in c['paid']) and 'free' not in tier, f'ElevenLabs says: {tier}'
    said = c.get('owner_says') or {}
    if said.get('plan') == 'paid' and str(today) <= str(said.get('until')):
        return True, f'the owner said so on {said["said_on"]} (the key may not read the plan)'
    return False, 'the plan is unknown'


def music_for(ask=eleven):
    """None when the plan allows its music to this user. A company needs a bigger plan than an individual"""
    c = config.licences()['elevenlabs']
    who, d = c.get('used_by'), ask('user/subscription') or {}
    tier = str(d.get('tier') or (c.get('owner_says') or {}).get('tier') or '').lower()
    if who == 'individual':
        return None
    if who == 'company':
        ok = any(t in tier for t in c['music_for_companies'])
        return None if ok else f'Eleven Music for a company needs the Scale plan or bigger (now: {tier or "unknown"})'
    return UNKNOWN_USER


UNKNOWN_USER = "licences.yaml doesn't say yet who uses ElevenLabs (used_by: individual or company)"


def voice_ok(vid, ask=eleven):
    """(may this voice be used?, how we know)"""
    c = config.licences()['elevenlabs']
    if vid in (c.get('own_clones') or []):
        return True, "a clone of the owner's own voice"
    d = ask(f'voices/{vid}')
    if d and d.get('category'):
        kind = d['category']
        if kind not in c['voice_kinds']:
            return False, f'ElevenLabs calls it "{kind}": a clone needs the consent of the person (own_clones)'
        return True, f'ElevenLabs voice library, "{kind}"'
    if vid in known_voices():
        return True, 'chosen by the owner from the ElevenLabs voice library (the key may not read voices)'
    if vid in main_voices():
        return (
            True,
            'set by the owner as a repository variable (ElevenLabs could not be asked what kind of voice it is)',
        )
    return False, 'unknown voice'


def main_voices():
    return [v for k in config.settings()['voices']['main'] if (v := os.environ.get(k, '').strip())]


def known_voices():
    return {str(v['id']): n for n, v in (config.settings()['voices'].get('library') or {}).items()}


def assets(s, extra=()):
    """[(name, kind, source, file or None, detail)] of everything that is in the video of this story"""
    c = config.settings()
    out = [
        (
            'script',
            'script',
            s.get('script_source') or c['script_source'],
            config.story_file(s['id']),
            s['source'] or 'written for this channel',
        )
    ]
    n = len(s['scenes'])
    out.append((f'{n} pictures and the thumbnail', 'image', c['picture_source'], None, f'release art-{s["id"]}'))
    for name, vid in used_voices(s).items():
        out.append((f'voice {name}', 'voice', 'elevenlabs-voice', None, vid))
    for k, v in s['sounds'].items():
        for what in v[1::2] if isinstance(v, list) else [v]:
            if re.match(r'LIB |SCARE ', what):
                f = config.ROOT / c['sound_library'] / f'{what.lower().removeprefix("lib ").replace(" ", "-")}.mp3'
                out.append(
                    (f'sound in line {k}: {what}', 'sound', 'elevenlabs-sound', f, 'the library of this channel')
                )
            else:
                out.append((f'sound in line {k}', 'sound', 'elevenlabs-sound', None, what))
    out.append(
        ('background music of this video', 'music', 'elevenlabs-music', None, audio.music_of(s, s['id'], s['wide']))
    )
    for a in c['fixed_assets']:
        if a.get('only') and a['only'] != ('wide' if s['wide'] else 'daily'):
            continue
        for f in sorted(config.ROOT.glob(a['file'])) if a.get('file') else [None]:
            out.append(
                (a['name'] if not f else f'{a["name"]} ({f.name})', a['kind'], a['source'], f, a.get('detail', ''))
            )
    for f in sorted(config.ROOT.glob(c['flow_clips'].format(id=s['id']))):
        out.append((f'animated picture {f.name}', 'animation', 'google-flow', f, "the owner's clip"))
    return out + list(extra)


def used_voices(s):
    v = config.settings()['voices']
    lib = v.get('library') or {}
    return {'storyteller': next(iter(main_voices()), '') or 'set in the repository variable ' + v['main'][-1]} | {
        n: str(lib[n]['id']) for n in s['voices'] if n in lib
    }


def manifest(s, video=None, today=None, ask=eleven, extra=()):
    today = today or datetime.date.today().isoformat()
    law, rows, problems = config.licences(), [], []
    if today > str(law['review_by']):
        problems.append(f'licences.yaml was to be looked at again by {law["review_by"]}')
    paid, how = plan(today, ask)
    for name, kind, source, file, detail in assets(s, extra):
        L = law['sources'].get(source)
        ok, why = True, ''
        if not L:
            ok, why = False, f'unknown source "{source}"'
        elif L['commercial'] is not True:
            ok, why = False, f'paid use is not confirmed for {L["provider"]}'
        elif L.get('needs') == 'elevenlabs-paid' and not paid:
            ok, why = False, f'needs a paid ElevenLabs plan ({how})'
        elif kind == 'music' and (bad := music_for(ask)):
            ok, why = False, bad
        elif file and not file.is_file():
            ok, why = False, f'the file is missing: {file.name}'
        elif kind == 'voice':
            hidden = detail.startswith('set in')  # a dry run has no variables
            ok, why = (True, 'not checked: ' + detail) if hidden else voice_ok(detail, ask)
        row = dict(
            asset=name, kind=kind, source=source, provider=L and L['provider'], licence=L and L['licence'],
            evidence=L and L['evidence'], commercial_use=ok, detail=detail, date=today,
        )  # fmt: skip
        if file and file.is_file():
            row |= dict(file=str(file.relative_to(config.ROOT)), sha256=sha(file))
        if why:
            row['note'] = why
        rows.append(row)
        if not ok:
            problems.append(f'{name}: {why}')
    return dict(
        story=s['id'],
        made=today,
        video_sha256=video and sha(video),
        elevenlabs_plan=how,
        ok=not problems,
        problems=problems,
        assets=rows,
        note='A record of what is known about the rights, not a legal clearance.',
    )
