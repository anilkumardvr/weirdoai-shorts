"""Check the output: out/short.mp4 (vertical, <= 3 minutes, 9 for a weekend story, has sound), out/meta.json and out/metadata.txt. -> step output `title`."""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
mp4, meta = ROOT / 'out/short.mp4', ROOT / 'out/meta.json'
fail = lambda m: sys.exit(f'::error::{m}')

if not mp4.exists():
    fail('out/short.mp4 is missing: the render did not finish (see the Claude Code step log)')
if not meta.exists():
    fail('out/meta.json is missing')
if not (ROOT / 'out/metadata.txt').exists():
    fail('out/metadata.txt is missing (run ci/finalize_meta.py)')
M = json.loads(meta.read_text(encoding='utf-8'))
for k in ('title', 'description', 'tags', 'sources', 'pillar', 'playlists', 'reminder'):
    if not M.get(k):
        fail(f'meta.json has no "{k}"')
if len(M['title']) > 100:
    fail(f'title is {len(M["title"])} characters; YouTube allows 100')

probe = json.loads(
    subprocess.run(
        [
            'ffprobe',
            '-v',
            'error',
            '-show_entries',
            'format=duration:stream=codec_type,width,height',
            '-of',
            'json',
            str(mp4),
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
)
dur = float(probe['format']['duration'])
v = next((s for s in probe['streams'] if s.get('codec_type') == 'video'), None)
a = next((s for s in probe['streams'] if s.get('codec_type') == 'audio'), None)
if not v or (v['height'] <= v['width']) != bool(M.get('wide')):
    fail('video has the wrong shape')
if not a:
    fail('video has no sound')
most = 560 if M.get('wide') else 180
if dur > most:
    fail(f'video is {dur:.1f} s; this one must be {most} s or less')
vol = subprocess.run(
    ['ffmpeg', '-v', 'info', '-i', str(mp4), '-af', 'volumedetect', '-vn', '-f', 'null', '-'],
    capture_output=True,
    text=True,
).stderr
mean = next((float(l.split(':')[1].split()[0]) for l in vol.splitlines() if 'mean_volume' in l), -99)
if mean < -45:
    fail(f'video is nearly silent ({mean} dB): the Telugu voice is missing')

print(f'OK: {dur:.1f} s, {v["width"]}x{v["height"]}, audio {mean} dB, title: {M["title"]}')
out = os.environ.get('GITHUB_OUTPUT')
if out:
    with open(out, 'a', encoding='utf-8') as f:
        f.write('title=' + M['title'].replace('\n', ' ') + '\n')
