# Drum Rudiment Sheet to MP3 roadmap

**`v0.3.0` (alpha)** · [Try the converter](README.md) · [Version history](#versioning)

The next priority is accurate playback from single-line drum sheets. Keep
`rhythm_to_mp3.bat` quick for testing images. Drop one or more sheets, enter
a tempo once and get the MP3s. Extra practice controls belong in the command
line and, later, the desktop app.

## Next up · v0.4.0 · Image recognition and reliability

A measure can add up to four beats even when the reader swaps two note lengths
or misses a hand change. Start with examples that catch those mistakes.

- [ ] Add original full-page exercises in `examples/` with hand-checked transcriptions. Compare note and rest durations, hand positions, markings and measure boundaries in regression tests.
- [ ] Test the same exercises at different resolutions, contrasts and page layouts. Improve detection where staff lines or notes go missing.
- [ ] Highlight suspicious measures in the debug overlay. Show the expected and detected beat counts and flag conflicting readings.
- [ ] Recognize dotted notes and triplets in images. Preserve their timing in playback, editable text and MusicXML.
- [ ] Support additional time signatures. Start with 3/4 and 6/8, which have the same length in quarter notes but different beat groupings. Carry the meter through to the metronome and MusicXML.

**Before tagging v0.4.0**, compare each test page with its expected transcription.
Recheck the four original sheets, including the Challenge sections, for all 56
lines and 112 measures. Keep those sheets private and use original exercises
for the public test suite.

## Later milestones

These are planning targets. Review them after testing the reader on more sheets.

### v0.5.0 · Practice tools for the command line

- [x] Select a pattern and loop it with `-p 6 -r 16`.
- [ ] Add tempo ramps. For example, `--ramp 60 90 10` would play the sheet at 60, 70, 80 and 90 BPM in one recording.
- [ ] Add an optional count-in before each pattern with `--count-in-each`.
- [ ] Announce pattern numbers with speech or clicks.

### v0.6.0 · Drum sounds and export

- [ ] Offer licensed drum samples and a choice of snare, rim click, woodblock or hi-hat.
- [ ] Add stereo sticking with one hand in each channel.
- [ ] Extend the existing accent support with ghost notes and adjustable dynamics.
- [ ] Add an optional swing or shuffle feel.
- [ ] Export MIDI for practice apps and digital audio workstations.

### v0.7.0 · Desktop interface

Once recognition is reliable across varied sheets, build a small practice window.

- [ ] Add drag and drop, a tempo slider, a pattern picker and playback controls.
- [ ] Highlight the current note on the sheet during playback.

### v1.0.0 · Stable standalone application

- [ ] Package a Windows executable with PyInstaller so the app runs without a separate Python installation.
- [ ] Verify the full workflow on a clean Windows installation, from opening a sheet to reviewing the transcription and exporting audio.
- [ ] Stabilize the command-line options and supported file formats.

## Backlog

### Recognition and maintenance

- [ ] Read whole notes and ties beyond adjacent buzz rolls.
- [ ] Handle photos, slight rotation and noisy scans.
- [ ] Add right and left hand labels to the debug overlay.
- [ ] Run the tests on pull requests with GitHub Actions.
- [ ] Add an issue template for misread sheets with space for a shareable example and the expected rhythm.
- [ ] Split the reader, synthesizer and command line into modules as the code grows.

### Ideas to revisit

- Five-line notation via an existing optical music recognition tool
- A browser version
- Printable sheet generation from the text format

## Already working

- [x] Read single-line drum images, MusicXML and simple text notation.
- [x] Estimate image scale from stems and compare contrast thresholds.
- [x] Read half through 32nd notes, short beams, flagged eighths, rests, Z buzz marks and ties between buzz notes.
- [x] Render a four-click count-in and two repeats per pattern with no gaps. Support an optional metronome and distinct sounds for each hand.
- [x] Save a debug overlay, editable text and MusicXML. Include the tempo in audio filenames.
- [x] Convert multiple images with one Windows tempo prompt. Save recordings in `mp3/` and review files in `mp3/checks/`. Git ignores both.
- [x] Document setup, report missing dependencies and unreadable sheets, and show the version with `--version`.
- [x] Test synthetic notation, playback, exports and the Python code behind drag and drop with `python -m unittest discover`.
- [x] Include the [license](LICENSE), dependencies and Git ignore rules.

## Versioning

During alpha, we use Git tags in the form `v0.MINOR.PATCH`.

- Increase **MINOR** for features or changes to existing workflows and reset **PATCH** to zero.
- Increase **PATCH** for compatible fixes, including recognition corrections.
- Documentation and test changes alone do not need a tag.
- Reserve `v1.0.0` for a stable conversion workflow and command-line interface.

Before tagging, run the tests and check that `python rhythm_to_mp3.py --version`
matches the README and the tag number. Keep published tags fixed.

| Tag | What changed |
|---|---|
| `v0.3.0` | Renamed the launcher to `rhythm_to_mp3.bat` and enabled sticking by default for drag and drop. |
| `v0.2.0` | Added the Windows launcher, tempo prompt and `mp3/` output folder. |
| `v0.1.0` | Tagged the original command-line converter. |
