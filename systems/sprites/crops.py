"""What the village grows in rows: low bush vines and dug vegetable beds."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import NamedTuple

import numpy as np
import pygame

import settings as s
from systems.sprites.foliage import Leaves
from systems.sprites.paint import (
    Array, Picture, fractal, grid, light, limb, noise, picture_of, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached, from_grid

T = s.TILE
Rect = tuple[int, int, int, int]
Path = Sequence[tuple[float, float, float]]     # (x, y, radius) along a stem

VINE_LEAF = Ramp((42, 48, 42), (68, 82, 46), (102, 118, 56), (144, 154, 76), (186, 188, 114))
VINE_RED = Ramp((58, 36, 42), (108, 56, 46), (156, 88, 54), (192, 134, 72), (220, 182, 112))
VINE_WOOD = Ramp((48, 34, 38), (82, 60, 52), (122, 94, 74), (160, 130, 100), (194, 168, 132))
SOIL = Ramp((60, 44, 40), (88, 64, 52), (114, 85, 65), (140, 109, 83), (166, 136, 106))
LEEK = Ramp((42, 62, 56), (66, 92, 74), (98, 124, 92), (138, 158, 118), (182, 194, 152))
ONION_WHITE = (212, 202, 170)
CABBAGE = Ramp((44, 66, 62), (70, 98, 82), (106, 134, 106), (150, 172, 134), (196, 208, 170))
LETTUCE = Ramp((56, 74, 40), (88, 110, 48), (128, 146, 62), (168, 180, 86), (206, 208, 128))
_LONG_BUNCH = [
    "...s..",
    ".lpp..",
    "lpdlp.",
    "plppdd",
    "dpdlpd",
    ".plpd.",
    ".dppd.",
    "..lp..",
    "..pd..",
    "...d..",
]
_SMALL_BUNCH = [
    ".s.",
    "lpp",
    "pdp",
    ".pd",
    ".d.",
]


# ── Vine ─────────────────────────────────────────────────────────────────────

class VineForm(NamedTuple):
    """One pruned head: its wood, the sprays (x, y, rx, ry) and the grapes, for 32 x 32 px.

    The top of one long bunch and maybe of a small one, never level: two alike look like eyes.
    """

    wood: tuple[Path, ...]
    sprays: tuple[tuple[float, float, float, float], ...]
    bunch: tuple[int, int]
    small: tuple[int, int] | None
    red: float                                  # how far autumn has come, 0 to 1


_VINES = (
    VineForm((((15, 30, 3), (13, 25, 2.6), (16, 20, 2.4), (15, 15, 2)),
              ((16, 20, 2), (23, 15, 1.4)), ((15, 18, 1.8), (8, 14, 1.3))),
             ((15, 9, 8, 5), (7, 13, 6, 5), (24, 12, 6, 5), (16, 14, 7, 4), (5, 20, 4, 4),
              (27, 19, 4, 4)), (20, 15), None, 0.25),
    VineForm((((18, 30, 2.8), (20, 25, 2.6), (15, 21, 2.4), (18, 16, 2)),
              ((15, 21, 1.8), (8, 18, 1.3)), ((18, 17, 1.8), (25, 13, 1.2))),
             ((19, 9, 7, 5), (11, 12, 7, 5), (25, 14, 5, 5), (6, 18, 5, 4), (17, 15, 6, 4),
              (5, 24, 4, 3)), (10, 16), (25, 14), 0.6),
    VineForm((((14, 30, 3.2), (15, 26, 3), (11, 22, 2), (8, 17, 1.4)),
              ((15, 26, 2.2), (20, 21, 1.8), (24, 16, 1.3))),
             ((8, 12, 7, 5), (24, 11, 6, 5), (16, 14, 6, 4), (4, 19, 4, 4), (28, 18, 3.5, 4)),
             (24, 15), (7, 22), 0.1),
    VineForm((((22, 30, 2.8), (19, 26, 2.6), (14, 23, 2.4), (10, 18, 2)),
              ((14, 23, 1.8), (17, 16, 1.3)), ((10, 18, 1.5), (5, 15, 1.1))),
             ((9, 11, 7, 5), (18, 12, 7, 5), (5, 17, 5, 4), (25, 18, 5, 4), (14, 17, 5, 3.5)),
             (8, 17), None, 0.45),
    VineForm((((16, 30, 3), (16, 25, 2.6), (17, 21, 2.2)), ((16, 23, 2), (9, 19, 1.4)),
              ((17, 22, 2), (24, 18, 1.4)), ((17, 21, 1.6), (17, 12, 1.2))),
             ((17, 7, 6, 4.5), (9, 14, 6, 5), (25, 14, 6, 5), (17, 13, 6, 4), (6, 21, 4, 3.5),
              (28, 22, 3, 3.5)), (21, 18), None, 0.85),
    VineForm((((13, 30, 3), (17, 26, 2.8), (17, 21, 2.2), (12, 17, 1.6)),
              ((17, 22, 2), (24, 20, 1.4), (28, 16, 1))),
             ((13, 10, 7, 5), (23, 13, 7, 4.5), (6, 16, 5, 4), (28, 19, 3.5, 4), (15, 16, 6, 3.5)),
             (11, 17), (25, 20), 0.35),
)


@cached
def vine(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """A bush vine without a stake, as they stand in rows: knotty wood, big leaves, dark grapes."""
    pic = Picture(w * T, h * T)
    form = _VINES[variant % len(_VINES)]
    mirrored = variant // len(_VINES) % 2 == 1
    left, down = (pic.shape[1] - 32) / 2, pic.shape[0] - 32

    def at(x: float, y: float) -> tuple[float, float]:
        return left + (32 - x if mirrored else x), down + y

    wood = np.zeros(pic.shape)
    for path in form.wood:
        wood = np.maximum(wood, limb(pic.shape, [(*at(x, y), r) for x, y, r in path]))
    knots = 2.2 * fractal(pic.shape, (5, 3), "vine knots", variant)
    pic.paint(wood > 0.5, tones(0.44 + (light(wood + knots) - 0.6) * 1.3, VINE_WOOD,
                                speckle(pic.shape, "vine bark", variant, stretch=(3, 1)), 0.14))
    layer = Leaves(pic.shape, "vine", variant)
    random = layer.rng
    for x, y, rx, ry in form.sprays:
        px, py = at(x, y)
        bright = 0.72 - 0.26 * (px - left - 16) / 16 - 0.18 * (y - 14) / 14
        turned = random.random() < form.red
        layer.spray("vine", px, py, rx, ry, 6.4, low=0.36 * bright, high=bright + 0.14,
                    density=0.8, fill=0.5, droop=0.7, shade=0.4,
                    hue=random.uniform(0.55, 1.0) if turned else random.uniform(-0.2, 0.25))
    layer.onto(pic, VINE_LEAF, VINE_RED, shade=0.5)
    cover = Leaves(pic.shape, "vine cover", variant)
    for place, long in ((form.bunch, True), (form.small, False)):
        if place is None:
            continue
        x, y = (int(part) for part in at(*place))
        bunch(pic, x, y, long)
        cover.spray("vine", x - 1, y, 2.5, 1.5, 6, low=0.4, high=0.7, density=0.8, fill=0,
                    droop=0.7, shade=0.3, hue=form.red * 0.8)
    cover.onto(pic, VINE_LEAF, VINE_RED, shade=0.4)
    return pic.surface()


def bunch(pic: Picture, x: float, y: float, long: bool = True) -> None:
    """Dark grapes hanging from (x, y), with their shade on the leaves behind them."""
    rows = _LONG_BUNCH if long else _SMALL_BUNCH
    x, y = int(x), int(y)
    gy, gx = grid(pic.shape)
    hanging = np.hypot((gx - x - 1) / (len(rows[0]) / 2), (gy - y - len(rows) / 2)
                       / (len(rows) / 2))
    pic.shade(pic.mask & (hanging < 1.3), 0.35)
    colors = {"s": VINE_WOOD.light, "l": (120, 96, 138), "p": (80, 56, 96), "d": (46, 32, 62)}
    pic.stamp(picture_of(from_grid(rows, colors)), x - len(rows[0]) // 2, y)


def vine_footprint(w: int, h: int) -> list[Rect]:
    return [(w * T // 2 - 5, h * T - 9, 10, 7)]


# ── Vegetable beds ───────────────────────────────────────────────────────────

ROW_GAP = 17                # px between two rows of a bed
ROW_STEP = (8, 14)          # px between two plants: leeks, cabbages


@cached
def vegetables(w: int = 4, h: int = 1, variant: int = 0) -> pygame.Surface:
    """A dug bed with rows of plants (one, or three on two tiles): 0 leeks, 1 cabbages, lettuces."""
    pic = Picture(w * T, h * T)
    random = rng("bed", w, h, variant)
    cabbages = variant % 2 == 1
    _dig(pic, (w, h, variant))
    step = ROW_STEP[cabbages]
    for middle in range(h * T - 9 - (h * T - 28) // ROW_GAP * ROW_GAP, h * T, ROW_GAP):
        count = (w * T - 12) // step
        for i in range(count):
            if random.random() < 0.07:                          # one has been pulled
                continue
            x = 6 + (w * T - 12) * (i + 0.5) / count + random.normal(0, 1.1)
            foot = middle + random.normal(0, 0.9)
            size = random.uniform(0.75, 1.15) * (1.15 if cabbages else 1.0)
            (_cabbage if cabbages else _leek)(pic, x, foot, size, random)
    return pic.surface()


def _dig(pic: Picture, seed: object) -> None:
    """Dark crumbly soil: a soft ridge under every row, its edge falling apart into crumbs."""
    shape = pic.shape
    y, x = grid(shape)
    inside = np.minimum(np.minimum(x, shape[1] - x) - 1, np.minimum(y - 11, shape[0] - y - 1))
    crumbs = 6 * (noise(shape, 7, "edge", seed) - 0.35) + 2.2 * speckle(shape, "crumbs", seed)
    rows = 1.6 * np.cos(math.tau * (y - shape[0] + 12) / ROW_GAP)
    clods = 3.8 * fractal(shape, (4, 6), "clods", seed)
    slope = 0.8 * np.clip(inside, 0, 5)
    bright = 0.40 + (light(rows + clods + slope) - 0.68) * 0.95
    bright += 0.16 * (fractal(shape, 22, "dry crust", seed) - 0.5)
    pic.paint(inside > crumbs, tones(bright, SOIL, speckle(shape, "soil", seed), 0.12))


def _leek(pic: Picture, x: float, foot: float, size: float, random: np.random.Generator) -> None:
    """A white shaft and a fan of blue-green blades, some of them kinked."""
    height = 17 * size
    for i in range(6):
        side = (i - 2.5) / 2.5 + random.normal(0, 0.12)
        reach = height * (1 - 0.3 * abs(side)) * random.uniform(0.85, 1.05)
        kink = random.random() < 0.35
        steps = np.linspace(0, 1, 26)
        bx = x + side * 6.5 * size * steps ** 1.5
        by = foot - 2 - reach * (np.where(steps > 0.72, 1.44 - steps, steps) if kink else steps)
        bright = 0.32 + 0.34 * steps - 0.13 * side + random.normal(0, 0.05)
        _stroke(pic, bx, by, tones(bright, LEEK), wide=steps < 0.75)
    for rise in range(5):
        for dx in (0, 1):
            _dot(pic, x + dx - 0.5, foot - rise, np.array(ONION_WHITE) * (0.94 - 0.16 * dx
                                                                        - 0.06 * (rise == 0)))


def _cabbage(pic: Picture, x: float, foot: float, size: float,
             random: np.random.Generator) -> None:
    """A round head in its open outer leaves; every third is a lettuce."""
    lettuce = random.random() < 0.34
    layer = Leaves(pic.shape, "cabbage", round(x), round(foot))
    colors = LETTUCE if lettuce else CABBAGE
    y = foot - 4.5 * size
    for n, reach, length, base in ((8, 1.6, 7.0, 0.36), (6, 0.9, 5.4, 0.52), (4, 0.2, 4.2, 0.68)):
        angle = math.tau * (np.arange(n) + random.random()) / n
        angle = angle[np.argsort(np.sin(angle))]
        bright = base - 0.13 * np.cos(angle) - 0.12 * np.sin(angle) + random.normal(0, 0.04, n)
        layer.put("round", length * size, x + np.cos(angle) * reach,
                  y - (0.68 - base) * -6 + np.sin(angle) * reach * 0.6 - 2,
                  np.arctan2(np.sin(angle) * 0.62 - 0.1, np.cos(angle)), bright, relief=0.1)
    layer.onto(pic, colors, shade=0.35)


def _stroke(pic: Picture, x: Array, y: Array, color: Array, wide: Array) -> None:
    for px, py, tone, broad in zip(x, y, color, wide):
        _dot(pic, px, py, tone)
        if broad:
            _dot(pic, px + 1, py, tone * 0.86)


def _dot(pic: Picture, x: float, y: float, color: Array) -> None:
    row, column = int(y), int(x)
    if 0 <= row < pic.shape[0] and 0 <= column < pic.shape[1]:
        pic.color[row, column], pic.alpha[row, column] = color, 1


def bed_footprint(w: int, h: int) -> list[Rect]:
    return [(3, 14, w * T - 6, h * T - 17)]
