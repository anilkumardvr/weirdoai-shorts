"""How the published videos do, once a day, through the official APIs only: history/analytics.jsonl, one line per story and day.

YouTube Data API: views, likes, comments. YouTube Analytics API: minutes, share watched, subscribers; it needs the extra permission
yt-analytics.readonly, and is skipped while the owner's sign-in doesn't have it. Instagram: the insights of the account's own Reels."""

import datetime
import importlib
import json
import os
import re
import subprocess as sp
import sys
import urllib.error
import urllib.parse
import urllib.request

from . import config, registry

FILE = config.HISTORY / 'analytics.jsonl'
REPORTS = 'https://youtubeanalytics.googleapis.com/v2/reports?'
METRICS = 'views,reach,likes,comments,shares,saved,ig_reels_avg_watch_time,ig_reels_video_view_total_time'


def rows():
    return [json.loads(x) for x in FILE.read_text(encoding='utf-8').splitlines() if x.strip()] if FILE.is_file() else []


def video_id(link):
    m = re.search(r'(?:shorts/|youtu\.be/|v=)([\w-]{11})', link or '')
    return m[1] if m else link if re.fullmatch(r'[\w-]{11}', link or '') else None


def releases():
    r = sp.run(
        ['gh', 'api', '--paginate', f'repos/{os.environ["GITHUB_REPOSITORY"]}/releases?per_page=100', '--jq', '.[] | {tag_name, body}'],
        capture_output=True, text=True,
    )  # fmt: skip
    return [json.loads(x) for x in r.stdout.splitlines()] if r.returncode == 0 else []


def links(reg, rels=releases):
    """fills in where each story was published, from the lists and release notes that the pipeline keeps"""
    names = {f'{r["title"]} / {r["title_en"]}': k for k, r in reg.items()} | {r['title']: k for k, r in reg.items()}
    c = config.settings()['links']
    for f in c.get('files') or []:
        p = config.ROOT / f['file']
        for line in p.read_text(encoding='utf-8').splitlines() if p.is_file() else []:
            x = [y.strip() for y in line.split('|')]
            if len(x) <= f['link']:
                continue
            sid = x[f['story']] if x[f['story']] in reg else names.get(x[f['story']])
            if sid and x[f['link']]:
                got = video_id(x[f['link']]) if f['site'] == 'youtube' else x[f['link']]
                if got and (f['site'] == 'youtube' or got.startswith('http')):
                    reg[sid].setdefault('links', {})[f['site']] = got
    if c.get('release_tag'):
        for r in rels():
            m = re.fullmatch(c['release_tag'], r['tag_name'])
            if not m or m[1] not in reg:
                continue
            body = r['body'] or ''
            yt, ig = (
                re.search(r'^youtube: posted (\S+)', body, re.M),
                re.search(r'^instagram: posted (\d+)', body, re.M),
            )
            if yt and video_id(yt[1]):
                reg[m[1]].setdefault('links', {})['youtube'] = video_id(yt[1])
            if ig:
                reg[m[1]].setdefault('links', {})['instagram'] = ig[1]
    return reg


def youtube():
    if not os.environ.get('YOUTUBE_SIGNIN', '').strip():
        return None
    sys.path.insert(0, str(config.ROOT / config.settings()['links']['youtube_code']))
    return importlib.import_module('yt_api').YouTube(os.environ['YOUTUBE_SIGNIN'])


def from_youtube(api, ids, today):
    out, notes = {}, []
    for i in range(0, len(ids), 50):
        for v in api.call('GET', 'videos', part='statistics', id=','.join(ids[i : i + 50])).get('items') or []:
            s = v['statistics']
            out[v['id']] = dict(
                views=int(s.get('viewCount', 0)),
                likes=int(s.get('likeCount', 0)),
                comments=int(s.get('commentCount', 0)),
            )
    q = dict(
        ids='channel==MINE', startDate='2026-01-01', endDate=today, dimensions='video', maxResults=200, sort='-views',
        metrics='views,estimatedMinutesWatched,averageViewPercentage,shares,subscribersGained',
    )  # fmt: skip
    try:
        for vid, _, minutes, kept, shares, subs in (
            api.http('GET', REPORTS + urllib.parse.urlencode(q))[0].get('rows') or []
        ):
            if vid in out:
                out[vid] |= dict(minutes=round(minutes), kept=round(kept, 1), shares=shares, subscribers=subs)
    except Exception as e:  # another permission than uploading
        notes.append(f'YouTube watch time not read ({str(e)[:120]}): the sign-in lacks yt-analytics.readonly')
    return out, notes


