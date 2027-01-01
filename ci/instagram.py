"""Post a rendered Short to Instagram as a Reel (Instagram API with Instagram Login).

    python ci/instagram.py post <render run id>     # needs out/meta.json, env IG_ACCESS_TOKEN, GH_TOKEN, GITHUB_REPOSITORY
    python ci/instagram.py next-slot                # prints the next peak posting time

Works with both token kinds: a Meta system-user token ("EAA...", from the app's "API setup with Unified login"; never
expires; graph.facebook.com; needs the Instagram account ID, instagram.user_id in config/brand.yaml) and an Instagram
Login token ("IG...", 60 days, refreshed on every post; graph.instagram.com).
The API takes a video URL that Meta downloads. The URL is a short-lived signed
download link to the run's GitHub Release asset (short.mp4), so nothing has to be hosted anywhere else.
The access token and the signed link are never printed.
"""

import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRAPH = os.environ.get('IG_GRAPH', '')  # tests override; else picked from the token kind
GRAPH_IG, GRAPH_FB = 'https://graph.instagram.com/v25.0', 'https://graph.facebook.com/v25.0'
REFRESH = os.environ.get('IG_REFRESH', 'https://graph.instagram.com/refresh_access_token')
GH_API = os.environ.get('GH_API', 'https://api.github.com')
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
SLOTS = [(18, 32), (20, 23)]  # two videos a day, India time (the owner's wish of 2026-12-31)


class ApiError(Exception):
    def __init__(self, code, body):
        super().__init__(f'HTTP {code}: {body[:300]}')
        self.code, self.body = code, body


def call(method, url, data=None, headers=None):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        raise ApiError(e.code, e.read().decode('utf-8', 'replace')) from None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def video_url(repo, run_id, gh_token, name='short.mp4', required=True):
    """signed, short-lived download URL of a file (short.mp4, thumbnail.jpg) in the release made by this render run"""
    auth = {'Authorization': f'Bearer {gh_token}', 'Accept': 'application/vnd.github+json'}
    rels = call('GET', f'{GH_API}/repos/{repo}/releases?per_page=50', headers=auth)
    rel = next((r for r in rels if str(r.get('tag_name', '')).endswith(f'-{run_id}')), None)
    if not rel:
        raise SystemExit(f'::error::no GitHub Release found for render run {run_id} (only successful runs make one)')
    asset = next((a for a in rel['assets'] if a['name'] == name), None)
    if not asset:
        if not required:
            return None
        raise SystemExit(f'::error::release {rel["tag_name"]} has no {name}')
    req = urllib.request.Request(
        f'{GH_API}/repos/{repo}/releases/assets/{asset["id"]}', headers={**auth, 'Accept': 'application/octet-stream'}
    )
    try:
        urllib.request.build_opener(NoRedirect).open(req, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 307) and e.headers.get('Location'):
            loc = e.headers['Location']
            print(f'::add-mask::{loc}')
            return loc
        raise SystemExit(f'::error::could not get the video download link (HTTP {e.code})')
    raise SystemExit('::error::GitHub did not return a download link for short.mp4')


def refresh_token(token):
    """keep the 60-day token alive; returns days left (None if Instagram refused the refresh)"""
    try:
        r = call(
            'GET', f'{REFRESH}?' + urllib.parse.urlencode({'grant_type': 'ig_refresh_token', 'access_token': token})
        )
    except ApiError as e:
        print(f'::warning::token refresh failed ({e.code}); the token keeps its current expiry')
        return None
    if r.get('access_token') and r['access_token'] != token:
        print(
            '::warning::Instagram issued a new token string. Generate a token again in the Meta app dashboard and '
            'update the IG_ACCESS_TOKEN secret before the old one expires.'
        )
    return int(r.get('expires_in', 0)) // 86400


def graph_for(token):
    return GRAPH or (GRAPH_FB if token.startswith('EAA') else GRAPH_IG)


