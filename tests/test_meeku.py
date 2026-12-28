"""The Meeku Telusa video maker: story check, fixed opening and ending, pictures through a stand-in codex, Flow clip, workflows."""

import copy
import json
import os
import re
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
os.environ['STORY'] = 'example'
sys.path.insert(0, str(ROOT / 'meeku'))
sys.path.insert(0, str(ROOT / 'ci'))
import chatgpt  # noqa: E402
import make as m
import studio
import thumbnail

FAKE = """#!/usr/bin/env python3
import os,sys,pathlib,uuid
h=pathlib.Path(os.environ['CODEX_HOME']); log=h/'log'; n=len(log.read_text().splitlines()) if log.exists() else 0
sys.stdin.read()
with log.open('a') as f: f.write(' '.join(sys.argv[1:])+'|'+','.join(k for k in os.environ if 'SECRET' in k)+'\\n')
if (h/'mode').read_text()=='limit' and n>=2: print('You have hit your usage limit',file=sys.stderr); sys.exit(1)
u=str(uuid.uuid4()); print('session id: '+u,file=sys.stderr); d=h/'generated_images'/u; d.mkdir(parents=True); (d/'ig.png').write_bytes(bytes([n])*30000)
"""


def video(path, size='72x128', sec=3):
    path.parent.mkdir(parents=True, exist_ok=True)
    sp.run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-y',
            '-f',
            'lavfi',
            '-i',
            f'testsrc=s={size}:r=24:d={sec}',
            '-pix_fmt',
            'yuv420p',
            str(path),
        ],
        check=True,
    )
    return path


class Story(unittest.TestCase):
    def bad(self, **k):
        s = copy.deepcopy(m.story)
        s.update(k)
        with mock.patch.object(m, 'story', s):
            return ' '.join(m.problems())

    def test_example_is_right(self):
        self.assertEqual(m.problems(), [])

    def test_written_stories(self):
        for f in (ROOT / 'meeku/stories').glob('*.yaml'):
            s = yaml.safe_load(f.read_text(encoding='utf-8'))
            n = len(s['shots'])
            self.assertTrue(
                30 <= n <= 64 if s.get('wide') else 11 <= n <= 26 if s.get('long') else 10 <= n <= 20, f.name
            )

    def test_long_story(self):
        s = m.story['shots']
        self.assertIn('10 to 20', self.bad(shots=s[:5]))
        self.assertIn('10 to 20', self.bad(shots=s + s[1:9] + s[1:9]))
        long = s[:9] + s[1:9] + s[9:]
        self.assertEqual(self.bad(long=True, shots=long, english=['x'] * 18), '')
        self.assertIn('english', self.bad(long=True, shots=long))
        self.assertEqual(m.plain('[laughing] అవి [low, mysterious voice] రాశాయి. [laughs]'), 'అవి రాశాయి.')
        self.assertEqual(m.stamp(75 * 30 + 15), '0:01:15.50')

    def test_mistakes_are_named(self):
        self.assertIn('grandmother', self.bad(people='GRANDMOTHER: an old lady'))
        self.assertIn('sources', self.bad(sources=[]))
        self.assertIn('title', self.bad(title='Only English'))
        self.assertIn('flow', self.bad(flow={'shot': 1}))
        s = copy.deepcopy(m.story['shots'])
        s[0][0] = 'మీకు తెలుసా? ' + s[1][0]
        self.assertIn('line 1', self.bad(shots=s))
        s = copy.deepcopy(m.story['shots'])
        for x in s:
            x[1] = 'a glass of water on a table'
        self.assertIn('PRESENTER', self.bad(shots=s))
        s[2][2] = 'boom'
        self.assertIn('effect', self.bad(shots=s))


