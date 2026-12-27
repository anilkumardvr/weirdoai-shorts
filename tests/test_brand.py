"""Branding, metadata and Telugu-font tests. Run: python -m unittest discover -s tests -v"""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'ci'))
import brand  # noqa: E402
import finalize_meta

OLD_BRAND = re.compile(r'w[e]ird[o0]|telugu\s+h[o]st|' + 'వీ' + 'ర్డో', re.I)  # written so this line doesn't match itself
BUILD = ROOT / '.claude/skills/faceless-shorts/styles/ai-animation/example/tools/build.py'


def repo_files():
    out = subprocess.run(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=ROOT, capture_output=True, text=True
    ).stdout.split()
    return [ROOT / f for f in out if (ROOT / f).is_file()]


def sample_meta():
    return {
        'topic': 'Why octopuses have three hearts',
        'style': 'ai-animation',
        'pillar': 'Amazing Facts',
        'title': 'ఆక్టోపస్‌కు మూడు గుండెలు! | Why Octopuses Have 3 Hearts 🐙',
        'intro': 'ఆక్టోపస్‌కు మూడు గుండెలు, నీలం రక్తం ఉంటాయి.\nOctopuses have three hearts and blue blood.',
        'topic_tags': ['octopus', 'octopus hearts', 'blue blood', 'Telugu Facts'],
        'sources': ['Smithsonian Ocean: Octopus - https://ocean.si.edu'],
        'script': [{'te': 'మీకు తెలుసా?', 'en': 'Did you know?'}],
    }


class Brand(unittest.TestCase):
    def setUp(self):
        self.B = brand.load()

    def test_required_keys(self):
        for k in (
            'name',
            'name_latin',
            'handle',
            'url',
            'tagline',
            'colors',
            'script',
            'pillars',
            'metadata',
            'video',
            'fonts',
        ):
            self.assertIn(k, self.B)
        self.assertTrue(self.B['handle'].startswith('@'))
        self.assertTrue(self.B['url'].endswith(self.B['handle']))

    def test_colours_are_hex(self):
        for k, v in self.B['colors'].items():
            self.assertRegex(v, r'^#[0-9A-Fa-f]{6}$', k)

    def test_assets_exist(self):
        from PIL import Image

        for key, size in (('watermark', (600, 540)), ('logo', (800, 800))):
            f = ROOT / self.B['video'][key]
            self.assertTrue(f.exists(), f)
            self.assertEqual(Image.open(f).size, size, f)
        self.assertEqual(Image.open(ROOT / self.B['video']['watermark']).mode, 'RGBA')

    def test_fonts_bundled(self):
        out = subprocess.run(
            ['fc-scan', '--format', '%{family}\n', str(ROOT / self.B['fonts']['dir'])], capture_output=True, text=True
        ).stdout
        for k in ('caption', 'telugu', 'telugu_display'):
            self.assertIn(self.B['fonts'][k], out, k)

    def test_goodbye_asks_to_follow_the_channel(self):
        for c in self.B['script']['cta_examples']:
            self.assertIn('ఛానల్', c)
            self.assertIn('ఫాలో', c)


