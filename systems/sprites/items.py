"""Item sprites for world pickups and combat weapons."""

from __future__ import annotations

import functools
from collections.abc import Callable

import pygame

from systems.sprites.pixel_art import Palette, cached, from_grid, mirrored, outline, scale

_OLIVE_BRANCH = [
    "................",
    ".............LL.",
    "............Lg..",
    "...........wg...",
    ".......LL.w.....",
    "........gLwgLL..",
    ".........wWg....",
    ".........wW.....",
    "....LLg.wWd.p...",
    "......gwWd.pPp..",
    "......wWd...pp..",
    ".....wWd........",
    "....wkWd........",
    "...wWWd.........",
    "..wWkd..........",
    "..dWd...........",
]

_OLIVE_BRANCH_PALETTE = {
    "w": (176, 140, 92),
    "W": (128, 96, 60),
    "d": (88, 64, 42),
    "k": (64, 46, 32),
    "g": (110, 136, 84),
    "G": (76, 98, 62),
    "L": (178, 194, 150),
    "p": (66, 52, 74),
    "P": (120, 104, 128),
}


_FIGS = [
    "................",
    "................",
    "....g...........",
    "....gG..........",
    "...pPp..........",
    "..pPPpp.........",
    ".pPPpppp.qqqq...",
    ".pPppppqqccccq..",
    ".ppppppqcRyRRcq.",
    ".pppppqcRRRRyRq.",
    "..pppdqcRyRRRRq.",
    "...pddqcRRRyRcq.",
    "....d..qcRRRcq..",
    ".........qqqq...",
    "................",
    "................",
]

_FIGS_PALETTE = {
    "p": (112, 58, 98),
    "P": (164, 104, 146),
    "d": (78, 38, 70),
    "q": (96, 64, 92),
    "c": (236, 222, 196),
    "R": (206, 74, 92),
    "y": (244, 210, 140),
    "g": (100, 132, 74),
    "G": (74, 98, 58),
}


# A sleeveless leather cuirass: shoulder straps, stitched chest, pteruges below (left half)
_LEATHER_CUIRASS = [
    "........",
    "..sss...",
    "..sbs...",
    "..sbbs..",
    ".sbLbbss",
    ".sbLbbbb",
    ".sbbLbbb",
    "..sbbbbt",
    "..sbLbbt",
    "..sbbLLt",
    "..sbbbbt",
    "..gGgGgG",
    "..sbsbsb",
    "..sbsbsb",
    "..dbdbdb",
    "...d.d.d",
]

_LEATHER_CUIRASS_PALETTE = {
    "b": (158, 104, 62),
    "L": (196, 142, 92),
    "s": (112, 70, 44),
    "d": (84, 52, 36),
    "t": (92, 58, 38),
    "g": (222, 172, 68),
    "G": (168, 122, 44),
}

# A little bronze owl on a cord, wide-eyed like the ones on Athenian coins (left half)
_OWL_CHARM = [
    "......cc",
    ".....c..",
    ".....c..",
    "......cG",
    "..g...gg",
    "..ggGggg",
    "..gYYYgg",
    "..gYpYgy",
    "..gYYYgy",
    "..Gggggg",
    "..GgLgLg",
    "..GggLgL",
    "..GGgLgL",
    "...GGggg",
    ".....y..",
    "........",
]

_OWL_CHARM_PALETTE = {
    "c": (140, 104, 70),
    "g": (206, 158, 74),
    "G": (152, 108, 46),
    "L": (236, 200, 120),
    "Y": (250, 240, 206),
    "p": (40, 28, 24),
    "y": (232, 124, 52),
}

_OUTLINE = (45, 34, 28)

# Item id -> its 16×16 grid and palette. A generator can be any callable.
_GRIDS = {
    "olive_branch": (_OLIVE_BRANCH, _OLIVE_BRANCH_PALETTE),
    "figs": (_FIGS, _FIGS_PALETTE),
    "leather_cuirass": (mirrored(_LEATHER_CUIRASS), _LEATHER_CUIRASS_PALETTE),
    "owl_charm": (mirrored(_OWL_CHARM), _OWL_CHARM_PALETTE),
}


def _from_grid(rows: list[str], palette: Palette) -> pygame.Surface:
    return outline(from_grid(rows, palette), _OUTLINE)


ITEM_GENERATORS: dict[str, Callable[[], pygame.Surface]] = {
    item_id: functools.partial(_from_grid, *grid) for item_id, grid in _GRIDS.items()
}


@cached
def item(item_id: str, factor: int | None = None) -> pygame.Surface | None:
    """Scaled sprite for an item id, or None if the item has no art yet."""
    gen = ITEM_GENERATORS.get(item_id)
    if gen is None:
        return None
    return scale(gen()) if factor is None else scale(gen(), factor)
