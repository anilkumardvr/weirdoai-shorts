"""Post the Short to YouTube right after its Reel, through Buffer's free plan (its app is allowed to post public videos).

    python ci/youtube.py post     every new Reel (today's or yesterday's) that is not on YouTube yet (youtube_posted.txt)
    python ci/youtube.py test     puts the newest video in Buffer as a DRAFT, to try the connection; nothing is published
    python ci/youtube.py check    is the key right and the channel connected? posts nothing

Needs env BUFFER_API_KEY (Buffer → Settings → API), GH_TOKEN, GITHUB_REPOSITORY. The key is never printed.
Buffer's free plan allows one Short per channel in any 24 hours, counted to the second from the last one it sent. When the
last one is younger, the next is booked for the moment it is allowed (GAP). On Saturday that is the evening: the Reel comes
only 16.5 hours after Friday's. Lines of youtube_posted.txt: date | render run | title | link | Buffer post id.
Buffer fetches the video from its public release link. It cannot set a thumbnail or the "related video".
"""

import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = os.environ.get('BUFFER_API', 'https://api.buffer.com')
GH_API = os.environ.get('GH_API', 'https://api.github.com')
REELS, DONE = Path('instagram_posted.txt'), Path('youtube_posted.txt')
CHANNEL = os.environ.get(
    'BUFFER_CHANNEL', '6b2e8c0501be4a856cf5021d'
)  # మీకు తెలుసా in Buffer; the account holds other channels too
GAP = datetime.timedelta(hours=24, minutes=1)
CREATE = """mutation($input: CreatePostInput!) { createPost(input: $input) { __typename
  ... on PostActionSuccess { post { id status dueAt } } ... on MutationError { message } } }"""


class Unsure(Exception):
    """no answer after sending: the video may or may not be on its way"""


def buffer(query, variables=None, sending=False):
    req = urllib.request.Request(
        API,
        json.dumps({'query': query, 'variables': variables or {}}).encode(),
        method='POST',
        headers={
            'Authorization': f'Bearer {os.environ["BUFFER_API_KEY"].strip()}',
            'Content-Type': 'application/json',
            'User-Agent': 'meeku-telusa',
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        if sending and e.code >= 500:
            raise Unsure(f'Buffer answered {e.code}') from None
        why = (
            'the BUFFER_API_KEY secret is wrong or expired'
            if e.code in (401, 403)
            else e.read().decode('utf-8', 'replace')[:300]
        )
        raise SystemExit(f'::error::Buffer: HTTP {e.code}: {why}') from None
    except (TimeoutError, OSError) as e:
        if sending:
            raise Unsure(type(e).__name__) from None
        raise SystemExit(f'::error::Buffer does not answer ({type(e).__name__})') from None
    if d.get('errors'):
        raise SystemExit('::error::Buffer: ' + '; '.join(str(e.get('message')) for e in d['errors'])[:400])
    return d['data']


def channel():
    for org in buffer('{ account { organizations { id } } }')['account']['organizations']:
        q = 'query($input: ChannelsInput!) { channels(input: $input) { id name service isDisconnected } }'
        for c in buffer(q, {'input': {'organizationId': org['id']}})['channels']:
            if c['id'] == CHANNEL and str(c['service']).lower() == 'youtube':
                if c['isDisconnected']:
                    raise SystemExit(
                        '::error::YouTube is disconnected in Buffer: open Buffer and reconnect the channel'
                    )
                return c
    raise SystemExit(
        '::error::the Meeku Telusa YouTube channel is not in Buffer any more: connect it again, then update CHANNEL in ci/youtube.py'
    )


def release(run):
    """the public link of the video of this render run, and its details"""
    h = {'Authorization': f'Bearer {os.environ["GH_TOKEN"]}', 'Accept': 'application/vnd.github+json'}
    get = lambda u: json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60).read())
    for r in get(f'{GH_API}/repos/{os.environ["GITHUB_REPOSITORY"]}/releases?per_page=60'):
        if str(r['tag_name']).endswith(f'-{run}'):
            files = {a['name']: a['browser_download_url'] for a in r['assets']}
            if {'short.mp4', 'meta.json'} <= set(files):
                with urllib.request.urlopen(files['meta.json'], timeout=60) as f:
                    return files['short.mp4'], json.loads(f.read())
    raise SystemExit(f'::error::no release with a video and its details for run {run}')


