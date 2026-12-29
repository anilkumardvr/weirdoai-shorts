"""quality/config.yaml and licences.yaml, and the stories of this channel in one common shape."""

import functools
import re
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HISTORY = ROOT / 'history'
MARKS = re.compile(r'\{[a-z]+\}|\[[a-z ,]+\]')  # {man} = who speaks, [laughing] = how: neither is heard


def read(path):
    return yaml.safe_load(Path(path).read_text(encoding='utf-8'))


@functools.cache
def settings():
    return read(HERE / 'config.yaml')


@functools.cache
def licences():
    return read(HERE / 'licences.yaml')


def plain(line):
    """what is really heard of a line"""
    return ' '.join(MARKS.sub(' ', line).split())


def folder():
    return ROOT / settings()['stories']


def story_file(sid):
    return folder() / f'{sid}.yaml'


def story(sid):
    """a story file as a dict that is the same for every kind of story"""
    s = read(story_file(sid))
    shots = s.get('shots') or []
    fixed = set(settings()['originality']['fixed_lines'])
    lines = [plain(x[0]) for x in shots]
    own = [x for x in lines if x not in fixed]
    scenes = [x[1] for x in shots if x[1] != 'same' and not x[1].startswith('The fixed ')]
    english = [str(x) for x in s.get('english') or []]
    return dict(
        id=sid,
        title=str(s.get('title') or '').strip(),
        title_en=str(s.get('title_en') or '').strip(),
        topic=str(s.get('topic') or s.get('moral') or '').strip(),
        about=str(s.get('intro') or ' '.join(s.get('caption') or [])).strip(),
        lines=lines,
        own=own,
        english=english[1:] if english and lines and lines[0] in fixed else english,
        scenes=scenes,
        effects=[x[2] for x in shots],
        cover=str(s.get('cover') or ''),
        sources=[str(x) for x in s.get('sources') or []],
        source=str(s.get('source') or ''),
        script_source=s.get('script_source'),
        kind=str(s.get('kind') or s.get('pillar') or ''),
        sounds=s.get('sounds') or {},
        wide=s.get('wide') is True,
        audience=s.get('audience'),
        telling=s.get('telling'),
        music=s.get('music'),
        voices=sorted({w for x in shots for w in re.findall(r'\{([a-z]+)\}', x[0])}),
    )


def stories():
    skip = set(settings().get('not_stories') or [])
    return [story(f.stem) for f in sorted(folder().glob('*.yaml')) if f.stem not in skip]
