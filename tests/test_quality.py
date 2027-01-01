"""quality/: originality, rights, points, the gate, approval, the writer's guard, keys, numbers. The videos are made here, nothing goes online."""

import copy
import json
import os
import subprocess as sp
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from quality import (
    __main__ as cli,
)
from quality import (
    analytics,
    audio,
    brief,
    config,
    costs,
    gate,
    guard,
    licences,
    media,
    originality,
    registry,
    review,
    score,
    secrets,
    text,
)

REG = registry.sync({})
ANY = next(k for k in sorted(REG) if not REG[k]['wide'])


def verdict(points=9, **no):
    return dict(
        must={k: dict(ok=k not in no, why='because') for k in review.MUST},
        points={k: dict(score=points, why='because') for k in review.POINTS},
        summary='fine',
    )


class Text(unittest.TestCase):
    def test_the_same_is_one_and_the_other_is_little(self):
        a, b = text.grams('చలిలో ఫోన్ ఛార్జింగ్ త్వరగా అయిపోతోందా'), text.grams('అడవిలో ఒక ముసలి ఏనుగు ఉండేది')
        self.assertAlmostEqual(text.cosine(a, a), 1)
        self.assertLess(text.cosine(a, b), 0.2)
        self.assertEqual(text.copied(['ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు'], ['ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు']), 1)
        self.assertEqual(text.cosine(text.grams(''), a), 0)
        self.assertEqual(text.clean('పిల్లలూ, ఈ రోజు!'), 'పిల్లలూ ఈ రోజు')  # vowel signs belong to their word


class Originality(unittest.TestCase):
    def test_every_story_of_the_channel_is_new_enough(self):
        for sid, s in REG.items():
            if sid.startswith('betaal-'):  # the first ten tales had one frame story and are all published
                continue
            r = originality.check(s, REG)
            self.assertTrue(r['ok'], f'{sid}: {r["problems"]}')

    def test_a_copy_with_another_title_is_rejected(self):
        s = REG[ANY] | dict(id='new', title='ఇది పూర్తిగా వేరే పేరు', topic='something else entirely')
        r = originality.check(s, REG)
        self.assertFalse(r['ok'])
        self.assertTrue(any(p.startswith('copied') for p in r['problems']))
        self.assertEqual(r['closest'][0]['id'], ANY)

    def test_other_names_are_not_enough(self):
        """every fourth word replaced: no copied runs any more, but the wording and the plot still give it away"""
        swap = lambda x: ' '.join('మరొకటి' if i % 4 == 3 else w for i, w in enumerate(x.split()))
        s = REG[ANY] | dict(id='new', title='వేరే పేరు ఇది', topic='x', own=[swap(x) for x in REG[ANY]['own']])
        r = originality.check(s, REG)
        self.assertFalse(r['ok'])
        self.assertFalse(any(p.startswith('copied') for p in r['problems']))

    def test_the_same_topic_in_the_same_words_is_rejected(self):
        mine = next(k for k, r in REG.items() if len(r['topic'].split()) > 5)
        blank = dict(own=['పూర్తిగా వేరే మాటలు ఇక్కడ ఉన్నాయి'], english=['totally unrelated'], scenes=['a lighthouse'])
        r = originality.check(REG[mine] | blank | dict(id='new', title='zzz'), REG)
        self.assertTrue(any(p.startswith('topic') for p in r['problems']))

    def test_a_series_may_be_a_little_closer_but_not_the_same(self):
        s = copy.deepcopy(config.settings())
        s['originality']['series'] = [dict(factor=1.25, stories=['a', 'b'])]
        with mock.patch.object(config, 'settings', lambda: s):
            self.assertEqual(originality.allowed('a', 'b'), 1.25)
            self.assertEqual(originality.allowed('a', 'c'), 1)
            r = REG[ANY]
            self.assertFalse(originality.check(r | dict(id='a'), {'b': r | dict(id='b')})['ok'])


