"""The direct YouTube upload against a fake YouTube on this machine."""

import datetime
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'ci'))
import youtube as y
import yt_api

TODAY = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
VIDEO = bytes(range(256)) * 400


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, obj=None, **h):
        b = json.dumps(obj).encode() if obj is not None else b''
        self.send_response(code)
        [self.send_header(k.replace('_', '-'), v) for k, v in h.items()]
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def handle_any(self):
        S = self.server
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        p = self.path
        S.log.append((self.command, p.split('?')[0], body))
        if p == '/token':
            return self.reply(200, {'access_token': 'a', 'expires_in': 3600})
        if 'channels?' in p:
            return self.reply(200, {'items': [{'id': 'CH', 'snippet': {'title': 'Meeku'}}]})
        if 'uploadType=resumable' in p:
            S.meta = json.loads(body)
            return self.reply(200, {}, Location=f'http://127.0.0.1:{S.server_port}/session')
        if p == '/session':
            r = self.headers['Content-Range']
            if not r.startswith('bytes *'):
                a = int(r.split()[1].split('-')[0])
                S.got[a:] = body[:50000] if S.breaks else body
                if S.breaks:
                    S.breaks -= 1
                    return self.reply(503, {})
            return (
                self.reply(200, {'id': 'VID'})
                if len(S.got) == len(VIDEO)
                else self.reply(308, None, Range=f'bytes=0-{len(S.got) - 1}')
            )
        if 'thumbnails/set' in p:
            S.thumb = body
            return self.reply(S.thumb_code, {'error': {'message': 'no thumb'}} if S.thumb_code != 200 else {})
        if self.command == 'GET' and '/videos?' in p:
            return self.reply(200, {'items': [{'status': {'uploadStatus': 'processed'}}]})
        if self.command == 'GET' and '/playlists?' in p:
            return self.reply(
                200,
                {
                    'items': [
                        {'id': 'P1', 'snippet': {'title': 'x | Human Body'}},
                        {'id': 'P2', 'snippet': {'title': 'Telugu Facts Shorts'}},
                        {'id': 'P3', 'snippet': {'title': 'What If'}},
                    ]
                },
            )
        if '/playlistItems?' in p:
            S.lists.append(json.loads(body)['snippet']['playlistId'])
            return self.reply(200, {})
        if self.command == 'PUT' and '/videos?' in p:
            if S.show_code != 200:
                return self.reply(S.show_code, {'error': {'message': 'later'}})
            S.privacy.append(json.loads(body)['status']['privacyStatus'])
            return self.reply(200, {'status': {'privacyStatus': S.privacy[-1]}})
        self.reply(404, {})

    do_GET = do_POST = do_PUT = handle_any


class Direct(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        old = os.getcwd()
        os.chdir(t.name)
        self.addCleanup(os.chdir, old)
        s = self.s = ThreadingHTTPServer(('127.0.0.1', 0), Fake)
        s.log, s.got, s.breaks, s.thumb_code, s.show_code, s.lists, s.privacy = [], bytearray(), 0, 200, 200, [], []
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        base = f'http://127.0.0.1:{s.server_port}'
        Path('instagram_posted.txt').write_text(f'{TODAY} | 3 | b | l\n')
        Path('youtube_posted.txt').write_text('')
        self.told = []
        rel = lambda run: (
            'https://x/short.mp4',
            {'title': 'T | t', 'description': 'd', 'tags': ['a'], 'pillar': 'Human Body'},
        )
        get = lambda u, f: Path(f).write_bytes(VIDEO if str(f).endswith('mp4') else b'JPG')
        for m in (
            mock.patch.multiple(yt_api, API=base, UP=base + '/up', TOKEN=base + '/token'),
            mock.patch.object(y, 'release', rel),
            mock.patch.object(y.urllib.request, 'urlretrieve', get),
            mock.patch.object(y, 'tell', lambda *a: self.told.append(a)),
            mock.patch.dict(
                os.environ,
                {'YOUTUBE_SIGNIN': json.dumps(dict(client_id='c', client_secret='s', refresh_token='r', channel='CH'))},
            ),
        ):
            m.start()
            self.addCleanup(m.stop)

    def test_everything_is_set_before_it_becomes_public(self):
        y.main('post', 0)
        y.main('post', 0)
        s = self.s
        self.assertEqual((bytes(s.got) == VIDEO, s.thumb, s.lists, s.privacy), (True, b'JPG', ['P1', 'P2'], ['public']))
        self.assertEqual(
            (s.meta['status']['privacyStatus'], s.meta['status']['selfDeclaredMadeForKids'], s.meta['snippet']['tags']),
            ('private', False, ['a']),
        )
        self.assertEqual(y.rows(y.DONE)[0][3:], ['https://youtube.com/shorts/VID', 'yt:VID'])
        self.assertEqual(len(self.told), 1)

    def test_a_broken_upload_goes_on_where_it_stopped(self):
        self.s.breaks = 1
        y.main('post', 0)
        self.assertEqual(bytes(self.s.got), VIDEO)
        self.assertEqual(sum('uploadType' in p or p.endswith('/up/videos') for _, p, _ in self.s.log), 1)

    def test_no_thumbnail_is_told_but_the_video_goes_out(self):
        self.s.thumb_code = 403
        y.main('post', 0)
        self.assertEqual(self.s.privacy, ['public'])
        self.assertIn('thumbnail', self.told[0][2])

    def test_an_uploaded_video_is_only_made_public_the_next_time(self):
        self.s.show_code = 500
        with self.assertRaises(SystemExit):
            y.main('post', 0)
        self.assertTrue(y.rows(y.DONE)[0][4].endswith(':private'))
        self.s.show_code = 200
        y.main('post', 0)
        self.assertEqual(self.s.privacy, ['public'])
        self.assertEqual(sum(p.endswith('/up/videos') for _, p, _ in self.s.log), 1)
        self.assertEqual(self.s.lists, ['P1', 'P2'])

    def test_the_wrong_channel_stops_everything(self):
        with mock.patch.dict(
            os.environ,
            {'YOUTUBE_SIGNIN': json.dumps(dict(client_id='c', client_secret='s', refresh_token='r', channel='OTHER'))},
        ):
            with self.assertRaises(SystemExit):
                y.main('post', 0)
        self.assertEqual(self.s.privacy, [])

    def test_the_test_video_ends_private(self):
        y.main('test', 0)
        self.assertEqual(self.s.privacy, ['unlisted', 'private'])
        self.assertEqual(y.rows(y.DONE), [])


if __name__ == '__main__':
    unittest.main()
