"""Telugu narration with ElevenLabs + English subtitle timing.  -> data/narration.wav, data/lines.json, data/words.json

  scripts/py scripts/voice_te.py <project>                 ElevenLabs voice (needs ELEVENLABS_API_KEY, see below)
  scripts/py scripts/voice_te.py <project> --estimate      no voice, no API: estimated timing to preview the cut
  scripts/py scripts/voice_te.py <project> --audio my.m4a  YOUR OWN Telugu recording instead of ElevenLabs
  scripts/py scripts/voice_te.py --list                    the voices in your ElevenLabs account (pick a Telugu one)
  scripts/py scripts/voice_te.py <project> --cost          characters this script will use, without calling the API

script.json (Telugu mode):
  { "lang": "te", "el_voice": "<ElevenLabs voice id>", "el_model": "eleven_v4", "lead": 0.45, "outro": 0.9, "gap": 0.32,
    "lines": [ { "text": "<Telugu, exactly as spoken>", "en": "<English meaning of this line>",
                 "caps": "ENGLISH | *CAPTION | CHUNKS" }, ... ] }
"text" is spoken. "en" is what the English subtitles and Wd('word', line) use, so shots key on English words.
Subtitles follow each Telugu line's real start and end; the English words are spread across the line by length
(a translation can't match word for word).

API key: export ELEVENLABS_API_KEY=... (e.g. in ~/.zshrc), or put the key alone in ~/.faceless-shorts/elevenlabs.key
(chmod 600). Voice: "el_voice" in script.json, or export ELEVENLABS_VOICE_ID=... . The key is never written anywhere.
Lines are grouped into whole sentences; each sentence is one request (with the neighbouring sentences sent as
context so the intonation flows), then "gap" seconds of silence. Cut times inside a sentence come from ElevenLabs'
character timestamps; if the model returns none, cuts are placed by length and snapped to pauses.
Only the standard library, numpy, scipy and ffmpeg are needed.
"""

import argparse
import base64
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from scipy.io import wavfile

SR = 24000
API = 'https://api.elevenlabs.io/v1'
HOME = Path(os.environ.get('FACELESS_HOME', Path.home() / '.faceless-shorts'))


# ---------- ElevenLabs ----------
def api_key():
    k = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    f = HOME / 'elevenlabs.key'
    if not k and f.exists():
        k = f.read_text().strip()
    if not k:
        raise SystemExit(
            'No ElevenLabs key: export ELEVENLABS_API_KEY=... or save it in ~/.faceless-shorts/elevenlabs.key'
        )
    return k


def call(method, path, body=None, query=''):
    req = urllib.request.Request(
        f'{API}{path}{query}',
        method=method,
        headers={'xi-api-key': api_key(), 'Content-Type': 'application/json', 'Accept': 'application/json'},
        data=json.dumps(body).encode() if body is not None else None,
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            raw = r.read()
            ctype = r.headers.get('Content-Type', '')
            return json.loads(raw) if 'json' in ctype else raw
    except urllib.error.HTTPError as e:
        msg = e.read().decode('utf-8', 'replace')[:600]
        err = RuntimeError(f'ElevenLabs {e.code} on {path}: {msg}')
        err.code = e.code
        raise err from None


def decode(audio_bytes):
    """any audio ElevenLabs returns -> float mono at SR, via ffmpeg"""
    out = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-ac', '1', '-ar', str(SR), '-f', 'f32le', 'pipe:1'],
        input=audio_bytes,
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(out, dtype=np.float32).astype(np.float64)


def synth(text, S, prev_text, next_text):
    """-> (audio, char_times or None) ; char_times = list of (start, end) per character of `text`"""
    voice = S.get('el_voice') or os.environ.get('ELEVENLABS_VOICE_ID')
    if not voice:
        raise SystemExit(
            'No voice: set "el_voice" in script.json (an ElevenLabs voice id; see --list) or ELEVENLABS_VOICE_ID'
        )
    body = {'text': text, 'model_id': S.get('el_model', 'eleven_v4'), 'language_code': S.get('lang', 'te')}
    if S.get('el_settings'):
        body['voice_settings'] = S['el_settings']
    if prev_text:
        body['previous_text'] = prev_text
    if next_text:
        body['next_text'] = next_text
    try:
        r = call('POST', f'/text-to-speech/{voice}/with-timestamps', body)
        x = decode(base64.b64decode(r['audio_base64']))
        al = r.get('alignment') or r.get('normalized_alignment')
        if al and al.get('characters'):
            return x, map_chars(text, al)
        return x, None
    except RuntimeError as e:
        if getattr(e, 'code', 0) not in (400, 404, 422):
            raise  # auth, quota, rate limit, server errors: stop
        print(f'  (timestamps not available: {e}; using plain synthesis)', flush=True)
        return decode(call('POST', f'/text-to-speech/{voice}', body)), None


def map_chars(text, al):
    """align ElevenLabs' character list back onto our text -> [(s, e)] per character of text (None where unmatched)"""
    chars = ''.join(al['characters'])
    st = al['character_start_times_seconds']
    en = al['character_end_times_seconds']
    out = [None] * len(text)
    for b in SequenceMatcher(None, text, chars, autojunk=False).get_matching_blocks():
        for k in range(b.size):
            out[b.a + k] = (st[b.b + k], en[b.b + k])
    return out


# ---------- audio helpers (same idea as voice.py) ----------
def trim(x, thr=0.008):
    idx = np.where(np.abs(x) > thr * max(1e-9, np.abs(x).max() / 0.9))[0]
    if not len(idx):
        return x, 0.0
    a = max(0, idx[0] - int(0.01 * SR))
    b = min(len(x), idx[-1] + int(0.03 * SR))
    return x[a:b], a / SR


def silences(x, thr=0.012, min_len=0.06):
    hop = int(0.01 * SR)
    n = len(x) // hop
    if n == 0:
        return []
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1))
    quiet = rms < thr * np.abs(x).max()
    out, st = [], None
    for f, q in enumerate(quiet):
        if q and st is None:
            st = f
        if (not q or f == n - 1) and st is not None:
            if (f - st) * 0.01 >= min_len:
                out.append((st * 0.01, f * 0.01))
            st = None
    return out


