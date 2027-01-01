"""Makes one video from meeku/stories/<STORY>.yaml. Run from the repository root. It publishes nothing.

  STORY=<id> python meeku/make.py check      is the story file right? (no paid call)
  STORY=<id> python meeku/make.py key        a fingerprint of everything the pictures depend on
  STORY=<id> python meeku/make.py art        ChatGPT draws the missing pictures (kept in mt-art/<id>)
  STORY=<id> python meeku/make.py voice      ElevenLabs speaks the lines
  STORY=<id> python meeku/make.py render     out/short.mp4, out/meta.json, out/cover-art.png
  STORY=<id> python meeku/make.py preview    the same without a voice
  python meeku/make.py sample                out/sample.mp3: only the sound of the lines ONLY=23,29,30 of the script APPROVED=meeku/approved/x.txt
A story with "long: true" has 11 to 26 shots and is as long as its voice, at most 178 seconds (Shorts and Reels allow 3 minutes).
The first and the last shot are the same in every video: meeku/clips/opening.mp4 and ending.mp4 (their .jpg while there is no clip).
A story with "wide: true" is a widescreen weekend story for YouTube (rules in WEEKEND.md): 30 to 64 lines, 3 to 9 minutes, every
picture its own drawing. A line whose scene is "same" goes on with the picture before it, seen from nearer."""

import hashlib
import json
import os
import re
import subprocess as sp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import chatgpt
import ending
import intro
import numpy as np
import voice as speech
import yaml
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

from quality import audio, config

A, OUT = Path('meeku'), Path('out')
STORY = os.getenv('STORY', 'example')
if not re.fullmatch(r'[a-z0-9-]+', STORY):
    sys.exit('Unknown story')
FILE = A / 'example.yaml' if STORY == 'example' else A / 'stories' / f'{STORY}.yaml'
if not FILE.is_file():
    sys.exit(f'No story file {FILE}')
WORK, ART = Path('mt-work') / STORY, Path('mt-art') / STORY
LOOK = yaml.safe_load((A / 'look.yaml').read_text(encoding='utf-8'))
BRAND = yaml.safe_load(Path('config/brand.yaml').read_text(encoding='utf-8'))
story = yaml.safe_load(FILE.read_text(encoding='utf-8'))
EFFECTS = ('dust', 'glow', 'rain', 'mist', 'swarm')
FPS, TOTAL, SR = 30, 1740, speech.SR  # 58 seconds, so that his fixed lines are not rushed
WIDE = isinstance(story, dict) and story.get('wide') is True
LONG = WIDE or isinstance(story, dict) and story.get('long') is True
W, H = (1920, 1080) if WIDE else (1080, 1920)
FREE = not LONG and (
    STORY[:10] >= '2026-12-28' and STORY[:2] == '20' or isinstance(story, dict) and story.get('free') is True
)  # an everyday story is as long as its content needs (the owner's wish of 2026-12-26); the ones before were 58 seconds
LAST = (
    len(story['shots']) - 1 if isinstance(story, dict) and isinstance(story.get('shots'), list) else 9
)  # the ending clip
SOUNDS = (
    story.get('sounds') or {}
)  # real sounds: {line: [word, what is heard]}, two in one line: [word, sound, word, sound]
INTRO = A / 'clips/intro.mp4'  # the logo for two seconds, after his opening question (the owner's wish of 2026-12-27)
if WIDE or not INTRO.is_file():
    INTRO = None
# before a long story: the opening with the town, then the notice about jump scares (the owner's wishes of 2026-12-27)
BEFORE = [f for f in (A / 'clips/opening-wide.mp4', A / 'clips/notice.mp4') if f.is_file()]
LONGEST = 540 if WIDE else 176 if INTRO else 178  # seconds, for a long story
SHORTEST = (
    158 if INTRO else 160
)  # a daily video lasts at least 2:40, the logo included (the owner's wish of 2026-12-27)
TEST = dict(
    re.findall(r'^(\S+) \| (short|long)$', Path('length_test.txt').read_text(encoding='utf-8'), re.M)
    if Path('length_test.txt').is_file()
    else []
).get(STORY, '')  # the week of short and long videos in turn (the owner's yes of 2027-01-01)
FULL = (
    FREE
    and TEST != 'short'
    and STORY
    not in (
        '2026-12-28-m2',  # made before the wish
        '2026-12-31-m3',  # the owner wanted this one short (2026-12-29)
    )
)
FIT = f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}'
CTAS = BRAND['weekend']['cta'] if WIDE else BRAND['script']['cta_examples']
if WIDE:
    chatgpt.SHAPE = chatgpt.WIDE
    LOOK['look'] += ' ' + LOOK['mystery']
CTA = CTAS[sum(map(ord, STORY)) % len(CTAS)]
GOODBYE = CTA  # the whole recorded goodbye; a video of the length test says only its last two sentences
if TEST:
    CTA = BRAND['script']['goodbye_short']

# the subscribe question of a weekend story, spoken after line AT. A daily video has none (the owner's wish of 2026-12-27)
ASK, AT = (BRAND['weekend']['ask'], 4) if WIDE else (None, 0)

TALK = A / 'talking'
LEAD = 5 / 24  # his own talking clip, made once: end.mp4 (the goodbye). It starts LEAD s before his first word


def talking(name):
    f = TALK / f'{name}.mp4'
    return f if not LONG and f.is_file() else None


def short_goodbye():
    """the end of the recorded goodbye: its sound, the times of its words, and where it starts in the whole one (seconds)"""
    x, t = speech.narrate(GOODBYE)
    n = len(CTA.split())
    if not t or not GOODBYE.endswith(CTA):
        sys.exit('goodbye_short must be the end of the recorded goodbye')
    at = t[-n][0] - 0.06  # in the pause before it
    return x[int(at * SR) :], [[a - at, b - at] for a, b in t[-n:]], at


SPOKEN = (
    '2026-12-25',
    '2026-12-25-m900',
    '2026-12-26-w',
    'sample-chicken',
)  # finished before 2026-12-26: they still say it


def plain(line):
    """the line without voice directions such as [laughs]: what is really said"""
    return ' '.join(re.sub(r'\[[a-z ,]+\]', ' ', line).split())


