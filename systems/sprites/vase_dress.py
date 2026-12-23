"""Neck, shoulders and clothes for the red-figure portraits."""

from __future__ import annotations

from collections.abc import Callable

from systems.sprites.looks import Look
from systems.sprites.vase_brush import (CLAY, CLAY_PALE, CREAM, GOLD, HONEY, INK, RED, Points, Vase,
                                        curve)

_NECK_BACK = ((37, 54), (37, 68), (35.6, 78))
_NECK_FRONT = ((56.6, 82.4), (55, 76), (56.4, 66))


def _shoulders(vase: Vase) -> None:
    """The bare neck and shoulders under the clothes."""
    vase.fill(curve([*_NECK_BACK, (29, 84.4), (19, 87.6), (12, 91.6), (8, 100), (8, 100), (86, 100),
                     (86, 100), (81, 91.6), (74, 87.8), (65, 86), *_NECK_FRONT]), CLAY)
    vase.line(curve([(50.4, 73), (49.4, 79), (47, 84.6)]), (0.8, 1.2, 0.8), HONEY)


def _collarbone(vase: Vase) -> None:
    vase.line(curve([(39, 88.4), (34, 87.4), (28, 88.4), (22, 91)]), (0.9, 1.5, 0.8), INK)


def _folds(vase: Vase, *folds: Points) -> None:
    for fold in folds:
        vase.line(curve(fold), (0.8, 1.3, 1.3), INK)


def _pin(vase: Vase, x: float, y: float) -> None:
    vase.dot((x, y), 4.8, INK)
    vase.dot((x, y), 3, GOLD)


def _exomis(vase: Vase, look: Look) -> None:
    """Pinned on one shoulder, the other one bare."""
    _shoulders(vase)
    _collarbone(vase)
    vase.fill(curve([(58.6, 83.6), (65, 86), (74, 87.8), (81, 91.6), (86, 100), (86, 100),
                     (40, 100), (40, 100), (50, 94), (56, 88), (58.6, 83.6)]), CLAY_PALE)
    vase.line(curve([(58.4, 82.6), (56, 88), (50, 94), (39, 100)]), 1.6, INK)
    vase.line(curve([(60.4, 85.6), (57.8, 90.4), (52, 96), (45, 101)]), 1.7, RED)
    _folds(vase, ((65, 89), (62.6, 93), (57.6, 99)), ((66, 89), (65.4, 94), (63, 99)),
           ((67, 89), (69, 94), (69, 99)), ((69, 89), (74.4, 93), (77, 99)))
    _pin(vase, 66, 87.6)


def _himation(vase: Vase, look: Look) -> None:
    """A mantle round both shoulders, its border drawn across the chest."""
    vase.fill(curve([(35, 74), (28, 79), (17, 83.6), (9, 89), (4, 100), (4, 100), (92, 100),
                     (92, 100), (87, 91), (79, 86.4), (68, 84), (58, 80)]), CLAY_PALE)
    _folds(vase, ((30, 79), (27, 86), (30, 92), (40, 98)),
           ((24, 81.6), (19, 88), (21, 95), (27, 100)), ((16, 85), (11, 92), (12, 100)),
           ((74, 86), (80, 92), (80, 100)),
           ((80, 88), (86, 94), (87, 100)))
    border = curve([(34, 77), (33, 84), (39, 91), (50, 96), (62, 98)])
    vase.fill([*border, (70, 84), (56, 74)], CLAY)
    vase.line(border, 5.4, INK)
    vase.line(border, 3.6, RED)


def _peplos(vase: Vase, look: Look) -> None:
    """Pinned on both shoulders over a deep fold, with a woven border."""
    _shoulders(vase)
    neckline = [(30, 84.6), (36, 91), (46, 95.4), (56, 92.4), (63.4, 85.8)]
    vase.fill(curve([*neckline, neckline[-1], (74, 87.8), (81, 91.6), (86, 100), (86, 100),
                     (8, 100), (8, 100), (12, 91.6), (19, 87.6), neckline[0]]), CLAY_PALE)
    _folds(vase, ((24, 88), (22, 93), (24, 99)), ((21, 89), (16, 93), (14, 99)),
           ((69, 89), (72, 94), (71, 99)), ((72, 89), (78, 93), (80, 99)))
    vase.line(curve(neckline), 5, INK)
    vase.line(curve(neckline), 3.4, RED)
    for spot in curve(neckline, 6)[2:-1:2]:
        vase.speck(spot, CREAM)
    _pin(vase, 26, 86.4)
    _pin(vase, 68, 87)


def _chiton(vase: Vase, look: Look) -> None:
    """Fine linen in many small folds, buttoned along the shoulders."""
    _shoulders(vase)
    neckline = [(32, 83.6), (39, 88), (47, 89.6), (55, 88), (61, 84.6)]
    vase.fill(curve([*neckline, neckline[-1], (74, 87.8), (81, 91.6), (86, 100), (86, 100),
                     (8, 100), (8, 100), (12, 91.6), (19, 87.6), neckline[0]]), CLAY_PALE)
    for top, bend, end in (((20, 90), 16, 14), ((26, 90), 24, 25), ((30, 89.6), 32, 31),
                           ((35, 91), 38, 39), ((42, 92.4), 43, 41), ((49, 92.6), 48, 50),
                           ((56, 91.6), 55, 53), ((62, 90), 60, 61), ((66, 90), 68, 67),
                           ((71, 90), 75, 77)):
        vase.hair_line(curve([top, (bend, 94.6), (end, 100)]), INK)
    vase.line(curve(neckline), 2.6, INK)
    vase.line(curve(neckline), 1.3, RED)
    _pin(vase, 25, 86.4)
    _pin(vase, 69, 87)


OUTFITS: dict[str, Callable[[Vase, Look], None]] = {
    "chiton": _chiton, "exomis": _exomis, "peplos": _peplos, "himation": _himation,
}


def paint_body(vase: Vase, look: Look) -> None:
    """Neck, shoulders and the person's clothes."""
    OUTFITS.get(look.outfit, _chiton)(vase, look)


def paint_charm(vase: Vase) -> None:
    """A golden charm on a cord round the neck."""
    vase.hair_line(curve([(35.8, 78.6), (38, 86), (42.6, 91.6)]), INK)
    vase.hair_line(curve([(54.8, 80), (51, 87), (44.6, 91.6)]), INK)
    vase.dot((43.6, 93), 4.8, INK)
    vase.dot((43.6, 93), 3, GOLD)


def paint_earring(vase: Vase) -> None:
    """A golden disc with a drop; drawn in the head's place."""
    vase.dot((39, 58.6), 4.4, INK)
    vase.dot((39, 58.6), 2.8, GOLD)
    vase.line([(39, 60), (39, 64)], (1, 2.4), GOLD)
