"""Pick today's topic and style -> GitHub step outputs `topic` and `style`.

Topic: the IN_TOPIC input if given, else the first line of topics.yml ("- topic | style") that isn't in published.txt yet.
Style: the IN_STYLE input if it isn't "auto", else the style written after "|" in topics.yml, else "auto".
Pillar: the third "|" field in topics.yml (a content pillar from config/brand.yaml), else empty = Claude picks one.
TOPIC_MODE=trending (and no IN_TOPIC): topic = "AUTO" (Claude picks a trending, kid-friendly topic, CLAUDE.md), and the
next topics.yml topic is passed as `backup` in case nothing trending is suitable.
plan.txt comes before that: on a date listed there (UTC; FOR_DATE looks at another day), its topic is used, and its Telugu question is passed as `question`.
Used topics: published.txt and used_topics.txt (every topic a successful run used).
"""

import datetime
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def entries():
    for raw in (ROOT / 'topics.yml').read_text(encoding='utf-8').splitlines():
        s = raw.strip()
        if not s.startswith('- '):
            continue
        parts = [x.strip() for x in s[2:].split('|')] + ['', '']
        yield parts[0].strip('"\''), (parts[1] or 'auto'), parts[2]


def planned(day):
    """The plan.txt line for this date as (topic, Telugu question, pillar), or None."""
    p = ROOT / 'plan.txt'
    for ln in p.read_text(encoding='utf-8').splitlines() if p.exists() else []:
        parts = [x.strip() for x in ln.split('|')] + ['', '']
        if parts[0] == day and parts[1]:
            return parts[1], parts[2], parts[3]
    return None


def done():
    out = set()
    for name in ('published.txt', 'used_topics.txt'):
        p = ROOT / name
        if not p.exists():
            continue
        for ln in p.read_text(encoding='utf-8').splitlines():
            parts = [x.strip() for x in ln.split('|')]
            if len(parts) >= 2 and not ln.startswith('#'):
                out.add(parts[1].lower())
    return out


def main():
    topic = os.environ.get('IN_TOPIC', '').strip()
    style = os.environ.get('IN_STYLE', '').strip() or 'auto'
    pillar, backup, question = '', '', ''
    trending = os.environ.get('TOPIC_MODE', '') == 'trending'
    day = os.environ.get('FOR_DATE', '').strip() or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    plan = None if topic else planned(day)
    if plan and plan[0].lower() not in done():
        topic, question, pillar = plan
    if not topic:
        used = done()
        nxt = next(((t, s, p) for t, s, p in entries() if t.lower() not in used), None)
        if not nxt:
            raise SystemExit('topics.yml has no unused topics left: add more lines like "- What if ... | auto"')
        topic, listed, pillar = nxt
        if style == 'auto':
            style = listed
        if trending:
            backup, topic, pillar = topic, 'AUTO', ''
    topic = ' '.join(topic.split())[:200]
    print(
        f'topic: {topic}\nstyle: {style}\npillar: {pillar or "(Claude picks)"}'
        + (f'\nbackup: {backup}' if backup else '')
        + (f'\nquestion: {question}' if question else '')
    )
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with open(out, 'a', encoding='utf-8') as f:
            f.write(f'topic={topic}\nstyle={style}\npillar={pillar}\nbackup={backup}\nquestion={question}\n')


if __name__ == '__main__':
    main()