def weight(s):
    """speaking length of a Telugu/English string: letters + vowel signs count, spaces and punctuation don't"""
    return max(1, len(re.sub(r'[\s\.,!?;:"\'()\-–—…]', '', s)))


def cuts_by_length(x, parts):
    """cut points inside x for len(parts) pieces, by length, snapped to the nearest pause -> [(a, b)] spans"""
    n = len(x) / SR
    L = np.array([weight(p) for p in parts], float)
    pauses = silences(x)
    bounds = [(0.0, 0.0)]
    for c in np.cumsum(L)[:-1] / L.sum() * n:
        near = [p for p in pauses if abs((p[0] + p[1]) / 2 - c) < 0.45]
        bounds.append(min(near, key=lambda p: abs((p[0] + p[1]) / 2 - c)) if near else (c, c))
    bounds.append((n, n))
    return [(bounds[j][1], bounds[j + 1][0]) for j in range(len(parts))]


def spans_from_chars(text, parts, ct, x_len, offset):
    """per-part (start, end) inside the trimmed sentence audio, from character times"""
    spans, pos = [], 0
    for p in parts:
        i0 = text.index(p, pos)
        i1 = i0 + len(p)
        pos = i1
        idx = [k for k in range(i0, i1) if ct[k] is not None and not text[k].isspace()]
        if not idx:
            spans.append(None)
            continue
        spans.append((max(0.0, ct[idx[0]][0] - offset), min(x_len, ct[idx[-1]][1] - offset)))
    if any(s is None for s in spans):
        return None
    return spans


# ---------- words: English subtitles spread across each Telugu line ----------
def english_words(S, lines):
    words = []
    for i, ln in enumerate(S['lines']):
        en = (ln.get('en') or '').strip()
        if not en:
            raise SystemExit(f'line {i} has no "en" (the English meaning for the subtitles)')
        toks = [w for w in en.split() if re.sub(r'[^A-Za-z0-9]', '', w)]
        wts = [
            weight(w) + 2.5 + (2.5 if w.endswith(',') else 4.5 if re.search(r'[.?!]$', w) and k < len(toks) - 1 else 0)
            for k, w in enumerate(toks)
        ]
        lo, hi = lines[i]['start'], lines[i]['end']
        c = lo
        tot = sum(wts)
        for w, wt in zip(toks, wts):
            d = (hi - lo) * wt / tot
            words.append({'w': w, 'line': i, 's': round(c, 3), 'e': round(c + d * 0.9, 3)})
            c += d
    return words


def groups_of(S):
    groups, cur = [], []
    for i, ln in enumerate(S['lines']):
        cur.append(i)
        if re.search(r'[.?!।]["\')]*$', ln['text'].strip()) or ln.get('break') or i == len(S['lines']) - 1:
            groups.append(cur)
            cur = []
    return groups


