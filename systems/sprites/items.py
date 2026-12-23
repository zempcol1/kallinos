"""Item sprites for world pickups and menus: 32×32 on the single pixel grid (see ``paint``)."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pygame

from systems.sprites.paint import (
    Array, Picture, dome, fractal, grid, light, limb, polygon, speckle, tones,
)
from systems.sprites.palette import BRONZE, LINEN, Ramp, smooth
from systems.sprites.pixel_art import cached

SIZE = 32

_BARK = Ramp((58, 42, 38), (94, 70, 54), (136, 106, 76), (174, 142, 104), (208, 182, 140))
_LEAF = Ramp((48, 66, 46), (76, 98, 62), (112, 134, 84), (152, 170, 118), (196, 206, 164))
_OLIVE = Ramp((44, 28, 50), (70, 44, 70), (98, 66, 92), (134, 100, 124), (180, 152, 170))
_FIG = Ramp((50, 28, 56), (78, 42, 76), (112, 62, 98), (150, 94, 128), (194, 146, 170))
_FLESH = Ramp((138, 48, 62), (180, 70, 78), (212, 102, 98), (232, 148, 126), (246, 204, 168))
_LEATHER = Ramp((70, 42, 36), (106, 66, 48), (146, 96, 64), (184, 132, 90), (218, 176, 128))
_CORD = Ramp((66, 42, 36), (96, 64, 48), (130, 92, 66), (162, 122, 90), (196, 158, 122))
_PUPIL = (36, 24, 24)


def _body(pic: Picture, height: Array, colors: Ramp, *seed: object, texture: float = 0.05,
          bright: float = -0.12) -> None:
    """Paint a height field as a solid thing of one material."""
    value = light(height) + bright
    pic.paint(height > 0, tones(value, colors, speckle(pic.shape, *seed), texture, steps=10))


def _leaf(pic: Picture, x: float, y: float, angle: float, length: float) -> None:
    """A slender olive leaf: green on top, silver where its underside shows."""
    dx, dy = np.cos(angle), np.sin(angle)
    py, px = grid(pic.shape)
    along = ((px - x) * dx + (py - y) * dy) / length
    across = (py - y) * dx - (px - x) * dy
    width = 1.75 * np.sqrt(np.clip(4 * along * (1 - along), 0, 1))
    here = (along > 0) & (along < 1) & (np.abs(across) < width)
    upper = across * np.sign(dx or 1) < 0
    pic.paint(here, tones(np.where(upper, 0.72, 0.4), _LEAF, speckle(pic.shape, "leaf", x), 0.06))


def _olive_branch(pic: Picture) -> None:
    """A gnarled branch, the grip at the lower left, a few leaves still on it."""
    for x, y, angle, length in ((20, 11, -2.6, 8), (17, 15, -3.0, 8), (22, 9, -1.9, 8)):
        _leaf(pic, x, y, angle, length)
    wood = limb(pic.shape, [(5, 28, 2.7), (10, 22.5, 2.9), (13, 18.5, 2.1), (18, 14, 2.3),
                            (22, 9, 1.6), (26, 5, 1.0)])
    wood = np.maximum(wood, limb(pic.shape, [(13, 18.5, 1.8), (20, 18, 1.1), (24, 16.5, 0.8)]))
    knot = dome(pic.shape, 9.5, 23, 3.4, 3.2, 2.6)
    _body(pic, np.maximum(wood, knot) * (1 + 0.5 * fractal(pic.shape, 3, "bark")), _BARK, "bark")
    for x, y, angle, length in ((25, 6, -0.5, 6), (24, 7, 0.5, 7), (21, 11, 0.35, 8),
                                (23, 17, 0.6, 7), (23, 16, -0.4, 7), (26, 5, -1.3, 5),
                                (15, 17, -2.2, 7)):
        _leaf(pic, x, y, angle, length)
    for x, y in ((20, 20.5), (17.5, 21.5)):
        _body(pic, dome(pic.shape, x, y, 1.9, 2.3, 2.6), _OLIVE, "olive")
        pic.paint(_dot(pic, x - 1, y - 1), _OLIVE.glow)


def _figs(pic: Picture) -> None:
    """A ripe fig, and one torn open to its seeds."""
    outline = smooth([(11, 5), (14, 9), (19, 15), (18.5, 22), (12.5, 25.5), (5.5, 22.5),
                      (4, 16), (8.5, 9.5)])
    whole = polygon(pic.shape, outline)
    height = np.where(whole, np.maximum(dome(pic.shape, 11.5, 17, 8.5, 9.5, 8),
                                        dome(pic.shape, 11.5, 11, 4, 7, 4)) + 0.2, 0)
    _body(pic, height, _FIG, "fig", bright=-0.16)
    y, x = grid(pic.shape)
    for bend in (-0.62, -0.2, 0.25, 0.66):                  # ribs along the skin
        rib = np.abs(x - 11.3 - bend * 7.6 * np.sin(np.clip((y - 6) / 19, 0, 1) * np.pi)) < 0.5
        pic.shade(whole & rib & (y > 8), 0.3)
    stalk = limb(pic.shape, [(11, 7, 1.4), (11.6, 4, 1.0), (13, 2.6, 0.9)])
    _body(pic, stalk, _LEAF, "stalk")
    cut = dome(pic.shape, 22, 22, 7.6, 7.2, 4)
    _body(pic, cut, _FIG, "skin", bright=-0.14)
    away = np.hypot((x - 21.6) / 6.6, (y - 21.6) / 6.2)
    pic.paint(away < 1, LINEN.light)
    pic.paint((away < 1) & (away > 0.86), LINEN.mid)
    flesh = fractal(pic.shape, 3, "flesh")
    pic.paint(away < 0.74, tones(0.3 + 0.7 * flesh - 0.25 * (away < 0.35), _FLESH))
    seeds = (away < 0.66) & (away > 0.2) & ((x.astype(int) * 5 + y.astype(int) * 3) % 7 == 0)
    pic.paint(seeds, _FLESH.glow)


def _leather_cuirass(pic: Picture) -> None:
    """A boiled-leather breastplate with bronze studs and a skirt of leather strips."""
    y, x = grid(pic.shape)
    for index, left in enumerate(np.linspace(6.5, 22.3, 6)):            # the strips
        strip = polygon(pic.shape, [(left, 21), (left + 3.4, 21), (left + 3.2, 28 + index % 2),
                                    (left + 0.2, 28 + index % 2)])
        value = 0.66 - 0.05 * index - 0.36 * (x > left + 2.2) + 0.1 * (x < left + 1)
        pic.paint(strip, tones(value, _LEATHER, speckle(pic.shape, "strip"), 0.06))
    plate = polygon(pic.shape, smooth([(8, 3), (12, 3), (13, 7), (16, 8.4), (19, 7), (20, 3),
                                       (24, 3), (27, 9), (25, 14), (25.4, 22), (6.6, 22),
                                       (7, 14), (5, 9)]))
    chest = np.maximum(dome(pic.shape, 11.5, 12, 7, 7, 5), dome(pic.shape, 20.5, 12, 7, 7, 5))
    barrel = 7 * np.sqrt(np.clip(1 - ((x - 16) / 11.5) ** 2, 0, 1))
    ribs = 0.5 * np.sin((y - 15) * 1.6) * (y > 15) * (np.abs(x - 16) < 6)
    height = np.where(plate, 1 + barrel + 0.6 * chest + ribs, 0)
    _body(pic, height, _LEATHER, "leather", texture=0.07, bright=-0.1)
    pic.shade(plate & (np.abs(x - 16) < 0.6) & (y > 9), 0.28)
    belt = plate & (y > 19.5) & (y < 22)
    pic.paint(belt, tones(0.6 - (x - 8) * 0.018, BRONZE))
    for sx, sy in ((9.5, 5), (22.5, 5), (8.5, 9), (23.5, 9), (16, 20.5)):
        pic.paint(_dot(pic, sx, sy, 2), BRONZE.dark)
        pic.paint(_dot(pic, sx, sy), BRONZE.glow)


def _owl_charm(pic: Picture) -> None:
    """Athena's owl in bronze on a cord, wide-eyed like the ones on Athenian coins."""
    y, x = grid(pic.shape)
    ring = np.abs(np.hypot((x - 16) / 1.1, y - 5) - 3.2)
    pic.paint(ring < 0.8, tones(np.clip(0.8 - y * 0.05, 0, 1), _CORD))
    body = polygon(pic.shape, smooth([(16, 8.4), (22, 9), (25.6, 7), (25.4, 15), (23, 23.5),
                                      (16, 28), (9, 23.5), (6.6, 15), (6.4, 7), (10, 9)]))
    height = np.where(body, 1 + dome(pic.shape, 16, 17, 10.5, 12, 7)
                      + 0.7 * dome(pic.shape, 16, 22, 6, 7, 3), 0)
    _body(pic, height, BRONZE, "owl", bright=-0.15)
    feathers = body & (y > 18) & (np.abs(x - 16) < 6) \
        & ((x.astype(int) + 2 * (y.astype(int) // 2 % 2)) % 4 == 0) & (y.astype(int) % 2 == 0)
    pic.shade(feathers, 0.42)
    for wing in (-1, 1):
        edge = np.abs((x - 16) * wing - 7.2 + 0.06 * (y - 20) ** 2 * 0.3) < 0.6
        pic.shade(body & edge & (y > 15), 0.34)
        eye = np.hypot(x - 16 - wing * 4.5, y - 12.5)
        pic.paint(eye < 3.9, BRONZE.dark)
        pic.paint(eye < 3.0, LINEN.light)
        pic.paint(eye < 1.5, _PUPIL)
        pic.paint(_dot(pic, 15 + wing * 4.5, 11), LINEN.glow)
    beak = polygon(pic.shape, [(14.4, 14.5), (17.6, 14.5), (16, 19)])
    pic.paint(beak, tones(np.where(x < 16, 0.8, 0.42), BRONZE))


def _dot(pic: Picture, x: float, y: float, size: int = 1) -> Array:
    """A tiny square of pixels."""
    py, px = grid(pic.shape)
    return (px >= int(x)) & (px < int(x) + size) & (py >= int(y)) & (py < int(y) + size)


# Item id -> painter of its sprite
ITEM_GENERATORS: dict[str, Callable[[Picture], None]] = {
    "olive_branch": _olive_branch,
    "figs": _figs,
    "leather_cuirass": _leather_cuirass,
    "owl_charm": _owl_charm,
}


@cached
def item(item_id: str) -> pygame.Surface | None:
    """The sprite of an item id, or None if the item has no art yet."""
    painter = ITEM_GENERATORS.get(item_id)
    if painter is None:
        return None
    pic = Picture(SIZE, SIZE)
    painter(pic)
    pic.outline(0.6, 0.25)
    return pic.surface()
