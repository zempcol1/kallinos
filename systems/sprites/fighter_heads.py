"""The heads of the fighters in combat, at the old art's size.

Painted with the smooth lights of ``brushes``; they go when the combat scene is redrawn on
the single pixel grid. Points are those of a 64 px head, which the fighters show at a quarter.
"""

from __future__ import annotations

import pygame

from systems.sprites.brushes import Canvas, Point, curve, spot, together
from systems.sprites.fighter_hair import HAIR, HairStyle, knot_tails
from systems.sprites.looks import Look
from systems.sprites.palette import FOLIAGE, Ramp, ball_light, hair_ramp, ramp, skin_ramp

_CONTOUR: tuple[Point, ...] = (
    (22, 13), (33, 10), (42, 14), (45.5, 22), (44.8, 29), (44.4, 32), (45, 36), (43.6, 41),
    (40, 46), (36.5, 49), (33, 48.8), (26.5, 45.5), (21, 40.5), (17, 34), (13, 26), (15, 18))
_EAR = ((14.5, 31), (18, 31), (19.5, 35), (18, 40.5), (15.8, 41), (13.6, 36))


def _head(canvas: Canvas, skin: Ramp) -> None:
    """Ear, then the head, modelled by the light: brow, cheekbones, chin."""
    canvas.paint(canvas.shape(_CONTOUR), skin, together(
        ball_light((28, 31), (20, 25), 0.53, 0.26),
        spot((26, 38), (4.6, 3), 0.12), spot((41, 38.5), (2.2, 2.4), 0.1),         # cheeks
        spot((26, 30), (5, 2.6), -0.08), spot((40.5, 30), (4, 2.6), -0.05),       # eye sockets
        spot((34, 47), (2.6, 1.4), 0.12), spot((45, 43), (2.6, 7), -0.2)))        # chin, far jaw
    canvas.paint(canvas.shape(_EAR), skin, ball_light((16, 34), (4, 6), 0.46, 0.4))
    canvas.stroke(skin.dark, [(16, 34), (17.6, 34.4), (17.4, 37), (16.2, 38.6)])


def _headband(canvas: Canvas, look: Look, style: HairStyle) -> None:
    """A cloth band, or a wreath of laurel for those who may wear one."""
    if look.wreath:
        line = curve(style.band, 3)
        canvas.stroke(FOLIAGE.deep, style.band)
        for i, (x, y) in enumerate(line):       # leaf pairs that point to the forehead
            ahead = 1 if i < len(line) * 0.6 else -1
            for up, base in ((-1, 0.3), (1, 0.56)):
                canvas.lock(FOLIAGE, ((x, y), (x + 2.5 * ahead, y - 1.8 * up),
                                     (x + 4.5 * ahead, y - 2.6 * up)), 2.4, base=base)
    elif look.headband:
        cloth = ramp(look.headband)
        if style.knot:
            knot_tails(canvas, cloth, style.knot)
        canvas.ribbon(cloth, style.band, style.band_width)


def paint_hair_behind(canvas: Canvas, look: Look) -> None:
    """The hair that falls behind the head and the neck."""
    style = _hair_style(look)
    if style.back:
        style.back(canvas, hair_ramp(look.hair))


def paint_head(canvas: Canvas, look: Look, shadow: tuple[int, int]) -> pygame.Surface:
    """Paint the head without its features; returns its hair, to lay over them.

    The hair already casts its shadow on the head, ``shadow`` pixels away.
    """
    skin = skin_ramp(look.skin)
    _head(canvas, skin)
    hair = Canvas(pygame.Surface(canvas.surf.get_size(), pygame.SRCALPHA), canvas.zoom,
                  canvas.origin)
    _hair(hair, look)
    canvas.cast_shadow(pygame.mask.from_surface(hair.surf), skin, shadow)
    return hair.surf


def _hair(canvas: Canvas, look: Look) -> None:
    """The hair on top of the head and whatever is tied around it."""
    style, hair = _hair_style(look), hair_ramp(look.hair)
    style.front(canvas, hair)
    _headband(canvas, look, style)


def _hair_style(look: Look) -> HairStyle:
    return HAIR.get(look.hair_style, HAIR["short"])