def write(P, S, y, lines, extra):
    (P / 'data').mkdir(exist_ok=True)
    dur = len(y) / SR if y is not None else lines[-1]['end'] + float(S.get('outro', 0.9))
    if y is not None:
        y = y / (np.abs(y).max() + 1e-9) * 0.9
        wavfile.write(P / 'data/narration.wav', SR, (y * 32767).astype(np.int16))
    elif (P / 'data/narration.wav').exists():
        (P / 'data/narration.wav').unlink()  # stale voice from an earlier run would not match the estimate
    (P / 'data/lines.json').write_text(
        json.dumps(
            {'duration': round(dur, 3), 'lang': S.get('lang', 'te'), **extra, 'lines': lines},
            indent=1,
            ensure_ascii=False,
        )
    )
    words = english_words(S, lines)
    (P / 'data/words.json').write_text(json.dumps(words, indent=1, ensure_ascii=False))
    (P / 'data/words.txt').write_text(
        '\n'.join(f'{w["s"]:7.2f} {w["e"]:7.2f}  L{w["line"]:<2d} {w["w"]}' for w in words)
    )
    for l in lines:
        print(
            f'{l["i"]:2d} {l["start"]:6.2f}-{l["end"]:6.2f}  {l["text"]}  |  {S["lines"][l["i"]].get("en", "")}',
            flush=True,
        )
    print(
        f'{dur:.2f} s · data/lines.json + data/words.json ({len(words)} English subtitle words)'
        + (' + data/narration.wav' if y is not None else '')
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--estimate', action='store_true')
    ap.add_argument('--audio')
    ap.add_argument('--cost', action='store_true')
    ap.add_argument('--cps', type=float, default=12.0, help='estimate only: spoken Telugu characters per second')
    a = ap.parse_args()
    if a.list:
        for v in call('GET', '/voices').get('voices', []):
            lab = v.get('labels') or {}
            print(f'{v["voice_id"]}  {v.get("name", "")}  [{", ".join(f"{k}={x}" for k, x in lab.items() if x)}]')
        print(
            '\nNo Telugu voice listed? Add one from the ElevenLabs Voice Library (filter: Telugu) to "My Voices", then run --list again.'
        )
        return
    if not a.project:
        ap.error('project folder missing')
    P = Path(a.project)
    S = json.loads((P / 'script.json').read_text())
    for i, ln in enumerate(S['lines']):
        if not ln.get('en'):
            raise SystemExit(f'line {i} has no "en" (English subtitle text)')
    chars = sum(len(ln['text']) for ln in S['lines'])
    if a.cost:
        print(
            f'{chars} characters of Telugu ({len(groups_of(S))} requests). ElevenLabs bills by characters; check your plan.'
        )
        return

    lead, outro = float(S.get('lead', 0.45)), float(S.get('outro', 0.9))
    if a.estimate:
        t, lines = lead, []
        for g in groups_of(S):
            for i in g:
                d = weight(S['lines'][i]['text']) / a.cps
                lines.append({'i': i, 'text': S['lines'][i]['text'], 'start': round(t, 3), 'end': round(t + d, 3)})
                t += d + 0.12
            t += float(S['lines'][g[-1]].get('gap', S.get('gap', 0.32)))
        return write(P, S, None, lines, {'estimated': True})

    if a.audio:  # own recording: line times by length, snapped to pauses
        x, off = trim(decode(Path(a.audio).read_bytes()))
        parts = [ln['text'] for ln in S['lines']]
        spans = cuts_by_length(x, parts)
        y = np.concatenate([np.zeros(int(lead * SR)), x, np.zeros(int(outro * SR))])
        lines = [
            {'i': i, 'text': parts[i], 'start': round(lead + s, 3), 'end': round(lead + e, 3)}
            for i, (s, e) in enumerate(spans)
        ]
        return write(P, S, y, lines, {'voice': 'own recording'})

    print(
        f'ElevenLabs: {chars} characters, model {S.get("el_model", "eleven_v4")}, language {S.get("lang", "te")}',
        flush=True,
    )
    G = groups_of(S)
    out = [np.zeros(int(lead * SR))]
    t = lead
    lines = [None] * len(S['lines'])
    texts = [' '.join(S['lines'][i]['text'].strip() for i in g) for g in G]
    for gi, g in enumerate(G):
        text = texts[gi]
        parts = [S['lines'][i]['text'].strip() for i in g]
        raw, ct = synth(text, S, texts[gi - 1] if gi else None, texts[gi + 1] if gi + 1 < len(G) else None)
        x, off = trim(raw)
        spans = spans_from_chars(text, parts, ct, len(x) / SR, off) if ct else None
        if spans is None:
            spans = cuts_by_length(x, parts)
        for (s, e), i in zip(spans, g):
            lines[i] = {
                'i': i,
                'text': S['lines'][i]['text'],
                'start': round(t + s, 3),
                'end': round(t + max(e, s + 0.2), 3),
            }
        gap = np.zeros(int(float(S['lines'][g[-1]].get('gap', S.get('gap', 0.32))) * SR))
        out += [x, gap]
        t += (len(x) + len(gap)) / SR
    out.append(np.zeros(int(outro * SR)))
    write(
        P,
        S,
        np.concatenate(out),
        lines,
        {'voice': S.get('el_voice') or os.environ.get('ELEVENLABS_VOICE_ID'), 'model': S.get('el_model', 'eleven_v4')},
    )


if __name__ == '__main__':
    main()
