"""Small synthetic notation tests. No scans or external fixtures required."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

import rhythm_to_mp3 as rhythm


class RecognitionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_faint_staff_half_note_and_tied_buzz(self):
        # One faint line, a hollow note, two Zs and an arc over the gap.
        pixels = np.full((90, 300), 255, dtype=np.uint8)
        pixels[42, 10:290] = 155
        for x in (40, 150, 215):
            pixels[42:61, x] = 0
            pixels[36:42, x:x + 10] = 0
        pixels[38:41, 43:47] = 255
        for x in (40, 150):
            pixels[51:53, x - 3:x + 5] = 0
            pixels[56:58, x - 3:x + 5] = 0
        pixels[28:30, 55:145] = 0
        pixels[30:32, 50:56] = 0
        pixels[30:32, 145:151] = 0

        path = self.folder / 'exercise.png'
        Image.fromarray(pixels).save(path)
        patterns = rhythm.read_image(path, debug_path=self.folder / 'check.png')
        expected = [(False, 2, 0, 'z~'), (False, 1, 0, 'z'), (False, 1, 0)]
        self.assertEqual(patterns, [('1', expected, [3])])
        self.assertTrue((self.folder / 'check.png').is_file())

    def test_large_stems_scale_down(self):
        dark = np.zeros((120, 600), dtype=bool)
        dark[40, 10:590] = True
        dark[41:83, 40:560:30] = True
        self.assertEqual(rhythm._auto_zoom(dark, rhythm._find_systems(dark)), 0.5)

    def test_flag_and_beams(self):
        stem = np.zeros((24, 19), dtype=bool)
        stem[:19, 9] = True
        stem[5:14, 14] = True
        stem[12:17, 12:15] = True
        self.assertEqual(rhythm._read_stem(stem, 18), (1, False))
        # Even a noisy fourth stroke must not index a nonexistent duration.
        stem[:] = False
        stem[:23, 9] = True
        for beams in range(1, 5):
            row = 21 - 4 * (beams - 1)
            stem[row:row + 2, 9:] = True
            self.assertEqual(rhythm._read_stem(stem, 22), (min(beams, 3), False))

    def test_markings_survive_export_and_play_as_one_roll(self):
        events = [(False, 1, 1, 'z~'), (False, 2, 1, 'z'), (False, 1, 0, '!')]
        patterns = [('1', events, [1, 2])]
        xml = self.folder / 'exercise.musicxml'
        txt = self.folder / 'exercise.txt'
        rhythm.pats_to_musicxml(patterns, xml)
        txt.write_text(rhythm.pats_to_text(patterns), encoding='utf-8')
        self.assertEqual(rhythm.parse_text(txt), [('1', events)])
        self.assertEqual(rhythm.parse_musicxml(xml), [('1', events)])
        score = ET.parse(xml)
        for tag in ('tie', 'tied'):
            self.assertEqual([el.get('type') for el in score.iter(tag)], ['start', 'stop'])
        with patch.object(rhythm, 'buzz_roll', return_value=[1]) as roll, \
             patch.object(rhythm, 'snare', return_value=[1]) as hit:
            rhythm.render([('1', events)], 120, 1, False, False, True, 0)
        roll.assert_called_once_with(1.5, 0.8, 165)
        hit.assert_called_once_with(1.4, 190)

    def test_buzz_sustains_then_stops_at_rest(self):
        events = [(False, 1, 0, 'z'), (True, 1, None)]
        audio = rhythm.render([('1', events)], 60, 1, False, False, False, 0)
        self.assertGreater(max(audio[rhythm.SR // 2:rhythm.SR]), 0.1)
        self.assertFalse(any(audio[rhythm.SR:]))


if __name__ == '__main__':
    unittest.main()
