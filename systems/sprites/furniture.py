"""Parts of the old art (half size, black outlines) that the temple and the village still share.

Goes away with their redo. The furniture of the house is in household.py, weaving.py,
fireside.py and wall_things.py.
"""

from __future__ import annotations

import pygame

import settings as s
from systems.sprites.palette import BLUE_PAINT, LINEN, RED_PAINT, WOOD, Ramp, ramp
from systems.sprites.pixel_art import stamp

T = s.TILE_SIZE

FIGS = Ramp((52, 28, 52), (82, 44, 74), (118, 64, 98), (158, 100, 134), (204, 156, 172))
BREAD = ramp((196, 138, 76))
SAFFRON = (234, 200, 130)
CLOTHS = (  # variant → (dye, pattern): blankets, rugs, the cloth on the loom
    (RED_PAINT, SAFFRON),                   # madder red
    (BLUE_PAINT, LINEN.light),              # woad blue
    (ramp((124, 130, 74)), SAFFRON),        # olive
)

Rects = list[tuple[int, int, int, int]]
Shapes = list[tuple[str, tuple[int, int, int, int]]]


# ── Footprints and shadows shared by most pieces ─────────────────────────────

def base_footprint(w: int, h: int) -> Rects:
    """The lower part of the piece blocks; its top can be walked behind."""
    pw, ph = w * T, h * T
    return [(1, ph - 9, pw - 2, 8)]


def post_footprint(w: int, h: int) -> Rects:
    """Slim things on one foot (signs, braziers, columns), centered."""
    pw, ph = w * T, h * T
    return [(pw // 2 - 5, ph - 7, 10, 6)]


def floor_shadow(w: int, h: int, variant: int = 0) -> Shapes:
    pw, ph = w * T, h * T
    return [("rect", (3, ph - 1, pw - 2, 2)), ("rect", (pw - 1, ph - 6, 2, 6))]


def post_shadow(w: int, h: int, variant: int = 0) -> Shapes:
    pw, ph = w * T, h * T
    return [("ellipse", (pw // 2 - 5, ph - 4, 14, 5))]


# ── Wood ─────────────────────────────────────────────────────────────────────

def beam(surf: pygame.Surface, rect: tuple[int, int, int, int], colors: Ramp = WOOD) -> None:
    """A squared timber with a lit upper-left edge and a dark lower-right one."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, colors.mid, rect)
    if rect.w >= rect.h:
        pygame.draw.line(surf, colors.light, rect.topleft, (rect.right - 1, rect.top))
        if rect.h > 1:
            pygame.draw.line(surf, colors.dark, (rect.left, rect.bottom - 1),
                             (rect.right - 1, rect.bottom - 1))
    else:
        pygame.draw.line(surf, colors.light, rect.topleft, (rect.left, rect.bottom - 1))
        pygame.draw.line(surf, colors.dark, (rect.right - 1, rect.top),
                         (rect.right - 1, rect.bottom - 1))


# ── Fire ─────────────────────────────────────────────────────────────────────

_FLAMES = [
    ["...o...",
     "...o...",
     "..oyo..",
     "..oyo.o",
     "o.oyyo.",
     ".oyYyo.",
     "royYyor",
     ".ryYyr."],
    ["..o....",
     "..oo...",
     "..oyo..",
     ".oyyo..",
     ".oyyoo.",
     "oyYyyo.",
     "royYyor",
     ".ryYyr."],
    ["....o..",
     "...oo..",
     ".o.yo..",
     "..oyyo.",
     ".oyyyo.",
     ".oyYyyo",
     "royYyor",
     ".ryYyr."],
    ["......o",
     "...o...",
     "...yo..",
     "o.oyo..",
     ".oyyyo.",
     ".oyYyo.",
     "roYYyor",
     ".ryYyr."],
]
_FLAME_PALETTE = {"r": (190, 62, 34), "o": (232, 122, 40), "y": (250, 196, 72),
                  "Y": (255, 244, 190)}
FIRE_FRAMES = len(_FLAMES)
FIRE_FRAME_MS = 140
FIRE_LIGHT = (34, (70, 38, 12))          # radius (logical px) and color of the light cast


def flame(surf: pygame.Surface, cx: int, base_y: int, frame: int) -> None:
    """One frame of a small fire whose foot is centered at (cx, base_y)."""
    rows = _FLAMES[frame % FIRE_FRAMES]
    stamp(surf, rows, _FLAME_PALETTE, (cx - 3, base_y - len(rows) + 1))
