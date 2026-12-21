"""Item sprites for world pickups, menus and combat weapons (16×16).

Flat or bent things are text grids, round ones are lit shapes; both take their
colors from ramps and get the shared ink outline.
"""

from __future__ import annotations

import functools
from collections.abc import Callable

import pygame

from systems.sprites.palette import (
    BRONZE, INK, LINEN, Ramp, ball_light, fill_lit, shape_mask, smooth,
)
from systems.sprites.pixel_art import Palette, cached, from_grid, outline, scale, stamp

_SIZE = (16, 16)

_BARK = Ramp((62, 44, 40), (100, 72, 52), (144, 108, 72), (186, 150, 102), (222, 194, 144))
_OLIVE_LEAF = Ramp((52, 72, 50), (82, 106, 66), (124, 146, 88), (170, 186, 126), (214, 222, 178))
_FIG = Ramp((52, 26, 58), (84, 40, 80), (124, 62, 108), (170, 104, 144), (216, 164, 184))
_FLESH = Ramp((150, 44, 66), (196, 66, 80), (226, 100, 100), (244, 150, 128), (252, 210, 170))
_LEATHER = Ramp((74, 42, 38), (112, 66, 48), (156, 98, 62), (196, 138, 88), (228, 182, 126))
_PUPIL = (38, 24, 22)

_OLIVE_BRANCH = [      # a gnarled branch, the grip at the lower left
    "............hl..",
    "...........hlm..",
    ".......hl..Wd...",
    "......hlmmwB.hh.",
    ".......dmwWBhlm.",
    "........WwWBmd..",
    "...hh..wWBd.....",
    "...hlmwWwB..pq..",
    "....dmWwBd.pqp..",
    ".....wWkB...p...",
    "....wWwB........",
    "...wWwB.........",
    "..wWkBd.........",
    ".wWwB...........",
    ".WwB............",
    "..B.............",
]
_OLIVE_BRANCH_PALETTE = {
    "W": _BARK.glow, "w": _BARK.mid, "B": _BARK.dark, "k": _BARK.deep,
    "h": _OLIVE_LEAF.glow, "l": _OLIVE_LEAF.light, "m": _OLIVE_LEAF.mid, "d": _OLIVE_LEAF.dark,
    "p": _FIG.deep, "q": _FIG.light,
}


def _from_grid(rows: list[str], palette: Palette) -> pygame.Surface:
    return outline(from_grid(rows, palette), INK)


def _figs() -> pygame.Surface:
    """A ripe fig, and one torn open to its seeds."""
    surf = pygame.Surface(_SIZE, pygame.SRCALPHA)
    whole = shape_mask(_SIZE, smooth([(5.5, 2), (7, 4.5), (10, 8), (9.5, 12), (6, 13.5),
                                      (2.5, 12), (1.5, 8.5), (4, 4.5)]))
    fill_lit(surf, whole, _FIG, ball_light((5.8, 9), (5, 6), 0.3, 0.66))
    for x, y in ((6, 5), (7, 8), (7, 10), (6, 12)):         # ribs along the skin
        surf.set_at((x, y), _FIG.dark)
    stamp(surf, ["g.", "Gg"], {"g": _OLIVE_LEAF.mid, "G": _OLIVE_LEAF.dark}, (5, 1))
    cut = pygame.Rect(7, 7, 8, 8)
    pygame.draw.ellipse(surf, INK, cut.inflate(2, 2))
    pygame.draw.ellipse(surf, _FIG.mid, cut)
    pygame.draw.ellipse(surf, LINEN.glow, cut.inflate(-1, -1))
    pygame.draw.ellipse(surf, _FLESH.dark, cut.inflate(-3, -3))
    pygame.draw.ellipse(surf, _FLESH.mid, (9, 9, 4, 3))
    for x, y in ((10, 9), (12, 11), (10, 12), (11, 10)):
        surf.set_at((x, y), _FLESH.glow)
    return outline(surf, INK)


