import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ci'))
from looked_up import lookups


def use(i, name):
    return {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'id': i, 'name': name}]}}


def back(i, bad=False):
    return {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': i, 'is_error': bad}]}}


class LookedUp(unittest.TestCase):
    def test_counts_only_web_lookups_that_worked(self):
        log = [
            use('a', 'Read'),
            back('a'),
            use('b', 'WebFetch'),
            back('b'),
            use('c', 'WebSearch'),
            back('c'),
            use('d', 'WebFetch'),
            back('d', True),
            {'type': 'result', 'result': 'x'},
        ]
        self.assertEqual(lookups(log), 2)

    def test_nothing(self):
        self.assertEqual(lookups([{'type': 'user', 'message': {'content': 'hi'}}]), 0)


if __name__ == '__main__':
    unittest.main()
