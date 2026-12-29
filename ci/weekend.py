"""The widescreen weekend stories: two a weekend, by themselves (.github/workflows/weekend.yml, rules in WEEKEND.md).

    python ci/weekend.py step      what comes next? prints id=, step=write|make|none, topic=, note=
    python ci/weekend.py again ID  a corrected video takes the place of the booked one: same time, the old one stays private
    python ci/weekend.py post ID   uploads out/short.mp4; YouTube itself publishes it on Saturday or Sunday at 5:00 pm India
    python ci/weekend.py retime    a booked video gets today's rule for the hour, when TIMES was changed after it was booked
    python ci/weekend.py live      tells the owner about a video that YouTube has published since (waits up to 50 minutes for it)
    python ci/weekend.py keep ID   keeps the Reel (reel/short.mp4, reel/cover.jpg) in the release reel-<ID> until its video is live
    python ci/weekend.py reel      posts the Reel of a video that is live. weekend_reels.txt: id | started, or the Instagram link

Stories are called <the day>-w. weekend_posted.txt: id | title | YouTube id | state | time (UTC). State: uploading, private (the
last step failed: tried again), booked (YouTube publishes it at that time), live, held (the owner took it down or changed it).
"""

import datetime as dt
import hashlib
import json
import os
import re
import subprocess as sp
import sys
import time
from pathlib import Path

DONE, STORIES, PLAN, USED = (
    Path('weekend_posted.txt'),
    Path('meeku/stories'),
    Path('weekend_plan.txt'),
    Path('used_topics.txt'),
)
INDIA = dt.timezone(dt.timedelta(hours=5, minutes=30))
OWNER = 'anilkumardvr'
TIMES = {
    5: 17,
    6: 17,
}  # India: one long story on each evening, ready before most people watch, 8 to 11 pm (the owner's wish of 2026-12-27)


def now():
    return dt.datetime.now(dt.timezone.utc)


def gh(*a):
    return sp.run(['gh', *a], check=True, capture_output=True, text=True).stdout


def rows():
    return (
        [[x.strip() for x in l.split('|')] for l in DONE.read_text(encoding='utf-8').splitlines() if l.count('|') == 4]
        if DONE.is_file()
        else []
    )


def utc(t):
    return t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def when(s):
    return dt.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)


def save(story, title, video, state, at):
    keep = [r for r in rows() if r[0] != story] + [[story, title.replace('|', '/'), video, state, at]]
    DONE.write_text(''.join(' | '.join(r) + '\n' for r in keep), encoding='utf-8')


def slot(t=None):
    """the next free Saturday or Sunday, 5 pm"""
    t = (t or now()).astimezone(INDIA)
    day = t.date()
    taken = {r[4] for r in rows()}
    while True:
        if day.weekday() in TIMES:
            at = dt.datetime.combine(day, dt.time(TIMES[day.weekday()]), INDIA)
            if at - t > dt.timedelta(minutes=30) and utc(at) not in taken:
                return at
        day += dt.timedelta(days=1)


def next_topic():
    """the first planned topic that no story has used yet -> (topic, note), else ('AUTO', '')"""
    have = ' \n'.join(
        [f.read_text(encoding='utf-8').split('\nshots:')[0] for f in STORIES.glob('*-w.yaml')]
        + [USED.read_text(encoding='utf-8') if USED.is_file() else '']
    ).lower()
    for l in PLAN.read_text(encoding='utf-8').splitlines() if PLAN.is_file() else []:
        if l.strip() and not l.startswith('#'):
            topic, _, note = (x.strip() for x in l.partition('|'))
            if topic.lower() not in have:
                return topic, note
    return 'AUTO', ''


def refused(story):
    """held by the quality gate, not approved since, and the story file not corrected since: it is not made and paid for again and again"""
    get = lambda n: (
        [json.loads(x) for x in Path(f'history/{n}.jsonl').read_text(encoding='utf-8').splitlines() if x]
        if Path(f'history/{n}.jsonl').is_file()
        else []
    )
    held = max((x for x in get('manual_review') if x['story'] == story), key=lambda x: x['at'], default=None)
    if not held or any(x['story'] == story and x['at'] > held['at'] for x in get('approvals')):
        return False
    f = STORIES / f'{story}.yaml'
    return f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == held.get('file')


def step():
    """a finished story is never passed over: written ones are made first, and only then the next is written"""
    done = {r[0]: r for r in rows()}
    for r in done.values():
        if r[3] == 'private':
            return r[0], 'make'
    # one that the quality gate holds waits for the owner; the next one is not kept waiting by it
    waiting = sorted(f.stem for f in STORIES.glob('*-w.yaml') if f.stem not in done and not refused(f.stem))
    if waiting:
        try:
            gh('release', 'view', f'art-{waiting[0]}', '--repo', os.environ['GITHUB_REPOSITORY'], '--json', 'tagName')
        except sp.CalledProcessError:
            return waiting[0], 'none'  # the studio draws it at its next look
        return waiting[0], 'make'
    at = slot(now() + dt.timedelta(hours=24))
    story = at.date().isoformat() + '-w'  # a new one is never rushed: at least a day
    if story in done or (STORIES / f'{story}.yaml').is_file() or at - now() > dt.timedelta(days=9):
        return story, 'none'  # this weekend has its stories
    return story, 'write'


