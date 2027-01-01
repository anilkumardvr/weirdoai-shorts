"""A story whose voice is recorded already asks for no new credits."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from meeku import voice


class Recorded(unittest.TestCase):
    def test_a_kept_recording_costs_nothing(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(voice, 'CACHE', Path(d)):
            with mock.patch.dict(os.environ, ELEVENLABS_VOICE_ID='v', MEEKU_VOICE_ID=''):
                self.assertFalse(voice.recorded('ఒక కొత్త మాట'))
                voice.place('ఒక కొత్త మాట')[2].write_bytes(b'x')
                self.assertTrue(voice.recorded('ఒక కొత్త మాట'))
                self.assertFalse(voice.recorded('వేరే మాట'))


if __name__ == '__main__':
    unittest.main()
