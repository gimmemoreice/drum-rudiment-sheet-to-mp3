#!/usr/bin/env python3
"""
rhythm_to_mp3.py - turn drum-rudiment rhythm sheets into audio so you can hear them.

Input (by file extension):
  .png .jpg ...                      a sheet image (single-line drum notation, see notes below)
  .musicxml / .xml                   MusicXML (e.g. exported from MuseScore)
  .txt                               simple text notation (see below)

Text notation, one pattern per line, measures separated by |
  1: e e e e e e e e | e e s s s s q rq
  Note values: w h q e s t (whole through 32nd), add '.' for dotted
  Prefix r for a rest: rq = quarter rest, rs = sixteenth rest.  '#' starts a comment.
  Optional hand marker after a note: ^ = head above the line, _ = head below (used by --sticking).
  Suffixes: z = buzz roll, ~ = tie into the next note, ! = accent. Example: h^z~ q^z q^!
  A line starting with 'tempo:' or 'time:' is ignored (use -t on the command line).

Image reading (needs: pip install pillow numpy):
  python rhythm_to_mp3.py sheet.png --debug-image check.png --save-txt sheet.txt
  Open check.png to see what was detected; fix mistakes in sheet.txt and re-run on the .txt.
  Reads half through 32nd notes, eighth flags, Z buzz rolls, ties between rolls,
  and quarter/8th/16th rests. Scale is automatic unless --zoom is specified.
  Dotted notes, triplets, whole notes and general ties are not supported in images.

Examples:
  python rhythm_to_mp3.py single_stroke_roll_1-8.musicxml
  python rhythm_to_mp3.py sheet.musicxml -t 70 --repeats 4 --click -o practice.mp3
  python rhythm_to_mp3.py sheet.musicxml -p 3 6 --sticking
MP3 encoding needs ffmpeg on PATH (or: pip install lameenc). Otherwise you get a .wav.
"""
import argparse, math, random, shutil, struct, subprocess, sys, tempfile, wave, os
from pathlib import Path
import xml.etree.ElementTree as ET

VERSION = '0.2.0'
IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp', '.tif', '.tiff')
SR = 44100
VAL = {'w': 4.0, 'h': 2.0, 'q': 1.0, 'e': 0.5, 's': 0.25, 't': 0.125}   # in quarter-note beats
TYPE = {'whole': 4.0, 'half': 2.0, 'quarter': 1.0, 'eighth': 0.5, '16th': 0.25, '32nd': 0.125}

# ---------- parsing ----------
def _event(rest, beats, hand, marks=''):
    # Keep plain notes compatible with the original (rest, beats, hand) tuples.
    return (rest, beats, hand, marks) if marks else (rest, beats, hand)


def _unpack(event):
    return event if len(event) == 4 else (*event, '')


def parse_text(path):
    pats = []
    for raw in Path(path).read_text(encoding='utf-8').splitlines():
        line = raw.split('#')[0].strip()
        if not line or line.lower().startswith(('tempo:', 'time:')):
            continue
        label, _, body = line.partition(':')
        events = []
        for tok in body.replace('|', ' ').split():
            hand, dotted = None, False
            marks = ''.join(m for m in 'z~!' if m in tok)
            while tok and tok[-1] in '^_.z~!':
                if tok[-1] == '^': hand = 0
                elif tok[-1] == '_': hand = 1
                elif tok[-1] == '.': dotted = True
                tok = tok[:-1]
            rest = tok.startswith('r')
            t = tok[1:] if rest else tok
            if t not in VAL:
                sys.exit(f"Unknown note token '{tok}' in line: {raw.strip()}")
            events.append(_event(rest, VAL[t] * (1.5 if dotted else 1), hand, marks))
        pats.append((label.strip(), events))
    return pats

def strip_ns(root):
    for el in root.iter():
        el.tag = el.tag.split('}')[-1]
    return root

