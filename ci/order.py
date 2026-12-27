"""One video a day (the owner's wish of 2026-12-27). order.txt says which prepared story belongs to which day in India.

python ci/order.py story DAY    prints the story id of that day
python ci/order.py next DAY     prints the run id of the video in instagram_queue.txt to post on that day: the day's own one, else the oldest
"""

import re
import sys
from pathlib import Path


def plan():
    """{day: story id}"""
    f = Path('order.txt')
    text = f.read_text(encoding='utf-8') if f.is_file() else ''
    return dict(re.findall(r'^(\d{4}-\d\d-\d\d) \| (\S+)$', text, re.M))


def story(day):
    return plan().get(day, day)


def day_of(sid):
    """the day a story is posted; a story that is not in order.txt has its day in its name"""
    return next((d for d, s in plan().items() if s == sid), sid[:10])


def next_run(day, queue):
    rows = [[x.strip() for x in line.split('|')] for line in queue.splitlines() if line.strip()]
    mine = [r for r in rows if len(r) > 3 and r[-1] == story(day)]
    # nothing for today: the oldest one, but never a video that is kept for a later day
    free = [r for r in rows if len(r) < 4 or day_of(r[-1]) <= day]
    return (mine or free or [['']])[0][0]


if __name__ == '__main__':
    what, day = sys.argv[1:3]
    print(story(day) if what == 'story' else next_run(day, Path('instagram_queue.txt').read_text(encoding='utf-8')))
