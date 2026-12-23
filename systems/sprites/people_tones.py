"""The tones of people: rich ramps for the map figures, four flat tones for the portraits."""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

from systems.sprites.paint import Picture, mix
from systems.sprites.pixel_art import Color, cached, lerp

CONTOUR = (56, 30, 26)            # the line around people
_WHITE_HAIR = 480                   # hair brighter than this (r + g + b) is white


class Skin(NamedTuple):
    """Skin from its darkest crease to where the sun sits on it."""

    deep: Color
    shade: Color
    half: Color
    mid: Color
    light: Color
    glow: Color


class Hair(NamedTuple):
    """Hair from the gaps between the locks to tips bleached by the sun."""

    gap: Color
    dark: Color
    mid: Color
    light: Color
    shine: Color
    tip: Color


class Cloth(NamedTuple):
    """Wool or linen from the bottom of a fold to its ridge."""

    deep: Color
    dark: Color
    mid: Color
    light: Color
    glow: Color


class Flat(NamedTuple):
    """The few tones of a drawn shape and its contour."""

    light: Color
    base: Color
    shade: Color
    line: Color


@cached
def skin_tones(skin: Color) -> Skin:
    """Six tones of a skin: its shadows are red and brown, its lights honey."""
    return Skin(deep=lerp(skin, (64, 0, 18), 0.64), shade=lerp(skin, (120, 10, 14), 0.48),
                half=lerp(skin, (150, 34, 16), 0.27), mid=lerp(skin, (228, 144, 100), 0.4),
                light=lerp(skin, (255, 212, 154), 0.6), glow=lerp(skin, (255, 232, 180), 0.92))


@cached
def hair_tones(hair: Color) -> Hair:
    """Six tones of hair. White hair is shaded in violet greys, dark hair shines warm."""
    if sum(hair[:3]) > _WHITE_HAIR:
        return Hair(gap=(92, 80, 98), dark=(132, 120, 132), mid=(176, 166, 168),
                    light=(212, 204, 196), shine=(236, 230, 216), tip=(250, 246, 232))
    sun = (255, 186, 108)
    strength = min(1.0, 0.2 + sum(hair[:3]) / 230)       # black hair keeps its shine low
    return Hair(gap=lerp(hair, (28, 14, 30), 0.78), dark=lerp(hair, (30, 14, 34), 0.36),
                mid=lerp(hair, sun, 0.07 * strength), light=lerp(hair, sun, 0.28 * strength),
                shine=lerp(hair, sun, 0.53 * strength), tip=lerp(hair, sun, 0.76 * strength))


@cached
def cloth_tones(cloth: Color) -> Cloth:
    """Five tones of a natural dye."""
    return Cloth(deep=lerp(cloth, (40, 24, 50), 0.58), dark=lerp(cloth, (70, 48, 66), 0.36),
                 mid=lerp(cloth, (120, 96, 90), 0.1), light=lerp(cloth, (250, 232, 196), 0.24),
                 glow=lerp(cloth, (255, 246, 220), 0.55))


def contour(pic: Picture) -> None:
    """A dark brown line that lifts the figure off the ground, thin where the light comes from.

    On the right and below it runs around the figure; to the left and above the figure's own
    rim is darkened instead, and at the top left the line is almost open.
    """
    solid = np.pad(pic.mask, 1)
    inside = solid[1:-1, 1:-1]
    above, before = solid[:-2, 1:-1], solid[1:-1, :-2]
    for rim, amount in ((inside & ~before, 0.5), (inside & before & ~above, 0.3),
                        (inside & ~before & ~above, 0.0)):
        pic.shade(rim, amount, CONTOUR)
    beside = np.pad(pic.color, ((1, 0), (1, 0), (0, 0)))
    for around, color in ((~inside & before, beside[1:, :-1]), (~inside & above, beside[:-1, 1:])):
        pic.paint(around, mix(color, CONTOUR, 0.82))


# ── Portraits ────────────────────────────────────────────────────────────────

@cached
def drawn_skin(skin: Color) -> Flat:
    return Flat(lerp(skin, (255, 216, 168), 0.7), lerp(skin, (255, 206, 156), 0.4),
                lerp(skin, (170, 90, 78), 0.3), lerp(skin, (88, 30, 30), 0.7))


@cached
def drawn_hair(hair: Color) -> Flat:
    if sum(hair[:3]) > _WHITE_HAIR:
        return Flat((246, 242, 232), (228, 222, 212), (188, 180, 184), (122, 112, 126))
    sun, shine = (255, 186, 108), min(1.0, sum(hair[:3]) / 180)     # black hair shines less
    return Flat(lerp(hair, sun, 0.36 * shine), lerp(hair, sun, 0.13 * shine),
                lerp(hair, (40, 20, 40), 0.22), lerp(hair, (24, 12, 28), 0.6))


@cached
def drawn_cloth(cloth: Color) -> Flat:
    pale = 0.36 if sum(cloth[:3]) > 480 else 0.0          # undyed cloth is bright in the sun
    return Flat(lerp(cloth, (255, 242, 214), 0.26 + pale), lerp(cloth, (255, 236, 200), pale),
                lerp(cloth, (76, 44, 70), 0.24 - pale * 0.3), lerp(cloth, (50, 30, 44), 0.6))
