"""Black bars are cut from AI scenes, and emoji never reach the thumbnail."""

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'ci'))
import thumbnail  # noqa: E402

SKILL = ROOT / '.claude/skills/faceless-shorts'
spec = importlib.util.spec_from_file_location(
    'scenes_t', ROOT / '.claude/skills/faceless-shorts/styles/ai-animation/example/tools/scenes.py'
)
scenes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scenes)


class Fixes(unittest.TestCase):
    def cut(self, im):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'a.raw'
            im.save(p, 'PNG')
            done = scenes.trim_bars(p)
            with Image.open(p) as r:
                return done, r.size[1]

    def test_bars(self):
        im = Image.new('RGB', (400, 400))
        im.paste((150, 100, 60), (0, 30, 400, 365))
        done, h = self.cut(im)
        self.assertTrue(done)
        self.assertLess(h, 336)

    def test_normal_and_night_pictures_kept(self):
        self.assertEqual(self.cut(Image.new('RGB', (400, 400), (150, 100, 60))), (False, 400))
        night = Image.linear_gradient('L').resize((400, 400)).point(lambda v: v // 3).convert('RGB')
        self.assertEqual(self.cut(night), (False, 400))

    def test_thumbnail_scene(self):
        t = thumbnail.line_times({'thumb_span': [0, 5]}, 45)
        self.assertTrue(t and all(2.7 < x < 5 for x in t))
        for bad in ({}, {'thumb_span': 'x'}, {'thumb_span': [44, 45]}, {'thumb_span': [None, 3]}):
            self.assertEqual(thumbnail.line_times(bad, 45), [])

    def test_no_emoji(self):
        self.assertEqual(thumbnail.clean('ఎందుకు వదిలేశారు? 😱💧'), 'ఎందుకు వదిలేశారు?')


class CartoonBranding(unittest.TestCase):
    def test_end_card_without_second_captions(self):
        """brand_end.py must not draw the project's words again over a style that has its own captions"""
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(
                ['bash', str(SKILL / 'scripts/new_video.sh'), 'tall-tale', 'x', '--dir', d],
                check=True,
                capture_output=True,
            )
            P = Path(d) / 'x'
            self.assertTrue((P / 'data/words.json').exists())
            subprocess.run(
                [
                    'ffmpeg',
                    '-v',
                    'error',
                    '-f',
                    'lavfi',
                    '-i',
                    'color=c=gray:s=1080x1920:r=24:d=4',
                    '-f',
                    'lavfi',
                    '-i',
                    'anullsrc=r=48000:cl=stereo',
                    '-shortest',
                    '-c:v',
                    'libx264',
                    '-preset',
                    'ultrafast',
                    '-c:a',
                    'aac',
                    f'{d}/a.mp4',
                ],
                check=True,
            )
            subprocess.run(
                [sys.executable, str(SKILL / 'scripts/brand_end.py'), f'{d}/a.mp4', f'{d}/b.mp4', str(P)],
                check=True,
                capture_output=True,
            )
            for t, name in ((1.0, 'mid'), (3.8, 'end')):
                subprocess.run(
                    [
                        'ffmpeg',
                        '-v',
                        'error',
                        '-y',
                        '-ss',
                        str(t),
                        '-i',
                        f'{d}/b.mp4',
                        '-frames:v',
                        '1',
                        f'{d}/{name}.png',
                    ],
                    check=True,
                )
            with Image.open(f'{d}/mid.png') as m:
                self.assertLess(
                    max(m.convert('L').crop((60, 1300, 860, 1480)).getextrema())
                    - min(m.convert('L').crop((60, 1300, 860, 1480)).getextrema()),
                    12,
                )
            with Image.open(f'{d}/end.png') as e:
                lo, hi = e.convert('L').crop((300, 350, 780, 950)).getextrema()
                self.assertGreater(hi - lo, 100)


if __name__ == '__main__':
    unittest.main()
