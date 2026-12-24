"""The Meeku Telusa video maker: story check, fixed opening and ending, pictures through a stand-in codex, Flow clip, workflows."""
import copy, json, os, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT); os.environ['STORY'] = 'example'
sys.path.insert(0, str(ROOT / 'meeku')); sys.path.insert(0, str(ROOT / 'ci'))
import chatgpt, flow, make as m, thumbnail  # noqa: E402

FAKE = '''#!/usr/bin/env python3
import os,sys,pathlib
h=pathlib.Path(os.environ['CODEX_HOME']); log=h/'log'; n=len(log.read_text().splitlines()) if log.exists() else 0
sys.stdin.read()
with log.open('a') as f: f.write(' '.join(sys.argv[1:])+'|'+','.join(k for k in os.environ if 'SECRET' in k)+'\\n')
if (h/'mode').read_text()=='limit' and n>=2: print('You have hit your usage limit',file=sys.stderr); sys.exit(1)
d=h/'generated_images'/'t'; d.mkdir(parents=True,exist_ok=True); (d/f'{n}.png').write_bytes(bytes([n])*30000)
'''


def video(path, size='72x128', sec=3):
    path.parent.mkdir(parents=True, exist_ok=True)
    sp.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc=s={size}:r=24:d={sec}', '-pix_fmt', 'yuv420p', str(path)], check=True)
    return path


class Story(unittest.TestCase):
    def bad(self, **k):
        s = copy.deepcopy(m.story); s.update(k)
        with mock.patch.object(m, 'story', s): return ' '.join(m.problems())
    def test_example_is_right(self): self.assertEqual(m.problems(), [])
    def test_written_stories(self):
        for f in (ROOT / 'meeku/stories').glob('*.yaml'): self.assertEqual(len(yaml.safe_load(f.read_text(encoding='utf-8'))['shots']), 10, f.name)
    def test_mistakes_are_named(self):
        self.assertIn('grandmother', self.bad(people='GRANDMOTHER: an old lady'))
        self.assertIn('sources', self.bad(sources=[])); self.assertIn('title', self.bad(title='Only English')); self.assertIn('flow', self.bad(flow={'shot': 1}))
        s = copy.deepcopy(m.story['shots']); s[0][0] = s[1][0]; self.assertIn('line 1', self.bad(shots=s))
        s = copy.deepcopy(m.story['shots'])
        for x in s: x[1] = 'a glass of water on a table'
        self.assertIn('PRESENTER', self.bad(shots=s)); s[2][2] = 'boom'; self.assertIn('effect', self.bad(shots=s))


class Clips(unittest.TestCase):
    def test_same_opening_and_ending_every_time(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(m, 'A', Path(d)):
            self.assertTrue(all(m.clip(i) is None for i in range(10))); self.assertEqual((m.picture(0).name, m.picture(9).name), ('opening.jpg', 'ending.jpg'))
            a, b, c = (video(Path(d) / 'clips' / n) for n in ('opening.mp4', 'ending.mp4', 'example/05.mp4'))
            self.assertEqual([m.clip(i) for i in range(10)], [a, None, None, None, c, None, None, None, None, b])
            self.assertEqual(len(sp.check_output(m.frames(0, 40, 'glow'))), 40 * 1080 * 1920 * 3)
        for n in ('opening', 'ending'): self.assertTrue((ROOT / f'meeku/clips/{n}.jpg').is_file())
    def test_captions_cover_the_line(self):
        out = m.captions('One doctor cracked only one hand for sixty years!', 30, 120).splitlines()
        self.assertEqual(len(out), 9); self.assertIn(m.stamp(30), out[0]); self.assertIn(m.stamp(120), out[-1])
        self.assertTrue(all(len(' '.join(p)) <= 34 for p in m.phrases('Did you know? Does cracking your knuckles wear out your joints?')))


class Draw(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name)
        b = self.d / 'bin'; b.mkdir(); (b / 'codex').write_text(FAKE); (b / 'codex').chmod(0o755)
        for p in (mock.patch.object(chatgpt, 'HOME', self.d), mock.patch.object(m, 'ART', self.d / 'art'),
                  mock.patch.dict(os.environ, {'PATH': f"{b}:{os.environ['PATH']}", 'MY_SECRET': 'x'})): p.start(); self.addCleanup(p.stop)
    def go(self, mode): (self.d / 'mode').write_text(mode); m.art()
    def calls(self): return (self.d / 'log').read_text().splitlines()
    def test_ten_drawings_all_with_the_presenter(self):
        self.go('ok'); k = self.calls(); self.assertEqual(len(k), 10)                 # the sheet, eight scenes, the thumbnail
        self.assertTrue(all('presenter.jpg' in x and x.endswith('|') for x in k)); self.assertTrue(all('characters.png' in x for x in k[1:]))
        self.assertEqual(sorted(f.name for f in (self.d / 'art').iterdir()), [f'{i:02}.png' for i in range(2, 10)] + ['characters.png', 'cover.png'])
    def test_limit_then_resume(self):
        with self.assertRaises(SystemExit): self.go('limit')
        n = len(self.calls()); self.go('ok'); self.assertEqual(len(self.calls()) - n, 8)


class Flow(unittest.TestCase):
    def test_clip_from_the_owner(self):
        with tempfile.TemporaryDirectory() as d:
            old = os.getcwd(); os.chdir(d); self.addCleanup(os.chdir, old)
            Path('meeku/stories').mkdir(parents=True); Path('meeku/stories/s.yaml').write_text((ROOT / 'meeku/example.yaml').read_text(encoding='utf-8'), encoding='utf-8')
            files = {'wide.mp4': video(Path('a/wide.mp4'), '640x360').read_bytes(), 'good.MP4': video(Path('a/good.mp4'), '720x1280').read_bytes()}
            names = ['flow-picture.png', 'wide.mp4']
            def gh(*a):
                if a[1] == 'view': return json.dumps({'assets': [{'name': n} for n in names]})
                (Path('flow-in') / a[-1]).write_bytes(files[a[-1]]); return ''
            with mock.patch.object(flow, 'gh', gh), mock.patch.dict(os.environ, {'GITHUB_REPOSITORY': 'o/r'}):
                self.assertFalse(flow.fetch('s')); names.append('good.MP4'); self.assertTrue(flow.fetch('s')); self.assertTrue(flow.usable('meeku/clips/s/05.mp4'))


class Thumbnail(unittest.TestCase):
    def test_from_a_drawing(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'm.json').write_text(json.dumps({'title': 'రోజూ చికెన్ తింటే ఏమవుతుంది? | x'}), encoding='utf-8')
            thumbnail.make('meeku/clips/opening.jpg', f'{d}/m.json', f'{d}/t.jpg')
            with Image.open(f'{d}/t.jpg') as im: self.assertEqual(im.size, (1080, 1920))


if __name__ == '__main__':
    unittest.main()
