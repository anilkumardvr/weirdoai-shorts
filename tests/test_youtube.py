"""The YouTube step against a fake Buffer (no network)."""

import datetime
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'ci'))
import youtube as y

TODAY = datetime.datetime.now(datetime.timezone.utc).date().isoformat()


class YouTube(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        old = os.getcwd()
        os.chdir(t.name)
        self.addCleanup(os.chdir, old)
        Path('instagram_posted.txt').write_text(f'2020-01-01 | 1 | old | l\n{TODAY} | 2 | a | l\n{TODAY} | 3 | b | l\n')
        Path('youtube_posted.txt').write_text(f'{TODAY} | 2 | a | l\n')
        self.told = []
        self.sent = []
        self.answer = {'__typename': 'PostActionSuccess', 'post': {'id': 'P', 'status': 'sending'}}
        self.states = ['sending', 'sent']
        self.service = 'youtube'
        self.last = '2020-01-01T00:00:00.000Z'
        rel = lambda run: (
            f'https://x/{run}/short.mp4',
            {'title': 'T | ' + 'x' * 200, 'description': 'క' * 3000, 'category_id': '27'},
        )
        for m in (
            mock.patch.object(y, 'buffer', self.buffer),
            mock.patch.object(y, 'release', rel),
            mock.patch.dict(os.environ, {'BUFFER_API_KEY': 'k'}),
            mock.patch.object(y, 'CHANNEL', 'Y'),
            mock.patch.object(y, 'tell', lambda *a: self.told.append(a)),
        ):
            m.start()
            self.addCleanup(m.stop)

    def buffer(self, q, v=None, sending=False):
        if 'organizations' in q:
            return {'account': {'organizations': [{'id': 'O'}]}}
        if 'channels(' in q:
            return {
                'channels': [
                    {'id': 'A', 'name': 'Ammamma', 'service': 'youtube', 'isDisconnected': False},
                    {'id': 'I', 'name': 'i', 'service': 'instagram', 'isDisconnected': False},
                    {'id': 'Y', 'name': 'Meeku', 'service': self.service, 'isDisconnected': False},
                ]
            }
        if 'createPost' in q:
            self.sent.append(v['input'])
            if isinstance(self.answer, Exception):
                raise self.answer
            return {'createPost': self.answer}
        s = self.states.pop(0) if self.states else 'sent'
        return {
            'post': {
                'status': s,
                'sentAt': self.last,
                'dueAt': None,
                'externalLink': 'https://youtu.be/Z' if s == 'sent' else None,
                'error': {'message': 'no'},
            }
        }

    def test_only_todays_new_reel_goes_out_once(self):
        y.main('post', 0)
        y.main('post', 0)
        self.assertEqual(len(self.sent), 1)
        s = self.sent[0]
        self.assertEqual(
            (s['channelId'], s['mode'], s['assets'][0]['video']['url']), ('Y', 'shareNow', 'https://x/3/short.mp4')
        )
        m = s['metadata']['youtube']
        self.assertEqual(
            (m['privacy'], m['madeForKids'], m['isAiGenerated'], len(m['title'])), ('public', False, True, 100)
        )
        self.assertLessEqual(len(s['text'].encode()), 4900)
        self.assertIn('youtu.be/Z', y.rows(y.DONE)[-1][3])
        self.assertEqual([(a[0], a[2]) for a in self.told], [('3', 'https://youtu.be/Z')])

    def test_refused_is_tried_again_but_no_answer_is_not(self):
        self.answer = {'__typename': 'InvalidInputError', 'message': 'bad'}
        with self.assertRaises(SystemExit):
            y.main('post', 0)
        self.assertEqual(y.due(TODAY), ['3'])
        self.answer = y.Unsure('timeout')
        with self.assertRaises(SystemExit):
            y.main('post', 0)
        self.assertEqual(y.due(TODAY), [])

    def test_youtube_error_is_tried_again(self):
        self.states = ['error']
        with self.assertRaises(SystemExit):
            y.main('post', 0)
        self.assertEqual(y.due(TODAY), ['3'])

    def test_waits_until_24_hours_after_the_last_one(self):
        t = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=16, minutes=30)
        self.last = t.strftime('%Y-%m-%dT%H:%M:%S.000Z')
        self.states = []
        Path('youtube_posted.txt').write_text(f'{TODAY} | 2 | a | booked in Buffer | P0\n')
        y.main('post', 0)
        s = self.sent[0]
        self.assertEqual(s['mode'], 'customScheduled')
        self.assertIn('India time', self.told[0][2])
        self.assertEqual(s['dueAt'], (t + y.GAP).strftime('%Y-%m-%dT%H:%M:%S.000Z'))
        self.assertEqual([r[3:] for r in y.rows(y.DONE)], [['https://youtu.be/Z', 'P0'], ['booked in Buffer', 'P']])
        y.main('post', 0)
        self.assertEqual(len(self.sent), 1)

    def test_a_booked_one_that_failed_later_is_sent_again(self):
        Path('youtube_posted.txt').write_text(f'{TODAY} | 2 | a | l\n{TODAY} | 3 | b | booked in Buffer | P0\n')
        self.states = ['error', 'sent']
        y.main('post', 0)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0]['mode'], 'shareNow')

    def test_draft_is_not_recorded_and_no_channel_is_told(self):
        y.main('test', 0)
        self.assertTrue(self.sent[0]['saveToDraft'])
        self.assertEqual(y.due(TODAY), ['3'])
        self.service = 'tiktok'
        with self.assertRaises(SystemExit):
            y.main('check')

    def test_without_a_key_nothing_happens(self):
        with mock.patch.dict(os.environ, {'BUFFER_API_KEY': ''}):
            y.main('post')
        self.assertEqual(self.sent, [])


if __name__ == '__main__':
    unittest.main()
