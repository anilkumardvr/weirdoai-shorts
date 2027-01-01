"""The papers an episode needs for the quality gate. python package.py VOICE_DIR VOICE2_DIR STORY_ID OUT_DIR
Writes meeku/stories/STORY_ID.yaml (the lines of the film, in their order), and in OUT_DIR timing.json and audio.json."""
import json, re, sys
from pathlib import Path
import yaml
V, SID, OUT = [Path(x) for x in sys.argv[1:3]], sys.argv[3], Path(sys.argv[4])
here = Path(__file__).parent
E = yaml.safe_load((here / f'ep{int(SID[-2:])}.yaml').read_text(encoding='utf-8'))
D = [json.loads((v / 'lines.json').read_text()) for v in V]
cuts = json.loads(re.search(r'CUTS=(\[[^]]*\])', (here / ('scenes.js' if SID.endswith('01') else f'ep{int(SID[-2:])}.js')).read_text(encoding='utf-8'))[1])
shots, english, text, lines, words = [], [], [], [], []
for k, parts in E['parts'].items():
    n, q = (k > 9, (k - 1) % 9) if SID.endswith('01') else (0, k - 1)
    d, s0, all_, w0 = D[n], E['cut'][k], E['recorded'][k], 0
    a, b = d['lines'][q]
    mood = re.match(r'(\[[a-z ]+\] )?', all_)[0]
    said = all_[len(mood):].split()
    at = [t - a + s0 for t in d['words'][q]]
    assert len(said) == len(at) == sum(p[0] for p in parts), k
    for i, (count, en, scene) in enumerate(parts):
        line = ' '.join(said[w0:w0 + count])
        end = at[w0 + count] - .03 if w0 + count < len(at) else b - a + s0
        shots.append([(mood if not i else '') + line, scene, 'dust']); english.append(en); text.append(line)
        lines.append([at[w0], end]); words.append([[t, t] for t in at[w0:w0 + count]]); w0 += count
keep = ('title', 'title_en', 'topic', 'pillar', 'cover', 'intro', 'music', 'topic_tags', 'sources')
story = {k: E[k] for k in keep} | dict(long=True, telling='questions', shots=shots, english=english)
Path(f'meeku/stories/{SID}.yaml').write_text('# The AI series. Its id has no date, so the daily runs never make or post it. Animation: branch claude/ai-series-ep2, meeku/series\n'
    + yaml.safe_dump(story, allow_unicode=True, sort_keys=False, width=1000), encoding='utf-8')
(OUT / 'timing.json').write_text(json.dumps(dict(text=text, lines=lines, words=words, cuts=cuts, intro_at=cuts[1], intro=0, before=0), ensure_ascii=False), encoding='utf-8')
a = [json.loads((v / 'audio.json').read_text(encoding='utf-8')) for v in V]
rows, seen = [], set()
for r in [r for x in a for r in x['sounds']]:
    if (r['sha'], r['kind']) not in seen and r['kind'] != 'fixed line': seen.add((r['sha'], r['kind'])); rows.append(r)
(OUT / 'audio.json').write_text(json.dumps(dict(story=SID, credits_this_run=sum(r.get('credits') or 0 for r in rows), sounds=rows), ensure_ascii=False, indent=1), encoding='utf-8')
print(len(shots), 'shots,', len(rows), 'recordings')
