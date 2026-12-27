"""Which video is posted on which day."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'ci'))
import order

PLAN = {'2030-01-01': '2029-12-30-m2', '2030-01-04': '2029-12-31'}
QUEUE = '1 | d | t | 2029-12-31\n2 | d | t | 2029-12-30-m2\n3 | d | t | 2030-01-02\n'


class Order(unittest.TestCase):
    def setUp(self):
        m = mock.patch.object(order, 'plan', lambda: PLAN)
        m.start()
        self.addCleanup(m.stop)

    def test_story_of_a_day(self):
        self.assertEqual([order.story(d) for d in ('2030-01-01', '2030-01-02')], ['2029-12-30-m2', '2030-01-02'])

    def test_the_days_own_video_goes_first(self):
        self.assertEqual([order.next_run(f'2030-01-0{d}', QUEUE) for d in (1, 2, 4)], ['2', '3', '1'])

    def test_a_video_kept_for_later_is_not_posted_early(self):
        self.assertEqual(order.next_run('2030-01-03', '1 | d | t | 2029-12-31\n'), '')

    def test_empty_queue(self):
        self.assertEqual(order.next_run('2030-01-03', ''), '')


if __name__ == '__main__':
    unittest.main()
