"""Neck, shoulders and clothes of the portraits, in the colors the person wears on the map."""

from __future__ import annotations

from collections.abc import Callable

from systems.sprites.looks import Look
from systems.sprites.pixel_art import Color, lerp
from systems.sprites.portrait_brush import INK, Point, Points, Vase, curve
from systems.sprites.portrait_paints import GOLD, LINEN, WOOD, WOOD_LIGHT, Paints

_BOTTOM = 116           # below the picture, however the shoulders are raised or tilted
_POINTED = ((24, 86.4), (33, 88.6), (41, 91.6), (47, 94.2), (47, 94.2), (53, 91.8), (61, 88.8),
            (69, 87))                       # the neckline of heavy wool
_ROUND = ((24, 86.4), (31, 89.6), (38.6, 92), (47, 92.8), (55, 92), (62.4, 89.8), (69, 87))
_SLEEVES = (((22, 88), (18, 92.6), (17, 100), (17, _BOTTOM)),
            ((20, 88), (14.4, 92.6), (12, 100), (11, _BOTTOM)),
            ((71, 88), (75, 92.6), (76, 100), (76, _BOTTOM)),
            ((73, 88), (79, 92.6), (81.4, 100), (82, _BOTTOM)))


def _shoulders(vase: Vase, colors: Paints, slim: float) -> None:
    """The bare neck and shoulders under the clothes."""
    vase.fill(curve([(42, 50), (38 + slim * 0.5, 58), (37 + slim, 68), (35.6 + slim, 78),
                     (29, 84.4), (19, 87.6), (12, 91.6), (8, 100), (7, _BOTTOM), (7, _BOTTOM),
                     (87, _BOTTOM),
                     (87, _BOTTOM), (86, 100), (81, 91.6), (74, 87.8), (65, 86),
                     (57 - slim * 0.6, 82.4), (55 - slim, 76), (56.4 - slim, 60)]), colors.skin)
    vase.line(curve([(50 - slim, 77), (49 - slim, 81), (47, 85.4)]), (0.8, 1.2, 0.8),
              colors.muscle)


def _folds(vase: Vase, color: Color, *folds: Points) -> None:
    for fold in folds:
        vase.line(curve(fold), (0.8, 1.3, 1.3), color)


def _pin(vase: Vase, x: float, y: float) -> None:
    vase.dot((x, y), 4.8, INK)
    vase.dot((x, y), 3, GOLD)


def _hem(vase: Vase, edge: Points, width: float, colors: Paints) -> None:
    """The woven border along an edge."""
    vase.line(edge, width + 1.8, INK)
    vase.line(edge, width, colors.border)


def _exomis(vase: Vase, colors: Paints, look: Look) -> None:
    """Pinned on one shoulder, the other one bare."""
    vase.line(curve([(39, 88.4), (34, 87.4), (28, 88.4), (22, 91)]), (0.9, 1.5, 0.8), INK)
    vase.fill(curve([(58, 82.6), (65, 85.6), (74, 87.4), (81, 91.4), (86, 100), (87, _BOTTOM),
                     (87, _BOTTOM), (16, _BOTTOM), (16, _BOTTOM), (33, 102), (48, 93.6),
                     (55.6, 87.6), (58, 82.6)]), colors.cloth)
    _hem(vase, curve([(58, 82.4), (55.6, 87.6), (48, 93.6), (33, 102), (18, 112)]), 1.6, colors)
    _folds(vase, INK, ((65, 89), (60, 94), (52, 99.6), (38, 110)),
           ((66, 89), (64.4, 95), (60, 101), (54, 112)),
           ((69, 89), (74.4, 93), (78, 99), (79, 112)))
    _folds(vase, colors.crease, ((64, 88.6), (57, 93), (47, 98.6), (34, 107)),
           ((67, 89), (69.4, 95), (69.6, 101), (68, 112)))
    _pin(vase, 66, 87.2)


def _himation(vase: Vase, colors: Paints, look: Look) -> None:
    """A heavy mantle over one shoulder and a fine linen chiton."""
    crease = lerp(LINEN, INK, 0.45)
    neck = curve([(26, 84.6), (34, 87.6), (42, 90.6), (50, 90), (58, 84)])
    vase.fill([*neck, *curve([(66, 84), (88, 100), (88, _BOTTOM)]),
               *curve([(6, _BOTTOM), (8, 100), (12, 91.6), (18, 87.4), (26, 84.6)])], LINEN)
    _folds(vase, crease, ((24, 87), (21, 93), (21, 100), (20, 112)),
           ((21, 88), (15.6, 93), (13.6, 101), (13, 112)),
           ((28, 88), (28, 94), (31, 102), (32, 112)), ((34, 90), (36, 96), (38, 104)))
    vase.line(neck, 1.4, INK)
    _pin(vase, 25, 85.6)
    _pin(vase, 18.6, 88)
    edge = curve([(55, 74), (56.4, 82), (51, 90), (40, 97.6), (26, 104), (6, 111)])
    vase.fill([*edge, (6, _BOTTOM), (94, _BOTTOM),
               *curve([(94, _BOTTOM), (91, 98), (87, 90), (79, 84.6), (68, 80.6), (55, 74)])],
              colors.cloth)
    _folds(vase, INK, ((62, 80), (64, 88), (58, 96), (46, 104), (30, 112)),
           ((69, 82), (72, 91), (68, 100), (60, 112)), ((78, 85.4), (83, 93), (82, 102), (78, 112)))
    _folds(vase, colors.crease, ((65.6, 81), (68.6, 90), (63, 98), (52, 107)),
           ((74, 83.6), (78, 92), (76, 101), (71, 112)))
    _hem(vase, edge, 4.6, colors)


