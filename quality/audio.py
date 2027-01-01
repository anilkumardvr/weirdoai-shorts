"""The sound of a video. ElevenLabs makes all of it: voices, music, ambience and effects. Nothing else is ever used in its place.

While a video is made (called by the voice adapters of the channel):
  allowed(prompt)     no prompt may name a song, a film, an artist or "in the style of"
  paid(...)           one answer of ElevenLabs was paid for: what, which model, how many credits, its id. Stops a run that spends too much
  used(...)           this recording is in the video
  save(...)           out/audio.json: every sound of the video
  balance(...)        how far music and effects are turned down so that the Telugu voice stays clearly in front
Before it is published (called by the gate):
  examine(...)        is every sound there, from ElevenLabs, from a permitted model, and not heard in too many videos?
  listen(...)         ElevenLabs writes down what it hears in the riskiest lines: is that what the script says?
Afterwards: remember(...) puts the sounds into history/audio.jsonl, the registry of all audio of the channel."""

import datetime
import difflib
import hashlib
import io
import json
import os
import re
import subprocess as sp
import urllib.error
import urllib.request
import uuid
import wave
import zlib
from pathlib import Path

from . import config, text

NAME = 'audio.json'
KINDS = {'text-to-speech': 'narration', 'music': 'music', 'sound-generation': 'sound effect'}
USED, SPENT = [], [0]


def registry():
    f = config.HISTORY / 'audio.jsonl'
    return [json.loads(x) for x in f.read_text(encoding='utf-8').splitlines() if x.strip()] if f.is_file() else []


def allowed(prompt):
    """None, or the words that ask for somebody else's music"""
    for p in config.settings()['audio']['forbidden_prompts']:
        m = re.search(p, prompt, re.I)
        if m:
            return m[0]
    return None


def music_of(story, sid, wide=False):
    """the mood of this video's own music: the field `music:` of the story, else one of the channel's moods, always the same for this story"""
    moods = config.settings()['audio']['moods_wide' if wide else 'moods']
    return ' '.join(str(story.get('music') or moods[zlib.crc32(sid.encode()) % len(moods)]).split())


def expected(path, body):
    """credits this request will take, when ElevenLabs doesn't tell"""
    c = config.settings()['costs']
    if path.startswith('text-to-speech'):
        return round(len(body['text']) * c['credits_per_character'])
    if path == 'music':
        return round(body['music_length_ms'] / 60000 * c['credits_per_music_minute'])
    return c['credits_per_sound']


def before(path, body):
    """called before anything is paid for"""
    bad = None if path.startswith('text-to-speech') else allowed(body.get('prompt') or body.get('text') or '')
    if bad:
        raise SystemExit(f'Not sent to ElevenLabs: the prompt asks for existing music ("{bad}")')
    most = int(os.environ.get('AUDIO_CREDITS') or config.settings()['audio']['most_credits'])
    if SPENT[0] + expected(path, body) > most:
        raise SystemExit(
            f'Stopped: this run already took {SPENT[0]} ElevenLabs credits, {most} are allowed for one video'
        )


def note_file(kept):
    return Path(kept).with_name(Path(kept).name + '.note')


def paid(kept, path, body, headers=None):
    """remembers how this recording was made, next to the recording itself"""
    h = {k.lower(): v for k, v in dict(headers or {}).items()}
    try:
        credits = round(float(h['character-cost']))
    except (KeyError, ValueError):
        credits = expected(path, body)
    SPENT[0] += credits
    ids = [h[k] for k in ('song-id', 'history-item-id', 'request-id') if h.get(k)]
    row = dict(
        made=datetime.date.today().isoformat(),
        model=body.get('model_id'),
        credits=credits,
        generation_id=ids[0] if ids else None,
        prompt=body.get('prompt') or (None if path.startswith('text-to-speech') else body.get('text')),
        voice=path.split('/')[1] if path.startswith('text-to-speech') else None,
    )
    note_file(kept).write_text(json.dumps(row, ensure_ascii=False), encoding='utf-8')


def used(file, kind, library=False, body=None):
    """library: a recording that stands in the repository (the owner's starred sounds, the lines of the talking clips).
    body: the request; it tells the model of a kept recording from before there were notes"""
    f = Path(file)
    n = dict(model=body.get('model_id'), prompt=body.get('prompt')) if body else {}
    n |= json.loads(note_file(f).read_text(encoding='utf-8')) if note_file(f).is_file() else {}
    USED.append(dict(file=f.name, kind=kind, library=library, sha=hashlib.sha256(f.read_bytes()).hexdigest()[:20], **n))


