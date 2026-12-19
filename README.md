# Drum Rudiment Music Sheet to MP3

If you're learning the drums and struggle to read music notation you can turn a **single-line drum rudiment sheet (PNG)** into audio so you can hear the rhythm. Also reads MusicXML and a simple text notation.

> **[v0.3.0](ROADMAP.md#versioning) · Alpha**. Tested only with four single-line rudiment sheets, including buzz rolls
> and mixed stem directions. New layouts and fonts can produce incorrect readings.
> Check the overlay and listen before using a track for practice.

## Windows drag and drop

Upgrading from v0.2.0? The launcher is now called `rhythm_to_mp3.bat` and
plays the two hands at different pitches and volumes by default. Update any
shortcuts that point to `sheet_to_mp3.bat`.

1. Install Python 3 for Windows. Download and extract the project ZIP, or pull the latest changes.
2. Open a terminal in the project folder and run `py -3 -m pip install -r requirements.txt` once. This includes the `lameenc` MP3 encoder on Windows.
3. Drag one or more PNG or JPG sheets onto **rhythm_to_mp3.bat** in File Explorer. Keep the batch file beside `rhythm_to_mp3.py`.
4. Enter a tempo for the whole batch, or press Enter for **80 BPM**.

Dropping `Rolls.png` at 90 BPM creates these files beside the launcher.

    mp3/
        Rolls_90bpm.mp3
        checks/
            Rolls_90bpm_check.png
            Rolls_90bpm.txt

Check the overlay against your sheet before practicing. Repeat conversions add `_2`, `_3`, and so on.
Git ignores the entire `mp3/` folder.

If you use a project virtual environment, install the requirements with
`.venv\Scripts\python.exe -m pip install -r requirements.txt` instead.
The launcher tries that interpreter first, then `py -3`, then `python`.

### Default settings

When you use `rhythm_to_mp3.bat`, the launcher asks only for the tempo.

| Setting | Default |
|---|---|
| Tempo | 80 BPM if you press Enter |
| Repeats per pattern | 2 |
| Patterns | All, in sheet order |
| Count-in | Four clicks at the start of each recording |
| Metronome | Off after the count-in |
| Sticking | **On** — different pitches and volumes for the two hands |
| Gap between patterns | 0 seconds |
| Image scaling | Automatic |
| Debug overlay | On, saved in `mp3/checks/` |
| Editable text export | On, saved in `mp3/checks/` |
| MusicXML export | Off |
| Output folder | `mp3/` beside the launcher |

To change these settings, use the [command line](#command-line-use).
For the same sound on both hands, run `python rhythm_to_mp3.py sheet.png` without `--sticking`.

## Command-line setup

    python -m pip install -r requirements.txt

The converter uses [FFmpeg](https://ffmpeg.org) when available. On other platforms
you can install it or run `python -m pip install lameenc`. If neither encoder is
available, the converter saves a WAV and prints its location.

## Command-line use

    python rhythm_to_mp3.py sheet.png --click --sticking -t 80

Creates `sheet_80bpm.mp3`: one 4-click count-in, then every pattern twice, back to back.

| Option | Meaning |
|---|---|
| `--version` | print the converter version |
| `-t 70` | tempo in BPM (default 80) |
| `-r 4` | repeats per pattern (default 2) |
| `-p 3 6` | only these patterns |
| `--click` | metronome click on every beat |
| `--sticking` | use different pitches and volumes for the two hands (off by default on the command line) |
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
