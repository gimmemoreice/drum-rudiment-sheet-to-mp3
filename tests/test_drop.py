"""Exercise the launcher entry point without requiring a Windows desktop."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import rhythm_to_mp3 as rhythm


class DropTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.app = self.root / 'Application folder'
        self.folder = self.app / 'mp3'
        self.app.mkdir()
        self.source = self.root / 'My sheet & exercises!.PNG'
        self.source.touch()

    def run_drop(self, paths, responses):
        argv = ['rhythm_to_mp3.py', '--drop', *map(str, paths)]
        with patch.object(rhythm, '__file__', str(self.app / argv[0])), \
             patch.object(sys, 'argv', argv), \
             patch('builtins.input', side_effect=responses), \
             contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):
            rhythm.main()

    def test_one_tempo_per_batch_and_repeat_names(self):
        def fake_read(path, zoom, debug_path, beats):
            Path(debug_path).touch()
            return [('1', [(False, 1, 0)], [1])]

        with patch.object(rhythm, 'read_image', side_effect=fake_read), \
             patch.object(rhythm, 'write_audio', side_effect=lambda out, _: Path(out).touch()):
            self.run_drop([self.source, self.source], ['bad', '0', 'nan', 'inf', '92.5'])
        for suffix in ('', '_2'):
            name = f'{self.source.stem}_92.5bpm{suffix}'
            self.assertTrue((self.folder / (name + '.mp3')).is_file())
            self.assertTrue((self.folder / 'checks' / (name + '_check.png')).is_file())
            self.assertIn('1: q^', (self.folder / 'checks' / (name + '.txt')).read_text())
        self.assertFalse(list(self.root.glob('*.mp3')))

    def test_skip_bad_image_and_keep_existing_recording(self):
        recording = self.folder / (self.source.stem + '_80bpm.mp3')
        recording.parent.mkdir()
        recording.write_bytes(b'original')
        bad = self.root / 'bad.png'
        bad.write_bytes(b'not an image')
        with patch.object(rhythm, 'convert', side_effect=[SystemExit('No staff lines'), None]) as convert:
            with self.assertRaisesRegex(SystemExit, '1 of 2'):
                self.run_drop([bad, self.source], [''])
        self.assertEqual(convert.call_count, 2)
        self.assertEqual(Path(convert.call_args.args[0].output), recording.with_name(recording.stem + '_2.mp3'))
        self.assertEqual(recording.read_bytes(), b'original')

    def test_empty_drop_has_instructions(self):
        with self.assertRaisesRegex(SystemExit, 'Drag one or more'):
            self.run_drop([], [])
