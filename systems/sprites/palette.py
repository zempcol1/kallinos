"""The shared look of every sprite: five-tone ramps for materials, and shapes without corners.

**Ramps, not washes.** Every material is a :class:`Ramp` of five tones. Shadows lean towards
cool violet and lights towards warm sunlight (``tone``), never plain black or white. Each
module keeps the ramps of its own materials; here are the ones that several share. How a
ramp is laid on a shape in the sun is up to ``paint.py`` (``light``, ``tones``).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

from systems.sprites.pixel_art import Color, lerp

SHADOW = (44, 32, 66)               # what shaded colors lean towards
SUNLIGHT = (255, 240, 200)          # what lit colors lean towards


class Ramp(NamedTuple):
    """Five tones of one material, dark to light."""

    deep: Color
    dark: Color
    mid: Color
    light: Color
    glow: Color


def tone(color: Color, amount: float) -> tuple[int, int, int]:
    """Lighten (amount > 0) or darken (amount < 0) with the hue shift of the game's light."""
    return lerp(color, SUNLIGHT if amount > 0 else SHADOW, abs(amount))


def ramp(mid: Color) -> Ramp:
    """A material's five tones from its middle one."""
    return Ramp(tone(mid, -0.62), tone(mid, -0.32), tuple(mid[:3]), tone(mid, 0.3),
                tone(mid, 0.62))


# ── Materials ────────────────────────────────────────────────────────────────
BRONZE = Ramp((92, 58, 44), (142, 96, 50), (196, 146, 64), (228, 186, 94), (250, 224, 148))
LINEN = Ramp((140, 124, 116), (186, 170, 146), (222, 208, 178), (240, 230, 204), (252, 246, 228))
FOLIAGE = Ramp((40, 60, 44), (62, 92, 50), (94, 130, 64), (138, 168, 86), (186, 204, 124))


# ── Shapes ─────────────────────────────────────────────────────────

def smooth(points: Sequence[tuple[float, ...]], steps: int = 8) -> list[tuple[float, ...]]:
    """A closed outline through ``points`` without corners (Catmull-Rom spline).

    Repeat a point to keep a corner there.
    """
    n = len(points)
    result = []
    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        for j in range(steps):
            t = j / steps
            result.append(tuple(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                       + (3 * b - a - 3 * c + d) * t ** 3)
                for a, b, c, d in zip(p0, p1, p2, p3)))
    return result


def smooth_line(points: Sequence[tuple[float, ...]], steps: int = 6) -> list[tuple[float, ...]]:
    """An open line through ``points`` without corners; a width in them flows along."""
    if len(points) < 3:
        return list(points)
    closed = smooth([*points, points[-1], points[0]], steps)
    return [*closed[:(len(points) - 1) * steps], points[-1]]