def parse_musicxml(path):
    root = strip_ns(ET.parse(path).getroot())
    pats, cur, label, divisions, idx = [], None, None, 4, 0
    for m in root.iter('measure'):
        for d in m.iter('divisions'):
            divisions = int(d.text)
        fwd = any(b.get('location') == 'left' and b.find('repeat') is not None
                  and b.find('repeat').get('direction') == 'forward' for b in m.findall('barline'))
        back = any(b.find('repeat') is not None and b.find('repeat').get('direction') == 'backward'
                   for b in m.findall('barline'))
        for r in m.iter('rehearsal'):
            label = (r.text or '').strip()
        if fwd or cur is None:
            if cur: pats.append(cur)
            idx += 1
            cur = [label or str(idx), []]
            label = None
        for n in m.findall('note'):
            if n.find('chord') is not None:
                continue
            dur = n.find('duration')
            # Older exports used fractional divisions for 32nd notes.
            beats = float(dur.text) / divisions if dur is not None else TYPE.get(n.findtext('type'), 1.0)
            ds = n.findtext('unpitched/display-step')
            marks = ''
            if n.findtext('notations/ornaments/tremolo') == '0':
                marks += 'z'
            if n.find("tie[@type='start']") is not None or n.find("notations/tied[@type='start']") is not None:
                marks += '~'
            if n.find('notations/articulations/accent') is not None:
                marks += '!'
            cur[1].append(_event(n.find('rest') is not None, beats, {'G': 0, 'C': 1}.get(ds), marks))
        if back:
            pats.append(cur); cur = None
    if cur: pats.append(cur)
    return [(l, [tuple(x) for x in e]) for l, e in pats if e]


# ---------- image reading ----------
def _runs(mask, gap=0):
    import numpy as np
    xs = np.flatnonzero(mask)
    out = []
    if not len(xs):
        return out
    s = p = int(xs[0])
    for x in xs[1:]:
        x = int(x)
        if x - p > gap + 1:
            out.append((s, p)); s = x
        p = x
    out.append((s, p))
    return out

def _find_systems(dark):
    """Single staff lines: rows holding a long horizontal dark run, 1-3 rows thick."""
    H, W = dark.shape
    rows = []
    for y in range(H):
        r = _runs(dark[y])
        if r:
            s, e = max(r, key=lambda t: t[1] - t[0])
            if e - s > 0.4 * W:
                rows.append((y, s, e))
    systems, i = [], 0
    while i < len(rows):
        j = i
        while j + 1 < len(rows) and rows[j + 1][0] == rows[j][0] + 1:
            j += 1
        if rows[j][0] - rows[i][0] + 1 <= 3:          # thicker bands are page decoration
            systems.append((rows[i][0], rows[j][0], rows[i][1], rows[i][2]))
        i = j + 1
    return systems

def _auto_zoom(dark, systems):
    """Estimate scale from the longer stems, which usually carry beams."""
    import numpy as np
    lengths = []
    for yt, yb, left, right in systems:
        for side in (dark[yb + 1:, left:right], dark[:yt, left:right][::-1]):
            if not len(side):
                continue
            runs = side[:100].argmin(axis=0)
            # Exclude short runs through heads and barlines, including on large scans.
            lengths.extend(runs[runs > max(8, (right - left) * 0.017)])
    if not lengths:
        return 1.0
    size = np.percentile(lengths, 75)
    return 1.0 if 17 <= size <= 22 else 21 / size


def _read_stem(stem, length):
    """Read a vertical strip with the staff at row 0 and stem in column 9."""
    # A buzz Z crosses both sides twice, with short horizontal strokes.
    left = stem[:, 5:8].sum(axis=1) >= 2
    right = stem[:, 11:14].sum(axis=1) >= 2
    cross = left & right & ~stem[:, 2]
    strokes = _runs(cross[4:18])
    buzz = any(4 <= b - a <= 7 for (a, _), (b, _) in zip(strokes, strokes[1:]))
    # Detached eighth flags curl back toward the head on the right.
    flag = stem[6:13, 13:18].any(axis=1).sum() >= 5 and not stem[12:23, [0, 18]].any()
    if buzz:
        # On a beamed or flagged eighth the Z sits closer to the staff.
        return int(strokes[0][0] <= 3 or stem[max(1, length - 3):length + 1, [0, 18]].any()), True
    if flag:
        return 1, False
    beams = 0
    for k in range(3):
        row = length - 1 - 4 * k
        if row < 1 or not (stem[row, 5:7].any() or stem[row, 12:14].any()):
            break
        beams += 1
    return beams, False


