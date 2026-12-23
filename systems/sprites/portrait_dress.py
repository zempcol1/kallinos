"""Neck, shoulders and clothes of the portraits, one function per outfit."""

from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

from systems.sprites.looks import Look
from systems.sprites.palette import BRONZE
from systems.sprites.people_tones import Flat, drawn_cloth, drawn_skin
from systems.sprites.planes import Board, Point

CORD = (92, 56, 44)
_CHARM = [".b.", "bLb", "bmb", "bmb", ".b."]        # an olive stone cut from Athena's wood
_CHARM_COLORS = {"b": (84, 54, 40), "L": (214, 176, 108), "m": (170, 128, 74)}
_PIN = [".oo.", "oGgo", "oggo", ".oo."]
_PIN_COLORS = {"o": BRONZE.deep, "G": BRONZE.glow, "g": BRONZE.mid}
_LINEN = (212, 198, 170)


class Build(NamedTuple):
    """How broad somebody is: where neck and shoulders are, on the left (mirrored at 48)."""

    neck: float
    collar: Point
    shoulder: Point
    arm: Point


CHILD = Build(41, (34, 79), (22, 83), (15, 91))
WOMAN = Build(41, (34, 78), (21, 82), (12, 90))
MAN = Build(37, (28, 80), (15, 86), (6, 94))


def _shoulders(board: Board, build: Build, skin: Flat) -> None:
    """Bare neck and shoulders; the head throws its shadow on the neck."""
    left = [(build.neck, 62), (build.neck, 74), build.collar, build.shoulder, build.arm,
            (build.arm[0] - 2, 101)]
    right = [(97 - x, y) for x, y in reversed(left)]
    inside = board.shape([*left, *right], skin.base, skin.line)
    x, y = build.shoulder
    board.fill([(x - 6, y + 8), (x, y + 1), (build.collar[0], y - 2.4),
                (build.collar[0] + 4, y - 1), (x + 8, y + 5), (x + 2, 101), (x - 10, 101)],
               skin.light, inside)
    board.fill([(build.neck, 62), (build.neck, 74), (48, 77), (97 - build.neck, 74),
                (97 - build.neck, 62)], skin.shade, inside)


def _exomis(board: Board, look: Look, build: Build) -> None:
    """The worker's tunic, held on one shoulder."""
    cloth = drawn_cloth(look.tunic)
    inside = board.shape([(63, 78), (70, 80.6), (76, 84), (82, 91), (86, 101), (22, 101),
                          (34, 97), (48, 91), (57, 84)], cloth.base, cloth.line)
    board.fill([(64, 80), (70, 82), (58, 92), (44, 101), (26, 101), (38, 97), (50, 91)],
               cloth.light, inside)
    board.fill([(76, 85), (83, 93), (85, 101), (70, 101), (75, 93)], cloth.shade, inside)
    board.line([(66, 81), (64, 90), (56, 100)], cloth.shade, inside)
    board.line([(71, 82), (71, 92), (66, 101)], cloth.shade, inside)


def _pinned(board: Board, look: Look, build: Build, color: tuple[int, ...] | None = None) -> None:
    """A chiton or peplos: pinned on both shoulders, hanging in a loop between them."""
    cloth = drawn_cloth(color or look.tunic)
    x, y = build.collar
    sx, sy = build.shoulder
    neckline = [(x - 5, y), (x + 1, y + 5), (x + 8, 89.6), (49, 92), (89 - x, 89.6),
                (96 - x, y + 5), (102 - x, y)]
    inside = board.shape([(build.arm[0] - 1, 101), (build.arm[0] + 1, build.arm[1]), (sx, sy),
                          (x - 5, y), *neckline, (x - 5 + 2 * (48.5 - x + 5), y), (97 - sx, sy),
                          (96 - build.arm[0], build.arm[1]), (98 - build.arm[0], 101)],
                         cloth.base, cloth.line)
    board.fill([(sx - 8, 101), (sx - 5, sy + 6), (sx + 2, sy), (x - 4, y), (x - 1, y + 5),
                (sx + 8, 101)], cloth.light, inside)
    board.fill([(97 - sx - 4, sy), (97 - sx + 8, sy + 8), (100, 101), (90 - sx, 101)],
               cloth.shade, inside)
    for start, end in (((x - 3, y + 3), (sx + 9, 101)), ((x, y + 6), (x + 2, 101)),
                       ((98 - x, y + 3), (86 - sx, 101)), ((97 - x, y + 6), (93 - x, 101))):
        board.line([start, ((start[0] + end[0]) / 2 + 1, 92), end], cloth.shade, inside)
    if look.trim and color is None:
        hem = drawn_cloth(look.trim)
        board.line([(px, py + 1) for px, py in neckline], hem.base, inside)
        board.line([(px, py + 2) for px, py in neckline], hem.base, inside)
    for pin in (x - 6, 100 - x):
        board.grid(_PIN, _PIN_COLORS, (round(pin), round(y - 0.6)))


def _himation(board: Board, look: Look, build: Build) -> None:
    """A mantle with a woven border, thrown over the far shoulder; linen under it."""
    _pinned(board, look, build, _LINEN)
    cloth, border = drawn_cloth(look.tunic), drawn_cloth(look.trim or look.tunic)
    inside = board.shape([(66, 76), (76, 81), (87, 89), (93, 101), (40, 101), (50, 94), (60, 86)],
                         cloth.shade, cloth.line)
    board.fill([(66, 77), (75, 82), (84, 90), (80, 101), (42, 101), (52, 94), (61, 86)],
               cloth.base, inside)
    board.line([(74, 82), (72, 92), (66, 101)], cloth.shade, inside)
    board.line([(81, 87), (80, 94), (77, 101)], cloth.line, inside)
    board.fill([(64, 76), (69, 77), (67, 84), (60, 93), (50, 101), (38, 101), (50, 94), (60, 86)],
               border.base, inside)
    board.line([(69, 77), (67, 84), (60, 93), (50, 101)], border.shade, inside)


OUTFITS: dict[str, Callable[[Board, Look, Build], None]] = {
    "chiton": _pinned, "exomis": _exomis, "peplos": _pinned, "himation": _himation,
}


def paint_body(board: Board, look: Look, build: Build) -> None:
    """Everything below the chin."""
    _shoulders(board, build, drawn_skin(look.skin))
    OUTFITS[look.outfit](board, look, build)
    if look.charm:
        board.line([(41, 76), (44, 82), (48, 86)], CORD)
        board.line([(55, 76), (53, 82), (49, 86)], CORD)
        board.grid(_CHARM, _CHARM_COLORS, (47, 86))