def _leather_cuirass() -> pygame.Surface:
    """A boiled-leather breastplate with bronze studs and a skirt of leather strips."""
    surf = pygame.Surface(_SIZE, pygame.SRCALPHA)
    body = [(3, 1), (6, 1), (6, 3), (8, 4.5), (10, 3), (10, 1), (13, 1), (14, 5), (13, 7),
            (13, 11), (3, 11), (3, 7), (2, 5)]
    fill_lit(surf, shape_mask(_SIZE, body), _LEATHER, ball_light((7.5, 6), (7.5, 7), 0.36, 0.62))
    stamp(surf, [                                            # chest and ribs, stitched
        "d........d",
        ".dd.dd.dd.",
        "....dd....",
        "..d.dd.d..",
        "....dd....",
    ], {"d": _LEATHER.dark}, (3, 5))
    for x in (4, 11):                                        # shoulder buckles
        surf.set_at((x, 2), BRONZE.glow)
        surf.set_at((x, 3), BRONZE.dark)
    for x in range(3, 13):                                   # belt
        surf.set_at((x, 11), BRONZE.light if x < 8 else BRONZE.mid)
    for i, x in enumerate(range(3, 13, 2)):                  # leather strips
        tones = _LEATHER if x < 8 else (_LEATHER.deep, _LEATHER.deep, _LEATHER.dark,
                                        _LEATHER.mid, _LEATHER.mid)
        length = 3 if i % 2 == 0 else 2
        pygame.draw.line(surf, tones[3], (x, 12), (x, 11 + length))
        pygame.draw.line(surf, tones[1], (x + 1, 12), (x + 1, 11 + length))
    return outline(surf, INK)


def _owl_charm() -> pygame.Surface:
    """Athena's owl in bronze on a cord, wide-eyed like the ones on Athenian coins."""
    surf = pygame.Surface(_SIZE, pygame.SRCALPHA)
    cord = _LEATHER.mid
    for x, y in ((7, 1), (8, 1), (6, 2), (9, 2), (7, 3), (8, 3)):
        surf.set_at((x, y), cord)
    body = smooth([(7.5, 4), (11, 4.2), (13, 3.4), (12.8, 8), (11.5, 12), (7.5, 14),
                   (3.5, 12), (2.2, 8), (2, 3.4), (4, 4.2)])
    fill_lit(surf, shape_mask(_SIZE, body), BRONZE, ball_light((7.5, 8.5), (6, 6), 0.3, 0.6))
    eye = ["ddddd", "dYYYd", "dYpYd", "dYYYd", "ddddd"]
    for x in (3, 8):
        stamp(surf, eye, {"Y": LINEN.glow, "p": _PUPIL, "d": BRONZE.dark}, (x, 4))
    stamp(surf, ["o", "O"], {"o": (236, 130, 58), "O": (180, 84, 40)}, (7, 8))
    for x, y in ((5, 10), (7, 10), (9, 10), (6, 11), (8, 11), (7, 12)):     # feathers
        surf.set_at((x, y), BRONZE.dark)
    for x in (6, 9):
        surf.set_at((x, 14), (236, 130, 58))
    return outline(surf, INK)


# Item id -> generator of its 16×16 sprite
ITEM_GENERATORS: dict[str, Callable[[], pygame.Surface]] = {
    "olive_branch": functools.partial(_from_grid, _OLIVE_BRANCH, _OLIVE_BRANCH_PALETTE),
    "figs": _figs,
    "leather_cuirass": _leather_cuirass,
    "owl_charm": _owl_charm,
}


@cached
def item(item_id: str, factor: int | None = None) -> pygame.Surface | None:
    """Scaled sprite for an item id, or None if the item has no art yet."""
    gen = ITEM_GENERATORS.get(item_id)
    if gen is None:
        return None
    return scale(gen()) if factor is None else scale(gen(), factor)
