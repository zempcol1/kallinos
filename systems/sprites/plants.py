"""Bushes and rocks on the single pixel grid: myrtle, oleander, sage scrub, limestone boulders.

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
SAGE = Ramp((48, 54, 52), (72, 80, 66), (102, 110, 86), (136, 142, 112), (174, 176, 142))
SAGE_DRY = Ramp((58, 54, 50), (90, 84, 64), (126, 118, 86), (160, 150, 112), (192, 182, 142))
STEM = Ramp((50, 42, 44), (82, 72, 62), (118, 104, 84), (152, 138, 110), (184, 170, 140))
SPIKE = Ramp((66, 56, 80), (92, 78, 108), (120, 104, 138), (150, 134, 164), (184, 170, 192))
ROCK = Ramp((66, 56, 66), (100, 88, 88), (142, 130, 116), (182, 170, 146), (214, 204, 178))
MOSS = Ramp((52, 58, 42), (76, 86, 50), (104, 114, 60), (134, 142, 78), (164, 168, 104))
LICHEN = (178, 156, 92)
PALE_LICHEN = (176, 178, 152)

WHITE_BLOSSOM = ((248, 242, 222), (214, 208, 190), (224, 182, 80))     # petal, its shade, heart
PINK_BLOSSOM = ((226, 140, 158), (184, 88, 118), (244, 204, 190))


# ── Bushes ───────────────────────────────────────────────────────────────────

@cached
def bush(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """A low bush. Variants repeat by kind: myrtle, oleander, wild lavender among sage."""
    return (_myrtle, _oleander, _lavender)[variant % 3](w, h, variant // 3).surface()


def _mound(shape: Shape, step: tuple[float, float], seed: object) -> list[tuple[float, float]]:
    """Centres of sprays that fill a low rounded bush, back row first."""
    height, width = shape
    random = rng("mound", seed)
    across, tall = step
    high = min(height, 0.8 * width + 6)                     # never a haystack
    rows = max(2, round(high / tall / 1.05))
    spots = []
    for row in range(rows):
        down = row / (rows - 1)
        reach = (width / 2 - across - 1) * (0.45 + 0.55 * math.sqrt(1 - (1 - down) ** 2))
        shift = random.normal(0, 0.02) * width
        count = max(2, round(2 * reach / across * 1.15) + row % 2)
        for i in range(count):
            aside = ((i + 0.5) / count * 2 - 1) if count > 1 else 0
            x = width / 2 + shift + aside * reach + random.normal(0, 0.16 * across)
            y = height - high + tall + 1 + down * (high - 2 * tall - 3) + random.normal(0, 0.8)
            y += (1 - down) * 0.16 * high * aside ** 2      # rounded shoulders
            spots.append((min(max(x, across + 1), width - across - 1), y))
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
    """A loose shrub, wider than high: long stems leaning out from one root, in late bloom."""
    pic = Picture(w * T, h * T)
    height, width = pic.shape
    layer = Leaves(pic.shape, "oleander", w, h, variant)
    random = layer.rng
    foot, high = height - 5, min(height - 9, 0.6 * width)
    stems = round(4 + width / 11)
    spots = []
    levels = np.linspace(1.0, 0.22, max(3, round(high / 7.5)))
    for i in range(stems):
        aside = (i + random.uniform(0.15, 0.85)) / stems * 2 - 1
        reach = random.uniform(0.62, 1.0)
        tip = (width / 2 + aside * (width / 2 - 10), foot - high * reach * (1 - 0.3 * aside ** 2))
        stem = distance(pic.shape, [(width / 2 + 3 * aside, height - 3),
                                    (width / 2 + 0.55 * aside * (width / 2 - 10),
                                     foot - 0.62 * (foot - tip[1])), tip]) < 0.9
        pic.paint(stem, STEM.mid if aside < 0 else STEM.dark)
        for along in levels:
            x = width / 2 + aside * (width / 2 - 9) * (0.35 + 0.65 * along) * (0.8 + 0.2 * reach)
            y = foot - high * reach * along * (1 - 0.3 * aside ** 2)
            spots.append((x + random.normal(0, 1), min(max(y, 9), height - 7), along))
    spots.sort(key=lambda spot: spot[1])
    for x, y, along in spots:
        bright = (0.7 - 0.28 * (2 * x / width - 1) - 0.34 * (y - foot + high) / high
                  + 0.06 * along + random.normal(0, 0.06))
        layer.spray("lance", x, y, random.uniform(5.5, 8), random.uniform(4.5, 6), 7.5,
                    low=0.32 * bright, high=bright + 0.14, density=0.75, fill=0.5, droop=-0.7,
                    hue=0.9 * bright - 0.3, shade=0.4, tilt=0.35 * (2 * x / width - 1))
    layer.onto(pic, OLEANDER, OLEANDER_SUN, shade=0.4)
    tips = [(x, y - 1) for x, y, along in spots if along == 1.0]
    _blossoms(pic, tips * h, PINK_BLOSSOM, 0.75, ("oleander", w, h, variant))
    return pic


def _lavender(w: int, h: int, variant: int) -> Picture:
    """Wild scrub of the dry hills, sage and lavender grown together: grey, few dull spikes."""
    pic = Picture(w * T, h * T)
    height, width = pic.shape
    layer = Leaves(pic.shape, "scrub", w, h, variant)
    random = layer.rng
    cushions = 2 + w + h - 2
    high = min(height - 9, 19 + 7 * (w - 1))
    middles = (np.arange(cushions) + random.uniform(0.25, 0.75, cushions)) / cushions
    for middle in random.permutation(middles):
        x = 9 + middle * (width - 18)
        tall = high * random.uniform(0.6, 1.0) * (1 - 0.8 * (middle - 0.5) ** 2)
        wide = min(random.uniform(7.5, 11), x - 1, width - x - 1)
        for level in (1.0, 0.62, 0.3):
            y = height - 5 - (tall - 6) * level
            for side in (-0.45, 0.45) if level < 1 else (0.0,):
                bright = 0.74 - 0.24 * (2 * x / width - 1) - 0.2 * side - 0.26 * (1 - level)
                layer.spray("oval", x + side * wide, y + random.normal(0, 1), wide * 0.62, 5, 4.6,
                            low=0.34 * bright, high=bright + 0.1, density=0.75, fill=0.55,
                            droop=-1.0, hue=random.uniform(-0.1, 0.35), shade=0.35)
    layer.onto(pic, SAGE, SAGE_DRY)
    for _ in range(4 * w + 2 * h):                                      # spikes, here and there
        x = width / 2 + random.uniform(-0.42, 0.42) * width
        rows = np.flatnonzero(pic.mask[:, int(x)])
        if not len(rows):
            continue
        y, lean = rows[0] + random.uniform(1, 5), random.normal(0, 0.16) + (x / width - 0.5) * 0.5
        for step in range(int(random.integers(5, 9))):
            row, column = int(y - step), int(x + lean * step)
            if 0 <= row < height and 0 <= column < width:
                tone = SPIKE[int(random.integers(1, 4))] if step > 2 else SAGE.light
                pic.color[row, column], pic.alpha[row, column] = tone, 1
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
