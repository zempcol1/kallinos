"""Bushes and rocks on the single pixel grid: myrtle, oleander, lavender, limestone boulders.

Generators take ``(w, h, variant)`` like the trees (:mod:`~systems.sprites.trees`).
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pygame

import settings as s
from systems.sprites.foliage import Leaves
from systems.sprites.paint import (
    Array, Picture, Shape, distance, fractal, grid, light, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE
Rect = tuple[int, int, int, int]

# ── Palette ──────────────────────────────────────────────────────────────────
MYRTLE = Ramp((30, 40, 44), (46, 64, 48), (70, 94, 54), (108, 128, 70), (156, 164, 102))
MYRTLE_SUN = Ramp((36, 42, 42), (60, 72, 46), (92, 108, 56), (138, 146, 76), (184, 182, 116))
OLEANDER = Ramp((36, 46, 48), (56, 76, 56), (86, 108, 66), (126, 144, 86), (174, 180, 118))
OLEANDER_SUN = Ramp((42, 48, 46), (70, 82, 54), (106, 120, 66), (152, 158, 88), (198, 194, 128))
LAVENDER = Ramp((46, 54, 56), (70, 82, 70), (100, 112, 88), (136, 146, 114), (176, 180, 144))
SPIKE = Ramp((70, 56, 92), (100, 82, 128), (132, 112, 160), (166, 146, 188), (200, 184, 212))
ROCK = Ramp((66, 56, 66), (100, 88, 88), (142, 130, 116), (182, 170, 146), (214, 204, 178))
MOSS = Ramp((52, 58, 42), (76, 86, 50), (104, 114, 60), (134, 142, 78), (164, 168, 104))
LICHEN = (178, 156, 92)
PALE_LICHEN = (176, 178, 152)

WHITE_BLOSSOM = ((248, 242, 222), (214, 208, 190), (224, 182, 80))     # petal, its shade, heart
PINK_BLOSSOM = ((226, 140, 158), (184, 88, 118), (244, 204, 190))


# ── Bushes ───────────────────────────────────────────────────────────────────

@cached
def bush(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """A low bush. Variants repeat by kind: myrtle, oleander, lavender."""
    return (_myrtle, _oleander, _lavender)[variant % 3](w, h, variant // 3).surface()


def _mound(shape: Shape, step: tuple[float, float], seed: object) -> list[tuple[float, float]]:
    """Centres of sprays that fill a low rounded bush, back row first."""
    height, width = shape
    random = rng("mound", seed)
    across, tall = step
    rows = max(2, round(height / tall / 1.05))
    spots = []
    for row in range(rows):
        down = row / (rows - 1)
        reach = (width / 2 - across - 1) * (0.45 + 0.55 * math.sqrt(1 - (1 - down) ** 2))
        count = max(2, round(2 * reach / across * 1.15) + row % 2)
        for i in range(count):
            aside = ((i + 0.5) / count * 2 - 1) if count > 1 else 0
            spots.append((width / 2 + aside * reach + random.normal(0, 1),
                          tall + 1 + down * (height - 2 * tall - 3) + random.normal(0, 0.8)))
    return spots


def _bushy(pic: Picture, leaf: str, length: float, step: tuple[float, float], droop: float,
           colors: tuple[Ramp, Ramp], seed: object) -> list[tuple[float, float]]:
    """Paint the leaves of a bush; returns where its sprays are."""
    layer = Leaves(pic.shape, seed)
    height, width = pic.shape
    spots = _mound(pic.shape, step, seed)
    for x, y in spots:
        bright = 0.78 - 0.3 * (2 * x / width - 1) - 0.42 * y / height + layer.rng.normal(0, 0.05)
        grow = layer.rng.uniform(0.85, 1.15)
        layer.spray(leaf, x, y, step[0] * grow, step[1] * grow, length, low=0.3 * bright,
                    high=bright + 0.14, fill=0.75, droop=droop, hue=0.9 * bright - 0.3, shade=0.4,
                    tilt=0.25 * (2 * x / width - 1))
    layer.onto(pic, *colors)
    return spots


def _blossoms(pic: Picture, spots: Sequence[tuple[float, float]],
              colors: tuple[tuple[int, int, int], ...], share: float, seed: object) -> None:
    """Small open flowers of four petals, in loose groups on the lit leaves."""
    random = rng("blossoms", seed)
    petal, shade, heart = colors
    for x, y in spots:
        if random.random() > share:
            continue
        for _ in range(random.integers(1, 4)):
            px, py = int(x + random.normal(0, 3.5)), int(y - 1 + random.normal(0, 2.5))
            for dx, dy, color in ((0, -1, petal), (-1, 0, petal), (1, 0, shade), (0, 1, shade),
                                  (0, 0, heart)):
                spot = (py + dy, px + dx)
                if 0 <= spot[0] < pic.shape[0] and 0 <= spot[1] < pic.shape[1] and pic.mask[spot]:
                    pic.color[spot] = color


def _myrtle(w: int, h: int, variant: int) -> Picture:
    pic = Picture(w * T, h * T)
    spots = _bushy(pic, "oval", 4.2, (7, 5.5), 0.5, (MYRTLE, MYRTLE_SUN), ("myrtle", w, h, variant))
    _blossoms(pic, spots, WHITE_BLOSSOM, 0.42, ("myrtle", w, h, variant))
    return pic


def _oleander(w: int, h: int, variant: int) -> Picture:
    pic = Picture(w * T, h * T)
    spots = _bushy(pic, "lance", 7.0, (7, 7), -0.9, (OLEANDER, OLEANDER_SUN),
                   ("oleander", w, h, variant))
    _blossoms(pic, spots[:-w - 1], PINK_BLOSSOM, 0.75, ("oleander", w, h, variant))
    return pic


def _lavender(w: int, h: int, variant: int) -> Picture:
    """Lavender: a cushion of grey blades with violet spikes standing out of it."""
    pic = Picture(w * T, h * T)
    height, width = pic.shape
    layer = Leaves(pic.shape, "lavender", w, h, variant)
    random = layer.rng
    n = 100 * w * h
    aside = random.uniform(-1, 1, n)
    depth = np.sort(random.uniform(0, 1, n))                                # 0 behind, 1 in front
    x = width / 2 + aside * (width / 2 - 9) * (0.75 + 0.25 * depth)
    y = height - 11 + 8 * depth - (3 * np.sqrt(1 - aside ** 2)
                                   * (1 + 0.5 * np.sin(x * 0.21 + variant)))
    bright = 0.62 - 0.26 * aside - 0.1 * (1 - depth) + random.normal(0, 0.09, n)
    layer.put("lance", 8.5, x, y, -math.pi / 2 + 0.95 * aside + random.normal(0, 0.24, n),
              np.clip(bright, 0.1, 1), relief=0.1)
    layer.onto(pic, LAVENDER)
    stalks = 15 * w
    for i in random.permutation(stalks):
        side = (i + random.uniform(0.2, 0.8)) / stalks * 2 - 1
        foot = np.array((width / 2 + side * (width / 2 - 12), height - 12.0))
        tip = np.array((width / 2 + side * (width / 2 - 3), 3 + 8 * side ** 2 + random.uniform(0, 7)
                        + 2 * math.sin(side * 5 * w)))
        for t in np.linspace(0, 1, 40):
            column, row = (foot + (tip - foot) * t).astype(int)
            if not (0 <= row < height and 0 <= column < width - 1):
                continue
            if t > 0.52:                                                # the violet spike
                tone = int(np.clip(2.6 - side + random.normal(0, 0.7), 1, 4))
                pic.color[row, column], pic.alpha[row, column] = SPIKE[tone], 1
                if t < 0.9 and row % 3:
                    pic.color[row, column + 1], pic.alpha[row, column + 1] = SPIKE[tone - 1], 1
            else:
                pic.color[row, column], pic.alpha[row, column] = LAVENDER[2 if side > 0 else 3], 1
    return pic


def bush_footprint(w: int, h: int) -> list[Rect]:
    return [(4, h * T - 13, w * T - 8, 10)]


# ── Boulders ─────────────────────────────────────────────────────────────────

@cached
def boulder(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Weathered limestone: a broken block, smaller ones fallen off it, cracks and lichen."""
    pic = Picture(w * T, h * T)
    random = rng("boulder", w, h, variant)
    height, width = pic.shape
    turned = variant % 2 == 1
    k = min(width, height)

    def place(x: float) -> float:
        return width - x if turned else x

    blocks = [(0.46 * width, 0.5 * height, 0.43 * width, 0.46 * height)]
    if k > T:
        blocks += [(0.80 * width, 0.77 * height, 0.18 * width, 0.19 * height),
                   (0.13 * width, 0.86 * height, 0.11 * width, 0.11 * height)]
        if w > 2:
            blocks.insert(0, (0.72 * width, 0.42 * height, 0.26 * width, 0.36 * height))
    for i, (x, y, rx, ry) in enumerate(blocks):
        rock = _block(pic.shape, place(x), y, rx, ry, random)
        _paint_rock(pic, rock, (w, h, variant, i))
    pic.outline(0.5, 0.12)
    return pic.surface()


