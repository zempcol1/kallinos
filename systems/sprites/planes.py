"""Drawing by hand: crisp shapes in flat tones with a thin contour, as in a picture book.

A :class:`Board` knows no light: every shape is given its tone by the artist. Shapes are
smooth outlines through a few points, lines are one pixel wide without corners, and small
precise things (an eye, a brooch) are text grids.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pygame

from systems.sprites.palette import smooth
from systems.sprites.pixel_art import TRANSPARENT, Color, Palette

Point = tuple[float, float]
Mask = np.ndarray
Shape = Mask | Sequence[Point]
CURVE_STEPS = 8
Corner = tuple[Point, float]            # a corner and how the line to the next one bulges


def curve(points: Sequence[Point], steps: int = CURVE_STEPS) -> list[Point]:
    """An open line through ``points`` without corners (Catmull-Rom spline)."""
    padded = [points[0], *points, points[-1]]
    result = []
    for i in range(len(points) - 1):
        p0, p1, p2, p3 = padded[i:i + 4]
        for j in range(steps):
            t = j / steps
            result.append(tuple(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                       + (3 * b - a - 3 * c + d) * t ** 3)
                for a, b, c, d in zip(p0, p1, p2, p3)))
    result.append(tuple(points[-1]))
    return result


def tufts(corners: Sequence[Corner]) -> list[Point]:
    """An outline that bends from corner to corner: hair with its tips, a ragged beard.

    Every corner comes with the bulge of the line that follows it, as a share of its length
    (outwards for an outline drawn clockwise, inwards if negative).
    """
    points: list[Point] = []
    for ((x, y), bulge), ((to_x, to_y), _) in zip(corners, [*corners[1:], corners[0]]):
        points += [(x, y), (x, y)]
        if bulge:
            points.append(((x + to_x) / 2 + (to_y - y) * bulge,
                           (y + to_y) / 2 - (to_x - x) * bulge))
    return points


def shifted(mask: Mask, dx: int, dy: int) -> Mask:
    """A mask moved by whole pixels; what leaves the picture is gone."""
    result = np.zeros_like(mask)
    height, width = mask.shape
    result[max(0, dy):height + min(0, dy), max(0, dx):width + min(0, dx)] = \
        mask[max(0, -dy):height + min(0, -dy), max(0, -dx):width + min(0, -dx)]
    return result


class Board:
    """A picture made of flat shapes. What touches its lower edge is cut off there."""

    def __init__(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.color = np.zeros((height, width, 3), np.uint8)
        self.drawn = np.zeros((height, width), bool)

    # ── Shapes ───────────────────────────────────────────────────────────────

    def area(self, points: Sequence[Point], sharp: bool = False) -> Mask:
        """The pixels inside an outline: smooth, or ``sharp`` with straight edges.

        In a smooth outline, a point given twice makes a corner.
        """
        ring = np.array(points if sharp else smooth(points, CURVE_STEPS), float)
        x0, y0 = ring[:, 0], ring[:, 1]
        x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
        rows = np.arange(self.height)[:, None] + 0.5
        crosses = (y0 > rows) != (y1 > rows)
        row, edge = np.nonzero(crosses)
        at = x0[edge] + (row + 0.5 - y0[edge]) * (x1 - x0)[edge] / (y1 - y0)[edge]
        first = np.clip(np.ceil(at - 0.5), 0, self.width).astype(int)
        flips = np.zeros((self.height, self.width + 1), int)
        np.add.at(flips, (row, first), 1)
        return np.cumsum(flips, axis=1)[:, :-1] % 2 == 1

    def fill(self, shape: Shape, color: Color, within: Mask | None = None) -> Mask:
        """Lay one flat tone over a shape (only ``within`` another one); returns its mask."""
        mask = shape if isinstance(shape, np.ndarray) else self.area(shape)
        if within is not None:
            mask = mask & within
        self.color[mask] = color[:3]
        self.drawn |= mask
        return mask

    def shape(self, points: Sequence[Point], color: Color, line: Color) -> Mask:
        """A shape with its contour; returns what lies inside of the line, to paint on."""
        mask = self.fill(points, color)
        padded = np.pad(mask, 1)
        padded[-1] = padded[-2]
        inside = (mask & padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2]
                  & padded[1:-1, 2:])
        self.fill(mask & ~inside, line)
        return inside

    def line(self, points: Sequence[Point], color: Color, within: Mask | None = None) -> None:
        """A one-pixel line through points, without doubled corners."""
        for x, y in self._line_pixels(points):
            if 0 <= x < self.width and 0 <= y < self.height and \
                    (within is None or within[y, x]):
                self.color[y, x] = color[:3]
                self.drawn[y, x] = True

    def _line_pixels(self, points: Sequence[Point]) -> list[tuple[int, int]]:
        track = curve(points, 32)
        pixels: list[tuple[int, int]] = []
        for x, y in track:
            pixel = (math.floor(x), math.floor(y))
            if pixels and pixel == pixels[-1]:
                continue
            if len(pixels) > 1 and abs(pixels[-2][0] - pixel[0]) == 1 \
                    and abs(pixels[-2][1] - pixel[1]) == 1:
                pixels.pop()                    # the corner of an L
            pixels.append(pixel)
        return pixels

    # ── Grids ────────────────────────────────────────────────────────────────

    def grid(self, rows: Sequence[str], palette: Palette, at: tuple[int, int]) -> None:
        """Place a small text grid with its top left at a pixel; '.' leaves what is there."""
        x, y = at
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch != TRANSPARENT and 0 <= x + dx < self.width and 0 <= y + dy < self.height:
                    self.color[y + dy, x + dx] = palette[ch][:3]
                    self.drawn[y + dy, x + dx] = True

    # ── Result ───────────────────────────────────────────────────────────────

    def surface(self) -> pygame.Surface:
        """The finished picture."""
        pixels = np.dstack((self.color, self.drawn.astype(np.uint8) * 255))
        surf = pygame.image.frombytes(pixels.tobytes(), (self.width, self.height), "RGBA")
        return surf.convert_alpha() if pygame.display.get_surface() else surf