def _hollow(head):
    # A half note has white space bounded by ink on both sides.
    return sum(len(_runs(row)) >= 2 for row in head) >= 2


def _mark_ties(events, dark, yt, yb):
    for first, second in zip(events, events[1:]):
        if not (first.get('buzz') and second.get('buzz') and first['hand'] == second['hand']):
            continue
        # A tie spans the gap on the head side, opposite the stems.
        x, end = first['x'], second['x']
        trim = (end - x) // 4
        gap = slice(x + trim, end - trim)
        arc = dark[max(0, yt - 20):yt - 8, gap] if first['hand'] == 0 else dark[yb + 8:yb + 21, gap]
        if arc.size and arc.any(axis=0).mean() > 0.9:
            first['tie'] = True


def _parse_system(dark, yt, yb, x0, x1):
    import numpy as np
    H, W = dark.shape
    lo = dark[yb + 8:yb + 14, :].all(axis=0)            # long straight run below = down-stem
    up = dark[yt - 14:yt - 7, :].all(axis=0)            # long straight run above = up-stem
    core = dark[yt - 4:yb + 6, :].all(axis=0)           # dark across the full staff height
    barmask = (core & ~dark[yb + 8] & ~dark[yt - 8]) | (lo & up)   # ...but not continuing as a stem
    lo = lo & ~barmask; up = up & ~barmask
    for m in (lo, up, barmask):
        m[:x0] = False; m[x1 + 1:] = False
    bars = _runs(barmask, 1)
    downs = _runs(lo, 1)
    ups = _runs(up, 1)
    # music zone: skip clef + start-repeat (left) and end-repeat/final bar (right)
    left, right = [], []
    if bars:
        left = [bars[0]]
        for b in bars[1:]:
            if b[0] - left[-1][1] <= 14: left.append(b)
            else: break
        right = [bars[-1]]
        for b in reversed(bars[:-1]):
            if right[0][0] - b[1] <= 14: right.insert(0, b)
            else: break
        if set(left) & set(right):
            right = []
    mstart = left[-1][1] + 8 if left else x0
    mend = right[0][0] - 8 if right else x1
    interior = [b for b in bars if b not in left and b not in right]
    events = []
    acc = {1: [], -1: []}
    # --- notes ---
    for stems, direction in ((downs, 1), (ups, -1)):
        for s, e in stems:
            c = (s + e) // 2
            if not (mstart - 4 <= c <= mend + 4):
                continue
            y = (yb + 8) if direction == 1 else (yt - 8)
            while 0 < y + direction < H and dark[y + direction, c]:
                y += direction
            if c < 9 or c + 9 >= W:
                continue
            base = yb if direction == 1 else yt
            stem = dark[base::direction, c - 9:c + 10][:max(24, abs(y - base) + 1)]
            nb, buzz = _read_stem(stem, abs(y - base))
            dur = 1.0 / (2 ** nb)
            # head above or below the line?
            hx0, hx1 = (c + 2, c + 10) if direction == 1 else (c - 9, c - 1)
            heads = (dark[yt - 6:yt, hx0:hx1], dark[yb + 1:yb + 7, hx0:hx1])
            hand = int(heads[1].sum() > heads[0].sum())
            if heads[hand].sum() < 12:
                continue
            if not nb and _hollow(heads[hand]):
                dur = 2.0
            # A detached > accent tapers to the right above a down-stem note.
            accent = False
            if direction == 1 and hand == 0 and yt >= 20 and not buzz:
                mark = dark[yt - 19:yt - 8, c - 3:c + 12]
                points = [np.flatnonzero(row) for row in mark]
                tips = [row[-1] for row in points if len(row)]
                accent = (6 <= len(tips) <= 10 and min(tips) >= 3
                          and max(tips) >= max(tips[0], tips[-1]) + 4)
            acc[direction].append((s, e))
            events.append(dict(x=c, kind='n', dur=dur, hand=hand, buzz=buzz, accent=accent,
                               y=y, nb=nb, dir=direction))
    # --- rests: ink not explained by stems/heads/bars ---
    top, bot = yt - 14, yb + 9
    ink = dark[top:bot + 1, :].copy()
    for r in range(yt - top, yb - top + 1):
        ink[r, :] = False                               # drop the staff line itself
    col = ink.any(axis=0)
    col[:mstart] = False; col[mend + 1:] = False
    for s, e in acc[1]: col[max(0, s - 3):e + 11] = False
    for s, e in acc[-1]: col[max(0, s - 11):e + 4] = False
    for s, e in bars: col[max(0, s - 3):e + 4] = False
    for s, e in _runs(col, 2):
        rr = np.flatnonzero(ink[:, s:e + 1].any(axis=1))
        h, w = int(rr.max() - rr.min() + 1), e - s + 1
        if h >= 9 and w >= 4:
            above_ext, below_ext = yt - (top + int(rr.min())), (top + int(rr.max())) - yb
            if above_ext <= 10: dur = 0.5                     # eighth rest: short
            elif below_ext >= 3: dur = 1.0                    # quarter rest: long tail under the line
            else: dur = 0.25                                  # sixteenth rest: tall, short tail
            # A faint fringe along the staff can stretch a rest's bounding box.
            body = ink[:, s:e + 1].sum(axis=0)
            dense = np.flatnonzero(body >= 3)
            center = s + int(np.median(dense)) if dense.size else (s + e) // 2
            events.append(dict(x=center, kind='r', dur=dur, hand=None, y=top + int(rr.min()), h=h))
    events.sort(key=lambda ev: ev['x'])
    _mark_ties(events, dark, yt, yb)
    cuts = sorted((b[0] + b[1]) / 2 for b in interior)
    measures = [[] for _ in range(len(cuts) + 1)]
    for ev in events:
        measures[sum(ev['x'] > c for c in cuts)].append(ev)
    return measures, bars, mstart, mend

