# Drum Rudiment Music Sheet to MP3

If you're learning the drums and struggle to read music notation you can turn a "single-line drum rudiment sheets (PNG)" into audio so you can hear the rhythm. Also reads MusicXML and a simple text notation.

> **Alpha**. Tested only with four single-line rudiment sheets, including buzz rolls
> and mixed stem directions. New layouts and fonts can produce incorrect readings.
> Check the overlay and listen before using a track for practice.

## Install

    pip install -r requirements.txt

For MP3 output install [ffmpeg](https://ffmpeg.org) (Windows: `winget install ffmpeg`).
The script can also use `lameenc`. If neither encoder is available, it saves a WAV.
For example, if `practice.wav` already exists when you request `practice.mp3`,
the fallback uses `practice_1.wav`, then `practice_2.wav`, and so on.

## Use

    python rhythm_to_mp3.py sheet.png --click --sticking -t 80

Creates `sheet_80bpm.mp3`: one 4-click count-in, then every pattern twice, back to back.

| Option | Meaning |
|---|---|
| `-t 70` | tempo in BPM (default 80) |
| `-r 4` | repeats per pattern (default 2) |
| `-p 3 6` | only these patterns |
| `--click` | metronome click on every beat |
| `--sticking` | alternate pitch for the two hands |
| `--gap 1` | seconds of silence between patterns |
| `--no-count-in` | skip the count-in |
| `--zoom 2` | override automatic scaling (use `--zoom 1` for original size) |
| `--debug-image check.png` | overlay showing what was detected |
| `--save-txt notes.txt` / `--save-musicxml notes.musicxml` | save the detected rhythm (editable / for MuseScore) |

Check the overlay the first time you use a new sheet. If something was misread,
fix it in the saved `.txt` and run the script on that file instead.

## Reading a sheet

    python rhythm_to_mp3.py sheet.png --debug-image check.png --save-txt notes.txt --save-musicxml notes.musicxml

The reader estimates scale from the stems and compares several contrast thresholds.
It checks measure lengths against four quarter-note beats by default. `--beats`
changes that check. A correct beat count alone cannot confirm every note or hand.
Each staff line becomes a separate pattern, including lines in a longer exercise.

The reader handles clean, horizontal single-line notation with half through 32nd
notes, short beams, flagged eighths, and quarter, eighth and sixteenth rests.
It also recognizes Z-shaped buzz marks, ties between adjacent buzz notes on
the same line (including across barlines), and simple accents above notes.
Buzz rolls use synthesized rebounds. A tie sustains the roll without a new attack.

Dotted notes, triplets, whole notes, general ties and rolls indicated only by
a wavy line are still unsupported in images.

## Text format

Use `h q e s t` for half through 32nd notes and prefix rests with `r`. Append
`^` or `_` for head position, `z` for a buzz roll, `~` to tie into the next
note and `!` for an accent. These markings survive text and MusicXML export.

    1: h^z~ q^z q^! | e^ e_ s^ s_ s^ s_ q^ rq

See `examples/example.txt` for more patterns.

## Tests

Run `python -m unittest discover -v` after installing the requirements.
The tests use synthetic notation and need no external sheet files.
