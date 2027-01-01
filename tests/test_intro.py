"""The notice stands before a long story, and no video has a logo intro."""

import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'meeku'))
import intro


def pixel(video, second):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(second), '-i', video, '-frames:v', '1', '-vf', 'scale=1:1']
    return tuple(sp.check_output([*cmd, '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']))


class Intro(unittest.TestCase):
    def test_the_notice_before_a_long_story(self):
        with tempfile.TemporaryDirectory() as d:
            v = Path(d) / 'short.mp4'
            files = ['-f', 'lavfi', '-i', 'color=red:s=1920x1080:r=30:d=3', '-f', 'lavfi', '-i', 'sine=300:d=3']
            sp.run(['ffmpeg', '-v', 'error', *files, v], check=True)
            n = intro.before(v, [ROOT / 'meeku/clips/notice.mp4'])
            self.assertEqual(intro.seconds(v), n + 3)
            self.assertLess(max(pixel(v, 2)), 90)
            self.assertGreater(pixel(v, n + 1)[0], 200)

    def test_no_logo_intro(self):
        for f in ('intro.mp4', 'opening-wide.mp4'):
            self.assertFalse((ROOT / 'meeku/clips' / f).exists())


if __name__ == '__main__':
    unittest.main()
