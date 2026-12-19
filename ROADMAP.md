# Roadmap: rhythm-to-mp3

Status: **alpha**. Tested on four single-line rudiment sheets. Reliability comes before new features.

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

## Phase 0: Proof of concept

- [x] Read single-line drum notation from a PNG (note values via beams, stub beams, rests, hand position)
- [x] Read MusicXML and a simple text notation
- [x] Render audio: one count-in, each pattern twice, no gaps
- [x] Optional click track and alternating-hand sounds (`--sticking`)
- [x] Debug overlay image, editable `.txt` and MusicXML export
- [x] BPM in the output filename
- [x] GitHub repo with README, `.gitignore`, requirements

## Phase 1: Windows launcher (v0.2.0)

- [x] Drop one or more images onto `rhythm_to_mp3.bat` and prompt once for tempo
- [x] Save recordings in `mp3/` and review files in `mp3/checks/` and ignore both in Git
- [x] Document Windows setup and show errors for missing dependencies or unreadable sheets
- [x] Include `--version` and the current version in the README

## Phase 2: Practice features

- [ ] **Tempo ramp**: same sheet at several tempos in one file (e.g. `--ramp 60 90 10`)
- [ ] **Loop one pattern** N times for drilling (`-p 6 -r 16`)
- [ ] **Stereo sticking**: one hand in the left channel, the other in the right
- [ ] Accent and ghost-note volume, so notes are not all equally loud
- [ ] Spoken or click pattern numbers so you know which line is playing
- [ ] Optional count-in between patterns (`--count-in-each`)

## Phase 3: Reliability (the weak point)

- [ ] Collect more test sheets (your own made-up sheets, so no copyright issues) in `examples/`
- [x] Estimate image scale from stem lengths and compare contrast thresholds
- [ ] Per-measure confidence: flag measures that look suspicious in the overlay
- [x] Read half notes, flagged eighths, Z buzz rolls and ties between buzz notes
- [ ] Handle dotted notes, triplets, whole notes and other ties
- [ ] Handle other time signatures (read from the sheet or `--beats`)
- [ ] Tolerate photos and slightly rotated or noisy scans (deskew, threshold tuning)
- [x] Test synthetic notation, playback and exports with `python -m unittest discover`
- [ ] Add full-page fixtures with expected transcriptions

## Phase 4: Sound quality and export

- [ ] Real drum samples instead of synthesized snare (royalty-free)
- [ ] MIDI export, to load in a DAW or practice app
- [ ] Choose other sounds (rim click, woodblock, hi-hat)
- [ ] Optional swing/shuffle feel

## Phase 5: Friendlier app (only if the reader proves reliable)

- [ ] Small window: drag-and-drop, tempo slider, pattern picker, Play button
- [ ] Highlight the current note on the sheet while it plays
- [ ] Single `.exe` with PyInstaller, so no Python install is needed
- [ ] Optional: staffed (five-line) notation via an existing OMR tool

## Housekeeping

- [ ] Add a `LICENSE`
- [ ] Split `rhythm_to_mp3.py` into modules (reader, synth, CLI) once it grows
- [ ] GitHub Actions: run tests on each pull request
- [ ] Issue templates asking for a sample sheet when something is misread
- [x] Tag the command-line converter (`v0.1.0`) and Windows launcher (`v0.2.0`)

## Ideas parking lot

- Web version that runs in the browser
- Print-ready sheet generator from the `.txt` format
- Sticking labels (R/L) written onto the debug overlay
