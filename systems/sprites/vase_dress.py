"""Neck, shoulders and clothes for the red-figure portraits."""

from __future__ import annotations

from collections.abc import Callable

from systems.sprites.looks import Look
from systems.sprites.vase_brush import (CLAY, CLAY_PALE, CREAM, GOLD, HONEY, INK, RED, Point,
                                        Points, Vase, curve)


def _shoulders(vase: Vase, slim: float) -> None:
    """The bare neck and shoulders under the clothes."""
    vase.fill(curve([(37 + slim, 54), (37 + slim, 68), (35.6 + slim, 78), (29, 84.4), (19, 87.6),
                     (12, 91.6), (8, 100), (8, 100), (86, 100), (86, 100), (81, 91.6), (74, 87.8),
                     (65, 86), (57 - slim * 0.6, 82.4), (55 - slim, 76), (56.4 - slim, 66)]), CLAY)
    vase.line(curve([(50 - slim, 77), (49 - slim, 81), (47, 85.4)]), (0.8, 1.2, 0.8), HONEY)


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
    _collarbone(vase)
    vase.fill(curve([(58.6, 83.6), (65, 86), (74, 87.8), (81, 91.6), (86, 100), (86, 100),
                     (40, 100), (40, 100), (50, 94), (56, 88), (58.6, 83.6)]), CLAY_PALE)
    vase.line(curve([(58.4, 82.6), (56, 88), (50, 94), (39, 100)]), 1.6, INK)
    vase.line(curve([(60.4, 85.6), (57.8, 90.4), (52, 96), (45, 101)]), 1.7, RED)
    _folds(vase, ((65, 89), (62.6, 93), (57.6, 99)), ((66, 89), (65.4, 94), (63, 99)),
           ((67, 89), (69, 94), (69, 99)), ((69, 89), (74.4, 93), (77, 99)))
    _pin(vase, 66, 87.6)


def _himation(vase: Vase, look: Look) -> None:
    """A heavy mantle over one shoulder; the other one and the chest stay bare."""
    _collarbone(vase)
    edge = curve([(56, 77), (55, 84), (48, 91), (37, 96), (25, 101)])
    vase.fill([*edge, *curve([(92, 101), (88, 92), (80, 86), (69, 82.4), (56, 77)])], CLAY_PALE)
    _folds(vase, ((62, 82), (62.6, 88), (56, 95), (45, 101)),
           ((67, 83), (69, 90), (65, 96), (58, 101)),
           ((73, 85), (77, 91), (75, 97), (71, 101)), ((80, 87), (85, 93), (84, 101)))
    vase.line(edge, 5.6, INK)
    vase.line(edge, 3.8, RED)


_DRAPE = ((24, 86.4), (33, 88.6), (41, 91.6), (47, 94.2), (47, 94.2), (53, 91.8), (61, 88.8),
          (69, 87))
_SLEEVES = (((22, 88), (18, 92.6), (17, 100)), ((20, 88), (14.4, 92.6), (12, 100)),
            ((71, 88), (75, 92.6), (76, 100)), ((73, 88), (79, 92.6), (81.4, 100)))


def _pinned(vase: Vase, width: float, *folds: Points) -> list[Point]:
    """Cloth hung between two shoulder pins: it sags to a shallow point, and so do its folds.

    Returns the upper edge, bordered ``width`` pixels wide.
    """
    edge = curve(_DRAPE)
    vase.fill([*edge, *curve([(69, 87), (75, 88.2), (81, 91.6), (86, 101)]),
               *curve([(8, 101), (12, 91.6), (18, 88), (24, 86.4)])], CLAY_PALE)
    _folds(vase, *folds)
    vase.line(edge, width + 1.8, INK)
    vase.line(edge, width, RED)
    return edge


def _peplos(vase: Vase, look: Look) -> None:
    """Heavy wool, pinned on both shoulders, with a woven border."""
    edge = _pinned(vase, 3.4, *_SLEEVES)
    for spot in edge[2:-1:4]:
        vase.speck(spot, CREAM)
    _pin(vase, 24, 86.6)
    _pin(vase, 69, 87)


def _chiton(vase: Vase, look: Look) -> None:
    """Fine linen in many small folds, buttoned along the shoulders."""
    _pinned(vase, 1.4, *_SLEEVES, ((26, 90), (34, 93.6), (42, 99)), ((25, 91), (30, 95), (34, 100)),
            ((67, 90), (60, 93.6), (52, 99)), ((68, 91), (64, 95), (60, 100)))
    for x, y in ((24, 86.6), (17.6, 88.6), (69, 87), (75.6, 89)):
        _pin(vase, x, y)


OUTFITS: dict[str, Callable[[Vase, Look], None]] = {
    "chiton": _chiton, "exomis": _exomis, "peplos": _peplos, "himation": _himation,
}


def paint_body(vase: Vase, look: Look, slim: float) -> None:
    """Neck, shoulders and the person's clothes; ``slim`` narrows the neck on both sides."""
    _shoulders(vase, slim)
    OUTFITS.get(look.outfit, _chiton)(vase, look)


def paint_charm(vase: Vase) -> None:
    """A golden charm on a cord round the neck."""
    vase.hair_line(curve([(37, 79.6), (38.6, 86.4), (42.6, 91.6)]), INK)
    vase.hair_line(curve([(53.4, 81), (50.4, 87), (44.6, 91.6)]), INK)
    vase.dot((43.6, 93), 4.8, INK)
    vase.dot((43.6, 93), 3, GOLD)


def paint_earring(vase: Vase) -> None:
    """A golden disc with a drop; drawn in the head's place."""
    vase.dot((39, 58.6), 4.4, INK)
    vase.dot((39, 58.6), 2.8, GOLD)
    vase.line([(39, 60), (39, 64)], (1, 2.4), GOLD)