class Registry(unittest.TestCase):
    def test_nothing_is_forgotten_and_states_only_go_forward(self):
        reg = copy.deepcopy(REG)
        reg['gone'] = REG[ANY] | dict(id='gone', state='published', first_seen='2026-01-01', title='g', title_en='')
        reg[ANY] |= dict(score=91, links={'youtube': 'x'}, state='published')
        out = registry.sync(reg)
        self.assertEqual(out['gone']['state'], 'published')
        self.assertEqual((out[ANY]['score'], out[ANY]['state']), (91, 'published'))
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'history/registry.jsonl'
            registry.save(out, f)
            f.write_text(f.read_text(encoding='utf-8') * 2, encoding='utf-8')  # what a union merge can leave
            self.assertEqual(registry.load(f), out)


class Rights(unittest.TestCase):
    def setUp(self):
        self.s = config.story(ANY)
        self.env = {config.settings()['voices']['main'][0]: 'voice1'}
        law = copy.deepcopy(config.licences())
        law['elevenlabs']['used_by'] = 'individual'
        m = mock.patch.object(config, 'licences', lambda: law)
        m.start()
        self.addCleanup(m.stop)

    def check(self, ask=lambda p: None, today='2026-12-28', extra=(), **env):
        with mock.patch.dict(os.environ, self.env | env):
            return licences.manifest(self.s, today=today, ask=ask, extra=extra)

    def test_everything_has_a_source_a_licence_and_a_page(self):
        m = self.check()
        self.assertEqual(m['problems'], [])
        for a in m['assets']:
            self.assertTrue(a['provider'] and a['licence'] and a['evidence'] and a['date'] and a['commercial_use'], a)
        kinds = {a['kind'] for a in m['assets']}
        self.assertLessEqual({'script', 'image', 'voice', 'music', 'animation', 'font'}, kinds)

    def test_unknown_and_unconfirmed_sources_stop_the_video(self):
        for source in ('youtube-clip', 'google-flow'):
            m = self.check(extra=[('a clip', 'animation', source, None, '')])
            self.assertFalse(m['ok'])
            self.assertIn('a clip', m['problems'][0])

    def test_a_free_plan_stops_the_video(self):
        m = self.check(ask=lambda p: dict(tier='free') if p.startswith('user') else None)
        self.assertTrue(any('paid ElevenLabs plan' in p for p in m['problems']))

    def test_the_owners_word_ends(self):
        self.assertFalse(licences.plan('2028-01-01', lambda p: None)[0])
        self.assertTrue(licences.plan('2028-01-01', lambda p: dict(tier='creator'))[0])

    def test_a_cloned_voice_needs_consent(self):
        ask = lambda p: dict(category='cloned') if p.startswith('voices') else dict(tier='creator')
        self.assertTrue(any('consent' in p for p in self.check(ask=ask)['problems']))
        self.assertEqual(licences.voice_ok('nobody-knows', lambda p: None), (False, 'unknown voice'))

    def test_old_licence_pages_stop_everything(self):
        self.assertIn('looked at again', self.check(today='2030-01-01')['problems'][0])


