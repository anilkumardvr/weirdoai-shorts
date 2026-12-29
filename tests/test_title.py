"""The big opening title never breaks into a second line that is printed over the next one."""

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = """
import re, sys
sys.path.insert(0, 'meeku')
import make
from PIL import ImageFont
for t in ['పెదాలు పగిలాయా? 4 పనులు!', 'అలవాటు నిలవాలంటే 4 చిట్కాలు!', 'ఏఐ బాస్‌కి 950 ఎకరాలు ఎందుకు?', 'చలిలో లేవాలంటే 3 అలవాట్లు!']:
    make.story['title'] = t
    s = make.hook(100, lambda n: 'FFFFFF')
    size = int(re.search(r'fs(\\d+)', s)[1])
    f = ImageFont.truetype('assets/fonts/Ramabhadra-Regular.ttf', 200)
    assert max(f.getlength(r) for r in make.lines2(t)) * size / 200 <= 960, t
    assert s.count('q2') == s.count('Dialogue'), t
"""


class Title(unittest.TestCase):
    def test_fits(self):
        env = os.environ | {'STORY': '2026-12-31'}
        r = subprocess.run([sys.executable, '-c', CODE], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])


if __name__ == '__main__':
    unittest.main()