def _scan(im, beats):
    """Compare readings without inserting or stretching notes to fit a bar."""
    import numpy as np
    pixels = np.asarray(im)
    best = []
    best_score = None
    for cutoff in (170, 160, 180, 120):
        dark = pixels < cutoff
        systems = _find_systems(dark)
        rows = []
        good = bad = 0
        for yt, yb, left, right in systems:
            if yt < 14 or yb + 14 >= len(dark):
                continue
            measures, bars, _, _ = _parse_system(dark, yt, yb, left, right)
            rows.append((yt, yb, left, measures, bars))
            for measure in measures:
                if abs(sum(e['dur'] for e in measure) - beats) < 1e-6:
                    good += 1
                else:
                    bad += 1
        # Prefer complete lines. A faint line disappearing is not an improvement.
        score = (len(rows), good, -bad)
        if best_score is None or score > best_score:
            best, best_score = rows, score
    return best


def _marks(ev):
    return ('z' if ev.get('buzz') else '') + ('~' if ev.get('tie') else '') + ('!' if ev.get('accent') else '')


def read_image(path, zoom=None, debug_path=None, beats=4.0):
    try:
        from PIL import Image, ImageDraw
        import numpy as np
    except ImportError:
        sys.exit(f'Install image support with "{sys.executable}" -m pip install pillow numpy')
    im = Image.open(path).convert('L')
    if zoom is None:
        ink = np.asarray(im) < 180
        zoom = _auto_zoom(ink, _find_systems(ink))
    if not math.isfinite(zoom) or zoom <= 0:
        sys.exit('--zoom must be positive')
    if zoom != 1.0:
        im = im.resize((max(1, int(im.width * zoom)), max(1, int(im.height * zoom))), Image.LANCZOS)
    systems = _scan(im, beats)
    if not systems:
        sys.exit('No staff lines found in the image.')
    dbg = Image.merge('RGB', (im, im, im)) if debug_path else None
    d = ImageDraw.Draw(dbg) if dbg else None
    sym = {duration: token for token, duration in VAL.items()}
    pats = []
    for n, (yt, yb, x0, measures, bars) in enumerate(systems, 1):
        events = []
        for mi, m in enumerate(measures, 1):
            tot = sum(ev['dur'] for ev in m)
            if abs(tot - beats) > 1e-6:
                print(f'  WARNING: pattern {n}, measure {mi} adds up to {tot:g} beats (expected {beats:g}) - check this one')
            events.append(m)
        if d:
            for b in bars: d.line([(b[0], yt - 14), (b[0], yb + 14)], fill=(0, 120, 255))
            for m in events:
                for ev in m:
                    if ev['kind'] == 'n':
                        d.text((ev['x'] - 3, yb + 24), sym[ev['dur']] + _marks(ev), fill=(220, 0, 0))
                        d.text((ev['x'] - 3, yt - 24), '^' if ev['hand'] == 0 else '_', fill=(0, 150, 0))
                    else:
                        d.rectangle([ev['x'] - 6, ev['y'] - 2, ev['x'] + 6, ev['y'] + ev['h'] + 2], outline=(220, 0, 0))
                        d.text((ev['x'] - 3, yb + 24), 'r' + sym[ev['dur']], fill=(220, 0, 0))
            d.text((max(2, x0 - 60), yt - 6), f'#{n}', fill=(0, 0, 200))
        flat = []
        for m in events:
            flat.extend(_event(ev['kind'] == 'r', ev['dur'], ev['hand'], _marks(ev)) for ev in m)
        pats.append((str(n), flat, [len(m) for m in events]))
    if dbg:
        dbg.save(debug_path)
        print('Wrote debug overlay:', debug_path, '(red = detected durations, ^/_ = head above/below, blue = barlines)')
    return pats

