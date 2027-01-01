"""Puts the channel's two-second logo intro (meeku/clips/intro.mp4) into a finished episode, after its opening question.
python meeku/series/addintro.py EPISODE_DIR NEW_DIR SECOND   (run once, on the version without the intro)"""
import json, shutil, sys
from pathlib import Path
sys.path.insert(0, 'meeku')
import intro
src, new, at = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3])
t = json.loads((src / 'timing.json').read_text(encoding='utf-8'))
assert t['intro'] == 0 and at in t['cuts'], 'this one has the intro, or there is no cut here'
shutil.copytree(src, new, dirs_exist_ok=True)
intro.ENCODE = '-c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 200k -movflags +faststart'.split()
# the last word ends close to the cut: a shorter fade than in the daily videos, so that nothing of it is lost
code = Path('meeku/intro.py').read_text(encoding='utf-8').replace('st={at - 0.25}:d=0.25', 'st={at - 0.12}:d=0.12')
# the film's own change of scene runs five frames on both sides of the cut: the clean pictures before and after it stand there instead
a, c = "trim=end_frame={frame},setpts=PTS-STARTPTS,{even},{hold}", "trim=start_frame={frame},setpts=PTS-STARTPTS,{even}"
assert a in code and c in code
code = code.replace(a, 'trim=end_frame={frame - 5},setpts=PTS-STARTPTS,{even},tpad=stop_mode=clone:stop_duration={MELT + 5 / FPS}')
code = code.replace(c, 'trim=start_frame={frame + 5},setpts=PTS-STARTPTS,{even},tpad=start_mode=clone:start_duration={5 / FPS}')
own = dict(vars(intro)); exec(code[code.index('def put'):code.index('def seconds')], own)
own['put'](new / 'short.mp4', 'meeku/clips/intro.mp4', round(at * 30))
t |= dict(intro_at=at, intro=2)
(new / 'timing.json').write_text(json.dumps(t, ensure_ascii=False), encoding='utf-8')
