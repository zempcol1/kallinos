"""Brushes for people drawn from curves: smooth shapes, light, locks of hair, thin lines.

A :class:`Canvas` paints on a surface in the tones of a :class:`~systems.sprites.palette.Ramp`.
Shapes are smooth outlines through a few points, so nothing has the hard facets of a polygon.
Points and lights are in the canvas' own units; ``zoom`` and ``origin`` map them to pixels, so
the same head fills a portrait or sits on the shoulders of a fighter.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import pygame

from systems.sprites.palette import Ramp, shape_mask, smooth
from systems.sprites.pixel_art import Color

Point = tuple[float, float]
Light = Callable[[float, float], float]


def spot(center: Point, radius: Point, amount: float) -> Light:
    """A soft patch of extra light (or shade, if negative) to add to another light."""
    def light(x: float, y: float) -> float:
        dx, dy = (x + 0.5 - center[0]) / radius[0], (y + 0.5 - center[1]) / radius[1]
        return amount * math.exp(-dx * dx - dy * dy)
    return light


def together(*lights: Light) -> Light:
    """The sum of several lights."""
    return lambda x, y: sum(light(x, y) for light in lights)


def curve(points: Sequence[Point], steps: int = 7) -> list[Point]:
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


class Canvas:
    """A surface to paint on in units of ``zoom`` pixels, counted from ``origin``."""

    SMOOTHING = 5       # sub-pixels per pixel when a curve is turned into pixels

    def __init__(self, surf: pygame.Surface, zoom: float = 1.0, origin: Point = (0, 0)) -> None:
        self.surf = surf
        self.zoom = zoom
        self.origin = origin

    def _pixels(self, points: Sequence[Point]) -> list[Point]:
        ox, oy = self.origin
        return [(x * self.zoom + ox, y * self.zoom + oy) for x, y in points]

    def shape(self, points: Sequence[Point]) -> pygame.Mask:
        """The pixels inside a smooth outline through ``points``."""
        return shape_mask(self.surf.get_size(), smooth(self._pixels(points), 6), self.SMOOTHING)

    def paint(self, mask: pygame.Mask, colors: Sequence[Color], light: Light) -> None:
        """Give each pixel of ``mask`` the tone its light (0-1) calls for."""
        last, count = len(colors) - 1, len(colors)
        ox, oy = self.origin
        for area in mask.get_bounding_rects():
            for py in range(area.top, area.bottom):
                y = (py + 0.5 - oy) / self.zoom - 0.5
                for px in range(area.left, area.right):
                    if mask.get_at((px, py)):
                        index = int(light((px + 0.5 - ox) / self.zoom - 0.5, y) * count)
                        self.surf.set_at((px, py), colors[max(0, min(last, index))])

    def stroke(self, color: Color, points: Sequence[Point]) -> None:
        """A curved line one pixel wide."""
        pygame.draw.lines(self.surf, color, False,
                          [(math.floor(x), math.floor(y))
                           for x, y in curve(self._pixels(points))])

    def lock(self, colors: Ramp, points: Sequence[Point], width: float, base: float = 0.42,
             shine: float = 0.34, band: float = 0.35, tip: float = 0.0) -> None:
        """One lock of hair, a leaf or a limb: a rounded ribbon along a curve.

        It is ``width`` wide, tapers to ``tip`` (a fraction of the width) and is rounded by
        the light from the top-left, with a highlight (``shine``) across it at ``band``, the
        fraction of its length where the light catches it.
        """
        line = curve(points)
        left, right, spine = [], [], []
        for i, (x, y) in enumerate(line):
            ax, ay = line[max(0, i - 1)]
            bx, by = line[min(len(line) - 1, i + 1)]
            length = math.hypot(bx - ax, by - ay) or 1
            nx, ny = (ay - by) / length, (bx - ax) / length
            along = i / (len(line) - 1)
            if along < 0.35:
                taper = 0.6 + 0.4 * math.sin(along / 0.35 * math.pi / 2)
            else:
                fall = max(0.0, math.cos((along - 0.35) / 0.65 * math.pi / 2))
                taper = tip + (1 - tip) * fall ** 0.8
            half = max(0.35, taper * width / 2)
            left.append((x + nx * half, y + ny * half))
            right.append((x - nx * half, y - ny * half))
            spine.append((x, y, nx, ny, half, along))

        def light(px: float, py: float) -> float:
            px, py = px + 0.5, py + 0.5
            x, y, nx, ny, half, along = min(
                spine, key=lambda p: (p[0] - px) ** 2 + (p[1] - py) ** 2)
            across = ((px - x) * nx + (py - y) * ny) / half
            glint = shine * math.exp(-((along - band) / 0.16) ** 2) * (1 - 0.7 * abs(across))
            return base - across * (nx * 0.6 + ny * 0.8) * 0.36 - 0.12 * along + glint

        mask = shape_mask(self.surf.get_size(), self._pixels(left + right[::-1]), self.SMOOTHING)
        self.paint(mask, colors, light)

    def ribbon(self, colors: Ramp, points: Sequence[Point], width: float,
               motif: str = "") -> None:
        """A band of cloth along a curve, ``width`` thick, lit from its upper edge.

        ``motif`` weaves a pattern into the middle: a string of ``x`` (bright) and ``.``
        that repeats along the band, one character per pixel.
        """
        cells = list(dict.fromkeys((math.floor(x), math.floor(y))
                                   for x, y in curve(self._pixels(points), 12)))
        rows = max(1, round(width * self.zoom))
        for row in range(rows):
            edge = {0: colors.light, rows - 1: colors.dark} if rows > 1 else {}
            color = edge.get(row, colors.mid)
            for x, y in cells:
                self.surf.set_at((x, y + row), color)
        if motif:
            for i, (x, y) in enumerate(sorted({x: (x, y) for x, y in cells}.values())):
                if motif[i % len(motif)] == "x":
                    self.surf.set_at((x, y + rows // 2), colors.glow)

    def cast_shadow(self, caster: pygame.Mask, colors: Sequence[Color],
                    offset: tuple[int, int]) -> None:
        """Darken by one tone what lies under the shifted ``caster`` in one of ``colors``."""
        darker = {tuple(color): colors[max(0, i - 1)] for i, color in enumerate(colors)}
        fallen = pygame.Mask(self.surf.get_size())
        fallen.draw(caster, offset)
        for area in fallen.get_bounding_rects():
            for y in range(area.top, area.bottom):
                for x in range(area.left, area.right):
                    if fallen.get_at((x, y)):
                        color = tuple(self.surf.get_at((x, y)))[:3]
                        if color in darker:
                            self.surf.set_at((x, y), darker[color])