def pats_to_text(pats, beats=4.0):
    sym = {duration: token for token, duration in VAL.items()}
    lines = ['# generated from an image - check against the sheet; ^ head above line, _ head below']
    for label, events, counts in pats:
        parts, i = [], 0
        for c in counts:
            toks = []
            for rest, d, h, marks in map(_unpack, events[i:i + c]):
                toks.append(('r' if rest else '') + sym.get(d, 'q') + ({0: '^', 1: '_'}.get(h, '') if not rest else '') + marks)
            parts.append(' '.join(toks)); i += c
        lines.append(f'{label}: ' + ' | '.join(parts))
    return '\n'.join(lines) + '\n'

def pats_to_musicxml(pats, path):
    # Eight divisions per quarter keep every supported duration integral.
    divisions = 8
    T = {duration: name for name, duration in TYPE.items()}
    out = ['<?xml version="1.0" encoding="UTF-8"?><score-partwise version="3.1"><part-list><score-part id="P1">'
           '<part-name>Rhythm</part-name></score-part></part-list><part id="P1">']
    mn = 0
    for label, events, counts in pats:
        i = 0
        tied = False
        for k, c in enumerate(counts):
            mn += 1
            s = f'<measure number="{mn}">'
            if k == 0:
                s += '<print new-system="yes"/>'
                if mn == 1:
                    s += (f'<attributes><divisions>{divisions}</divisions><time><beats>4</beats><beat-type>4</beat-type></time>'
                          '<clef><sign>percussion</sign></clef><staff-details><staff-lines>1</staff-lines></staff-details></attributes>')
                s += f'<direction placement="above"><direction-type><rehearsal>{label}</rehearsal></direction-type></direction>'
                s += '<barline location="left"><repeat direction="forward"/></barline>'
            for rest, d, h, marks in map(_unpack, events[i:i + c]):
                ty = T[d]
                du = int(d * divisions)
                if rest:
                    s += f'<note><rest/><duration>{du:g}</duration><voice>1</voice><type>{ty}</type></note>'
                else:
                    step = 'G' if h == 0 else 'C'
                    ties = (['stop'] if tied else []) + (['start'] if '~' in marks else [])
                    tied = '~' in marks
                    sound = ''.join(f'<tie type="{t}"/>' for t in ties)
                    symbols = ''.join(f'<tied type="{t}"/>' for t in ties)
                    if 'z' in marks:
                        symbols += '<ornaments><tremolo type="single">0</tremolo></ornaments>'
                    if '!' in marks:
                        symbols += '<articulations><accent/></articulations>'
                    notation = f'<notations>{symbols}</notations>' if symbols else ''
                    s += (f'<note><unpitched><display-step>{step}</display-step><display-octave>4</display-octave></unpitched>'
                          f'<duration>{du}</duration>{sound}<voice>1</voice><type>{ty}</type><stem>down</stem>{notation}</note>')
            i += c
            if k == len(counts) - 1:
                s += '<barline location="right"><repeat direction="backward"/></barline>'
            out.append(s + '</measure>')
    out.append('</part></score-partwise>')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(''.join(out))