def save(out, sid):
    out = Path(out)
    out.mkdir(exist_ok=True)
    rows, seen = [], set()
    for r in USED:
        if (r['sha'], r['kind']) not in seen:
            seen.add((r['sha'], r['kind']))
            rows.append(r)
    (out / NAME).write_text(
        json.dumps(dict(story=sid, credits_this_run=SPENT[0], sounds=rows), ensure_ascii=False, indent=1),
        encoding='utf-8',
    )
    print(f'Audio: {len(rows)} recordings, {SPENT[0]} credits in this run')


# ---- how loud


def loudest(x, sr):
    """the level of the loud moments, in pieces of 0.4 s"""
    import numpy as np

    n = int(0.4 * sr)
    k = len(x) // n
    if not k:
        return 0.0
    r = np.sqrt(np.mean(np.asarray(x[: k * n], float).reshape(k, n) ** 2, axis=1))
    return float(np.percentile(r[r > 1e-4], 90)) if (r > 1e-4).any() else 0.0


def balance(voice, under, sr, above):
    """the factor (1 or less) that keeps `under` at least `above` dB below the voice"""
    v, u = loudest(voice, sr), loudest(under, sr)
    return min(1.0, v / u / 10 ** (above / 20)) if v and u else 1.0


# ---- before publishing


def models():
    """every model of ElevenLabs that licences.yaml permits"""
    return {m for s in config.licences()['sources'].values() for m in s.get('models') or []}


def load(out):
    f = Path(out) / NAME
    return json.loads(f.read_text(encoding='utf-8')) if f.is_file() else None


def examine(found, sid, old=None):
    """(problems that stop the video, notes)"""
    if not found:
        return ['no list of its sounds (out/audio.json): nobody can tell where they come from'], []
    bad, notes, a = [], [], config.settings()['audio']
    kinds = {r['kind'] for r in found['sounds']}
    bad += [f'there is no {k} from ElevenLabs' for k in ('narration', 'music') if k not in kinds]
    ok = models()
    for r in found['sounds']:
        if not r['library'] and r.get('model') not in ok:
            bad.append(f'{r["kind"]} {r["file"]}: the model {r.get("model")} is not in licences.yaml')
    old = [r for r in (registry() if old is None else old) if r['video'] != sid]
    videos = list(dict.fromkeys(r['video'] for r in old))
    last = set(videos[-a['reuse_window'] :])
    said = [r for r in found['sounds'] if r['kind'] == 'narration']
    again = {}  # a phrase such as "he said" may come back; a real part of an earlier narration may not
    for r in said:
        for v in {o['video'] for o in old if o['sha'] == r['sha']}:
            again[v] = again.get(v, 0) + 1
    for v, n in sorted(again.items()):
        if n > max(1, a['repeated_speech'] * len(said)) or n == len(said):
            bad.append(f'this narration was already heard in {v} ({n} of {len(said)} pieces)')
        else:
            notes.append(f'{n} of {len(said)} pieces of the narration was also heard in {v}')
    for r in found['sounds']:
        if r['kind'] in (
            'fixed line',
            'narration',
        ):  # the greeting, the subscribe line and the goodbye are the channel's own
            continue
        where = {o['video'] for o in old if o['sha'] == r['sha']}
        if r['kind'] == 'music' and where:
            bad.append(f'this music was already heard in {sorted(where)[-1]}')
        elif len(where & last) >= a['reuse_most']:
            notes.append(f'{r["file"]} was heard in {len(where & last)} of the last {len(last)} videos')
    return bad, notes


def tired(old=None):
    """library sounds that need a rest"""
    a = config.settings()['audio']
    old = registry() if old is None else old
    last = list(dict.fromkeys(r['video'] for r in old))[-a['reuse_window'] :]
    count = {}
    for r in old:
        if r['video'] in last and r['library'] and r['kind'] in ('sound effect', 'ambience'):
            count.setdefault(r['file'], set()).add(r['video'])
    return sorted(k for k, v in count.items() if len(v) >= a['reuse_most'])


