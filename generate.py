#!/usr/bin/env python3
"""Generate an animated pixel-art header: Midwestern birds on a wire, in Madison.

A blue jay, chickadee, cardinal, goldfinch and robin sit along a power line on
the far shore of the lake, a red-winged blackbird rides a cattail, and a skein
of geese crosses the sky. Behind them is the isthmus skyline: the Capitol dome,
the lakefront terrace below it, and the city either side.

Writes assets/header-dark.svg (night) and assets/header-light.svg (golden hour).
Pure SVG + CSS (no JS), so it animates inside GitHub's <img> sandbox.
The scene is drawn on a 228 x 76 grid and scaled up 4x.
"""
import math
import random
from pathlib import Path

GW, GH, PX = 228, 76, 4
HORIZON = 58
SHORE = 60                   # first row of water
CAPITOL_X = 134              # the dome sits in the gap between the cardinal and the goldfinch
MOON_X, MOON_Y, MOON_R = 204, 14, 9
SEED = 21

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

PALETTES = {
    "dark": dict(
        sky=["#070a1a", "#0a0f26", "#0d1633", "#111f42", "#162a50", "#1c385c",
             "#264a66", "#3a5f6d", "#5f7570", "#93866d", "#c9976a"],
        moon0="#f8f3dc", moon1="#ddd6b8",
        cloud="#101a36", cloud_e="#3d4a6e",
        tree="#141c36", b0="#1b2442", b1="#232e52", b2="#2a2440", win="#ffd76a",
        cap="#f1e9d2", cap_s="#b5ab99", gold="#ffcf4a", ter="#aeb7d2", ter_s="#5c6788",
        water0="#152246", water1="#22386a", refl="#d9cfae", sail="#9aa8cf",
        fence="#0d1326", fg="#080c19", cat="#3a2a2a",
        wire="#05070f", pole="#0a0f1f",
        star0="#f8f3dc", star1="#9db4ff", fly0="#e8ff8a", fly1="#b6f26a",
        goose="#a9b8dc", goose_m="#1c2a4a",
    ),
    "light": dict(
        sky=["#94bfe6", "#a4c7e8", "#b5cfea", "#c6d6eb", "#d7dce9", "#e7e0e1",
             "#f4e1d3", "#fcdfc0", "#ffdaad", "#ffd399", "#ffcb85"],
        moon0="#fffaf0", moon1="#f6ecd4",
        cloud="#fff8ee", cloud_e="#f3c3a4",
        tree="#5f7a4a", b0="#b9a898", b1="#9c8f8a", b2="#b97a62", win="#6f6460",
        cap="#fffdf7", cap_s="#bfae98", gold="#f2b632", ter="#f4efe4", ter_s="#a99c8c",
        water0="#7fb0d8", water1="#a9cbe6", refl="#fdf3df", sail="#ffffff",
        fence="#6b4a36", fg="#3f4d24", cat="#6b4030",
        wire="#4a3028", pole="#5d4030",
        star0="#ffffff", star1="#ffffff", fly0="#ffffff", fly1="#fff6d8",
        goose="#6b4657", goose_m="#6b4657",
    ),
}


class Canvas:
    """A grid of colour keys (palette names, or literal #rrggbb); None is transparent."""

    def __init__(self):
        self.g = [[None] * GW for _ in range(GH)]

    def px(self, x, y, key):
        x, y = int(x), int(y)
        if 0 <= x < GW and 0 <= y < GH:
            self.g[y][x] = key

    def wrap(self, x, y, key):
        """Like px, but wraps sideways: for layers that scroll and tile."""
        self.px(int(x) % GW, y, key)

    def get(self, x, y):
        return self.g[y][x] if 0 <= x < GW and 0 <= y < GH else None

    def rect(self, x, y, w, h, key):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, key)

    def paths(self, colour):
        """One <path> per colour, built from merged rectangles."""
        rects, open_ = {}, {}
        for y in range(GH):
            seen = set()
            x = 0
            while x < GW:
                key = self.g[y][x]
                if key is None:
                    x += 1
                    continue
                x0 = x
                while x < GW and self.g[y][x] == key:
                    x += 1
                tag = (key, x0, x - x0)
                seen.add(tag)
                if tag in open_ and open_[tag][1] + open_[tag][3] == y:
                    open_[tag][3] += 1
                else:
                    r = [x0, y, x - x0, 1]
                    open_[tag] = r
                    rects.setdefault(key, []).append(r)
            for tag in [t for t in open_ if t not in seen]:
                del open_[tag]
        return "".join(
            f'<path fill="{colour(key)}" d="' + "".join(f"M{x} {y}h{w}v{h}h-{w}z" for x, y, w, h in rs) + '"/>'
            for key, rs in rects.items()
        )


