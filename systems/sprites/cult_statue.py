"""The goddess in her temple: Athena, gilded and painted, on a base with a carved procession.

She is about four times as tall as a villager. Everything here is on the single pixel grid
(see ``paint``). The figure is built up from the back: spear, dress, snake and shield, then
arms, aegis and head. Heights are measured from the top of the base.
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery
from systems.sprites.doric import BLUE, OCHRE, RED, STUCCO
from systems.sprites.paint import (
    Array, Picture, box, distance, dome, fractal, grid, light, limb, noise, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pediment import owl
from systems.sprites.pixel_art import cached

T = s.TILE

GOLD = Ramp((84, 48, 34), (140, 90, 42), (196, 142, 58), (234, 188, 94), (255, 234, 164))
IVORY = Ramp((116, 84, 78), (166, 130, 112), (206, 174, 146), (232, 208, 178), (248, 234, 208))
AEGIS = Ramp((24, 42, 54), (36, 66, 76), (56, 94, 98), (92, 132, 126), (150, 182, 164))
SERPENT = Ramp((38, 44, 38), (64, 78, 52), (100, 116, 66), (146, 156, 88), (200, 204, 136))
SHAFT = Ramp((52, 36, 34), (86, 60, 46), (126, 92, 62), (166, 128, 84), (206, 170, 118))
RELIEF = Ramp((116, 100, 100), (164, 146, 134), (206, 190, 166), (232, 220, 196), (250, 242, 222))
LINE = (52, 30, 38)                 # brows and eyes

BASE = 40                           # px from the bottom of the sprite to her feet
FRONT = 21                          # height of the carved front of the base

# Her face under the rim of the helmet. Digits are ivory, dark to light; b k brows and eyes,
# which look past us to the side, r the mouth
_FACE = (
    "..45566655433..",
    ".4567777776543.",
    ".4577777776543.",
    ".45bbb77bbb543.",
    ".4677787766643.",
    ".465bb87bbb543.",
    ".467kk87ekk643.",
    ".4677787666543.",
    ".4577788666543.",
    "..467776566543.",
    "..46777666543..",
    "..4577rrrr543..",
    "...467755543...",
    "....5677643....",
    "....4566543....",
    "......455......",
)

# The head of Medusa that turns enemies to stone, here with her tongue out
_GORGON = (
    ".gGgGgG.",
    "gwwwwwwG",
    "gkwwwwkG",
    "gwwwwwwG",
    "Gwkrrkwg",
    ".GwrrwG.",
    "..G..G..",
)

# People of the village bring gifts: a girl with a basket, a man with a goat, a piper, a boy
# with a branch, a woman with a jar, an old man on his stick
_PROCESSION = (
    ("..ooo..", "...e...", "..ded..", ".dcdb..", "..dcb..", "..dcb..", "..dcb..", ".ddcb..",
     ".ddcbb.", ".ddcbb.", ".d..b.."),
    ("...e....", "..dee...", "..dcb...", ".ddcd...", ".dcb.dd.", ".dcb..e.", ".dcb.b..",
     "..dcddcb", "..dcdcbb", "..d.b..b", ".dd.b..b"),
    ("...e...", "..deeoo", "..dcdoo", ".dcdd..", ".dcb...", ".dcb...", ".dcb...", ".dcbb..",
     ".d.b...", ".d.b...", ".d..b.."),
    (".....g.", "..e.gog", ".de..g.", ".dcddo.", ".dcb.o.", ".dcb...", ".ddcb..", "..d.b..",
     "..d.b..", ".dd.b.."),
    ("..oo...", "..oo...", "...e.d.", "..dede.", ".dcdb..", "..dcb..", "..dcb..", "..dcb..",
     ".ddcbb.", ".ddcbb.", ".d..b.."),
    ("..e....", ".dee...", ".ddcd.o", ".dcb.do", ".dcb..o", ".dcbb.o", ".dcbb.o", ".dccb.o",
     ".d..b.o", ".d..b.o"),
)


@cached
def athena_statue(w: int = 4, h: int = 6, variant: int = 0) -> object:
    """Athena with her owl, shield, spear and the snake that guards her city."""
    pic = Picture(w * T, h * T)
    seed = ("athena", variant)
    cx = w * T / 2
    foot = h * T - BASE
    _base(pic, cx, h * T - 3.0, *seed)
    _spear(pic, cx, foot, *seed)
    _dress(pic, cx, foot, *seed)
    _shield(pic, cx + 34, foot - 21, 21.5, *seed)
    _snake(pic, cx - 33, foot + 1)
    _arms(pic, cx, foot, *seed)
    _aegis(pic, cx, foot, *seed)
    _head(pic, cx, foot - 101, *seed)
    owl(pic, cx - 32, foot - 73, *seed, small=True)
    pic.outline(0.5, 0.12)
    return pic.surface()


def statue_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    """The lowest slab of the base."""
    return [(w * T // 2 - 60, h * T - 32, 120, 29)]


# ── The base ─────────────────────────────────────────────────────────────────

def _base(pic: Picture, cx: float, foot: float, *seed: object) -> None:
    """A step and a block of marble; on its front the village walks up to the goddess."""
    shape = pic.shape
    y, x = grid(shape)
    grain = speckle(shape, "base", *seed, stretch=(1, 2))
    rough = fractal(shape, 6, "base", *seed)
    side = -0.05 * (x - cx) / 56

    def slab(half: float, base: float, front: float, deep: float, bright: float = 0.0) -> None:
        top = box(shape, cx - half, base - front - deep, 2 * half, deep)
        face = box(shape, cx - half, base - front, 2 * half, front)
        pic.paint(top, tones(light(1.2 * rough) + 0.10 + bright, RELIEF, grain, 0.04))
        pic.paint(face, tones(light(1.4 * rough) - 0.20 + side + bright, RELIEF, grain, 0.04))
        pic.paint(face & (y < base - front + 1), RELIEF.glow, 0.5)

    slab(61, foot, 5, 5)
    pic.shade(box(shape, cx - 57, foot - 8, 116, 2.4), 0.30)
    bottom = foot - 7
    slab(56, bottom, FRONT, 9)
    top = bottom - FRONT
    # Mouldings, painted, and between them the carved field on its blue ground
    pic.paint(box(shape, cx - 57.5, top - 1, 115, 3), tones(0.80 + side, RELIEF, grain, 0.04))
    pic.shade(box(shape, cx - 56, top + 2, 112, 1), 0.4)
    field = box(shape, cx - 53, top + 4, 106, FRONT - 8)
    worn = fractal(shape, 5, "worn", *seed)
    pic.paint(field, tones(0.34 + 0.5 * (worn - 0.5) + side, BLUE, grain, 0.05))
    pic.shade(field & (y < top + 5.5), 0.35)
    for line in (top + 3.4, bottom - 3.0):
        stripe = box(shape, cx - 54.5, line - 0.5, 109, 1)
        pic.paint(stripe & (worn > 0.3), GOLD.mid)
    tongue = box(shape, cx - 56, bottom - 2.4, 112, 2.4) & (np.floor(x) % 4 < 2)
    pic.paint(tongue & (worn > 0.34), RED.mid, 0.8)
    colors = {"b": RELIEF.dark, "c": RELIEF.mid, "d": RELIEF.light, "e": RELIEF.glow,
              "o": GOLD.light, "g": (112, 132, 82)}
    feet = int(bottom - 4)
    order = (3, 0, 1, 4, 2, 0, 5, 4, 3, 1, 0)
    left = cx - 50
    for index, kind in enumerate(order):
        rows = _PROCESSION[kind]
        for lift in (1, 0):                             # first the shadow, then the figure
            for row, marks in enumerate(rows):
                for column, mark in enumerate(marks):
                    if mark == ".":
                        continue
                    px, py = int(left) + column + lift, feet - len(rows) + row + 1
                    if lift:
                        if field[py, px]:
                            pic.color[py, px] = pic.color[py, px] * 0.55
                    else:
                        greenery.dot(pic, px, py, colors[mark])
        left += len(rows[0]) + 1.6 + (index % 3) * 0.9
    pic.shade(box(shape, cx + 40, top, 18, FRONT), 0.12)


# ── The figure ───────────────────────────────────────────────────────────────

def _dress(pic: Picture, cx: float, foot: float, *seed: object) -> None:
    """The heavy golden peplos: straight folds over the leg she stands on, smooth on the knee."""
    shape = pic.shape
    y, x = grid(shape)
    up = foot - y
    dx = x - cx
    grain = speckle(shape, "gold", *seed)
    half = np.interp(up, [0, 6, 30, 46], [21.5, 20.5, 18.5, 16.5])
    skirt = (np.abs(dx) < half + 0.8 * np.sin(dx * 0.9)) & (up > 1 + 0.9 * np.sin(dx * 1.1)) \
        & (up < 52)
    body = 12 * np.sqrt(np.clip(1 - (dx / (half + 1.5)) ** 2, 0, 1))
    bend = 1.6 * (noise(shape, (40, 9), "bend", *seed) - 0.5)
    across = (dx + bend) / half                         # -1 to 1 over her width
    folds = np.abs(np.sin((across * 5.4 + 0.25 * np.sin(across * 7)) * np.pi / 2 + 0.6)) ** 0.7
    knee = dome(shape, cx + 9, foot - 33, 8.5, 17, 6.5)
    shin = limb(shape, [(cx + 9.5, foot - 36, 6.5), (cx + 12, foot - 6, 4.0)])
    smooth = np.clip(np.maximum(knee / 5, shin / 6), 0, 1)
    height = body + 4.4 * folds * (1 - smooth) + 0.9 * np.maximum(knee, shin)
    value = light(0.62 * height) - 0.06 - 0.30 * (1 - folds) ** 2 * (1 - smooth)
    pic.paint(skirt, tones(value, GOLD, grain, 0.02, steps=13))
    hem = skirt & (up < 7.5 + 0.9 * np.sin(dx * 1.1))
    pic.paint(hem & (up > 2.6), tones(value - 0.10, RED, grain, 0.04), 0.85)
    pic.paint(hem & (np.abs(up - 5) < 0.9) & (np.floor(dx + 99) % 3 > 0), GOLD.light)
    for side, turn in ((-1, -0.02), (1, -0.10)):        # toes under the hem, in ivory
        toe = dome(shape, cx - 1 + side * 9.5, foot - 0.6, 5.2, 2.6, 2.4)
        pic.shade((np.roll(toe, 1, 0) > 0) & pic.mask, 0.3)
        pic.mould(toe * (y > foot - 3), IVORY, turn, above=0.2)

    # The overfold ends in points below the hips, belted with a snake
    edge = 45 + 3.2 * np.abs(((dx + 40) % 9.4) / 4.7 - 1) - 0.0035 * dx ** 2
    half = np.interp(up, [40, 52, 70, 78, 88, 97], [18.0, 17.2, 11.6, 13.0, 16.0, 15.0])
    over = (np.abs(dx) < half) & (up > edge) & (up < 98)
    pic.shade(skirt & (up > edge - 4) & (up <= edge), 0.40)
    body = 11 * np.sqrt(np.clip(1 - (dx / (half + 1.5)) ** 2, 0, 1))
    pleats = np.abs(np.sin((dx / half * 4.6 + 0.02 * (up - 70) * np.sign(dx)) * np.pi / 2 + 0.9))
    lower = np.clip((71 - up) / 6, 0, 1)
    chest = dome(shape, cx - 6.4, foot - 85, 6.6, 7.0, 4.4) + dome(shape, cx + 6.4, foot - 85,
                                                                 6.6, 7.0, 4.4)
    height = body + 2.4 * pleats ** 0.7 * (0.35 + 0.65 * lower) + chest
    value = light(0.62 * height) - 0.04 - 0.20 * (1 - pleats) ** 2 * (0.4 + 0.6 * lower)
    pic.paint(over, tones(value, GOLD, grain, 0.02, steps=13))
    trim = over & (up < edge + 2.6)
    pic.paint(trim, tones(value - 0.06, BLUE, grain, 0.04), 0.9)
    pic.paint(over & (np.abs(up - edge - 3.2) < 0.6), GOLD.glow)
    belt = over & (np.abs(up - 70 - 0.012 * dx ** 2) < 1.9)
    pic.paint(belt, tones(0.62 - 0.028 * dx + 0.2 * (np.floor(dx - y) % 3 == 0), SERPENT))
    pic.shade(over & (np.abs(up - 67 - 0.012 * dx ** 2) < 1.0), 0.4)
    clasp = dome(shape, cx, foot - 70, 3.2, 2.8, 2.6)
    pic.mould(clasp, GOLD, 0.14, above=0.2)


def _arms(pic: Picture, cx: float, foot: float, *seed: object) -> None:
    """One hand held out for the owl, the other resting on the rim of the shield."""
    shape = pic.shape
    grain = speckle(shape, "ivory", *seed)
    out = [(cx - 16.5, foot - 92, 4.4), (cx - 20.5, foot - 78, 3.9), (cx - 22, foot - 73, 3.5)]
    lower = [(cx - 21.5, foot - 74, 3.5), (cx - 28, foot - 72.6, 2.9), (cx - 34, foot - 71.6, 2.5)]
    down = [(cx + 16.5, foot - 92, 4.4), (cx + 21.5, foot - 76, 3.9), (cx + 23.5, foot - 66, 3.4),
            (cx + 27, foot - 48, 2.6), (cx + 28.5, foot - 44, 2.6)]
    for points, bright in ((down, -0.10), (out, 0.02), (lower, 0.05)):
        arm = limb(shape, points)
        pic.shade((np.roll(arm, (2, 2), (0, 1)) > 0.5) & pic.mask, 0.30)
        pic.mould(arm, IVORY, bright, grain, 0.03)
    for spot in ((cx - 29.5, foot - 72.4), (cx + 25.2, foot - 57)):     # golden bracelets
        ring = dome(shape, *spot, 1.8, 3.6, 2)
        pic.mould(ring, GOLD, 0.08, above=0.2)
    for index in range(4):                              # fingers over the rim
        fx = cx + 25 + index * 2.1
        pic.paint(box(shape, fx, foot - 44, 1.4, 4 - 0.5 * abs(index - 1)),
                  tones(0.72 - 0.05 * index, IVORY, shape=shape))
    for side in (-1, 1):                                # the dress is pinned on her shoulders
        cap = dome(shape, cx + side * 15.5, foot - 94, 5.0, 4.6, 4)
        pic.mould(cap, GOLD, 0.02 - 0.05 * side, grain, above=0.6)


def _aegis(pic: Picture, cx: float, foot: float, *seed: object) -> None:
    """The goatskin of Zeus: scales, a fringe of snakes, the gorgon's head in the middle."""
    shape = pic.shape
    y, x = grid(shape)
    dx, up = x - cx, foot - y
    grain = speckle(shape, "aegis", *seed)
    edge = 77.5 + 0.024 * dx ** 2 + 1.6 * np.abs(((dx + 45) % 7.5) / 3.75 - 1)
    skin = (np.abs(dx) < 17.5 - 0.20 * np.clip(up - 92, 0, 9) ** 1.6) & (up > edge) & (up < 100)
    chest = dome(shape, cx - 6.6, foot - 86, 8.5, 8.5, 5) + dome(shape, cx + 6.6, foot - 86,
                                                               8.5, 8.5, 5)
    row = np.floor((up + 0.02 * dx ** 2) / 3)
    scale = ((dx + 60 + 2 * (row % 2)) % 4 - 2) / 2
    into = ((up + 0.02 * dx ** 2) / 3) % 1
    value = light(0.55 * chest) - 0.04 - 0.012 * dx + 0.16 * (into > 0.55) * (1 - scale ** 2) \
        - 0.18 * (into < 0.25)
    pic.shade((np.roll(skin, 2, 0)) & ~skin, 0.42)
    pic.paint(skin, tones(value, AEGIS, grain, 0.04, steps=12))
    pic.paint(skin & (into > 0.62) & (np.abs(scale) < 0.55) & ((row + np.floor(dx / 4)) % 2 == 0),
              GOLD.mid, 0.8)
    pic.paint(skin & (up < edge + 1.4), tones(value + 0.06, GOLD, grain, 0.04))
    for step in range(5):                               # snakes curl off the fringe
        sx = cx - 15 + step * 7.5
        sy = foot - (77.5 + 0.024 * (sx - cx) ** 2)
        for px, py, tone in ((0, 0, 0.7), (1, 1, 0.55), (0, 2, 0.6), (-1, 2, 0.8)):
            greenery.dot(pic, sx + px, sy + py, greenery.ramp_color(SERPENT, tone))
    colors = {"g": GOLD.light, "G": GOLD.dark, "w": IVORY.glow, "k": LINE, "r": RED.mid}
    _grid(pic, _GORGON, int(cx) - 4, int(foot - 88), colors)
    collar = skin & (np.abs(np.hypot(dx / 7.5, (up - 101) / 5.5) - 1) < 0.16)
    pic.paint(collar, tones(0.72 - 0.03 * dx, GOLD))