# ---------- synthesis ----------
def snare(gain=1.0, pitch=190.0):
    n = int(SR * 0.14)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 38)
        tone = math.sin(2 * math.pi * pitch * t) * math.exp(-t * 55) * 0.5
        out.append((random.uniform(-1, 1) * 0.7 * env + tone) * gain)
    return out

def click(accent=False):
    f = 1600 if accent else 1100
    n = int(SR * 0.03)
    return [math.sin(2 * math.pi * f * i / SR) * math.exp(-i / SR * 120) * 0.35 for i in range(n)]

def _phrases(events):
    """Keep tied attacks continuous, even across a measure boundary."""
    i = 0
    while i < len(events):
        rest, duration, hand, marks = _unpack(events[i])
        i += 1
        tail = marks
        while not rest and '~' in tail and i < len(events) and not events[i][0]:
            _, extra, _, tail = _unpack(events[i])
            duration += extra
            i += 1
        yield rest, duration, hand, marks


def buzz_roll(seconds, gain, pitch):
    """Alternate sticks with a short, decaying series of rebounds per stroke."""
    samples = [0.0] * int(seconds * SR)
    sticks = [snare(gain * 0.65, pitch * ratio) for ratio in (1.0, 0.94)]
    strokes = max(1, round(seconds * 10))
    for i in range(strokes):
        start = int(i * len(samples) / strokes)
        strike = sticks[i % 2]
        for delay, level in ((0, 1.0), (0.027, 0.72), (0.046, 0.52), (0.059, 0.32)):
            offset = start + int(delay * SR)
            for j in range(min(len(strike), len(samples) - offset)):
                samples[offset + j] += strike[j] * level
    fade = min(len(samples), int(0.01 * SR))
    for i in range(fade):
        samples[-1 - i] *= i / fade
    return samples


def render(patterns, bpm, repeats, count_in, use_click, sticking, gap):
    spb = 60.0 / bpm
    segs = []   # list of (start_seconds, samples)
    t = 0.0
    if count_in:                      # one count-in at the very start only
        for k in range(4):
            segs.append((t + k * spb, click(k == 0)))
        t += 4 * spb
    for label, events in patterns:
        total = sum(e[1] for e in events)
        for rep in range(repeats):
            pos, hand = 0.0, 0
            for rest, d, h, marks in _phrases(events):
                if not rest:
                    alternate = sticking and (h if h is not None else hand)
                    pitch, gain = (165, 0.8) if alternate else (190, 1.0)
                    if '!' in marks:
                        gain *= 1.4
                    sound = buzz_roll(d * spb, gain, pitch) if 'z' in marks else snare(gain, pitch)
                    segs.append((t + pos * spb, sound))
                    hand ^= 1
                pos += d
            if use_click:
                for b in range(int(math.ceil(total))):
                    segs.append((t + b * spb, click(b % 4 == 0)))
            t += total * spb
        t += gap
    n = int((t + 0.5) * SR)
    buf = [0.0] * n
    for start, s in segs:
        i0 = int(start * SR)
        for j, v in enumerate(s):
            if i0 + j < n:
                buf[i0 + j] += v
    peak = max(1e-9, max(abs(x) for x in buf))
    # Leave headroom for overshoot when MP3 decoding sharp transients.
    return [x / peak * 0.7 for x in buf]

