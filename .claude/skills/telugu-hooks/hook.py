#!/usr/bin/env python3
"""Score Telugu Shorts hooks. A checklist, not a view predictor.
  python3 hook.py hooks.txt | --hook "line" | --json hooks.txt"""
import json, re, sys, unicodedata
from pathlib import Path

BRAND = re.compile(r'^\s*మీకు\s+తెలుసా\s*[?!,.]*\s*')
ASK = 'ఎందుకు ఎలా ఏమవుతుంది ఏమిటి ఏంటి ఎవరు ఎక్కడ ఎప్పుడు ఎంత ఏది ఏమి'.split()
DAILY = ('నీళ్ల నీరు తాగ తిన తింటే భోజన అన్నం టీ కాఫీ పెరుగు చికెన్ గుడ్డు పాలు చక్కెర ఉప్పు చూయింగ్ నిద్ర పడుకు ఫోన్ '
         'స్నానం జుట్టు కడుపు కడుపులో గుండె మెదడు కళ్ల పళ్ల చేతు వేళ్ల నడ కూర్చు ఇంట్లో వంట ఎండ చలి వాన తుమ్ము రోజూ '
         'రాత్రి ఉదయ పిల్లల అమ్మ మీ మీరు మన').split()
PULL = ('నిజమేనా నిజమా అపోహ రహస్య ప్రమాద ఆగిపో చనిపో పోతుంద వస్తుంద ఉంటుంద జరుగుతుంద అవుతుంద మానేశా వదిలేశా '
        'ఎవరికీ ఎప్పటికీ ఒక్క కానీ తప్పు ఎందుకు ఏమవుతుంది').split()
PUNCT = re.compile(r'[^\w\u0C00-\u0C7F]+')


def toks(t): return [w for w in PUNCT.split(t) if w]


def syllables(t):
    """Spoken length: Telugu consonants not killed by a virama + independent vowels; about 2 per 3 Latin letters."""
    n = 0
    for i, c in enumerate(t):
        o = ord(c)
        if 0x0C05 <= o <= 0x0C14: n += 1
        elif 0x0C15 <= o <= 0x0C39 or 0x0C58 <= o <= 0x0C5A: n += t[i + 1:i + 2] != '్'
    return n + round(sum(len(w) for w in re.findall(r'[A-Za-z]+', t)) * 0.45) + 2 * len(re.findall(r'\d', t))


def hits(ws, stems): return sum(any(w.startswith(s) if len(s) > 2 else w == s for s in stems) for w in ws)


def score(line):
    line = unicodedata.normalize('NFC', line.strip())
    m = BRAND.match(line); body = line[m.end():] if m else line
    ws = toks(body); syl = syllables(line); secs = syl / 6.5
    asks = body.rstrip(' "”\'').endswith('?'); qword = hits(ws, ASK) > 0
    p = {
        'OPENING': 100 if m else 20,
        'QUESTION': (60 if asks else 0) + (40 if qword or re.search(r'[ాో]\s*\?', body) else 0),
        'EVERYDAY': min(100, 25 + 30 * hits(ws, DAILY)),
        'PULL': min(100, 25 + 35 * hits(ws, PULL) + (15 if re.search(r'\d|ఏడేళ్ల|వంద|వెయ్యి|లక్ష|కోట్ల|రెండు|మూడు|పది', body) else 0)),
        'LENGTH': 0 if not ws else 100 if 2.5 <= secs <= 6 else max(10, round(100 - 22 * (2.5 - secs if secs < 2.5 else secs - 6))),
    }
    if not ws: p = {k: 0 for k in p}
    v = round(.6 * sum(p.values()) / 5 + .4 * min(p.values()))
    return {'hook': line, 'seconds': round(secs, 1), 'checks': p, 'score': v,
            'band': 'STRONG' if v >= 72 else 'WORKABLE' if v >= 52 else 'WEAK', 'weakest': min(p, key=p.get)}


FIX = {'OPENING': 'start with "మీకు తెలుసా?"', 'QUESTION': 'end on one clear question (ఎందుకు, ఏమవుతుంది, ...తుందా?)',
       'EVERYDAY': 'tie it to something viewers do daily (food, sleep, phone, body)',
       'PULL': 'name the surprise, myth or consequence', 'LENGTH': 'aim for about 3 to 6 spoken seconds'}


def main():
    a = sys.argv[1:]; js = '--json' in a; a = [x for x in a if x != '--json']
    if a[:1] == ['--hook'] and len(a) > 1: lines = [a[1]]
    elif a and Path(a[0]).is_file(): lines = Path(a[0]).read_text(encoding='utf-8-sig').splitlines()
    else: sys.exit(__doc__)
    r = sorted((score(x) for x in lines if x.strip()), key=lambda x: -x['score'])
    if js: return print(json.dumps(r, ensure_ascii=False, indent=1))
    for x in r:
        print(f"\n{x['score']:3d} {x['band']}  (~{x['seconds']} s)  {x['hook']}")
        print('    ' + '  '.join(f'{k} {v}' for k, v in x['checks'].items()))
        if x['checks'][x['weakest']] < 80: print(f"    fix {x['weakest']}: {FIX[x['weakest']]}")


if __name__ == '__main__': main()