def problems():
    """everything wrong with the story file, in words"""
    out = []
    s = story if isinstance(story, dict) else {}
    for k in ('title', 'title_en', 'topic', 'pillar', 'intro', 'cover'):
        if not isinstance(s.get(k), str) or not s[k].strip():
            out.append(f'"{k}" is missing')
    if out:
        return out
    if s.get('wide') is True:
        return wide_problems(s)
    shots = s.get('shots')
    long = s.get('long') is True
    n = len(shots) if isinstance(shots, list) else 0
    if not (11 <= n <= 26 if long else 10 <= n <= 20) or any(
        not isinstance(x, list) or len(x) != 3 or not all(isinstance(v, str) for v in x) or x[2] not in EFFECTS
        for x in shots
    ):
        return [
            f'shots must be {"11 to 26" if long else "10 to 20"} lists of [Telugu line, English scene, effect], effect one of {", ".join(EFFECTS)}'
        ]
    te = [plain(x[0]) for x in shots]
    total = sum(map(len, te)) + len(CTA)
    # about 12 characters are spoken in a second, measured in the finished videos
    most, low, high = (
        (150, 620, 2700) if long else (130, 1960, 2090) if FULL else (110, 730, 800) if TEST else (120, 330, 1900)
    )
    bad = [i + 1 for i, t in enumerate(te) if not 12 <= len(t) <= most]
    if bad:
        out.append(f'lines {bad} must be 12 to {most} characters')
    if not low <= total <= high:
        out.append(f'{total} Telugu characters with the goodbye line: keep it between {low} and {high}')
    if TEST and (len(te[0]) > 48 or len(te[1]) > 60):
        out.append(
            'the length test: line 1 at most 48 characters, line 2 (the first fact) at most 60, so that the surprise in line 3 comes early'
        )
    if TEST == 'short' and n > 14:
        out.append('a short video of the length test has 10 to 14 shots')
    if te[0].startswith(BRAND['script']['hook']) and STORY not in SPOKEN:
        out.append(f'line 1 starts with the question or the story itself, not with {BRAND["script"]["hook"]}')
    if (
        not isinstance(s.get('english'), list)
        or len(s['english']) != n
        or not all(isinstance(x, str) and x.strip() for x in s['english'])
    ):
        out.append(f'english must have {n} lines')
    if re.search(r'కామెంట్|comment', ' '.join(te + list(map(str, s.get('english') or []))), re.I):
        out.append('never ask for comments in the video')
    if re.search(
        r'grand-?mother|grandma|granny|ammamma|అమ్మమ్మ|బామ్మ|నానమ్మ',
        ' '.join([*te, *(x[1] for x in shots), s['cover'], s.get('people') or '']),
        re.I,
    ):
        out.append('no grandmother in this channel: use the presenter or other people')
    if sum('presenter' in x[1].lower() for x in shots[1:-1]) < 4:
        out.append(f'THE PRESENTER must be in at least four of the scenes 2 to {n - 1}')
    if s['pillar'] not in BRAND['pillars']:
        out.append(f'pillar must be one of {", ".join(BRAND["pillars"])}')
    if not re.search(r'[\u0C00-\u0C7F]', s['title']) or len(s['title']) > 34:
        out.append('title must be Telugu, at most 34 characters')
    if len(s['title']) + len(s['title_en']) > 94:
        out.append('title and title_en together: at most 94 characters')
    if len(s['cover']) < 20:
        out.append('cover must describe the thumbnail picture')
    if not s.get('sources') or not all('http' in str(x) for x in s['sources']):
        out.append('sources must list "Publisher: title - https://..." for the facts')
    if not isinstance(s.get('topic_tags'), list) or not s['topic_tags']:
        out.append('topic_tags is missing')
    f = s.get('flow')
    if not (
        isinstance(f, dict)
        and f.get('shot') in range(2, n)
        and isinstance(f.get('motion'), str)
        and 20 <= len(f['motion']) <= 400
    ):
        out.append('flow needs shot (2 to ' + str(n - 1) + ') and motion (one English sentence)')
    out += sound_problems(s, te)
    if not (s.get('sounds') or STORY[:10] < '2026-12-28' or LONG or STORY in ('example', 'sample-chicken')):
        out.append('sounds is missing: three to seven lines in which something real can be heard (see CLAUDE.md)')
    if len(s.get('sounds') or {}) > 7:
        out.append('sounds: at most seven lines')
    for g in (A / 'stories').glob('*.yaml'):
        if g.stem == STORY:
            continue
        o = yaml.safe_load(g.read_text(encoding='utf-8'))
        if o['title'].strip() == s['title'].strip() or o['topic'].strip().lower() == s['topic'].strip().lower():
            out.append(f'same topic as the earlier video {g.stem}')
    return out


def sound_problems(s, te):
    out = []
    for k, v in (s.get('sounds') or {}).items():
        if (
            k not in range(1, len(te) + 1)
            or not isinstance(v, list)
            or len(v) not in (2, 4)
            or not all(isinstance(x, str) and x.strip() for x in v)
        ):
            out.append(f'sounds: line {k} needs [word, sound] or [word, sound, word, sound]')
        elif any(w not in te[k - 1] for w in v[::2]):
            out.append(f'sounds: a word is not in line {k}')
        elif any(x.startswith('LIB') and x not in LIBRARY for x in v[1::2]):
            out.append(f'sounds: line {k}: the library has {", ".join(sorted(LIBRARY))}')
    return out