def _head(pic: Picture, cx: float, chin: float, *seed: object) -> None:
    """Her face under the golden helmet with its crest; long curls on her shoulders."""
    shape = pic.shape
    y, x = grid(shape)
    grain = speckle(shape, "helmet", *seed)
    pic.mould(limb(shape, [(cx, chin - 4, 4.6), (cx, chin + 4, 5.0)]), IVORY, -0.08, grain, 0.03)
    pic.shade((dome(shape, cx + 0.6, chin, 5.6, 4.6) > 0) & (y > chin - 1), 0.34, (112, 58, 54))
    top = chin - 18                                     # where the crown of her head is

    # The crest of dyed horsehair sweeps over the helmet and falls behind her shoulder
    ridge = [(cx - 6.5, top - 1), (cx - 4.5, top - 7), (cx + 1.5, top - 10.5), (cx + 8.5, top - 9),
             (cx + 13, top - 3), (cx + 14.8, top + 6), (cx + 15.5, top + 15)]
    away = distance(shape, ridge)
    turn = np.arctan2(y - top - 6, x - cx - 1)
    hair = 0.10 * np.sin(turn * 26) - 0.10 * np.sin(turn - 0.6)
    width = np.interp(turn, [-np.pi, -2.6, -1.2, 0.2, 0.9], [2.6, 4.4, 5.4, 4.2, 1.6])
    crest = (away < width) & (turn < 1.2)
    pic.paint(crest, tones(0.56 + hair + 0.10 * (width - away) / width, RED, grain, 0.04))
    inner = np.hypot((x - cx - 1.5) / 1.06, y - top - 5)
    pic.paint(crest & (inner < 12.4), tones(0.62 + hair, STUCCO))
    pic.paint(crest & (inner < 10.8), tones(0.58 + hair, BLUE))
    pic.shade(crest & (away > width - 1) & (inner > 14), 0.22)
    for side in (-1, 1):                                # curls fall in front of the shoulders
        for index, out in enumerate((8.2, 10.4)):
            lock = limb(shape, [(cx + side * 7.6, chin - 7, 2.0),
                                (cx + side * out, chin + 3, 1.7),
                                (cx + side * (out + 0.6), chin + 13 - index * 3, 1.1)])
            pic.shade((np.roll(lock, (1, 1), (0, 1)) > 0.3) & pic.mask, 0.3)
            pic.mould(lock, GOLD, -0.08 - 0.06 * side - 0.20 * (np.floor(y) % 3 == 0), above=0.3)
    skull = dome(shape, cx, chin - 10.5, 10.2, 11.4, 9) * (y < chin - 5)
    pic.mould(skull, GOLD, 0.02, grain, 0.03, above=0.5)
    skin = [greenery.ramp_color(IVORY, tone / 8) for tone in range(9)]
    colors = {**{str(tone): color for tone, color in enumerate(skin)}, "b": (134, 92, 74),
              "k": LINE, "e": IVORY.glow, "r": (164, 84, 72)}
    _grid(pic, _FACE, int(cx) - 7, int(chin) - 15, colors)
    # The brow of the helmet rises to a point; its cheek pieces are folded up
    brow = 12.2 + 2.6 * np.clip(1 - np.abs(x - cx) / 7, 0, 1)
    dome_ = (skull > 0.5) & (chin - y > brow)
    pic.paint(dome_ & (chin - y < brow + 1.5), GOLD.glow)
    pic.shade((chin - y < brow) & (chin - y > brow - 1.6) & (np.abs(x - cx) < 7), 0.36)
    pic.paint(dome_ & (chin - y > brow + 2) & (chin - y < brow + 3), GOLD.dark, 0.8)
    for side in (-1, 1):
        flap = dome(shape, cx + side * 10.2, chin - 13.5, 3.0, 4.6, 3)
        pic.mould(flap, GOLD, 0.08 - 0.12 * (side > 0), grain, 0.03)
        greenery.dot(pic, cx + side * 10.2, chin - 13.5, RED.mid)
        ear = dome(shape, cx + side * 7.6, chin - 4.4, 1.5, 1.8, 1.4)
        pic.mould(ear, GOLD, 0.16, above=0.2)