def tell(title, text, close=False):
    n = (
        gh('issue', 'create', '--repo', os.environ['GITHUB_REPOSITORY'], '--title', title, '--body', f'@{OWNER} {text}')
        .strip()
        .rsplit('/', 1)[-1]
    )
    if close:
        gh('issue', 'close', n, '--repo', os.environ['GITHUB_REPOSITORY'])


def youtube():
    import yt_api

    api = yt_api.YouTube(os.environ['YOUTUBE_SIGNIN'])
    api.channel()
    return api


def post(story, pause=15):
    M = json.loads(Path('out/meta.json').read_text(encoding='utf-8'))
    old = {r[0]: r for r in rows()}.get(story)
    if M['story'] != story or not M.get('wide'):
        raise SystemExit('::error::out/ holds another video')
    if old and old[3] != 'private':
        raise SystemExit(f'::error::{story} is already on YouTube ({old[3]}): see weekend_posted.txt')
    api, title = youtube(), M['title']
    video = old[2] if old else ''
    if not video:
        save(story, title, '', 'uploading', '')  # first: it must never go up twice
        try:
            video = api.upload('out/short.mp4', title, M['description'], M['tags'], False, pause)
        except Exception as e:
            if getattr(e, 'code', 500) < 500:
                DONE.write_text(''.join(' | '.join(r) + '\n' for r in rows() if r[0] != story), encoding='utf-8')
            raise
        save(story, title, video, 'private', '')
        with USED.open('a', encoding='utf-8') as f:
            f.write(f'{now().astimezone(INDIA).date()} | {M["topic"].replace("|", "/")} | {title.replace("|", "/")}\n')
    at = slot()
    missing = api.finish(video, 'out/thumbnail.jpg', M['playlists'] if not old else [], False, pause=pause, at=utc(at))
    save(story, title, video, 'booked', utc(at))
    day = at.strftime('%A')
    toronto = at.astimezone(dt.timezone.utc).strftime('%H:%M')
    text = (
        f'the weekend story is on YouTube and goes public by itself on **{day} at {at:%I:%M %p} India time** ({toronto} UTC).\n\n**{title}**\n\n'
        f'▶️ Watch it before anyone else: https://studio.youtube.com/video/{video}/edit\n\nNothing to do. To stop it, set it to Private there.'
        + ''.join(f'\n\n⚠️ Without its {x}' for x in missing)
    )
    print(text)
    tell(f'🎬 Ready for {day}: {title}', text)


def reel_text(M, B):
    te = [l for l in M['intro'].splitlines() if re.search('[\u0c00-\u0c7f]', l)]
    return (
        f'{M["title"].split("|")[0].strip()} 👻\n\n'
        + '\n'.join(te)
        + f'\n\n▶️ పూర్తి కథ మన YouTube ఛానల్‌లో ఉంది: {B["handle"]}\n🔗 లింక్ బయోలో ఉంది. Subscribe చేసుకోండి!\n\n'
        + ' '.join(B['weekend']['reel_hashtags'])
    )


def keep(story):
    import brand

    M = json.loads(Path('reel/meta.json').read_text(encoding='utf-8'))
    Path('reel/caption.txt').write_text(reel_text(M, brand.load()), encoding='utf-8')
    if M['story'] != story:
        raise SystemExit('::error::reel/ holds another story')
    repo = os.environ['GITHUB_REPOSITORY']
    files = [f'reel/{n}' for n in ('short.mp4', 'cover.jpg', 'caption.txt')]
    try:
        gh('release', 'view', f'reel-{story}', '--repo', repo, '--json', 'tagName')
        gh('release', 'upload', f'reel-{story}', *files, '--clobber', '--repo', repo)
    except sp.CalledProcessError:
        gh(
            'release',
            'create',
            f'reel-{story}',
            *files,
            '--repo',
            repo,
            '--prerelease',
            '--title',
            f'📱 {M["title"]}',
            '--notes',
            'The first half for Instagram. It is posted by itself when the full video is live on YouTube.',
        )
    print('Reel kept')