# ---------- output ----------
def write_wav(path, samples):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        # Bound the temporary allocation when rendering full practice sheets.
        for start in range(0, len(samples), SR):
            block = samples[start:start + SR]
            w.writeframesraw(b''.join(struct.pack('<h', int(max(-1, min(1, x)) * 32767)) for x in block))

def to_mp3(wav, mp3):
    ff = shutil.which('ffmpeg')
    if ff:
        subprocess.run([ff, '-y', '-loglevel', 'error', '-i', wav, '-codec:a', 'libmp3lame', '-q:a', '2', mp3], check=True)
        return True
    try:
        import lameenc
        with wave.open(wav) as w:
            pcm = w.readframes(w.getnframes())
        enc = lameenc.Encoder(); enc.set_bit_rate(192); enc.set_in_sample_rate(SR)
        enc.set_channels(1); enc.set_quality(2)
        Path(mp3).write_bytes(enc.encode(pcm) + enc.flush())
        return True
    except ImportError:
        return False

def write_audio(out, samples):
    stem = os.path.splitext(out)[0]
    if not out.lower().endswith('.mp3'):
        wav = stem + '.wav'
        write_wav(wav, samples)
        print('Wrote', wav)
        return

    # The encoder's input must never share a path with a user's recording.
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'input.wav')
        write_wav(wav, samples)
        if to_mp3(wav, out):
            print('Wrote', out)
            return

        # Without an encoder, create a new WAV even if the default name is taken.
        fallback = stem + '.wav'
        index = 1
        while True:
            try:
                target = open(fallback, 'xb')
                break
            except FileExistsError:
                fallback = f'{stem}_{index}.wav'
                index += 1
        with target, open(wav, 'rb') as source:
            shutil.copyfileobj(source, target)
        print('No MP3 encoder found (install ffmpeg, or: pip install lameenc).')
        print('Wrote WAV instead:', fallback)

def prompt_tempo():
    while True:
        value = input('Tempo in BPM [80]: ').strip() or '80'
        try:
            tempo = float(value)
            if math.isfinite(tempo) and tempo >= 1:
                return tempo
        except ValueError:
            pass
        print('Enter a tempo of at least 1 BPM, or press Enter for 80.')


def drop_paths(folder, source, tempo):
    # Keep each recording and its review files together, including on repeat runs.
    base = f'{source.stem}_{tempo:g}bpm'
    index = 1
    while True:
        name = base if index == 1 else f'{base}_{index}'
        audio = folder / (name + '.mp3')
        overlay = folder / 'checks' / (name + '_check.png')
        notes = folder / 'checks' / (name + '.txt')
        if not any(p.exists() for p in (audio, overlay, notes)):
            return audio, overlay, notes
        index += 1