def send(ch, run, at=None, draft=False):
    url, m = release(run)
    text = m['description'].encode()[:4900].decode('utf-8', 'ignore')
    data = {
        'channelId': ch['id'],
        'text': text,
        'schedulingType': 'automatic',
        'mode': 'addToQueue' if draft else 'customScheduled' if at else 'shareNow',
        'needsApproval': False,
        'assets': [{'video': {'url': url}}],
        'metadata': {
            'youtube': {
                'title': m['title'][:100],
                'categoryId': str(m.get('category_id') or 27),
                'privacy': 'public',
                'type': 'short',
                'madeForKids': False,
                'isAiGenerated': True,
                'notifySubscribers': True,
            }
        },
    }
    if at:
        data['dueAt'] = at.strftime('%Y-%m-%dT%H:%M:%S.000Z')
    if draft:
        data['saveToDraft'] = True
    r = buffer(CREATE, {'input': data}, sending=True)['createPost']
    if not r.get('post'):
        raise SystemExit(f'::error::Buffer refused the video: {r.get("message", r["__typename"])}')
    return r['post']['id'], ' '.join(m['title'].replace('|', '/').split())


def look(post):
    return buffer(
        'query($input: PostInput!) { post(input: $input) { status externalLink sentAt dueAt error { message } } }',
        {'input': {'id': post}},
    )['post']


def wait(post, poll=15, most=900):
    """the YouTube link once it is out, '' when it is still on its way"""
    for _ in range(most // max(1, poll)):
        p = look(post)
        if p['status'] == 'sent':
            return p.get('externalLink') or ''
        if p['status'] == 'error':
            raise SystemExit(
                f'::error::YouTube did not take the video: {(p.get("error") or {}).get("message", "no reason given")}'
            )
        time.sleep(poll)
    return ''


def rows(f):
    return (
        [[x.strip() for x in l.split('|')] for l in f.read_text(encoding='utf-8').splitlines() if l.count('|') >= 2]
        if f.is_file()
        else []
    )


def due(today):
    done = {r[1] for r in rows(DONE)}
    yesterday = (datetime.date.fromisoformat(today) - datetime.timedelta(days=1)).isoformat()
    out = [
        r for r in rows(REELS) if len(r) > 3 and r[3] != 'started'
    ]  # "started": nobody knows yet whether the Reel is out
    return [r[1] for r in out if r[0] in (today, yesterday) and r[1] not in done]


def settle():
    """what became of the last video given to Buffer: fill in its link, forget it when it failed. When may the next one go?"""
    last = next((r for r in reversed(rows(DONE)) if len(r) > 4 and r[4] and not r[4].startswith('yt:')), None)
    if not last:
        return None
    p = look(last[4])
    if p['status'] == 'error':
        note(last[1], '', None, last[0])
        print(f'::warning::{last[2]} had failed: {(p.get("error") or {}).get("message")}. It is sent again.')
        return None
    if p.get('externalLink') and p['externalLink'] != last[3]:
        note(last[1], last[2], p['externalLink'], last[0], last[4])
    t = p.get('sentAt') or p.get('dueAt')
    return datetime.datetime.fromisoformat(t.replace('Z', '+00:00')) + GAP if t else None


def note(run, title, link, today, post=''):
    """one line per video; written before the result is known, so a video can never go out twice"""
    keep = [
        l for l in (DONE.read_text(encoding='utf-8').splitlines() if DONE.is_file() else []) if f'| {run} |' not in l
    ]
    if link is not None:
        keep.append(f'{today} | {run} | {title} | {link} | {post}'.rstrip(' |'))
    DONE.write_text('\n'.join(keep) + '\n', encoding='utf-8')


def tell(run, title, youtube):
    """one GitHub notice per video, with both links: GitHub e-mails it. It is closed at once, nothing is left to do."""
    reel = next((r[3] for r in rows(REELS) if r[1] == run and len(r) > 3), '')
    h = {
        'Authorization': f'Bearer {os.environ["GH_TOKEN"]}',
        'Accept': 'application/vnd.github+json',
        'Content-Type': 'application/json',
    }

    def api(method, path, data):
        req = urllib.request.Request(
            f'{GH_API}/repos/{os.environ["GITHUB_REPOSITORY"]}/issues{path}',
            json.dumps(data).encode(),
            h,
            method=method,
        )
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())

    try:
        n = api(
            'POST',
            '',
            {
                'title': f'✅ Posted: {title}',
                'body': f"@{os.environ['GITHUB_REPOSITORY'].split('/')[0]} today's video is out.\n\n**{title}**\n\n📸 Instagram: {reel}\n▶️ YouTube: {youtube}",
            },
        )['number']
        api('PATCH', f'/{n}', {'state': 'closed'})
    except OSError as e:
        print(f'::warning::the notice could not be sent ({type(e).__name__})')  # the video is out all the same


