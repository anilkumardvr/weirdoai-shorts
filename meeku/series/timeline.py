"""The recorded voice, cut to the lines that are used, and the subtitle times. python timeline.py VOICE_DIR STORY.yaml OUT_DIR"""
import json, re, sys
from pathlib import Path
import numpy as np, yaml
from scipy.io import wavfile
V, STORY, OUT = Path(sys.argv[1]), yaml.safe_load(open(sys.argv[2], encoding='utf-8')), Path(sys.argv[3])
d = json.loads((V / 'lines.json').read_text())
START = {int(k): v for k, v in STORY['cut'].items()}  # line of the recording: second in the film
sr, x = wavfile.read(V / 'narration.wav')
y, caps = np.zeros(int(STORY['seconds'] * sr), np.int16), []
for k, s in START.items():
    a, b = d['lines'][k - 1]
    seg = x[int((a - .03) * sr): int((b + .05) * sr)]
    i = int((s - .03) * sr); y[i:i + len(seg)] = seg
    line = re.sub(r'\[[a-z ]+\]', ' ', STORY['recorded'][k]).replace('ఏఐ', 'AI').split()
    w = [t - a + s for t in d['words'][k - 1]]
    assert len(w) == len(line), (k, len(w), len(line))
    rows, most = [], 21
    for i, q in enumerate(line):
        if rows and len(' '.join(line[j] for j in rows[-1]) + q) < most and not re.search(r'[.!?,]$', line[rows[-1][-1]]): rows[-1].append(i)
        else: rows.append([i])
    for n, r in enumerate(rows):
        caps.append(dict(w=[line[i] for i in r], t=[w[i] for i in r], a=w[r[0]] - .04, b=(w[rows[n + 1][0]] - .04) if n + 1 < len(rows) else b - a + s + .2))
wavfile.write(OUT / 'voice.wav', sr, y)
(OUT / 'timeline.json').write_text(json.dumps(dict(captions=caps, handle=yaml.safe_load(open('config/brand.yaml', encoding='utf-8'))['handle']), ensure_ascii=False), encoding='utf-8')
print(len(caps), 'subtitles')
