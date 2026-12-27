"""scenes.py falls back from Cloudflare to Pollinations when the free allowance runs out (no network: fake urlopen)."""

import base64
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / '.claude/skills/faceless-shorts/styles/ai-animation/example/tools'
sys.path.insert(0, str(TOOLS))
import scenes  # noqa: E402


def png(color):
    r = subprocess.run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-f',
            'lavfi',
            '-i',
            f'color=c={color}:s=864x1536',
            '-frames:v',
            '1',
            '-c:v',
            'png',
            '-f',
            'image2pipe',
            '-',
        ],
        capture_output=True,
    )
    return r.stdout


class Resp(io.BytesIO):
    def __init__(self, data, ctype):
        super().__init__(data)
        self.headers = {'Content-Type': ctype}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


class Fallback(unittest.TestCase):
    def test_cloudflare_then_pollinations(self):
        red, blue = png('red'), png('blue')
        calls = {'cf': 0, 'poll': 0}

        def fake(req, timeout=0):
            url = req.full_url if hasattr(req, 'full_url') else req
            if 'api.cloudflare.com' in url:
                calls['cf'] += 1
                if calls['cf'] > 2:
                    raise urllib.error.HTTPError(
                        url,
                        429,
                        'limit',
                        {},
                        io.BytesIO(
                            b'{"errors":[{"message":"you have used up your daily free allocation of 10,000 neurons"}]}'
                        ),
                    )
                return Resp(
                    json.dumps({'result': {'image': base64.b64encode(red).decode()}}).encode(), 'application/json'
                )
            calls['poll'] += 1
            assert 'nologo=true' in url and 'width=864' in url
            return Resp(blue + b'\0' * 30000, 'image/png')

        with tempfile.TemporaryDirectory() as d:
            P = Path(d)
            (P / 'script.json').write_text(
                json.dumps({'title': 't', 'lines': [{'scene': f'scene {i}'} for i in range(4)]})
            )
            env = {
                'CLOUDFLARE_ACCOUNT_ID': 'a',
                'CLOUDFLARE_API_TOKEN': 'b',
                'POLLINATIONS_GAP': '0',
                'POLLINATIONS': 'on',
                'FAL_KEY': '',
            }
            with (
                mock.patch.dict(os.environ, env),
                mock.patch('urllib.request.urlopen', fake),
                mock.patch('time.sleep', lambda s: None),
                mock.patch.object(sys, 'argv', ['scenes.py', str(P)]),
            ):
                scenes.main()
            items = json.loads((P / 'data/footage.json').read_text())
        self.assertEqual([it['source'] for it in items], ['cloudflare', 'cloudflare', 'pollinations', 'pollinations'])
        self.assertEqual(calls['poll'], 2)


if __name__ == '__main__':
    unittest.main()