# ── What she carries ─────────────────────────────────────────────────────────

def _spear(pic: Picture, cx: float, foot: float, *seed: object) -> None:
    """A long ash spear, leaning in the bend of her arm."""
    shape = pic.shape
    low, high = (cx + 41, foot - 1), (cx + 25, foot - 128)
    shaft = limb(shape, [(*low, 1.7), (*high, 1.4)])
    pic.mould(shaft, SHAFT, 0.10, speckle(shape, "ash", *seed), 0.06, above=0.2)
    blade = limb(shape, [(cx + 25.2, foot - 126, 1.4), (cx + 24.2, foot - 133, 3.2),
                         (cx + 22.8, foot - 145, 0.6)])
    pic.mould(blade, GOLD, 0.16, above=0.2)
    pic.shade(distance(shape, [(cx + 25, foot - 128), (cx + 23.4, foot - 142)]) < 0.6, 0.4,
              GOLD.dark)
    pic.mould(dome(shape, cx + 25.4, foot - 125, 2.6, 1.8, 2), GOLD, above=0.2)


def _shield(pic: Picture, cx: float, cy: float, r: float, *seed: object) -> None:
    """The round shield at her side: a gilded rim, painted tongues and a star."""
    shape = pic.shape
    y, x = grid(shape)
    dx, dy = (x - cx) / 0.94, y - cy
    away = np.hypot(dx, dy)
    grain = speckle(shape, "shield", *seed)
    pic.shade((np.hypot(dx + 3, dy - 1) < r + 1.5) & pic.mask & (y < cy + r - 4), 0.34)
    bulge = 7 * np.sqrt(np.clip(1 - (away / (r + 3)) ** 2, 0, 1))
    value = light(bulge) - 0.02
    pic.paint(away < r, tones(value, GOLD, grain, 0.035, steps=13))
    pic.shade((away < r - 3.2) & (away > r - 4.4), 0.5)
    pic.paint(away < r - 4.2, tones(value - 0.22, BLUE, grain, 0.05))
    turn = np.arctan2(dy, dx)
    tongues = (np.abs(away - r + 7.2) < 1.7) & (np.sin(turn * 20) > -0.1)
    pic.paint(tongues | (np.abs(away - r + 9.8) < 0.6), tones(value + 0.02, GOLD, grain, 0.04))
    rays = away < 3.2 + 5.4 * np.abs(np.cos(turn * 4)) ** 5
    pic.paint(rays, tones(value + 0.06, GOLD, grain, 0.04))
    pic.paint(away < 2.2, RED.mid)
    pic.paint((np.abs(away - r + 1.2) < 0.7) & (dx + dy < -6), GOLD.glow)
    pic.shade((away < r) & (away > r - 1.2) & (dx + dy > 4), 0.4)


