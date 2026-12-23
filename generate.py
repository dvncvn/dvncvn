#!/usr/bin/env python3
"""Generate an animated halftone wave-field header for a GitHub profile README.

Writes assets/header-dark.svg and assets/header-light.svg.
Pure SVG + CSS (no JS), so it animates inside GitHub's <img> sandbox.
"""
import math
from pathlib import Path
from xml.sax.saxutils import escape

COLS, ROWS = 136, 25
FRAMES = 48
SECONDS = 6.0
FONT = 11          # px
CW = FONT * 0.6    # monospace advance
LH = FONT * 1.05   # line height (tight so 2 cols x 1 row ~ a square pixel)
PAD = 8

NAME = "simon duncan"
SUB = "product design  ·  systems  ·  sound"

GLYPHS = {
    "s": [".###", "#...", ".##.", "...#", "###."],
    "i": ["###", ".#.", ".#.", ".#.", "###"],
    "m": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "o": [".##.", "#..#", "#..#", "#..#", ".##."],
    "n": ["#..#", "##.#", "#.##", "#..#", "#..#"],
    "d": ["###.", "#..#", "#..#", "#..#", "###."],
    "u": ["#..#", "#..#", "#..#", "#..#", ".##."],
    "c": [".###", "#...", "#...", "#...", ".###"],
    "a": [".##.", "#..#", "####", "#..#", "#..#"],
    " ": ["..", "..", "..", "..", ".."],
}

# Field cells are drawn as halftone dots: the dot grows and brightens with the
# field value. Each step is (glyph, tone class); tones b < c < d < e get lighter
# (dark theme) or heavier (light theme). Every glyph is in WGL4, so Menlo,
# SF Mono, Consolas, Liberation Mono and DejaVu Sans Mono all carry them.
DOT_RAMP = [
    (" ", "b"), ("·", "b"), ("·", "c"), ("∙", "c"), ("∙", "d"),
    ("•", "c"), ("•", "d"), ("●", "c"), ("●", "d"), ("●", "e"),
]
PEAK = 0.80        # above this the field turns accent-coloured
PEAK_HOT = 0.88    # ...and above this, the brighter accent
INK = "█"          # the name is set in solid blocks


def build_masks():
    """Return (letter mask, cleared cells, subtitle chars)."""
    px = []
    for ch in NAME:
        g = GLYPHS[ch]
        px.append(g)
    width = sum(len(g[0]) for g in px) + (len(px) - 1)
    cols_w = width * 2
    x0 = (COLS - cols_w) // 2
    y0 = 7
    letter = set()
    x = x0
    for g in px:
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == "#":
                    letter.add((y0 + r, x + c * 2))
                    letter.add((y0 + r, x + c * 2 + 1))
        x += (len(g[0]) + 1) * 2

    clear = set()
    # quiet rectangle behind the letters so they read cleanly
    for r in range(y0 - 1, y0 + 6):
        for c in range(COLS):
            clear.add((r, c))

    sub = {}
    sy = y0 + 8
    sx = (COLS - len(SUB)) // 2
    for i, ch in enumerate(SUB):
        sub[(sy, sx + i)] = ch
    for c in range(sx - 3, sx + len(SUB) + 3):
        clear.add((sy, c))
    return letter, clear, sub


def field(x, y, t):
    """Interference of travelling waves; every term loops when t goes 0..2pi."""
    yy = y * 2.1  # rows are ~2x taller than columns are wide
    cx, cy = COLS * 0.5, ROWS * 1.05
    r1 = math.hypot(x - cx * 0.35, yy - cy * 0.6)
    r2 = math.hypot(x - cx * 1.65, yy - cy * 1.4)
    v = (
        math.sin(x * 0.11 + yy * 0.05 - t)
        + 0.8 * math.sin(r1 * 0.22 - 2 * t)
        + 0.8 * math.sin(r2 * 0.19 + t)
        + 0.5 * math.sin(x * 0.04 - yy * 0.13 + 3 * t)
    )
    return (v + 3.1) / 6.2  # ~0..1


