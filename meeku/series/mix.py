"""The sound of an episode: voice, its own music, effects. Same levels as meeku/make.py. From the repository root: python meeku/series/mix.py VOICE_DIR DATA_DIR SECONDS OUT.m4a [STORY.yaml with its own fx]"""
import subprocess as sp, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
sys.path.insert(0, '.')
from quality import audio, config
V, D, N, OUT = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
SR, c = 44100, config.settings()['audio']
n = int(N * SR)
voice = wavfile.read(D / 'voice.wav')[1].astype(float) / 32768
voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
level = lambda x, r, top: x * min(r / np.sqrt(np.mean(x ** 2)), top / np.max(np.abs(x)))
# second, sound, how long, how loud
FX = [(0, '1-0', 2.5, 1.2), (4.72, '1-1', 1.6, 1), (7.25, '7-0', 1.5, .8), (8.75, '2-0', 2, 1), (10.25, '2-1', 1.6, 1), (14.05, '6-0', 1.7, 1), (19.95, '7-0', 1.5, 1),
      (23.45, '5-0', 2, .9), (25.5, '6-0', 2, .9), (27.5, '6-0', 2, .8), (32.3, '7-0', 1.5, .9), (34.95, '5-0', 2.2, .9), (38.75, '2-0', 1.5, .9), (42.0, '5-0', 1.6, .8),
      (43.6, '6-0', 1.4, .8), (45.3, '2-0', 1.6, .8), (48.35, '1-1', 1.3, .7), (49.9, '5-0', 1.4, .8), (52.1, '7-0', 1.3, .7), (55.5, '5-0', 2.3, 1.1), (57.2, '2-0', 1.5, .8)]
if len(sys.argv) > 5:
    import yaml
    E = yaml.safe_load(open(sys.argv[5], encoding='utf-8'))
    FX, BED = E['fx'], E.get('bed', 1)  # bed: a quiet piece of music is lifted to the level of the other episodes
fx = np.zeros(n)
for s, name, d, k in FX:
    x = np.load(V / f'sound{name}.npy').astype(float)
    on = np.flatnonzero(np.abs(x) > .02 * np.max(np.abs(x)))[0]
    x = level(x[on:on + int(d * SR)], .035, .2) * k
    r = min(SR // 4, len(x) // 3); x[-r:] *= np.linspace(1, 0, r); x[:200] *= np.linspace(0, 1, 200)
    i = int(s * SR); x = x[:n - i]; fx[i:i + len(x)] += x
m = level(np.load(V / 'theme.npy').astype(float)[:50 * SR], .045, .3)
bed, f, i = np.zeros(n), 3 * SR, 0
while i < n:
    x = m.copy(); x[:f // 3] *= np.linspace(0, 1, f // 3) if i else 1; x[-f:] *= np.linspace(1, 0, f)
    x = x[:n - i]; bed[i:i + len(x)] += x; i += len(m) - f
bed[-2 * SR:] *= np.linspace(1, 0, 2 * SR)
bed *= audio.balance(voice, bed, SR, c['music_below']) * (.7 * BED if len(sys.argv) > 5 else 1); fx *= audio.balance(voice, fx, SR, c['effects_below'])
QUIETER = .8  # music and effects 20 % lower than before (the owner's wish of 2026-12-31)
bed *= QUIETER; fx *= QUIETER
for k, x in dict(bed=bed, sfx=fx).items(): wavfile.write(D / f'{k}.wav', SR, (32767 * np.clip(x, -.99, .99)).astype(np.int16))
g = ('[1:a]apad,asplit[s][k];[0:a][k]sidechaincompress=threshold=0.04:ratio=5:attack=30:release=450[b];[b][s][2:a]amix=inputs=3:duration=first:normalize=0,'
     'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]')
sp.run(['ffmpeg', '-v', 'error', '-y', '-i', D / 'bed.wav', '-i', D / 'voice.wav', '-i', D / 'sfx.wav', '-filter_complex', g, '-map', '[a]', '-t', str(N), '-c:a', 'aac', '-b:a', '192k', OUT], check=True)
