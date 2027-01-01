"""Telugu narration with ElevenLabs. Replies are kept in mt-audio, so a rerun never pays twice for the same line.
Never logs response bodies, headers or credential values."""

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from quality import audio

SR = 44100
HEADERS = {}  # of the last answer: what it cost and its id
CACHE = Path('mt-audio')
MODELS = ['eleven_v4', 'eleven_v3']  # the second is used when the account cannot use the first


def setting(key):
    value = os.environ.get(key, '').strip()
    if not value:
        raise SystemExit(f'Missing repository setting {key}')
    return value


def request(path, body):
    req = urllib.request.Request(
        f'https://api.elevenlabs.io/v1/{path}',
        json.dumps(body).encode(),
        {'Content-Type': 'application/json', 'xi-api-key': setting('ELEVENLABS_API_KEY')},
    )
    for step in range(3):
        try:
            with urllib.request.urlopen(req, timeout=150) as r:
                HEADERS.clear()
                HEADERS.update(r.headers.items())
                return r.read()
        except urllib.error.HTTPError as e:
            try:
                why = json.loads(e.read())['detail']['status']
            except Exception:
                why = ''
            if e.code in (400, 404, 422):
                raise ValueError(f'ElevenLabs: HTTP {e.code} {str(why)[:80]}') from None
            if e.code not in (429, 500, 502, 503, 504) or step == 2:
                raise SystemExit(f'ElevenLabs: HTTP {e.code} {str(why)[:80]}') from None
        except (TimeoutError, urllib.error.URLError):
            if step == 2:
                raise SystemExit('ElevenLabs: connection failed') from None
        time.sleep(8 * (step + 1))


def place(line):
    """(voice, request, kept reply, recording in the repository that his talking clips belong to) of a line; the files may not exist yet"""
    voice = quote(os.environ.get('MEEKU_VOICE_ID', '').strip() or setting('ELEVENLABS_VOICE_ID'), safe='')
    body = dict(text=line, language_code='te', model_id=MODELS[0])
    kept = CACHE / hashlib.sha256(json.dumps([voice, body], sort_keys=True).encode()).hexdigest()[:24]
    return voice, body, kept, Path(__file__).parent / 'talking' / f'{kept.name}.json'


def recorded(line):
    """this line costs nothing any more"""
    return any(f.is_file() for f in place(line)[2:])


def speak(line):
    while True:
        voice, body, kept, fixed = place(line)
        if fixed.is_file():
            audio.used(fixed, 'fixed line', library=True)
            return fixed.read_bytes()
        if kept.is_file():
            audio.used(kept, 'narration', body=body)
            return kept.read_bytes()
        audio.before(f'text-to-speech/{voice}', body)
        try:
            data = request(f'text-to-speech/{voice}/with-timestamps', body)
        except ValueError as e:
            if len(MODELS) == 1:
                raise SystemExit(str(e)) from None
            print(f'{MODELS.pop(0)} not available ({e}): using {MODELS[0]}', flush=True)
            continue
        CACHE.mkdir(exist_ok=True)
        kept.write_bytes(data)
        audio.paid(kept, f'text-to-speech/{voice}', body, HEADERS)
        audio.used(kept, 'narration', body=body)
        return data


def extra(path, body, kind, own=''):
    """music, ambience or a sound effect from ElevenLabs. Without it there is no video: nothing else is put in its place.
    own: the story whose own piece this is, so that no two stories ever share one"""
    kept = (
        CACHE / hashlib.sha256(json.dumps([path, body] + [own] * bool(own), sort_keys=True).encode()).hexdigest()[:24]
    )
    if not kept.is_file():
        audio.before(path, body)
        try:
            data = request(path, body)
        except ValueError as e:
            raise SystemExit(f'{kind} not made: {e}') from None
        CACHE.mkdir(exist_ok=True)
        kept.write_bytes(data)
        audio.paid(kept, path, body, HEADERS)
    try:
        x = decode(kept.read_bytes())
        if not (len(x) > SR // 4 and np.isfinite(x).all() and np.max(np.abs(x)) > 0.01):
            raise ValueError('silence')
    except (ValueError, subprocess.CalledProcessError) as e:
        kept.unlink()
        raise SystemExit(
            f'{kind} from ElevenLabs is unusable ({type(e).__name__}): the next start asks again'
        ) from None
    audio.used(kept, kind, body=body)
    return x


def decode(data):
    return np.frombuffer(
        subprocess.check_output(
            ['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-ac', '1', '-ar', str(SR), '-f', 'f32le', 'pipe:1'], input=data
        ),
        '<f4',
    )


def words(line, alignment):
    """[start, end] in seconds of every word that is heard (voice directions such as [laughs] left out), or None when unclear"""
    try:
        chars = list(
            zip(
                alignment['characters'],
                alignment['character_start_times_seconds'],
                alignment['character_end_times_seconds'],
                strict=True,
            )
        )
    except (KeyError, TypeError, ValueError):
        return None
    out, fresh, inside = [], True, False
    for c, a, b in chars:
        if c == '[':
            inside = True
        if inside or c.isspace():
            fresh = True
            if c == ']':
                inside = False
        elif fresh:
            out.append([a, b])
            fresh = False
        else:
            out[-1][1] = b
    return out if len(out) == len(re.sub(r'\[[a-z ,]+\]', ' ', line).split()) else None


def narrate(line):
    """the spoken line, trimmed, at SR, and the time of each of its words in it (or None)"""
    reply = json.loads(speak(line))
    pcm = subprocess.check_output(
        ['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-ac', '1', '-ar', str(SR), '-f', 'f32le', 'pipe:1'],
        input=base64.b64decode(reply['audio_base64']),
    )
    x = np.frombuffer(pcm, '<f4')
    active = np.flatnonzero(np.abs(x) > 0.003)
    if not len(active):
        raise SystemExit('ElevenLabs returned silence')
    first = max(0, active[0] - SR // 25)
    x = x[first : active[-1] + SR // 12]
    end = len(x) / SR
    times = words(line, reply.get('alignment'))
    if not times:
        print('No word timing for this line: its subtitle is spread evenly', flush=True)
    return x, times and [[min(end, max(0, t - first / SR)) for t in w] for w in times]


def credits_left():
    """characters left this month, or None if the key may not read it"""
    req = urllib.request.Request(
        'https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': setting('ELEVENLABS_API_KEY')}
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read())
        return int(d['character_limit']) - int(d['character_count'])
    except Exception:
        return None


def voices():
    """the voices in this ElevenLabs account"""
    req = urllib.request.Request(
        'https://api.elevenlabs.io/v1/voices', headers={'xi-api-key': setting('ELEVENLABS_API_KEY')}
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())['voices']
    except urllib.error.HTTPError as e:
        raise SystemExit(f'ElevenLabs voices: HTTP {e.code}') from None


if __name__ == '__main__':  # names only, never IDs or keys
    now = os.environ.get('ELEVENLABS_VOICE_ID', '').strip()
    for v in voices():
        l = v.get('labels') or {}
        langs = ','.join(sorted({x.get('language') or '' for x in v.get('verified_languages') or []}))
        print(
            ('NOW -> ' if v['voice_id'] == now else '       ')
            + ' | '.join(
                str(x)
                for x in (
                    v['name'],
                    l.get('gender'),
                    l.get('language'),
                    l.get('accent'),
                    l.get('age'),
                    l.get('use_case') or l.get('use case'),
                    v.get('category'),
                    langs,
                )
            )
        )
