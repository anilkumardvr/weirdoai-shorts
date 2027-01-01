"""The week of short and long videos in turn (length_test.txt): its rules, its short goodbye, and that no other video changes."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = """
import json, sys
sys.path.insert(0, 'meeku')
import make as m
x, t, at = m.short_goodbye() if m.TEST else ([], [], 0)
print(json.dumps(dict(test=m.TEST, full=m.FULL, cta=m.CTA, whole=m.GOODBYE, seconds=len(x) / m.SR, words=len(t), at=at)))
"""


class LengthTest(unittest.TestCase):
    def look(self, story):
        """make.py for this story id; the file is only there during the test"""
        f = ROOT / f'meeku/stories/{story}.yaml'
        new = not f.is_file()
        if new:
            f.write_bytes((ROOT / 'meeku/example.yaml').read_bytes())
        try:
            env = {**os.environ, 'STORY': story, 'MEEKU_VOICE_ID': 'x'}
            # the recorded goodbye is found by voice and text: here it is always that one recording
            code = CODE.replace(
                'import make as m',
                "import make as m\nm.speech.speak = lambda line: next(m.TALK.glob('*.json')).read_bytes()",
            )
            out = subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=env, capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            return json.loads(out.stdout)
        finally:
            if new:
                f.unlink()

    def test_short_and_long(self):
        f = ROOT / 'length_test.txt'
        rows = f.read_text(encoding='utf-8').splitlines() if f.is_file() else []
        for story, kind in (('2027-01-05', 'short'), ('2027-01-06', 'long')):
            if f'{story} | {kind}' not in rows:
                continue  # the owner may take lines out at any time
            d = self.look(story)
            self.assertEqual((d['test'], d['full']), (kind, kind == 'long'))
            self.assertTrue(d['whole'].endswith(d['cta']))
            self.assertEqual(d['words'], len(d['cta'].split()))
            self.assertTrue(2.5 < d['seconds'] < 3.5, d)

    def test_other_videos_stay_as_they_are(self):
        for story in ('2027-01-05-m2', '2027-01-04', 'ai-series-02'):
            d = self.look(story)
            self.assertEqual((d['test'], d['cta']), ('', d['whole']))


if __name__ == '__main__':
    unittest.main()