def wide_problems(s):
    """the same for a widescreen weekend story"""
    out, shots = [], s.get('shots')
    n = len(shots) if isinstance(shots, list) else 0
    if not 30 <= n <= 64 or any(
        not isinstance(x, list) or len(x) != 3 or not all(isinstance(v, str) for v in x) or x[2] not in EFFECTS
        for x in shots
    ):
        return [
            f'shots must be 30 to 64 lists of [Telugu line, English scene or "same", effect], effect one of {", ".join(EFFECTS)}'
        ]
    te = [plain(x[0]) for x in shots]
    total = sum(map(len, te))
    own = [x[1] for x in shots if x[1] != 'same']
    bad = [i + 1 for i, t in enumerate(te) if not 12 <= len(t) <= 190]
    if bad:
        out.append(f'lines {bad} must be 12 to 190 characters')
    plan = Path('weekend_plan.txt').read_text(encoding='utf-8').lower().splitlines()
    low = (
        2600
        if STORY == '2026-12-26-w'
        or any(l.startswith(s['topic'].strip().lower()) and 'meeku/approved/' in l for l in plan)
        else 5600
    )  # always longer than eight minutes: only then may YouTube show an advertisement in the middle (the owner wants to earn); scripts he approved before keep their length
    if not low <= total <= 6400:
        out.append(f'{total} Telugu characters: keep it between {low} and 6400')
    out += sound_problems(s, te)
    if sum(x in SCARES for v in (s.get('sounds') or {}).values() for x in v) > 2:
        out.append('at most two SCARE sounds')
    if te[0].startswith(BRAND['script']['hook']) and STORY not in SPOKEN:
        out.append(f'line 1 starts with the question or the story itself, not with {BRAND["script"]["hook"]}')
    if shots[0][1] == 'same' or not 18 <= len(own) <= 34:
        out.append(f'{len(own)} pictures: keep it between 18 and 34, the first line needs its own')
    if any(a[1] == b[1] == 'same' for a, b in zip(shots, shots[1:])):
        out.append('at most two lines on one picture: never "same" twice in a row')
    if any(len(x) < 40 for x in own):
        out.append('a scene is too short: subject, one action, place, camera angle, light')
    if sum('presenter' in x.lower() for x in own) < 3:
        out.append('THE PRESENTER must be in at least three scenes')
    if re.search(r'కామెంట్|comment', ' '.join(te), re.I):
        out.append('never ask for comments in the video')
    if re.search(
        r'grand-?mother|grandma|granny|ammamma|అమ్మమ్మ|బామ్మ|నానమ్మ',
        ' '.join([*te, *own, s['cover'], s.get('people') or '']),
        re.I,
    ):
        out.append('no grandmother in this channel')
    if re.search(r'\b(blood|bloody|gore|gory|corpse|wound|hanging|noose|knife)\b', ' '.join([*own, s['cover']]), re.I):
        out.append('no blood, wounds, corpses or weapons in a picture')
    if s['pillar'] not in BRAND['pillars']:
        out.append(f'pillar must be one of {", ".join(BRAND["pillars"])}')
    if not re.search(r'[\u0C00-\u0C7F]', s['title']) or len(s['title']) > 52:
        out.append('title must be Telugu, at most 52 characters')
    if not 6 <= len(s.get('thumb') or '') <= 26:
        out.append('thumb: the two to four Telugu words printed big on the thumbnail, at most 26 characters')
    if len(s['title']) + len(s['title_en']) > 94:
        out.append('title and title_en together: at most 94 characters')
    if not isinstance(s.get('teaser'), int) or not 0.4 * n <= s['teaser'] <= 0.65 * n:
        out.append(
            f'teaser: the number of the line after which the Instagram half stops, between {int(0.4 * n) + 1} and {int(0.65 * n)}'
        )
    if STORY > '2026-12-31' and len(s.get('cover_tall') or '') < 40:
        out.append('cover_tall: the upright picture for the Instagram cover (see WEEKEND.md)')
    if len(s['cover']) < 40:
        out.append('cover must describe the thumbnail picture')
    if len(s.get('sources') or []) < 3 or not all('http' in str(x) for x in s['sources']):
        out.append('sources must list at least three "Publisher: title - https://..."')
    if not isinstance(s.get('topic_tags'), list) or len(s['topic_tags']) < 3:
        out.append('topic_tags needs at least three')
    for g in (A / 'stories').glob('*.yaml'):
        if g.stem == STORY:
            continue
        o = yaml.safe_load(g.read_text(encoding='utf-8'))
        if o['title'].strip() == s['title'].strip() or o['topic'].strip().lower() == s['topic'].strip().lower():
            out.append(f'same topic as the earlier video {g.stem}')
    return out


def check():
    bad = problems()
    if bad:
        sys.exit('Fix these:\n- ' + '\n- '.join(bad))
    print(f'OK: {STORY} · {story["title"]}')


def people():
    return ' '.join([LOOK['presenter'] + '.', story.get('people') or ''])


def key():
    print(
        hashlib.sha256(
            json.dumps([people(), LOOK['look'], [x[1] for x in story['shots']], story['cover']]).encode()
        ).hexdigest()[:16]
    )


def ff(*cmd):
    sp.run(['ffmpeg', '-v', 'error', '-y', *map(str, cmd)], check=True)


def clip(i):
    """the animated clip of shot i (from 0), or None: the owner's Flow clip of today, or the fixed opening and ending"""
    if WIDE:
        return None
    f = {0: A / 'clips/opening.mp4', LAST: A / 'clips/ending.mp4'}.get(i, A / 'clips' / STORY / f'{i + 1:02}.mp4')
    return f if f.is_file() else None


# REEL=1 (voice and render only): the first half of a weekend story as a vertical Reel for Instagram. It stops after line "teaser"
# and its goodbye line sends the viewer to YouTube. The widescreen picture stands whole in the middle, big subtitles below it.
REEL = WIDE and os.getenv('REEL') == '1'
if REEL:
    OUT, WORK, LONGEST = Path('reel'), Path('mt-work') / f'{STORY}-reel', 178
    if not BRAND['weekend'].get('reel'):
        sys.exit('config/brand.yaml has no weekend: reel line')
    story['shots'] = story['shots'][: story['teaser']]
    LAST = len(story['shots']) - 1
    CTA = BRAND['weekend']['reel']
PW, PH = (1080, 1920) if REEL else (W, H)  # the finished frame
STAND = (
    'split[a][b];[b]scale=-2:270,crop=152:270,gblur=sigma=12,scale=1080:1920:flags=bicubic,eq=brightness=-0.1:saturation=0.9[bg];'
    '[a]scale=1080:608[mid];[bg][mid]overlay=0:570'
)


def drawn(i):
    return i - 1 if WIDE and story['shots'][i][1] == 'same' else i  # which shot's drawing line i shows


def picture(i):
    return (
        ART / f'{drawn(i) + 1:02}.png'
        if WIDE
        else {0: A / 'clips/opening.jpg', LAST: A / 'clips/ending.jpg'}.get(
            i, ART / f'{(story.get("drawn_as") or {}).get(i + 1, i + 1):02}.png'
        )
    )  # drawn_as: a line that uses another shot's drawing


def art():
    """ChatGPT draws the missing pictures, several at a time. Ends with code 75 when DRAW_SECONDS are over: start it again to go on"""

    def job(name, scene):
        def draw():
            chatgpt.draw(name, scene, people(), LOOK['look'], A / 'presenter.jpg', ART)
            print(f'Picture {name} is ready', flush=True)

        return draw

    scenes = [
        (f'{i + 1:02}', x[1]) for i, x in enumerate(story['shots']) if (drawn(i) == i if WIDE else i not in (0, LAST))
    ] + [('cover', story['cover'])]
    if story.get('cover_tall'):
        scenes.append(('tall', story['cover_tall']))
    if not chatgpt.together(
        [job(*x) for x in scenes if not (ART / f'{x[0]}.png').is_file()], int(os.getenv('DRAW_SECONDS', '5000'))
    ):
        print('Time is up on this small machine: a new run goes on')
        sys.exit(75)


SCARES = (
    'SCARE 1',
    'SCARE 2',
)  # the two jump-scare hits of the ghost stories, made once from the owner's starred sounds: meeku/sounds/
LIBRARY = {
    f'LIB {f.stem}' for f in (A / 'sounds').glob('*.mp3') if not f.stem.startswith('scare')
}  # ready sounds after the owner's starred ones (config/sounds.json): no credits


