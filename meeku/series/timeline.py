"""The recorded voice, cut to the lines that are used, and the subtitle times. python timeline.py VOICE_DIR VOICE2_DIR STORY.yaml OUT_DIR"""
import json, re, sys
from pathlib import Path
import numpy as np, yaml
from scipy.io import wavfile
VS, STORY, OUT = [Path(x) for x in sys.argv[1:3]], yaml.safe_load(open(sys.argv[3], encoding='utf-8')), Path(sys.argv[4])
DS = [json.loads((v / 'lines.json').read_text()) for v in VS]
XS = [wavfile.read(v / 'narration.wav') for v in VS]
START = {int(k): v for k, v in STORY['cut'].items()}  # line of the recording: second in the film
sr = XS[0][0]
y, caps = np.zeros(int(STORY['seconds'] * sr), np.int16), []
for k, s in START.items():
    n = k > 9 and len(VS) > 1 and VS[0] != VS[1]
    d, x, q = DS[n], XS[n][1], k - 1 - 9 * n
    a, b = d['lines'][q]
    seg = x[int((a - .03) * sr): int((b + .05) * sr)]
    i = int((s - .03) * sr); y[i:i + len(seg)] = seg
    line = re.sub(r'\[[a-z ]+\]', ' ', STORY['recorded'][k]).replace('ఏఐ', 'AI').split()
    w = [t - a + s for t in d['words'][q]]
    assert len(w) == len(line), (k, len(w), len(line))
    i = next((i for i in range(len(line)) if line[i:i + 3] == ['రెండు', 'వేల', 'ముప్పై']), None)
    if i is not None: line[i:i + 3], w[i:i + 3] = ['2030'], [w[i]]
    i = next((i for i in range(len(line)) if line[i:i + 4] == ['ఒకటి', 'తొమ్మిది', 'మూడు', 'సున్నాకి']), None)
    if i is not None: line[i:i + 4], w[i:i + 4] = ['1930కి'], [w[i]]
    rows, most = [], 21
    for i, q in enumerate(line):
        if rows and len(' '.join(line[j] for j in rows[-1]) + q) < most and not re.search(r'[.!?,]$', line[rows[-1][-1]]): rows[-1].append(i)
        else: rows.append([i])
    for n, r in enumerate(rows):
        caps.append(dict(w=[line[i] for i in r], t=[w[i] for i in r], a=w[r[0]] - .04, b=(w[rows[n + 1][0]] - .04) if n + 1 < len(rows) else b - a + s + .2))
wavfile.write(OUT / 'voice.wav', sr, y)
(OUT / 'timeline.json').write_text(json.dumps(dict(captions=caps, handle=yaml.safe_load(open(str(Path(__file__).parents[2] / 'config/brand.yaml'), encoding='utf-8'))['handle']), ensure_ascii=False), encoding='utf-8')
print(len(caps), 'subtitles')