def publish(token, url, caption, ai_label=True, poll=20, max_wait=600, uid=None, cover=None, before=None):
    """before: called right before the Reel goes live, when nothing can be taken back any more"""
    G = graph_for(token)
    if uid:  # system-user token: the Instagram account is named explicitly
        me = call('GET', f'{G}/{uid}?' + urllib.parse.urlencode({'fields': 'username', 'access_token': token}))
    else:
        me = call('GET', f'{G}/me?' + urllib.parse.urlencode({'fields': 'user_id,username', 'access_token': token}))
        uid = me.get('user_id') or me.get('id')
    data = {'media_type': 'REELS', 'video_url': url, 'caption': caption, 'share_to_feed': 'true', 'access_token': token}
    if ai_label:
        data['is_ai_generated'] = 'true'
    if cover:
        data['cover_url'] = cover
    try:
        c = call('POST', f'{G}/{uid}/media', data)
    except ApiError as e:  # an older API version may not know the optional fields
        if ai_label and e.code == 400 and 'is_ai_generated' in e.body:  # never without its label
            raise SystemExit('::error::Instagram refused the AI label, so the Reel is not posted') from None
        if e.code == 400 and ('share_to_feed' in e.body or 'cover_url' in e.body):
            data.pop('share_to_feed', None)
            data.pop('cover_url', None)
            print('::warning::Instagram refused the share-to-feed field or the thumbnail; posting without them')
            c = call('POST', f'{G}/{uid}/media', data)
        else:
            raise
    cid, waited, status = c['id'], 0, ''
    while waited <= max_wait:
        status = call(
            'GET', f'{G}/{cid}?' + urllib.parse.urlencode({'fields': 'status_code,status', 'access_token': token})
        )
        if status.get('status_code') == 'FINISHED':
            break
        if status.get('status_code') in ('ERROR', 'EXPIRED'):
            raise SystemExit(
                f'::error::Instagram could not process the video: {status.get("status", status.get("status_code"))}'
            )
        time.sleep(poll)
        waited += poll
    else:
        raise SystemExit(f'::error::Instagram was still processing the video after {max_wait // 60} minutes')
    if before:
        before()
    m = call('POST', f'{G}/{uid}/media_publish', {'creation_id': cid, 'access_token': token})
    link = call('GET', f'{G}/{m["id"]}?' + urllib.parse.urlencode({'fields': 'permalink', 'access_token': token}))
    return m['id'], link.get('permalink', ''), me.get('username', '')


def claim(run_id, title, root=ROOT):
    """writes "started" into instagram_posted.txt on GitHub before the Reel goes live: a lost answer or a second start can then never post it
    twice. Without the note on GitHub nothing is posted."""
    import subprocess as sp
    import uuid

    me = uuid.uuid4().hex[
        :8
    ]  # two starts in the same second would otherwise make the very same commit, and both pushes would succeed
    git = lambda *a: sp.run(['git', '-C', str(root), *a], capture_output=True, text=True)
    f = root / 'instagram_posted.txt'
    for step in range(3):
        old = f.read_text(encoding='utf-8') if f.is_file() else ''
        if f'| {run_id} |' in old:
            raise SystemExit(f'::error::run {run_id} is already posted or was started: look at Instagram first')
        today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        f.write_text(old.rstrip('\n') + f'\n{today} | {run_id} | {title} | started\n', encoding='utf-8')
        git('add', f.name)
        if git('commit', '-qm', f'Claim: {title} ({me})').returncode:
            raise SystemExit('::error::the note could not be written: nothing is posted')
        if git('push', '-q').returncode == 0:
            return
        git('reset', '-q', '--hard', 'HEAD~1')
        git('pull', '-q', '--rebase')
        time.sleep(3 * step)
    raise SystemExit('::error::the note could not be saved on GitHub: nothing is posted')


def next_slot(now=None):
    now = (now or datetime.datetime.now(datetime.timezone.utc)).astimezone(IST)
    for d in range(8):
        day = now + datetime.timedelta(days=d)
        for h, m in SLOTS:
            t = day.replace(hour=h, minute=m, second=0, microsecond=0)
            if t > now:
                return t


def out(**kv):
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            for k, v in kv.items():
                f.write(f'{k}={v}\n')


def check():
    """verify the token and account without posting anything"""
    token = os.environ.get('IG_ACCESS_TOKEN', '').strip()
    if not token:
        raise SystemExit('::error::the IG_ACCESS_TOKEN secret is not set')
    sys.path.insert(0, str(ROOT / 'ci'))
    import brand

    uid = os.environ.get('IG_USER_ID') or str((brand.load().get('instagram') or {}).get('user_id') or '')
    G = graph_for(token)
    try:
        q = urllib.parse.urlencode({'fields': 'username', 'access_token': token})
        me = call(
            'GET',
            f'{G}/{uid}?{q}'
            if uid
            else f'{G}/me?' + urllib.parse.urlencode({'fields': 'user_id,username', 'access_token': token}),
        )
        uid = uid or me.get('user_id')
        lim = call(
            'GET',
            f'{G}/{uid}/content_publishing_limit?'
            + urllib.parse.urlencode({'fields': 'quota_usage,config', 'access_token': token}),
        )
    except ApiError as e:
        raise SystemExit(f'::error::token check failed: {e}')
    used = (lim.get('data') or [{}])[0].get('quota_usage', '?')
    print(
        f'token OK for @{me.get("username")} · {"never expires" if token.startswith("EAA") else "60-day token"} · posts used in the last 24 h: {used}'
    )
    out(username=me.get('username', ''))