class NoOldBrand(unittest.TestCase):
    def test_no_old_brand_anywhere(self):
        hits = []
        for f in repo_files():
            if f.suffix in ('.ttf', '.otf', '.png', '.jpg', '.mp4', '.wav'):
                continue
            if OLD_BRAND.search(str(f.relative_to(ROOT))):
                hits.append(str(f))
            for n, line in enumerate(f.read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
                line = line.replace(
                    'anilkumardvr/weirdoai-shorts', ''
                )  # the address of this repository keeps its old name
                if OLD_BRAND.search(line):
                    hits.append(f'{f.relative_to(ROOT)}:{n}')
        self.assertEqual(hits, [], 'old brand strings left')

    def test_handle_only_in_config_and_readme(self):
        handle = brand.load()['handle'].lstrip('@')
        bad = [
            str(f.relative_to(ROOT))
            for f in repo_files()
            if f.suffix in ('.py', '.yml', '.json', '.sh', '.js')
            and f.name != 'brand.yaml'
            and handle in f.read_text(encoding='utf-8', errors='ignore')
            and 'tests' not in f.parts
        ]
        self.assertEqual(bad, [], 'hard-coded handle outside config/brand.yaml')


class Metadata(unittest.TestCase):
    def test_description_and_tags(self):
        B = brand.load()
        M, warn = finalize_meta.build(sample_meta(), B)
        self.assertEqual(warn, [])
        d = M['description']
        self.assertTrue(d.startswith('మీకు తెలుసా? 🤔\n'))
        self.assertIn('👍 Like | 💬 Comment | 🔔 Subscribe', d)
        self.assertIn('📚 Sources & References:\n• Smithsonian Ocean', d)
        self.assertIn(B['metadata']['visuals_ai'], d)
        self.assertTrue(d.endswith(' '.join(B['metadata']['hashtags'])))
        self.assertLess(len(M['title']), 100)
        self.assertLessEqual(finalize_meta.tag_chars(M['tags']), 500)
        self.assertEqual(M['tags'][:2], ['Meeku Telusa', 'మీకు తెలుసా'])
        self.assertEqual(len([t for t in M['tags'] if t.lower() == 'telugu facts']), 1)  # deduplicated
        self.assertEqual(M['playlists'], ['Amazing Facts', 'Shorts'])
        self.assertEqual(M['category_id'], '27')
        self.assertEqual(M['reminder'], 'AI/synthetic content disclosure: review on upload')

    def test_instagram_hashtags(self):
        import datetime

        ig = brand.load()['instagram']
        days = [datetime.date(2026, 12, 25) + datetime.timedelta(d) for d in range(3)]
        sets = [finalize_meta.ig_hashtags(ig, d) for d in days]
        for s in sets:
            self.assertEqual((len(s), len(set(s))), (5, 5))
            self.assertEqual(s[:3], ig['hashtags'])
        self.assertEqual(len({tuple(s) for s in sets}), 3)  # a different trending pair every day
        M, _ = finalize_meta.build(sample_meta(), brand.load())
        self.assertEqual(M['instagram_caption'].count('#'), 5)

    def test_unknown_pillar_falls_back(self):
        m = sample_meta()
        m['pillar'] = 'Cooking'
        M, warn = finalize_meta.build(m, brand.load())
        self.assertEqual(M['pillar'], 'Amazing Facts')
        self.assertTrue(warn)

    def test_metadata_txt_has_no_script(self):
        M, _ = finalize_meta.build(sample_meta(), brand.load())
        t = finalize_meta.text(M)
        self.assertIn('TITLE', t)
        self.assertIn('REMINDER', t)
        self.assertNotIn('Did you know?', t)  # the script line

    def test_missing_sources_fails(self):
        m = sample_meta()
        m['sources'] = []
        with self.assertRaises(SystemExit):
            finalize_meta.build(m, brand.load())


class Renderer(unittest.TestCase):
    def test_ass_colours_from_brand(self):
        sys.path.insert(0, str(BUILD.parent))
        import build

        self.assertEqual(build.ass_color('#FFD700'), '&H0000D7FF&')
        self.assertEqual(build.ass_color('#071426', 0x60), '&H60261407&')

    def test_telugu_renders(self):
        """libass shapes "మీకు తెలుసా" with the bundled font: non-empty, wider than a single glyph, no tofu boxes"""
        B = brand.load()
        with tempfile.TemporaryDirectory() as d:
            ass = Path(d) / 't.ass'
            png = Path(d) / 't.png'
            ass.write_text(
                f"""[Script Info]
ScriptType: v4.00+
PlayResX: 800
PlayResY: 200

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: T,{B['fonts']['telugu']},90,&H00FFFFFF&,&H00FFFFFF&,&H00000000&,&H00000000&,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:01.00,T,,0,0,0,,{{\\pos(400,100)}}{B['name']}
""",
                encoding='utf-8',
            )
            r = subprocess.run(
                [
                    'ffmpeg',
                    '-v',
                    'error',
                    '-y',
                    '-f',
                    'lavfi',
                    '-i',
                    'color=c=black:s=800x200:d=1',
                    '-vf',
                    f'ass={ass}:fontsdir={ROOT / B["fonts"]["dir"]}:shaping=complex',
                    '-frames:v',
                    '1',
                    str(png),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            from PIL import Image

            im = Image.open(png).convert('L')
            bbox = im.point(lambda v: 255 if v > 128 else 0).getbbox()
            self.assertIsNotNone(bbox)
            self.assertGreater(bbox[2] - bbox[0], 250)


class Doodles(unittest.TestCase):
    def test_doodles_resolve(self):
        """emoji and icon names map to bundled transparent PNGs; unknown ones are skipped"""
        sys.path.insert(0, str(BUILD.parent))
        import build

        with tempfile.TemporaryDirectory() as d:
            P = Path(d)
            (P / 'brand').mkdir()
            (P / 'brand/doodles').symlink_to(ROOT / 'assets/doodles')
            for k in ('💡', '❤️', 'bulb', 'icon:question', '🚀'):
                self.assertIsNotNone(build.doodle_file(P, k), k)
            self.assertIsNone(build.doodle_file(P, 'no-such-icon'))
            S = {'lines': [{'doodle': '💡'}, {'doodle': ['question', 'arrow']}, {}]}
            L = [{'start': 0, 'end': 2}, {'start': 2, 'end': 4}, {'start': 4, 'end': 6}]
            inp, steps = build.doodle_overlays(P, S, L, 6.0, 5)
            self.assertEqual(len(steps), 3)
            self.assertEqual(inp.count('-i'), 3)
            self.assertIn('[5:v]', steps[0][0])
            self.assertIn('[7:v]', steps[2][0])

    def test_icon_names_match_files(self):
        sys.path.insert(0, str(BUILD.parent))
        import build

        for n in build.DOODLE_ICONS:
            self.assertTrue((ROOT / f'assets/doodles/icons/{n}.png').exists(), n)


class Topics(unittest.TestCase):
    def test_topic_pillars_are_valid(self):
        import next_topic

        pillars = brand.load()['pillars']
        for t, s, p in next_topic.entries():
            if p:
                self.assertIn(p, pillars, t)


if __name__ == '__main__':
    unittest.main()
