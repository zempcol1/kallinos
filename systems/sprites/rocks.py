"""Limestone as it lies in the open: boulders, and the rock painter for whatever is cut by nature.

Everything here is on the single pixel grid (see ``paint``).
"""

from __future__ import annotations

import math

import numpy as np
import pygame

import settings as s
from systems.sprites.marks import shifted
from systems.sprites.paint import (
    Array, Picture, Shape, distance, fractal, grid, light, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE
Rect = tuple[int, int, int, int]

ROCK = Ramp((66, 56, 66), (100, 88, 88), (142, 130, 116), (182, 170, 146), (214, 204, 178))
MOSS = Ramp((52, 58, 42), (76, 86, 50), (104, 114, 60), (134, 142, 78), (164, 168, 104))
LICHEN = (178, 156, 92)
PALE_LICHEN = (176, 178, 152)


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
        rock = block(pic.shape, place(x), y, rx, ry, random)
        paint_rock(pic, rock, (w, h, variant, i))
    pic.outline(0.5, 0.12)
    return pic.surface()


def block(shape: Shape, cx: float, cy: float, rx: float, ry: float,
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


def paint_rock(pic: Picture, rock: Array, seed: object) -> None:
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
    pic.paint(where & shifted(crack, 1, 1) & ~crack, ROCK.glow, 0.25)      # its lit lip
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