def direct(what, pause=15):
    """straight to YouTube with the owner's own Google app (ci/yt_api.py): thumbnail, tags and playlists included, no daily gap.
    Fifth column of youtube_posted.txt: yt:<id>:private while the video still has to be made public, then yt:<id>."""
    import yt_api

    api = yt_api.YouTube(os.environ['YOUTUBE_SIGNIN'])
    print('YouTube channel:', api.channel())
    if what == 'check':
        return
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    box = Path('yt-out')
    box.mkdir(exist_ok=True)

    def files(run):
        url, m = release(run)
        for n in ('short.mp4', 'thumbnail.jpg'):
            urllib.request.urlretrieve(url.rsplit('/', 1)[0] + '/' + n, box / n)
        return (
            m,
            [m.get('pillar') or 'Human Body', 'Telugu Facts Shorts'],
            ' '.join(m['title'].replace('|', '/').split()),
        )

    def go(run, video, names, title, first):
        link = f'https://youtube.com/shorts/{video}'
        missing = api.finish(video, box / 'thumbnail.jpg', names if first else [], False, pause=pause)
        note(run, title, link, today, f'yt:{video}')
        print(f'## ✅ On YouTube\n**{title}**\n\n▶ {link}' + ''.join(f'\n::warning::without its {x}' for x in missing))
        tell(run, title, link + ''.join(f'\n\n⚠️ Without its {x}' for x in missing))

    if what == 'test':  # the newest video, unlisted for a moment and then private: nobody is told
        m, names, title = files(rows(REELS)[-1][1])
        video = api.upload(box / 'short.mp4', 'Test ' + m['title'][:80], m['description'], m['tags'], False)
        missing = api.finish(video, box / 'thumbnail.jpg', [], False, 'unlisted', pause)
        api.show(video, 'private')
        print(
            f'✅ Test video https://studio.youtube.com/video/{video}/edit is private now. Missing: {missing or "nothing"}'
        )
        return
    for r in rows(DONE):  # uploaded earlier but not public yet
        if len(r) > 4 and r[4].endswith(':private'):
            files(r[1])
            go(r[1], r[4].split(':')[1], [], r[2], False)
    todo = due(today)
    if not todo:
        print('Nothing new for YouTube.')
    for run in todo:
        m, names, title = files(run)
        note(run, title, 'uploading', today)
        try:
            video = api.upload(box / 'short.mp4', m['title'], m['description'], m['tags'], False, pause)
        except yt_api.Failed as e:
            if getattr(e, 'code', 500) < 500:
                note(run, '', None, today)  # surely not there: the next start tries again
            raise
        note(run, title, 'uploaded, not public yet', today, f'yt:{video}:private')
        go(run, video, names, title, True)


def main(what, poll=15):
    if os.environ.get('YOUTUBE_SIGNIN', '').strip():
        import yt_api

        try:
            return direct(what, poll)
        except yt_api.Failed as e:
            raise SystemExit(f'::error::YouTube: {e}') from None
    if not os.environ.get('BUFFER_API_KEY', '').strip():
        print('YouTube is not set up yet (no BUFFER_API_KEY secret): nothing to do.')
        if what != 'post':
            raise SystemExit('::error::add the BUFFER_API_KEY secret first')
        return
    now = datetime.datetime.now(datetime.timezone.utc)
    today = now.date().isoformat()
    free = settle() if what == 'post' else None
    todo = due(today) if what == 'post' else []
    if what == 'post' and not todo:
        print('Nothing new for YouTube.')
        return
    ch = channel()
    print(f'YouTube channel in Buffer: {ch["name"]}')
    if what == 'check':
        return
    if what == 'test':
        post, title = send(ch, rows(REELS)[-1][1], draft=True)
        print(f'✅ Buffer took the video and its details as a draft: {title} ({post})')
        return
    for run in todo:
        at = free if free and free > now else None
        note(run, 'sending', 'sent to Buffer, no answer yet', today)
        try:
            post, title = send(ch, run, at)
        except Unsure as e:
            raise SystemExit(f'::error::{e}. Look in Buffer whether the video is there; it is not sent again by itself')
        except SystemExit:
            note(run, '', None, today)
            raise  # surely not sent: the next start may try again
        note(run, title, 'booked in Buffer', today, post)
        free = (at or now) + GAP
        if at:
            when = f'{at + datetime.timedelta(hours=5, minutes=30):%a %d %b, %I:%M %p} India time'
            print(f"## ⏰ Booked for YouTube\n**{title}**\n\n{when} (Buffer's free plan: one Short in 24 hours)")
            tell(run, title, f'goes out by itself on {when}')
            continue
        try:
            link = wait(post, poll)
        except SystemExit as e:
            if 'YouTube did not take' in str(e):
                note(run, '', None, today)
            raise
        if link:
            note(run, title, link, today, post)
        print(f'## ✅ On YouTube\n**{title}**\n\n▶ {link or "on its way (Buffer is still sending it)"}')
        tell(run, title, link or 'on its way, in a few minutes')


if __name__ == '__main__':
    main(sys.argv[1])
