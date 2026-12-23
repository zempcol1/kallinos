"""Hair and beards of the people on the map, and what they wear and carry on their heads.

Everything is laid on the skull of a :class:`Mannequin` whose middle is at height ``z``.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from systems.sprites.looks import Look
from systems.sprites.mannequin import Half, Mannequin, Spot

# The hairline runs from the forehead down to the nape
_PART = (0.0, -0.56, 0.83)
_BAND = (0.0, -0.3, 0.954)      # a band is tied less steeply


def _above(front: float, up: float, z: float, slope: Spot = _PART) -> Half:
    """What lies above the hairline through a point of the forehead (from the head's middle)."""
    return (*slope, slope[1] * front + slope[2] * (z + up))


def _below(front: float, up: float, z: float, slope: Spot = _PART) -> Half:
    a, b, c, off = _above(front, up, z, slope)
    return (-a, -b, -c, -off)


def _cap(model: Mannequin, z: float, grow: float, front: float = 6.2, up: float = 3.0) -> None:
    model.bead("hair", (0, -0.7, z + 0.9), (6.6 + grow, 6.6 + grow, 6.7 + grow),
               keep=(_above(front, up, z),))


def _locks(model: Mannequin, z: float, locks: tuple[tuple[float, ...], ...]) -> None:
    """Lumps of hair at (turn, height) in degrees on the skull, with radius and lift."""
    for turn, height, radius, lift, *out in locks:
        distance = 6.2 + (out[0] if out else 0)
        t, h = math.radians(turn), math.radians(height)
        model.bead("hair", (math.sin(t) * math.cos(h) * distance,
                            -0.7 + math.cos(t) * math.cos(h) * distance,
                            z + 0.9 + math.sin(h) * distance), radius, lift)


def _band(model: Mannequin, z: float, sway: float, knot: bool) -> None:
    model.bead("band", (0, -0.5, z + 0.7), (7.3, 7.6, 7.4),
               keep=(_above(6.4, 2.2, z, _BAND), _below(6.4, 4.3, z, _BAND)))
    if knot:
        for side, drop in ((1.6, 2.0), (-1.2, 3.4)):
            model.limb("band", [(side * 0.3, -7.6, z - 0.4, 1.2),
                                (side + 0.7 * sway, -8.8, z - 0.8 - drop, 0.8)], 0.05 * side)


def _strands(model: Mannequin, z: float, strands: tuple[tuple[float, ...], ...]) -> None:
    """Locks that lie on the skull: from (turn, height) to (turn, height), in degrees."""
    for turn, height, end_turn, end_height, radius, lift in strands:
        points = []
        for share, thick, away in ((0, 0.8, 0.2), (0.45, 1, 0.9), (0.8, 0.72, 0.9), (1, 0.4, 1.4)):
            t = math.radians(turn + (end_turn - turn) * share)
            h = math.radians(height + (end_height - height) * share)
            distance = 6.3 + away
            points.append((math.sin(t) * math.cos(h) * distance,
                           -0.7 + math.cos(t) * math.cos(h) * distance,
                           z + 0.9 + math.sin(h) * distance, radius * thick))
        model.limb("hair", points, lift)


def _tips(model: Mannequin, z: float, tips: tuple[tuple[float, ...], ...]) -> None:
    """Pointed tufts that stand off from the skull at (turn, height), bent by (turn, height)."""
    for turn, height, long, bend_turn, bend_height, lift in tips:
        points = []
        for share, radius in ((0, 2.3), (0.5, 1.6), (1, 0.55)):
            t = math.radians(turn + bend_turn * share)
            h = math.radians(height + bend_height * share)
            distance = 5.8 + (long + 0.8) * share
            points.append((math.sin(t) * math.cos(h) * distance,
                           -0.7 + math.cos(t) * math.cos(h) * distance,
                           z + 0.9 + math.sin(h) * distance, radius))
        model.limb("hair", points, lift)


def _tousled(model: Mannequin, look: Look, sway: float, z: float) -> None:
    """A thick mop pushed up by the headband, its tufts standing out on all sides."""
    _cap(model, z, 0.5)
    _strands(model, z, (
        (170, 70, 176, -14, 2.4, -0.06), (150, 60, 138, -8, 2.4, 0.05),
        (-150, 60, -148, -12, 2.4, 0.07), (110, 60, 112, 0, 2.4, -0.05),
        (-110, 60, -118, -2, 2.4, 0.05), (90, 60, 84, 8, 2.4, 0.06), (-90, 62, -88, 6, 2.4, -0.04),
        (60, 60, 58, 24, 2.4, -0.05), (-50, 62, -62, 22, 2.4, 0.06), (120, 74, 26, 34, 2.4, 0.03),
        (-120, 78, -34, 32, 2.4, -0.03), (150, 80, -6, 36, 2.4, 0.08)))
    _tips(model, z, (
        (82, 14, 3.4, 10, -16, 0.02), (-84, 10, 3.2, -8, -14, 0.06), (118, -4, 3.0, 8, -14, -0.05),
        (-124, -8, 3.2, -6, -12, 0.05), (160, -14, 2.6, 4, -10, 0.0),
        (-164, -16, 2.4, -8, -10, 0.06),
        (76, 40, 3.2, 14, -8, 0.08), (-70, 38, 3.4, -16, -2, 0.1), (176, 22, 3.4, 6, -10, 0.07),
        (140, 36, 3.2, 10, 0, -0.03), (-142, 34, 3.4, -10, 4, 0.08), (30, 62, 3.0, 24, -4, 0.05),
        (-28, 66, 3.4, -40, 6, 0.1), (178, 62, 3.2, 10, -12, 0.05), (4, 46, 2.2, 30, -6, 0.1),
        (60, 80, 3.6, 40, -14, 0.08), (-90, 76, 3.0, 0, -8, 0.03),
        (-24, 40, 2.0, -24, -10, 0.04), (38, 38, 2.0, 20, -10, -0.02)))
    if look.headband:
        _band(model, z, sway, True)
    # One lock got away
    model.limb("hair", [(-0.4, 6.2, z + 6, 1.6), (-1.4, 7.5, z + 4.2, 1.2),
                        (-0.8, 7.7, z + 2.6, 0.7)], 0.16)


def _short(model: Mannequin, look: Look, sway: float, z: float) -> None:
    """Combed to one side."""
    _cap(model, z, 0.5, up=3.2)
    for i, (turn, height) in enumerate(((-30, 34), (-5, 40), (22, 42), (48, 36), (75, 24),
                                        (-60, 28), (-88, 14), (100, 8))):
        _locks(model, z, ((turn, height, 2.5, 0.05 if i % 2 else -0.04, 0.3),))
    _locks(model, z, ((180, -20, 2.6, 0, 0.2), (150, -14, 2.6, 0.05, 0.2),
                      (-150, -14, 2.6, -0.04, 0.2)))
    if look.headband:
        _band(model, z, sway, True)


def _curls(model: Mannequin, z: float, rows: tuple[tuple[int, int], ...], radius: float,
           away: float) -> None:
    """Rows of (height in degrees, count) curls around the head; the face stays free."""
    for row, (height, count) in enumerate(rows):
        for i in range(count):
            turn = 360 * (i + 0.5 * (row % 2)) / count
            front = abs((turn + 180) % 360 - 180)
            if (height < 0 and front < 105) or (height < 20 and front < 62):
                continue
            _locks(model, z, ((turn, height, radius, 0.1 if (i + row) % 2 else -0.06, away),))


def _curly(model: Mannequin, look: Look, sway: float, z: float) -> None:
    """Curls all over, wider than the face."""
    _cap(model, z, 0.6)
    _curls(model, z, ((-24, 9), (0, 12), (24, 12), (48, 9), (72, 5)), 2.1, 1.3)
    if look.headband:
        _band(model, z, sway, True)


def _cropped(model: Mannequin, look: Look, sway: float, z: float) -> None:
    """Small curls cut close to the skull."""
    _cap(model, z, 0.2, up=3.8)
    _curls(model, z, ((-22, 13), (-4, 15), (14, 15), (34, 13), (54, 10), (74, 6)), 1.6, 0.5)
    if look.headband:
        _band(model, z, sway, True)


def _receding(model: Mannequin, look: Look, sway: float, z: float) -> None:
    """A high bare forehead; what is left is combed straight back."""
    _cap(model, z, 0.3, front=3.4, up=5.8)
    _strands(model, z, (
        (62, 34, 128, 2, 2.0, 0.05), (-62, 34, -128, 2, 2.0, 0.08), (50, 56, 150, 26, 2.0, -0.05),
        (-50, 56, -150, 26, 2.0, 0.03), (20, 66, 172, 40, 2.0, 0.05),
        (-20, 66, -172, 40, 2.0, 0.09), (86, 8, 140, -20, 2.0, -0.04),
        (-86, 8, -140, -20, 2.0, 0.05), (150, 4, 172, -26, 2.2, 0.03),
        (-150, 4, -172, -26, 2.2, -0.03)))
    if look.headband:
        _band(model, z, sway, True)


def _parted(model: Mannequin, z: float) -> None:
    """Combed smoothly from a parting over the temples to the back of the head."""
    _cap(model, z, 0.5, up=4.8)
    for side in (1, -1):
        model.limb("hair", [(side * 1.0, 5.4, z + 5.4, 1.5), (side * 4.2, 4.4, z + 3.6, 1.8),
                            (side * 6.0, 1.4, z + 1.2, 2.0), (side * 5.4, -3, z + 0.4, 2.2)],
                   0.05 * side)


def _ribbon(model: Mannequin, z: float) -> None:
    """A ribbon that crosses the crown and runs down behind the ears to the nape."""
    model.bead("band", (0, -0.5, z + 1.1), (7.9, 7.9, 8.0), 0.26,
               keep=((0, 0.73, -0.684, -0.684 * z - 2.8), (0, -0.73, 0.684, 0.684 * z + 0.3)))


def _bun(model: Mannequin, look: Look, sway: float, z: float) -> None:
    """Swept up into a knot that sits high on the head."""
    _parted(model, z)
    for side in (1, -1):
        model.limb("hair", [(side * 5.2, -3.6, z - 2.4, 2.0), (side * 3.4, -5.4, z + 2, 2.2),
                            (side * 1.4, -4.6, z + 6, 2.2)], 0.05 * side)
    model.bead("hair", (0, -3.4, z + 8.6), (3.7, 3.5, 3.0), 0.04)
    model.bead("hair", (-0.8, -3.0, z + 9.8), (2.2, 2.2, 1.7), 0.14)
    if look.headband:
        _ribbon(model, z)
        model.bead("band", (0, -3.2, z + 6.9), (3.5, 3.4, 1.0))


def _knot(model: Mannequin, look: Look, sway: float, z: float) -> None:
    """Parted, in waves over the ears, and knotted low in the neck."""
    _parted(model, z)
    for side in (1, -1):
        model.limb("hair", [(side * 5.8, 2.0, z + 2, 1.8), (side * 6.5, 0.2, z - 1.2, 1.9),
                            (side * 5.6, -3.0, z - 3.2, 2.0), (side * 2, -6, z - 3.8, 2.2)],
                   0.07 * side)
    model.bead("hair", (0, -7.6, z - 3.6), (3.5, 3.0, 3.1), 0.03)
    model.bead("hair", (-0.6, -9.0, z - 3.0), (1.9, 1.9, 1.7), 0.14)
    if look.headband:
        _ribbon(model, z)


def _braid(model: Mannequin, look: Look, sway: float, z: float) -> None:
    """A girl's hair, held by a band and plaited over the right shoulder."""
    _parted(model, z)
    way = ((0.4, -6.4, -2.6), (-3.6, -5.2, -6.2), (-5.3, -0.8, -7.0), (-4.9, 3.6, -9.6),
           (-4.3 + 0.3 * sway, 5.0, -13.0), (-4.0 + 0.5 * sway, 5.2, -16.6))
    for i in range(16):                                 # strand over strand
        part, share = divmod(i / 15 * (len(way) - 1), 1)
        start, end = way[int(part)], way[min(int(part) + 1, len(way) - 1)]
        l, f, u = (a + (b - a) * share for a, b in zip(start, end))
        model.bead("hair", (l + (0.5 if i % 2 else -0.5), f, z + u), 2.0 - 0.045 * i,
                   0.12 if i % 2 else -0.1)
    if look.headband:
        _band(model, z, sway, False)
        l, f, u = way[-1]
        model.bead("band", (l, f, z + u - 0.4), (1.6, 1.6, 0.9))
        model.bead("hair", (l, f, z + u - 1.8), (1.2, 1.2, 1.4), 0.05)


def _kerchief(model: Mannequin, look: Look, sway: float, z: float) -> None:
    """All hair wrapped in a cloth, only the front waves look out."""
    _parted(model, z)
    model.bead("band", (0, -1.0, z + 1.2), (7.4, 7.3, 7.4), keep=(_above(4.4, 5.2, z),))
    model.bead("band", (0, -4.4, z - 0.4), (5.6, 5.2, 5.4), -0.05)
    for side in (1, -1):
        model.limb("band", [(side * 2.6, 1.4, z + 8.0, 0.9), (side * 4.4, -4.6, z + 5.4, 1.1),
                            (side * 2.4, -9.0, z + 0.4, 0.9)], 0.1)


def _elder(model: Mannequin, look: Look, sway: float, z: float) -> None:
    """A bald crown; long white hair at the sides and the back."""
    for side in (1, -1):
        model.limb("hair", [(side * 6.3, 0.2, z + 1.8, 1.4), (side * 6.6, -2.2, z - 1.0, 2.0),
                            (side * 5.4, -4.0, z - 5.0, 1.8)], 0.05 * side - 0.06)
    for i, turn in enumerate((110, 135, 160, 185, 210, 235, 250)):
        t = math.radians(turn)
        model.limb("hair", [(math.sin(t) * 6.4, math.cos(t) * 6.4, z + 1.8, 1.9),
                            (math.sin(t) * 6.6, math.cos(t) * 6.6 - 0.3, z - 2.4, 2.2),
                            (math.sin(t) * 5.0, math.cos(t) * 5.4 - 0.4, z - 6.8, 1.7)],
                   0.07 if i % 2 else -0.05)


HAIR: dict[str, Callable[[Mannequin, Look, float, float], None]] = {
    "short": _short, "tousled": _tousled, "curly": _curly, "cropped": _cropped,
    "receding": _receding, "elder": _elder, "bun": _bun, "knot": _knot, "braid": _braid,
    "kerchief": _kerchief,
}
HAIR_STYLES = tuple(HAIR)



# ── Beards ───────────────────────────────────────────────────────────────────
# Beads at (left, front, up from the middle of the head, radius, lift); the cheeks stay bare

_SIDES = ((4.9, 1.9, -3.6, 1.7, -0.02), (-4.9, 1.9, -3.6, 1.7, 0.04))
BEARDS: dict[str, tuple[tuple[float, float, float, float, float], ...]] = {
    "full": ((0, 4.8, -5.2, 3.2, 0.06), (2.8, 3.9, -5.0, 2.5, 0.04), (-2.8, 3.9, -5.0, 2.5, 0.1),
             (1.3, 5.2, -7.6, 2.7, 0.02), (-1.3, 5.2, -7.8, 2.7, 0.1), (0, 5.6, -10.4, 2.0, 0.04),
             (0.3, 5.8, -12.4, 1.1, 0.04), *_SIDES),
    "long": ((0, 4.7, -5.4, 2.9, 0.06), (2.9, 3.6, -4.8, 2.1, 0), (-2.9, 3.6, -4.8, 2.1, 0.08),
             (0.9, 5.2, -8.2, 2.2, -0.04), (-0.9, 5.2, -8.2, 2.2, 0.1), (0.5, 5.6, -11, 1.8, -0.04),
             (-0.5, 5.6, -11, 1.8, 0.1), (0, 5.8, -13.4, 1.5, 0.04), (0, 5.8, -15.4, 0.9, 0.04),
             *_SIDES),
    "curly": ((0.2, 5.6, -5.4, 1.8, 0.12), (2.4, 4.9, -5.0, 1.8, -0.06),
              (-2.2, 4.9, -5.0, 1.8, 0.1), (4.2, 3.4, -4.2, 1.8, 0.08),
              (-4.2, 3.4, -4.2, 1.8, -0.04), (1.2, 5.2, -7.4, 1.8, -0.04),
              (-1.2, 5.2, -7.4, 1.8, 0.12), (3.4, 4, -6.6, 1.7, 0.06), (-3.4, 4, -6.6, 1.7, 0.02),
              *_SIDES),
    "short": ((0, 5.2, -5.9, 1.9, 0.02), (2.5, 4.4, -5.4, 1.8, 0.0), (-2.5, 4.4, -5.4, 1.8, 0.06),
              *_SIDES),
}


def beard(model: Mannequin, cut: str, z: float) -> None:
    """A beard in one of the ``BEARDS``, with its moustache."""
    for l, f, u, radius, lift in BEARDS.get(cut, BEARDS["full"]):
        model.bead("hair", (l, f, z + u), radius, lift)
    thick = 0.8 if cut == "short" else 1.0
    for side in (1, -1):
        model.limb("hair", [(side * 0.4, 7.2, z - 3.5, thick), (side * 3.0, 6.0, z - 4.9, 0.9)],
                   0.2)


# ── Worn and carried ─────────────────────────────────────────────────────────

def wreath(model: Mannequin, z: float) -> None:
    """Laurel leaves around the head, pointing to the forehead."""
    for i in range(18):
        turn = 2 * math.pi * i / 18
        l, f = math.sin(turn) * 6.9, math.cos(turn) * 7.0
        model.bead("leaf", (l, f, z + 3.2 + 0.18 * f + (0.7 if i % 2 else -0.4)),
                   (1.5, 1.5, 1.0), 0.12 if i % 2 else -0.08)


def hydria(model: Mannequin, z: float) -> None:
    """A jar of water on a cloth ring: two handles to lift it, one behind to pour."""
    model.bead("pad", (0, 0, z + 7.4), (4.0, 4.0, 1.4))
    model.limb("jar", [(0, 0, z + 9, 2.4), (0, 0, z + 10.6, 3.2), (0, 0, z + 12.4, 4.7),
                       (0, 0, z + 14.2, 5.5), (0, 0, z + 15.4, 5.0)])
    model.limb("jar", [(0, 0, z + 18, 1.9), (0, 0, z + 22, 1.7)], 0.03)
    model.bead("glaze", (0, 0, z + 14.6), (5.8, 5.8, 5.6), 0.1,
               keep=((0, 0, 1, z + 16.0), (0, 0, -1, -z - 17.2)))
    model.bead("glaze", (0, 0, z + 23), (3.0, 3.0, 0.9), 0.1)
    for side in (1, -1):
        model.limb("jar", [(side * 4.6, 0, z + 12.4, 0.8), (side * 7.2, 0, z + 14, 0.8),
                           (side * 5.2, 0, z + 15.6, 0.8)], 0.08)
    model.limb("jar", [(0, -4, z + 16.4, 0.8), (0, -5.4, z + 20, 0.8), (0, -2, z + 22.4, 0.8)])