def frame_rows(t, letter, clear, sub):
    """One list of (glyph, class) cells per row for the field at time t."""
    rows = []
    for r in range(ROWS):
        row = []
        # soft vignette: thinner field toward the left/right edges
        for c in range(COLS):
            cell = (" ", "")
            # dots sit on a staggered lattice (every other cell, offset per row),
            # which is what makes it read as a halftone screen rather than a grid
            on_lattice = (r + c) % 2 == 0
            if on_lattice and (r, c) not in letter and (r, c) not in sub and (r, c) not in clear:
                v = field(c, r, t)
                edge = min(c, COLS - 1 - c) / (COLS * 0.18)
                vfade = min(r, ROWS - 1 - r) / (ROWS * 0.25)
                fade = min(1.0, edge, vfade + 0.25)
                k = v * fade
                if k > PEAK:
                    cell = ("●", "h" if k > PEAK_HOT else "a")
                else:
                    cell = DOT_RAMP[min(len(DOT_RAMP) - 1, int(k / PEAK * len(DOT_RAMP)))]
            row.append(cell)
        rows.append(row)
    return rows


def static_rows(letter, sub):
    """The name and subtitle: identical in every frame, so emitted once."""
    rows = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            if (r, c) in letter:
                row.append((INK, "i"))
            elif (r, c) in sub:
                ch = sub[(r, c)]
                row.append((ch, "h" if ch == "·" else "s") if ch != " " else (" ", ""))
            else:
                row.append((" ", ""))
        rows.append(row)
    return rows


def text_block(rows):
    """One <text> per row; runs of the same tone share a <tspan>."""
    out = []
    for r, row in enumerate(rows):
        while row and row[-1][0] == " ":
            row = row[:-1]
        if not row:
            continue
        runs = []  # [class, text]; spaces ride along with whichever run is open
        for ch, cls in row:
            if ch == " " and runs:
                runs[-1][1] += " "
            elif runs and (runs[-1][0] == cls or not runs[-1][1].strip()):
                runs[-1][0] = cls or runs[-1][0]
                runs[-1][1] += ch
            else:
                runs.append([cls, ch])
        y = PAD + FONT + r * LH
        # the row's most-used tone goes on the <text>; only the others need a <tspan>
        weight = {}
        for cls, txt in runs:
            weight[cls] = weight.get(cls, 0) + 1
        base = max(weight, key=weight.get)
        spans = "".join(
            escape(txt) if cls == base else f'<tspan class="{cls}">{escape(txt)}</tspan>'
            for cls, txt in runs
        )
        out.append(f'<text xml:space="preserve" class="{base}" x="{PAD}" y="{y:.1f}">{spans}</text>')
    return "".join(out)


def build(theme):
    letter, clear, sub = build_masks()
    W = PAD * 2 + COLS * CW
    H = PAD * 2 + ROWS * LH
    dt = SECONDS / FRAMES
    pal = {
        "dark": dict(b="#30363d", c="#4a525c", d="#7d8590", e="#aab2bb",
                     ink="#e6edf3", a="#3fa58c", h="#7ee0c3"),
        "light": dict(b="#d0d7de", c="#b4bdc6", d="#818b98", e="#59636e",
                      ink="#1f2328", a="#3aa888", h="#0a8f6a"),
    }[theme]

    frames = []
    for i in range(FRAMES):
        t = 2 * math.pi * i / FRAMES
        rows = frame_rows(t, letter, clear, sub)
        delay = -((FRAMES - i) % FRAMES) * dt
        frames.append(
            f'<g class="f" style="animation-delay:{delay:.3f}s">'
            + text_block(rows)
            + "</g>"
        )

    css = f"""
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace;font-size:{FONT}px;white-space:pre}}
.b{{fill:{pal['b']}}}.c{{fill:{pal['c']}}}.d{{fill:{pal['d']}}}.e{{fill:{pal['e']}}}.a{{fill:{pal['a']}}}.h{{fill:{pal['h']}}}
.i{{fill:{pal['ink']};stroke:{pal['ink']};stroke-width:.5px}}.s{{fill:{pal['ink']};font-weight:700}}
.f{{visibility:hidden;animation:k {SECONDS}s linear infinite}}
@keyframes k{{0%{{visibility:visible}}{100 / FRAMES:.4f}%{{visibility:hidden}}100%{{visibility:hidden}}}}
@media (prefers-reduced-motion:reduce){{.f{{animation:none}}.f:first-of-type{{visibility:visible}}}}
"""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" '
        f'width="{W:.0f}" height="{H:.0f}" role="img" aria-label="{NAME}">'
        f"<style>{css}</style>" + "".join(frames) + text_block(static_rows(letter, sub)) + "</svg>"
    )


if __name__ == "__main__":
    out = Path(__file__).parent / "assets"
    out.mkdir(exist_ok=True)
    for theme in ("dark", "light"):
        p = out / f"header-{theme}.svg"
        p.write_text(build(theme))
        print(p, f"{p.stat().st_size / 1024:.0f} KB")
