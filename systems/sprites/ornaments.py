"""Ornaments of Greek painted pottery: the decoration of panels, cards and menus.

The interface looks like a black-glazed vase: warm near-black ``GLAZE`` with
figures and lines in the orange of the clay (``FIGURE``). Everything here is
drawn at logical size and scaled by ``ORNAMENT_SCALE``, the pixel size of the
small text.
"""

from __future__ import annotations

import math

import pygame

from systems.sprites.palette import INK, Ramp
from systems.sprites.pixel_art import cached, from_grid, outline, scale

ORNAMENT_SCALE = 2

GLAZE = Ramp((14, 9, 9), (22, 15, 14), (30, 21, 19), (44, 30, 26), (62, 42, 34))
FIGURE = Ramp((78, 38, 28), (138, 70, 42), (204, 124, 66), (232, 168, 98), (252, 214, 150))
GOLD_LEAF = Ramp((94, 58, 30), (156, 104, 40), (214, 160, 62), (246, 206, 104), (255, 242, 184))

_MEANDER = [      # one turn of the Greek key; it repeats along the band
    "#####.",
    "#...#.",
    "#.###.",
    "#.....",
    "######",
]
_FRET = [         # a key coiled into a corner (top-left)
    "#######",
    "#.....#",
    "#.###.#",
    "#.#.#.#",
    "#.#...#",
    "#.#####",
    "#......",
]
_SPRIG = [        # a laurel sprig, tip to the right
    "...yl...yl...yl.....",
    "..ylm..ylm..ylm.....",
    ".llm..llm..llm......",
    ".mm...mm...mm.yll...",
    "ddddddddddddddmmmmml",
    ".ll...ll...ll.ddd...",
    ".mml..mml..mml......",
    "..dml..dml..dml.....",
    "...dm...dm...dm.....",
]


@cached
def meander(width: int, color: tuple = FIGURE.mid, framed: bool = True) -> pygame.Surface:
    """A Greek-key band, at most ``width`` screen pixels wide, in whole turns.

    ``framed`` adds the painter's lines above and below it.
    """
    turn, rows = len(_MEANDER[0]), len(_MEANDER)
    turns = max(1, (width // ORNAMENT_SCALE - 1) // turn)
    margin = 2 if framed else 0
    surf = pygame.Surface((turns * turn + 1, rows + 2 * margin), pygame.SRCALPHA)
    key = from_grid(_MEANDER, {"#": color})
    for i in range(turns):
        surf.blit(key, (i * turn, margin))
    pygame.draw.line(surf, color, (turns * turn, margin), (turns * turn, margin + rows - 1))
    if framed:
        for y in (0, surf.get_height() - 1):
            pygame.draw.line(surf, color, (0, y), (surf.get_width(), y))
    return scale(surf, ORNAMENT_SCALE)


@cached
def fret_corner(flip_x: bool, flip_y: bool, color: tuple = FIGURE.mid) -> pygame.Surface:
    """The coiled key for one corner of a panel (drawn for the top-left one)."""
    corner = scale(from_grid(_FRET, {"#": color}), ORNAMENT_SCALE)
    return pygame.transform.flip(corner, flip_x, flip_y)


def _leaf(surf: pygame.Surface, base: tuple[float, float], angle: float, length: float,
          tones: Ramp) -> None:
    """A pointed laurel leaf growing from ``base``; its upper side catches the light."""
    ax, ay = math.cos(angle), math.sin(angle)
    side_x, side_y = -ay, ax
    if side_y > 0:                          # the side that faces up
        side_x, side_y = -side_x, -side_y
    tip = (base[0] + ax * length, base[1] + ay * length)
    belly = (base[0] + ax * length * 0.45, base[1] + ay * length * 0.45)
    half = length * 0.26
    for sign, color in ((-1, tones.dark), (1, tones.light)):
        edge = (belly[0] + side_x * half * sign, belly[1] + side_y * half * sign)
        pygame.draw.polygon(surf, color, [base, edge, tip])
    pygame.draw.line(surf, tones.mid, base, tip)


@cached
def wreath(radius: int = 26, factor: int = 3) -> pygame.Surface:
    """A golden laurel wreath, open at the top: the prize of victors.

    ``radius`` is in logical pixels, the result is scaled by ``factor``.
    """
    leaf = radius * 0.42
    size = round((radius + leaf) * 2) + 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    center = size / 2
    gap, count = 0.42, 9                     # half the opening (rad), leaf pairs per branch
    for side in (-1, 1):
        def point(t: float, r: float = radius) -> tuple[float, float]:
            """Along the branch: t = 0 at the knot below, 1 at the tip."""
            a = math.pi / 2 - side * t * (math.pi - gap)
            return center + math.cos(a) * r, center + math.sin(a) * r

        stem = [point(i / 24) for i in range(25)]
        pygame.draw.lines(surf, GOLD_LEAF.dark, False, stem, 1)
        for i in range(count):
            t = (i + 0.6) / count
            x, y = point(t)
            ahead = point(min(1.0, t + 0.04))
            along = math.atan2(ahead[1] - y, ahead[0] - x)
            size_here = leaf * (1.0 - 0.3 * t)
            for spread in (0.62, -0.62):
                _leaf(surf, (x, y), along + spread, size_here, GOLD_LEAF)
        tip = point(1.0)
        before = point(0.96)
        _leaf(surf, tip, math.atan2(tip[1] - before[1], tip[0] - before[0]), leaf * 0.7,
              GOLD_LEAF)
    # The knot of ribbon holding both branches
    knot = pygame.Rect(0, 0, 5, 4)
    knot.center = (round(center), round(center + radius))
    pygame.draw.ellipse(surf, FIGURE.mid, knot)
    for dx in (-1, 1):
        pygame.draw.line(surf, FIGURE.dark, knot.center, (knot.centerx + dx * 4, knot.bottom + 3))
    return scale(outline(surf, INK), factor)


@cached
def medallion(radius: int = 26, factor: int = 3) -> pygame.Surface:
    """The laurel wreath around a glazed disc, like the picture inside a drinking cup."""
    prize = wreath(radius, 1)
    surf = pygame.Surface(prize.get_size(), pygame.SRCALPHA)
    center = (surf.get_width() // 2, surf.get_height() // 2)
    pygame.draw.circle(surf, FIGURE.dark, center, radius)
    pygame.draw.circle(surf, GLAZE.dark, center, radius - 1)
    pygame.draw.circle(surf, FIGURE.dark, center, radius - round(radius * 0.22), 1)
    surf.blit(prize, (0, 0))
    return scale(surf, factor)


@cached
def laurel(flip: bool = False) -> pygame.Surface:
    """A golden laurel sprig, the menu cursor: its leaves sweep left, towards the option
    before it (with ``flip`` right, towards the option after it)."""
    grid = from_grid(_SPRIG, {"y": GOLD_LEAF.glow, "l": GOLD_LEAF.light, "m": GOLD_LEAF.mid,
                              "d": GOLD_LEAF.dark})
    surf = pygame.Surface((grid.get_width() + 2, grid.get_height() + 2), pygame.SRCALPHA)
    surf.blit(grid, (1, 1))
    surf = outline(surf, INK)
    return scale(pygame.transform.flip(surf, True, False) if flip else surf, ORNAMENT_SCALE)
