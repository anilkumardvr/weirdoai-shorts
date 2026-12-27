"""Telugu narration with ElevenLabs. Replies are kept in mt-audio, so a rerun never pays twice for the same line.
Never logs response bodies, headers or credential values."""

import base64
import hashlib
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote

import numpy as np

SR = 44100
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


def speak(line):
    voice = quote(os.environ.get('MEEKU_VOICE_ID', '').strip() or setting('ELEVENLABS_VOICE_ID'), safe='')
    while True:
        body = dict(text=line, language_code='te', model_id=MODELS[0])
        kept = CACHE / hashlib.sha256(json.dumps([voice, body], sort_keys=True).encode()).hexdigest()[:24]
        fixed = (
            Path(__file__).parent / 'talking' / f'{kept.name}.json'
        )  # the recordings that his talking clips belong to
        if fixed.is_file():
            return fixed.read_bytes()
        if kept.is_file():
            return kept.read_bytes()
        try:
            data = request(f'text-to-speech/{voice}/with-timestamps', body)
        except ValueError as e:
            if len(MODELS) == 1:
                raise SystemExit(str(e)) from None
            print(f'{MODELS.pop(0)} not available ({e}): using {MODELS[0]}', flush=True)
            continue
        CACHE.mkdir(exist_ok=True)
        kept.write_bytes(data)
        return data


def extra(path, body):
    """music or a sound effect from ElevenLabs, or None: welcome, but never worth losing the video for"""
    kept = CACHE / hashlib.sha256(json.dumps([path, body], sort_keys=True).encode()).hexdigest()[:24]
    try:
        if not kept.is_file():
            data = request(path, body)
            CACHE.mkdir(exist_ok=True)
            kept.write_bytes(data)
        x = np.frombuffer(
            subprocess.check_output(
                ['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-ac', '1', '-ar', str(SR), '-f', 'f32le', 'pipe:1'],
                input=kept.read_bytes(),
            ),
            '<f4',
        )
        return x if len(x) > SR // 4 and np.isfinite(x).all() and np.max(np.abs(x)) > 0.01 else None
    except (SystemExit, ValueError, subprocess.CalledProcessError) as e:
        print(f'::warning::{path} skipped: {e}', flush=True)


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
