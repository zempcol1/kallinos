"""Ornaments of Greek painted pottery: the decoration of panels, cards and menus.

The interface looks like a black-glazed vase: warm near-black ``GLAZE`` with
figures and lines in the orange of the clay (``FIGURE``). The bands are drawn with a
brush ``BRUSH`` px wide; wreaths and sprigs are leaves beaten from gold.
"""

from __future__ import annotations

import math

import numpy as np
import pygame

from systems.sprites.paint import Picture, dome, grid, grow, light, limb, tones
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached, from_grid

BRUSH = 2

GLAZE = Ramp((14, 9, 9), (22, 15, 14), (30, 21, 19), (44, 30, 26), (62, 42, 34))
FIGURE = Ramp((78, 38, 28), (138, 70, 42), (204, 124, 66), (232, 168, 98), (252, 214, 150))
GOLD_LEAF = Ramp((86, 44, 34), (148, 84, 42), (212, 146, 62), (246, 202, 108), (255, 244, 196))
GOLD_EDGE = (44, 22, 30)            # the dark gap around raised gold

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


@cached
def meander(width: int, color: tuple = FIGURE.mid, framed: bool = True) -> pygame.Surface:
    """A Greek-key band, at most ``width`` screen pixels wide, in whole turns.

    ``framed`` adds the painter's lines above and below it.
    """
    turn, rows = len(_MEANDER[0]), len(_MEANDER)
    turns = max(1, (width // BRUSH - 1) // turn)
    margin = 2 if framed else 0
    surf = pygame.Surface((turns * turn + 1, rows + 2 * margin), pygame.SRCALPHA)
    key = from_grid(_MEANDER, {"#": color})
    for i in range(turns):
        surf.blit(key, (i * turn, margin))
    pygame.draw.line(surf, color, (turns * turn, margin), (turns * turn, margin + rows - 1))
    if framed:
        for y in (0, surf.get_height() - 1):
            pygame.draw.line(surf, color, (0, y), (surf.get_width(), y))
    return pygame.transform.scale_by(surf, BRUSH)


@cached
def fret_corner(flip_x: bool, flip_y: bool, color: tuple = FIGURE.mid) -> pygame.Surface:
    """The coiled key for one corner of a panel (drawn for the top-left one)."""
    corner = pygame.transform.scale_by(from_grid(_FRET, {"#": color}), BRUSH)
    return pygame.transform.flip(corner, flip_x, flip_y)


def _leaf(pic: Picture, x: float, y: float, angle: float, length: float,
          bright: float = 0.0) -> None:
    """A laurel leaf growing from (x, y): pointed, folded along its rib, over what is there."""
    turn_x, turn_y = math.cos(angle), math.sin(angle)
    reach = 0.24 * length + 4
    part, left, top = pic.cut(min(x, x + turn_x * length) - reach,
                              min(y, y + turn_y * length) - reach,
                              abs(turn_x) * length + 2 * reach, abs(turn_y) * length + 2 * reach)
    py, px = grid(part.shape)
    py, px = py + top - y, px + left - x
    along = (px * turn_x + py * turn_y) / length
    aside = py * turn_x - px * turn_y
    inner = np.clip(along, 0, 1)
    half = 0.44 * length * inner ** 0.6 * (1 - inner) ** 0.85
    leaf = np.abs(aside) < half
    if not leaf.any():
        return
    shadow = np.zeros(part.shape, bool)
    shadow[2:, 1:] = grow(leaf)[:-2, :-1]
    part.shade(shadow & part.mask, 0.55, GOLD_LEAF.deep)
    part.paint(grow(leaf), GOLD_EDGE)
    fold = np.where(leaf, half - np.abs(aside), 0) + 0.12 * length * np.sin(math.pi * inner)
    value = 0.5 + 1.2 * (light(fold) - 0.62) + bright
    rib = (np.abs(aside) < 0.55) & (along > 0.06) & (along < 0.86)
    part.paint(leaf, tones(value + 0.22 * rib, GOLD_LEAF, steps=11))
    pic.put(part, left, top)


@cached
def wreath(radius: int = 78) -> pygame.Surface:
    """A golden laurel wreath, open at the top: the prize of victors."""
    leaf = 0.38 * radius
    size = round(2 * (radius + 0.9 * leaf)) + 4
    pic = Picture(size, size)
    middle = size / 2
    gap, count = 0.34, 12                       # half the opening (rad), nodes of a branch

    def point(side: int, t: float, r: float = radius) -> tuple[float, float]:
        """Along a branch: t = 0 at the knot below, 1 at the tip."""
        turn = math.pi / 2 - side * (0.05 + t * (math.pi - gap - 0.05))
        return middle + math.cos(turn) * r, middle + math.sin(turn) * r

    for side in (-1, 1):
        thick = radius / 40
        stem = limb(pic.shape, [(*point(side, i / 24 - 0.03), thick * (1.1 - 0.02 * i))
                                for i in range(25)])
        pic.paint(grow(stem > 0.3), GOLD_EDGE)
        pic.paint(stem > 0.3, tones(light(stem) - 0.3, GOLD_LEAF))
        for i in range(count):
            t = (i + 0.4) / count
            x, y = point(side, t)
            ahead_x, ahead_y = point(side, t + 0.05)
            along = math.atan2(ahead_y - y, ahead_x - x)
            long = leaf * (1.0 - 0.3 * t)
            for spread in (0.66, -0.66):
                _leaf(pic, x, y, along + side * spread, long)
            if i % 2:                           # berries in every other fork
                for turn in (along + 0.95, along - 0.95):
                    _knob(pic, x + math.cos(turn) * 0.42 * leaf, y + math.sin(turn) * 0.42 * leaf,
                          0.085 * leaf + 0.6, GOLD_LEAF)
            _leaf(pic, *point(side, t - 0.01), along, 0.9 * long, bright=0.06)
        x, y = point(side, 1.0)
        before_x, before_y = point(side, 0.96)
        _leaf(pic, x, y, math.atan2(y - before_y, x - before_x), 0.62 * leaf)
    _ribbon(pic, middle, middle + radius, radius / 78)
    return pic.surface()


def _knob(pic: Picture, x: float, y: float, r: float, colors: Ramp, flat: float = 1.0) -> None:
    """A little ball: a berry, or the knot of a ribbon (``flat`` below 1 presses it)."""
    part, left, top = pic.cut(x - r - 2, y - r - 2, 2 * r + 4, 2 * r + 4)
    ball = dome(part.shape, x - left, y - top, r, flat * r, flat * r)
    part.paint(grow(ball > 0), GOLD_EDGE)
    part.paint(ball > 0, tones(light(ball), colors, steps=8))
    pic.put(part, left, top)


def _ribbon(pic: Picture, x: float, y: float, size: float) -> None:
    """The red band that ties the branches: a knot, its two ends waving below."""
    for side in (-1, 1):
        end = limb(pic.shape, [(x + side * dx * size, y + dy * size, r * size) for dx, dy, r in
                               ((0, 0, 2.4), (6, 7, 2.6), (8, 14, 3.0), (14, 21, 3.2))])
        pic.paint(grow(end > 0.4), GOLD_EDGE)
        pic.paint(end > 0.4, tones(light(end) - 0.18 - 0.1 * side, FIGURE, steps=8))
    _knob(pic, x, y, 6.4 * size, FIGURE, flat=0.75)


@cached
def medallion(radius: int = 78) -> pygame.Surface:
    """The laurel wreath around a glazed disc, like the picture inside a drinking cup."""
    prize = wreath(radius)
    pic = Picture(*prize.get_size())
    y, x = grid(pic.shape)
    away = np.hypot(x - pic.shape[1] / 2, y - pic.shape[0] / 2)
    shine = np.hypot(x - 0.4 * pic.shape[1], y - 0.36 * pic.shape[0]) / radius
    pic.paint(away < 0.84 * radius, tones(0.4 - 0.26 * shine, GLAZE, steps=9))
    pic.paint(np.abs(away - 0.76 * radius) < 0.8, FIGURE.dark)
    surf = pic.surface()
    surf.blit(prize, (0, 0))
    return surf


SILVER = Ramp((52, 46, 60), (98, 94, 108), (150, 148, 156), (202, 200, 200), (244, 242, 232))
_OWL = (".o....o.....",           # Athena's owl looks at you, an olive sprig beside it
        ".oooooo..l..",
        "okkookko.ll.",
        "okKookKol...",
        ".ookkoo..l..",
        ".oOooOoo....",
        ".oOOoOOo....",
        "..oOOoOoo...",
        "...oooo.oo..",
        "...k.k......")


@cached
def coin() -> pygame.Surface:
    """A silver drachma with Athena's little owl."""
    radius = 12
    pic = Picture(2 * radius + 2, 2 * radius + 2)
    middle = radius + 1
    y, x = grid(pic.shape)
    away = np.hypot(x - middle, y - middle)
    across = ((middle - x) + (middle - y)) / radius         # towards the light
    field = tones(0.36 - 0.12 * across, SILVER, steps=9)    # the hollow of the stamp
    rim = tones(0.62 + 0.3 * across, SILVER, steps=9)
    pic.paint(away < radius, np.where((away > radius - 2.4)[..., None], rim, field))
    pic.outline(0.6, 0.2)
    surf = pic.surface()
    owl = from_grid(_OWL, {"o": SILVER.glow, "O": SILVER.light, "k": SILVER.deep,
                           "K": SILVER.glow, "l": SILVER.light})
    surf.blit(owl, (middle - 5, middle - 5))
    return surf


@cached
def laurel(flip: bool = False) -> pygame.Surface:
    """A golden laurel sprig, the menu cursor: its leaves sweep left, towards the option
    before it (with ``flip`` right, towards the option after it)."""
    pic = Picture(44, 22)
    stem = limb(pic.shape, [(14, 11, 0.7), (28, 10.6, 0.9), (42, 11.4, 1.2)])
    pic.paint(grow(stem > 0.3), GOLD_EDGE)
    pic.paint(stem > 0.3, GOLD_LEAF.mid)
    for x, long in ((36, 14), (26.5, 13.5), (17.5, 12.5)):
        for spread in (-0.6, 0.6):
            _leaf(pic, x, 11, math.pi + spread, long)
    _leaf(pic, 16, 11, math.pi, 14, bright=0.06)
    return pygame.transform.flip(pic.surface(), flip, False)
