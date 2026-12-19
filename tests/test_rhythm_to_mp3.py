import tempfile
import unittest
import wave
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import rhythm_to_mp3 as rhythm


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.wav = self.folder / 'practice.wav'
        self.mp3 = str(self.folder / 'practice.mp3')

    def test_musicxml_round_trip(self):
        path = self.folder / 'practice.musicxml'
        events = [(False, 1, 0), (False, 0.5, 1), (True, 0.25, None),
                  (False, 0.125, 1), (True, 0.125, None)]
        rhythm.pats_to_musicxml([('1', events, [len(events)])], path)
        score = ET.parse(path)
        self.assertEqual(score.findtext('.//divisions'), '8')
        self.assertEqual([d.text for d in score.iter('duration')], ['8', '4', '2', '1', '1'])
        self.assertEqual(rhythm.parse_musicxml(path), [('1', events)])

    def test_legacy_fractional_duration(self):
        path = self.folder / 'old.musicxml'
        path.write_text('<score-partwise><part><measure><attributes><divisions>4</divisions>'
                        '</attributes><note><duration>0.5</duration></note>'
                        '</measure></part></score-partwise>', encoding='utf-8')
        self.assertEqual(rhythm.parse_musicxml(path), [('1', [(False, 0.125, None)])])

    def test_mp3_preserves_existing_wav_and_cleans_up(self):
        self.wav.write_bytes(b'original')
        with patch.object(rhythm, 'to_mp3', return_value=True) as encode:
            rhythm.write_audio(self.mp3, [0.0])
        self.assertEqual(self.wav.read_bytes(), b'original')
        self.assertFalse(Path(encode.call_args.args[0]).exists())

    def test_encoder_error_cleans_up_and_preserves_original(self):
        self.wav.write_bytes(b'original')
        with patch.object(rhythm, 'to_mp3', side_effect=OSError) as encode:
            with self.assertRaises(OSError):
                rhythm.write_audio(self.mp3, [0.0])
        self.assertEqual(self.wav.read_bytes(), b'original')
        self.assertFalse(Path(encode.call_args.args[0]).exists())

    def test_missing_encoder_uses_next_free_name(self):
        with patch.object(rhythm, 'to_mp3', return_value=False):
            for name in ('practice.wav', 'practice_1.wav', 'practice_2.wav'):
                rhythm.write_audio(self.mp3, [0.0, 0.5])
                path = self.folder / name
                with wave.open(str(path)) as wav:
                    self.assertEqual(wav.getnframes(), 2)
                path.write_bytes(b'keep')
        for path in self.folder.glob('*.wav'):
            self.assertEqual(path.read_bytes(), b'keep')

    def test_explicit_wav_skips_encoder(self):
        with patch.object(rhythm, 'to_mp3') as encode:
            rhythm.write_audio(str(self.wav), [0.0])
        encode.assert_not_called()
        with wave.open(str(self.wav)) as wav:
            self.assertEqual(wav.getnframes(), 1)


if __name__ == '__main__':
    unittest.main()
