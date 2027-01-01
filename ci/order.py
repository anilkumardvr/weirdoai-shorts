"""Two videos a day, 6:32 pm and 8:23 pm in India (the owner's wish of 2026-12-31). order.txt says which prepared stories belong to which day.

python ci/order.py next DAY     prints the run id of the video in instagram_queue.txt to post now: one of the day's own, else the oldest free one,
                                else the next later one: no posting time stays empty
python ci/order.py next DAY second   the same for 8:23 pm: an episode of the AI series that is due (series_queue.txt) goes first
python ci/order.py todo DAY     prints the stories that still have to be made, for that day and the two after it, in their order
python ci/order.py write DAY    prints the first story of the next two days that is not written yet
"""

import datetime
import json
import re
import sys
from pathlib import Path

A_DAY = 2


def plan():
    """[(day, story id)], in the order of posting"""
    f = Path('order.txt')
    text = f.read_text(encoding='utf-8') if f.is_file() else ''
    return re.findall(r'^(\d{4}-\d\d-\d\d) \| (\S+)$', text, re.M)


def stories(day):
    """the stories of a day: those in order.txt, filled up with the ones that have this day in their name (day, day-m2, day-m3 ...)"""
    rows = plan()
    mine, taken = [s for d, s in rows if d == day], {s for _, s in rows}
    names = (day + (f'-m{i}' if i > 1 else '') for i in range(1, 9))
    all_ = mine + [n for n in names if n not in taken]
    need = max(0, A_DAY - sum(r[0] == day for r in episodes()))  # an episode of the AI series is one of the two
    size, away = max(need, len(mine)), held()
    while sum(x not in away for x in all_[:size]) < need and size < len(all_):
        size += 1  # a video the quality gate holds gets a replacement
    return all_[:size]


def episodes():
    """[day, render run, title, story] of the AI series, in the order of the file"""
    f = Path('series_queue.txt')
    rows = f.read_text(encoding='utf-8').splitlines() if f.is_file() else []
    return [[x.strip() for x in r.split('|')] for r in rows if re.match(r'\d{4}-\d\d-\d\d \|', r)]


def episode(day, posted):
    """the render run of the first episode whose day has come and that is not out yet"""
    return next((r[1] for r in episodes() if r[0] <= day and f'| {r[1]} |' not in posted), '')


def held():
    """stories whose video the quality gate keeps back: none of their videos waits in the queue or was posted"""
    out = {
        f: Path(f).read_text(encoding='utf-8') if Path(f).is_file() else ''
        for f in ('instagram_queue.txt', 'instagram_posted.txt')
    }
    runs = {x.strip() for text in out.values() for line in text.splitlines() for x in line.split('|')}
    tries = {}
    for r in rows_of('manual_review'):
        tries.setdefault(r['story'], []).append(r['release'].rsplit('-', 1)[-1])
    return {sid for sid, ids in tries.items() if not runs & set(ids)}


def day_of(sid):
    """the day a story is posted; a story that is not in order.txt has its day in its name"""
    return next((d for d, s in plan() if s == sid), sid[:10])


def after(day, n):
    return (datetime.date.fromisoformat(day) + datetime.timedelta(days=n)).isoformat()


def next_run(day, queue):
    rows = [[x.strip() for x in line.split('|')] for line in queue.splitlines() if line.strip()]
    mine = [r for s in stories(day) for r in rows if len(r) > 3 and r[-1] == s]
    # nothing for today: the oldest free one, else the one of the nearest later day (the owner's wish of 2026-12-28: no posting time is skipped)
    free = [r for r in rows if len(r) < 4 or day_of(r[-1]) <= day]
    later = sorted((r for r in rows if len(r) > 3 and day_of(r[-1]) > day), key=lambda r: day_of(r[-1]))
    return (mine or free or later or [['']])[0][0]


def rows_of(name):
    f = Path(f'history/{name}.jsonl')
    return [json.loads(x) for x in f.read_text(encoding='utf-8').splitlines() if x.strip()] if f.is_file() else []


def made(queue):
    """stories whose video exists and waits, is out, or was held once: a held one is made again only by hand"""
    state = {r['id'] for r in rows_of('registry') if r.get('state') not in (None, 'written')}
    return state | {line.split('|')[-1].strip() for line in queue.splitlines() if line.count('|') == 3}


def todo(day, queue):
    done = made(queue)
    return [s for d in (day, after(day, 1), after(day, 2)) for s in stories(d) if s not in done]


def unwritten(day):
    return next(
        (s for n in (0, 1, 2) for s in stories(after(day, n)) if not Path(f'meeku/stories/{s}.yaml').is_file()), ''
    )


if __name__ == '__main__':
    what, day = sys.argv[1:3]
    f = Path('instagram_queue.txt')
    queue = f.read_text(encoding='utf-8') if f.is_file() else ''
    if what == 'next':
        f = Path('instagram_posted.txt')
        first = episode(day, f.read_text(encoding='utf-8') if f.is_file() else '') if sys.argv[3:] == ['second'] else ''
        print(first or next_run(day, queue))
    else:
        print('\n'.join(todo(day, queue)) if what == 'todo' else unwritten(day))
