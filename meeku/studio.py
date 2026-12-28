"""The pictures of a video travel in a release called art-<id>. The private repository meeku-telusa-studio draws them
(only it has the ChatGPT sign-in) and puts them here; the video run picks them up.

In the private studio:
  python meeku/studio.py next         print "id=<story>" for the next written story without pictures, else "id=" (next soon: only for the next days)
  python meeku/studio.py deliver ID   put the pictures and the Flow prompt in the release art-<ID>, tell the owner, start the video if it is due
In this repository:
  python meeku/studio.py fetch ID     get the pictures, and the owner's Google Flow clip if he added a good one (exit 3 = no pictures yet)
  python meeku/studio.py problem TEXT tell the owner that something failed
"""

import datetime
import json
import os
import re
import subprocess as sp
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'ci'))
import order

A, ART, OWNER = Path('meeku'), Path('mt-art'), 'anilkumardvr'
NAMES = [f'{i:02}' for i in range(2, 10)] + ['cover']  # an everyday story of ten shots


def gh(*a):
    return sp.run(['gh', *a], check=True, capture_output=True, text=True).stdout


def repo():
    return os.environ.get('MEEKU_REPO') or os.environ['GITHUB_REPOSITORY']


def tag(story):
    return f'art-{story}'


def tell(title, text):
    gh('issue', 'create', '--repo', repo(), '--title', title, '--body', f'@{OWNER} {text}')  # GitHub e-mails it


INDIA = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def today():
    return datetime.datetime.now(INDIA).date().isoformat()  # the video of a day is made just after midnight in India


def plan(story):
    s = yaml.safe_load((A / 'stories' / f'{story}.yaml').read_text(encoding='utf-8'))
    n = s['flow']['shot']
    return n, s['title'], s['english'][n - 1], s['flow']['motion'].rstrip('. ')


def names_of(story):
    """the pictures this story needs: every shot but the fixed first and last, and the thumbnail"""
    s = yaml.safe_load((A / 'stories' / f'{story}.yaml').read_text(encoding='utf-8'))
    if s.get('wide'):
        names = [f'{i:02}' for i, x in enumerate(s['shots'], 1) if x[1] != 'same'] + ['cover']
        return names + (['tall'] if s.get('cover_tall') else [])
    as_ = s.get('drawn_as') or {}  # lines that use another line's drawing need none of their own
    return sorted({f'{as_.get(i, i):02}' for i in range(2, len(s['shots']))}) + ['cover']


def release(story):
    try:
        return json.loads(gh('release', 'view', tag(story), '--repo', repo(), '--json', 'assets'))
    except sp.CalledProcessError:
        return None


def next_story(days=None):
    """the story that is posted next and has no pictures yet; finished days are never drawn again"""
    first = (datetime.date.fromisoformat(today()) - datetime.timedelta(days=1)).isoformat()
    ids = [f.stem for f in (A / 'stories').glob('*.yaml') if re.match(r'\d{4}-\d\d-\d\d(-m\d+)?$', f.stem)]
    day = order.day_of
    due = sorted((i for i in ids if day(i) >= (today() if len(i) == 10 else first)), key=lambda i: (day(i), i))
    if days is not None:  # the days that are near; the ChatGPT plan is shared with the other channel
        return next((i for i in due if day(i) <= order.after(today(), days) and not release(i)), '')
    # weekend stories (2026-12-26-w) have many pictures: drawn after the daily ones
    had = Path('weekend_posted.txt').read_text(encoding='utf-8') if Path('weekend_posted.txt').is_file() else ''
    due += sorted(f.stem for f in (A / 'stories').glob('*-w.yaml') if f.stem not in had)
    return next((i for i in due if not release(i)), '')


def deliver_weekend(story):
    files, title = [], yaml.safe_load((A / 'stories' / f'{story}.yaml').read_text(encoding='utf-8'))['title']
    for name in names_of(story):
        out = ART / story / f'{name}.jpg'
        files.append(str(out))
        sp.run(
            [
                'ffmpeg',
                '-v',
                'error',
                '-y',
                '-i',
                str(ART / story / f'{name}.png'),
                '-vf',
                'scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080',
                '-frames:v',
                '1',
                '-q:v',
                '2',
                str(out),
            ],
            check=True,
        )
    gh(
        'release',
        'create',
        tag(story),
        *files,
        '--repo',
        repo(),
        '--prerelease',
        '--title',
        f'🎨 {title}',
        '--notes',
        f'The pictures of the weekend story **{title}**. The video is made and scheduled on YouTube by itself.',
    )
    gh('workflow', 'run', 'weekend.yml', '--repo', repo())
    print(f'Delivered {len(files)} pictures')