def riskiest(timing, seconds):
    """the numbers of the lines worth listening to: the first one, then those whose pace is the oddest, `seconds` in all"""
    pace = [len(t) / max(0.2, b - a) for t, (a, b) in zip(timing['text'], timing['lines'])]
    mid = sorted(pace)[len(pace) // 2]
    untimed = [not w for w in timing.get('words') or [None] * len(pace)]
    order = sorted(range(1, len(pace)), key=lambda i: (not untimed[i], -abs(pace[i] - mid)))
    out, left = [], seconds
    for i in [0, *order]:
        d = timing['lines'][i][1] - timing['lines'][i][0]
        if d <= left:
            out.append(i)
            left -= d
    return sorted(out)


def alike(said, script):
    """0..1. Letters only, without spaces: joined words are written in more than one way in Telugu.
    An English word that was heard ("comment") is the same sound as its Telugu spelling (కామెంట్): its place in the script is not counted as wrong"""
    foreign = [] if re.search(r'[a-z]', script, re.I) else re.findall(r'[a-z]+', said, re.I)
    if foreign:
        said = re.sub(r'[a-z]+', ' ', said, flags=re.I)
    a, b = (text.clean(x).replace(' ', '') for x in (said, script))
    if foreign and a and b:
        same = sum(x.size for x in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
        excused = min(len(b) - same, round(1.5 * sum(map(len, foreign))))
        return 2 * same / (len(a) + len(b) - excused)
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if b else 1.0


def transcribe(data, model):
    """what ElevenLabs hears in this WAV, or None when the key may not do this"""
    key, edge = os.environ.get('ELEVENLABS_API_KEY', '').strip(), uuid.uuid4().hex
    if not key:
        return None
    parts = b''.join(
        f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, v in dict(model_id=model, language_code='tel', tag_audio_events='false').items()
    )
    parts += f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="line.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()
    req = urllib.request.Request(
        'https://api.elevenlabs.io/v1/speech-to-text',
        parts + data + f'\r\n--{edge}--\r\n'.encode(),
        {'Content-Type': f'multipart/form-data; boundary={edge}', 'xi-api-key': key},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())['text']
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as e:
        print(f'::warning::pronunciation not checked ({type(e).__name__} {getattr(e, "code", "")})')
        return None


def cut(video, a, b):
    raw = sp.run(
        ['ffmpeg', '-v', 'error', '-ss', f'{a:.2f}', '-t', f'{b - a:.2f}', '-i', str(video), '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'],
        capture_output=True,
    ).stdout  # fmt: skip
    f = io.BytesIO()
    with wave.open(f, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(raw)
    return f.getvalue()


def listen(video, timing, ask=transcribe):
    """{'lines': [{line, script, heard, alike}], 'problems': [...], 'checked': bool}"""
    from . import media

    c = config.settings()['audio']['pronunciation']
    out = dict(checked=False, lines=[], problems=[], model=c['model'])
    if not timing or not c['listen_seconds']:
        return out
    for i in riskiest(timing, c['listen_seconds']):
        a, b = (media.shift(x, timing) for x in timing['lines'][i])
        said = ask(cut(video, max(0, a - 0.1), b + 0.15), c['model'])
        if said is None:
            return out  # no permission: one try is enough
        n = alike(said, timing['text'][i])
        out['lines'].append(dict(line=i + 1, script=timing['text'][i], heard=said, alike=round(n, 2)))
        if n < c['alike']:
            out['problems'].append(f'line {i + 1} may be mispronounced ({n:.0%} understood): {timing["text"][i][:60]}')
    out['checked'] = True
    return out


# ---- the registry of all audio


def remember(found, sid, video, commercial, day=None):
    """history/audio.jsonl: one line per sound and video. A video made again replaces its own lines"""
    rows = [r for r in registry() if r['video'] != sid]
    for r in (found or {}).get('sounds') or []:
        rows.append(
            dict(
                file=r['file'],
                video=sid,
                kind=r['kind'],
                library=r['library'],
                made=r.get('made'),
                model=r.get('model'),
                commercial_use=commercial,
                generation_id=r.get('generation_id'),
                credits=r.get('credits'),
                voice=r.get('voice'),
                prompt=r.get('prompt'),
                sha=r['sha'],
                video_sha256=video,
                noted=day or datetime.date.today().isoformat(),
            )
        )
    config.HISTORY.mkdir(exist_ok=True)
    (config.HISTORY / 'audio.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8'
    )


def month(day, old=None):
    """credits that ElevenLabs charged for the recordings made in this month"""
    seen = {}
    for r in registry() if old is None else old:
        if (r.get('made') or '')[:7] == day[:7] and r.get('credits'):
            seen[r['sha']] = r['credits']
    return sum(seen.values())