def voice():
    lines = [x[0] for x in story['shots']] + [CTA]
    if ASK:
        lines.insert(AT, ASK)
    if WIDE:
        lines = [
            x if x.startswith('[') else BRAND['weekend']['voice'] + ' ' + x for x in lines
        ]  # one mysterious voice from the first word to the last
    left, need = speech.credits_left(), sum(map(len, lines))
    if left is not None and left < need:
        sys.exit(f'Not enough ElevenLabs characters this month ({left} left, {need} needed)')
    WORK.mkdir(parents=True, exist_ok=True)
    if WIDE:
        os.environ.setdefault('AUDIO_CREDITS', str(config.settings()['audio']['most_credits_wide']))
    clips, heard = [], []
    for i, line in enumerate(lines):
        print(f'Line {i + 1}/{len(lines)}', flush=True)
        if TEST and i == len(lines) - 1:
            x, t, late = short_goodbye()
        else:
            (x, t), late = speech.narrate(line), 0
        clips.append(x)
        heard.append(t)
    gap = (
        0.42
        if WIDE
        else 0.2
        if LONG
        else min(0.7, max(0.35, (SHORTEST - 1.4 - sum(map(len, clips)) / SR) / len(clips)))
        if FULL  # a quick reading gets longer pauses, so that the voice keeps its own pace
        else 0.35
        if FREE
        else min(1.2, max(0.22, (TOTAL / FPS - 1.6 - sum(map(len, clips)) / SR) / len(clips)))
    )
    seq, times = [np.zeros(int(0.3 * SR))], []
    loud = {k - 1 if k <= AT or not ASK else k for k in SOUNDS}  # after a line with a sound the voice waits a moment
    for i, x in enumerate(clips):
        a = sum(map(len, seq)) / SR
        times.append([a, a + len(x) / SR])
        seq += [x, np.zeros(int((0.9 if WIDE and i in loud else gap) * SR))]
    y = np.concatenate(seq)
    wavfile.write(WORK / 'narration.wav', SR, (y / np.max(np.abs(y)) * 28000).astype(np.int16))
    (WORK / 'lines.json').write_text(
        json.dumps(
            dict(
                duration=len(y) / SR,
                goodbye_from=late,
                lines=times,
                words=[t and [a + w[0] for w in t] for t, (a, _) in zip(heard, times)],
            )
        )
    )
    for old in WORK.glob('*.npy'):
        old.unlink()
    lead = BRAND['weekend']['music'] if WIDE else BRAND['video']['music']
    np.save(
        WORK / 'theme.npy',
        speech.extra(
            'music',
            dict(
                prompt=' '.join(lead.split())
                + f' The mood of this piece: {audio.music_of(story, STORY, WIDE)}. An original instrumental composition.',
                music_length_ms=(50 if WIDE else config.settings()['audio']['music_seconds']) * 1000,
                model_id='music_v2_5',
                force_instrumental=True,
            ),
            'music',
            own=STORY,
        ),
    )
    if WIDE:
        np.save(WORK / 'air.npy', library('LIB night-wind', 'ambience'))
    for k, v in SOUNDS.items():
        if k > len(story['shots']):
            continue
        for j, what in enumerate(v[1::2]):
            x = (
                library(what)
                if what in SCARES or what in LIBRARY
                else speech.extra(
                    'sound-generation',
                    dict(
                        text=what + '. Natural sound effect, no music, no speech.',
                        duration_seconds=4,
                        prompt_influence=0.5,
                        model_id='eleven_text_to_sound_v3',
                    ),
                    'sound effect',
                )
            )
            np.save(WORK / f'sound{k}-{j}.npy', x)
    audio.save(OUT, STORY)


def library(what, kind='sound effect'):
    """one of the owner's starred ElevenLabs sounds: meeku/sounds/"""
    f = A / 'sounds' / f'{what.lower().removeprefix("lib ").replace(" ", "-")}.mp3'
    audio.used(f, kind, library=True)
    return speech.decode(f.read_bytes())


