"""The shared look of every sprite: one ink, one sun, and five-tone material ramps.

What makes sprites from different modules belong together is decided here:

- **Ramps, not washes.** Every material is a :class:`Ramp` of five tones. Shadows lean
  towards cool violet and lights towards warm sunlight (``tone``), never plain black or
  white, the way the leaves of the trees are colored.
- **One light**, from the top-left. ``fill_lit`` turns a light value per pixel into the
  tones of a ramp, so rounded things (a cheek, a jar, a column) shade the same way.
- **One ink** for outlines. Lines inside a sprite use the ``deep`` tone of the material
  they belong to instead, so they stay softer than the outline.
- **Clusters, not noise.** Texture is a few small shapes of the neighbouring tone, never
  single random pixels or evenly repeated stripes.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import NamedTuple

import pygame

from systems.sprites.pixel_art import Color, lerp, seeded

INK = (45, 34, 28)                  # the outline around every sprite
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


def ramp(mid: Color, contrast: float = 1.0) -> Ramp:
    """A material's five tones from its middle one; lower ``contrast`` for soft things."""
    return Ramp(tone(mid, -0.62 * contrast), tone(mid, -0.32 * contrast), tuple(mid[:3]),
                tone(mid, 0.3 * contrast), tone(mid, 0.62 * contrast))


# ── Materials ────────────────────────────────────────────────────────────────
PLASTER = Ramp((150, 132, 128), (196, 178, 158), (230, 217, 190), (246, 237, 214), (255, 250, 234))
OCHRE = Ramp((146, 104, 82), (188, 146, 104), (220, 184, 132), (238, 210, 160), (250, 232, 190))
ROSE = Ramp((148, 108, 104), (192, 148, 134), (226, 190, 170), (242, 214, 194), (253, 235, 216))
ROOF = Ramp((92, 44, 50), (134, 62, 54), (178, 90, 66), (212, 126, 86), (238, 168, 118))
CLAY = Ramp((96, 46, 46), (142, 70, 54), (188, 104, 72), (220, 142, 98), (242, 184, 136))
WOOD = Ramp((54, 36, 38), (82, 54, 44), (118, 80, 56), (154, 110, 74), (190, 146, 98))
STONE = Ramp((76, 68, 70), (112, 102, 92), (152, 141, 120), (188, 177, 148), (216, 206, 176))
MARBLE = Ramp((136, 128, 142), (186, 178, 176), (226, 219, 206), (244, 239, 226), (255, 252, 243))
BRONZE = Ramp((92, 58, 44), (142, 96, 50), (196, 146, 64), (228, 186, 94), (250, 224, 148))
BLUE_PAINT = Ramp((34, 44, 86), (46, 70, 118), (66, 104, 154), (104, 146, 186), (154, 190, 212))
RED_PAINT = Ramp((86, 34, 46), (130, 50, 48), (176, 76, 60), (208, 112, 80), (234, 156, 116))
LINEN = Ramp((140, 124, 116), (186, 170, 146), (222, 208, 178), (240, 230, 204), (252, 246, 228))
FOLIAGE = Ramp((40, 60, 44), (62, 92, 50), (94, 130, 64), (138, 168, 86), (186, 204, 124))
DARKNESS = Ramp((26, 20, 32), (38, 30, 44), (52, 42, 56), (72, 58, 70), (96, 78, 84))  # unlit rooms


# ── Shapes and light ─────────────────────────────────────────────────────────

def smooth(points: Sequence[tuple[float, float]], steps: int = 8) -> list[tuple[float, float]]:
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


def shape_mask(size: tuple[int, int], points: Sequence[tuple[float, float]],
               detail: int = 6) -> pygame.Mask:
    """The pixels at least half covered by a polygon, for clean curves at sprite size."""
    big = pygame.Surface((size[0] * detail, size[1] * detail))
    pygame.draw.polygon(big, (255, 255, 255), [(x * detail, y * detail) for x, y in points])
    small = pygame.transform.smoothscale(big, size)
    return pygame.mask.from_threshold(small, (255, 255, 255), (128, 128, 128, 255))


