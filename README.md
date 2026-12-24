# Drum Rudiment Music Sheet to MP3

Turn a **single-line drum rudiment sheet** into an MP3 so you can hear the rhythm
and practice along at your own tempo. On Windows, drag a PNG or JPG onto the
launcher. The [command line](#command-line-setup) also accepts MusicXML and text files.

> **[v0.3.0](ROADMAP.md#versioning) · Alpha**. The reader has been tested on four sheets.
> Check the marked-up image against your sheet before practicing, especially with unfamiliar fonts or layouts.

## Windows drag and drop

### One-time setup

1. Install [Python 3 for Windows](https://www.python.org/downloads/windows/).
2. [Download the project ZIP](https://github.com/gimmemoreice/drum-rudiment-sheet-to-mp3/archive/refs/heads/main.zip) and select **Extract All** in File Explorer.
3. Open the extracted folder containing `rhythm_to_mp3.bat` and `requirements.txt`. Type `cmd` in the File Explorer address bar and press Enter.
4. Run the following command to install the image reader and MP3 encoder.

   ```bat
   py -3 -m pip install -r requirements.txt
   ```

### Make your first MP3

1. Drag one or more PNG or JPG sheets onto **`rhythm_to_mp3.bat`** in File Explorer.
2. Type a tempo in beats per minute and press Enter, or just press Enter for **80 BPM**. The tempo applies to all the sheets you dropped.
3. Open the **`mp3`** folder beside the launcher and play your recording.

For example, dropping `Rolls.png` at 90 BPM creates these files.

    mp3/
        Rolls_90bpm.mp3
        checks/
            Rolls_90bpm_check.png
            Rolls_90bpm.txt

The image in `checks/` shows what the reader detected. If you spot a mistake,
edit the matching text file and [convert it from the command line](#command-line-use).
Repeat conversions add `_2`, `_3`, and so on. Git ignores the entire `mp3/` folder.

**No sheet handy?** Run this command in the same terminal to hear two sample patterns.
It saves `practice.mp3` in the project folder.

```bat
py -3 rhythm_to_mp3.py examples/example.txt --click --sticking -o practice.mp3
```

### Default settings

When you use `rhythm_to_mp3.bat`, the launcher asks only for the tempo.

| Setting | Default |
|---|---|
| Tempo | 80 BPM if you press Enter |
| Repeats per pattern | 2 |
| Patterns | All, in sheet order |
| Count-in | Four clicks at the start of each recording |
| Metronome | **On** — a click on every beat after the four-click count-in |
| Sticking | **On** — different pitches and volumes for the two hands |
| Gap between patterns | 0 seconds |
| Image scaling | Automatic |
| Debug overlay | On, saved in `mp3/checks/` |
| Editable text export | On, saved in `mp3/checks/` |
| MusicXML export | Off |
| Output folder | `mp3/` beside the launcher |

To change these settings, use the [command line](#command-line-use).
Omit `--click` to keep just the count-in, or omit `--sticking` for the same sound on both hands.

## Command-line setup

From the extracted project folder, install the dependencies with Python 3.

    python -m pip install -r requirements.txt

On Windows, this command also installs `lameenc`. On macOS or Linux, install
[FFmpeg](https://ffmpeg.org) or run `python -m pip install lameenc`. If neither
encoder is available, the converter saves a WAV and prints its location.

If you use a virtual environment on Windows, the launcher looks for
`.venv\Scripts\python.exe` in the project folder first, then `py -3`, then `python`.

## Command-line use

    python rhythm_to_mp3.py sheet.png --click --sticking -t 80

This creates `sheet_80bpm.mp3` with a four-click count-in and two repeats per pattern.

To hear a corrected text file from the Windows example, run the following command.

    py -3 rhythm_to_mp3.py mp3/checks/Rolls_90bpm.txt --click --sticking -t 90 -o mp3/Rolls_corrected.mp3

| Option | Meaning |
|---|---|
| `--version` | print the converter version |
| `-t 70` | tempo in BPM (default 80) |
| `-r 4` | repeats per pattern (default 2) |
| `-p 3 6` | only these patterns |
| `--click` | add a click on every beat (off by default on the command line) |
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