def deliver(story):
    if story.endswith('-w'):
        return deliver_weekend(story)
    n, title, line, motion = plan(story)
    page = f'https://github.com/{repo()}/releases'
    files = []
    for name in names_of(story):
        out = ART / story / f'{name}.jpg'
        sp.run(
            [
                'ffmpeg',
                '-v',
                'error',
                '-y',
                '-i',
                str(ART / story / f'{name}.png'),
                '-vf',
                'scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920',
                '-frames:v',
                '1',
                '-q:v',
                '2',
                str(out),
            ],
            check=True,
        )
        files.append(str(out))
    prompt = (
        f'{motion}. Slow smooth camera push-in, one continuous shot with no cuts and no new objects. Keep the exact same 2D '
        'hand-painted animated film style, faces and clothes. No text, no speech.'
    )
    text = (
        f'The pictures of **{title}**. The video uses them by itself.\n\n### Optional: animate shot {n} in Google Flow ("{line}")\n\n'
        f'1. Download **{n:02}.jpg** below.\n'
        f'2. In https://flow.google.com choose Video, Frames, 9:16, 720p, 6 seconds, x1. Put the picture in **Start**.\n'
        f'3. Paste this prompt and make the clip:\n\n```\n{prompt}\n```\n\n'
        f'4. Download the clip, [open this page for editing]({page}/edit/{tag(story)}), drop the file into the box for files '
        f'and press **Update release**. Any file name is fine.\n\nDo it before about **1 pm Toronto time** on the day before {order.day_of(story)}.'
    )
    gh(
        'release',
        'create',
        tag(story),
        *files,
        '--repo',
        repo(),
        '--prerelease',
        '--title',
        f'🎨 {title}',
        '--notes',
        text,
    )
    if order.day_of(story) > order.after(today(), 1):  # a video of today or tomorrow is made at once
        tell(
            f'🎨 Ready for {order.day_of(story)}: {title}',
            f'the pictures of the next video are ready: {page}/tag/{tag(story)}\n\nYou can animate shot {n} there in Google Flow. Busy? Do nothing: the video is made with the pictures.',
        )
    else:  # already due: make the video now
        gh(
            'workflow',
            'run',
            'daily-short.yml',
            '--repo',
            repo(),
            '-f',
            'source=timer' if len(story) == 10 else f'id={story}',
        )
    print(f'Delivered {len(files)} pictures')


def usable(f):
    """a vertical video of 2 to 30 seconds"""
    r = sp.run(
        [
            'ffprobe',
            '-v',
            'error',
            '-select_streams',
            'v:0',
            '-show_entries',
            'stream=width,height:format=duration',
            '-of',
            'json',
            str(f),
        ],
        capture_output=True,
        text=True,
    )
    try:
        d = json.loads(r.stdout)
        s = d['streams'][0]
        return s['height'] > s['width'] >= 360 and 2 <= float(d['format']['duration']) <= 30
    except (ValueError, KeyError, IndexError):
        return False


def clip(story, names):
    n = plan(story)[0]
    out = A / 'clips' / story / f'{n:02}.mp4'
    box = Path('flow-in')
    for name in reversed(
        [x for x in names if x.lower().endswith(('.mp4', '.mov', '.webm'))]
    ):  # the newest upload first
        gh('release', 'download', tag(story), '--repo', repo(), '--dir', str(box), '--clobber', '-p', name)
        if not usable(box / name):
            print('::warning::The added clip is not a vertical video of 2 to 30 seconds')
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        if (
            sp.run(
                [
                    'ffmpeg',
                    '-v',
                    'error',
                    '-y',
                    '-i',
                    str(box / name),
                    '-an',
                    '-c:v',
                    'libx264',
                    '-crf',
                    '16',
                    '-preset',
                    'veryfast',
                    '-pix_fmt',
                    'yuv420p',
                    str(out),
                ]
            ).returncode
            == 0
        ):
            print(f'Flow clip used for shot {n}')
            return True
        out.unlink(missing_ok=True)
    print('No Flow clip: the picture is used')
    return False


def fetch(story):
    names = [a['name'] for a in (release(story) or {}).get('assets', [])]
    need = names_of(story)
    if any(f'{n}.jpg' not in names for n in need):
        return False
    (ART / story).mkdir(parents=True, exist_ok=True)
    gh('release', 'download', tag(story), '--repo', repo(), '--dir', str(ART / story), '--clobber', '-p', '*.jpg')
    for n in need:
        sp.run(
            ['ffmpeg', '-v', 'error', '-y', '-i', str(ART / story / f'{n}.jpg'), str(ART / story / f'{n}.png')],
            check=True,
        )
    if story.endswith('-w'):
        return True
    try:
        clip(story, names)
    except Exception as e:
        print(f'::warning::Flow clip skipped ({type(e).__name__}): using the picture')
    return True


if __name__ == '__main__':
    what, arg = sys.argv[1], (sys.argv + [''])[2]
    if what == 'next':
        print('id=' + next_story(2 if arg == 'soon' else None))
    elif what == 'deliver':
        deliver(arg)
    elif what == 'fetch':
        if not fetch(arg):
            print('No pictures for this video yet')
            sys.exit(3)
    elif what == 'problem':
        tell(
            '⚠️ ' + arg,
            f'{arg}. Details: https://github.com/{os.environ["GITHUB_REPOSITORY"]}/actions/runs/{os.environ.get("GITHUB_RUN_ID", "")}',
        )
    else:
        sys.exit('Unknown command')
