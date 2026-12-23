"""The tones people are painted in: skin, hair and cloth, for portraits and map figures alike."""

from __future__ import annotations

from typing import NamedTuple

from systems.sprites.pixel_art import Color, cached, lerp

LINE = (58, 26, 32)                 # lashes, nostrils, the line between the lips
EYE_SHADE = (170, 128, 100)         # the white of an eye in the shadow of its lid...
EYE_WHITE = (212, 180, 146)         # ...and where some light gets to it
PUPIL = (40, 20, 26)
IRIS = ((98, 54, 34), (166, 102, 48))
GLINT = (255, 236, 200)
_WHITE_HAIR = 480                   # hair brighter than this (r + g + b) is white


class Skin(NamedTuple):
    """Skin from its darkest crease to where the sun sits on it."""

    deep: Color
    shade: Color
    half: Color
    mid: Color
    light: Color
    glow: Color
    flush: Color        # blood under the skin of cheeks and lips
    lip: Color
    rim: Color          # warm light thrown back from the ground, on the far side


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


@cached
def skin_tones(skin: Color) -> Skin:
    """Nine tones of a skin: its shadows are red and brown, its lights honey."""
    light = lerp(skin, (255, 212, 154), 0.6)
    return Skin(deep=lerp(skin, (54, 0, 14), 0.64), shade=lerp(skin, (92, 6, 6), 0.45),
                half=lerp(skin, (110, 8, 0), 0.22), mid=lerp(skin, (224, 154, 104), 0.35),
                light=light, glow=lerp(skin, (255, 232, 180), 0.92),
                flush=lerp(light, (222, 140, 100), 0.3), lip=lerp(skin, (228, 134, 104), 0.7),
                rim=lerp(skin, (255, 180, 104), 0.8))


@cached
def hair_tones(hair: Color) -> Hair:
    """Six tones of hair. White hair is shaded in violet greys, dark hair shines warm."""
    if sum(hair[:3]) > _WHITE_HAIR:
        return Hair(gap=(92, 80, 98), dark=(132, 120, 132), mid=(176, 166, 168),
                    light=(212, 204, 196), shine=(236, 230, 216), tip=(250, 246, 232))
    sun = (255, 186, 108)
    strength = min(1.0, 0.45 + sum(hair[:3]) / 330)       # black hair keeps its shine low
    return Hair(gap=lerp(hair, (28, 14, 30), 0.78), dark=lerp(hair, (30, 14, 34), 0.36),
                mid=lerp(hair, sun, 0.07 * strength), light=lerp(hair, sun, 0.28 * strength),
                shine=lerp(hair, sun, 0.53 * strength), tip=lerp(hair, sun, 0.76 * strength))


@cached
def cloth_tones(cloth: Color) -> Cloth:
    """Five tones of a natural dye."""
    return Cloth(deep=lerp(cloth, (40, 24, 50), 0.58), dark=lerp(cloth, (70, 48, 66), 0.36),
                 mid=lerp(cloth, (120, 96, 90), 0.1), light=lerp(cloth, (250, 232, 196), 0.24),
                 glow=lerp(cloth, (255, 246, 220), 0.55))
