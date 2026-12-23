"""The fittings of a sanctuary: altar, fire bowls, columns and Athena's statue."""

from __future__ import annotations

import pygame

import settings as s
from systems.sprites import details
from systems.sprites.furniture import FIGS, Rects, flame
from systems.sprites.palette import BLUE_PAINT, BRONZE, INK, MARBLE, RED_PAINT, WOOD, ramp, tone
from systems.sprites.pixel_art import cached, canvas, from_grid, mirrored, outline, scale, stamp

T = s.TILE_SIZE
GOLD = ramp((222, 172, 74), 0.9)


def fluted_column(surf: pygame.Surface, cx: int, top: int, bottom: int, width: int = 8) -> None:
    """A Doric column: tapering fluted shaft, painted necking, round echinus, square abacus."""
    flutes = (2, 4, 3, 2, 3, 2, 1, 2, 1, 0) if width > 8 else (2, 4, 3, 2, 3, 1, 1, 0)
    height = bottom - top
    for y in range(top, bottom):
        inset = 1 if y - top < height * 0.45 else 0
        half = width // 2
        for i in range(inset, width - inset):
            surf.set_at((cx - half + i, y), MARBLE[flutes[i]])
    for i, y in enumerate(range(top + 11, bottom - 4, 12)):                  # drum joints
        for x in range(cx - width // 2 + 1, cx + width // 2 - 1):
            if (x + i) % 3:
                surf.set_at((x, y), MARBLE.dark)
    half = width // 2
    pygame.draw.line(surf, RED_PAINT.mid, (cx - half + 1, top + 4), (cx + half - 2, top + 4))
    pygame.draw.rect(surf, MARBLE.light, (cx - half, top + 2, width, 2))      # echinus
    pygame.draw.line(surf, MARBLE.dark, (cx - half + 1, top + 3), (cx + half - 1, top + 3))
    surf.set_at((cx + half - 1, top + 2), MARBLE.dark)
    pygame.draw.rect(surf, MARBLE.glow, (cx - half - 1, top, width + 2, 2))   # abacus
    pygame.draw.line(surf, MARBLE.mid, (cx - half - 1, top + 1), (cx + half, top + 1))
    pygame.draw.line(surf, MARBLE.deep, (cx + half, top), (cx + half, top + 1))


def steps(surf: pygame.Surface, left: int, right: int, top: int, count: int = 3) -> None:
    """Broad marble steps: sunlit treads over shaded risers, each wider than the last."""
    for i in range(count):
        y, x0, x1 = top + i * 3, left - i, right + i
        pygame.draw.line(surf, MARBLE.glow, (x0, y), (x1 - 1, y))
        pygame.draw.line(surf, MARBLE.mid, (x0, y + 1), (x1 - 1, y + 1))
        pygame.draw.line(surf, MARBLE.dark, (x0, y + 2), (x1 - 1, y + 2))
        for x in range(x0 + 7 + i * 5, x1 - 2, 17):                           # block joints
            surf.set_at((x, y + 1), MARBLE.dark)
            surf.set_at((x, y + 2), MARBLE.deep)


@cached
def altar(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Marble altar with a painted key, an olive garland and offerings on top."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    top = pygame.Rect(1, ph - 24, pw - 2, 9)
    block = pygame.Rect(4, top.bottom, pw - 8, 11)
    for x in range(block.left, block.right):
        k = (x - block.left) / block.w
        color = MARBLE.glow if k < 0.08 else MARBLE.light if k < 0.6 else MARBLE.mid
        pygame.draw.line(surf, color if k < 0.86 else MARBLE.dark, (x, block.top),
                         (x, block.bottom - 1))
    pygame.draw.line(surf, MARBLE.dark, block.topleft, (block.right - 1, block.top))
    pygame.draw.line(surf, MARBLE.dark, (block.left, block.top + 1),
                     (block.right - 1, block.top + 1))
    for x in range(block.left + 1, block.right - 1):                         # olive garland
        phase = (x - block.left - 1) % 11
        y = block.top + 7 - (phase - 5) ** 2 // 6
        surf.set_at((x, y), details.IVY.mid)
        surf.set_at((x, y - 1 + x % 2 * 2), details.IVY.light if x % 3 else details.IVY.dark)
        if phase == 0:                                                       # ribbons
            pygame.draw.line(surf, RED_PAINT.mid, (x, block.top + 3), (x, block.top + 7))
    steps(surf, 3, pw - 3, ph - 5, count=1)
    pygame.draw.rect(surf, MARBLE.light, (1, ph - 3, pw - 2, 2))
    pygame.draw.line(surf, MARBLE.dark, (1, ph - 2), (pw - 2, ph - 2))
    pygame.draw.rect(surf, MARBLE.light, top)                                # table top
    pygame.draw.line(surf, MARBLE.glow, top.topleft, (top.right - 1, top.top))
    pygame.draw.rect(surf, BLUE_PAINT.dark, (top.left, top.bottom - 5, top.w, 5))
    pygame.draw.line(surf, GOLD.light, (top.left, top.bottom - 5), (top.right - 1, top.bottom - 5))
    details.meander(surf, top.left + 1, top.right - 1, top.bottom - 3, GOLD.light)
    cx, cy = top.centerx, top.top
    stamp(surf, ["..abab..", ".babbcb.", "YyyyyyyK", ".YyyyyK.", "..yyyK.."],  # bowl of figs
          {"a": FIGS.light, "b": FIGS.mid, "c": FIGS.dark, "Y": BRONZE.glow, "y": BRONZE.mid,
           "K": BRONZE.dark}, (cx - 4, cy - 3))
    for x, flip in ((cx - 12, False), (cx + 6, True)):                       # olive sprigs
        rows = [".g.g..", "gGgGgb", ".g.g.."]
        stamp(surf, [row[::-1] for row in rows] if flip else rows,
              {"g": details.IVY.light, "G": details.IVY.mid, "b": WOOD.mid}, (x, cy))
    return scale(outline(surf, INK))


def altar_footprint(w: int, h: int) -> Rects:
    pw, ph = w * T, h * T
    return [(1, ph - 14, pw - 2, 13)]


@cached
def brazier(w: int = 1, h: int = 2, variant: int = 0, frame: int = 0) -> pygame.Surface:
    """Bronze fire bowl on a lion-footed tripod."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    cx, bowl = pw // 2, ph - 17
    for side, color in ((-1, BRONZE.mid), (1, BRONZE.dark)):
        pygame.draw.line(surf, color, (cx + side * 4, bowl + 4), (cx + side * 5, ph - 3))
        pygame.draw.line(surf, color, (cx + side * 5, ph - 2), (cx + side * 6, ph - 2))
    pygame.draw.line(surf, BRONZE.light, (cx, bowl + 5), (cx, ph - 2))
    pygame.draw.line(surf, BRONZE.dark, (cx - 4, ph - 7), (cx + 4, ph - 7))
    flame(surf, cx - 2, bowl, frame + 1)
    flame(surf, cx + 2, bowl, frame + 3)
    flame(surf, cx, bowl, frame)
    stamp(surf, ["gggglllllmmm", "lgkllkmmkmdd", ".lllmmmmddd.", "..lmmmddd..", "....mmdd...."],
          {"g": BRONZE.glow, "l": BRONZE.light, "m": BRONZE.mid, "d": BRONZE.dark,
           "k": BRONZE.deep}, (cx - 6, bowl))
    return scale(outline(surf, INK))


@cached
def column(w: int = 1, h: int = 3, variant: int = 0) -> pygame.Surface:
    """Free-standing fluted Doric column with a painted capital."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    cx = pw // 2
    fluted_column(surf, cx, 1, ph - 4, 10)
    pygame.draw.line(surf, BLUE_PAINT.mid, (cx - 4, 6), (cx + 3, 6))
    surf.set_at((cx + 3, 6), BLUE_PAINT.deep)
    pygame.draw.rect(surf, MARBLE.light, (cx - 7, ph - 5, 14, 4))             # base
    pygame.draw.line(surf, MARBLE.glow, (cx - 7, ph - 5), (cx + 4, ph - 5))
    pygame.draw.line(surf, MARBLE.dark, (cx - 7, ph - 3), (cx + 6, ph - 3))
    pygame.draw.line(surf, MARBLE.deep, (cx - 7, ph - 2), (cx + 6, ph - 2))
    return scale(outline(surf, INK))


_ATHENA = [  # left half; the crest, helmet, aegis and belt are gilded
    ".........r",
    ".......rrr",
    "......rrRR",
    "......rRgg",
    ".....LgggG",
    ".....gLggg",
    ".....ggGgg",
    ".....ggmmm",
    ".....gskmm",
    ".....gmmms",
    ".....gsmmn",
    "......smmm",
    ".......sss",
    ".......mmm",
    "....Lmmmmm",
    "..LmmGgGgg",
    ".LmmgGgggG",
    ".Lms.gGggg",
    ".Lms.GggGg",
    ".Lms..GgGg",
    ".Lms.mmmmm",
    ".smm.mLmmm",
    "..mm.ggggg",
    "..sm.mLmsm",
    ".....mLmsm",
    ".....mLmsm",
    "....LmLmsm",
    "....LmLmsm",
    "....LmLmsm",
    "....LmLmsm",
    "...LmmLmsm",
    "...LmmLmsm",
    "...LmmLmsm",
    "...LmmLmsm",
    "...LmmLmsm",
    "...LmsLmsm",
    "...bbbbbbb",
    "...LmsLmsm",
    "...ssssmms",
]
_ATHENA_PALETTE = {"L": MARBLE.glow, "m": MARBLE.light, "s": MARBLE.dark, "k": (92, 78, 96),
                   "g": GOLD.mid, "G": GOLD.dark, "r": RED_PAINT.mid, "R": RED_PAINT.dark,
                   "b": BLUE_PAINT.mid, "n": (206, 142, 130)}
_SPEARHEAD = [".g.", "gGg", "gGg", ".G."]
_OWL = [
    "o.o",
    "ooo",
    "kok",
    "oLo",
    "ooo",
    ".y.",
]
_GORGON = [             # the shield's painted face
    ".kkkkk.",
    "kllllmk",
    "krlkrmk",
    "kllmmmk",
    ".kwwwk.",
    "..krk..",
]


@cached
def athena_statue(w: int = 3, h: int = 4, variant: int = 0) -> pygame.Surface:
    """Athena in helmet and aegis with spear and shield, an owl on her hand."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    cx, foot = pw // 2, ph - 15
    figure = from_grid(mirrored(_ATHENA), _ATHENA_PALETTE)
    fw, fh = figure.get_size()
    for start, color in ((fw * 3 // 5, (232, 224, 232)), (fw * 4 // 5, (198, 186, 206))):
        shade = pygame.Surface((fw - start, fh), pygame.SRCALPHA)            # shaded right side
        shade.fill((*color, 255))
        figure.blit(shade, (start, 0), special_flags=pygame.BLEND_RGBA_MULT)
    left, top = cx - fw // 2, foot - fh

    # Round shield leaning at her side, with a gorgon's face
    shield = pygame.Rect(cx + 5, foot - 17, 17, 17)
    for inset, color in ((0, BRONZE.dark), (2, BRONZE.mid), (4, RED_PAINT.dark),
                         (6, BLUE_PAINT.deep)):
        pygame.draw.ellipse(surf, color, shield.inflate(-inset, -inset))
    pygame.draw.arc(surf, BRONZE.glow, shield.inflate(-1, -1), 1.4, 3.3)
    stamp(surf, _GORGON, {"k": INK, "l": GOLD.light, "m": GOLD.mid, "r": RED_PAINT.mid,
                          "w": MARBLE.glow}, (shield.centerx - 3, shield.centery - 2))

    surf.blit(figure, (left, top))
    # Spear in the hand on the left, owl on the raised hand on the right
    pygame.draw.line(surf, WOOD.light, (left, top + 1), (left, foot - 1))
    stamp(surf, _SPEARHEAD, {"g": BRONZE.glow, "G": BRONZE.mid}, (left - 1, top - 2))
    pygame.draw.rect(surf, MARBLE.glow, (left, top + 20, 3, 3))
    pygame.draw.line(surf, MARBLE.dark, (left, top + 22), (left + 2, top + 22))
    pygame.draw.rect(surf, MARBLE.dark, (left + fw - 5, top + 15, 7, 3))
    pygame.draw.line(surf, MARBLE.light, (left + fw - 5, top + 15), (left + fw + 1, top + 15))
    stamp(surf, _OWL, {"o": GOLD.light, "k": INK, "L": GOLD.glow, "y": GOLD.dark},
          (left + fw - 2, top + 9))

    # Pedestal: a stepped marble block with a painted key
    pygame.draw.rect(surf, MARBLE.light, (5, foot, pw - 10, 3))
    pygame.draw.line(surf, MARBLE.glow, (5, foot), (pw - 10, foot))
    pygame.draw.rect(surf, BLUE_PAINT.dark, (7, foot + 3, pw - 14, 9))
    pygame.draw.line(surf, tone(BLUE_PAINT.dark, -0.4), (7, foot + 3), (pw - 8, foot + 3))
    details.meander(surf, 9, pw - 9, foot + 5, GOLD.light, tall=True)
    pygame.draw.rect(surf, BLUE_PAINT.deep, (pw - 9, foot + 4, 2, 8))
    steps(surf, 5, pw - 5, ph - 4, count=1)
    return scale(outline(surf, INK))


def statue_footprint(w: int, h: int) -> Rects:
    pw, ph = w * T, h * T
    return [(4, ph - 13, pw - 8, 12)]
