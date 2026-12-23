"""The hand of the red-figure painter: flowing lines and flat areas on black glaze.

Shapes are drawn ``FINE`` times larger and reduced to the canvas' pixel grid. An edge gets at
most one step between its two colors, as if the slip had run a little thin there; lines
of one pixel stay unbroken chains of whole pixels.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np
import pygame

from systems.sprites.pixel_art import Color

FINE = 8

GROUND = (28, 19, 17)           # the glaze around the figures
SHEEN = (42, 29, 25)            # where it catches the light
INK = (24, 15, 13)              # relief lines and dark hair
STRAND = (112, 64, 40)          # single hairs drawn over the glaze
CLAY = (212, 118, 66)
CLAY_PALE = (232, 158, 104)     # cloth
HONEY = (158, 80, 42)           # thinned glaze: muscles, light hair
RED = (148, 38, 40)             # added colors, painted on after firing the figures
RED_LIGHT = (188, 66, 56)
CREAM = (240, 214, 174)
GOLD = (236, 184, 88)

Array = np.ndarray
Point = tuple[float, float]
Points = Sequence[Point]
Width = float | Sequence[float]         # one width, or widths spread along the line

_FULL, _HALF = 0.64, 0.4               # how much of a pixel must be covered


def curve(points: Points, steps: int = 10) -> list[Point]:
    """A flowing line through the points. A point given twice in a row is a corner."""
    runs: list[list[Point]] = [[points[0]]]
    for point in points[1:]:
        if point == runs[-1][-1]:
            runs.append([point])
        else:
            runs[-1].append(point)
    flow: list[Point] = []
    for run in runs:
        for i in range(len(run) - 1):
            flow += _span(run[max(i - 1, 0)], run[i], run[i + 1], run[min(i + 2, len(run) - 1)],
                          steps)
        flow.append(run[-1])
    return flow


def _span(a: Point, b: Point, c: Point, d: Point, steps: int) -> list[Point]:
    """From b to c, heading in from a and out to d (centripetal Catmull-Rom: no loops)."""
    reach = math.dist(b, c)
    before, after = math.dist(a, b) or reach, math.dist(c, d) or reach
    r, r0, r1 = math.sqrt(reach), math.sqrt(before), math.sqrt(after)

    def handle(far: Point, near: Point, other: Point, q: float, rq: float) -> Point:
        if far == near:
            return near
        weight = 3 * rq * (rq + r)
        return tuple((q * other[i] - reach * far[i] + (2 * q + 3 * rq * r + reach) * near[i])
                     / weight for i in (0, 1))

    b1, c1 = handle(a, b, c, before, r0), handle(d, c, b, after, r1)
    line = []
    for k in range(steps):
        t = k / steps
        u = 1 - t
        line.append(tuple(u ** 3 * b[i] + 3 * u * u * t * b1[i] + 3 * u * t * t * c1[i]
                          + t ** 3 * c[i] for i in (0, 1)))
    return line


def beside(line: Points, *offsets: float) -> list[Point]:
    """The same way, a bit to its right (left, if negative): by one offset, or one per point."""
    shifted = []
    for i, (x, y) in enumerate(line):
        (ax, ay), (bx, by) = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        length = math.dist((ax, ay), (bx, by)) or 1
        offset = offsets[i % len(offsets)]
        shifted.append((x - (by - ay) / length * offset, y + (bx - ax) / length * offset))
    return shifted


def wavy(points: Points, height: float, waves: float, phase: float = 0.0) -> list[Point]:
    """A curve that swings ``height`` to both sides of its way, ``waves`` times."""
    way = curve(points)
    return beside(way, *(height * math.sin(phase + i / (len(way) - 1) * waves * math.tau)
                         for i in range(len(way))))


def rim(mask: Array) -> Array:
    """The pixels just outside a mask, a line one pixel wide."""
    pad = np.pad(mask, 1)
    near = np.zeros_like(pad)
    for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
        near |= np.roll(pad, step, axis)
    return (near & ~pad)[1:-1, 1:-1]


def solid(mask: Array) -> Array:
    """The mask with the holes inside it filled."""
    free = np.pad(~mask, 1, constant_values=True)
    outside = np.zeros_like(free)
    outside[0] = True
    reached = 0
    while reached != (reached := outside.sum()):        # spread from the edge until nothing moves
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            for _ in range(4):
                outside |= np.roll(outside, step, axis) & free
    return ~outside[1:-1, 1:-1]


class Vase:
    """A square of black glaze to paint on. ``place`` moves everything drawn after it is set."""

    def __init__(self, size: int, ground: Color) -> None:
        self.size = size
        self.rgb = np.empty((size, size, 3))
        self.rgb[:] = ground
        self.place: Callable[[Point], Point] = lambda point: point
        self._sheet = pygame.Surface((size * FINE, size * FINE), depth=8)

    # ── Shapes, as the covered share of every pixel ──────────────────────────

    def area(self, points: Points) -> Array:
        """A filled outline."""
        return self._reduce(pygame.draw.polygon(self._sheet, 1, [self._fine(p) for p in points]))

    def stroke(self, points: Points, width: Width) -> Array:
        """A line whose width may swell and taper along the way."""
        spots = [self._fine(p) for p in points]
        count = len(spots)
        widths = np.interp(np.linspace(0, 1, count), np.linspace(0, 1, np.size(width)),
                           np.atleast_1d(width)) * FINE / 2
        touched = pygame.Rect(spots[0], (1, 1))
        for (a, ra), (b, rb) in zip(zip(spots, widths), zip(spots[1:], widths[1:])):
            hop = max(2.0, 2 * math.sqrt(min(ra, rb)))      # close enough to look like one line
            hops = max(1, round(math.dist(a, b) / hop))
            for i in range(hops + 1):
                t = i / hops
                touched.union_ip(pygame.draw.circle(
                    self._sheet, 1, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t),
                    ra + (rb - ra) * t))
        return self._reduce(touched)

    def _fine(self, point: Point) -> Point:
        x, y = self.place(point)
        return x * FINE, y * FINE

    def _reduce(self, touched: pygame.Rect) -> Array:
        """Read what was drawn inside ``touched`` as covered shares, and wipe the sheet."""
        cover = np.zeros((self.size, self.size))
        x0, y0 = (max(0, v // FINE) for v in touched.topleft)
        x1, y1 = (min(self.size, v // FINE + 1) for v in touched.bottomright)
        if x1 > x0 and y1 > y0:
            fine = pygame.surfarray.pixels2d(self._sheet)[x0 * FINE:x1 * FINE, y0 * FINE:y1 * FINE]
            blocks = fine.reshape(x1 - x0, FINE, y1 - y0, FINE)
            cover[x0:x1, y0:y1] = blocks.sum((1, 3)) / FINE ** 2
            fine[:] = 0
        return cover

    # ── Painting ─────────────────────────────────────────────────────────────

    def paint(self, cover: Array, color: Color, within: Array | None = None) -> None:
        """Lay a color over the covered pixels; ``within`` keeps it inside a mask."""
        share = np.where(cover >= _FULL, 1.0, np.where(cover >= _HALF, 0.5, 0.0))
        if within is not None:
            share = share * within
        self.rgb += (np.array(color[:3], float) - self.rgb) * share[..., None]

    def fill(self, points: Points, color: Color, within: Array | None = None) -> None:
        self.paint(self.area(points), color, within)

    def line(self, points: Points, width: Width, color: Color,
             within: Array | None = None) -> None:
        self.paint(self.stroke(points, width), color, within)

    def dot(self, center: Point, width: float, color: Color) -> None:
        self.line([center, center], width, color)

    def speck(self, point: Point, color: Color) -> None:
        """A single pixel."""
        x, y = (math.floor(v) for v in self.place(point))
        if 0 <= x < self.size and 0 <= y < self.size:
            self.rgb[x, y] = color[:3]

    def hair_line(self, points: Points, color: Color, within: Array | None = None) -> None:
        """A line of single pixels without gaps, steps or doubled corners."""
        chain: list[tuple[int, int]] = []
        for a, b in zip(points, points[1:]):
            (ax, ay), (bx, by) = self.place(a), self.place(b)
            hops = max(1, math.ceil(math.dist((ax, ay), (bx, by)) * FINE))
            for i in range(hops + 1):
                t = i / hops
                spot = math.floor(ax + (bx - ax) * t), math.floor(ay + (by - ay) * t)
                if chain and spot == chain[-1]:
                    continue
                if len(chain) > 1 and max(abs(spot[0] - chain[-2][0]),
                                          abs(spot[1] - chain[-2][1])) == 1:
                    chain.pop()
                chain.append(spot)
        for x, y in chain:
            if 0 <= x < self.size and 0 <= y < self.size and (within is None or within[x, y]):
                self.rgb[x, y] = color[:3]

    def grid(self, rows: Sequence[str], colors: dict[str, Color], left: int, top: int) -> None:
        """Small hand-set details, one character per pixel."""
        for y, row in enumerate(rows):
            for x, mark in enumerate(row):
                if mark in colors:
                    self.rgb[left + x, top + y] = colors[mark][:3]

    def surface(self) -> pygame.Surface:
        surf = pygame.Surface((self.size, self.size))
        pygame.surfarray.blit_array(surf, self.rgb.round().astype(np.uint8))
        return surf
