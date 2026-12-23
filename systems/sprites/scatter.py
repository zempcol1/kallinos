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
from systems.sprites.paint import Picture, dome, light, noise, rng, speckle, tones
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached, from_grid

# Kinds and how many variants they have
SCATTER: dict[str, int] = {
    "tuft": 14, "dry_tuft": 8, "weed": 10, "flower": 12, "pebble": 10, "stone": 8,
    "leaf_litter": 8, "reed": 4,
}

GRASS = Ramp((58, 74, 44), (80, 98, 52), (106, 122, 62), (138, 150, 76), (174, 178, 100))
FRESH = Ramp((54, 78, 46), (76, 106, 54), (104, 134, 62), (138, 162, 76), (176, 188, 100))
DRY = Ramp((104, 88, 54), (136, 118, 68), (166, 148, 86), (196, 178, 108), (220, 204, 140))
SAGE = Ramp((64, 78, 60), (92, 106, 78), (124, 136, 100), (158, 166, 128), (190, 194, 158))
PEBBLE = Ramp((92, 78, 72), (126, 110, 94), (160, 144, 120), (190, 176, 148), (216, 204, 176))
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
                yellow = random.random() < 0.42
                pic.color[y, 8 + dx] = (206, 178, 84) if yellow else SAGE[2 - dx if y < 16 else 1]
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


# Poppy, chamomile, cyclamen, crocus
_FLOWERS: tuple[tuple[Sequence[str], dict[str, tuple[int, int, int]]], ...] = (
    (("rR.", "RdR", ".s."), {"r": (222, 104, 66), "R": (196, 66, 48), "d": (74, 34, 42)}),
    ((".w.", "wyw", ".W."), {"w": (240, 234, 212), "W": (206, 200, 184), "y": (222, 178, 70)}),
    (("p.p", ".P.", ".s."), {"p": (222, 158, 176), "P": (184, 104, 138)}),
    (("v.v", "vov", ".V."), {"v": (176, 148, 196), "V": (128, 100, 156), "o": (232, 164, 72)}),
)


def _flower(variant: int) -> Picture:
    """Three to six flowers of one kind, standing in their own few leaves."""
    kind, random = variant % len(_FLOWERS), rng("flower", variant)
    rows, colors = _FLOWERS[kind]
    head = from_grid(list(rows), {**colors, "s": GRASS[1]})
    pixels = pygame.surfarray.array3d(head).transpose(1, 0, 2)
    solid = pygame.surfarray.array_alpha(head).T > 0
    pic = Picture(22, (17, 13, 10, 10)[kind])
    ground = pic.shape[0]
    if kind == 2:
        _rosette(pic, ("cyclamen", variant), SAGE, "oval", 7, 5, middle=(11, ground - 3.5))
    count = int(random.integers(3, 7))
    feet = np.sort(random.uniform(ground - 4, ground - 0.5, count))
    for i, foot in enumerate(feet):
        x = 3.5 + (15 * (i + random.uniform(0.1, 0.9))) / count
        for _ in range((3, 4, 1, 3)[kind]):
            _blade(pic, (x, foot), (x + random.normal(0, 2.6), foot - random.uniform(2, 5)), 0.4,
                   GRASS, random.uniform(0.35, 0.65))
        stalk = min(foot - 2, random.uniform((8, 5, 4, 3)[kind], (12, 8, 6, 5)[kind]))
        top = int(max(0, foot - stalk - 2))
        _blade(pic, (x, foot), (x + 0.4, top + 2), 0.2, GRASS, 0.5)
        left = int(np.clip(x - 1, 0, 19))
        here = np.s_[top:top + 3, left:left + 3]
        pic.color[here][solid], pic.alpha[here][solid] = pixels[solid], 1
    return pic


# ── Stones and litter ────────────────────────────────────────────────────────

def _rock(pic: Picture, x: float, y: float, rx: float, ry: float, seed: object) -> None:
    """A small stone lying half in the ground: a rounded block with a flat lit top."""
    bulge = dome(pic.shape, x, y, rx, ry, min(rx, ry) * 1.1)
    bulge = np.minimum(bulge, min(rx, ry) * 0.8) * (0.8 + 0.4 * noise(pic.shape, 3, seed))
    grain = speckle(pic.shape, "pebble", seed)
    pic.paint(bulge > 0.5, tones(light(bulge) * 0.95, PEBBLE, grain, 0.08))


def _pebble(variant: int) -> Picture:
    random = rng("pebble", variant)
    pic = Picture(16, 9)
    count = 1 + variant % 5
    for i in range(count):
        size = random.uniform(1.6, 3.4) * (1 if i == 0 else 0.75)
        y = random.uniform(3, 6.5) if count > 1 else 5
        x = 2.5 + 11 * (i + random.uniform(0.2, 0.8)) / count
        _rock(pic, x, y, size, max(1.2, size * 0.7), (variant, i))
    pic.outline(0.4, 0.1)
    return pic


def _stone(variant: int) -> Picture:
    random = rng("stone", variant)
    rx = random.uniform(4.2, 8)
    ry = rx * random.uniform(0.6, 0.85)
    pic = Picture(math.ceil(2 * rx) + 1, math.ceil(2 * ry))
    x, y = pic.shape[1] / 2, pic.shape[0] / 2
    _rock(pic, x, y, rx, ry, variant)
    if variant % 3 == 0:
        _rock(pic, x + rx * 0.55, y + ry * 0.55, rx * 0.42, ry * 0.42, (variant, "small"))
    lichen = noise(pic.shape, 3, "lichen", variant) > 0.72
    pic.paint(lichen & pic.mask, (164, 156, 96), 0.4)
    pic.outline(0.45, 0.1)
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
    n = 5 + variant % 3 if broad else 9
    layer.put("plane" if broad else "lance", 5.0, random.uniform(4, 16, n), random.uniform(3, 9, n),
              random.uniform(0, math.tau, n), random.uniform(0.3, 0.8, n),
              random.uniform(0, 0.8, n))
    layer.onto(pic, LITTER, DRY if broad else SAGE)
    return pic


_PAINTERS: dict[str, Callable[[int], Picture]] = {
    "tuft": _tuft, "dry_tuft": _dry_tuft, "weed": _weed, "flower": _flower,
    "pebble": _pebble, "stone": _stone, "leaf_litter": _leaf_litter, "reed": _reed,
}