def looped(x, n, fade):
    """a recording again and again, softly joined"""
    y, x = np.zeros(n), x.copy()
    fade = min(fade, len(x) // 3)
    x[: fade // 3] *= np.linspace(0, 1, fade // 3)
    x[-fade:] *= np.linspace(1, 0, fade)
    for a in range(0, n, max(1, len(x) - fade)):
        b = min(n, a + len(x))
        y[a:b] += x[: b - a]
    return y


def composed(n):
    """the music that ElevenLabs composed for this story, in a weekend story with a little night wind"""
    x = np.load(WORK / 'theme.npy').astype(np.float64)[: 50 * SR]
    y = looped(level(x, 0.03 if WIDE else 0.045, 0.3), n, 3 * SR)
    if WIDE:
        y += looped(level(np.load(WORK / 'air.npy').astype(np.float64), 0.008, 0.08), n, SR)
    y[-3 * SR :] *= np.linspace(1, 0, 3 * SR)
    return y


def music(cuts, TOTAL=TOTAL):
    """the music of this story. Only a silent preview, which is never published, hums a simple pad made here"""
    n = TOTAL // FPS * SR
    if (WORK / 'theme.npy').is_file():
        return composed(n)
    x = np.zeros(n)
    t = lambda d: np.arange(int(d * SR)) / SR
    beat = 0.6
    bar = 4 * beat
    chords = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]

    def add(at, s):
        a = int(at * SR)
        s = s[: max(0, n - a)]
        x[a : a + len(s)] += s

    for b in range(int(TOTAL / FPS / bar) + 1):
        ch, s = chords[b % 4], t(bar)
        e = np.minimum(1, s / 0.4) * np.minimum(1, (bar - s) / 0.4)
        add(b * bar, sum(np.sin(np.pi * f * s) + 0.25 * np.sin(2 * np.pi * f * s) for f in ch) * e * 0.1)
        for k, j in enumerate((0, 1, 2, 1, 2, 0, 1, 2)):
            f, s = ch[j] * (2 if k % 4 == 2 else 1), t(0.5)
            add(
                (b * 4 + k / 2) * beat,
                (np.sin(2 * np.pi * f * s) + 0.35 * np.sin(4 * np.pi * f * s))
                * np.exp(-14 * s)
                * np.minimum(1, s / 0.003)
                * 0.12,
            )
    x = sosfilt(butter(2, 3200, fs=SR, output='sos'), x)
    x *= 0.16 / np.max(np.abs(x))
    noise = np.random.default_rng(7).standard_normal(int(0.4 * SR))
    u = np.linspace(0, 1, len(noise))
    air = sosfilt(butter(2, [250, 2200], 'band', fs=SR, output='sos'), noise) * np.sin(np.pi * u) ** 2
    for c in cuts[1:-1]:
        add(c / FPS - 0.15, air / np.max(np.abs(air)) * 0.07)
    x[-SR:] *= np.linspace(1, 0, SR)
    return x


def level(x, rms, top):
    return x * min(rms / max(1e-6, float(np.sqrt(np.mean(x**2)))), top / max(1e-6, float(np.max(np.abs(x)))))


def effects(talk, heard, TOTAL):
    """work/sfx.wav: every sound of a weekend story at its word, softly: the voice always stands in front (the owner's wish)"""
    y = np.zeros(TOTAL // FPS * SR)
    for k, v in SOUNDS.items():
        if k > len(story['shots']):
            continue
        line = plain(story['shots'][k - 1][0])
        a, b = talk[k - 1]
        w = heard[k - 1] if k - 1 < len(heard) else None
        for j, word in enumerate(v[::2]):
            f = WORK / f'sound{k}-{j}.npy'
            if not f.is_file():
                continue
            c = line.index(word)
            n = len(line[:c].split())
            at = int((w[min(n, len(w) - 1)] if w else a + (b - a) * c / len(line)) / FPS * SR)
            x = np.load(f).astype(np.float64)
            x = (
                level(x[: 5 * SR], 1, 0.32) if v[2 * j + 1] in SCARES else level(x, 0.027, 0.155)
            )  # a scare is louder, but never above the voice
            x = x[: max(0, len(y) - at)]
            r = min(SR // 3, len(x) // 2)
            if r:
                x[-r:] *= np.linspace(1, 0, r)
                x[: r // 4] *= 1 if v[2 * j + 1] in SCARES else np.linspace(0, 1, r // 4)
            y[at : at + len(x)] += x
    y *= in_front(y, 'effects_below', 'sound effects')
    wavfile.write(WORK / 'sfx.wav', SR, (32767 * np.clip(y, -0.99, 0.99)).astype(np.int16))


def in_front(x, key, name):
    """turns music and effects down by itself when they would come too close to the voice"""
    if not (WORK / 'narration.wav').is_file():
        return 1.0
    sr, talk = wavfile.read(WORK / 'narration.wav')
    k = audio.balance(talk / 32768, x, sr, config.settings()['audio'][key])
    if k < 0.99:
        print(f'{name} turned down to {k:.0%}, so that the voice stays in front')
    return k


def blend(speed, bed, talk, sfx):
    """ffmpeg filter for the sound, from the input numbers"""
    return (
        f'[{talk}:a]atempo={speed},apad,asplit[s][k];[{bed}:a][k]sidechaincompress=threshold=0.04:ratio=5:attack=30:release=450[b];'
        + (f'[b][s][{sfx}:a]amix=inputs=3' if SOUNDS else '[b][s]amix=inputs=2')
        + ':duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]'
    )


def sample():
    global AT, CTA, SOUNDS
    text = Path(os.environ['APPROVED']).read_text(encoding='utf-8')
    lines = text.split('\n\n')[1].strip().split('\n')
    pick = [int(i) for i in os.environ['ONLY'].split(',')]
    every = yaml.safe_load('sounds:' + text.split('\nsounds:')[1])['sounds']
    story['shots'] = [[lines[i - 1], '', 'mist'] for i in pick]
    SOUNDS = {pick.index(k) + 1: v for k, v in every.items() if k in pick}
    AT = len(pick)
    voice()
    d = json.loads((WORK / 'lines.json').read_text())
    n = len(pick)
    end = d['lines'][n][0] - 0.05
    total = int(np.ceil(end)) * FPS
    effects(
        [[a * FPS, b * FPS] for a, b in d['lines'][:n]], [w and [t * FPS for t in w] for w in d['words'][:n]], total
    )
    wavfile.write(WORK / 'bed.wav', SR, (32767 * np.clip(music([0, total], total), -0.99, 0.99)).astype(np.int16))
    OUT.mkdir(exist_ok=True)
    ff(
        '-i',
        WORK / 'bed.wav',
        '-i',
        WORK / 'narration.wav',
        '-i',
        WORK / 'sfx.wav',
        '-filter_complex',
        blend(1, 0, 1, 2),
        '-map',
        '[a]',
        '-t',
        f'{end:.2f}',
        '-b:a',
        '192k',
        OUT / 'sample.mp3',
    )


def stamp(frame):
    s, cs = divmod(round(frame * 100 / FPS), 100)
    return f'0:{s // 60:02}:{s % 60:02}.{cs:02}'


def phrases(line):
    """Telugu subtitle pieces of at most 24 characters (44 in widescreen: one row on the screen), never leaving one word alone"""
    out, most = [], 44 if WIDE and not REEL else 24
    for w in line.split():
        if out and len(' '.join(out[-1] + [w])) <= most and not re.search(r'[.!?]$', out[-1][-1]):
            out[-1].append(w)
        else:
            out.append([w])
    if len(out) > 1 and len(out[-1]) == 1 and len(out[-2]) > 2:
        out[-1].insert(0, out[-2].pop())
    return out


def captions(line, start, end, heard=None):
    """the spoken words, the current one in gold: at the moment it is heard, or spread by word length when that isn't known"""
    words = line.split()
    size = [len(w) + 2 for w in words]
    at = [start + (end - start) * sum(size[:i]) / sum(size) for i in range(len(words) + 1)]
    if heard and len(heard) == len(words):
        at = [start] + [min(end, max(start, t)) for t in heard[1:]] + [end]
    gold = '{\\1c&H' + ''.join(BRAND['colors']['gold'].lstrip('#')[i : i + 2] for i in (4, 2, 0)) + '&}'
    out, k = '', 0
    for ph in phrases(line):
        for j in range(len(ph)):
            a, b = at[k], at[k + 1]
            k += 1
            if round(b * 100 / FPS) <= round(a * 100 / FPS):
                continue
            out += (
                f'Dialogue: 0,{stamp(a)},{stamp(b)},Caption,,0,0,0,,{{\\pos({PW // 2},{1330 if REEL else 960 if WIDE else 1440})}}'
                + ' '.join(gold + w + '{\\1c&HFFFFFF&}' if i == j else w for i, w in enumerate(ph))
                + '\n'
            )
    return out


def lines2(title):
    """the title in one or two rows, as even as possible"""
    w = title.split()
    best = [title]
    for i in range(1, len(w)):
        two = [' '.join(w[:i]), ' '.join(w[i:])]
        if len(title) > 13 and max(map(len, two)) < max(map(len, best)):
            best = two
    return best


def fits(rows, size, most=960, font='assets/fonts/Ramabhadra-Regular.ttf'):
    """the biggest size, up to this one, at which every row stays inside the picture, measured with the real letters:
    a row that is too wide would be broken in two and printed over the next one (the cracked lips video of 2026-12-29)"""
    from PIL import ImageFont

    f = ImageFont.truetype(font, 200)
    return min(size, int(200 * most / max(f.getlength(r) for r in rows)))


def hook(end, c):
    """the first seconds: the title, big, over his walk through the study, so that everyone sees at once what it is about"""
    rows = lines2(story['title'])
    size = fits(rows, min(300, int(1000 / (0.22 * max(map(len, rows))))))
    s = ''
    for i, row in enumerate(rows):
        y = 1225 - round(size * 0.7) * (len(rows) - 1 - i)
        s += f'Dialogue: 1,{stamp(0)},{stamp(end)},Name,,0,0,0,,{{\\q2\\pos(540,{y})\\fs{size}\\bord12\\1c&H{c("gold") if i else "FFFFFF"}&\\fad(0,250)}}{row}\n'
    return s


def hook_picture():
    """the topic in a gold ring at the top right during the same seconds: the upper part of the thumbnail's drawing"""
    from PIL import Image, ImageDraw

    src = next((p for p in (ART / 'cover.png', ART / 'cover.jpg', picture(3), picture(1)) if p.is_file()), None)
    if not src:
        return None
    im = Image.open(src).convert('RGB')
    w, h = im.size
    top = int(0.02 * h)
    n = 350
    im = im.crop((0, top, w, top + w)).resize((n, n), Image.LANCZOS).convert('RGBA')
    ring = Image.new('RGBA', (n * 3, n * 3), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((0, 0, n * 3 - 1, n * 3 - 1), fill=BRAND['colors']['gold'])
    ring = ring.resize((n, n), Image.LANCZOS)
    m = Image.new('L', (n * 3, n * 3), 0)
    ImageDraw.Draw(m).ellipse((30, 30, n * 3 - 31, n * 3 - 31), fill=255)
    ring.paste(im, (0, 0), m.resize((n, n), Image.LANCZOS))
    ring.save(WORK / 'hook.png')
    return WORK / 'hook.png'


def titles(cuts, talk, TOTAL=TOTAL, heard=(), ask=None):
    c = lambda name: ''.join(BRAND['colors'][name].lstrip('#')[i : i + 2] for i in (4, 2, 0))
    s = f"""[Script Info]
PlayResX: {PW}
PlayResY: {PH}
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Noto Sans Telugu,{78 if WIDE and not REEL else 90},&H00FFFFFF,&H00FFFFFF,&H00{c('navy')},&H80000000,-1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1
Style: Badge,Noto Sans Telugu,88,&H00{c('gold')},&H00FFFFFF,&H00{c('navy')},&H80000000,-1,0,0,0,100,100,0,0,1,5,2,8,50,50,{50 if WIDE else 190},1
Style: Follow,Inter ExtraBold,50,&H00{c('gold')},&H00FFFFFF,&H00{c('navy')},&H80000000,0,0,0,0,100,100,0,0,1,6,3,2,60,60,0,1
Style: Name,Ramabhadra,{min(290, int(4500 / max(12, len(story.get('thumb') or ''))))},&H00{c('gold')},&H00FFFFFF,&H00{c('navy')},&H80000000,0,0,0,0,100,100,0,0,1,8,3,5,50,50,0,1
Style: Foot,Noto Sans Telugu,58,&H00FFFFFF,&H00FFFFFF,&H00{c('navy')},&H80000000,-1,0,0,0,100,100,0,0,1,5,2,5,50,50,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    body = [
        captions(plain(x[0]), a, b, heard[i] if i < len(heard) else None)
        for i, (x, (a, b)) in enumerate(zip(story['shots'], talk))
    ]
    if ask:
        (a, b), t = ask
        body.insert(AT, captions(plain(ASK), a, b, t))
        s += f'Dialogue: 0,{stamp(a)},{stamp(b)},Follow,,0,0,0,,{{\\an8\\pos({PW // 2},{440 if REEL else 60 if WIDE else 230})\\fad(200,200)}}SUBSCRIBE\n'
    s += ''.join(body)
    if not WIDE and not LONG:
        s += hook(talk[0][1], c)
        k = LAST - 1 if TEST else LAST  # in the length test the three buttons already stand there during the last line
        s += (
            f'Dialogue: 0,{stamp(talk[k][0])},{stamp(talk[k][1])},Foot,,0,0,0,,{{\\an8\\pos(675,235)\\fad(200,150)}}'
            + '\\N'.join(BRAND['script']['save'])
            + '\n'
        )
    if REEL:
        a, b = talk[LAST + 1]
        s += captions(plain(CTA), a, b, heard[LAST + 1] if len(heard) > LAST + 1 else None)
        s += f'Dialogue: 0,{stamp(0)},{stamp(TOTAL)},Name,,0,0,0,,{{\\pos(540,330)}}{story["thumb"]}\n'
        s += f'Dialogue: 0,{stamp(0)},{stamp(a)},Foot,,0,0,0,,{{\\pos(540,1500)}}{BRAND["weekend"]["foot"]}\n'
        s += f'Dialogue: 0,{stamp(a)},{stamp(TOTAL)},Follow,,0,0,0,,{{\\pos(540,1520)\\fad(200,0)}}YOUTUBE\\N{BRAND["handle"]}\n'
    else:
        if not WIDE and (TEST or len(CTA) > 90):
            a, b = talk[LAST + 1]
            s += captions(plain(CTA), a, b, heard[LAST + 1] if len(heard) > LAST + 1 else None)
        s += f'Dialogue: 0,{stamp(talk[LAST + 1][0])},{stamp(TOTAL)},Follow,,0,0,0,,{{\\an{2 if WIDE else 8}\\pos({W // 2 if WIDE else 676},{1040 if WIDE else 296})\\fs{50 if WIDE else 36}\\fad(200,0)}}{BRAND["handle"]}\n'
    (WORK / 'titles.ass').write_text(s, encoding='utf-8')


def frames(i, n, effect, own=None, speed=1, skip=0):
    """the command that prints exactly n raw frames of shot i, or of his talking clip `own`, which keeps the pace of the voice"""
    if (
        own == 'settle'
    ):  # the last line before his goodbye: the first picture of that clip, coming from close by to exactly where it begins
        z = f'1+0.06*pow(max(0,1-on/{max(1, n - 12)}),2)*(3-2*max(0,1-on/{max(1, n - 12)}))'
        return [
            'ffmpeg',
            '-v',
            'error',
            '-i',
            str(talking('end')),
            '-an',
            '-vf',
            f"trim=end_frame=1,{FIT},scale={W * 3}:{H * 3}:flags=lanczos,zoompan=z='{z}':x='iw/2-iw/zoom/2':y='(ih-ih/zoom)*0.3':d={n}:s={W}x{H}:fps={FPS}",
            '-frames:v',
            str(n),
            '-pix_fmt',
            'rgb24',
            '-f',
            'rawvideo',
            '-',
        ]
    if own:
        return [
            'ffmpeg',
            '-v',
            'error',
            '-i',
            str(own),
            '-an',
            '-vf',
            f'trim=start={skip:.3f},setpts=PTS-STARTPTS,setpts=PTS/{speed:.5f},fps={FPS},{FIT},tpad=stop=-1:stop_mode=clone',
            '-frames:v',
            str(n),
            '-pix_fmt',
            'rgb24',
            '-f',
            'rawvideo',
            '-',
        ]
    c = clip(i)
    if not c:
        return [
            str(WORK / 'camera'),
            str(n),
            str(i),
            effect,
            str(sum(map(ord, STORY))),
            '0.3' if drawn(i) != i else '0',
        ]
    long = float(
        sp.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(c)])
    )
    slow = (
        min(1.35, max(0.7, n / FPS / long)) if i == 0 and not WIDE else min(1.15, max(1, n / FPS / long))
    )  # the opening always ends with his turn to the camera; others are slowed by at most 15%, then the last frame is held
    return [
        'ffmpeg',
        '-v',
        'error',
        '-i',
        str(c),
        '-an',
        '-vf',
        f'setpts=PTS*{slow:.4f},fps={FPS},{FIT},tpad=stop=-1:stop_mode=clone',
        '-frames:v',
        str(n),
        '-pix_fmt',
        'rgb24',
        '-f',
        'rawvideo',
        '-',
    ]


def render(silent=False):
    if not REEL:
        check()
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(exist_ok=True)
    total, heard, ask = TOTAL, [], None
    if silent:
        total = (LAST + 1) * 150
        speed, cuts = 1, list(range(0, total + 1, 150))
        talk = [[a + 6, b - 10] for a, b in zip(cuts, cuts[1:])]
        talk[LAST][1] = total - 75
        talk.append([total - 70, total - 5])
    else:
        d = json.loads((WORK / 'lines.json').read_text())
        if WIDE and not REEL and d['duration'] < 150:
            sys.exit(f'The voice is only {d["duration"]:.0f} s long')
        if LONG or FREE:
            speed = max(1, d['duration'] / (LONGEST - 2))
            if FULL and 0.93 <= d['duration'] / (SHORTEST - 1) < 1:
                speed = d['duration'] / (SHORTEST - 1)  # a quick reading of a full-length script: a little calmer
            total = int(np.ceil(d['duration'] / speed + 1)) * FPS  # as long as the voice
        else:
            speed = d['duration'] / (TOTAL / FPS - 1)
        if not 0.73 <= speed <= 1.24:
            sys.exit(f'The voice is {d["duration"]:.0f} s long: change the length of the lines')
        talk = [[a * FPS / speed, b * FPS / speed] for a, b in d['lines']]
        heard = [w and [t * FPS / speed for t in w] for w in d.get('words') or []]
        if ASK:
            ask = talk.pop(AT), heard.pop(AT) if heard else None
        span = [
            [a, ask[0][1]] if ask and i == AT - 1 else [a, b] for i, (a, b) in enumerate(talk)
        ]  # its shot lasts until the question is over
        cuts = [0] + [round((a[1] + b[0]) / 2) for a, b in zip(span[:LAST], span[1 : LAST + 1])] + [total]
    if any(b - a < 36 for a, b in zip(cuts, cuts[1:])):
        sys.exit('A shot is too short')
    for i in range(LAST + 1):
        src = clip(i) or picture(i)
        if not src.is_file():
            sys.exit(f'Picture {i + 1} is missing')
        ff('-i', src, '-vf', FIT, '-frames:v', '1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', WORK / f'{i}.rgb')
    titles(cuts, talk, total, heard, ask)
    bed = music(cuts, total)
    bed *= 1 if silent else in_front(bed, 'music_below', 'music')
    wavfile.write(WORK / 'bed.wav', SR, (32767 * np.clip(bed, -0.99, 0.99)).astype(np.int16))
    sp.run(
        ['g++', '-O3', '-fopenmp', f'-DWIDTH={W}', f'-DHEIGHT={H}', str(A / 'camera.cpp'), '-o', str(WORK / 'camera')],
        check=True,
    )
    v = BRAND['video']
    args = [
        'ffmpeg',
        '-v',
        'error',
        '-y',
        '-f',
        'rawvideo',
        '-pix_fmt',
        'rgb24',
        '-s',
        f'{W}x{H}',
        '-r',
        str(FPS),
        '-i',
        '-',
        '-i',
        WORK / 'bed.wav',
        '-i',
        v['watermark'],
    ]
    if not silent:
        args += ['-i', WORK / 'narration.wav']
    if SOUNDS and not silent:
        effects(talk, heard, total)
        args += ['-i', WORK / 'sfx.wav']
    ring = hook_picture() if not WIDE and not LONG else None
    shown = talk[0][1] / FPS
    if ring:
        args += ['-loop', '1', '-framerate', str(FPS), '-t', f'{shown:.2f}', '-i', ring]
    mark, x, y = (
        (270, 56, 40)
        if REEL
        else (160, 56, 36)
        if WIDE
        else (v['watermark_width'], v['watermark_margin'], v['watermark_top'])
    )  # top left; a teaser is made smaller later
    # follow, share and subscribe while he says goodbye: beside the logo, in a widescreen video at the top in the middle
    row = ((PW - ending.WIDTH) // 2, 490) if REEL else ((W - ending.WIDTH) // 2, 56) if WIDE else (400, 200)
    begin = max(talk[LAST + 1][0] / FPS + 0.3, total / FPS - 7)
    if TEST:
        begin = talk[LAST][0] / FPS + 0.3  # already while he says the last line: the goodbye is only three seconds
    shown_end = ending.buttons('assets/brand', 'marked', 'end', begin, *row)
    look = (
        f'[0:v]eq=contrast=1.04:saturation=1.06,vignette=PI/6[p];[2:v]scale={mark}:-1,format=rgba,colorchannelmixer=aa={v["watermark_opacity"]}[w];'
        + (
            f'[{args.count("-i") - 1}:v]format=rgba,fade=out:st={shown - 0.25:.2f}:d=0.25:alpha=1[r];[p][r]overlay=700:180:eof_action=pass[q];'
            if ring
            else '[p]null[q];'
        )
        + f'[q][w]overlay={x}:{y}{"," + STAND if REEL else ""}[marked];{shown_end}[end]ass={WORK}/titles.ass:fontsdir=assets/fonts,fade=out:st={total / FPS - 0.5}:d=0.5[v]'
    )
    sound = '[1:a]loudnorm=I=-16:TP=-1.5,aresample=44100[a]' if silent else blend(speed, 1, 3, 4)
    args += [
        '-filter_complex',
        look + ';' + sound,
        '-map',
        '[v]',
        '-map',
        '[a]',
        '-c:v',
        'libx264',
        '-preset',
        'veryfast',
        '-crf',
        '14' if INTRO else '18',
        '-pix_fmt',
        'yuv420p',
        '-c:a',
        'aac',
        '-b:a',
        '160k',
        '-movflags',
        '+faststart',
        '-t',
        total / FPS,
        OUT / 'short.mp4',
    ]
    size, X, held = 1080 * 1920 * 3, 12, []  # 0.4 s crossfade into each next shot
    with sp.Popen(list(map(str, args)), stdin=sp.PIPE) as enc:
        skip = 0
        views = [(i, x[2], cuts[i], cuts[i + 1], None) for i, x in enumerate(story['shots'])]
        if not silent and talking('end'):
            lead = 0 if TEST else LEAD
            skip = LEAD + d['goodbye_from'] if TEST else 0  # his clip starts where the short goodbye does
            at = round(talk[LAST + 1][0] - lead * FPS / speed)
            views[-1] = (*views[-1][:3], at, 'settle')
            views.append((LAST, 'dust', at, total, talking('end')))
        for v, (i, effect, begin, stop, own) in enumerate(views):
            blend_in = 0 if v == len(views) - 1 or INTRO and v == 0 else X  # a clean cut where the intro goes in
            n = stop - begin + blend_in
            new = []
            with (WORK / f'{i}.rgb').open('rb') as src:
                cam = sp.Popen(
                    frames(i, n, effect, own, speed, skip if own == talking('end') else 0),
                    stdin=sp.DEVNULL if own or clip(i) else src,
                    stdout=sp.PIPE,
                )
                for k in range(n):
                    fr = cam.stdout.read(size)
                    if len(fr) != size:
                        sys.exit(f'Shot {i + 1} stopped early')
                    if k < len(held):
                        w = (k + 1) / (X + 1)
                        w = round(256 * w * w * (3 - 2 * w))
                        fr = (
                            (
                                (
                                    np.frombuffer(held[k], np.uint8).astype(np.uint16) * (256 - w)
                                    + np.frombuffer(fr, np.uint8).astype(np.uint16) * w
                                )
                                >> 8
                            )
                            .astype(np.uint8)
                            .tobytes()
                        )
                    if k >= n - blend_in:
                        new.append(fr)
                    else:
                        enc.stdin.write(fr)
                if cam.wait():
                    sys.exit(f'Shot {i + 1} failed')
            held = new
        enc.stdin.close()
    if enc.returncode:
        sys.exit('Encoder failed')
    if INTRO:
        intro.put(OUT / 'short.mp4', INTRO, cuts[1])
        total += intro.SECONDS * FPS
    elif BEFORE and WIDE and not REEL:
        total += intro.before(OUT / 'short.mp4', BEFORE) * FPS
    if not silent:
        raw = json.loads((WORK / 'lines.json').read_text())
        said = [x[0] for x in story['shots']] + [CTA]
        if ASK:
            said.insert(AT, ASK)
        extra = intro.SECONDS if INTRO else total / FPS - cuts[-1] / FPS
        (OUT / 'timing.json').write_text(
            json.dumps(
                dict(  # seconds; the logo intro comes on top from intro_at on. Read by quality/media.py
                    text=[plain(x) for x in said],
                    lines=[[a / speed, b / speed] for a, b in raw['lines']],
                    words=[w and [[t / speed, t / speed] for t in w] for w in raw.get('words') or []],
                    cuts=[c / FPS for c in cuts],
                    intro_at=cuts[1] / FPS,
                    intro=extra if INTRO else 0,
                    before=0 if INTRO else extra,
                ),
                ensure_ascii=False,
            ),
            encoding='utf-8',
        )
    cover = ART / 'cover.png'
    ff(
        '-i',
        cover if cover.is_file() else picture(3) if picture(3).is_file() else picture(0),
        '-vf',
        FIT,
        '-frames:v',
        '1',
        OUT / 'cover-art.png',
    )
    meta = dict(
        topic=story['topic'],
        style='meeku',
        pillar=story['pillar'],
        title=f'{story["title"]} | {story["title_en"]}',
        intro=story['intro'].strip(),
        topic_tags=story['topic_tags'],
        sources=story['sources'],
        story=STORY,
        long=LONG,
        wide=WIDE,
        thumb=story.get('thumb'),
        sticker=story.get('sticker', 'left'),
        script=[
            dict(te=plain(t[0]), en=e)
            for t, e in zip(story['shots'], story.get('english') or [''] * len(story['shots']))
        ]
        + [dict(te=CTA, en=BRAND['script']['cta_en'])],
    )
    (OUT / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    got = json.loads(
        sp.check_output(
            [
                'ffprobe',
                '-v',
                'error',
                '-select_streams',
                'v:0',
                '-show_entries',
                'stream=width,height,nb_frames',
                '-of',
                'json',
                str(OUT / 'short.mp4'),
            ]
        )
    )['streams'][0]
    if (got['width'], got['height'], int(got['nb_frames'])) != (PW, PH, total):
        sys.exit('The finished video has the wrong size or length')
    print(f'Video ready: {total // FPS} seconds, {PW}x{PH}')


def reelcover():
    """reel/cover.jpg: the story's own portrait picture with the title, like every daily Reel (the owner's wish of 2026-12-27).
    A story without one gets the YouTube thumbnail in the same vertical frame"""
    tall = next((f for f in (ART / 'tall.png', ART / 'tall.jpg') if f.is_file()), None)
    if tall:
        meta = json.loads((OUT / 'meta.json').read_text(encoding='utf-8')) | {'wide': False, 'title': story['thumb']}
        (WORK / 'tall.json').write_text(json.dumps(meta, ensure_ascii=False), encoding='utf-8')
        return sp.run([sys.executable, 'ci/thumbnail.py', tall, WORK / 'tall.json', OUT / 'cover.jpg'], check=True)
    ass = (
        (WORK / 'titles.ass').read_text(encoding='utf-8').split('Dialogue')[0]
        + f'Dialogue: 0,0:00:00.00,0:00:09.00,Name,,0,0,0,,{{\\pos(540,330)}}{story["thumb"]}\nDialogue: 0,0:00:00.00,0:00:09.00,Foot,,0,0,0,,{{\\pos(540,1330)}}{BRAND["weekend"]["foot"]}\n'
    )
    (WORK / 'cover.ass').write_text(ass, encoding='utf-8')
    ff(
        '-i',
        OUT / 'wide.jpg',
        '-vf',
        f'scale=1920:1080,{STAND},ass={WORK}/cover.ass:fontsdir=assets/fonts',
        '-frames:v',
        '1',
        '-q:v',
        '2',
        OUT / 'cover.jpg',
    )


if __name__ == '__main__':
    {
        'check': check,
        'key': key,
        'art': art,
        'voice': voice,
        'render': render,
        'preview': lambda: render(True),
        'reelcover': reelcover,
        'sample': sample,
    }[sys.argv[1]]()
