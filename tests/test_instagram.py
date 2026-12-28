"""Instagram publisher against a fake GitHub + Instagram API (no network). Run: python -m unittest discover -s tests"""

import datetime
import importlib
import json
import os
import subprocess as sp
import sys
import tempfile
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'ci'))

SEEN = []


class Fake(BaseHTTPRequestHandler):
    polls = 0
    refuse_ai = False

    def log_message(self, *a):
        pass

    def send(self, code, obj=None, headers=None):
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if obj is not None:
            self.wfile.write(json.dumps(obj).encode())

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        SEEN.append(('GET', u.path, q))
        if u.path == '/gh/repos/me/repo/releases':
            return self.send(
                200, [{'tag_name': 'meeku-telusa-20261221-111', 'assets': [{'id': 7, 'name': 'short.mp4'}]}]
            )
        if u.path == '/gh/repos/me/repo/releases/assets/7':
            assert self.headers['Accept'] == 'application/octet-stream'
            return self.send(302, headers={'Location': 'https://signed.example/short.mp4?sig=SECRET'})
        if u.path == '/ig/me':
            return self.send(200, {'user_id': '42', 'username': 'meekutelusa'})
        if u.path == '/ig/42':
            return self.send(200, {'username': 'meekutelusaworld', 'id': '42'})
        if u.path == '/ig/C1':
            Fake.polls += 1
            return self.send(200, {'status_code': 'FINISHED' if Fake.polls >= 2 else 'IN_PROGRESS'})
        if u.path == '/ig/M1':
            return self.send(200, {'permalink': 'https://www.instagram.com/reel/ABC/'})
        if u.path == '/refresh':
            return self.send(200, {'access_token': q['access_token'][0], 'expires_in': 5184000})
        self.send(404, {'error': u.path})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        body = urllib.parse.parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode())
        SEEN.append(('POST', u.path, body))
        if u.path == '/ig/42/media':
            if Fake.refuse_ai and 'is_ai_generated' in body:
                return self.send(400, {'error': {'message': '(#100) Param is_ai_generated is not valid'}})
            return self.send(200, {'id': 'C1'})
        if u.path == '/ig/42/media_publish':
            return self.send(200, {'id': 'M1'})
        self.send(404, {'error': u.path})


class Instagram(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(('127.0.0.1', 0), Fake)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{cls.srv.server_port}'
        os.environ.update(IG_GRAPH=f'{base}/ig', IG_REFRESH=f'{base}/refresh', GH_API=f'{base}/gh')
        import instagram

        cls.ig = importlib.reload(instagram)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def setUp(self):
        SEEN.clear()
        Fake.polls = 0
        Fake.refuse_ai = False

    def test_signed_release_link(self):
        self.assertEqual(self.ig.video_url('me/repo', '111', 'ghtok'), 'https://signed.example/short.mp4?sig=SECRET')
        with self.assertRaises(SystemExit):
            self.ig.video_url('me/repo', '999', 'ghtok')

    def test_publish_flow(self):
        mid, link, user = self.ig.publish('tok', 'https://signed.example/v.mp4', 'caption ✅', poll=0)
        self.assertEqual((mid, link, user), ('M1', 'https://www.instagram.com/reel/ABC/', 'meekutelusa'))
        create = next(b for m, p, b in SEEN if p == '/ig/42/media')
        self.assertEqual(create['media_type'], ['REELS'])
        self.assertEqual(create['is_ai_generated'], ['true'])
        self.assertEqual(create['video_url'], ['https://signed.example/v.mp4'])
        self.assertEqual(next(b for m, p, b in SEEN if p == '/ig/42/media_publish')['creation_id'], ['C1'])

    def test_never_without_its_ai_label(self):
        Fake.refuse_ai = True
        with self.assertRaises(SystemExit):
            self.ig.publish('tok', 'https://x/v.mp4', 'c', poll=0)
        self.assertFalse(any(p == '/ig/42/media_publish' for m, p, b in SEEN))

    def test_no_note_no_post(self):
        def refused():
            raise SystemExit('the note could not be saved')

        with self.assertRaises(SystemExit):
            self.ig.publish('tok', 'https://x/v.mp4', 'c', poll=0, before=refused)
        self.assertFalse(any(p == '/ig/42/media_publish' for m, p, b in SEEN))

    def test_the_note_is_on_github_before_the_post_and_only_once(self):
        with tempfile.TemporaryDirectory() as d:
            up, one, two = (Path(d) / x for x in ('up.git', 'one', 'two'))
            git = lambda at, *a: sp.run(['git', '-C', str(at), *a], check=True, capture_output=True, text=True).stdout
            sp.run(['git', 'init', '-q', '--bare', '-b', 'main', str(up)], check=True)
            for x in (one, two):
                sp.run(['git', 'clone', '-q', str(up), str(x)], check=True, capture_output=True)
                git(x, 'config', 'user.name', 'a')
                git(x, 'config', 'user.email', 'a@b')
            (one / 'instagram_posted.txt').write_text('2026-12-01 | 1 | old | https://i/1\n')
            git(one, 'add', '.')
            git(one, 'commit', '-qm', 'x')
            git(one, 'push', '-q', '-u', 'origin', 'HEAD:main')
            git(two, 'pull', '-q', 'origin', 'main')
            git(two, 'branch', '-u', 'origin/main')
            self.ig.claim('7', 'పేరు', one)
            self.assertIn('| 7 | పేరు | started', git(up, 'show', 'main:instagram_posted.txt'))
            with self.assertRaises(SystemExit):  # a second start that still has the older list
                self.ig.claim('7', 'పేరు', two)
            self.assertEqual(git(up, 'show', 'main:instagram_posted.txt').count('| 7 |'), 1)

    def test_system_user_token_with_account_id(self):
        mid, link, user = self.ig.publish('EAAtest', 'https://x/v.mp4', 'c', poll=0, uid='42')
        self.assertEqual((mid, user), ('M1', 'meekutelusaworld'))
        self.assertFalse(any(p == '/ig/me' for m, p, b in SEEN))

    def test_refresh(self):
        self.assertEqual(self.ig.refresh_token('tok'), 60)

    def test_next_slot(self):
        utc = datetime.timezone.utc
        mon = self.ig.next_slot(
            datetime.datetime(2026, 12, 21, 23, 0, tzinfo=utc)
        )  # Mon 6 pm Toronto = Tue 4:30 am IST
        self.assertEqual((mon.weekday(), mon.hour, mon.minute), (1, 18, 30))
        fri = self.ig.next_slot(datetime.datetime(2026, 12, 25, 14, 0, tzinfo=utc))  # Fri 7:30 pm IST -> Sat 6:30 pm
        self.assertEqual((fri.weekday(), fri.hour, fri.minute), (5, 18, 30))
        noon = self.ig.next_slot(datetime.datetime(2026, 12, 25, 6, 0, tzinfo=utc))
        self.assertEqual((noon.weekday(), noon.hour, noon.minute), (4, 18, 30))


if __name__ == '__main__':
    unittest.main()