class Points(unittest.TestCase):
    M = dict(
        broken=False, seconds=100, lufs=-14, pictures=dict(prints=['0' * 16] * 10, twins=0, sharpness=2000),
        voice=dict(above=15, late=0), subtitles=dict(slowest=11, fastest=14, timed=1),
    )  # fmt: skip
    S = dict(lines=['x'] * 12)

    def test_full_points_and_the_weights(self):
        n, parts = score.score(self.S, dict(worst=0.3), self.M, verdict(10))
        self.assertEqual(n, 100)
        self.assertEqual({k: p['of'] for k, p in parts.items()}, config.settings()['quality']['weights'])
        self.assertEqual(sum(config.settings()['quality']['weights'].values()), 100)

    def test_without_a_reviewer_it_never_passes(self):
        n, _ = score.score(self.S, dict(worst=0), self.M, None)
        self.assertLess(n, config.settings()['quality']['pass_mark'])

    def test_a_verdict_must_be_complete(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'review.json'
            self.assertIsNone(review.load(f)[0])
            for change in (lambda v: v['must'].pop('age_fit'), lambda v: v['points']['value'].update(score=11), lambda v: v['points']['value'].update(why='')):  # fmt: skip
                v = verdict()
                change(v)
                f.write_text(json.dumps(v))
                self.assertIsNone(review.load(f)[0])
            f.write_text(json.dumps(verdict()))
            self.assertEqual(review.load(f)[1], [])

    def test_costs(self):
        s = config.story(ANY)
        self.assertGreater(costs.estimate(s)['elevenlabs_credits'], 100)
        reg = {
            'a': dict(first_seen='2027-01-02', cost=dict(elevenlabs_credits=5)),
            'b': dict(first_seen='2026-12-02', cost=dict(elevenlabs_credits=9)),
        }
        self.assertEqual(costs.month(reg, '2027-01-30'), 5)


SIZE, SHOTS, LONG = (360, 640), 7, 3.6


def make(d, late=0.0, music=0.02, blur=0, black=False, size=SIZE):
    """a small video: every shot a new picture, the "voice" is noise in every line, soft music under it"""
    rate, w, h = 16000, *size
    rng = np.random.default_rng(3)
    n = int(SHOTS * LONG * rate)
    t = np.arange(n) / rate
    x = music * np.sin(2 * np.pi * 440 * t) * 2
    lines, cuts = [], [i * LONG for i in range(SHOTS + 1)]
    for i in range(SHOTS):
        a, b = i * LONG + 0.4, (i + 1) * LONG - 0.5
        lines.append([a, b])
        k = slice(int((a + late) * rate), min(n, int((b + late) * rate)))
        x[k] += rng.normal(0, 0.16, len(t[k]))
    (d / 'a.raw').write_bytes((np.clip(x, -1, 1) * 32000).astype(np.int16).tobytes())
    for i in range(SHOTS):
        small = rng.integers(0, 256, (16, 9, 3), np.uint8).repeat(h // 16, 0).repeat(w // 9, 1)
        img = np.clip(small.astype(int) + rng.integers(-50, 50, small.shape), 0, 255).astype(np.uint8)
        (d / f'{i}.ppm').write_bytes(b'P6 %d %d 255\n' % (w, h) + (img * (not black)).astype(np.uint8).tobytes())
    sp.run(
        ['ffmpeg', '-v', 'error', '-y', '-framerate', str(1 / LONG), '-start_number', '0', '-i', d / '%d.ppm', '-f', 's16le', '-ar', str(rate), '-ac', '1',
         '-i', d / 'a.raw', '-vf', f'fps=10,gblur=sigma={blur}' if blur else 'fps=10', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-preset', 'ultrafast',
         '-c:a', 'aac', d / 'short.mp4'], check=True,
    )  # fmt: skip
    return lines, cuts


SOUNDS = dict(
    credits_this_run=900,
    sounds=[
        dict(file='a', kind='narration', library=False, sha='1', model='eleven_v3'),
        dict(file='b', kind='music', library=False, sha='2', model='music_v2_5'),
    ],
)


class Sound(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        for m in (
            mock.patch.object(config, 'HISTORY', self.d / 'history'),
            mock.patch.object(audio, 'USED', []),
            mock.patch.object(audio, 'SPENT', [0]),
        ):
            m.start()
            self.addCleanup(m.stop)

    def test_no_prompt_asks_for_existing_music(self):
        for bad in (
            'a tune in the style of Ilaiyaraaja',
            'the theme from the movie',
            'sounds like a famous song',
            'RRR background',
        ):
            self.assertTrue(audio.allowed(bad), bad)
        c = config.settings()['audio']
        for good in [*c['moods'], *c['moods_wide'], 'A wooden door closing gently', 'Rain on a tin roof']:
            self.assertIsNone(audio.allowed(good), good)
        for s in config.stories():
            self.assertFalse([p for p in gate.check_script(s, {})['problems'] if 'existing music' in p], s['id'])
        with self.assertRaises(SystemExit):
            audio.before('music', dict(prompt='like the song by a star, in the style of X', music_length_ms=30000))

    def test_every_story_has_its_own_music(self):
        self.assertEqual(audio.music_of(dict(music=' calm  flute '), 'a'), 'calm flute')
        self.assertEqual(audio.music_of({}, 'a'), audio.music_of({}, 'a'))
        self.assertGreater(len({audio.music_of({}, f's{i}') for i in range(40)}), 4)

    def test_a_run_that_spends_too_much_is_stopped(self):
        body = dict(text='x' * 900, model_id='eleven_v3')
        f = self.d / 'k'
        f.write_bytes(b'x')
        with mock.patch.dict(os.environ, AUDIO_CREDITS='1000'):
            audio.before('text-to-speech/v/x', body)
            audio.paid(f, 'text-to-speech/v/x', body, {'Character-Cost': '900', 'Request-Id': 'r1'})
            with self.assertRaises(SystemExit):
                audio.before('text-to-speech/v/x', body)
        self.assertEqual(audio.SPENT, [900])

    def test_the_registry_knows_where_every_sound_comes_from(self):
        f = self.d / 'k'
        f.write_bytes(b'x')
        audio.paid(f, 'music', dict(prompt='calm', model_id='music_v2_5', music_length_ms=30000), {'song-id': 's1'})
        audio.used(f, 'music')
        audio.used(f, 'music')
        audio.save(self.d, 'story1')
        for _ in range(2):  # made again: its lines are replaced, not doubled
            audio.remember(audio.load(self.d), 'story1', 'abc', True, '2027-01-05')
        rows = audio.registry()
        self.assertEqual(len(rows), 1)
        want = dict(
            file='k',
            video='story1',
            kind='music',
            model='music_v2_5',
            commercial_use=True,
            generation_id='s1',
            credits=450,
        )
        self.assertEqual({k: rows[0][k] for k in want}, want)
        self.assertTrue(rows[0]['made'])
        self.assertEqual(audio.month(rows[0]['made']), 450)

    def test_music_is_never_heard_twice_and_library_sounds_rest(self):
        old = [dict(video='old', sha='2', kind='music', file='b', library=False)]
        self.assertIn('already heard in old', audio.examine(SOUNDS, 'new', old)[0][0])
        self.assertEqual(audio.examine(SOUNDS, 'old', old)[0], [])  # the same video made again
        n = config.settings()['audio']['reuse_most']
        old = [dict(video=f'v{i}', sha='r', kind='sound effect', file='rain.mp3', library=True) for i in range(n)]
        found = dict(sounds=[*SOUNDS['sounds'], dict(file='rain.mp3', kind='sound effect', library=True, sha='r')])
        self.assertEqual(audio.examine(found, 'new', old)[0], [])
        self.assertIn('rain.mp3', audio.examine(found, 'new', old)[1][0])
        self.assertEqual(audio.tired(old), ['rain.mp3'])
        fixed = dict(sounds=[*SOUNDS['sounds'], dict(file='hello', kind='fixed line', library=True, sha='h')])
        old = [dict(video=f'v{i}', sha='h', kind='fixed line', file='hello', library=True) for i in range(9)]
        self.assertEqual(audio.examine(fixed, 'new', old), ([], []))

    def test_a_small_phrase_may_come_back_but_not_a_narration(self):
        said = [dict(file=str(i), sha=f's{i}', kind='narration', model='eleven_v3', library=False) for i in range(20)]
        found = dict(sounds=[*(r for r in SOUNDS['sounds'] if r['kind'] != 'narration'), *said])
        old = lambda n: [dict(r, video='old') for r in said[:n]]
        self.assertEqual(audio.examine(found, 'new', old(1))[0], [])
        self.assertIn('already heard in old', audio.examine(found, 'new', old(5))[0][0])

    def test_an_unknown_model_stops_the_video(self):
        s = copy.deepcopy(SOUNDS)
        s['sounds'][1]['model'] = 'some_beta_model'
        self.assertIn('some_beta_model', audio.examine(s, 'n', [])[0][0])

    def test_loud_music_is_turned_down_and_quiet_music_left_alone(self):
        r = np.random.default_rng(1)
        voice = r.normal(0, 0.1, 80000)
        k = audio.balance(voice, r.normal(0, 0.2, 80000), 8000, 14)
        self.assertAlmostEqual(20 * np.log10(0.1 / (0.2 * k)), 14, 0)
        self.assertEqual(audio.balance(voice, r.normal(0, 0.001, 80000), 8000, 14), 1)
        self.assertEqual(audio.balance(voice, np.zeros(80000), 8000, 14), 1)

    def test_telugu_spelling_with_and_without_a_space_is_the_same(self):
        self.assertEqual(audio.alike('ఫోన్ లో ఛార్జింగ్', 'ఫోన్‌లో ఛార్జింగ్!'), 1)
        self.assertGreater(audio.alike('comment లో చెప్పండి.', 'కామెంట్‌లో చెప్పండి!'), 0.9)
        self.assertLess(audio.alike('boss వేరే మాటలు ఇక్కడ', 'రేపు ఉదయం మీ బాస్ ఫోన్ చేసి'), 0.6)
        self.assertLess(audio.alike('వేరే మాట', 'ఫోన్‌లో ఛార్జింగ్ అయిపోయింది'), 0.5)

    def test_only_some_seconds_are_listened_to_and_the_hook_always(self):
        t = dict(text=['అ' * 40] * 10, lines=[[i * 5, i * 5 + 4] for i in range(10)], words=[[1]] * 9 + [None])
        self.assertEqual(audio.riskiest(t, 12), [0, 1, 9])


class Video(unittest.TestCase):
    """the whole gate on a real file"""

    @classmethod
    def setUpClass(cls):
        cls.conf = copy.deepcopy(config.settings())
        cls.conf['formats']['daily'] = dict(size=list(SIZE), seconds=[20, 40])
        cls.story = config.story(ANY)
        words = ('ఈ చలిలో మీ ఫోన్ బ్యాటరీ త్వరగా', 'అయిపోతోందా చెప్పండి')
        cls.lines = [f'{words[0]} {i} {words[1]}' for i in range(SHOTS)]
        cls.story |= dict(
            id='new',
            title='zz',
            topic='q',
            source='Original story',
            sources=['A page - https://a.example/1'],
            telling=None,
            own=cls.lines,
            lines=cls.lines,
            english=['e'],
            scenes=['s'],
        )

    def gate(
        self,
        change=None,
        points=9,
        judged=True,
        no=(),
        dry=False,
        meta=None,
        sounds=SOUNDS,
        hear=None,
        who='individual',
        **k,
    ):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            lines, cuts = make(d, **k)
            word = lambda a, b: [
                [a + (b - a) * j / 9, a + (b - a) * (j + 1) / 9] for j in range(len(self.lines[0].split()))
            ]
            t = dict(text=list(self.lines), lines=lines, words=[word(*x) for x in lines], cuts=cuts)
            if change:
                change(t)
            (d / 'timing.json').write_text(json.dumps(t))
            (d / 'meta.json').write_text(json.dumps(meta or dict(title='t')))
            if sounds is not None:
                (d / 'audio.json').write_text(json.dumps(sounds))
            if judged:
                (d / 'review.json').write_text(json.dumps(verdict(points, **dict.fromkeys(no, 1))))
            with (
                mock.patch.object(config, 'settings', lambda: self.conf),
                mock.patch.object(config, 'story', lambda sid: self.story),
                mock.patch.object(config, 'story_file', lambda sid: config.folder() / f'{ANY}.yaml'),
                mock.patch.object(config, 'HISTORY', d / 'history'),
                mock.patch.dict(os.environ, {self.conf['voices']['main'][0]: 'v'}),
            ):
                law = copy.deepcopy(config.licences())
                law['elevenlabs']['used_by'] = who
                with mock.patch.object(config, 'licences', lambda: law):
                    said = lambda data, model: hear or self.lines[self.asked.append(1) or self.pick(len(self.asked))]
                    self.asked = []
                    r = gate.examine('new', d / 'short.mp4', d, reg={}, ask=lambda p: None, dry=dry, listen=said)
                gate.text(r)
            self.assertTrue((d / gate.REPORT).is_file() and (d / gate.MANIFEST).is_file())
            return r

    def pick(self, n):
        return min(n - 1, SHOTS - 1)

    def test_no_sound_list_or_no_music_stops_it(self):
        for s in (None, dict(credits_this_run=0, sounds=[SOUNDS['sounds'][0]])):
            r = self.gate(sounds=s)
            self.assertEqual(r['decision'], 'rejected')
            self.assertTrue(r['hard']['audio'])

    def test_it_waits_until_the_owner_says_who_uses_elevenlabs(self):
        r = self.gate(who='unknown')
        self.assertEqual((r['decision'], r['open']), ('manual_review', [licences.UNKNOWN_USER]))
        self.assertEqual(self.gate(who='company')['decision'], 'rejected')  # the plan is not known to be big enough

    def test_mispronounced_lines_wait_for_the_owner(self):
        r = self.gate(hear='పూర్తిగా వేరే మాటలు వినిపించాయి ఇక్కడ')
        self.assertEqual(r['decision'], 'manual_review')
        self.assertTrue(any('mispronounced' in x for x in r['open']))

    def test_a_good_video_is_approved(self):
        r = self.gate()
        self.assertEqual((r['decision'], gate.reasons(r)), ('approved', []))
        self.assertLess(abs(r['measured']['voice']['late']), 0.1)
        self.assertTrue(gate.allowed(r, 'sha256:' + r['video_sha256'])[0])
        self.assertFalse(gate.allowed(r, 'sha256:other')[0])

    def test_near_misses_go_out_by_the_standing_yes(self):
        r = dict(decision='manual_review', dry_run=False, open=[], hard=dict(file=[]), score=77.4)
        self.assertTrue(gate.standing(r, {'must': 1}))
        for change in (
            dict(score=74.9),
            dict(open=['x']),
            dict(hard=dict(file=['x'])),
            dict(dry_run=True),
            dict(decision='rejected'),
        ):
            self.assertFalse(gate.standing(r | change, {'must': 1}), change)
        self.assertFalse(gate.standing(r, None))  # nobody judged it

    def test_the_strict_reader_makes_a_work_list(self):
        good = dict(ok=True, why='w')
        d = dict(must=dict.fromkeys(review.MUST, good), points=dict.fromkeys(review.POINTS, dict(score=8, why='w')))
        self.assertEqual(review.weak(d), [])
        d['points'] = d['points'] | dict(value=dict(score=7, why='line 9 says no how'))
        d['must'] = d['must'] | dict(facts_supported=dict(ok=False, why='no source'))
        self.assertEqual(len(review.weak(d)), 2)
        self.assertIn('line 9', review.weak(d)[1])

    def test_a_low_score_or_no_verdict_waits_for_the_owner(self):
        self.assertEqual(self.gate(points=5)['decision'], 'manual_review')
        r = self.gate(judged=False)
        self.assertEqual(r['decision'], 'manual_review')
        self.assertFalse(gate.allowed(r, r['video_sha256'])[0])

    def test_no_score_outweighs_a_hard_check(self):
        r = self.gate(points=10, no=['facts_supported'])
        self.assertGreaterEqual(r['score'], r['pass_mark'])
        self.assertEqual(r['decision'], 'rejected')
        with self.assertRaises(SystemExit):
            gate.approve(r, 'me', 'it is good enough for me')

    def rejected(self, word, **k):
        r = self.gate(**k)
        self.assertEqual(r['decision'], 'rejected')
        self.assertTrue(any(word in x for x in r['hard']['file']), r['hard'])

    def test_voice_beside_its_picture(self):
        self.rejected('away from its picture', late=0.8)

    def test_music_over_the_voice(self):
        self.rejected('music covers', music=0.4)

    def test_blurred(self):
        self.rejected('blurred', blur=14)

    def test_black(self):
        self.rejected('black', black=True)

    def test_wrong_size(self):
        self.rejected('instead of', size=(180, 320))

    def test_a_missing_line(self):
        self.rejected('not the lines of the script', change=lambda t: t['text'].__setitem__(2, 'వేరే మాట'))

    def test_no_narration(self):
        self.rejected('no narration', meta=dict(title='t', narrated=False))


class Publishing(unittest.TestCase):
    R = dict(story='s', title='t', score=80, pass_mark=85, decision='manual_review', hard=dict(file=[]), open=[], video_sha256='ab')  # fmt: skip

    def test_without_a_report_only_older_videos_go_out(self):
        self.assertTrue(gate.allowed(None, 'sha256:ab', True)[0])
        self.assertFalse(gate.allowed(None, 'sha256:ab')[0])
        self.assertFalse(gate.allowed(self.R, 'sha256:ab', True)[0])  # held stays held
        self.assertFalse(gate.allowed(self.R | dict(decision='approved', dry_run=True), 'sha256:ab')[0])

    def test_the_owners_yes_needs_a_reason_and_counts_for_this_file_only(self):
        with self.assertRaises(SystemExit):
            gate.approve(self.R, 'me', 'ok')
        r = gate.approve(self.R, 'me', 'the pictures are fine')
        self.assertTrue(gate.allowed(r, 'sha256:ab')[0])
        self.assertFalse(gate.allowed(r, 'sha256:cd')[0])

    def test_held_approved_held_again(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(config, 'HISTORY', Path(d)):

            def add(n, at):
                with open(Path(d) / n, 'a') as f:
                    f.write(json.dumps(dict(story='s', at=at, who='me', why='x')) + '\n')

            self.assertIsNone(gate.approval('s'))
            add('manual_review.jsonl', '2027-01-01T00:00:00Z')
            self.assertIsNone(gate.approval('s'))
            add('approvals.jsonl', '2027-01-02T00:00:00Z')
            self.assertEqual(gate.approval('s')['who'], 'me')
            add('manual_review.jsonl', '2027-01-03T00:00:00Z')
            self.assertIsNone(gate.approval('s'))

    def test_approve_command_leaves_a_note(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(config, 'HISTORY', Path(d) / 'h'):
            f = Path(d) / 'r.json'
            f.write_text(json.dumps(self.R))
            self.assertEqual(cli.main('allowed', str(f), 'sha256:ab', 'no'), 3)
            cli.main('approve', str(f), 'me', 'looks good to me')
            self.assertEqual(cli.main('allowed', str(f), 'sha256:ab', 'no'), 0)
            self.assertEqual(json.loads((Path(d) / 'h/approvals.jsonl').read_text())['story'], 's')

    def test_the_publishers_still_send_the_labels(self):
        self.assertEqual(gate.disclosure({}, {}), [])
        s = copy.deepcopy(config.settings())
        s['disclosure'][0]['must_have'] = 'nobody wrote this'
        with mock.patch.object(config, 'settings', lambda: s):
            self.assertEqual(gate.disclosure({}, {}), [s['disclosure'][0]['why']])


class Guard(unittest.TestCase):
    def test_only_the_story_may_change(self):
        with tempfile.TemporaryDirectory() as d:
            d, folder = Path(d), config.settings()['stories']
            git = lambda *a: sp.run(['git', '-C', str(d), '-c', 'user.name=a', '-c', 'user.email=a@b', *a], check=True, capture_output=True)  # fmt: skip
            git('init', '-q')
            (d / folder).mkdir(parents=True)
            (d / 'publish.py').write_text('safe')
            git('add', '.')
            git('commit', '-qm', 'x')
            (d / 'publish.py').write_text('changed')
            (d / 'evil.py').write_text('new')
            (d / 'out').mkdir()
            (d / 'out/report.md').write_text('kept')
            (d / folder / 'new.yaml').write_text('story')
            with mock.patch.object(config, 'ROOT', d):
                self.assertEqual(guard.clean('new', tracked=True), ['publish.py'])
                self.assertEqual(guard.clean('new'), ['evil.py'])
            self.assertEqual((d / 'publish.py').read_text(), 'safe')
            self.assertFalse((d / 'evil.py').exists())
            self.assertTrue((d / folder / 'new.yaml').exists() and (d / 'out/report.md').exists())


class Keys(unittest.TestCase):
    def test_keys_are_found_and_never_shown(self):
        fake = 'sk_' + 'a1' * 24  # not a real key
        self.assertEqual(secrets.look(f'KEY={fake}'), ['ElevenLabs key'])
        self.assertEqual(secrets.look('ghp_' + 'A' * 36), ['GitHub token'])
        self.assertEqual(secrets.look('a normal line about sk_ and tokens'), [])

    def test_no_keys_in_the_files(self):
        self.assertEqual(secrets.files(), [])


class Numbers(unittest.TestCase):
    def test_instagram_with_and_without_insights(self):
        def fetch(url):
            if '/insights' in url:
                if 'two' in url:
                    raise urllib.error.HTTPError(url, 403, 'no', {}, None)
                return dict(data=[dict(name='views', values=[dict(value=70)])])
            return dict(data=[dict(id='one', permalink='https://i/1/', like_count=3), dict(id='two', permalink='https://i/2/')])  # fmt: skip

        out, notes = analytics.from_instagram('secret-token', '9', fetch)
        self.assertEqual((out['one']['views'], out['https://i/1']['likes']), (70, 3))
        self.assertEqual(len(notes), 1)
        self.assertNotIn('secret-token', notes[0])

    def test_youtube_without_the_analytics_permission_still_counts_views(self):
        class Api:
            def call(self, *a, **k):
                return dict(items=[dict(id='v', statistics=dict(viewCount='12'))])

            def http(self, *a, **k):
                raise RuntimeError('HTTP 403')

        out, notes = analytics.from_youtube(Api(), ['v'], '2027-01-01')
        self.assertEqual(out['v']['views'], 12)
        self.assertIn('yt-analytics.readonly', notes[0])

    def test_links(self):
        self.assertEqual(analytics.video_id('https://youtube.com/shorts/abcdefghijk'), 'abcdefghijk')
        self.assertIsNone(analytics.video_id('uploading'))


class Brief(unittest.TestCase):
    def test_the_writer_gets_only_free_ways_of_telling(self):
        ways = list(config.settings()['originality']['tellings'])
        reg = {k: r | dict(first_seen='2026-01-01', telling=None) for k, r in REG.items()}
        reg[ANY] |= dict(first_seen='2027-01-01', telling=ways[0])
        t = brief.make(reg)
        self.assertNotIn(f'`{ways[0]}`', t)
        self.assertIn(f'`{ways[1]}`', t)
        self.assertIn(REG[ANY]['title'], t)


class Pictures(unittest.TestCase):
    def test_the_same_picture_a_little_brighter_is_recognised(self):
        x = np.random.default_rng(1).integers(0, 200, (480, 270), np.uint8).astype(np.uint8)
        x = np.sort(x.reshape(48, 10, 27, 10).mean((1, 3)), 1).repeat(10, 0).repeat(10, 1)
        y = np.random.default_rng(2).integers(0, 200, (480, 270))
        self.assertLessEqual(media.distance(media.fingerprint(x), media.fingerprint(x * 1.1 + 5)), 3)
        self.assertGreater(media.distance(media.fingerprint(x), media.fingerprint(y)), 5)


if __name__ == '__main__':
    unittest.main()