def drop_images(args, folder):
    if not args.drop:
        sys.exit('Drag one or more image files onto rhythm_to_mp3.bat.')
    try:
        args.tempo = prompt_tempo()
    except (EOFError, KeyboardInterrupt):
        sys.exit('Cancelled.')
    try:
        (folder / 'checks').mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        sys.exit(f'Cannot create the output folder: {exc}')

    failed = 0
    for filename in args.drop:
        source = Path(filename)
        job = argparse.Namespace(**vars(args))
        try:
            if source.suffix.lower() not in IMAGE_EXTENSIONS or not source.is_file():
                raise ValueError('Choose an existing sheet image, such as a PNG or JPG.')
            audio, overlay, notes = drop_paths(folder, source, args.tempo)
            job.input = str(source)
            job.output = str(audio)
            job.debug_image = str(overlay)
            job.save_txt = str(notes)
            print(f'Reading {source.name} at {args.tempo:g} BPM...')
            convert(job)
        except (OSError, ValueError, subprocess.CalledProcessError, SystemExit) as exc:
            print(f'Could not convert {source.name}: {exc}', file=sys.stderr)
            failed += 1
    print(f'Output folder: {folder}')
    if failed:
        sys.exit(f'{failed} of {len(args.drop)} files failed.')


def main():
    ap = argparse.ArgumentParser(description='Rhythm sheet -> audio', formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument('--version', action='version', version=f'%(prog)s {VERSION}')
    source = ap.add_mutually_exclusive_group(required=True)
    source.add_argument('input', nargs='?')
    source.add_argument('--drop', nargs='*', metavar='IMAGE',
                        help='prompt once for tempo and save dropped images as audio in mp3/')
    ap.add_argument('-o', '--output', help='output file (.mp3 or .wav)')
    ap.add_argument('-t', '--tempo', type=float, default=80, help='quarter-note BPM (default 80)')
    ap.add_argument('-r', '--repeats', type=int, default=2, help='times each pattern is played (default 2)')
    ap.add_argument('-p', '--patterns', nargs='*', help='only these pattern labels, e.g. -p 1 3 5')
    ap.add_argument('--click', action='store_true', help='add a metronome click on every beat')
    ap.add_argument('--sticking', action='store_true', help='alternate pitch/volume to hear R/L hands')
    ap.add_argument('--no-count-in', action='store_true', help='skip the 4-click count-in at the start')
    ap.add_argument('--zoom', type=float, help='override automatic scaling (1 keeps original size)')
    ap.add_argument('--beats', type=float, default=4.0, help='quarter-note beats per measure, for sanity checks (default 4)')
    ap.add_argument('--debug-image', help='(image input) write an overlay PNG showing what was detected')
    ap.add_argument('--save-txt', help='(image input) save the detected rhythm as editable text')
    ap.add_argument('--save-musicxml', help='(image input) save the detected rhythm as MusicXML for MuseScore')
    ap.add_argument('--gap', type=float, default=0.0, help='seconds of silence between patterns (default 0 = continuous)')
    a = ap.parse_args()
    if a.drop is not None:
        drop_images(a, Path(__file__).resolve().parent / 'mp3')
    else:
        convert(a)


def convert(a):
    ext = os.path.splitext(a.input)[1].lower()
    if ext in IMAGE_EXTENSIONS:
        raw = read_image(a.input, a.zoom, a.debug_image, a.beats)
        if a.save_txt:
            Path(a.save_txt).write_text(pats_to_text(raw), encoding='utf-8')
            print('Wrote', a.save_txt)
        if a.save_musicxml:
            pats_to_musicxml(raw, a.save_musicxml); print('Wrote', a.save_musicxml)
        pats = [(l, e) for l, e, _ in raw]
    elif ext == '.txt':
        pats = parse_text(a.input)
    else:
        pats = parse_musicxml(a.input)
    if a.patterns:
        pats = [p for p in pats if p[0] in a.patterns]
    if not pats:
        sys.exit('No patterns found (check the file, or your -p selection).')
    print(f'Found {len(pats)} pattern(s): ' + ', '.join(p[0] for p in pats))

    audio = render(pats, a.tempo, a.repeats, not a.no_count_in, a.click, a.sticking, a.gap)
    bpm_txt = f'{a.tempo:g}'
    out = a.output or f'{os.path.splitext(a.input)[0]}_{bpm_txt}bpm.mp3'
    write_audio(out, audio)

if __name__ == '__main__':
    main()
