"""Drawing with planes: crisp shapes in flat tones, the way pixel art is drawn by hand.

Faces and hair look alive when a few clear planes meet at hard edges, and like wax when a
light is computed for every pixel. So a :class:`Board` knows no light: every shape is given
its tone by the artist. Shapes are smooth outlines through a few points, lines are one pixel
wide without corners, and small precise things (an eye, a brooch) are text grids.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import NamedTuple

import numpy as np
import pygame

from systems.sprites.palette import smooth
from systems.sprites.pixel_art import TRANSPARENT, Color, Palette

Point = tuple[float, float]
Mask = np.ndarray
Shape = Mask | Sequence[Point]
Placing = Callable[[float, float], Point]
CURVE_STEPS = 8
_TO_LIGHT = (-0.66, -0.75)          # across a lock of hair, towards the sun


class LockTones(NamedTuple):
    """What a lock of hair is painted in; ``shine`` and ``tip`` are optional."""

    gap: Color          # the shadow it throws on the hair below
    dark: Color
    mid: Color
    light: Color
    shine: Color | None = None
    tip: Color | None = None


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


def tilt(degrees: float, pivot: Point) -> Placing:
    """Turning around ``pivot``, clockwise, for a board's ``place``."""
    cos, sin = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))

    def turn(x: float, y: float) -> Point:
        dx, dy = x - pivot[0], y - pivot[1]
        return pivot[0] + dx * cos - dy * sin, pivot[1] + dx * sin + dy * cos
    return turn


def chain(*steps: Placing) -> Placing:
    """Several placings, one after the other."""
    def place(x: float, y: float) -> Point:
        for step in steps:
            x, y = step(x, y)
        return x, y
    return place


def shifted(mask: Mask, dx: int, dy: int) -> Mask:
    """A mask moved by whole pixels; what leaves the picture is gone."""
    result = np.zeros_like(mask)
    height, width = mask.shape
    result[max(0, dy):height + min(0, dy), max(0, dx):width + min(0, dx)] = \
        mask[max(0, -dy):height + min(0, -dy), max(0, -dx):width + min(0, -dx)]
    return result


