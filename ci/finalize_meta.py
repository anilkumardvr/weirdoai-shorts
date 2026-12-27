"""Build the upload metadata from Claude's out/meta.json and config/brand.yaml.

Claude writes out/meta.json with: topic, style, title, intro, pillar, topic_tags, sources, script.
This adds the branded description, tags, playlists, category and the disclosure reminder, rewrites out/meta.json,
and writes out/metadata.txt (title, description, tags, playlists: copy-paste ready, without the script).
Usage: python ci/finalize_meta.py [out_dir]
"""

import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand  # noqa: E402

TELUGU = re.compile(r'[\u0C00-\u0C7F]')


def tag_chars(tags):
    """YouTube's count: each tag's length, +2 for tags with spaces (quoted), +1 per comma"""
    return sum(len(t) + (2 if ' ' in t else 0) for t in tags) + max(0, len(tags) - 1)


def topic_hashtags(M, n=3):
    """ "curd at night" -> #CurdAtNight: the first three topic tags, so viewers of that topic find the video"""
    out = []
    for t in M.get('topic_tags') or []:
        h = '#' + ''.join(w[:1].upper() + w[1:] for w in re.findall(r'\w+', str(t)))
        if 3 < len(h) <= 30 and h not in out:
            out.append(h)
    return out[:n]


def build(M, B):
    md = B['metadata']
    pillars = B['pillars']
    pillar = M.get('pillar') if M.get('pillar') in pillars else None
    warnings = [] if pillar else [f'pillar "{M.get("pillar")}" is not one of {list(pillars)}; using "Amazing Facts"']
    pillar = pillar or 'Amazing Facts'

    title = ' '.join(str(M['title']).split())
    if len(title) > md['title_max']:
        raise SystemExit(f'::error::title is {len(title)} characters (max {md["title_max"]})')
    if not TELUGU.search(title.split('|')[0]):
        warnings.append('title does not start with Telugu')

    sources = [str(s).strip() for s in M.get('sources') or [] if str(s).strip()]
    if not sources:
        raise SystemExit('::error::meta.json has no "sources": every fact must be checked and listed')
    visuals = md['visuals_footage'] if M.get('style') == 'real-footage' else md['visuals_ai']
    intro = str(M.get('intro') or '').strip()
    if not intro:
        raise SystemExit('::error::meta.json has no "intro" (the video-specific introduction)')
    week = B['weekend'] if M.get('wide') else {}
    desc = (
        md['description']
        .format(
            intro=intro,
            sources='\n'.join(f'• {s}' for s in sources),
            visuals=visuals,
            hashtags=' '.join(topic_hashtags(M) + (week.get('hashtags') or md['hashtags'])),
        )
        .strip()
    )
    if len(desc) > 5000:
        raise SystemExit(f'::error::description is {len(desc)} characters (YouTube allows 5000)')

    tags, seen = [], set()
    for t in md['tags_base'] + week.get('tags', []) + pillars[pillar].get('tags', []) + list(M.get('topic_tags') or []):
        t = ' '.join(str(t).replace(',', ' ').replace('<', '').replace('>', '').split())
        if t and t.lower() not in seen and tag_chars(tags + [t]) <= md['tags_max_chars']:
            tags.append(t)
            seen.add(t.lower())

    M.update(
        title=title,
        description=desc,
        tags=tags,
        pillar=pillar,
        playlists=week.get('playlists') or [pillar, B['always_playlist']],
        category_id=B['category_id'],
        sources=sources,
        reminder=md['reminder'],
        channel=B['handle'],
    )
    if B.get('instagram') and not M.get('wide'):
        M['instagram_caption'] = ig_caption(M, B)
    return M, warnings


def ig_hashtags(ig, day=None):
    """our own hashtags + the trending pair of the day; Instagram allows five per post"""
    pairs = ig.get('trending') or [[]]
    return (ig['hashtags'] + pairs[(day or datetime.date.today()).toordinal() % len(pairs)])[:5]


def ig_caption(M, B):
    """Instagram caption (max 2200 characters, 5 hashtags): links aren't clickable there, so sources are names only"""
    ig = B['instagram']
    names = []
    for s in M['sources']:
        n = s.split(':')[0].split(' - ')[0].strip()
        if n and n not in names:
            names.append(n)
    cap = (
        ig['caption']
        .format(
            title=M['title'],
            intro=str(M.get('intro') or '').strip(),
            follow=ig.get('handle') or B['name'],
            source_names=', '.join(names),
            hashtags=' '.join(ig_hashtags(ig)),
        )
        .strip()
    )
    if len(cap) > 2200:
        raise SystemExit(f'::error::Instagram caption is {len(cap)} characters (max 2200)')
    return cap


def text(M):
    return (
        f'TITLE\n{M["title"]}\n\nDESCRIPTION\n{M["description"]}\n\nTAGS\n{", ".join(M["tags"])}\n\n'
        f'PLAYLISTS\n{", ".join(M["playlists"])}\n\nCATEGORY\n{M["category_id"]} (Education)\n\n'
        f'REMINDER\n{M["reminder"]}\n'
        + (f'\nINSTAGRAM CAPTION\n{M["instagram_caption"]}\n' if M.get('instagram_caption') else '')
    )


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else brand.ROOT / 'out')
    M = json.loads((out / 'meta.json').read_text(encoding='utf-8'))
    M, warnings = build(M, brand.load())
    for w in warnings:
        print(f'::warning::{w}')
    (out / 'meta.json').write_text(json.dumps(M, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'metadata.txt').write_text(text(M), encoding='utf-8')
    print(
        f'metadata.txt written: {M["title"]} · pillar {M["pillar"]} · {len(M["tags"])} tags ({tag_chars(M["tags"])} chars)'
    )


if __name__ == '__main__':
    main()
