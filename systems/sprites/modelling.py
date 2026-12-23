"""Modelling a big figure (a fighter, a creature) part by part.

A :class:`Space` says where points lie: ``(x, up)`` in px from the middle of the lower
edge, where the figure stands. A :class:`Model` is the picture: every part is a height
field of rounded limbs, painted over what is there in a few flat tones of the map's light.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import NamedTuple

import numpy as np

from systems.sprites.paint import Array, Picture, light, limbs, mix, polygon, tones
from systems.sprites.palette import smooth
from systems.sprites.pixel_art import Color

Spot = tuple[float, float]
Path = Sequence[tuple[float, float, float]]     # (x, up, radius)

_FALLEN = (70, 26, 34)              # the shadow one part throws on the next


class Space(NamedTuple):
    """The canvas of a figure and its measure."""

    width: int
    height: int
    sole: int = 2                   # px kept free below the ground line, for the contour
    middle: int | None = None       # px from the left edge to where the figure stands

    @property
    def shape(self) -> tuple[int, int]:
        return self.height, self.width

    def at(self, x: float, up: float) -> Spot:
        """A point of the figure on the canvas."""
        middle = self.width / 2 if self.middle is None else self.middle
        return middle + x, self.height - self.sole - up

    def form(self, *paths: Path) -> Array:
        """Rounded limbs grown together, as a height field."""
        return limbs(self.shape, [[(*self.at(x, up), r) for x, up, r in path] for path in paths])

    def outline(self, spots: Sequence[Spot], samples: int = 6) -> Array:
        """The inside of a smooth closed curve through these spots."""
        return polygon(self.shape, [self.at(*spot) for spot in smooth(spots, samples)])


def between(a: Spot, b: Spot, share: float) -> Spot:
    return a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share


class Model:
    """The figure being painted."""

    fallen: Color = _FALLEN

    def __init__(self, space: Space) -> None:
        self.space = space
        self.pic = Picture(space.width, space.height)

    def at(self, x: float, up: float) -> Spot:
        return self.space.at(x, up)

    def form(self, *paths: Path) -> Array:
        return self.space.form(*paths)

    @contextmanager
    def part(self, middle: Spot, width: int, height: int) -> Iterator[None]:
        """Work only on a part of the picture around a spot, which is much quicker."""
        whole, space = self.pic, self.space
        x, y = space.at(*middle)
        left = min(max(0, round(x - width / 2)), space.width - width)
        top = min(max(0, round(y - height / 2)), space.height - height)
        self.pic, *corner = whole.cut(left, top, width - 1, height - 1)
        self.space = Space(width, height, height - space.height + space.sole + top,
                           space.width // 2 - left)
        yield
        whole.put(self.pic, *corner)
        self.pic, self.space = whole, space

    def lay(self, field: Array, colors: Sequence[Color], *, dim: float = 0.0, relief: float = 0.8,
            texture: Array | float = 0.0, where: Array | None = None, shadow: float = 0.34,
            steps: int = 7, rim: float = 0.34) -> Array:
        """Paint one part over what is there: its shadow, its tones, its darker far rim."""
        inside = field > 0.6 if where is None else where
        rows, columns = np.flatnonzero(inside.any(axis=1)), np.flatnonzero(inside.any(axis=0))
        if not rows.size:
            return inside
        top, left = max(0, rows[0] - 3), max(0, columns[0] - 3)
        here = np.s_[top:rows[-1] + 8, left:columns[-1] + 8]        # all the rest stays as it is
        shape = inside[here].shape
        pic, part = self.pic, Picture(shape[1], shape[0])
        if shadow:
            fallen = np.zeros(shape, bool)
            fallen[4:, 3:] = inside[here][:-4, :-3]
            fallen &= pic.mask[here] & ~inside[here]
            pic.color[here] = mix(pic.color[here], self.fallen, shadow * fallen)
        grain = texture[here] if isinstance(texture, np.ndarray) else texture
        bright = 0.5 + (light(field[here], relief) - 0.66) * 1.15 - dim + grain
        part.paint(inside[here], tones(bright, colors, steps=steps))
        if rim:
            part.outline(rim, 0.06)
        pic.stamp(part, left, top)
        return inside