def dots(points, fill, extra=""):
    return f'<path fill="{fill}" d="' + "".join(f"M{x} {y}h1v1h-1z" for x, y in points) + f'"{extra}/>'


def sprite(rows, x, y):
    return "".join(f"M{x + c} {y + r}h1v1h-1z" for r, line in enumerate(rows) for c, ch in enumerate(line) if ch != ".")


def darken(hex_, f):
    return "#" + "".join(f"{int(int(hex_[i:i + 2], 16) * f):02x}" for i in (1, 3, 5))


# --- the perched birds -----------------------------------------------------------
# Two body plans, drawn facing right. Each letter is a region of plumage that a
# species colours in its own way:
#   X crest   H crown   N nape (small birds)   E eye   F face by the bill   G cheek   K bill   M throat
#   B back    S shoulder   Y under the shoulder   W wing   V wing bar
#   C breast  U belly   T tail   L legs

BIG = [
    "...........X.......",
    "..........XXHH.....",
    ".........XHHHHH....",
    ".........HHHHEFKK..",
    ".........GGGGFFK...",
    "........BGGGGMM....",
    "......BBBSSCCCCC...",
    "....BBBBSSYCCCCC...",
    "...BBBWWWWWCCCCC...",
    "..BBWWVVWWWCCCCC...",
    "..BWWWWWWWCCCCC....",
    ".TTWWVVWWUUUUU.....",
    "TTTT.WW..UUUU......",
    "TTT......L..L......",
    "TT.......L..L......",
    "T..................",
]
SMALL = [
    "......NHH...",
    ".....NNHEKK.",
    ".....GGGFK..",
    "....BGGMM...",
    "..BBSWCCCC..",
    ".BBWWVCCCC..",
    ".BWWWWCCC...",
    "TTWWW.UUU...",
    "TT....L.L...",
    "T.....L.L...",
]

INK = "#15151d"
BLUE, NAVY, WHITE = "#3f83e6", "#2255b8", "#f2f4f8"
RED, YELLOW = "#e2262d", "#ffd21f"
SPECIES = dict(
    jay=dict(plan=BIG, X=BLUE, H=BLUE, E=INK, F=WHITE, G=WHITE, K="#1c1e2c", M="#171a2e", B=BLUE, S=BLUE,
             Y=NAVY, W=NAVY, V=WHITE, C="#e9edf4", U="#cdd4e2", T=NAVY, L="#2a2c3a"),
    cardinal=dict(plan=BIG, X=RED, H=RED, E=INK, F=INK, G=RED, K="#ff8a2a", M=INK, B="#bd1f2a", S="#bd1f2a",
                  Y="#931a26", W="#931a26", V="#931a26", C=RED, U="#c9232c", T="#931a26", L="#6b4a3a"),
    robin=dict(plan=BIG, X=None, H="#2b2b33", E="#f0f0f0", F="#3a3a44", G="#3a3a44", K="#f2c230", M="#ec6a2a",
               B="#70675c", S="#70675c", Y="#544c43", W="#544c43", V="#544c43", C="#ec6a2a", U="#f2ede4",
               T="#3a3a44", L="#7a5a40"),
    blackbird=dict(plan=BIG, X=None, H=INK, E="#45455e", F=INK, G=INK, K="#2a2a36", M=INK, B=INK, S=RED,
                   Y="#ffd23a", W=INK, V=INK, C=INK, U=INK, T=INK, L="#2a2a36"),
    goldfinch=dict(plan=SMALL, H=INK, N=YELLOW, E=INK, F=YELLOW, G=YELLOW, K="#ff9d5c", M=YELLOW, B="#f2bf12", S="#f2bf12",
                   W=INK, V=WHITE, C=YELLOW, U="#fff0a8", T=INK, L="#c98a6a"),
    chickadee=dict(plan=SMALL, H=INK, N=INK, E=INK, F=WHITE, G=WHITE, K=INK, M=INK, B="#7d8794", S="#7d8794",
                   W="#5b6470", V="#dfe4ea", C="#efe6d6", U="#e3cfae", T="#4b525c", L="#4b525c"),
)


