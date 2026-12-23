"""Trees on the single pixel grid: oriental plane, olive, cypress, Aleppo pine, fig.

A tree is one sprite, trunk and crown together, depth-sorted with the characters so the
player can walk behind it. Every generator takes ``(w, h, variant)``: the size in tiles,
which the design is stretched to, and a variant that changes the shape. Crowns are built
from separate sprays of leaves (see :mod:`~systems.sprites.foliage`), back to front with
the limbs in between, so the wood shows through the gaps.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pygame

import settings as s
from systems.sprites.foliage import Leaves
from systems.sprites.paint import (
    Array, Picture, Shape, fractal, light, limb, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE
Rect = tuple[int, int, int, int]
Path = Sequence[tuple[float, float, float]]     # (x, y, radius) along a limb

# ── Palette ──────────────────────────────────────────────────────────────────
PLANE_LEAF = Ramp((30, 40, 44), (52, 72, 48), (88, 112, 54), (136, 152, 72), (190, 194, 104))
PLANE_SUN = Ramp((38, 40, 40), (70, 74, 42), (120, 122, 52), (176, 164, 74), (222, 208, 122))
PLANE_BARK = Ramp((48, 40, 48), (80, 68, 64), (122, 106, 88), (160, 144, 114), (196, 182, 146))
PLANE_CREAM = Ramp((78, 66, 68), (122, 108, 94), (170, 156, 126), (206, 194, 158), (234, 224, 190))
PLANE_OLIVE = Ramp((48, 46, 48), (78, 76, 60), (114, 112, 78), (150, 148, 104), (186, 182, 136))


def _limbs(shape: Shape, paths: Sequence[Path]) -> Array:
    """Several branches grown together, as one height field."""
    field = np.zeros(shape)
    for path in paths:
        for a, b in zip(path, path[1:]):
            reach = max(a[2], b[2]) + 1
            top, bottom = (max(0, int(min(a[1], b[1]) - reach)),
                           min(shape[0], int(max(a[1], b[1]) + reach) + 1))
            left, right = (max(0, int(min(a[0], b[0]) - reach)),
                           min(shape[1], int(max(a[0], b[0]) + reach) + 1))
            if top >= bottom or left >= right:
                continue
            here = np.s_[top:bottom, left:right]
            part = limb((bottom - top, right - left),
                        [(x - left, y - top, r) for x, y, r in (a, b)])
            field[here] = np.maximum(field[here], part)
    return field


# ── Oriental plane (platanos) ────────────────────────────────────────────────

# Drawn for 224 x 256 px. Limbs: (x, y, radius) from the trunk outwards
_PLANE_SIZE = (224, 256)
_PLANE_TRUNK: tuple[Path, ...] = (
    ((106, 246, 16), (103, 226, 13), (99, 206, 12), (92, 184, 12)),      # a bundle of old stems
    ((122, 249, 18), (118, 230, 16), (110, 206, 15), (107, 180, 14)),
    ((136, 246, 13), (131, 226, 11), (124, 204, 11), (122, 182, 12)),
    ((104, 240, 12), (86, 249, 8), (66, 254, 4), (54, 257, 2)),          # roots
    ((112, 244, 10), (101, 253, 8), (94, 259, 5)),
    ((138, 240, 11), (156, 250, 7), (174, 253, 4), (186, 257, 2)),
    ((128, 246, 11), (134, 255, 8), (140, 261, 5)),
)
_PLANE_LIMBS: tuple[Path, ...] = (
    ((97, 194, 13), (80, 168, 10), (56, 152, 7), (32, 146, 4), (16, 144, 2)),
    ((74, 164, 6), (60, 130, 5), (46, 100, 3)),
    ((106, 192, 14), (108, 160, 10), (101, 128, 7), (92, 92, 5), (90, 60, 3)),
    ((107, 142, 6), (122, 114, 5), (138, 78, 3)),
    ((118, 194, 13), (138, 168, 10), (164, 152, 7), (190, 148, 4), (208, 146, 2)),
    ((148, 160, 6), (162, 130, 5), (176, 98, 3)),
)
# Sprays: (x, y, rx, ry, how far in front)
_PLANE_BACK = (
    (44, 100, 40, 30, 0), (180, 106, 42, 30, 0), (112, 92, 60, 40, 0), (82, 132, 38, 22, 0),
    (142, 132, 38, 22, 0), (112, 50, 56, 32, 0), (26, 134, 22, 16, 0), (200, 138, 22, 16, 0),
)
_PLANE_FRONT = (
    (128, 20, 30, 15, 0.0), (92, 22, 29, 16, 0.1), (160, 34, 27, 17, 0.0), (62, 40, 28, 18, 0.1),
    (112, 42, 35, 20, 0.2), (188, 60, 24, 17, 0.0), (36, 64, 27, 18, 0.1), (150, 62, 33, 19, 0.2),
    (78, 66, 32, 19, 0.25), (206, 88, 19, 15, 0.0), (18, 92, 19, 15, 0.05), (176, 90, 30, 19, 0.15),
    (48, 94, 32, 19, 0.2), (118, 82, 35, 20, 0.3), (208, 116, 17, 13, 0.0), (148, 104, 27, 15, 0.15),
    (84, 106, 28, 15, 0.2), (18, 122, 19, 14, 0.05), (182, 122, 27, 16, 0.1), (46, 126, 27, 16, 0.15),
    (112, 118, 21, 11, 0.1), (24, 148, 21, 13, 0.0), (200, 148, 23, 14, 0.0), (66, 142, 19, 11, 0.1),
    (164, 142, 19, 11, 0.05), (46, 160, 15, 9, 0.0), (178, 163, 14, 9, 0.0),
)


@cached
def plane_tree(w: int = 7, h: int = 8, variant: int = 0) -> pygame.Surface:
    """The oriental plane of a village square: a mighty flaking trunk, a vast layered crown."""
    pic = Picture(w * T, h * T)
    random = rng("plane", w, h, variant)
    kx, ky = pic.shape[1] / _PLANE_SIZE[0], pic.shape[0] / _PLANE_SIZE[1]

    def place(x: float, y: float) -> tuple[float, float]:
        return ((_PLANE_SIZE[0] - x if variant % 2 else x) * kx, y * ky)

    def grown(paths: Sequence[Path]) -> list[Path]:
        return [[(*place(x, y), r * min(kx, ky)) for x, y, r in path] for path in paths]

    def sprays(layer: Leaves, spots: Sequence[tuple[float, ...]], low: float, reach: float) -> None:
        for x, y, rx, ry, front in spots:
            px, py = place(112 + 0.94 * (x - 112) + random.normal(0, 3), y + random.normal(0, 2))
            aside, down = 2 * px / pic.shape[1] - 1, 2 * py / (0.66 * pic.shape[0]) - 1
            bright = np.clip(0.55 - 0.3 * aside - 0.3 * down + front + random.normal(0, 0.05), 0, 1)
            layer.spray("plane", px, py, rx * kx, ry * ky, 8.0, low=low + 0.14 * bright,
                        high=low + reach * bright + 0.16, hue=0.7 * bright - 0.25,
                        tilt=0.3 * aside * abs(aside), shade=0.5)

    back = Leaves(pic.shape, "plane back", variant)
    sprays(back, _PLANE_BACK, 0.03, 0.4)
    back.onto(pic, PLANE_LEAF)

    wood = _limbs(pic.shape, grown((*_PLANE_TRUNK, *_PLANE_LIMBS)))
    _plane_bark(pic, wood, variant)

    front = Leaves(pic.shape, "plane front", variant)
    sprays(front, _PLANE_FRONT, 0.07, 0.8)
    front.onto(pic, PLANE_LEAF, PLANE_SUN, shade=0.5)
    return pic.surface()


def _plane_bark(pic: Picture, wood: Array, variant: int) -> None:
    """Bark that flakes off in plates: grey-brown, under it olive, under that fresh cream."""
    shape = pic.shape
    where = wood > 0.6
    height = np.linspace(1, 0, shape[0])[:, None]                       # 1 at the top
    plates = fractal(shape, (15, 8), "plates", variant)
    deeper = fractal(shape, (12, 7), "deeper", variant)
    ridges = fractal(shape, (26, 5), "ridges", variant)
    cream, olive = plates > 0.68 - 0.24 * height, deeper > 0.56         # the old foot stays rough
    bright = light(wood + 2.4 * ridges, 0.9)
    bright = 0.5 + (bright - 0.6) * 1.15 - 0.22 * np.clip((height - 0.2) * 3.4, 0, 1)
    grain = speckle(shape, "plane bark", variant, stretch=(4, 1))
    pic.paint(where, tones(bright, PLANE_BARK, grain, 0.11))
    pic.paint(where & olive, tones(bright, PLANE_OLIVE, grain, 0.09))
    pic.paint(where & cream, tones(bright, PLANE_CREAM, grain, 0.06))
    lip = np.zeros(shape, bool)                                         # plates have an edge
    lip[1:, 1:] = cream[:-1, :-1] & ~cream[1:, 1:]
    pic.shade(where & lip, 0.35)
    pic.shade(where & (wood < 3.2), 0.2)


def plane_tree_footprint(w: int, h: int) -> list[Rect]:
    """The trunk between its roots; you can step onto the outer roots."""
    pw, ph = w * T, h * T
    half = round(pw * 0.15)
    return [(round(pw * 0.53) - half, ph - 20, 2 * half, 16)]
