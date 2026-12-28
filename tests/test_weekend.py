"""The weekend story: its check, what comes next, booking on YouTube, the pictures, and a tiny widescreen render."""

import hashlib
import json
import os
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'ci'))
sys.path.insert(0, str(ROOT / 'meeku'))
import weekend as w  # noqa: E402

SMALL = """
import sys, json, numpy as np
sys.path.insert(0, 'meeku'); import make as m
from pathlib import Path
m.WORK, m.OUT, m.ART = Path(sys.argv[1])/'w', Path(sys.argv[1])/'out', Path(sys.argv[1])/'art'
m.story['shots'] = m.story['shots'][:3]; m.LAST = 2; m.check = lambda: None; m.WORK.mkdir(); m.ART.mkdir()
for n in ('01', '03', 'cover'): m.ff('-f', 'lavfi', '-i', 'testsrc=s=1536x1024', '-frames:v', '1', m.ART/f'{n}.png')
m.render(True)
"""


class Next(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        old = os.getcwd()
        os.chdir(t.name)
        self.addCleanup(os.chdir, old)
        w.STORIES.mkdir(parents=True)
        w.PLAN.write_text('# x\nThe first fort | look\nThe second lake | see\n')
        self.at('2030-01-01T06:00:00Z')
        self.art = set()
        self.log = []  # a Tuesday
        for m in (
            mock.patch.object(w, 'now', lambda: self.t),
            mock.patch.object(w, 'gh', self.gh),
            mock.patch.dict(os.environ, {'GITHUB_REPOSITORY': 'o/r'}),
        ):
            m.start()
            self.addCleanup(m.stop)

    def at(self, s):
        self.t = w.when(s)

    def gh(self, *a):
        self.log.append(a)
        if a[:2] == ('release', 'view') and a[2] not in self.art:
            raise sp.CalledProcessError(1, 'gh')
        return 'https://x/1'

    def story(self, i, topic='The first fort'):
        (w.STORIES / f'{i}.yaml').write_text(f'topic: {topic}\nshots: []\n')

    def test_a_held_story_waits_and_the_next_one_goes_on(self):
        s, line = '2029-12-30-w', lambda n, **k: (Path('history') / f'{n}.jsonl').write_text(json.dumps(k) + '\n')
        f = w.STORIES / f'{s}.yaml'
        f.write_text('topic: a\nshots: []\n')
        Path('history').mkdir()
        self.assertFalse(w.refused(s))
        line('manual_review', story=s, at='2030-01-01T00:00:00Z', file=hashlib.sha256(f.read_bytes()).hexdigest())
        self.assertTrue(w.refused(s))
        self.assertEqual(w.step(), ('2030-01-05-w', 'write'))
        line('approvals', story=s, at='2030-01-02T00:00:00Z')
        self.assertFalse(w.refused(s))
        line('approvals', story=s, at='2029-01-02T00:00:00Z')
        f.write_text('topic: a, corrected\nshots: []\n')
        self.assertFalse(w.refused(s))

    def test_one_story_a_week(self):
        self.assertEqual(w.step(), ('2030-01-05-w', 'write'))
        self.assertEqual(w.next_topic()[0], 'The first fort')
        self.story('2030-01-05-w')
        self.assertEqual(w.step()[1], 'none')
        self.art.add('art-2030-01-05-w')
        self.assertEqual(w.step(), ('2030-01-05-w', 'make'))
        w.save('2030-01-05-w', 't', 'V', 'booked', '2030-01-05T11:30:00Z')
        self.assertEqual(w.step(), ('2030-01-06-w', 'write'))
        self.assertEqual(w.next_topic()[0], 'The second lake')
        self.at('2030-01-04T14:00:00Z')
        self.assertEqual(w.step(), ('2030-01-06-w', 'write'))
        self.at('2030-01-05T14:00:00Z')
        self.assertEqual(
            w.step(), ('2030-01-12-w', 'write')
        )  # too late for Sunday morning: nothing is rushed, the next weekend begins
        w.save('2030-01-06-w', 't', 'W', 'booked', '2030-01-06T11:30:00Z')
        self.at('2030-01-06T06:00:00Z')
        self.assertEqual(w.step(), ('2030-01-12-w', 'write'))

    def test_a_late_story_goes_out_on_sunday_or_next_week(self):
        self.at('2030-01-05T11:20:00Z')
        self.assertEqual(w.utc(w.slot()), '2030-01-06T11:30:00Z')
        self.at('2030-01-06T14:00:00Z')
        self.assertEqual(w.utc(w.slot()), '2030-01-12T11:30:00Z')
        self.story('2030-01-05-w')
        self.assertEqual(w.step()[0], '2030-01-05-w')  # never thrown away

    def upload(self, api, **k):
        Path('out').mkdir(exist_ok=True)
        Path('out/meta.json').write_text(
            json.dumps(
                dict(
                    story='2030-01-05-w',
                    wide=True,
                    title='T',
                    topic='The first fort',
                    description='d',
                    tags=[],
                    playlists=['P'],
                )
            )
        )
        with mock.patch.object(w, 'youtube', lambda: api):
            w.post('2030-01-05-w', 0)

    def test_a_booked_story_moves_to_the_new_hour(self):
        w.save('2030-01-05-w', 't', 'V', 'booked', '2030-01-05T13:30:00Z')
        self.at('2030-01-05T05:00:00Z')
        api = mock.Mock()
        api.state.return_value = 'private'
        with mock.patch.object(w, 'youtube', lambda: api):
            w.retime()
            w.retime()
        api.show.assert_called_once_with('V', at='2030-01-05T11:30:00Z')
        self.assertEqual(w.rows()[0][4], '2030-01-05T11:30:00Z')

    def test_it_is_booked_and_told_and_then_live(self):
        api = mock.Mock()
        api.upload.return_value = 'V'
        api.finish.return_value = ['thumbnail (x)']
        self.upload(api)
        self.assertEqual(api.finish.call_args.kwargs['at'], '2030-01-05T11:30:00Z')
        self.assertEqual(w.rows(), [['2030-01-05-w', 'T', 'V', 'booked', '2030-01-05T11:30:00Z']])
        self.assertIn('thumbnail', self.log[-1][-1])
        with self.assertRaises(SystemExit):
            self.upload(api)
        api.state.return_value = 'public'
        self.at('2030-01-05T14:00:00Z')
        with mock.patch.object(w, 'youtube', lambda: api):
            w.live()
            w.live()
        self.assertEqual(w.rows()[0][3], 'live')
        self.assertEqual(sum('Posted' in ' '.join(a) for a in self.log), 1)

    def test_a_corrected_video_takes_the_place_of_the_booked_one(self):
        api = mock.Mock()
        api.upload.return_value = 'V'
        api.finish.return_value = []
        self.upload(api)
        api.upload.return_value = 'W'
        api.call.return_value = {'items': [{'status': {'privacyStatus': 'private'}}]}
        with mock.patch.object(w, 'youtube', lambda: api):
            api.finish.side_effect = OSError
            with self.assertRaises(OSError):
                w.again('2030-01-05-w', 0)
            self.assertEqual(w.rows()[0][2:4], ['V', 'booked'])
            api.show.assert_not_called()
            api.finish.side_effect = None
            w.again('2030-01-05-w', 0)
        self.assertEqual(w.rows(), [['2030-01-05-w', 'T', 'W', 'booked', '2030-01-05T11:30:00Z']])
        self.assertEqual(api.finish.call_args.kwargs['at'], '2030-01-05T11:30:00Z')
        api.show.assert_called_once_with('V', 'private')

    def test_a_half_finished_upload_is_only_finished(self):
        api = mock.Mock()
        api.upload.return_value = 'V'
        api.finish.side_effect = OSError
        with self.assertRaises(OSError):
            self.upload(api)
        self.assertEqual(w.step(), ('2030-01-05-w', 'make'))
        api.finish.side_effect = None
        api.finish.return_value = []
        self.upload(api)
        self.assertEqual(api.upload.call_count, 1)


class Story(unittest.TestCase):
    def run_make(self, *a, **env):
        return sp.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True, env={**os.environ, **env})

    def test_the_model_is_right(self):
        r = self.run_make('meeku/make.py', 'check', STORY='2026-12-26-w')
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_a_small_widescreen_render(self):
        import thumbnail
        from PIL import Image

        with tempfile.TemporaryDirectory() as d:
            r = self.run_make('-c', SMALL, d, STORY='2026-12-26-w')
            self.assertIn('1920x1080', r.stdout, r.stderr)
            M = json.loads(Path(d, 'out/meta.json').read_text())
            self.assertTrue(M['wide'])
            thumbnail.make(f'{d}/out/cover-art.png', f'{d}/out/meta.json', f'{d}/t.jpg')
            with Image.open(f'{d}/t.jpg') as im:
                self.assertEqual(im.size, (1280, 720))

    def test_the_studio_draws_it_after_the_daily_story(self):
        import studio

        old = os.getcwd()
        os.chdir(ROOT)
        try:
            n = studio.names_of('2026-12-26-w')
            self.assertEqual((n[0], n[1], n[-1]), ('01', '03', 'cover'))
        finally:
            os.chdir(old)

    def test_metadata_has_no_shorts_tag(self):
        import brand
        import finalize_meta

        M, _ = finalize_meta.build(
            dict(
                title='మిస్టరీ | X',
                topic='t',
                pillar='World Mysteries',
                intro='i',
                sources=['a - https://b'],
                topic_tags=['Roopkund'],
                wide=True,
            ),
            brand.load(),
        )
        self.assertNotIn('#Shorts', M['description'])
        self.assertIn('#TeluguMystery', M['description'])
        self.assertNotIn('instagram_caption', M)

    def test_a_scare_hits_at_its_word_louder_than_other_sounds(self):
        code = """
import sys, numpy as np
sys.path.insert(0, 'meeku'); import make as m
from pathlib import Path
from scipy.io import wavfile
m.WORK = Path(sys.argv[1]); m.story['shots'] = [['one two', '', 'mist']]*2; m.SOUNDS = {1: ['two', 'SCARE 1'], 2: ['two', 'a door']}
np.save(m.WORK/'sound1-0.npy', m.library('SCARE 1')); np.save(m.WORK/'sound2-0.npy', np.random.default_rng(1).normal(0, .1, m.SR))
m.effects([[0, 30], [240, 270]], [[0, 30], [240, 270]], 400)
y = abs(wavfile.read(m.WORK/'sfx.wav')[1]/32767); a, b = y[m.SR:6*m.SR].max(), y[8*m.SR:].max()
assert y[:m.SR].max() == 0 and .28 < a < .34 and b < .17, (a, b)
"""
        with tempfile.TemporaryDirectory() as d:
            r = sp.run(
                [sys.executable, '-c', code, d],
                cwd=ROOT,
                env={**os.environ, 'STORY': '2026-12-26-w'},
                capture_output=True,
                text=True,
            )
        self.assertEqual(r.returncode, 0, r.stderr[-600:])


if __name__ == '__main__':
    unittest.main()
