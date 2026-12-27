"""Run once on the owner's Mac: connects both YouTube channels to their GitHub repositories.

    curl -fsSL https://raw.githubusercontent.com/anilkumardvr/weirdoai-shorts/main/ci/connect_youtube.py -o /tmp/connect.py && python3 /tmp/connect.py

It takes the app's key file from Downloads (client_secret_....json), opens Google's permission page once per channel, checks
that the right channel was chosen, and stores the sign-in as the secret YOUTUBE_SIGNIN. Nothing secret is shown.
"""

import base64
import hashlib
import http.server
import json
import secrets
import shutil
import subprocess as sp
import sys
import urllib.parse
import webbrowser
from pathlib import Path

CHANNELS = [
    ('మీకు తెలుసా (Meeku Telusa)', 'anilkumardvr/weirdoai-shorts', lambda c: c['id'] == 'UCIa9kk20rxvzLJ7jyrwCBJQ'),
    ('అమ్మమ్మ కథలు (Ammamma Kathalu)', 'anilkumardvr/ammamma-kathalu', lambda c: 'అమ్మమ్మ' in c['snippet']['title']),
]
SCOPE = 'https://www.googleapis.com/auth/youtube'


def curl(config):
    """the Mac's own curl; everything secret goes through its standard input, not the command line"""
    r = sp.run(['curl', '-sS', '--max-time', '60', '-K', '-'], input=config, capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        sys.exit(f'No answer from Google. {r.stderr.strip()[:200]}')


def permission(app):
    """Google's permission page in the browser; returns the sign-in"""
    got, state, check = {}, secrets.token_urlsafe(16), secrets.token_urlsafe(48)

    class Page(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if q.get('state') == state:
                got.update(q)
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write('<h2>Done. Go back to Terminal.</h2>'.encode())

    srv = http.server.HTTPServer(('127.0.0.1', 0), Page)
    back = f'http://127.0.0.1:{srv.server_port}'
    challenge = base64.urlsafe_b64encode(hashlib.sha256(check.encode()).digest()).rstrip(b'=').decode()
    webbrowser.open(
        'https://accounts.google.com/o/oauth2/v2/auth?'
        + urllib.parse.urlencode(
            dict(
                client_id=app['client_id'],
                redirect_uri=back,
                response_type='code',
                scope=SCOPE,
                access_type='offline',
                prompt='consent select_account',
                state=state,
                code_challenge=challenge,
                code_challenge_method='S256',
            )
        )
    )
    while 'code' not in got and 'error' not in got:
        srv.handle_request()
    srv.server_close()
    if 'error' in got:
        sys.exit('Permission was not given. Run the command again when you are ready.')
    body = urllib.parse.urlencode(
        dict(
            client_id=app['client_id'],
            client_secret=app['client_secret'],
            code=got['code'],
            code_verifier=check,
            grant_type='authorization_code',
            redirect_uri=back,
        )
    )
    t = curl(f'url = "https://oauth2.googleapis.com/token"\ndata = "{body}"\n')
    if not t.get('refresh_token'):
        sys.exit(
            f'Google gave no lasting sign-in ({t.get("error_description") or t.get("error") or "no reason"}). Run the command again.'
        )
    if SCOPE not in t.get('scope', ''):
        sys.exit('The YouTube box was not ticked on the permission page. Run the command again and tick it.')
    return t


def store(repo, value):
    if shutil.which('gh') and sp.run(['gh', 'auth', 'status'], capture_output=True).returncode == 0:
        r = sp.run(
            ['gh', 'secret', 'set', 'YOUTUBE_SIGNIN', '--repo', repo], input=value, capture_output=True, text=True
        )
        if r.returncode == 0:
            print('   Saved in GitHub.')
            return
    sp.run(['pbcopy'], input=value, text=True)
    page = f'https://github.com/{repo}/settings/secrets/actions/new'
    webbrowser.open(page)
    print(
        f'   The sign-in is copied. On the GitHub page that opened ({repo}):\n   Name: YOUTUBE_SIGNIN   Secret: press Cmd+V   then click "Add secret".'
    )
    input('   Press Enter here when it is added... ')
    sp.run(['pbcopy'], input='', text=True)


def main():
    files = sorted((Path.home() / 'Downloads').glob('client_secret*.json'), key=lambda f: f.stat().st_mtime)
    if not files:
        sys.exit('The key file is not in Downloads. In Google Cloud click "Download JSON" first.')
    app = json.loads(files[-1].read_text())['installed']
    for name, repo, right in CHANNELS:
        print(
            f'\n▶ {name}\n   In the browser: choose your Google account, then the channel {name}.\n   "Google hasn\'t verified this app": click Advanced, then "Go to Telugu Channels Uploader". It is your own app.'
        )
        while True:
            t = permission(app)
            mine = (
                curl(
                    f'url = "https://www.googleapis.com/youtube/v3/channels?part=id,snippet&mine=true"\nheader = "Authorization: Bearer {t["access_token"]}"\n'
                ).get('items')
                or []
            )
            if mine and right(mine[0]):
                break
            print(
                f'   That was {mine[0]["snippet"]["title"] if mine else "an account without a channel"}. Please choose {name}.'
            )
        print(f'   Connected: {mine[0]["snippet"]["title"]}')
        store(
            repo,
            json.dumps(
                dict(
                    client_id=app['client_id'],
                    client_secret=app['client_secret'],
                    refresh_token=t['refresh_token'],
                    channel=mine[0]['id'],
                )
            ),
        )
    print(f'\n✅ Both channels are connected. You can delete {files[-1].name} from Downloads now.')


if __name__ == '__main__':
    main()
