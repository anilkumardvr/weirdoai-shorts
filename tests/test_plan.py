"""plan.txt: dated topics are used on their day, and other days still go to Claude."""

import datetime
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'ci'))
import next_topic
import yaml


class Plan(unittest.TestCase):
    def pick(self, day, used=(), **env):
        class Clock(datetime.datetime):
            @classmethod
            def now(cls, tz=None):
                return cls.fromisoformat(day + 'T00:20:00+00:00')

        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'out'
            e = {'TOPIC_MODE': 'trending', 'IN_TOPIC': '', 'IN_STYLE': 'auto', 'GITHUB_OUTPUT': str(out), **env}
            with (
                mock.patch.dict(os.environ, e),
                mock.patch.object(next_topic, 'done', lambda: set(used)),
                mock.patch.object(next_topic.datetime, 'datetime', Clock),
            ):
                next_topic.main()
            return dict(ln.split('=', 1) for ln in out.read_text(encoding='utf-8').splitlines())

    def test_every_line_is_valid(self):
        pillars = str(yaml.safe_load((ROOT / 'config/brand.yaml').read_text(encoding='utf-8')))
        days = []
        for ln in (ROOT / 'plan.txt').read_text(encoding='utf-8').splitlines():
            if not ln.strip() or ln.startswith('#'):
                continue
            day, topic, question, pillar = [x.strip() for x in ln.split('|')]
            datetime.date.fromisoformat(day.removesuffix(' evening'))
            self.assertTrue(topic and question)
            self.assertIn(pillar, pillars)
            days.append(day)
        self.assertEqual(len(days), len(set(days)))

    def test_choice(self):
        with mock.patch.object(
            next_topic, 'planned', lambda d: ('Planned?', 'ప్రశ్న?', 'Human Body') if d == '2030-01-01' else None
        ):
            p = self.pick('2030-01-01')
            self.assertEqual(
                (p['topic'], p['question'], p['pillar'], p['backup']), ('Planned?', 'ప్రశ్న?', 'Human Body', '')
            )
            self.assertEqual(self.pick('2030-01-02')['topic'], 'AUTO')
            self.assertEqual(self.pick('2030-01-01', used=['planned?'])['topic'], 'AUTO')
            mine = self.pick('2030-01-01', IN_TOPIC='Mine')
            self.assertEqual((mine['topic'], mine['question']), ('Mine', ''))


if __name__ == '__main__':
    unittest.main()