def _pinned(vase: Vase, colors: Paints, neckline: Points, width: float) -> list[Point]:
    """Cloth hung between two shoulder pins; returns its edge, bordered ``width`` pixels wide."""
    edge = curve(neckline)
    vase.fill([*edge, *curve([(69, 87), (75, 88.2), (81, 91.6), (86, 101), (87, _BOTTOM)]),
               *curve([(7, _BOTTOM), (8, 101), (12, 91.6), (18, 88), (24, 86.4)])], colors.cloth)
    _folds(vase, INK, *_SLEEVES)
    _hem(vase, edge, width, colors)
    return edge


def _peplos(vase: Vase, colors: Paints, look: Look) -> None:
    """Heavy wool, pinned on both shoulders, with a broad woven border."""
    edge = _pinned(vase, colors, _POINTED, 3.4)
    for spot in edge[2:-1:4]:
        vase.speck(spot, colors.dots)
    _folds(vase, colors.crease, ((28, 91), (33, 96), (40, 103)), ((65, 91), (60, 96), (53, 103)))
    _pin(vase, 24, 86.6)
    _pin(vase, 69, 87)


def _chiton(vase: Vase, colors: Paints, look: Look) -> None:
    """Fine cloth in many small folds, buttoned along the shoulders."""
    edge = _pinned(vase, colors, _ROUND, 1.8)
    _folds(vase, INK, ((26, 90), (34, 93.6), (42, 99), (45, 106)),
           ((67, 90), (60, 93.6), (52, 99), (49, 106)))
    _folds(vase, colors.crease, ((25, 91), (30, 95), (34, 101), (36, 112)),
           ((68, 91), (64, 95), (60, 101), (58, 112)), ((23, 91), (24, 98), (25, 112)),
           ((70, 91), (69, 98), (68, 112)))
    _hem(vase, edge, 1.8, colors)
    for x, y in ((24, 86.6), (17.6, 88.6), (69, 87), (75.6, 89)):
        _pin(vase, x, y)


OUTFITS: dict[str, Callable[[Vase, Paints, Look], None]] = {
    "chiton": _chiton, "exomis": _exomis, "peplos": _peplos, "himation": _himation,
}


def paint_body(vase: Vase, colors: Paints, look: Look, slim: float) -> None:
    """Neck, shoulders and the person's clothes; ``slim`` narrows the neck on both sides."""
    _shoulders(vase, colors, slim)
    OUTFITS.get(look.outfit, _chiton)(vase, colors, look)
    if look.charm:
        _charm(vase)


def _charm(vase: Vase) -> None:
    """A little charm of olive wood on a cord round the neck."""
    vase.hair_line(curve([(37, 79.6), (38.6, 86.4), (42.6, 91.6)]), INK)
    vase.hair_line(curve([(53.4, 81), (50.4, 87), (44.6, 91.6)]), INK)
    vase.dot((43.6, 93), 5, INK)
    vase.dot((43.6, 93), 3.2, WOOD_LIGHT)


def paint_earring(vase: Vase) -> None:
    """A golden disc with a drop; drawn in the head's place."""
    vase.dot((39, 58.6), 4.4, INK)
    vase.dot((39, 58.6), 2.8, GOLD)
    vase.line([(39, 60), (39, 64)], (1, 2.4), GOLD)


_SLEEVE_TOP = ((58, 90), (66, 86.4), (73, 85.4), (79.4, 87))


def paint_staff(vase: Vase, colors: Paints) -> None:
    """A walking staff and the hand that reaches out of the mantle to hold it."""
    staff = curve([(86.6, 47), (87.4, 60), (86.4, 78), (87, _BOTTOM)])
    vase.line(staff, 5, INK)
    vase.line(staff, 3.2, WOOD)
    vase.hair_line(staff[2:], WOOD_LIGHT)
    vase.dot((86.6, 47), 7, INK)
    vase.dot((86.6, 47), 5, WOOD_LIGHT)
    palm = curve([(77, 90), (80, 86.6), (86, 85.4), (91.6, 87.6), (92, 93), (89.4, 97), (82, 97.6),
                  (77, 95), (77, 90)])
    hand = vase.area(palm)
    vase.paint(vase.stroke(palm, 1.8), INK)
    vase.paint(hand, colors.skin)
    for y in (89.2, 91.8, 94.4):
        vase.hair_line(curve([(84.6, y), (88, y - 0.4), (91.4, y + 0.4)]), INK)
    cuff = [(79.4, 87), (81.4, 92), (80, 100), (78, _BOTTOM)]
    vase.fill([*curve(_SLEEVE_TOP), *curve(cuff), (50, _BOTTOM)], colors.cloth)
    vase.line(curve(_SLEEVE_TOP), 1.3, INK)
    _hem(vase, curve(cuff), 1.6, colors)
    _folds(vase, INK, ((75, 88.6), (69.4, 94), (66, 101), (64, 112)),
           ((77, 95), (74, 101), (73, 112)))
    _folds(vase, colors.crease, ((70, 88), (64, 93), (60, 100), (57, 110)))