def fill_lit(surf: pygame.Surface, mask: pygame.Mask, colors: Sequence[Color],
             light: Callable[[int, int], float], offset: tuple[int, int] = (0, 0)) -> None:
    """Paint the set pixels of ``mask`` with the tone their light calls for.

    ``light(x, y)`` gives 0 (darkest color) to 1 (lightest) in mask coordinates.
    """
    last = len(colors) - 1
    width, height = mask.get_size()
    for y in range(height):
        for x in range(width):
            if mask.get_at((x, y)):
                index = max(0, min(last, int(light(x, y) * len(colors))))
                px, py = x + offset[0], y + offset[1]
                if 0 <= px < surf.get_width() and 0 <= py < surf.get_height():
                    surf.set_at((px, py), colors[index])


def ball_light(center: tuple[float, float], radius: tuple[float, float],
               ambient: float = 0.5, strength: float = 0.5) -> Callable[[int, int], float]:
    """Light on an ellipsoid lit from the top-left, for ``fill_lit``."""
    def light(x: int, y: int) -> float:
        nx, ny = (x + 0.5 - center[0]) / radius[0], (y + 0.5 - center[1]) / radius[1]
        nz = max(0.0, 1 - nx * nx - ny * ny) ** 0.5
        return ambient + strength * (-0.5 * nx - 0.62 * ny + 0.6 * nz - 0.25)
    return light


def skin_ramp(skin: Color) -> Ramp:
    """Five tones of skin: blood keeps the shadows red-brown rather than violet."""
    return Ramp(lerp(skin, (92, 36, 40), 0.66), lerp(skin, (138, 62, 52), 0.42), tuple(skin[:3]),
                lerp(skin, (255, 226, 178), 0.42), lerp(skin, (255, 242, 210), 0.72))


def hair_ramp(hair: Color) -> Ramp:
    """Five tones of hair: dark hair glows in its own color instead of fading to grey."""
    if sum(hair[:3]) > 480:                 # white hair: the shine is white, the shade blue-grey
        return Ramp(lerp(hair, (84, 78, 104), 0.72), lerp(hair, (120, 112, 128), 0.5),
                    lerp(hair, (168, 160, 164), 0.25), tuple(hair[:3]),
                    lerp(hair, (255, 255, 250), 0.7))
    light, glow = (tuple(min(255, int(c * gain + lift)) for c in hair[:3])
                   for gain, lift in ((1.32, 14), (1.75, 32)))
    return Ramp(lerp(hair, (26, 14, 30), 0.62), lerp(hair, (34, 18, 34), 0.34), tuple(hair[:3]),
                light, glow)


def patches(seed: object, cell: float) -> Callable[[float, float], float]:
    """Smooth random values 0–1 over a surface, in soft blotches about ``cell`` px wide.

    Compared against a threshold it gives clusters: worn plaster, sun-bleached
    roof tiles, trodden earth. The pattern repeats after 16 cells.
    """
    rng = seeded("patches", seed)
    size = 16
    grid = [[rng.random() for _ in range(size)] for _ in range(size)]

    def value(x: float, y: float) -> float:
        gx, gy = x / cell, y / cell
        ix, iy = math.floor(gx), math.floor(gy)
        fx, fy = gx - ix, gy - iy
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        row, below = grid[iy % size], grid[(iy + 1) % size]
        left, right = ix % size, (ix + 1) % size
        top = row[left] + (row[right] - row[left]) * fx
        bottom = below[left] + (below[right] - below[left]) * fx
        return top + (bottom - top) * fy
    return value


def cast_shade(surf: pygame.Surface, rect: pygame.Rect | tuple[int, int, int, int],
               strength: float = 0.3) -> None:
    """Darken an area with the violet of the shadows, e.g. under an eave.

    Transparent pixels stay transparent.
    """
    rect = pygame.Rect(rect).clip(surf.get_rect())
    veil = pygame.Surface(rect.size, pygame.SRCALPHA)
    veil.fill((*lerp((255, 255, 255), (126, 100, 128), strength), 255))
    surf.blit(veil, rect, special_flags=pygame.BLEND_RGBA_MULT)
