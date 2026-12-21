"""Pick today's topic and style -> GitHub step outputs `topic` and `style`.

Topic: the IN_TOPIC input if given, else the first line of topics.yml ("- topic | style") that isn't in published.txt yet.
Style: the IN_STYLE input if it isn't "auto", else the style written after "|" in topics.yml, else "auto".
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def entries():
    for raw in (ROOT / 'topics.yml').read_text(encoding='utf-8').splitlines():
        s = raw.strip()
        if not s.startswith('- '): continue
        topic, _, style = s[2:].partition('|')
        yield topic.strip().strip('"\''), (style.strip() or 'auto')


def done():
    p = ROOT / 'published.txt'
    if not p.exists(): return set()
    out = set()
    for ln in p.read_text(encoding='utf-8').splitlines():
        parts = [x.strip() for x in ln.split('|')]
        if len(parts) >= 2 and not ln.startswith('#'): out.add(parts[1].lower())
    return out


def main():
    topic = os.environ.get('IN_TOPIC', '').strip()
    style = os.environ.get('IN_STYLE', '').strip() or 'auto'
    if not topic:
        used = done()
        nxt = next(((t, s) for t, s in entries() if t.lower() not in used), None)
        if not nxt: raise SystemExit('topics.yml has no unused topics left: add more lines like "- What if ... | auto"')
        topic, listed = nxt
        if style == 'auto': style = listed
    topic = ' '.join(topic.split())[:200]
    print(f'topic: {topic}\nstyle: {style}')
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with open(out, 'a', encoding='utf-8') as f: f.write(f'topic={topic}\nstyle={style}\n')


if __name__ == '__main__':
    main()