class Board:
    """A picture made of flat planes. ``place`` moves every point (a tilted head)."""

    def __init__(self, width: int, height: int, place: Placing | None = None) -> None:
        self.width, self.height = width, height
        self.color = np.zeros((height, width, 3), np.uint8)
        self.drawn = np.zeros((height, width), bool)
        self.place = place

    def placed(self, place: Placing) -> Board:
        """The same picture with other coordinates, e.g. those of a tilted head."""
        board = Board(self.width, self.height, place)
        board.color, board.drawn = self.color, self.drawn
        return board

    def _placed(self, points: Sequence[Point]) -> Sequence[Point]:
        return [self.place(x, y) for x, y in points] if self.place else points

    # ── Shapes ───────────────────────────────────────────────────────────────

    def area(self, points: Sequence[Point], sharp: bool = False) -> Mask:
        """The pixels inside an outline: smooth, or ``sharp`` with straight edges.

        In a smooth outline, a point given twice makes a corner.
        """
        points = self._placed(points)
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

    def mask(self, shape: Shape) -> Mask:
        """A shape as a mask, whatever it was given as."""
        return shape if isinstance(shape, np.ndarray) else self.area(shape)

    def fill(self, shape: Shape, color: Color, within: Mask | None = None) -> Mask:
        """Lay one flat tone over a shape (only ``within`` another one); returns its mask."""
        mask = self.mask(shape)
        if within is not None:
            mask = mask & within
        self.color[mask] = color[:3]
        self.drawn |= mask
        return mask

    def line(self, points: Sequence[Point], color: Color, within: Mask | None = None) -> None:
        """A one-pixel line through points, without doubled corners."""
        for x, y in self._line_pixels(points):
            if 0 <= x < self.width and 0 <= y < self.height and \
                    (within is None or within[y, x]):
                self.color[y, x] = color[:3]
                self.drawn[y, x] = True

    def _line_pixels(self, points: Sequence[Point]) -> list[tuple[int, int]]:
        track = self._placed(points)
        track = curve(track, 16) if len(track) > 2 else [
            (track[0][0] + (track[1][0] - track[0][0]) * i / 48,
             track[0][1] + (track[1][1] - track[0][1]) * i / 48) for i in range(49)]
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

    @staticmethod
    def strand(spine: Sequence[Point], widths: Sequence[float], aside: float = 0.0,
               share: float = 1.0, part: tuple[float, float] = (0.0, 1.0)) -> list[Point]:
        """The outline of a lock of hair or a ribbon: a spine with a width at each point.

        ``aside`` moves it by that many widths towards the light, ``share`` makes it that
        much thinner and ``part`` cuts a piece from it, tapered at both ends: the light on
        a lock is a strand of the same spine.
        """
        line = curve(spine)
        count, spans = len(line) - 1, len(widths) - 1
        start, end = part
        left, right = [], []
        for i in range(round(start * count), round(end * count) + 1):
            (ax, ay), (bx, by) = line[max(0, i - 1)], line[min(count, i + 1)]
            length = math.hypot(bx - ax, by - ay) or 1
            nx, ny = (ay - by) / length, (bx - ax) / length
            if nx * _TO_LIGHT[0] + ny * _TO_LIGHT[1] < 0:
                nx, ny = -nx, -ny
            at = i / count * spans
            low = min(int(at), spans - 1)
            width = widths[low] + (widths[low + 1] - widths[low]) * (at - low)
            x, y = line[i][0] + nx * width * aside, line[i][1] + ny * width * aside
            half = width * share / 2
            if share < 1:
                along = (i / count - start) / (end - start)
                half *= min(1.0, 5.2 * along * (1 - along))
            left.append((x + nx * half, y + ny * half))
            right.append((x - nx * half, y - ny * half))
        return left + right[::-1]

    def lock(self, spine: Sequence[Point], widths: Sequence[float], tones: LockTones,
             parted: bool = True) -> Mask:
        """One big lock of hair: root first, its light side, its dark rim and the gap below.

        ``parted`` draws a line along it, where the lock splits.
        """
        lock = self.area(self.strand(spine, widths), sharp=True)
        self.fill((shifted(lock, 1, 1) | shifted(lock, 0, 1)) & self.drawn & ~lock, tones.gap)
        self.fill(lock, tones.mid)
        inner = lock & shifted(lock, -1, -1)
        self.fill(lock & ~inner, tones.dark)

        def lay(color: Color | None, aside: float, share: float, start: float,
                end: float) -> None:
            if color:
                strip = self.strand(spine, widths, aside, share, (start, end))
                self.fill(self.area(strip, sharp=True), color, inner)
        lay(tones.light, 0.2, 0.5, 0.05, 0.9)
        if parted:
            line = self.strand(spine, widths, -0.16, 0.0, (0.15, 0.75))
            self.line(line[:len(line) // 2], tones.dark, inner)
        lay(tones.shine, 0.27, 0.24, 0.15, 0.62)
        lay(tones.tip, 0.12, 0.62, 0.55, 1.0)
        return lock

    # ── Grids ────────────────────────────────────────────────────────────────

    def grid(self, rows: Sequence[str], palette: Palette, at: Point) -> None:
        """Place a small text grid with its top left at a point; '.' leaves what is there.

        The grid itself is never turned: its pixels are where they were drawn.
        """
        x, y = (round(v) for v in self._placed([at])[0])
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch != TRANSPARENT and 0 <= x + dx < self.width and 0 <= y + dy < self.height:
                    self.color[y + dy, x + dx] = palette[ch][:3]
                    self.drawn[y + dy, x + dx] = True

    # ── Result ───────────────────────────────────────────────────────────────

    def rim(self, amount: float, tint: Color, side: Point = (1, 1)) -> None:
        """Tint the outermost pixels towards ``side``, so the picture ends firmly there."""
        solid = np.pad(self.drawn, 1)
        inside = solid[1:-1, 1:-1]
        open_x = ~(solid[1:-1, 2:] if side[0] > 0 else solid[1:-1, :-2]) if side[0] else False
        open_y = ~(solid[2:, 1:-1] if side[1] > 0 else solid[:-2, 1:-1]) if side[1] else False
        edge = inside & (open_x | open_y)
        edge[-1] = False                        # a bust is cut off below, it doesn't end there
        self.color[edge] = (self.color[edge] * (1 - amount)
                            + np.array(tint[:3]) * amount).astype(np.uint8)

    def surface(self) -> pygame.Surface:
        """The finished picture."""
        pixels = np.dstack((self.color, self.drawn.astype(np.uint8) * 255))
        surf = pygame.image.frombytes(pixels.tobytes(), (self.width, self.height), "RGBA")
        return surf.convert_alpha() if pygame.display.get_surface() else surf
