"""Small things that dress bigger sprites: painted jars, leaves, vines, the Greek key.

Everything here draws onto a logical-size surface at a given spot, so the temple,
village props and furniture share the same jars and greenery.
"""

from __future__ import annotations

import math
import random

import pygame

from systems.sprites.palette import CLAY, FOLIAGE, WOOD, Ramp, tone
from systems.sprites.pixel_art import Color, seeded, stamp

Point = tuple[float, float]

IVY = Ramp((30, 50, 46), (44, 76, 54), (68, 106, 62), (104, 144, 80), (150, 180, 108))
VINE = Ramp((48, 64, 40), (78, 100, 46), (116, 142, 58), (160, 182, 80), (204, 212, 120))
MYRTLE = Ramp((150, 150, 142), (196, 196, 184), (232, 230, 220), (248, 246, 238), (255, 253, 246))
GRAPES = Ramp((50, 30, 70), (76, 44, 96), (108, 66, 128), (146, 102, 160), (190, 152, 196))


# ── Painted pottery ──────────────────────────────────────────────────────────
GLAZE = (44, 32, 36)                # the black of black-figure pottery
_POT_PALETTE = {"D": CLAY.deep, "d": CLAY.dark, "m": CLAY.mid, "l": CLAY.light, "g": CLAY.glow,
                "k": GLAZE, "K": tone(GLAZE, 0.35)}
_AMPHORA = [        # black-figure amphora: glazed neck and foot, a dark scene on the belly
    "..kKkkk..",
    "...lmd...",
    ".lllmddd.",
    "l..lmd..d",
    "m.lgmmd.d",
    ".mlgmmdD.",
    ".lgmkmmd.",
    ".lgkkmkd.",
    ".lmkmkkd.",
    ".kKkkkkk.",
    "..lmmmd..",
    "..kKkkk..",
    "...lmd...",
    "..kkkkk..",
]
_PITHOS = [         # squat storage jar with a dotted band
    "..kKkkk..",
    "...lmd...",
    ".lgmmmmd.",
    "lgmmmmmdD",
    "kKkkkkkkk",
    "lkmkmkmkD",
    "kKkkkkkkk",
    ".lmmmmdD.",
    "..lmmdD..",
    "..kkkkk..",
]


def jar(surf: pygame.Surface, x: int, y: int, tall: bool) -> None:
    """A painted jar standing with its foot centered at (x, y): a tall amphora or a pithos."""
    rows = _AMPHORA if tall else _PITHOS
    stamp(surf, rows, _POT_PALETTE, (x - 4, y - len(rows) + 1))


# ── Greenery ─────────────────────────────────────────────────────────────────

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


def grape_bunch(surf: pygame.Surface, x: int, y: int) -> None:
    """A hanging bunch of dark grapes; (x, y) is the top left."""
    stamp(surf, ["lml", "mdm", "dmD", ".d."],
          {"l": GRAPES.light, "m": GRAPES.mid, "d": GRAPES.dark, "D": GRAPES.deep}, (x, y))


def stem(surf: pygame.Surface, x: int, top: int, bottom: int, seed: object = 0) -> None:
    """A twisted woody stem climbing from ``bottom`` to ``top``."""
    phase = seeded("stem", seed).uniform(0, math.tau)
    for y in range(top, bottom):
        sway = round(math.sin(y * 0.4 + phase) * 1.1)
        surf.set_at((x + sway, y), WOOD.mid)
        surf.set_at((x + sway + 1, y), WOOD.deep)


def vine_canopy(surf: pygame.Surface, rng: random.Random, left: int, right: int, y: int,
                depth: int = 1) -> None:
    """Grapevine leaves over a beam from ``left`` to ``right``, with bunches hanging down.

    ``depth`` rows of clumps make the canopy taller, for arbors seen from above.
    """
    for row in range(depth):
        for x in range(left, right + 1, 5):
            leaf_clump(surf, rng, (x + rng.uniform(-1.5, 1.5),
                                   y - (depth - 1 - row) * 4 + rng.uniform(-1, 1.5)), 4.3, VINE)
    for x in range(left + 4, right - 4, 10):
        grape_bunch(surf, x + rng.randint(-1, 1), y + 3)


# ── Ornament ─────────────────────────────────────────────────────────────────

_KEY = ("kkkkk.", "k...k.", "k.kkk.", "k.....", "kkkkkk")
_SMALL_KEY = ("kkkk.", "k..k.", "k.kkk")


def meander(surf: pygame.Surface, left: int, right: int, y: int, color: Color,
            tall: bool = False) -> None:
    """A Greek key running from ``left`` to ``right``: 3 px high, or 5 px if ``tall``."""
    rows = _KEY if tall else _SMALL_KEY
    for x in range(left, right):
        for dy, row in enumerate(rows):
            if row[(x - left) % len(row)] == "k":
                surf.set_at((x, y + dy), color)
