#!/usr/bin/env python3
"""Generate an animated pixel-art header for a GitHub profile README: a lone
traveller on a cliff, looking out over ruins and water at a low sun.

Writes assets/header-dark.svg (night) and assets/header-light.svg (dawn).
Pure SVG + CSS (no JS), so it animates inside GitHub's <img> sandbox.
The scene is drawn on a 228 x 76 grid and scaled up 4x.
"""
import math
import random
from pathlib import Path

GW, GH, PX = 228, 76, 4
HORIZON = 58                 # waterline
SUN_X, SUN_Y, SUN_R = 150, 45, 18
SEED = 7

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

PALETTES = {
    "dark": dict(
        sky=["#0f0b20", "#160e30", "#201343", "#311858", "#481d6b", "#692678",
             "#92307f", "#bb407d", "#dd5c7d", "#f28683", "#fab094"],
        sun0="#fff1d6", sun1="#ffd3b3",
        far_s="#9a427f", far_l="#c95f84",
        mid_s="#4c2470", mid_l="#6d2f7d", mid_r="#a8548f",
        near_s="#2a1650", near_l="#3a1c60", near_r="#5c2d79",
        water0="#34195c", water1="#2a1650", water2="#481d6b",
        glint0="#fab094", glint1="#fff1d6",
        fg="#0d0919", fg_r="#2c1a4c",
        star0="#fff1d6", star1="#b9a8ff",
        mist="#f28683", mist_op=0.16,
        mint="#7ee0c3", amber="#ffc857", ember="#ff8fa3",
        cloak="#efe6d5", cloak_s="#b5a6c8", face="#1a1030", staff="#7b6a99", boot="#1a1030",
        bird="#201343",
    ),
    "light": dict(
        sky=["#b7cfec", "#c1d2ee", "#ccd5ef", "#d7d8f0", "#e2daee", "#ecdcea",
             "#f5dee2", "#fbe1d8", "#ffe6cc", "#ffecc2", "#fff3c6"],
        sun0="#fffdf2", sun1="#fff3c9",
        far_s="#c5b8e6", far_l="#e2d3f0",
        mid_s="#9c8fd2", mid_l="#b8a8e0", mid_r="#e6dbf5",
        near_s="#6a61ae", near_l="#7f75c0", near_r="#a99fdc",
        water0="#c4cff1", water1="#b5c2ea", water2="#d6dcf6",
        glint0="#ffecc2", glint1="#fffdf2",
        fg="#2a295a", fg_r="#4b478f",
        star0="#ffffff", star1="#ffffff",
        mist="#ffffff", mist_op=0.4,
        mint="#3fe0b5", amber="#ff9d3c", ember="#ff8fa3",
        cloak="#fff8ea", cloak_s="#cfc3e6", face="#2a295a", staff="#4b478f", boot="#2a295a",
        bird="#6a61ae",
    ),
}


class Canvas:
    """A grid of colour keys; None is transparent."""

    def __init__(self):
        self.g = [[None] * GW for _ in range(GH)]

    def px(self, x, y, key):
        if 0 <= x < GW and 0 <= y < GH:
            self.g[y][x] = key

    def get(self, x, y):
        return self.g[y][x] if 0 <= x < GW and 0 <= y < GH else None

    def rect(self, x, y, w, h, key):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, key)

    def paths(self, colour):
        """One <path> per colour, built from merged rectangles."""
        rects = {}   # key -> list of [x, y, w, h]
        open_ = {}   # (key, x, w) -> rect still growing downward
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
        out = []
        for key, rs in rects.items():
            d = "".join(f"M{x} {y}h{w}v{h}h-{w}z" for x, y, w, h in rs)
            out.append(f'<path fill="{colour(key)}" d="{d}"/>')
        return "".join(out)


def dots(points, fill, extra=""):
    d = "".join(f"M{x} {y}h1v1h-1z" for x, y in points)
    return f'<path fill="{fill}" d="{d}"{extra}/>'


def ridge(rng, n, lo, hi, slope=(0.5, 1.3)):
    """A jagged skyline: the upper envelope of n triangular peaks.

    Returns (height per column, apex x of the peak that owns each column).
    """
    peaks = []
    for i in range(n):
        x = (i + rng.uniform(0.15, 0.85)) * GW / n
        peaks.append((x, rng.uniform(lo, hi), rng.uniform(*slope), rng.uniform(*slope)))
    heights, owners = [], []
    for x in range(GW):
        best, who = 0.0, peaks[0][0]
        for px, h, sl, sr in peaks:
            v = h - (sl if x < px else sr) * abs(x - px)
            if v > best:
                best, who = v, px
        heights.append(int(round(best)))
        owners.append(who)
    return heights, owners


