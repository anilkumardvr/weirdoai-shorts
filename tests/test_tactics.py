"""Hook scorer, topic research, thumbnail text and black-bar trimming (no network)."""
import datetime, importlib.util, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'ci'))
import finalize_meta, thumbnail, winners  # noqa: E402


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


hook = load('te_hook', ROOT / '.claude/skills/telugu-hooks/hook.py')
scenes = load('scenes_t', ROOT / '.claude/skills/faceless-shorts/styles/ai-animation/example/tools/scenes.py')


class Hooks(unittest.TestCase):
    def test_good_beats_greeting(self):
        good = hook.score('మీకు తెలుసా? చూయింగ్ గమ్ మింగితే ఏడేళ్లు కడుపులోనే ఉంటుందా?')
        bad = hook.score('హాయ్ ఫ్రెండ్స్, ఈ రోజు వీడియోలో కొన్ని విషయాలు చూద్దాం.')
        self.assertEqual(good['band'], 'STRONG'); self.assertEqual(bad['band'], 'WEAK')

    def test_every_example_opens_with_the_brand_hook(self):
        rows = [l for l in (ROOT / '.claude/skills/telugu-hooks/SKILL.md').read_text(encoding='utf-8').splitlines() if '| మీకు' in l]
        self.assertGreaterEqual(len(rows), 9)
        for r in rows: self.assertEqual(hook.score(r.split('|')[3])['checks']['OPENING'], 100, r)


class Winners(unittest.TestCase):
    NOW = datetime.datetime(2026, 12, 23, tzinfo=datetime.timezone.utc)

    def vid(self, ch, views, secs=40, day=1): return {'channel': ch, 'title': 't', 'views': views, 'seconds': secs, 'published': f'2026-12-{day:02d}T00:00:00Z'}

    def test_rank_is_relative_to_the_channel(self):
        big = [self.vid('big', v) for v in (90000, 100000, 110000, 120000)]
        small = [self.vid('small', v) for v in (100, 100, 110, 900)]
        top = winners.rank(big + small, 2, now=self.NOW)
        self.assertEqual([(t['channel'], t['views']) for t in top], [('small', 900)])

    def test_long_new_and_thin_are_ignored(self):
        v = [self.vid('a', x) for x in (100, 100, 100)] + [self.vid('a', 9999, secs=900), self.vid('a', 9999, day=22)]
        self.assertEqual(winners.rank(v, 2, now=self.NOW), [])

    def test_helpers(self):
        self.assertEqual(winners.seconds('PT1M5S'), 65); self.assertEqual(winners.seconds('P0D'), 0)
        self.assertEqual(winners.clean('a | b\n`rm` https://x.y/z <i>'), 'a b rm i')

    def test_api_flow(self):
        def fake(what, **q):
            if what == 'channels': return {'items': [{'snippet': {'title': 'C'}, 'contentDetails': {'relatedPlaylists': {'uploads': 'U'}}}]}
            if what == 'playlistItems': return {'items': [{'contentDetails': {'videoId': 'x'}}]}
            return {'items': [{'snippet': {'title': 'T', 'publishedAt': '2026-12-01T00:00:00Z'}, 'statistics': {'viewCount': '5'}, 'contentDetails': {'duration': 'PT30S'}}]}
        with mock.patch.object(winners, 'get', fake): v = winners.channel_videos('@c', 50)
        self.assertEqual((v[0]['views'], v[0]['seconds']), (5, 30))


class Packaging(unittest.TestCase):
    def test_emoji_never_reach_the_thumbnail(self):
        self.assertEqual(thumbnail.clean('ఎందుకు వదిలేశారు? 😱💧'), 'ఎందుకు వదిలేశారు?')

    def test_repeat_is_flagged(self):
        h = {'formula': 'myth'}; t = 'భోజనం తర్వాత నీళ్లు తాగితే? | Water'
        self.assertTrue(finalize_meta.packaging({'title': t, 'thumb': 'నీళ్లు తాగితే?', 'hook': h}))
        self.assertEqual(finalize_meta.packaging({'title': t, 'thumb': 'నిజమా? అపోహా?', 'hook': h}), [])

    def test_scene_span(self):
        t = thumbnail.line_times({'thumb_span': [0, 5]}, 45)
        self.assertTrue(t and all(2.7 < x < 5 for x in t))
        self.assertEqual(thumbnail.line_times({'thumb_span': 'x'}, 45), []); self.assertEqual(thumbnail.line_times({}, 45), [])


class Bars(unittest.TestCase):
    def run_on(self, im):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'a.raw'; im.save(p, 'PNG'); cut = scenes.trim_bars(p); return cut, Image.open(p).size

    def test_bars_cut_and_clean_picture_kept(self):
        im = Image.new('RGB', (400, 400)); im.paste((150, 100, 60), (0, 30, 400, 365))
        cut, size = self.run_on(im); self.assertTrue(cut); self.assertLess(size[1], 336)
        self.assertEqual(self.run_on(Image.new('RGB', (400, 400), (150, 100, 60))), (False, (400, 400)))

    def test_night_sky_kept(self):
        im = Image.linear_gradient('L').resize((400, 400)).point(lambda v: v // 3).convert('RGB')
        self.assertFalse(self.run_on(im)[0])


if __name__ == '__main__':
    unittest.main()
