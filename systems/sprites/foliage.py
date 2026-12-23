"""Leaves: the brush all trees and bushes are painted with.

A crown is built from **sprays**: little domes of leaves that hang outwards from a twig,
painted back to front, each throwing its shade on what is behind it. Every leaf is a
stamp a few pixels long with a lit and a shaded half. :class:`Leaves` only collects a
brightness and a hue per pixel; :meth:`Leaves.onto` turns them into the tones of the
plant's ramps in one go, which keeps a crown of two thousand leaves quick to paint.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import NamedTuple

import numpy as np

from systems.sprites.paint import SUN, Array, Picture, Shape, mix, rng, tones
from systems.sprites.palette import Ramp

TURNS = 24              # directions a leaf can point in
_DETAIL = 4             # sub-pixels per pixel when a leaf's shape is cut out

# Leaf shapes as lobes: (angle from the leaf's direction, length, half width), 1 = its length
LEAF_SHAPES: dict[str, tuple[tuple[float, float, float], ...]] = {
    "oval": ((0.0, 1.0, 0.25),),
    "lance": ((0.0, 1.0, 0.14),),
    "plane": ((0.0, 1.0, 0.17), (0.85, 0.8, 0.15), (-0.85, 0.8, 0.15),
              (1.9, 0.42, 0.13), (-1.9, 0.42, 0.13)),
    "round": ((0.0, 1.0, 0.36),),
    "vine": ((0.0, 1.0, 0.23), (0.85, 0.86, 0.21), (-0.85, 0.86, 0.21),
             (1.75, 0.6, 0.18), (-1.75, 0.6, 0.18)),
    "fig": ((0.0, 1.0, 0.21), (0.72, 0.84, 0.18), (-0.72, 0.84, 0.18),
            (1.6, 0.5, 0.17), (-1.6, 0.5, 0.17)),
}


class Stamps(NamedTuple):
    """All stamps of one leaf size: per turn, a row of pixels (the leaf's shade, then the leaf)."""

    down: Array         # (turn, pixel): offset from the stalk
    right: Array
    relief: Array       # how the pixel is lit within its leaf, about -1 to 1
    body: Array         # leaf, not its shade
    used: Array         # rows are padded to one length


@lru_cache(maxsize=None)
def _stamps(shape: str, length: float) -> Stamps:
    """The leaves of one shape and length (px), turned in every direction (0 = right, clockwise)."""
    rows = [_stamp(shape, length, math.tau * turn / TURNS) for turn in range(TURNS)]
    longest = max(len(row[0]) for row in rows)
    padded = [np.array([np.pad(row[i], (0, longest - len(row[i]))) for row in rows])
              for i in range(4)]
    used = np.arange(longest) < np.array([[len(row[0])] for row in rows])
    return Stamps(padded[0], padded[1], padded[2], padded[3].astype(bool), used)


def _stamp(shape: str, length: float, angle: float) -> tuple[Array, Array, Array, Array]:
    reach = math.ceil(length) + 2
    size = 2 * reach + 1
    step = (np.arange(size * _DETAIL) + 0.5) / _DETAIL - reach - 0.5
    y, x = step[:, None], step[None, :]
    inside = np.zeros((len(step), len(step)), bool)
    for lean, long, wide in LEAF_SHAPES[shape]:
        a = angle + lean
        along = (x * math.cos(a) + y * math.sin(a)) / (length * long)
        across = np.abs(y * math.cos(a) - x * math.sin(a)) / length
        near = (along > 0) & (along < 1) & (across < wide * 1.1)        # powers are slow
        t = along[near]
        inside[near] |= across[near] < wide * 2.6 * t ** 0.6 * (1 - t) ** 0.75
    mask = inside.reshape(size, _DETAIL, size, _DETAIL).sum(axis=(1, 3)) > 0.42 * _DETAIL ** 2
    under = np.zeros_like(mask)
    under[1:, 1:] = mask[:-1, 1:] | mask[1:, :-1] | mask[:-1, :-1]
    under &= ~mask
    # The two halves tilt away from the midrib like a shallow roof; one catches the sun
    y, x = np.mgrid[0:size, 0:size] - reach
    side = y * math.cos(angle) - x * math.sin(angle)
    facing = -math.sin(angle) * SUN[0] + math.cos(angle) * SUN[1]
    tilt = math.copysign(0.4 + 0.6 * abs(facing), facing)
    relief = np.where(np.abs(side) < 0.5, 0.3, np.sign(side) * tilt)
    relief += 0.5 * ((x * math.cos(angle) + y * math.sin(angle)) / length - 0.4)
    down, right = (np.concatenate((shade, leaf)) - reach
                   for shade, leaf in zip(np.nonzero(under), np.nonzero(mask)))
    return (down, right, np.concatenate((np.zeros(under.sum()), relief[mask])),
            np.arange(len(down)) >= under.sum())


class Leaves:
    """A layer of foliage being painted: brightness, hue and cover per pixel."""

    def __init__(self, shape: Shape, *seed: object) -> None:
        self.shape = shape
        self.value: Array = np.zeros(shape)
        self.hue: Array = np.zeros(shape)
        self.cover: Array = np.zeros(shape, bool)
        self.rng = rng("leaves", *seed)

    def put(self, kind: str, length: float, x: Array, y: Array, angle: Array, value: Array,
            hue: Array | float = 0.0, relief: float = 0.13) -> None:
        """Leaves with their stalks at (x, y), pointing at ``angle`` (radians, clockwise).

        Later ones lie over earlier ones; each has a thin shade at its lower right.
        """
        x, y, angle, value = (np.asarray(part, float) for part in (x, y, angle, value))
        sizes = self.rng.integers(0, 3, len(x))
        turns = np.round(angle / math.tau * TURNS).astype(int) % TURNS
        hue = np.broadcast_to(np.asarray(hue, float), x.shape)
        # Every size has its own table of stamps, so stretch the rows to one length first
        tables = [_stamps(kind, round(length * share, 1)) for share in (0.84, 0.97, 1.1)]
        longest = max(table.used.shape[1] for table in tables)
        rows = [np.zeros((len(x), longest), kind) for kind in (int, int, float, bool, bool)]
        for size, table in enumerate(tables):
            chosen = sizes == size
            for row, part in zip(rows, table):
                row[np.ix_(chosen, np.arange(part.shape[1]))] = part[turns[chosen]]
        down, right, lit, body, used = rows
        down, right = down + y.astype(int)[:, None], right + x.astype(int)[:, None]
        used &= (down >= 0) & (down < self.shape[0]) & (right >= 0) & (right < self.shape[1])
        tone = np.where(body, value[:, None] + relief * lit, 0.55 * value[:, None])
        spot = down * self.shape[1] + right
        self.value.reshape(-1)[spot[used]] = tone[used]         # the last leaf on a pixel wins
        used &= body
        self.hue.reshape(-1)[spot[used]] = np.broadcast_to(hue[:, None], spot.shape)[used]
        self.cover.reshape(-1)[spot[used]] = True

    def _window(self, x: float, y: float, rx: float, ry: float) -> tuple[tuple, Array, Array]:
        """The slice around an ellipse, and its coordinates from -1 to 1."""
        top, left = max(0, int(y - ry)), max(0, int(x - rx))
        dy, dx = np.mgrid[top:max(top, min(self.shape[0], int(y + ry) + 1)),
                          left:max(left, min(self.shape[1], int(x + rx) + 1))]
        here = np.s_[top:top + dy.shape[0], left:left + dy.shape[1]]
        return here, (dy + 0.5 - y) / ry, (dx + 0.5 - x) / rx

    def shadow(self, x: float, y: float, rx: float, ry: float, strength: float) -> None:
        """Dim what is painted so far in a soft ellipse."""
        here, dy, dx = self._window(x, y, rx, ry)
        self.value[here] *= 1 - strength * np.clip(1.4 * (1 - dx * dx - dy * dy), 0, 1)

    def spray(self, kind: str, x: float, y: float, rx: float, ry: float, length: float,
              low: float = 0.1, high: float = 0.9, density: float = 1.0, fill: float = 0.72,
              hue: float = 0.0, shade: float = 0.45, droop: float = 0.55,
              tilt: float = 0.0) -> None:
        """A dome of leaves around (x, y), hanging outwards from its top.

        Args:
            low, high: brightness of the leaves in its shade and in its sun.
            density: how closely the leaves stand (1 = overlapping like shingles).
            fill: share of the dome that is closed; the rest shows what is behind.
            shade: how much it darkens the sprays behind it.
            droop: how much the leaves hang down instead of pointing outwards; negative
                for needles that stand up.
            tilt: how far the right end hangs lower than the middle, as a share of ``rx``.
        """
        random = self.rng
        if shade:
            self.shadow(x + rx * 0.12, y + ry * 0.5, rx * 1.15, ry * 1.3, shade)
        if fill:
            here, dy, dx = self._window(x, y, rx, ry + abs(tilt) * rx)
            dy = dy * (1 + abs(tilt) * rx / ry) - tilt * dx * rx / ry
            wobble = 0.2 * np.sin(dx * 7 + y) * np.cos(dy * 6 + x)
            inner = dx * dx + (dy - 0.12) ** 2 < fill ** 2 + wobble     # never at the lit rim
            depth = low * 0.6 + 0.4 * (high - low) * np.clip(0.1 - dy, 0, 1)
            self.value[here][inner] = depth[inner]
            self.hue[here][inner] = 0
            self.cover[here][inner] = True
        gap = length * 0.62 / density ** 0.5
        rows, columns = int(ry / gap) + 1, int(rx / gap) + 1
        row, column = np.mgrid[-rows:rows + 1, -columns:columns + 1]
        nx = ((column + 0.5 * (row % 2)) * gap + random.normal(0, gap * 0.3, row.shape)) / rx
        ny = (row * gap + random.normal(0, gap * 0.3, row.shape)) / ry
        kept = nx * nx + ny * ny < random.uniform(0.72, 1.0, row.shape)
        nx, ny = nx[kept], ny[kept]
        falling = 1 if droop > -0.35 else -1                # tips lie over the next leaf's stalk
        order = np.argsort(-ny * falling + random.uniform(0, 0.25, len(ny)))
        nx, ny = nx[order], ny[order]
        n = len(nx)
        angle = np.arctan2(ny * ry + (0.35 + droop) * ry, nx * rx) + random.normal(0, 0.38, n)
        facing = np.clip(0.52 - 0.34 * nx - 0.5 * ny
                         + 0.22 * np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1)), 0, 1)
        self.put(kind, length, x + nx * rx * 0.86, y + (ny * ry + tilt * nx * rx) * 0.86, angle,
                 low + (high - low) * facing + random.normal(0, 0.055, n),
                 hue + random.normal(0, 0.14, n))

    def onto(self, pic: Picture, colors: Ramp, second: Ramp | None = None,
             shade: float = 0.0) -> None:
        """Paint the layer on a picture; ``hue`` leads from ``colors`` to the ``second`` ramp.

        ``shade`` lets it darken what is behind it on the picture.
        """
        if shade:
            fallen = np.zeros(self.shape, bool)
            for down, right in ((3, 1), (6, 3), (9, 4)):
                fallen[:] = False
                fallen[down:, right:] = self.cover[:-down, :-right]
                pic.shade(fallen & pic.mask, shade / 2)
        color = tones(self.value, colors)
        if second is not None:
            color = mix(color, tones(self.value, second), np.clip(self.hue, 0, 1))
        pic.paint(self.cover, color)
