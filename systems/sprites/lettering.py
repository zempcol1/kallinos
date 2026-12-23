"""The title's letters: capitals as a stonecutter draws them, raised and gilded.

A letter is a few strokes, each a path of ``(x, y, half width)`` in px from its upper left
corner. Every stroke is a ridge that slopes down to its edges, like metal cut to a prism, and
where strokes meet the higher one wins; the light then falls on clean facets.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pygame

from systems.sprites.paint import Array, Picture, Shape, grid, grow, light, noise, tones
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

Stroke = Sequence[tuple[float, float, float]]

GOLD = Ramp((86, 44, 34), (148, 84, 42), (212, 146, 62), (246, 202, 108), (255, 244, 196))
EDGE = (44, 22, 34)
SHADE = (22, 14, 34)

CAP = 62                            # height of a capital
SPACE = 8                           # between two letters
MARGIN = 8                          # around the word, for edge and shadow
THICK, THIN, SERIF = 5.6, 3.1, 2.5
_LOW = CAP - 1.2                    # middle line of the serifs on the ground


def _serif(left: float, right: float, up: bool = False) -> Stroke:
    line = 1.2 if up else _LOW
    middle = (left + right) / 2
    return (left, line, 1.6), (middle, line + (1.2 if up else -1.2), SERIF), (right, line, 1.6)


def _bow(cx: float, cy: float, rx: float, ry: float) -> Stroke:
    """The ring of an O, thick at its sides."""
    turns = np.linspace(0, math.tau, 41)
    return [(cx + rx * math.cos(a), cy + ry * math.sin(a),
             THIN + (THICK - THIN) * abs(math.cos(a - 0.2)) ** 1.5) for a in turns]


def _curve(points: Stroke, steps: int = 6) -> Stroke:
    """A smooth stroke through these points."""
    knots = np.array([points[0], *points, points[-1]], float)
    result = []
    for a, b, c, d in zip(knots, knots[1:], knots[2:], knots[3:]):
        for t in np.linspace(0, 1, steps, endpoint=False):
            result.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                       + (3 * b - a - 3 * c + d) * t ** 3)))
    return [*result, tuple(points[-1])]


# Letter: its width and its strokes
_CAPITALS: dict[str, tuple[int, tuple[Stroke, ...]]] = {
    "K": (55, (((10, 0, THICK), (10, CAP, THICK)), _serif(1, 19, up=True), _serif(1, 19),
               ((45, 0, THIN), (14, 37, THIN)), _serif(36, 53, up=True),
               ((25, 26, THIN), (29, 33, THICK), (47, CAP, THICK)), _serif(39, 57))),
    "A": (60, (((30, -2, THIN), (8, CAP, THIN)), ((28.5, -3, THICK), (50, CAP, THICK)),
               ((17, 41, 2.2), (42, 41, 2.2)), _serif(1, 16), _serif(42, 60))),
    "L": (43, (((10, 0, THICK), (10, CAP, THICK)), _serif(1, 19, up=True),
               ((1, _LOW, 1.6), (12, CAP - 2.4, THIN), (38, CAP - 2.4, THIN)),
               ((38, CAP, THIN), (41, 45, 1.6)))),
    "I": (20, (((10, 0, THICK), (10, CAP, THICK)), _serif(1, 19, up=True), _serif(1, 19))),
    "N": (58, (((9, 0, THIN), (9, CAP, THIN)), ((9, -1, THICK), (48, CAP + 1, THICK)),
               ((49, 0, THIN), (49, CAP, THIN)), _serif(0, 11, up=True), _serif(1, 17),
               _serif(41, 57, up=True))),
    "O": (62, (_bow(31, 31, 26.5, 28.4),)),
    "S": (40, (_curve(((34, 11, 2), (29, 4.5, 2.6), (20, 2.4, 2.8), (10, 7, 4), (8.5, 17, 5),
                       (17, 26.5, 5.2), (28, 34, 5.2), (33.5, 45, 5), (28, 56, 4),
                       (17, CAP - 2.6, 2.8), (8, 57, 2.6), (4, 50, 2))),
               ((35, 1, 1.5), (34.6, 16, 2)), ((3.6, 45, 2), (3.2, CAP - 1, 1.5)))),
}


def _ridges(shape: Shape, strokes: Sequence[Stroke], left: float, top: float) -> Array:
    """The strokes of one letter as a height field of sharp ridges."""
    y, x = grid(shape)
    field = np.zeros(shape)
    for stroke in strokes:
        for (x0, y0, r0), (x1, y1, r1) in zip(stroke, stroke[1:]):
            dx, dy = x1 - x0, y1 - y0
            along = np.clip(((x - left - x0) * dx + (y - top - y0) * dy)
                            / (dx * dx + dy * dy or 1), 0, 1)
            away = np.hypot(x - left - x0 - along * dx, y - top - y0 - along * dy)
            np.maximum(field, r0 + (r1 - r0) * along - away, out=field)
    return np.where((y > top) & (y < top + CAP), field, 0)


def _word(text: str) -> Array:
    width = sum(_CAPITALS[letter][0] for letter in text) + SPACE * (len(text) - 1)
    field = np.zeros((CAP + 2 * MARGIN, width + 2 * MARGIN))
    left = MARGIN
    for letter in text:
        wide, strokes = _CAPITALS[letter]
        here = np.s_[:, left - 4:left + wide + 4]
        field[here] = np.maximum(field[here], _ridges(field[here].shape, strokes, 4, MARGIN))
        left += wide + SPACE
    return field


@cached
def gilded(text: str) -> pygame.Surface:
    """The word in golden capitals, with a dark edge and a shadow on what is behind it."""
    field = _word(text)
    shape = field.shape
    letters = field > 0.35
    y, x = grid(shape)
    down = (y - MARGIN) / CAP
    pic = Picture(shape[1], shape[0])
    edge = grow(letters, 2)
    shadow = np.zeros(shape, bool)
    shadow[5:, 4:] = edge[:-5, :-4]
    pic.paint(shadow, SHADE)
    pic.alpha *= 0.6
    pic.paint(edge, EDGE)
    pic.alpha[edge] = 1
    bright = 0.52 + 1.15 * (light(1.3 * field) - 0.62) + 0.2 * (0.5 - down)
    leaf = noise(shape, (9, 14), "gilding") + 0.4 * noise(shape, 3, "wear")
    pic.paint(letters, tones(bright + 0.12 * (leaf - 0.7), GOLD, steps=12))
    return pic.surface()


@cached
def letter_faces(text: str) -> pygame.Surface:
    """White where :func:`gilded` has gold: what a gleam may run over."""
    pic = Picture(*_word(text).shape[::-1])
    pic.paint(_word(text) > 0.35, (255, 255, 255))
    pic.color[:] = 255
    return pic.surface()
