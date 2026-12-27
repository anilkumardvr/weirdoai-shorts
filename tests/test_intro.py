"""The logo intro goes into a finished short: right length, right place, sound under it."""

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
    def test_two_seconds_more_at_the_right_place(self):
        with tempfile.TemporaryDirectory() as d:
            v = Path(d) / 'short.mp4'
            red, green = ('color=red:s=1080x1920:r=30:d=3', 'color=lime:s=1080x1920:r=30:d=3')
            files = ['-f', 'lavfi', '-i', red, '-f', 'lavfi', '-i', green, '-f', 'lavfi', '-i', 'sine=300:d=6']
            sp.run(
                ['ffmpeg', '-v', 'error', *files, '-filter_complex', '[0][1]concat[v]', '-map', '[v]', '-map', '2', v],
                check=True,
            )
            intro.put(v, ROOT / 'meeku/clips/intro.mp4', 90)
            shown = [
                'ffprobe',
                '-v',
                'error',
                '-count_frames',
                '-show_entries',
                'stream=nb_read_frames,duration',
                '-of',
                'csv=p=0',
                v,
            ]
            (seconds, frames), (sound, _) = (x.split(',') for x in sp.check_output(shown, text=True).split())
            self.assertEqual((float(seconds), int(frames)), (8, 240))
            self.assertAlmostEqual(float(sound), 8, delta=0.03)
            self.assertGreater(pixel(v, 2.9)[0], 200)
            self.assertLess(max(pixel(v, 4)[:2]), 200)
            self.assertGreater(pixel(v, 5.5)[1], 200)

    def test_the_notice_and_the_opening_before_a_long_story(self):
        with tempfile.TemporaryDirectory() as d:
            v = Path(d) / 'short.mp4'
            files = ['-f', 'lavfi', '-i', 'color=red:s=1920x1080:r=30:d=3', '-f', 'lavfi', '-i', 'sine=300:d=3']
            sp.run(['ffmpeg', '-v', 'error', *files, v], check=True)
            self.assertEqual(
                intro.before(v, [ROOT / 'meeku/clips/notice.mp4', ROOT / 'meeku/clips/opening-wide.mp4']), 9
            )
            self.assertEqual(intro.seconds(v), 12)
            self.assertLess(max(pixel(v, 2)), 90)
            self.assertGreater(pixel(v, 10)[0], 200)


if __name__ == '__main__':
    unittest.main()
