"""Follow, share and subscribe at the end of every video."""

import subprocess as sp
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'meeku'))
import ending


class Ending(unittest.TestCase):
    def test_the_three_buttons_come_one_after_the_other_and_stay(self):
        graph = '[0]null[p];' + ending.buttons(ROOT / 'assets/brand', 'p', 'end', 1, 100, 200) + '[end]null[v]'
        cmd = [
            'ffmpeg',
            '-v',
            'error',
            '-f',
            'lavfi',
            '-i',
            'color=black:s=1080x1920:r=10:d=4',
            '-filter_complex',
            graph,
        ]
        raw = sp.check_output([*cmd, '-map', '[v]', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'])
        size = 1080 * 1920

        def seen(second):  # bright pixels in the middle row of the buttons
            row = raw[int(second * 10) * size + 246 * 1080 :][:1080]
            left, widths = 100, []
            for w in ending.WIDTHS:
                widths.append(max(row[left + 10 : left + w - 10]) > 60)
                left += w + ending.GAP
            return widths

        self.assertEqual(seen(0.5), [False] * 3)
        self.assertEqual(seen(3.5), [True] * 3)
        self.assertLessEqual(100 + ending.WIDTH, 1080)


if __name__ == '__main__':
    unittest.main()
