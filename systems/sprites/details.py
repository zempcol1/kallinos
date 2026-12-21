"""Small things that dress bigger sprites: painted jars, leaves, vines, potted herbs, weeds.

Everything here draws onto a logical-size surface at a given spot, so houses, the
temple, village props and furniture share the same jars and greenery.
"""

from __future__ import annotations

import math
import random

import pygame

from systems.sprites.palette import CLAY, FOLIAGE, WOOD, Ramp, ramp, tone
from systems.sprites.pixel_art import Color, seeded, stamp

Point = tuple[float, float]

IVY = Ramp((30, 50, 46), (44, 76, 54), (68, 106, 62), (104, 144, 80), (150, 180, 108))
VINE = Ramp((48, 64, 40), (78, 100, 46), (116, 142, 58), (160, 182, 80), (204, 212, 120))
MYRTLE = Ramp((150, 150, 142), (196, 196, 184), (232, 230, 220), (248, 246, 238), (255, 253, 246))
OLEANDER = Ramp((122, 44, 76), (172, 70, 98), (214, 108, 130), (238, 154, 166), (252, 204, 204))
THYME = Ramp((84, 60, 108), (116, 86, 142), (150, 118, 172), (184, 154, 198), (214, 190, 220))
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


def potted_plant(surf: pygame.Surface, rng: random.Random, x: int, y: int,
                 bloom: Ramp | None = None, size: float = 3.6) -> None:
    """A herb or a small shrub in a clay pot; the pot's foot is centered at (x, y)."""
    leaf_clump(surf, rng, (x, y - 4 - size), size)
    if bloom:
        blossoms(surf, rng, (x, y - 4 - size), size, bloom, 5)
    stamp(surf, ["ggllmmd", ".lmmmd.", ".lmmdd.", "..mdD.."], _POT_PALETTE, (x - 3, y - 3))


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


def climber(surf: pygame.Surface, rng: random.Random, x: int, top: int, bottom: int,
            reach: int, colors: Ramp = IVY) -> None:
    """Ivy up a wall: a stem from the ground and leaves thickening towards the eave.

    ``reach`` is how far the top spreads along the eave, to the right if positive.
    """
    side = 1 if reach > 0 else -1
    stem(surf, x, top, bottom, x)
    for y in range(bottom - 3, top + 6, -5):
        leaf_clump(surf, rng, (x + rng.uniform(-1, 1.5), y), rng.uniform(1.8, 2.7), colors)
    for i in range(abs(reach) // 3 + 1):
        spot = (x + side * i * 3, top + 2 + rng.uniform(-1.2, 1.2) - i * 0.15)
        leaf_clump(surf, rng, spot, 4.2 - i * 0.28, colors)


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


def grass_tufts(surf: pygame.Surface, rng: random.Random, left: int, right: int, bottom: int,
                skip: range = range(0)) -> None:
    """Weeds growing against the foot of something built, except in front of ``skip``."""
    x = left + rng.randint(0, 4)
    while x < right - 3:
        if x not in skip:
            height = rng.randint(2, 4)
            for i, color in ((0, FOLIAGE.mid), (1, FOLIAGE.light), (2, FOLIAGE.dark)):
                pygame.draw.line(surf, color, (x + i, bottom - height + (i != 1)),
                                 (x + i, bottom - 1))
            if x:
                surf.set_at((x - 1, bottom - 1), FOLIAGE.dark)
        x += rng.choice((3, 4, 7, 12, 15))


def drying_bundles(surf: pygame.Surface, rng: random.Random, left: int, right: int,
                   y: int) -> None:
    """Bundles of herbs and strings of garlic hanging from a cord."""
    pygame.draw.line(surf, WOOD.glow, (left, y), (right, y))
    for i, x in enumerate(range(left + 2, right - 1, 5)):
        if i % 3 == 1:
            stamp(surf, [".s.", "gsl", "sgl", ".l."],
                  {"s": (176, 160, 136), "g": (250, 244, 230), "l": (226, 214, 192)}, (x - 1, y))
        else:
            dry = ramp((138, 142, 84) if i % 2 else (168, 120, 76))
            length = rng.randint(4, 6)
            for k in range(length):
                pygame.draw.line(surf, dry[max(1, 3 - k // 2)], (x - (k > 1), y + k),
                                 (x + (k > 1), y + k))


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