def paint_ridge(cv, base, heights, owners, shade, lit, rim=None):
    """Fill a mountain layer; the side of each peak that faces the sun is lighter."""
    for x in range(GW):
        top = base - heights[x]
        apex = owners[x]
        toward_sun = 1 if SUN_X > apex else -1
        for y in range(top, GH):
            # the lit face spreads out below the apex, so the ridge line slants
            facing = (x - apex) * toward_sun > -(y - top) * 0.45 - 0.5
            cv.px(x, y, lit if facing else shade)
        if rim:
            nxt = heights[x + toward_sun] if 0 <= x + toward_sun < GW else heights[x]
            if (x - apex) * toward_sun >= 0 and nxt <= heights[x]:
                cv.px(x, top, rim)


def build_scene():
    rng = random.Random(SEED)
    layers = {}  # name -> svg fragment builder taking a palette

    # --- backdrop: sky, sun, the far ring and the farthest range -------------
    back = Canvas()
    nsky = 11
    for y in range(HORIZON + 2):
        for x in range(GW):
            t = (y / HORIZON) ** 1.5 * (nsky - 1)
            d = math.hypot(x - SUN_X, (y - SUN_Y) * 1.5)
            t += 2.6 * max(0.0, 1 - d / 62) ** 2          # warm glow around the sun
            t = min(nsky - 1, t)
            i = int(t)
            if t - i > (BAYER[y % 4][x % 4] + 0.5) / 16:
                i += 1
            back.px(x, y, f"sky{min(nsky - 1, i)}")
    for y in range(SUN_Y - SUN_R, SUN_Y + SUN_R + 1):
        for x in range(SUN_X - SUN_R, SUN_X + SUN_R + 1):
            if (x - SUN_X + 0.5) ** 2 + (y - SUN_Y + 0.5) ** 2 <= SUN_R ** 2:
                low = (y - SUN_Y) / SUN_R
                back.px(x, y, "sun1" if low > (BAYER[y % 4][x % 4] + 0.5) / 16 else "sun0")

    # a colossal broken ring on the horizon
    ring_x, ring_y, ring_out, ring_in = 74, 52, 27, 23
    gaps = [(-0.2, 0.42), (1.02, 1.18), (2.62, 3.4)]      # radians, measured from "east"
    for y in range(ring_y - ring_out, ring_y + 1):
        for x in range(ring_x - ring_out, ring_x + ring_out + 1):
            r = math.hypot(x - ring_x + 0.5, y - ring_y + 0.5)
            if ring_in <= r <= ring_out:
                a = math.atan2(ring_y - y - 0.5, x - ring_x + 0.5)
                if any(g0 <= a <= g1 for g0, g1 in gaps):
                    continue
                back.px(x, y, "far_l" if r > ring_out - 1.6 and a < 1.6 else "far_s")

    far_h, far_o = ridge(rng, 9, 6, 17, (0.35, 0.9))
    paint_ridge(back, HORIZON, far_h, far_o, "far_s", "far_l")
    # a few far spires
    for sx, sh in ((118, 13), (123, 8), (186, 16), (191, 10)):
        top = HORIZON - far_h[sx] - sh
        back.rect(sx, top, 2, sh + 2, "far_s")
        back.px(sx, top - 1, "far_s")

    stars = [[], [], []]
    for _ in range(70):
        x, y = rng.randrange(GW), rng.randrange(0, 34)
        if str(back.get(x, y)).startswith("sky") and int(back.get(x, y)[3:]) < 6:
            stars[rng.randrange(3)].append((x, y))

    # loose shards hanging in the ring's gaps
    shards = [[(101, 36), (102, 36), (102, 37)], [(96, 30), (97, 30)], [(58, 27), (59, 27), (59, 28), (60, 28)],
              [(47, 47), (48, 47), (47, 48)]]

    birds = [(250, 20), (257, 23), (263, 19), (296, 27), (303, 25)]

    # --- middle range, with towers -------------------------------------------
    mid = Canvas()
    mid_h, mid_o = ridge(rng, 7, 5, 14, (0.45, 1.1))
    paint_ridge(mid, HORIZON + 1, mid_h, mid_o, "mid_s", "mid_l", "mid_r")
    tower_lights = []
    for tx, tw, th in ((22, 3, 12), (97, 4, 19), (104, 2, 9), (171, 3, 15), (214, 4, 11)):
        top = HORIZON + 1 - min(mid_h[tx:tx + tw]) - th
        mid.rect(tx, top, tw, th + 4, "mid_s")
        lit_x = tx + tw - 1 if SUN_X > tx else tx
        for y in range(top, top + th + 4):
            mid.px(lit_x, y, "mid_l")
        mid.px(tx + (0 if SUN_X > tx else tw - 1), top - 1, "mid_s")   # broken crown
        tower_lights.append((tx + tw // 2 - (1 if tw > 2 and SUN_X > tx else 0), top + 3))
        if th > 12:
            tower_lights.append((tx + tw // 2 - (1 if tw > 2 and SUN_X > tx else 0), top + 8))

    # --- water and the near shore --------------------------------------------
    low = Canvas()
    for y in range(HORIZON, GH):
        for x in range(GW):
            low.px(x, y, "water0")
    for _ in range(46):
        y = rng.randrange(HORIZON + 1, GH)
        x = rng.randrange(GW)
        low.rect(x, y, rng.randrange(4, 16), 1, rng.choice(("water1", "water1", "water2")))
    # the sun's reflection: short dashes that widen toward the viewer; some are
    # fixed, the rest alternate between two frames so the water shimmers
    glint = [[], []]
    low.rect(SUN_X - 4, HORIZON, 8, 1, "glint1")
    for y in range(HORIZON + 1, GH):
        depth = y - HORIZON
        spread = 3 + depth * 0.85
        for _ in range(2 + depth // 4):
            w = rng.randrange(2, 4 + depth // 3)
            x = int(SUN_X + rng.uniform(-spread, spread) - w / 2)
            k = rng.random()
            if k < 0.34:
                low.rect(x, y, w, 1, "glint1" if abs(x + w / 2 - SUN_X) < spread * 0.35 else "glint0")
            else:
                glint[0 if k < 0.67 else 1] += [(x + i, y) for i in range(w)]
    near_h, near_o = ridge(rng, 6, 0, 5, (0.25, 0.6))
    for x in range(GW):
        # the shore opens up under the sun so its reflection reaches the horizon
        gap = max(0.0, 1 - abs(x - SUN_X) / 34)
        near_h[x] = max(0, int(round(near_h[x] * (1 - gap) ** 2)))
    for x in range(GW):
        if near_h[x] > 0:
            top = HORIZON + 1 - near_h[x]
            for y in range(top, HORIZON + 1):
                low.px(x, y, "near_l" if (x - near_o[x]) * (1 if SUN_X > near_o[x] else -1) > 0 else "near_s")
            low.px(x, top, "near_r")

    # --- foreground: cliff, ruined pillars, the traveller ---------------------
    fg = Canvas()
    ground = {}
    for x in range(0, 74):                                # left cliff
        top = 57 + (1 if x % 13 > 9 else 0) if x < 60 else 57 + int((x - 60) * 1.9)
        ground[x] = top
        for y in range(top, GH):
            fg.px(x, y, "fg")
        if x < 61:
            fg.px(x, top, "fg_r")
    for x in range(160, GW):                              # right bank
        top = GH - 1 - int((x - 160) * 0.2 + (1 if x % 11 > 7 else 0))
        ground[x] = top
        for y in range(top, GH):
            fg.px(x, y, "fg")
        fg.px(x, top, "fg_r")
    for _ in range(26):                                   # grass
        x = rng.choice([rng.randrange(0, 58), rng.randrange(162, GW)])
        for k in range(rng.randrange(1, 3)):
            fg.px(x, ground[x] - 1 - k, "fg")

    pillar_lights = []
    for px0, pw, ptop in ((196, 9, 17), (213, 6, 40)):    # ruined pillars
        for x in range(px0, px0 + pw):
            jag = (x * 7 + px0) % 4 if x - px0 > 1 else 0
            for y in range(ptop + jag, ground[x] + 1):
                fg.px(x, y, "fg")
        for y in range(ptop, ground[px0]):
            fg.px(px0, y, "fg_r")                         # sun-side edge
        fg.rect(px0 - 1, ptop + 5, pw + 2, 1, "fg")       # a band course
        fg.px(px0 - 1, ptop + 5, "fg_r")
        cx = px0 + pw // 2
        pillar_lights += [(cx, ptop + 10), (cx, ptop + 12), (cx, ptop + 16)] if pw > 6 else [(cx, ptop + 9)]
    for bx, by, bw, bh in ((186, 0, 5, 3), (179, 0, 3, 2), (207, 0, 4, 2)):   # fallen blocks
        gy = min(ground[x] for x in range(bx, bx + bw))
        fg.rect(bx, gy - bh, bw, bh + 2, "fg")
        fg.rect(bx, gy - bh, bw, 1, "fg_r")

    # the traveller, facing the sun; H hood, F face, S scarf, C cloak, D cloak in shade, T staff, B boot
    sprite = [
        "...HH.....",
        "..HHHH..TT",
        "..HHFF..T.",
        "..SSSS..T.",
        "..CCCC..T.",
        "..CCCCC.T.",
        "..CCDCCTT.",
        "..CCDC..T.",
        "..CCDC..T.",
        "..CCDC..T.",
        "..C..C..T.",
        "..B..B..T.",
    ]
    ox, oy = 44, 57 - len(sprite)
    key = dict(H="cloak", F="face", S="amber", C="cloak", D="cloak_s", T="staff", B="boot")
    for r, line in enumerate(sprite):
        for c, ch in enumerate(line):
            if ch != ".":
                fg.px(ox + c, oy + r, key[ch])
    lantern = [(ox + 9, oy + 2), (ox + 9, oy + 3)]
    halo = [(ox + 8, oy + 3), (ox + 10, oy + 2), (ox + 10, oy + 3), (ox + 9, oy + 4), (ox + 9, oy + 1), (ox + 10, oy + 4)]
    scarf = [  # three frames of the scarf tail streaming out behind
        [(1, 3), (0, 3), (-1, 4), (-2, 4)],
        [(1, 3), (0, 4), (-1, 4), (-2, 3), (-3, 3)],
        [(1, 3), (0, 3), (-1, 3), (-2, 4), (-3, 5)],
    ]
    scarf = [[(ox + dx, oy + dy) for dx, dy in f] for f in scarf]

    # --- drifting things -----------------------------------------------------
    def mist_band(y0, y1, count):
        segs = []
        for _ in range(count):
            x, y, w = rng.randrange(GW), rng.randrange(y0, y1), rng.randrange(8, 30)
            for off in (0, GW):                           # repeated once so the loop is seamless
                segs.append((x + off, y, w))
        return "".join(f"M{x} {y}h{w}v1h-{w}z" for x, y, w in segs)

    mists = [mist_band(46, 55, 9), mist_band(56, 62, 7)]

    motes = []
    for i in range(18):
        motes.append(dict(x=rng.randrange(30, GW + 20), y=rng.randrange(26, GH - 2), kind=i % 4,
                          dur=rng.uniform(7, 13), delay=rng.uniform(0, 13),
                          col=("mint", "mint", "amber", "ember")[i % 4]))

    return dict(back=back, mid=mid, low=low, fg=fg, stars=stars, shards=shards, birds=birds,
                tower_lights=tower_lights, pillar_lights=pillar_lights, glint=glint, lantern=lantern,
                halo=halo, scarf=scarf, mists=mists, motes=motes)


MOTE_PATHS = [(-46, -18), (-60, -9), (-34, -26), (-52, -14)]   # px drifted over one life


def frames(blocks, seconds):
    """Show each block in turn; `seconds` is the length of the whole cycle."""
    n = len(blocks)
    out = []
    for i, b in enumerate(blocks):
        out.append(f'<g class="f f{n}" style="animation-duration:{seconds}s;'
                   f'animation-delay:{-((n - i) % n) * seconds / n:.3f}s">{b}</g>')
    return "<g>" + "".join(out) + "</g>"


def build(theme, sc):
    pal = PALETTES[theme]

    def colour(key):
        return pal["sky"][int(key[3:])] if key.startswith("sky") else pal[key]

    css = f"""
.f{{visibility:hidden;animation:k2 1s linear infinite}}
.f2{{animation-name:k2}}.f3{{animation-name:k3}}
@keyframes k2{{0%{{visibility:visible}}50%{{visibility:hidden}}100%{{visibility:hidden}}}}
@keyframes k3{{0%{{visibility:visible}}33.333%{{visibility:hidden}}100%{{visibility:hidden}}}}
.tw{{animation:tw 3.6s step-end infinite}}
@keyframes tw{{0%{{opacity:1}}55%{{opacity:.25}}80%{{opacity:.7}}}}
.pulse{{animation:pulse 3.2s ease-in-out infinite alternate}}
@keyframes pulse{{from{{opacity:.3}}to{{opacity:1}}}}
.bob{{animation:bob 5s steps(2,jump-none) infinite alternate}}
@keyframes bob{{from{{transform:translateY(0)}}to{{transform:translateY(-2px)}}}}
.mist{{animation:drift 70s steps({GW}) infinite}}
@keyframes drift{{to{{transform:translateX(-{GW}px)}}}}
.birds{{animation:fly 48s steps(330) infinite}}
@keyframes fly{{to{{transform:translateX(-330px)}}}}
"""
    for i, (dx, dy) in enumerate(MOTE_PATHS):
        css += (f".m{i}{{animation:m{i} 10s steps({abs(dx)}) infinite;opacity:0}}"
                f"@keyframes m{i}{{0%{{transform:translate(0,0);opacity:0}}12%{{opacity:1}}75%{{opacity:1}}"
                f"100%{{transform:translate({dx}px,{dy}px);opacity:0}}}}\n")
    css += ("@media (prefers-reduced-motion:reduce){*{animation:none!important}"
            ".f:first-of-type{visibility:visible}.m0,.m1,.m2,.m3{opacity:.8}}\n")

    parts = [sc["back"].paths(colour)]
    for i, pts in enumerate(sc["stars"]):
        if pts:
            parts.append(dots(pts, pal["star0" if i < 2 else "star1"],
                              f' class="tw" style="animation-delay:-{i * 1.3:.1f}s"'))
    for i, pts in enumerate(sc["shards"]):
        parts.append(dots(pts, pal["far_s"], f' class="bob" style="animation-delay:-{i * 1.7:.1f}s"'))
    wings_up = "".join(f"M{x} {y}h1v1h-1zM{x + 1} {y + 1}h1v1h-1zM{x + 2} {y}h1v1h-1z" for x, y in sc["birds"])
    wings_dn = "".join(f"M{x} {y + 1}h3v1h-3z" for x, y in sc["birds"])
    parts.append('<g class="birds">' + frames(
        [f'<path fill="{pal["bird"]}" d="{wings_up}"/>', f'<path fill="{pal["bird"]}" d="{wings_dn}"/>'], 0.9) + "</g>")

    parts.append(sc["mid"].paths(colour))
    parts.append(dots(sc["tower_lights"], pal["mint"], ' class="pulse"'))
    parts.append(f'<path class="mist" fill="{pal["mist"]}" opacity="{pal["mist_op"]}" d="{sc["mists"][0]}"/>')

    parts.append(sc["low"].paths(colour))
    parts.append(frames([dots(sc["glint"][0], pal["glint0"]), dots(sc["glint"][1], pal["glint1"])], 1.4))
    parts.append(f'<path class="mist" fill="{pal["mist"]}" opacity="{pal["mist_op"] * 0.7:.2f}" '
                 f'style="animation-duration:46s" d="{sc["mists"][1]}"/>')

    parts.append(sc["fg"].paths(colour))
    parts.append(dots(sc["pillar_lights"], pal["mint"], ' class="pulse" style="animation-delay:-1.4s"'))
    parts.append(frames([dots(f, pal["amber"]) for f in sc["scarf"]], 0.66))
    parts.append(dots(sc["halo"], pal["mint"], ' class="pulse" opacity=".35" style="animation-duration:1.8s"'))
    parts.append(dots(sc["lantern"], pal["mint"]))

    for m in sc["motes"]:
        parts.append(f'<path class="m{m["kind"]}" fill="{pal[m["col"]]}" d="M{m["x"]} {m["y"]}h1v1h-1z" '
                     f'style="animation-duration:{m["dur"]:.1f}s;animation-delay:-{m["delay"]:.1f}s"/>')

    w, h = GW * PX, GH * PX
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="Pixel art: a traveller with a lantern stands on a cliff above ruins and water, facing a low sun">'
        f'<style>{css}</style><defs><clipPath id="c"><rect width="{w}" height="{h}" rx="8"/></clipPath></defs>'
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