def reel():
    """after the full video, never before it, and never twice"""
    import brand
    import instagram

    f = Path('weekend_reels.txt')
    had = {l.split('|')[0].strip() for l in f.read_text(encoding='utf-8').splitlines()} if f.is_file() else set()
    for story, title, video, state, at in rows():
        if state != 'live' or story in had or now() - when(at) > dt.timedelta(days=3):
            continue
        repo = os.environ['GITHUB_REPOSITORY']
        try:
            gh(
                'release',
                'download',
                f'reel-{story}',
                '--repo',
                repo,
                '--dir',
                'reel-post',
                '--clobber',
                '-p',
                'caption.txt',
            )
        except sp.CalledProcessError:
            print('No Reel for', story)
            continue
        base, B = f'https://github.com/{repo}/releases/download/reel-{story}', brand.load()
        old = f.read_text(encoding='utf-8') if f.is_file() else ''
        f.write_text(old + f'{story} | started\n', encoding='utf-8')
        _, link, _ = instagram.publish(
            os.environ['IG_ACCESS_TOKEN'].strip(),
            f'{base}/short.mp4',
            Path('reel-post/caption.txt').read_text(encoding='utf-8'),
            bool(B['instagram'].get('ai_label', True)),
            max_wait=1500,
            uid=str(B['instagram']['user_id']),
            cover=f'{base}/cover.jpg',
        )
        f.write_text(old + f'{story} | {link}\n', encoding='utf-8')
        tell(
            f'✅ Posted: first half of {title}',
            f'the first half is on Instagram: {link}\n\nThe full story: https://youtu.be/{video}',
            close=True,
        )
        print('Reel:', link)


def again(story, pause=15):
    """the old video keeps its booking until the new one has it, so a failure changes nothing"""
    M = json.loads(Path('out/meta.json').read_text(encoding='utf-8'))
    old = {r[0]: r for r in rows()}.get(story)
    if M['story'] != story or not M.get('wide'):
        raise SystemExit('::error::out/ holds another video')
    if not old or old[3] != 'booked' or when(old[4]) - now() < dt.timedelta(minutes=30):
        raise SystemExit('::error::only a video that is still booked can be replaced')
    api, title = youtube(), M['title']
    video = api.upload('out/short.mp4', title, M['description'], M['tags'], False, pause)
    missing = api.finish(video, 'out/thumbnail.jpg', M['playlists'], False, pause=pause, at=old[4])
    save(story, title, video, 'booked', old[4])
    api.show(old[2], 'private')  # without a time: YouTube drops the old booking
    s = api.call('GET', 'videos', part='status', id=old[2])['items'][0]['status']
    if s['privacyStatus'] != 'private' or s.get('publishAt'):
        raise SystemExit(f'::error::the old video {old[2]} is still booked: set it to Private in YouTube Studio')
    text = (
        f'the corrected weekend story is on YouTube and goes public at the same time as planned.\n\n▶️ https://studio.youtube.com/video/{video}/edit\n\nThe old version ({old[2]}) is private and stays private.'
        + ''.join(f'\n\n⚠️ Without its {x}' for x in missing)
    )
    print(text)
    tell(f'🎬 Corrected: {title}', text)


def retime():
    for story, title, video, state, at in rows():
        new = when(at).astimezone(INDIA) if state == 'booked' else None
        if new:
            new = new.replace(hour=TIMES.get(new.weekday(), new.hour), minute=0)
        if not new or utc(new) == at or min(new, when(at)) - now() < dt.timedelta(minutes=20):
            continue
        api = youtube()
        if api.state(video) != 'private':
            continue
        api.show(video, at=utc(new))
        save(story, title, video, 'booked', utc(new))
        print(f'{story}: {at} -> {utc(new)}')


def live():
    soon = [
        when(r[4])
        for r in rows()
        if r[3] == 'booked' and dt.timedelta(0) <= when(r[4]) - now() < dt.timedelta(minutes=50)
    ]
    if soon:
        print('Waiting for', soon[0], flush=True)
        time.sleep((soon[0] - now()).total_seconds() + 90)
    due = [r for r in rows() if r[3] == 'booked' and when(r[4]) < now()]
    if not due:
        print('Nothing new is live')
        return
    api = youtube()
    for story, title, video, _, at in due:
        if api.state(video) == 'public':
            save(story, title, video, 'live', at)
            tell(f'✅ Posted: {title}', f'the weekend story is live on YouTube: https://youtu.be/{video}', close=True)
            print('Live:', video)
        elif now() - when(at) > dt.timedelta(hours=3):
            save(story, title, video, 'held', at)
            print('Not public: left as it is')


def quiet():
    """a day in India on which nothing new is made (quiet_days.txt); booked videos and their Reels go on"""
    f, day = Path('quiet_days.txt'), str((dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).date())
    return f.is_file() and any(
        x.startswith(day) and 'no making' in x for x in f.read_text(encoding='utf-8').splitlines()
    )


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'step':
        story, todo = ('', 'none') if quiet() else step()
        topic, note = next_topic() if todo == 'write' else ('', '')
        print(f'id={story}\nstep={todo}\ntopic={topic}\nnote={note}')
    elif what == 'post':
        post(sys.argv[2])
    elif what == 'again':
        again(sys.argv[2])
    elif what == 'retime':
        retime()
    elif what == 'live':
        live()
    elif what == 'keep':
        keep(sys.argv[2])
    elif what == 'reel':
        reel()
    else:
        sys.exit('Unknown command')
