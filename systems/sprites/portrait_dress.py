"""Neck, shoulders and clothes of a portrait, one function per outfit."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from systems.sprites.looks import Look
from systems.sprites.palette import BRONZE
from systems.sprites.people_tones import Cloth, Skin, cloth_tones, skin_tones
from systems.sprites.pixel_art import lerp
from systems.sprites.planes import Board, Mask

CORD = (66, 38, 34)
_CHARM = [          # an olive stone cut from the wood of Athena's tree
    "..b..",
    ".bLb.",
    "bLmmb",
    "bmmdb",
    "bmddb",
    ".bdb.",
    "..b..",
]
_CHARM_COLORS = {"b": (62, 40, 34), "L": (214, 176, 108), "m": (168, 126, 72), "d": (120, 84, 52)}
_PIN = [
    ".gg.",
    "gGgd",
    "gggd",
    ".dd.",
]


def _shoulders(board: Board, skin: Skin) -> Mask:
    """Bare neck, collarbones and shoulders; the head throws its shadow on the neck."""
    chest = board.fill([(37, 68), (35.4, 74), (28, 79), (17, 82), (10, 87), (6, 97), (6, 101),
                        (92, 101), (90, 92), (80, 84), (66, 80), (57, 76)], skin.mid)
    neck = board.fill([(36, 58), (37.6, 68), (37, 76), (41, 88), (56, 92), (60, 82), (56, 74),
                       (58, 64)], skin.half)
    board.fill([(37, 60), (40, 68), (47, 75.5), (57, 77), (60, 64)], skin.deep, neck)
    board.fill([(40, 69), (48, 76), (57, 77.6), (59, 84), (54, 90), (49, 82), (43, 76)],
               skin.shade, neck)
    board.fill([(37, 74), (29, 79), (18, 83), (10, 91), (20, 88), (31, 85), (39, 88)],
               skin.light, chest)
    board.fill([(27, 80.5), (18, 83.6), (12, 89), (22, 86)], skin.glow, chest)
    board.line([(33, 87), (41, 88), (46, 91)], skin.shade, chest)
    board.line([(33, 86), (40, 87), (45, 89.6)], skin.glow, chest)
    return chest | neck


def _pin(board: Board, x: float, y: float) -> None:
    board.grid(_PIN, {"g": BRONZE.mid, "G": BRONZE.glow, "d": BRONZE.dark}, (x, y))


def _sash(board: Board, cloth: Cloth) -> Mask:
    """Cloth from the far shoulder down across the chest, gathered at the shoulder."""
    sash = board.fill([(61, 80), (66, 77.5), (73, 79), (84, 85), (91, 93), (93, 101), (26, 101),
                       (38, 97), (50, 91)], cloth.mid)
    board.fill([(63, 80), (70, 79), (77, 82), (62, 92), (46, 101), (34, 101), (52, 92)],
               cloth.light, sash)
    board.fill([(64, 80), (68, 80), (60, 87), (50, 94), (42, 97), (54, 88)], cloth.glow, sash)
    board.fill([(72, 80), (78, 82), (72, 92), (62, 101), (54, 101), (66, 91)], cloth.dark, sash)
    board.fill([(80, 83), (86, 87), (82, 101), (74, 101), (79, 92)], cloth.dark, sash)
    board.fill([(75, 81.5), (77, 83), (70, 94), (62, 101), (59, 101), (68, 92)], cloth.deep, sash)
    return sash


def _exomis(board: Board, look: Look, skin: Skin, cloth: Cloth) -> None:
    """The worker's tunic, held on one shoulder."""
    _sash(board, cloth)
    board.line([(61, 80.5), (50, 91), (38, 97), (26, 101)], cloth.deep)


def _pinned(board: Board, look: Look, skin: Skin, cloth: Cloth) -> None:
    """A chiton or peplos: pinned on both shoulders, hanging in a loop between them."""
    hem = cloth_tones(look.trim or lerp(cloth.dark, cloth.deep, 0.5))
    top = [(18, 82), (24, 80), (31, 82), (40, 90), (50, 94), (58, 89), (63, 81), (69, 78.6)]
    dress = board.fill([(9, 90), *top, (80, 83), (90, 91), (93, 101), (3, 101)], cloth.mid)
    for x, tone in ((14, cloth.light), (24, cloth.dark), (31, cloth.light), (66, cloth.dark),
                    (74, cloth.light), (83, cloth.dark)):
        lean = (x - 48) * 0.35
        board.fill([(x - 1, 78), (x + 3, 78), (x + 5 + lean, 101), (x - 1 + lean, 101)], tone,
                   dress)
    board.fill([(9, 90), (18, 83), (22, 83), (16, 90), (9, 98)], cloth.glow, dress)
    edge = np.zeros_like(dress)
    for dy in range(3):
        band = Board(board.width, board.height, board.place)
        band.line([(x, y + dy) for x, y in top], hem.mid)
        edge |= band.drawn
    board.fill(edge, hem.mid, dress)
    board.line(top, hem.light, dress)
    _pin(board, 25, 79)
    _pin(board, 65, 78)


def _himation(board: Board, look: Look, skin: Skin, cloth: Cloth) -> None:
    """A mantle over a white chiton, thrown over the far shoulder, with a woven border."""
    linen = Cloth((128, 108, 112), (170, 152, 140), (212, 196, 170), (234, 222, 194),
                  (250, 242, 218))
    _pinned(board, look, skin, linen)
    border = cloth_tones(look.trim or cloth.dark)
    _sash(board, cloth)
    board.line([(60, 80.5), (49, 91), (37, 97), (25, 101)], border.dark)
    board.line([(61, 80.5), (50, 91), (38, 97), (26, 101)], border.mid)
    board.line([(62, 80.5), (51, 91), (39, 97), (27, 101)], border.light)


OUTFITS: dict[str, Callable[[Board, Look, Skin, Cloth], None]] = {
    "chiton": _pinned, "exomis": _exomis, "peplos": _pinned, "himation": _himation,
}


def paint_body(board: Board, look: Look) -> None:
    """Everything below the chin."""
    skin = skin_tones(look.skin)
    bare = _shoulders(board, skin)
    if look.charm:
        board.line([(37, 76), (42, 82), (48, 86)], CORD, bare)
        board.line([(57, 77), (55, 82), (50, 86)], CORD, bare)
    OUTFITS[look.outfit](board, look, skin, cloth_tones(look.tunic))
    if look.charm:
        board.grid(_CHARM, _CHARM_COLORS, (46, 85))
