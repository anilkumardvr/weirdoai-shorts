"""The AI series: which episode is reviewed next, and on which day it goes out."""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'ci'))
import order
import series


class Series(unittest.TestCase):
    def test_each_file_is_reviewed_once(self):
        v = {'ai-series-02': 'b', 'ai-series-01': 'a'}
        self.assertEqual(series.choose(v, [], set()), 'ai-series-01')
        self.assertEqual(series.choose(v, ['ai-series-01 | a'], set()), 'ai-series-02')
        self.assertEqual(series.choose(v, ['ai-series-01 | old'], set()), 'ai-series-01')  # corrected: reviewed again
        self.assertIsNone(series.choose(v, ['ai-series-02 | b'], {'ai-series-01'}))

    def test_one_episode_a_day(self):
        self.assertEqual(series.free('2030-01-01', set()), '2030-01-02')
        self.assertEqual(series.free('2030-01-01', {'2030-01-02'}), '2030-01-03')
        self.assertEqual(series.free('2030-01-01', set(), '2030-01-05'), '2030-01-05')
        self.assertEqual(series.free('2030-01-09', set(), '2030-01-05'), '2030-01-10')

    def test_line_of_the_queue(self):
        self.assertEqual(
            series.line('2030-01-02', '7', 'A |  B', 'ai-series-02'), '2030-01-02 | 7 | A / B | ai-series-02\n'
        )

    def test_an_approved_episode_gets_its_own_day_once(self):
        with tempfile.TemporaryDirectory() as d:
            self.addCleanup(os.chdir, os.getcwd())
            os.chdir(d)
            for run in ('7', '8'):
                with contextlib.redirect_stdout(io.StringIO()):
                    series.main('book', 'ai-series-02', run, 'A | B', 'nothing-here')
            rows = order.episodes()
            os.chdir('/')
        self.assertEqual([r[1:] for r in rows], [['7', 'A / B', 'ai-series-02']])

    def test_name_of_a_file_is_the_one_git_gives(self):
        f = Path(__file__)
        self.assertEqual(
            series.blob(f.read_bytes()),
            subprocess.check_output(['git', 'hash-object', '--no-filters', f], text=True).strip(),
        )


if __name__ == '__main__':
    unittest.main()
