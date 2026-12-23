"""Leaves and blossoms of the old art, still growing on the old terrace wall (structures.py).

Everything here draws onto a logical-size surface at a given spot.
"""

from __future__ import annotations

import math
import random

import pygame

from systems.sprites.palette import FOLIAGE, Ramp
from systems.sprites.pixel_art import stamp

Point = tuple[float, float]

IVY = Ramp((30, 50, 46), (44, 76, 54), (68, 106, 62), (104, 144, 80), (150, 180, 108))
MYRTLE = Ramp((150, 150, 142), (196, 196, 184), (232, 230, 220), (248, 246, 238), (255, 253, 246))


def leaf_clump(surf: pygame.Surface, rng: random.Random, center: Point, radius: float,
               colors: Ramp = FOLIAGE) -> None:
    """A tuft of leaves lit from the top-left, in the manner of the tree crowns."""
    cx, cy = center
    for dx, dy, r, color in ((0, 0, radius, colors.deep),
                             (-0.5, -0.6, radius - 0.8, colors.dark),
                             (-1, -1.2, radius - 1.8, colors.mid)):
        if r > 0.6:
            pygame.draw.circle(surf, color, (cx + dx, cy + dy), r)
    for _ in range(int(radius * 2.5)):
        a, d = rng.uniform(0, math.tau), rng.uniform(0, radius)
        x, y = round(cx + math.cos(a) * d), round(cy + math.sin(a) * d)
        lit = (cx - x) + (cy - y) * 1.3
        if 0 <= x < surf.get_width() and 0 <= y < surf.get_height():
            surf.set_at((x, y),
                        colors.light if lit > 1 else colors.mid if lit > -2 else colors.deep)


def blossoms(surf: pygame.Surface, rng: random.Random, center: Point, radius: float,
             bloom: Ramp, count: int) -> None:
    """Small flowers scattered over a clump."""
    for _ in range(count):
        a, d = rng.uniform(0, math.tau), rng.uniform(0, radius)
        stamp(surf, ["lm", "md"], {"l": bloom.light, "m": bloom.mid, "d": bloom.dark},
              (round(center[0] + math.cos(a) * d) - 1, round(center[1] + math.sin(a) * d) - 1))