def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.loads(r.read())


def linked(token):
    """the channel's own Instagram id, found through its Facebook page (publish.py of Ammamma Kathalu)"""
    name = config.settings()['links'].get('instagram_name')
    if not name:
        return ''
    q = urllib.parse.urlencode(
        {'fields': 'instagram_business_account{id,username}', 'limit': 100, 'access_token': token}
    )
    try:
        pages = get('https://graph.facebook.com/v25.0/me/accounts?' + q)['data']
    except (urllib.error.URLError, ValueError, KeyError):
        return ''
    return next(
        (a['id'] for p in pages if (a := p.get('instagram_business_account') or {}).get('username') == name), ''
    )


def from_instagram(token, account, fetch=get):
    """{media id and link: numbers}"""
    out, notes, base = {}, [], 'https://graph.facebook.com/v25.0'
    q = lambda **k: urllib.parse.urlencode(k | {'access_token': token})
    try:
        media = (
            fetch(f'{base}/{account}/media?' + q(fields='id,permalink,like_count,comments_count', limit=60)).get('data')
            or []
        )
    except (urllib.error.URLError, ValueError) as e:
        return out, [f'Instagram not read ({type(e).__name__} {getattr(e, "code", "")})']
    for m in media:
        n = dict(likes=m.get('like_count', 0), comments=m.get('comments_count', 0))
        try:
            for x in fetch(f'{base}/{m["id"]}/insights?' + q(metric=METRICS))['data']:
                n[x['name']] = (x.get('values') or [{}])[0].get('value')
        except (urllib.error.URLError, ValueError, KeyError) as e:
            if not notes:
                notes.append(
                    f'Instagram insights not read (HTTP {getattr(e, "code", "?")}): the token may lack instagram_manage_insights'
                )
        out[m['id']] = out[(m.get('permalink') or '').rstrip('/')] = n
    return out, notes


def collect(reg, today=None):
    today = today or datetime.date.today().isoformat()
    links(reg)
    yt, ig, notes = {}, {}, []
    api = youtube()
    ids = [r['links']['youtube'] for r in reg.values() if (r.get('links') or {}).get('youtube')]
    if api and ids:
        yt, n = from_youtube(api, ids, today)
        notes += n
    token, account = (os.environ.get(k, '').strip() for k in ('INSTAGRAM_TOKEN', 'INSTAGRAM_ACCOUNT'))
    if token and not account:
        account = config.settings()['links'].get('instagram_user') or linked(token)
    if token and account:
        ig, n = from_instagram(token, account)
        notes += n
    new = []
    for sid, r in reg.items():
        k = r.get('links') or {}
        row = dict(day=today, story=sid)
        if k.get('youtube') in yt:
            row['youtube'] = yt[k['youtube']]
        if (k.get('instagram') or '').rstrip('/') in ig:
            row['instagram'] = ig[k['instagram'].rstrip('/')]
        if len(row) > 2:
            new.append(row)
    keep = [x for x in rows() if x['day'] != today]
    FILE.parent.mkdir(exist_ok=True)
    FILE.write_text(
        ''.join(json.dumps(x, ensure_ascii=False, sort_keys=True) + '\n' for x in keep + new), encoding='utf-8'
    )
    registry.save(reg)
    return new, notes


def best(reg, n=3):
    """the most watched stories of the newest day, both sites together"""
    last = {}
    for x in rows():
        last[x['story']] = x
    out = []
    for sid, x in last.items():
        if sid in reg:
            y, i = x.get('youtube') or {}, x.get('instagram') or {}
            out.append(
                dict(
                    id=sid,
                    title=reg[sid]['title'],
                    views=(y.get('views') or 0) + (i.get('views') or 0),
                    kept=y.get('kept'),
                )
            )
    return sorted(out, key=lambda t: -t['views'])[:n] if len(out) >= 5 else []