def perched(species, foot_x, foot_y, faces_right=True):
    """Three canvases for one bird: its legs, its body, and its tail (so the tail can flick)."""
    spec = SPECIES[species]
    rows = [r if faces_right else r[::-1] for r in spec["plan"]]
    legs_at = [c for c, ch in enumerate(rows[-2]) if ch == "L"]
    left = round(foot_x - sum(legs_at) / len(legs_at))
    top = foot_y - (len(rows) - 2)                           # the feet close around the perch
    filled = lambda c, r: 0 <= r < len(rows) and 0 <= c < len(rows[r]) and rows[r][c] != "." and spec.get(rows[r][c])
    parts = dict(legs=Canvas(), body=Canvas(), tail=Canvas())
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            col = spec.get(ch) if ch != "." else None
            if not col:
                continue
            if ch not in "LEK" and not all(filled(c + dx, r + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                col = darken(col, 0.74)                      # a darker rim, so pale plumage holds its shape
            parts["legs" if ch == "L" else "tail" if ch == "T" else "body"].px(left + c, top + r, col)
    return parts


def moon_rows():
    rows = []
    for y in range(MOON_Y - MOON_R, MOON_Y + MOON_R + 1):
        xs = [x for x in range(MOON_X - MOON_R, MOON_X + MOON_R + 1)
              if (x - MOON_X + 0.5) ** 2 + (y - MOON_Y + 0.5) ** 2 <= MOON_R ** 2]
        if xs:
            rows.append((xs[0], y, len(xs)))
    return rows


def wire_y(x):
    """Height of the power line: it sags from the pole's crossarm and climbs away to the right."""
    if x >= 39:
        return round(40 - 0.001765 * (x - 140) ** 2)
    return round(23 + 5 * math.sin(math.pi * (23 - x) / 90))


GOOSE_UP = ["x.....x", ".x...x.", "..xxx.."]
GOOSE_DN = ["..xxx..", ".x...x.", "x.....x"]

# (species, x of its feet, faces right, seconds per dip, seconds per tail flick, seconds per turn or 0)
ON_WIRE = [
    ("jay", 66, True, 6.3, 4.1, 0),
    ("chickadee", 93, False, 3.9, 2.9, 7.0),
    ("cardinal", 120, True, 7.1, 5.3, 0),
    ("goldfinch", 148, False, 4.3, 3.1, 9.0),
    ("robin", 177, False, 5.7, 4.7, 0),
]
CATTAIL_X, CATTAIL_TOP = 205, 52


def build_scene():
    rng = random.Random(SEED)
    wave = lambda x, k, ph: math.sin(2 * math.pi * k * x / GW + ph)

    # --- backdrop: sky and moon -----------------------------------------------
    back = Canvas()
    nsky = 11
    for y in range(HORIZON + 1):
        for x in range(GW):
            t = (y / HORIZON) ** 1.7 * (nsky - 1)
            d = math.hypot(x - MOON_X, (y - MOON_Y) * 1.15)
            t += 2.2 * max(0.0, 1 - d / 40) ** 2            # glow around the moon
            t = min(nsky - 1, t)
            i = int(t)
            if t - i > (BAYER[y % 4][x % 4] + 0.5) / 16:
                i += 1
            back.px(x, y, f"sky{min(nsky - 1, i)}")
    for x, y, n in moon_rows():
        back.rect(x, y, n, 1, "moon0")
    for cx, cy, r in ((-3, -2, 2.4), (2, 2, 1.8), (-1, 4, 1.2), (4, -4, 1.1)):   # maria
        for y in range(MOON_Y - MOON_R, MOON_Y + MOON_R + 1):
            for x in range(MOON_X - MOON_R, MOON_X + MOON_R + 1):
                if back.get(x, y) == "moon0" and (x - MOON_X - cx + 0.5) ** 2 + (y - MOON_Y - cy + 0.5) ** 2 <= r * r:
                    back.px(x, y, "moon1")
    stars = [[], [], []]
    for _ in range(80):
        x, y = rng.randrange(GW), rng.randrange(0, 40)
        k = back.get(x, y)
        if k and k.startswith("sky") and int(k[3:]) < 6:
            stars[rng.randrange(3)].append((x, y))

    # --- clouds (scroll): long thin bands low in the sky ---------------------------
    clouds = Canvas()
    for cx, cy, length in ((18, 48, 46), (70, 52, 30), (112, 46, 28), (160, 51, 50), (212, 48, 22), (40, 8, 18)):
        for r, f in enumerate((0.45, 1.0, 0.7)):
            w = int(length * f)
            x0 = cx - w // 2 + rng.randrange(-4, 5)
            for x in range(x0, x0 + w):
                clouds.wrap(x, cy + r, "cloud_e" if r == 2 else "cloud")
            for side in (-1, 1):                              # wisps trailing off each end
                x = x0 - 3 if side < 0 else x0 + w + 2
                for _ in range(rng.randrange(1, 3)):
                    n = rng.randrange(2, 5)
                    for k in range(n):
                        clouds.wrap(x + side * k, cy + r, "cloud")
                    x += side * (n + 2)

    # --- Madison: the isthmus skyline, seen across the lake ------------------------
    land = Canvas()
    land.rect(0, SHORE, GW, GH - SHORE, "water0")
    for _ in range(46):                                      # ripples
        land.rect(rng.randrange(GW), rng.randrange(SHORE + 1, GH), rng.randrange(2, 6), 1, "water1")
    for x in range(GW):                                      # trees along the whole shore
        for y in range(SHORE - 1 - (x * 7 + x // 3) % 2, SHORE):
            land.px(x, y, "tree")
    for cx, r in ((6, 5), (16, 6), (27, 4), (38, 5), (48, 4), (56, 3), (200, 4), (209, 6), (220, 5), (226, 4)):
        for y in range(SHORE - 2 * r, SHORE):
            for x in range(cx - r - 1, cx + r + 2):
                if ((x + 0.5 - cx) / (r + 0.5)) ** 2 + ((y + 0.5 - (SHORE - r * 0.9)) / r) ** 2 <= 1:
                    land.px(x, y, "tree")
    lit = []
    for x0, w, h, key in ((62, 8, 7, "b0"), (71, 6, 10, "b1"), (78, 9, 6, "b2"), (88, 7, 12, "b0"), (96, 10, 8, "b1"),
                          (107, 8, 10, "b2"), (116, 5, 6, "b0"), (149, 7, 9, "b1"), (157, 9, 12, "b0"),
                          (167, 6, 8, "b2"), (174, 10, 6, "b1"), (185, 7, 9, "b0"), (193, 6, 5, "b2")):
        land.rect(x0, SHORE - h, w, h, key)                  # downtown
        for wy in range(SHORE - h + 1, SHORE - 1, 2):
            for wx in range(x0 + 1, x0 + w - 1, 2):
                if rng.random() < 0.45:
                    land.px(wx, wy, "win")
                    lit.append(wx)
    cx = CAPITOL_X                                           # the Capitol
    land.rect(cx - 13, 52, 27, 8, "cap")                     # wings
    land.rect(cx - 13, 52, 2, 8, "cap_s")
    for x in range(cx - 10, cx + 13, 2):
        land.px(x, 54, "cap_s")
    land.rect(cx - 6, 50, 13, 2, "cap")                      # pediment
    land.rect(cx - 6, 50, 13, 1, "cap_s")
    for x in range(cx - 4, cx + 5):                          # drum, ringed with columns
        land.rect(x, 46, 1, 4, "cap" if (x - cx) % 2 == 0 else "cap_s")
    for y, half in ((45, 4), (44, 3), (43, 3), (42, 2), (41, 1)):   # dome
        land.rect(cx - half, y, 2 * half + 1, 1, "cap")
        land.px(cx - half, y, "cap_s")
        land.px(cx + half, y, "cap_s")
    land.rect(cx, 39, 1, 2, "cap")                           # lantern
    land.px(cx, 38, "gold")                                  # and the gilded statue on top
    land.rect(cx - 20, 57, 41, 1, "ter")                     # the lakefront terrace
    land.rect(cx - 22, 58, 45, 2, "ter")
    for x in range(cx - 20, cx + 21, 3):
        land.px(x, 58, "ter_s")                              # its row of arched windows
    shimmer = [[], []]                                       # reflections, broken by ripples
    for y in range(SHORE, SHORE + 9):
        half = max(1, 4 - (y - SHORE) // 3)
        for x in range(cx - half, cx + half + 1):
            if (x + y) % 3:
                shimmer[(x * 2 + y) % 2].append((x, y))
    for wx in lit:
        shimmer[wx % 2].append((wx, SHORE + 1 + (wx * 5) % 6))

    # --- pole and power line ---------------------------------------------------
    line = Canvas()
    for x in range(GW):
        if x <= 23 or x >= 39:
            line.px(x, wire_y(x), "wire")
    line.rect(30, 20, 3, GH - 20, "pole")
    line.rect(22, 24, 19, 2, "pole")
    line.rect(23, 22, 1, 2, "pole")
    line.rect(39, 22, 1, 2, "pole")

    # --- foreground: prairie grass and cattails ------------------------------------
    fg = Canvas()
    top = [72 + round(1.5 * wave(x, 3, 0) + 1.0 * wave(x, 7, 2)) for x in range(GW)]
    for x in range(GW):
        fg.rect(x, top[x], 1, GH - top[x], "fg")
    for _ in range(90):                                      # blades of grass
        x = rng.randrange(GW)
        lean = rng.choice((-1, 0, 0, 1))
        n = rng.randrange(2, 7)
        for k in range(n):
            fg.px(x + (lean if k > n // 2 else 0), top[x] - 1 - k, "fg")
    for x, tip in ((198, 57), (CATTAIL_X, CATTAIL_TOP), (213, 60), (190, 62)):   # cattails
        fg.rect(x, tip, 1, GH - tip, "fg")
        fg.rect(x - 1, tip + 2, 3, 5, "cat")
        for k in range(1, 9):                                # a long leaf arching away
            fg.px(x + 2 + k // 2, 68 - k, "fg")

    birds = [dict(dip=dip, flick=flick, turn=turn,
                  a=perched(name, x, wire_y(x), right), b=perched(name, x, wire_y(x), not right) if turn else None)
             for name, x, right, dip, flick, turn in ON_WIRE]
    birds.append(dict(dip=6.7, flick=3.7, turn=0, a=perched("blackbird", CATTAIL_X, CATTAIL_TOP, False), b=None))

    geese = [(0, 0), (9, -3), (10, 3), (19, -6), (21, 6), (31, -9), (30, 9)]   # a V, leader first
    flies = [dict(x=rng.randrange(6, GW - 6), y=rng.randrange(48, GH - 5), kind=i % 3,
                  dur=rng.uniform(6, 11), delay=rng.uniform(0, 11)) for i in range(16)]
    return dict(back=back, stars=stars, clouds=clouds, land=land, shimmer=shimmer, line=line, fg=fg,
                birds=birds, geese=geese, flies=flies)


def build(theme, sc):
    pal = PALETTES[theme]

    def colour(key):
        if key.startswith("#"):
            return key
        return pal["sky"][int(key[3:])] if key.startswith("sky") else pal[key]

    css = f"""
.tw{{animation:tw 3.8s step-end infinite}}
@keyframes tw{{0%{{opacity:1}}55%{{opacity:.25}}80%{{opacity:.7}}}}
.drift{{animation:drift 240s steps({GW}) infinite}}
@keyframes drift{{from{{transform:translateX(0)}}to{{transform:translateX(-{GW}px)}}}}
.geese{{animation:fly 48s steps(300) infinite}}
@keyframes fly{{from{{transform:translateX(0)}}to{{transform:translateX(-300px)}}}}
.up{{animation:up .7s step-end infinite}}.dn{{visibility:hidden;animation:dn .7s step-end infinite}}
@keyframes up{{0%{{visibility:visible}}50%{{visibility:hidden}}}}
@keyframes dn{{0%{{visibility:hidden}}50%{{visibility:visible}}}}
.dip{{animation:dip 6s step-end infinite}}
@keyframes dip{{0%{{transform:translateY(0)}}70%{{transform:translateY(1px)}}74%{{transform:translateY(0)}}82%{{transform:translateY(1px)}}86%{{transform:translateY(0)}}}}
.flick{{animation:flick 4s step-end infinite}}
@keyframes flick{{0%{{transform:translateY(0)}}40%{{transform:translateY(-1px)}}45%{{transform:translateY(0)}}50%{{transform:translateY(-1px)}}55%{{transform:translateY(0)}}}}
.ta{{animation:ta 8s step-end infinite}}.tb{{visibility:hidden;animation:tb 8s step-end infinite}}
@keyframes ta{{0%{{visibility:visible}}58%{{visibility:hidden}}84%{{visibility:visible}}}}
@keyframes tb{{0%{{visibility:hidden}}58%{{visibility:visible}}84%{{visibility:hidden}}}}
.sh{{animation:sh 2.2s step-end infinite}}
@keyframes sh{{0%{{opacity:1}}50%{{opacity:.3}}}}
.boat{{animation:boat 150s steps(240) infinite;animation-delay:-52s}}
@keyframes boat{{from{{transform:translateX(0)}}to{{transform:translateX(240px)}}}}
.shoot{{opacity:0;animation:shoot 17s linear infinite}}
@keyframes shoot{{0%,90%{{opacity:0;transform:translate(0,0)}}91%{{opacity:1}}96%{{opacity:1}}98%,100%{{opacity:0;transform:translate(-44px,22px)}}}}
.fl0{{animation:fl0 9s steps(24) infinite;opacity:0}}.fl1{{animation:fl1 9s steps(24) infinite;opacity:0}}.fl2{{animation:fl2 9s steps(24) infinite;opacity:0}}
@keyframes fl0{{0%{{transform:translate(0,0);opacity:0}}20%{{opacity:1}}45%{{opacity:.2}}70%{{opacity:1}}100%{{transform:translate(-18px,-9px);opacity:0}}}}
@keyframes fl1{{0%{{transform:translate(0,0);opacity:0}}25%{{opacity:1}}50%{{opacity:.2}}75%{{opacity:1}}100%{{transform:translate(14px,-12px);opacity:0}}}}
@keyframes fl2{{0%{{transform:translate(0,0);opacity:0}}30%{{opacity:1}}60%{{opacity:.3}}80%{{opacity:1}}100%{{transform:translate(-10px,-15px);opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.fl0,.fl1,.fl2{{opacity:.8}}}}
"""
    parts = [sc["back"].paths(colour)]
    if theme == "dark":
        for i, pts in enumerate(sc["stars"]):
            if pts:
                parts.append(dots(pts, pal["star0" if i < 2 else "star1"],
                                  f' class="tw" style="animation-delay:-{i * 1.3:.1f}s"'))
        parts.append(f'<path class="shoot" fill="{pal["star0"]}" d="M96 5h1v1h-1zM97 4h1v1h-1zM98 4h1v1h-1zM99 3h2v1h-2z"/>')

    def geese(fill):
        """A skein of geese: starts off-screen right and crosses in front of the moon."""
        out = []
        for i, (x, y) in enumerate(sc["geese"]):
            d = f"animation-delay:-{(i * 0.23) % 0.7:.2f}s"
            out.append(f'<path class="up" fill="{fill}" style="{d}" d="{sprite(GOOSE_UP, 232 + x, 10 + y)}"/>'
                       f'<path class="dn" fill="{fill}" style="{d}" d="{sprite(GOOSE_DN, 232 + x, 12 + y)}"/>')
        return '<g class="geese">' + "".join(out) + "</g>"

    parts.append(geese(pal["goose"]))
    parts.append(f'<g clip-path="url(#m)">{geese(pal["goose_m"])}</g>')  # dark silhouettes while over the moon
    body = sc["clouds"].paths(colour)
    parts.append(f'<g class="drift"><g>{body}</g><g transform="translate({GW} 0)">{body}</g></g>')
    parts.append(sc["land"].paths(colour))
    parts.append(dots(sc["shimmer"][0], pal["refl"], ' class="sh"')
                 + dots(sc["shimmer"][1], pal["refl"], ' class="sh" style="animation-delay:-1.1s"'))
    parts.append(f'<path class="boat" fill="{pal["sail"]}" d="{sprite([".x..", ".xx.", ".xxx", "xxxx"], -6, 61)}"/>')
    parts.append(sc["line"].paths(colour))

    def bird(b, pose):
        p = b[pose]
        return (p["legs"].paths(colour)
                + f'<g class="dip" style="animation-duration:{b["dip"]}s;animation-delay:-{b["dip"] * 0.37:.2f}s">'
                + p["body"].paths(colour)
                + f'<g class="flick" style="animation-duration:{b["flick"]}s;animation-delay:-{b["flick"] * 0.61:.2f}s">'
                + p["tail"].paths(colour) + "</g></g>")

    def stage(b):
        if not b["turn"]:
            return bird(b, "a")
        t = f'animation-duration:{b["turn"]}s'
        return f'<g class="ta" style="{t}">{bird(b, "a")}</g><g class="tb" style="{t}">{bird(b, "b")}</g>'

    parts.extend(stage(b) for b in sc["birds"][:-1])
    parts.append(sc["fg"].paths(colour))
    parts.append(stage(sc["birds"][-1]))                     # the blackbird, on its cattail
    for m in sc["flies"]:
        parts.append(f'<path class="fl{m["kind"]}" fill="{pal["fly0" if m["kind"] else "fly1"]}" '
                     f'd="M{m["x"]} {m["y"]}h1v1h-1z" style="animation-duration:{m["dur"]:.1f}s;animation-delay:-{m["delay"]:.1f}s"/>')

    w, h = GW * PX, GH * PX
    moon = "".join(f"M{x} {y}h{n}v1h-{n}z" for x, y, n in moon_rows())
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="Pixel art: a blue jay, chickadee, cardinal, goldfinch and robin perch on a power line '
        f'across the lake from the Madison skyline and Capitol dome while geese fly past">'
        f'<style>{css}</style><defs><clipPath id="c"><rect width="{w}" height="{h}" rx="8"/></clipPath>'
        f'<clipPath id="m"><path d="{moon}"/></clipPath></defs>'
        f'<g clip-path="url(#c)"><g transform="scale({PX})" shape-rendering="crispEdges">'
        + "".join(parts) + "</g></g></svg>"
    )


if __name__ == "__main__":
    out = Path(__file__).parent / "assets"
    out.mkdir(exist_ok=True)
    scene = build_scene()
    for theme in ("dark", "light"):
        p = out / f"header-{theme}.svg"
        p.write_text(build(theme, scene))
        print(p.name, f"{p.stat().st_size / 1024:.0f} KB")
