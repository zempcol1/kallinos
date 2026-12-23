"""Small life on the ground: tufts, weeds, flowers, pebbles, fallen leaves.

The engine strews these over the ground, along path edges and around the feet of things
(see ``systems/terrain.py``). They are soft: no outline, only tones near the grass and
the earth they sit on. A piece stands on its bottom centre.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np
import pygame

from systems.sprites.foliage import Leaves
from systems.sprites.paint import (
    Picture, grid, light, noise, picture_of, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached, from_grid

# Kinds and how many variants they have
SCATTER: dict[str, int] = {
    "tuft": 14, "dry_tuft": 8, "weed": 10, "flower": 12, "pebble": 10, "stone": 12,
    "leaf_litter": 8, "needles": 6, "reed": 4, "tall_grass": 6, "thyme": 6,
}

GRASS = Ramp((58, 74, 44), (80, 98, 52), (106, 122, 62), (138, 150, 76), (174, 178, 100))
FRESH = Ramp((56, 76, 44), (78, 102, 52), (102, 126, 60), (134, 154, 74), (170, 180, 98))
DRY = Ramp((104, 88, 54), (136, 118, 68), (166, 148, 86), (196, 178, 108), (220, 204, 140))
SAGE = Ramp((58, 72, 52), (78, 92, 62), (102, 116, 78), (130, 140, 98), (160, 166, 124))
PEBBLE = Ramp((78, 66, 64), (108, 94, 82), (138, 122, 102), (166, 150, 124), (190, 176, 148))
MOSSY = Ramp((54, 60, 44), (76, 84, 52), (102, 110, 62), (130, 136, 78), (158, 160, 100))
GOLD = Ramp((96, 76, 48), (138, 112, 62), (176, 148, 82), (206, 180, 110), (228, 208, 146))
SCRUB = Ramp((58, 64, 54), (80, 88, 70), (106, 112, 88), (134, 138, 112), (164, 164, 138))
LITTER = Ramp((82, 56, 44), (118, 82, 52), (152, 112, 64), (180, 142, 82), (202, 170, 106))


@cached
def scatter(kind: str, variant: int) -> pygame.Surface:
    """A small piece of ground life; ``variant`` counts to ``SCATTER[kind]``."""
    return _PAINTERS[kind](variant % SCATTER[kind]).surface()


# ── Blades ───────────────────────────────────────────────────────────────────

def _blade(pic: Picture, base: tuple[float, float], tip: tuple[float, float], bend: float,
           colors: Ramp, bright: float, wide: bool = False) -> None:
    """One blade of grass: a curve from the ground, darkest where it is rooted."""
    (x0, y0), (x1, y1) = base, tip
    steps = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) * 1.5))
    t = np.linspace(0, 1, steps)
    x = x0 + (x1 - x0) * t ** (1 + bend)
    y = y0 + (y1 - y0) * t ** (1 - 0.4 * bend)
    color = tones(0.16 + (bright - 0.16) * t ** 0.7, colors)
    column, row = np.floor(x).astype(int), np.floor(y).astype(int)
    kept = (column >= 0) & (column < pic.shape[1] - 1) & (row >= 0) & (row < pic.shape[0])
    column, row, color, t = column[kept], row[kept], color[kept], t[kept]
    pic.color[row, column] = color
    pic.alpha[row, column] = 1
    if wide:
        low = t < 0.6
        pic.color[row[low], column[low] + 1] = color[low] * 0.86
        pic.alpha[row[low], column[low] + 1] = 1


def _blades(name: str, variant: int, colors: Ramp, tall: tuple[float, float],
            wide: tuple[float, float], count: tuple[float, float],
            ears: Ramp | None = None) -> Picture:
    """A tuft fanning out from one spot; the back blades are darker, the front ones shorter."""
    random = rng(name, variant)
    height, width = random.uniform(*tall), random.uniform(*wide)
    pic = Picture(round(width) + 4, round(height) + 2)
    foot = pic.shape[1] / 2
    lean = random.normal(0, 0.18)
    n = int(random.uniform(*count))
    for i in range(n):
        depth = i / max(1, n - 1)                                   # 0 back, 1 front
        way = random.uniform(-1, 1)
        reach = height * (1 - 0.42 * depth) * (1 - 0.45 * abs(way) ** 1.6) * random.uniform(0.75, 1)
        sunk = 0.5 + random.uniform(0, 1.2) * (1 - depth)
        base = (foot + way * width * 0.16, pic.shape[0] - sunk)
        tip = (foot + (way + lean) * width * 0.5, base[1] - reach)
        bright = 0.4 + 0.3 * depth - 0.16 * way + random.normal(0, 0.09)
        _blade(pic, base, tip, random.uniform(0.2, 0.9), colors, bright)
        if ears is not None and depth < 0.6 and random.random() < 0.6:
            x, y = int(tip[0]), int(tip[1])
            for step in range(3):
                spot = (min(max(y + step, 0), pic.shape[0] - 1), min(max(x, 0), pic.shape[1] - 1))
                pic.color[spot], pic.alpha[spot] = ears[3 - step // 2], 1
    return pic


def _tuft(variant: int) -> Picture:
    small = variant % 3
    tall = ((5, 7), (8, 11), (11, 14))[small]
    wide = ((7, 10), (11, 15), (13, 18))[small]
    return _blades("tuft", variant, FRESH if variant % 4 == 1 else GRASS, tall, wide,
                   ((7, 10), (13, 18), (18, 24))[small])


def _dry_tuft(variant: int) -> Picture:
    return _blades("dry", variant, DRY, (7, 14), (9, 15), (9, 16), ears=DRY)


def _reed(variant: int) -> Picture:
    random = rng("reed", variant)
    pic = Picture(20, 36 + 4 * (variant % 2))
    for i in range(9):
        x = 10 + random.normal(0, 2.4)
        reach = random.uniform(0.45, 1) * (pic.shape[0] - 3)
        tip = (x + random.normal(0, 4), pic.shape[0] - reach)
        _blade(pic, (x, pic.shape[0] - 0.5), tip, random.uniform(0.3, 1.2), FRESH if i % 3 else DRY,
               random.uniform(0.4, 0.75), wide=True)
    for _ in range(2):                                              # plumes
        x = 10 + random.normal(0, 3)
        top = random.uniform(1, 6)
        _blade(pic, (10, pic.shape[0] - 1), (x, top + 4), 0.2, DRY, 0.6)
        for step in range(9):
            for dx in range(-1 - (2 < step < 7), 2):
                row, column = int(top + step), int(x + dx + step * 0.15)
                if random.random() < 0.8 and 0 <= column < 20:
                    tone = int(np.clip(3 - dx + random.integers(-1, 1), 1, 4))
                    pic.color[row, column] = LITTER[tone]
                    pic.alpha[row, column] = 1
    return pic


# ── Weeds and flowers ────────────────────────────────────────────────────────

def _rosette(pic: Picture, seed: object, colors: Ramp, shape: str, leaves: int, length: float,
             flat: float = 0.55, middle: tuple[float, float] | None = None) -> None:
    """Broad leaves lying in a circle on the ground."""
    layer = Leaves(pic.shape, seed)
    x, y = middle or (pic.shape[1] / 2, pic.shape[0] - length * flat - 1)
    angle = np.linspace(0, math.tau, leaves, endpoint=False) + layer.rng.normal(0, 0.25, leaves)
    order = np.argsort(np.sin(angle))                               # the ones behind first
    angle = angle[order]
    bright = 0.5 - 0.2 * np.cos(angle) - 0.12 * np.sin(angle) + layer.rng.normal(0, 0.06, leaves)
    layer.put(shape, length, np.full(leaves, x), np.full(leaves, y),
              np.arctan2(np.sin(angle) * flat - 0.12, np.cos(angle)), bright)
    layer.onto(pic, colors)


def _weed(variant: int) -> Picture:
    kind, random = variant % 5, rng("weed", variant)
    if kind == 0:                                                   # plantain, dock
        pic = Picture(17, 12)
        _rosette(pic, ("dock", variant), FRESH, "oval", 9, 7.5)
        return pic
    if kind == 1:                                                   # mullein: woolly, a tall candle
        pic = Picture(17, 25)
        _rosette(pic, ("mullein", variant), SAGE, "oval", 9, 8)
        for y in range(4 + variant % 3, 19):
            half = 1 if y > 6 else 0
            for dx in range(-half, half + 1):
                yellow = random.random() < 0.36
                pic.color[y, 8 + dx] = (192, 168, 86) if yellow else SAGE[2 - dx if y < 16 else 1]
                pic.alpha[y, 8 + dx] = 1
        return pic
    if kind == 2:                                                   # thistle
        pic = Picture(17, 20)
        _rosette(pic, ("thistle", variant), SAGE, "plane", 7, 8)
        for tip in ((5, 6), (9, 3), (12, 7)):
            _blade(pic, (8.5, 17), tip, 0.4, SAGE, 0.6)
            x, y = tip
            for dx, dy, color in ((0, -1, (184, 126, 150)), (1, -1, (164, 108, 138)),
                                  (0, 0, (150, 96, 128)), (1, 0, (128, 78, 116)),
                                  (0, 1, SAGE[1]), (1, 1, SAGE[0])):
                pic.color[y + dy, x + dx], pic.alpha[y + dy, x + dx] = color, 1
        return pic
    if kind == 3:                                                   # wild fennel: feathery
        pic = Picture(20, 27)
        for _ in range(26):
            y = random.uniform(9, 26)
            side = random.choice((-1, 1)) * random.uniform(2, 8)
            _blade(pic, (10, min(26.5, y + 3)), (10 + side, y - random.uniform(0, 3)), 0.3, FRESH,
                   random.uniform(0.35, 0.72) - 0.012 * side)
        for tip in ((5, 7), (10, 3), (15, 6)):
            _blade(pic, (10, 24), tip, 0.5, FRESH, 0.6)
            for dx in range(-3, 4):
                if (dx + tip[0]) % 3:
                    row = tip[1] + abs(dx) // 3
                    pic.color[row, tip[0] + dx] = ((214, 186, 84), (182, 154, 64))[dx > 0]
                    pic.alpha[row, tip[0] + dx] = 1
        return pic
    pic = Picture(19, 11)                                           # low creeping clover
    layer = Leaves(pic.shape, "clover", variant)
    layer.spray("oval", 9.5, 6.5, 9, 4.6, 3.6, low=0.25, high=0.75, fill=0.5, shade=0)
    layer.onto(pic, FRESH)
    return pic


# Late summer: the hills are dry, spring's poppies and daisies the exception.
# Blossoms (grid, colors), the clump's height, its shortest stalk, stalk tones
_FLOWERS: dict[str, tuple[Sequence[str], dict[str, tuple[int, int, int]], int, int, Ramp]] = {
    "thistle": (("t.t", "tTt", ".b."),
                {"t": (202, 178, 128), "T": (166, 134, 92), "b": (116, 92, 62)}, 18, 7, DRY),
    "carrot": (("cCc", "bcb", ".b."),                               # umbels closed like nests
               {"c": (196, 182, 144), "C": (164, 146, 108), "b": (128, 106, 74)}, 19, 8, DRY),
    "chicory": ((".c.", "cCc", ".c."), {"c": (160, 170, 192), "C": (124, 134, 164)}, 18, 6, GRASS),
    "yellow": (("y.", "Yy"), {"y": (214, 182, 88), "Y": (176, 142, 64)}, 13, 4, GRASS),
    "poppy": (("rR.", "RdR", ".s."),
              {"r": (214, 100, 66), "R": (184, 66, 50), "d": (74, 34, 42)}, 17, 7, GRASS),
    "chamomile": ((".w.", "wyw", ".W."),
                  {"w": (234, 226, 202), "W": (200, 192, 170), "y": (214, 170, 72)}, 15, 4, GRASS),
    "cyclamen": ((".p.", "pP.", ".s."), {"p": (208, 148, 166), "P": (172, 100, 132)}, 13, 3, GRASS),
    "crocus": (("v.V", "voV", ".V."),
               {"v": (170, 142, 184), "V": (124, 98, 148), "o": (214, 152, 80)}, 12, 2, GRASS),
}
_BLOOMING = ("thistle", "yellow", "carrot", "chicory", "thistle", "poppy", "yellow", "carrot",
             "chamomile", "yellow", "cyclamen", "crocus")           # per variant


def _flower(variant: int) -> Picture:
    """A loose clump of one kind: blossoms at different heights over their own leaves."""
    kind, random = _BLOOMING[variant], rng("flower", variant)
    rows, colors, tall, stalk, green = _FLOWERS[kind]
    head = from_grid(list(rows), {**colors, "s": GRASS[1]})
    pixels = pygame.surfarray.array3d(head).transpose(1, 0, 2)
    solid = pygame.surfarray.array_alpha(head).T > 0
    pic = Picture(20, tall + 1)
    count = int(random.integers(3, 6)) + 2 * (kind == "yellow")
    if kind == "cyclamen":
        _rosette(pic, ("cyclamen", variant), SAGE, "oval", 7, 5, middle=(10, tall - 3.5))
    # The plants stand around a middle; the ones behind are higher up on the picture
    turn = random.uniform(0, math.tau) + np.arange(count) * 2.4
    away = np.sqrt((np.arange(count) + 0.5) / count)
    feet_x = 10 + np.cos(turn) * away * 6.5 + random.normal(0, 0.5, count)
    feet_y = tall - 3.5 + np.sin(turn) * away * 3.5
    rise = random.permutation(np.linspace(0, 5, count))             # no two equally tall
    for i in np.argsort(feet_y):
        x, foot = feet_x[i], feet_y[i]
        for _ in range(1 if kind == "cyclamen" else 3):
            _blade(pic, (x, foot), (x + random.normal(0, 2.4), foot - random.uniform(2, 5.5)), 0.4,
                   green, random.uniform(0.35, 0.65))
        top = int(max(0, foot - stalk - rise[i] - 2))
        lean = random.normal(0, 1.2)
        _blade(pic, (x, foot), (x + lean, top + 2), 0.2, green, 0.5)
        left = int(np.clip(x + lean - 1, 0, 20 - solid.shape[1]))
        here = np.s_[top:top + solid.shape[0], left:left + solid.shape[1]]
        pic.color[here][solid], pic.alpha[here][solid] = pixels[solid], 1
    return pic


def _tall_grass(variant: int) -> Picture:
    """Golden late-summer grass: long blades bending under their ears."""
    random = rng("tall grass", variant)
    height, width = random.uniform(16, 20), random.uniform(20, 27)
    pic = Picture(round(width) + 4, round(height) + 2)
    foot, lean = pic.shape[1] / 2, random.uniform(-0.25, 0.35)
    n = int(random.uniform(30, 40))
    for i in range(n):
        depth = i / (n - 1)                                         # 0 back, 1 front
        way = random.uniform(-1, 1)
        reach = height * (1 - 0.5 * depth) * (1 - 0.35 * abs(way) ** 1.8) * random.uniform(0.78, 1)
        sunk = 0.5 + 2.2 * way * way + random.uniform(0, 1.5) * (1 - depth)
        base = (foot + way * width * 0.24, pic.shape[0] - sunk)
        tip = (foot + (0.8 * way + lean) * width * 0.5, base[1] - reach)
        green = random.random() < 0.16 + 0.2 * depth
        _blade(pic, base, tip, random.uniform(0.3, 1.1), GRASS if green else GOLD,
               0.36 + 0.26 * depth - 0.14 * way + random.normal(0, 0.09))
        if depth < 0.55 and not green and random.random() < 0.7:    # an ear, nodding outwards
            for step in range(4):
                column = int(tip[0] + (step - 1) * 0.5 * np.sign(way + lean))
                row = int(tip[1] + step * 0.8)
                if 0 <= row < pic.shape[0] and 0 <= column < pic.shape[1]:
                    pic.color[row, column] = GOLD[(4, 3, 3, 2)[step]]
                    pic.alpha[row, column] = 1
    return pic


def _thyme(variant: int) -> Picture:
    """A low cushion of wild thyme, grey-green, with the last few violet flowers."""
    random = rng("thyme", variant)
    rx, ry = random.uniform(7.5, 12), random.uniform(3.6, 5)
    pic = Picture(round(2 * rx) + 5, round(2 * ry) + 5)
    x, y = pic.shape[1] / 2, pic.shape[0] - ry - 1.5
    layer = Leaves(pic.shape, "thyme", variant)
    for side, size in ((-0.42, 0.62), (0.46, 0.56), (0.0, 0.7)):
        side += random.normal(0, 0.1)
        layer.spray("oval", x + side * rx, y + 0.4 * abs(side) * ry, rx * size,
                    ry * (0.6 + size / 2), 2.8, low=0.24, high=0.84 - 0.2 * side, density=0.8,
                    fill=0.8, droop=-0.9, shade=0.3, hue=0.2)
    layer.onto(pic, SCRUB, GRASS)
    for _ in range(int(random.integers(3, 9))):
        spot = (int(y + random.uniform(-0.9, 0.3) * ry), int(x + random.uniform(-0.75, 0.75) * rx))
        if pic.mask[spot]:
            pic.color[spot] = ((158, 128, 158), (128, 100, 134))[int(random.integers(2))]
    return pic


# ── Stones and litter ────────────────────────────────────────────────────────

def _rock(pic: Picture, x: float, y: float, rx: float, ry: float, seed: object,
          mossy: bool = False) -> None:
    """A small stone lying half in the ground: a rounded block with a flat lit top."""
    random = rng("rock", seed)
    down, right = grid(pic.shape)
    dx, dy = (right - x) / rx, (down - y) / ry
    size = min(rx, ry)
    bulge = np.full(pic.shape, size * random.uniform(0.5, 0.75))
    for angle in np.arange(6) * math.tau / 6 + random.uniform(-0.4, 0.4, 6):
        edge = random.uniform(0.82, 1.0)
        bulge = np.minimum(bulge, 1.3 * size * (edge - dx * math.cos(angle) - dy * math.sin(angle)))
    where = bulge > 0.12 * size
    bright = light(np.maximum(bulge, 0) + 0.8 * noise(pic.shape, 3, seed)) * 0.94 - 0.14 * dy
    grain = speckle(pic.shape, "pebble", seed)
    pic.paint(where, tones(bright, PEBBLE, grain, 0.08))
    if mossy:
        green = noise(pic.shape, 3, "moss", seed) + 0.7 * dy > 0.75
        pic.paint(where & green, tones(bright, MOSSY, grain, 0.12), 0.8)


def _pebble(variant: int) -> Picture:
    random = rng("pebble", variant)
    pic = Picture(17, 10)
    count = 1 + variant % 5
    turn = random.uniform(0, math.tau) + np.arange(count) * 2.4
    away = np.sqrt(np.arange(count) / 5)
    spots = [(8.5 + math.cos(a) * r * 6.5, 5.5 + math.sin(a) * r * 3) for a, r in zip(turn, away)]
    sizes = random.uniform(1.5, 2.4, count)
    sizes[0] = random.uniform(2.2, 3.6)
    for i in np.argsort([y for _, y in spots]):
        _rock(pic, *spots[i], sizes[i], max(1.3, sizes[i] * 0.72), (variant, int(i)))
    pic.outline(0.35, 0.05)
    return pic


def _stone(variant: int) -> Picture:
    random = rng("stone", variant)
    rx = (4.2, 7.6, 5.4, 9.0)[variant % 4] * random.uniform(0.9, 1.1)
    ry = rx * random.uniform(0.62, 0.85)
    pic = Picture(math.ceil(2 * rx) + 3, math.ceil(2 * ry) + 1)
    x, y = pic.shape[1] / 2, pic.shape[0] / 2
    _rock(pic, x, y, rx, ry, variant, mossy=variant % 3 != 1)
    if variant % 4 == 1:
        _rock(pic, x + rx * 0.62, y + ry * 0.6, rx * 0.4, ry * 0.42, (variant, "small"))
    pic.outline(0.4, 0.05)
    return pic


def _leaf_litter(variant: int) -> Picture:
    """Fallen leaves, some with a twig: plane (broad) or olive (narrow)."""
    pic = Picture(20, 12)
    layer = Leaves(pic.shape, "litter", variant)
    random = layer.rng
    if variant % 4 == 3:                                            # a dry twig
        _blade(pic, (3, 9), (17, 4), 0.2, LITTER, 0.35)
        _blade(pic, (9, 7), (12, 2), 0.2, LITTER, 0.3)
    broad = variant % 2 == 0
    n = 3 + variant % 3 if broad else 7
    x = 2.5 + 15 * (np.arange(n) + random.uniform(0.1, 0.9, n)) / n
    layer.put("plane" if broad else "lance", 4.4, x, random.uniform(3, 9, n),
              random.uniform(0, math.tau, n), random.uniform(0.3, 0.8, n),
              random.uniform(0, 0.8, n))
    layer.onto(pic, LITTER, DRY if broad else SAGE)
    return pic


def _needles(variant: int) -> Picture:
    """Fallen pine needles in a thin drift, now and then a cone."""
    pic = Picture(22, 12)
    random = rng("needles", variant)
    turn = random.uniform(-0.5, 0.5)
    for _ in range(14):
        x, y = random.normal(11, 4.2), random.normal(6.5, 2.2)
        angle = turn + random.normal(0, 0.7)
        dx, dy = 2.4 * math.cos(angle), 1.5 * math.sin(angle)
        ends = [(float(np.clip(x + side * dx, 0, 20)), float(np.clip(y + side * dy, 1, 11)))
                for side in (-1, 1)]
        _blade(pic, ends[0], ends[1], 0.1, LITTER, random.uniform(0.2, 0.75))
    if variant % 3 == 0:
        x, y = int(random.integers(6, 14)), int(random.integers(4, 7))
        cone = from_grid([".lm.", "lmdm", "mdmd", ".dd."],
                         {"l": LITTER.light, "m": LITTER.dark, "d": LITTER.deep})
        pic.stamp(picture_of(cone), x, y)
    return pic


_PAINTERS: dict[str, Callable[[int], Picture]] = {
    "tuft": _tuft, "dry_tuft": _dry_tuft, "weed": _weed, "flower": _flower,
    "pebble": _pebble, "stone": _stone, "leaf_litter": _leaf_litter, "needles": _needles,
    "reed": _reed, "tall_grass": _tall_grass, "thyme": _thyme,
}
