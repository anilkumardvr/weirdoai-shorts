"""Which video is posted on which day."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'ci'))
import order

PLAN = [('2030-01-01', '2029-12-30-m2'), ('2030-01-04', '2029-12-31')]
QUEUE = '1 | d | t | 2029-12-31\n2 | d | t | 2029-12-30-m2\n3 | d | t | 2030-01-02\n'


class Order(unittest.TestCase):
    def setUp(self):
        m = mock.patch.object(order, 'plan', lambda: PLAN)
        m.start()
        self.addCleanup(m.stop)
        h = mock.patch.object(order, 'held', lambda: set())
        h.start()
        self.addCleanup(h.stop)

    def test_story_of_a_day(self):
        self.assertEqual(order.stories('2030-01-01'), ['2029-12-30-m2', '2030-01-01'])
        self.assertEqual(order.stories('2030-01-02'), ['2030-01-02', '2030-01-02-m2'])

    def test_a_story_used_on_another_day_leaves_its_place_to_the_next(self):
        with mock.patch.object(order, 'plan', lambda: [('2030-01-01', '2030-01-03')]):
            self.assertEqual(order.stories('2030-01-03'), ['2030-01-03-m2', '2030-01-03-m3'])

    def test_two_a_day_one_after_the_other(self):
        q = '7 | d | t | 2030-01-02\n8 | d | t | 2030-01-02-m2\n9 | d | t | 2030-01-03\n'
        self.assertEqual(order.next_run('2030-01-02', q), '7')
        self.assertEqual(order.next_run('2030-01-02', q.split('\n', 1)[1]), '8')
        self.assertEqual(order.next_run('2030-01-02', q.split('\n', 2)[2]), '9')

    def test_only_what_is_not_made_yet(self):
        with mock.patch.object(
            order, 'rows_of', lambda n: [dict(id='2030-01-02', state='made'), dict(id='2030-01-03', state='written')]
        ):
            self.assertEqual(
                order.todo('2030-01-02', '8 | d | t | 2030-01-02-m2\n'),
                ['2030-01-03', '2030-01-03-m2', '2029-12-31', '2030-01-04'],
            )

    def test_the_days_own_video_goes_first(self):
        self.assertEqual([order.next_run(f'2030-01-0{d}', QUEUE) for d in (1, 2, 4)], ['2', '3', '1'])

    def test_a_later_video_fills_an_empty_time(self):
        q = '1 | d | t | 2030-01-09\n2 | d | t | 2029-12-31\n'
        self.assertEqual(order.next_run('2030-01-03', q), '2')
        self.assertEqual(order.next_run('2030-01-03', q + '3 | d | t | 2030-01-02\n'), '3')

    def test_a_held_video_gets_a_replacement(self):
        with mock.patch.object(order, 'held', lambda: {'2030-01-02'}):
            self.assertEqual(order.stories('2030-01-02'), ['2030-01-02', '2030-01-02-m2', '2030-01-02-m3'])

    def test_an_episode_takes_the_second_time_of_its_day(self):
        rows = [['2030-01-03', '77', 't', 'ai-series-01'], ['2030-01-04', '78', 't', 'ai-series-02']]
        with mock.patch.object(order, 'episodes', lambda: rows):
            self.assertEqual(order.episode('2030-01-02', ''), '')
            self.assertEqual(order.episode('2030-01-03', ''), '77')
            self.assertEqual(order.episode('2030-01-04', 'd | 77 | t | link'), '78')
            self.assertEqual(order.episode('2030-01-09', 'd | 77 | t | l\nd | 78 | t | l'), '')
            with mock.patch.object(order, 'plan', lambda: []), mock.patch.object(order, 'held', set):
                self.assertEqual(order.stories('2030-01-03'), ['2030-01-03'])  # one daily video less is made
                self.assertEqual(len(order.stories('2030-01-05')), 2)

    def test_empty_queue(self):
        self.assertEqual(order.next_run('2030-01-03', ''), '')


if __name__ == '__main__':
    unittest.main()