class Clips(unittest.TestCase):
    def test_same_opening_and_ending_every_time(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(m, 'A', Path(d)):
            self.assertTrue(all(m.clip(i) is None for i in range(10)))
            self.assertEqual((m.picture(0).name, m.picture(9).name), ('opening.jpg', 'ending.jpg'))
            a, b, c = (video(Path(d) / 'clips' / n) for n in ('opening.mp4', 'ending.mp4', 'example/05.mp4'))
            self.assertEqual([m.clip(i) for i in range(10)], [a, None, None, None, c, None, None, None, None, b])
            self.assertEqual(len(sp.check_output(m.frames(0, 40, 'glow'))), 40 * 1080 * 1920 * 3)
        for n in ('opening', 'ending'):
            self.assertTrue((ROOT / f'meeku/clips/{n}.jpg').is_file())

    def test_captions_cover_the_line(self):
        out = m.captions('One doctor cracked only one hand for sixty years!', 30, 120).splitlines()
        self.assertEqual(len(out), 9)
        self.assertIn(m.stamp(30), out[0])
        self.assertIn(m.stamp(120), out[-1])
        self.assertTrue(
            all(
                len(' '.join(p)) <= 34
                for p in m.phrases('Did you know? Does cracking your knuckles wear out your joints?')
            )
        )

    def test_subtitles_are_the_telugu_lines_at_the_moment_they_are_heard(self):
        out = m.captions('పెరుగు వల్ల జలుబు రాదు', 30, 120, [30, 50, 70, 100]).splitlines()
        self.assertEqual([x.split(',')[1] for x in out], [m.stamp(t) for t in (30, 50, 70, 100)])
        with tempfile.TemporaryDirectory() as d, mock.patch.object(m, 'WORK', Path(d)):
            n = len(m.story['shots'])
            m.titles([i * 150 for i in range(n + 1)], [[i * 150 + 6, i * 150 + 140] for i in range(n + 1)])
            t = [
                x
                for x in (Path(d) / 'titles.ass').read_text(encoding='utf-8').splitlines()
                if ',Caption,,' in x and x.startswith('Dialogue')
            ]
        self.assertTrue(all(re.search('[\u0c00-\u0c7f]', x) for x in t))
        self.assertFalse(any(e.split()[0] in x for x in t for e in m.story['english']))

    def test_nothing_stands_between_line_two_and_line_three(self):
        """no subscribe question any more in a daily video (the owner's wish of 2026-12-27)"""
        self.assertIsNone(m.ASK)
        self.assertNotIn('ask', m.BRAND['script'])
        self.assertIsNone(m.talking('start'))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(m, 'WORK', Path(d)):
            n = len(m.story['shots'])
            m.titles([i * 150 for i in range(n + 1)], [[i * 150 + 6, i * 150 + 60] for i in range(n + 1)])
            t = (Path(d) / 'titles.ass').read_text(encoding='utf-8')
        self.assertNotIn('SUBSCRIBE', t)
        self.assertNotIn('ఒక్కరిదే కాదు', t)

    def test_word_times_leave_out_voice_directions(self):
        s = '[laughs] ఒక మాట'
        al = dict(
            characters=list(s),
            character_start_times_seconds=list(range(len(s))),
            character_end_times_seconds=[i + 1 for i in range(len(s))],
        )
        self.assertEqual(m.speech.words(s, al), [[9, 11], [12, 15]])
        self.assertIsNone(m.speech.words(s, None))
        self.assertIsNone(m.speech.words(s + ' x', al))


class Draw(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        b = self.d / 'bin'
        b.mkdir()
        (b / 'codex').write_text(FAKE)
        (b / 'codex').chmod(0o755)
        for p in (
            mock.patch.object(chatgpt, 'HOME', self.d),
            mock.patch.object(m, 'ART', self.d / 'art'),
            mock.patch.dict(os.environ, {'PATH': f'{b}:{os.environ["PATH"]}', 'MY_SECRET': 'x'}),
        ):
            p.start()
            self.addCleanup(p.stop)

    def go(self, mode):
        (self.d / 'mode').write_text(mode)
        m.art()

    def test_time_is_up_then_goes_on(self):
        with mock.patch.dict(os.environ, DRAW_SECONDS='-1'), self.assertRaises(SystemExit) as e:
            self.go('ok')
        self.assertEqual(e.exception.code, 75)
        self.go('ok')
        self.assertEqual(len(self.calls()), 10)

    def calls(self):
        return (self.d / 'log').read_text().splitlines()

    def test_ten_drawings_all_with_the_presenter(self):
        self.go('ok')
        k = self.calls()
        self.assertEqual(len(k), 10)  # the sheet, eight scenes, the thumbnail
        self.assertTrue(all('presenter.jpg' in x and x.endswith('|') for x in k))
        self.assertTrue(all('characters.png' in x for x in k[1:]))
        self.assertEqual(
            sorted(f.name for f in (self.d / 'art').iterdir()),
            [f'{i:02}.png' for i in range(2, 10)] + ['characters.png', 'cover.png'],
        )

    def test_limit_then_resume(self):
        with self.assertRaises(SystemExit):
            self.go('limit')
        n = len(self.calls())
        self.go('ok')
        self.assertEqual(len(self.calls()) - n, 8)


class Studio(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        old = os.getcwd()
        os.chdir(t.name)
        self.addCleanup(os.chdir, old)
        Path('meeku/stories').mkdir(parents=True)
        self.rel = {}
        self.log = []
        for p in (
            mock.patch.object(studio, 'gh', self.gh),
            mock.patch.object(studio, 'today', lambda: '2030-01-05'),
            mock.patch.dict(os.environ, {'GITHUB_REPOSITORY': 'o/r'}),
        ):
            p.start()
            self.addCleanup(p.stop)

    def story(self, *ids):
        for i in ids:
            Path(f'meeku/stories/{i}.yaml').write_text(
                (ROOT / 'meeku/example.yaml').read_text(encoding='utf-8'), encoding='utf-8'
            )

    def gh(self, *a):
        self.log.append(a)
        have = self.rel.get(a[2] if len(a) > 2 else '')
        if a[:2] == ('release', 'view'):
            if have is None:
                raise sp.CalledProcessError(1, 'gh')
            return json.dumps({'assets': [{'name': n} for n in have]})
        if a[:2] == ('release', 'create'):
            self.rel[a[2]] = {Path(f).name: Path(f).read_bytes() for f in a[3:] if f.endswith('.jpg')}
        if a[:2] == ('release', 'download'):
            d = Path(a[a.index('--dir') + 1])
            d.mkdir(exist_ok=True)
            for n, x in have.items():
                if n == a[-1] or (a[-1] == '*.jpg' and n.endswith('.jpg')):
                    (d / n).write_bytes(x)
        return ''

    def draw(self, story):
        d = Path('mt-art') / story
        d.mkdir(parents=True, exist_ok=True)
        for n in studio.NAMES:
            sp.run(
                [
                    'ffmpeg',
                    '-v',
                    'error',
                    '-y',
                    '-f',
                    'lavfi',
                    '-i',
                    'color=navy:s=90x160',
                    '-frames:v',
                    '1',
                    str(d / f'{n}.png'),
                ],
                check=True,
            )

    def test_next(self):
        self.story('2030-01-03', '2030-01-05', '2030-01-06', '2030-01-04-m9', 'sample-x')
        seen = []
        while n := studio.next_story():
            seen.append(n)
            self.rel['art-' + n] = {}
        self.assertEqual(seen, ['2030-01-04-m9', '2030-01-05', '2030-01-06'])
        self.story('2030-01-08')
        self.assertEqual((studio.next_story(2), studio.next_story()), ('', '2030-01-08'))

    def test_early_story_is_offered_and_fetched_with_the_clip(self):
        s = '2030-01-07'
        self.story(s)
        self.assertFalse(studio.fetch(s))
        self.draw(s)
        studio.deliver(s)
        self.assertTrue(any(a[:2] == ('issue', 'create') for a in self.log))
        self.assertFalse(any(a[:2] == ('workflow', 'run') for a in self.log))
        for f in Path('mt-art', s).iterdir():
            f.unlink()
        self.assertTrue(studio.fetch(s))
        self.assertTrue(Path('mt-art', s, 'cover.png').is_file())
        self.assertFalse(Path('meeku/clips').exists())
        self.rel['art-' + s] |= {
            'wide.mp4': video(Path('a/w.mp4'), '640x360').read_bytes(),
            'good.MP4': video(Path('a/g.mp4'), '720x1280').read_bytes(),
        }
        studio.fetch(s)
        self.assertTrue(studio.usable(f'meeku/clips/{s}/05.mp4'))

    def test_due_story_starts_the_video(self):
        for s, want in (
            ('2030-01-05', 'source=timer'),
            ('2030-01-06', 'source=timer'),
            ('2030-01-05-m7', 'id=2030-01-05-m7'),
        ):
            self.log.clear()
            self.story(s)
            self.draw(s)
            studio.deliver(s)
            self.assertEqual([a[-1] for a in self.log if a[:2] == ('workflow', 'run')], [want])


class Thumbnail(unittest.TestCase):
    def test_from_a_drawing(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as d:
            Path(d, 'm.json').write_text(json.dumps({'title': 'రోజూ చికెన్ తింటే ఏమవుతుంది? | x'}), encoding='utf-8')
            thumbnail.make('meeku/clips/opening.jpg', f'{d}/m.json', f'{d}/t.jpg')
            with Image.open(f'{d}/t.jpg') as im:
                self.assertEqual(im.size, (1080, 1920))


if __name__ == '__main__':
    unittest.main()