def delete(link):
    """delete one of our Reels, given its instagram.com link (or media id). Permanent."""
    token = os.environ.get('IG_ACCESS_TOKEN', '').strip()
    if not token:
        raise SystemExit('::error::the IG_ACCESS_TOKEN secret is not set')
    sys.path.insert(0, str(ROOT / 'ci'))
    import brand

    uid = os.environ.get('IG_USER_ID') or str((brand.load().get('instagram') or {}).get('user_id') or '')
    G = graph_for(token)
    code = link.rstrip('/').split('/')[-1]
    mid = code if code.isdigit() else None
    url = f'{G}/{uid}/media?' + urllib.parse.urlencode({'fields': 'id,permalink', 'limit': 50, 'access_token': token})
    while not mid and url:
        page = call('GET', url)
        mid = next((m['id'] for m in page.get('data', []) if code in (m.get('permalink') or '')), None)
        url = (page.get('paging') or {}).get('next')
    if not mid:
        raise SystemExit(f'::error::no Reel {code} on this account')
    try:
        r = call('DELETE', f'{G}/{mid}?' + urllib.parse.urlencode({'access_token': token}))
    except ApiError as e:
        raise SystemExit(f'::error::delete failed: {e}')
    print(f'deleted Reel {code} (media {mid}): {r}')


def main():
    if sys.argv[1:2] == ['check']:
        return check()
    if sys.argv[1:2] == ['delete']:
        return delete(sys.argv[2])
    if sys.argv[1:2] == ['next-slot']:
        t = next_slot()
        toronto = t.astimezone(datetime.timezone(datetime.timedelta(hours=-5)))
        print(f'{t:%a %d %b, %I:%M %p} IST ({toronto:%a %I:%M %p} Toronto, winter time)')
        return
    run_id = sys.argv[2]
    token = os.environ.get('IG_ACCESS_TOKEN', '').strip()
    if not token:
        raise SystemExit('::error::the IG_ACCESS_TOKEN secret is not set (see README → Instagram)')
    M = json.loads((ROOT / 'out/meta.json').read_text(encoding='utf-8'))
    caption = M.get('instagram_caption')
    if not caption:  # videos rendered before the Instagram caption existed
        sys.path.insert(0, str(ROOT / 'ci'))
        import brand
        import finalize_meta

        caption = finalize_meta.ig_caption(M, brand.load())
    sys.path.insert(0, str(ROOT / 'ci'))
    import brand

    ig = brand.load().get('instagram') or {}
    ai_label = bool(ig.get('ai_label', True))
    uid = os.environ.get('IG_USER_ID') or str(ig.get('user_id') or '') or None
    if token.startswith('EAA') and not uid:
        raise SystemExit(
            '::error::a Meta system-user token needs the Instagram account ID (instagram.user_id in config/brand.yaml)'
        )
    try:
        repo, ght = os.environ['GITHUB_REPOSITORY'], os.environ['GH_TOKEN']
        cover = video_url(repo, run_id, ght, 'thumbnail.jpg', required=False)
        note = None
        if os.environ.get('CLAIM') == 'yes':
            title = ' '.join(M['title'].replace('|', '/').split())
            note = lambda: claim(run_id, title)
        mid, link, user = publish(
            token, video_url(repo, run_id, ght), caption, ai_label, uid=uid, cover=cover, before=note
        )
    except ApiError as e:
        if e.code in (401, 403) or 'OAuthException' in e.body:
            raise SystemExit(
                f'::error::Instagram rejected the access token ({e.code}). It may have expired: generate a new '
                'one in the Meta app dashboard and update the IG_ACCESS_TOKEN secret.'
            )
        raise SystemExit(f'::error::Instagram API error {e}')
    days = None if token.startswith('EAA') else refresh_token(token)  # system-user tokens never expire
    print(f'posted to @{user}: {link}' + (f' · token valid for {days} more days' if days else ''))
    out(permalink=link, media_id=mid, days_left=days or '')


if __name__ == '__main__':
    main()