def _block(shape: Shape, cx: float, cy: float, rx: float, ry: float,
           random: np.random.Generator) -> Array:
    """A broken stone as a height field: the space under a few slanted planes."""
    y, x = grid(shape)
    dx, dy = (x - cx) / rx, (y - cy) / ry
    size = min(rx, ry)
    field = np.full(shape, np.inf)
    sides = int(random.integers(7, 10))
    start = random.uniform(0, math.tau)
    for i in range(sides):                                              # steep faces all around
        angle = start + math.tau * (i + random.uniform(-0.25, 0.25)) / sides
        steep = random.uniform(1.0, 2.4)
        edge = random.uniform(0.84, 0.98)
        outwards = dx * math.cos(angle) + dy * math.sin(angle)
        field = np.minimum(field, size * steep * (edge - outwards))
    for _ in range(4):                                                  # worn slopes on top
        angle, slope = random.uniform(0, math.tau), random.uniform(0.15, 0.55)
        top = random.uniform(0.55, 0.8)
        outwards = dx * math.cos(angle) + dy * math.sin(angle)
        field = np.minimum(field, size * (top - slope * outwards))
    return np.maximum(field, 0)


def _paint_rock(pic: Picture, rock: Array, seed: object) -> None:
    shape = pic.shape
    where = rock > 0.4
    if not where.any():
        return
    pic.shade(pic.mask & (np.roll(where, (3, 3), (0, 1))), 0.35)        # onto the block behind
    rough = fractal(shape, (7, 9), "rough", seed)
    bright = light(rock + 2.6 * rough, 0.9)
    y, x = grid(shape)
    rows = np.flatnonzero(where.any(axis=1))
    down = (y - rows[0]) / (rows[-1] - rows[0] + 1)
    bright = 0.52 + (bright - 0.64) * 1.25 - 0.16 * down
    grain = speckle(shape, "rock", seed, stretch=(1, 2))
    pic.paint(where, tones(bright, ROCK, grain, 0.07))
    crack = _cracks(rock, seed) & (rock > 1.5)
    pic.shade(where & crack, 0.55)
    lit_lip = np.zeros(shape, bool)
    lit_lip[1:, 1:] = crack[:-1, :-1] & ~crack[1:, 1:]
    pic.paint(where & lit_lip, ROCK.glow, 0.25)
    spots = noise(shape, 5, "lichen", seed) * (0.7 + 0.5 * noise(shape, 14, "lichens", seed))
    pic.paint(where & (spots > 0.66) & (bright > 0.4), LICHEN, 0.45)
    pic.paint(where & (spots < 0.10) & (bright > 0.4), PALE_LICHEN, 0.5)
    moss = noise(shape, (4, 6), "moss", seed) + 1.1 * down
    pic.paint(where & (moss > 1.32), tones(bright, MOSS, grain, 0.14), 0.75)


