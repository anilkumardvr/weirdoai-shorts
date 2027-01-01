"""The AI series. Its episodes wait on the branch series-video, one folder each (ai-series-01, ai-series-02 ...), until the quality gate has seen them.

python ci/series.py next REF         story=<the first episode that was not reviewed yet> and day=<its day>, or nothing
python ci/series.py seen STORY FILE  this file was reviewed: it is not reviewed again. A corrected video is another file, so it gets a new review
A file day.txt in the folder (YYYY-MM-DD) asks for a day; otherwise the episode gets the first free one from tomorrow on, one episode a day."""

import datetime
import hashlib
import re
import subprocess as sp
import sys
from pathlib import Path

import order

INDIA = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
SEEN = Path('series_reviewed.txt')


def blob(data):
    """the name Git gives a file with this content"""
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def choose(videos, seen, booked):
    """videos: {story: blob}. The first one that is neither reviewed nor booked"""
    return next((s for s in sorted(videos) if s not in booked and f'{s} | {videos[s]}' not in seen), None)


def free(today, days, wish=''):
    """the day of an episode"""
    d = max(wish, order.after(today, 1))
    while d in days:
        d = order.after(d, 1)
    return d


def git(*a):
    return sp.run(['git', *a], capture_output=True, text=True, check=True).stdout


def main(what, *a):
    if what == 'seen':
        with open(SEEN, 'a', encoding='utf-8') as f:
            f.write(f'{a[0]} | {blob(Path(a[1]).read_bytes())}\n')
        return
    found = re.findall(
        r'^\d+ blob (\w+)\t([a-z]+-series-\d\d)/(short\.mp4|day\.txt)$', git('ls-tree', '-r', a[0]), re.M
    )
    rows = order.episodes()
    story = choose(
        {s: b for b, s, n in found if n == 'short.mp4'},
        SEEN.read_text(encoding='utf-8').splitlines() if SEEN.is_file() else [],
        {r[3] for r in rows},
    )
    if not story:
        return
    wish = git('show', f'{a[0]}:{story}/day.txt').strip() if (story, 'day.txt') in [(s, n) for _, s, n in found] else ''
    wish = wish if re.fullmatch(r'\d{4}-\d\d-\d\d', wish) else ''
    print(f'story={story}\nday={free(datetime.datetime.now(INDIA).date().isoformat(), {r[0] for r in rows}, wish)}')


if __name__ == '__main__':
    main(*sys.argv[1:])
