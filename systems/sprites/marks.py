"""Small tools for painters, on top of ``paint``: single pixels, tiny drawings, moved shapes."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np

from systems.sprites.paint import Array, Picture
from systems.sprites.palette import Ramp


def dot(pic: Picture, x: float, y: float, color: Sequence[float]) -> None:
    """One pixel, if it is on the picture."""
    x, y = int(x), int(y)
    if 0 <= y < pic.shape[0] and 0 <= x < pic.shape[1]:
        pic.color[y, x] = color
        pic.alpha[y, x] = 1.0


def drawing(pic: Picture, rows: Sequence[str], left: float, top: float,
            colors: Mapping[str, Sequence[float]]) -> None:
    """A tiny picture, one letter per pixel; ``.`` leaves out what is there."""
    for row, marks in enumerate(rows):
        for column, mark in enumerate(marks):
            if mark != ".":
                dot(pic, left + column, top + row, colors[mark])


def ramp_color(colors: Ramp, value: float) -> tuple[float, ...]:
    """The tone of a ramp at a brightness 0 to 1, between its steps."""
    place = min(max(value, 0.0), 1.0) * (len(colors) - 1)
    low = min(int(place), len(colors) - 2)
    share = place - low
    return tuple(a + (b - a) * share for a, b in zip(colors[low], colors[low + 1]))


def shifted(mask: Array, right: int, down: int) -> Array:
    """A mask moved by whole pixels (below 0: left, up); what comes in from outside is empty."""
    height, width = mask.shape
    moved = np.zeros(mask.shape, bool)
    moved[max(0, down):height + min(0, down), max(0, right):width + min(0, right)] = \
        mask[max(0, -down):height - max(0, down), max(0, -right):width - max(0, right)]
    return moved


def front_of(top: Array, tall: int) -> Array:
    """The side that looks at us of a thing ``tall`` px high, below the ``top`` side given."""
    side = np.zeros(top.shape, bool)
    for drop in range(1, tall + 1):
        side[drop:] |= top[:-drop]
    return side & ~top
