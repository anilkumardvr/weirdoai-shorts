"""Post the Short to YouTube right after its Reel, through Buffer's free plan (its app is allowed to post public videos).

    python ci/youtube.py post     every Reel of today that is not on YouTube yet (youtube_posted.txt)
    python ci/youtube.py test     the newest video as PRIVATE, to try the connection; it is not recorded
    python ci/youtube.py check    is the key right and the channel connected? posts nothing

Needs env BUFFER_API_KEY (Buffer → Settings → API), GH_TOKEN, GITHUB_REPOSITORY. The key is never printed.
Buffer fetches the video from its public release link. It cannot set a thumbnail or the "related video".
"""
import datetime, json, os, sys, time, urllib.error, urllib.request
from pathlib import Path

API = os.environ.get('BUFFER_API', 'https://api.buffer.com')
GH_API = os.environ.get('GH_API', 'https://api.github.com')
REELS, DONE = Path('instagram_posted.txt'), Path('youtube_posted.txt')
CREATE = '''mutation($input: CreatePostInput!) { createPost(input: $input) { __typename
  ... on PostActionSuccess { post { id status } } ... on MutationError { message } } }'''


class Unsure(Exception): """no answer after sending: the video may or may not be on its way"""


def buffer(query, variables=None, sending=False):
    req = urllib.request.Request(API, json.dumps({'query': query, 'variables': variables or {}}).encode(), method='POST',
                                 headers={'Authorization': f"Bearer {os.environ['BUFFER_API_KEY'].strip()}", 'Content-Type': 'application/json', 'User-Agent': 'meeku-telusa'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r: d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        if sending and e.code >= 500: raise Unsure(f'Buffer answered {e.code}') from None
        why = 'the BUFFER_API_KEY secret is wrong or expired' if e.code in (401, 403) else e.read().decode('utf-8', 'replace')[:300]
        raise SystemExit(f'::error::Buffer: HTTP {e.code}: {why}') from None
    except (TimeoutError, OSError) as e:
        if sending: raise Unsure(type(e).__name__) from None
        raise SystemExit(f'::error::Buffer does not answer ({type(e).__name__})') from None
    if d.get('errors'): raise SystemExit('::error::Buffer: ' + '; '.join(str(e.get('message')) for e in d['errors'])[:400])
    return d['data']


def channel():
    for org in buffer('{ account { organizations { id } } }')['account']['organizations']:
        q = 'query($input: ChannelsInput!) { channels(input: $input) { id name service isDisconnected } }'
        for c in buffer(q, {'input': {'organizationId': org['id']}})['channels']:
            if str(c['service']).lower() == 'youtube':
                if c['isDisconnected']: raise SystemExit('::error::YouTube is disconnected in Buffer: open Buffer and reconnect the channel')
                return c
    raise SystemExit('::error::no YouTube channel is connected in Buffer')


def release(run):
    """the public link of the video of this render run, and its details"""
    h = {'Authorization': f"Bearer {os.environ['GH_TOKEN']}", 'Accept': 'application/vnd.github+json'}
    get = lambda u: json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60).read())
    for r in get(f"{GH_API}/repos/{os.environ['GITHUB_REPOSITORY']}/releases?per_page=60"):
        if str(r['tag_name']).endswith(f'-{run}'):
            files = {a['name']: a['browser_download_url'] for a in r['assets']}
            if {'short.mp4', 'meta.json'} <= set(files):
                with urllib.request.urlopen(files['meta.json'], timeout=60) as f: return files['short.mp4'], json.loads(f.read())
    raise SystemExit(f'::error::no release with a video and its details for run {run}')


def send(ch, run, privacy='public'):
    url, m = release(run)
    text = m['description'].encode()[:4900].decode('utf-8', 'ignore')
    data = {'channelId': ch['id'], 'text': text, 'schedulingType': 'automatic', 'mode': 'shareNow', 'needsApproval': False,
            'assets': [{'video': {'url': url}}],
            'metadata': {'youtube': {'title': m['title'][:100], 'categoryId': str(m.get('category_id') or 27), 'privacy': privacy, 'type': 'short',
                                     'madeForKids': False, 'isAiGenerated': True, 'notifySubscribers': privacy == 'public'}}}
    r = buffer(CREATE, {'input': data}, sending=True)['createPost']
    if not r.get('post'): raise SystemExit(f"::error::Buffer refused the video: {r.get('message', r['__typename'])}")
    return r['post']['id'], ' '.join(m['title'].replace('|', '/').split())


def wait(post, poll=15, most=900):
    """the YouTube link once it is out, '' when it is still on its way"""
    q = 'query($input: PostInput!) { post(input: $input) { status externalLink error { message } } }'
    for _ in range(most // max(1, poll)):
        p = buffer(q, {'input': {'id': post}})['post']
        if p['status'] == 'sent': return p.get('externalLink') or ''
        if p['status'] == 'error': raise SystemExit(f"::error::YouTube did not take the video: {(p.get('error') or {}).get('message', 'no reason given')}")
        time.sleep(poll)
    return ''


def rows(f): return [[x.strip() for x in l.split('|')] for l in f.read_text(encoding='utf-8').splitlines() if l.count('|') >= 2] if f.is_file() else []


def due(today):
    done = {r[1] for r in rows(DONE)}
    return [r[1] for r in rows(REELS) if r[0] == today and r[1] not in done]


def note(run, title, link, today):
    """one line per video; written before the result is known, so a video can never go out twice"""
    keep = [l for l in (DONE.read_text(encoding='utf-8').splitlines() if DONE.is_file() else []) if f'| {run} |' not in l]
    if link is not None: keep.append(f'{today} | {run} | {title} | {link}')
    DONE.write_text('\n'.join(keep) + '\n', encoding='utf-8')


def main(what, poll=15):
    if not os.environ.get('BUFFER_API_KEY', '').strip():
        print('YouTube is not set up yet (no BUFFER_API_KEY secret): nothing to do.')
        if what != 'post': raise SystemExit('::error::add the BUFFER_API_KEY secret first')
        return
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    todo = due(today) if what == 'post' else []
    if what == 'post' and not todo: print('Nothing new for YouTube.'); return
    ch = channel(); print(f"YouTube channel in Buffer: {ch['name']}")
    if what == 'check': return
    if what == 'test':
        post, title = send(ch, rows(REELS)[-1][1], 'private'); link = wait(post, poll)
        print(f"✅ Private test upload of {title}: {link or 'still on its way, look in Buffer'}"); return
    for run in todo:
        note(run, 'sending', 'sent to Buffer, no answer yet', today)
        try: post, title = send(ch, run)
        except Unsure as e: raise SystemExit(f'::error::{e}. Look in Buffer whether the video is there; it is not sent again by itself')
        except SystemExit: note(run, '', None, today); raise          # surely not sent: the next start may try again
        note(run, title, f'Buffer post {post}', today)
        try: link = wait(post, poll)
        except SystemExit as e:
            if 'YouTube did not take' in str(e): note(run, '', None, today)
            raise
        if link: note(run, title, link, today)
        print(f"## ✅ On YouTube\n**{title}**\n\n▶ {link or 'on its way (Buffer is still sending it)'}")


if __name__ == '__main__': main(sys.argv[1])