def _snake(pic: Picture, cx: float, foot: float) -> None:
    """The house snake of the goddess, coiled at her feet with its head raised."""
    shape = pic.shape
    y, x = grid(shape)
    marks = 0.16 * (np.floor((x + y) / 2) % 3 == 0)
    for ry, dy, rx in ((3.6, -2.4, 13), (3.0, -6.4, 10.4), (2.4, -10, 7.4)):
        turns = np.linspace(0.15 * np.pi, 0.95 * np.pi, 9)
        coil = limb(shape, [(cx + rx * np.cos(a), foot + dy + ry * np.sin(a) - ry * 0.4, 3.1)
                            for a in turns])
        pic.shade((np.roll(coil, 2, 0) > 0.6) & pic.mask, 0.34)
        pic.mould(coil, SERPENT, 0.02 - marks)
    neck = [(cx + 4, foot - 11, 2.9), (cx - 4, foot - 16, 2.8), (cx - 6, foot - 23, 2.6),
            (cx - 1, foot - 30, 2.5), (cx + 1, foot - 36, 2.4), (cx - 2, foot - 40, 2.3)]
    body = limb(shape, neck)
    pic.mould(body, SERPENT, 0.04 - marks)
    belly = limb(shape, [(px + 0.8, py, r * 0.4) for px, py, r in neck[1:]])
    pic.paint(belly > 0.2, tones(0.80 - 0.10 * (np.floor(y) % 2), OCHRE), 0.8)
    head = dome(shape, cx - 3.4, foot - 41.5, 4.2, 3.0, 3)
    pic.mould(head, SERPENT, 0.10, above=0.2)
    pic.mould(limb(shape, [(cx - 5, foot - 38.6, 1.1), (cx - 7, foot - 35.4, 0.9)]), OCHRE,
              above=0.2)                                # a beard: he is a holy snake
    greenery.dot(pic, cx - 4.4, foot - 42.4, RED.mid)
    greenery.dot(pic, cx - 1.4, foot - 42.6, RED.mid)


def _grid(pic: Picture, rows: tuple[str, ...], left: int, top: int,
          colors: dict[str, tuple[float, ...]]) -> None:
    """Paint a small drawing, one letter per pixel."""
    for row, marks in enumerate(rows):
        for column, mark in enumerate(marks):
            if mark != ".":
                greenery.dot(pic, left + column, top + row, colors[mark])