def _cracks(rock: Array, seed: object) -> Array:
    """Splits that run down from the upper rim in short crooked steps, some forking."""
    random = rng("cracks", seed)
    columns = np.flatnonzero((rock > 1).any(axis=0))
    size = len(columns)
    lines = np.zeros(rock.shape, bool)
    for _ in range(1 + size // 18):
        x = float(random.choice(columns[size // 5:-size // 5 or None]))
        y = float(np.flatnonzero(rock[:, int(x)] > 1)[0]) + random.uniform(0, 0.5) * size
        heading = random.uniform(0.9, 2.2)
        points = [(x, y)]
        for _ in range(int(random.integers(3, 6))):
            heading = 0.6 * heading + 0.4 * random.uniform(0.3, 2.8)
            step = random.uniform(0.06, 0.13) * size + 1.5
            points.append((points[-1][0] + step * math.cos(heading),
                           points[-1][1] + step * math.sin(heading)))
        lines |= distance(rock.shape, points) < 0.6
        if size > 24:
            fork = points[len(points) // 2]
            aside = random.choice((-1, 1)) * random.uniform(3, 7)
            lines |= distance(rock.shape, [fork, (fork[0] + aside, fork[1] + 5)]) < 0.6
    return lines


def boulder_footprint(w: int, h: int) -> list[Rect]:
    pw, ph = w * T, h * T
    top = round(ph * 0.52)
    return [(4, top, pw - 8, ph - top - 4)]
