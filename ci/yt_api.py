"""Uploads to YouTube with the channel owner's own Google app (secret YOUTUBE_SIGNIN, made by connect_youtube.py).

A video goes up private, waits until YouTube has processed it (Shorts take a thumbnail only then), gets its thumbnail and
playlists, and only then becomes public, so nobody sees it unfinished. Tokens are never printed. Free: 100 uploads a day.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API, UP, TOKEN = (
    'https://www.googleapis.com/youtube/v3',
    'https://www.googleapis.com/upload/youtube/v3',
    'https://oauth2.googleapis.com/token',
)


class Failed(Exception):
    """YouTube said no; the text says why"""


class YouTube:
    def __init__(self, signin):
        self.s = json.loads(signin)
        self.token, self.until = '', 0

    def auth(self):
        if time.time() > self.until:
            data = urllib.parse.urlencode(
                {k: self.s[k] for k in ('client_id', 'client_secret', 'refresh_token')}
                | {'grant_type': 'refresh_token'}
            ).encode()
            t = self.http('POST', TOKEN, data, {'Content-Type': 'application/x-www-form-urlencoded'}, signed=False)[0]
            self.token, self.until = t['access_token'], time.time() + int(t.get('expires_in', 3600)) - 300
        return {'Authorization': f'Bearer {self.token}'}

    def http(self, method, url, data=None, headers=None, signed=True, timeout=120):
        req = urllib.request.Request(url, data, {**(self.auth() if signed else {}), **(headers or {})}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                return (json.loads(body) if body else {}), r.headers
        except urllib.error.HTTPError as e:
            if e.code == 308:
                return None, e.headers  # an upload that is not complete yet
            try:
                d = json.loads(e.read())
            except ValueError:
                d = {}
            err = d.get('error')
            why = err.get('message') if isinstance(err, dict) else d.get('error_description') or err
            if url == TOKEN:
                why = f'the sign-in no longer works ({why}): run the connect command again'
            e2 = Failed(f'HTTP {e.code}: {str(why)[:300]}')
            e2.code = e.code
            raise e2 from None

    def call(self, method, what, data=None, **q):
        return self.http(
            method,
            f'{API}/{what}?' + urllib.parse.urlencode(q),
            None if data is None else json.dumps(data).encode(),
            {'Content-Type': 'application/json'},
        )[0]

    def channel(self):
        c = (self.call('GET', 'channels', part='id,snippet', mine='true').get('items') or [None])[0]
        if not c or c['id'] != self.s['channel']:
            raise Failed('the sign-in belongs to another channel')
        return c['snippet']['title']

    def banner(self, file):
        """puts the picture at the top of the channel page; every other channel setting is sent back exactly as it was"""
        old = self.call('GET', 'channels', part='brandingSettings', mine='true')['items'][0]
        url = self.http(
            'POST',
            f'{UP}/channelBanners/insert?uploadType=media',
            Path(file).read_bytes(),
            {'Content-Type': 'image/png'},
        )[0]['url']
        new = json.loads(json.dumps(old['brandingSettings']))
        new.setdefault('image', {})['bannerExternalUrl'] = url
        self.call('PUT', 'channels', {'id': self.s['channel'], 'brandingSettings': new}, part='brandingSettings')
        now = self.call('GET', 'channels', part='brandingSettings', mine='true')['items'][0]['brandingSettings']
        lost = [k for k, v in old['brandingSettings'].get('channel', {}).items() if now.get('channel', {}).get(k) != v]
        return now.get('image', {}).get('bannerExternalUrl') != old['brandingSettings'].get('image', {}).get(
            'bannerExternalUrl'
        ), lost

    def upload(self, file, title, text, tags, kids, pause=10):
        """the id of the new private video. A broken connection is picked up where it stopped, so nothing goes up twice."""
        size = Path(file).stat().st_size
        meta = {
            'snippet': {
                'title': title[:100],
                'description': text.encode()[:4900].decode('utf-8', 'ignore'),
                'tags': tags,
                'categoryId': '27',
                'defaultLanguage': 'te',
                'defaultAudioLanguage': 'te',
            },
            'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': kids, 'containsSyntheticMedia': True},
        }
        place = self.http(
            'POST',
            f'{UP}/videos?uploadType=resumable&part=snippet,status',
            json.dumps(meta).encode(),
            {
                'Content-Type': 'application/json',
                'X-Upload-Content-Length': str(size),
                'X-Upload-Content-Type': 'video/mp4',
            },
        )[1]['Location']
        have = 0
        for step in range(8):
            try:
                with open(file, 'rb') as f:
                    f.seek(have)
                    rest = f.read()
                done, h = self.http(
                    'PUT',
                    place,
                    rest,
                    {'Content-Type': 'video/mp4', 'Content-Range': f'bytes {have}-{size - 1}/{size}'},
                    timeout=900,
                )
                if done:
                    return done['id']
            except Failed as e:
                if e.code < 500:
                    raise
            except OSError:
                pass
            time.sleep(pause * (step + 1))
            try:
                done, h = self.http('PUT', place, b'', {'Content-Range': f'bytes */{size}'})  # how much has arrived?
            except (Failed, OSError):
                continue
            if done:
                return done['id']
            have = int(h['Range'].split('-')[1]) + 1 if h.get('Range') else 0
        raise Failed('the upload did not get through')

    def processed(self, video, pause=15, most=1500):
        for _ in range(most // max(1, pause)):
            v = (self.call('GET', 'videos', part='status,processingDetails', id=video).get('items') or [None])[0]
            if not v:
                raise Failed('the video is gone')
            if v['status'].get('uploadStatus') in ('failed', 'rejected', 'deleted'):
                raise Failed(
                    f'YouTube refused the video ({v["status"].get("rejectionReason") or v["status"].get("failureReason")})'
                )
            if (
                v['status'].get('uploadStatus') == 'processed'
                or (v.get('processingDetails') or {}).get('processingStatus') == 'succeeded'
            ):
                return True
            time.sleep(pause)
        return False

    def thumbnail(self, video, file, pause=20):
        for step in range(5):
            try:
                self.http(
                    'POST',
                    f'{UP}/thumbnails/set?uploadType=media&videoId={video}',
                    Path(file).read_bytes(),
                    {'Content-Type': 'image/jpeg'},
                )
                return
            except Failed as e:
                if step == 4 or e.code in (401,):
                    raise
            time.sleep(pause)

    def playlists(self, video, names):
        """adds the video to the channel's playlists whose title contains one of the names"""
        out = []
        for p in self.call('GET', 'playlists', part='snippet', mine='true', maxResults=50).get('items') or []:
            if any(n.lower() in p['snippet']['title'].lower() for n in names):
                self.call(
                    'POST',
                    'playlistItems',
                    {'snippet': {'playlistId': p['id'], 'resourceId': {'kind': 'youtube#video', 'videoId': video}}},
                    part='snippet',
                )
                out.append(p['snippet']['title'])
        return out

    def show(self, video, privacy='public', kids=False, at=None):
        """at = '2026-12-26T13:30:00Z': stays private until YouTube itself publishes it at that moment"""
        if at:
            privacy = 'private'
        r = self.call(
            'PUT',
            'videos',
            {
                'id': video,
                'status': {'privacyStatus': privacy, 'selfDeclaredMadeForKids': kids, 'containsSyntheticMedia': True}
                | ({'publishAt': at} if at else {}),
            },
            part='status',
        )
        if r['status']['privacyStatus'] != privacy:
            raise Failed(f'YouTube keeps the video {r["status"]["privacyStatus"]}')

    def finish(self, video, cover, names, kids, privacy='public', pause=15, at=None):
        """thumbnail, playlists, then the final visibility. Returns what did not work: the video goes out all the same."""
        missing = []
        self.processed(video, pause)
        try:
            self.thumbnail(video, cover, pause)
        except (Failed, OSError) as e:
            missing.append(f'thumbnail ({e})')
        try:
            self.playlists(video, names)
        except (Failed, OSError) as e:
            missing.append(f'playlists ({e})')
        self.show(video, privacy, kids, at)
        return missing

    def state(self, video):
        """public, private, unlisted, or '' when the owner deleted it"""
        v = (self.call('GET', 'videos', part='status', id=video).get('items') or [None])[0]
        return v['status']['privacyStatus'] if v else ''
