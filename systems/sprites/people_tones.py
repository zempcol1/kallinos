"""The tones of the people on the map: ramps of skin, hair and cloth."""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

from systems.sprites.looks import Look
from systems.sprites.paint import Picture, mix
from systems.sprites.pixel_art import Color, cached, lerp

CONTOUR = (56, 30, 26)            # the line around people
_WHITE_HAIR = 480                   # hair brighter than this (r + g + b) is white
_GREY = (206, 198, 188)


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


def is_white(hair: Color) -> bool:
    """Whether hair counts as white with age."""
    return sum(hair[:3]) > _WHITE_HAIR


@cached
def skin_tones(skin: Color) -> Skin:
    """Six tones of a skin: its shadows are red and brown, its lights honey."""
    return Skin(deep=lerp(skin, (64, 0, 18), 0.64), shade=lerp(skin, (120, 10, 14), 0.48),
                half=lerp(skin, (150, 34, 16), 0.27), mid=lerp(skin, (228, 144, 100), 0.4),
                light=lerp(skin, (255, 212, 154), 0.6), glow=lerp(skin, (255, 232, 180), 0.92))


@cached
def hair_tones(hair: Color) -> Hair:
    """Six tones of hair. White hair is shaded in violet greys, dark hair shines warm."""
    if is_white(hair):
        return Hair(gap=(92, 80, 98), dark=(132, 120, 132), mid=(176, 166, 168),
                    light=(212, 204, 196), shine=(236, 230, 216), tip=(250, 246, 232))
    sun = (255, 186, 108)
    strength = min(1.0, 0.2 + sum(hair[:3]) / 230)       # black hair keeps its shine low
    return Hair(gap=lerp(hair, (28, 14, 30), 0.78), dark=lerp(hair, (30, 14, 34), 0.36),
                mid=lerp(hair, sun, 0.07 * strength), light=lerp(hair, sun, 0.28 * strength),
                shine=lerp(hair, sun, 0.53 * strength), tip=lerp(hair, sun, 0.76 * strength))


@cached
def hair_of(look: Look) -> Hair:
    """The tones of a person's hair; age puts grey into its lights first."""
    tones = hair_tones(look.hair)
    if is_white(look.hair) or not look.greying:
        return tones
    shares = (0, 0.05, 0.14, 0.32, 0.8, 0.85)
    return Hair(*(lerp(tone, _GREY, share * look.greying) for tone, share in zip(tones, shares)))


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
