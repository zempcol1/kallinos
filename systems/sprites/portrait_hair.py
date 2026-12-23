"""Hair and headdresses of the portraits, in the shape and color of the map figures.

Hair is one flat mass in the person's own color, parted from the glaze behind it by a light
line. Fine lines of glaze and a few lighter hairs show how the locks lie.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from systems.sprites.looks import Look
from systems.sprites.pixel_art import lerp
from systems.sprites.portrait_brush import (INK, Point, Points, Vase, beside, curve, rim, solid,
                                            wavy)
from systems.sprites.portrait_paints import LEAF, LEAF_LIGHT, Paints

Lock = tuple[Sequence[Point], Sequence[float]]


def hair_mass(vase: Vase, colors: Paints, outline: Points,
              locks: Sequence[Lock] = ()) -> np.ndarray:
    """Lay down a body of hair; every lock shows its lower edge and a lighter hair."""
    cover = vase.area(outline)
    flows = [(curve(points, 12), widths) for points, widths in locks]
    for flow, widths in flows:
        cover = np.maximum(cover, vase.stroke(flow, widths))
    mask = solid(cover >= 0.5)
    vase.rgb[rim(mask)] = colors.hair_edge
    vase.rgb[mask] = colors.hair
    for flow, widths in flows:
        count = len(flow)
        half = np.interp(np.linspace(0, 1, count), np.linspace(0, 1, len(widths)), widths) / 2
        vase.hair_line(beside(flow, *(half * 0.9))[count // 5:], colors.lock, mask)
        vase.hair_line(beside(flow, *(-half * 0.2))[count // 4:-count // 5], colors.shine, mask)
    return mask


# ── Styles ───────────────────────────────────────────────────────────────────

_LOCK = (8, 10, 7.4, 0.9)
_MOP = (                                # shaggy locks, falling from the crown and flipping out
    (((42, 46), (38, 55), (34.6, 61), (28.6, 63.6)), _LOCK),
    (((40, 38), (33, 47), (27.6, 54), (20.4, 56)), _LOCK),
    (((38, 30), (28.6, 38), (22.4, 45.6), (14.6, 46.6)), _LOCK),
    (((38, 22), (26, 28.4), (19, 35.4), (11.4, 35.4)), _LOCK),
    (((38, 16), (26, 18.6), (18.6, 25), (11.6, 23.6)), _LOCK),
    (((42, 12), (30, 10.6), (22, 14.6), (15.4, 12.8)), _LOCK),
    (((46, 14), (42, 8), (36.6, 5), (30, 5.4)), _LOCK),
    (((42, 16), (48, 8.4), (55, 5), (62.4, 6.6)), _LOCK),
    (((42, 16), (55, 11), (64, 13.4), (72.4, 21)), _LOCK),
)
_MOP_CAP = ((67, 24), (64.6, 18), (57, 12), (46, 8), (34, 10), (25, 17), (20, 28), (21, 40),
            (27, 50), (34, 56), (39.4, 54), (40.4, 46), (43.4, 38.6), (48, 32), (57, 27), (67, 25))
_MOP_SIDE = (                           # these hang over the band
    ((51, 22), (48.6, 29), (49.6, 35), (53.6, 39.6)), ((47, 22), (44.6, 32), (45, 40), (49, 46)),
    ((43, 23), (39.6, 33), (41.6, 43), (45, 51)),
)


def _tousled(vase: Vase, colors: Paints, look: Look) -> None:
    """A thick mop, held out of the eyes by a band that vanishes under it."""
    if look.headband:
        for end in (((30, 52), (22, 57.4), (17, 62), (11, 62)),
                    ((32, 54), (26, 61), (23.6, 66), (18.6, 69.6))):
            vase.line(curve(end), (2.4, 3.4, 4.2), colors.band)
            vase.hair_line(curve([(x, y - 1) for x, y in end]), colors.band_light)
    hair_mass(vase, colors, curve(_MOP_CAP), _MOP)
    if look.headband:
        _strip(vase, colors, ((67.8, 25.8), (60, 29), (52, 31.6), (44, 33)))
    for lock in _MOP_SIDE:
        way = curve(lock)
        vase.line(beside(way, -0.7), (8, 7, 5, 1.4), INK)
        vase.line(way, (8, 7, 4.6, 0.9), colors.hair)
        vase.hair_line(beside(way, 0.8)[4:-8], colors.shine)


_COMBED = (                             # from the crown to the brow, then down to the nape
    (((38, 14), (28, 17), (22, 25), (19, 34.6)), _LOCK),
    (((36, 20), (28, 28), (24, 37), (21.6, 44.6)), _LOCK),
    (((36, 28), (31, 38), (28.6, 46), (26, 53.4)), _LOCK),
    (((38, 36), (35.6, 46), (34, 54), (31.4, 60.6)), _LOCK),
    (((36, 27), (41.4, 35), (44, 41), (46, 48)), _LOCK),
    (((38, 23), (45, 28), (49.4, 32), (51.4, 38.6)), _LOCK),
    (((38, 19), (48, 21), (54.4, 25), (57, 32)), _LOCK),
    (((38, 17), (51, 16.4), (59.4, 20.4), (62.8, 28.6)), _LOCK),
    (((38, 15.4), (52, 13.6), (63, 16.8), (68.2, 25.6)), _LOCK),
)
_BOWL = ((66.6, 23), (64, 17.6), (56, 13), (45, 11), (34, 12.6), (26, 19), (22, 30), (25, 42),
         (30, 52), (36, 57), (39, 54), (41, 46), (46, 38), (54, 30.4), (61, 26), (66.6, 24))


def _short(vase: Vase, colors: Paints, look: Look) -> None:
    """Neat hair, combed forward from the crown and cut in steps down to the nape."""
    hair_mass(vase, colors, curve(_BOWL), _COMBED)


_CURL_RINGS = (                         # from the forehead round to the nape
    ((62.6, 20.6), (56.6, 23.4), (50.8, 27.4), (46.6, 33.4), (44.6, 40.4)),
    ((60, 14), (53, 17), (46.4, 21), (41, 27), (38, 34), (36.4, 41)),
    ((54, 9.6), (47.4, 12), (41, 16), (36, 22), (31.6, 29), (29.4, 36.6), (29.8, 44.4), (32, 52)),
    ((45.6, 5.8), (38, 8), (31.8, 12.4), (27, 18.6), (24.4, 25.4), (22.4, 33.6), (22.6, 42),
     (25.4, 50), (29.6, 57.4), (35.4, 61.6)),
)


_CROPPED_RINGS = (                      # close to the skull, high over the forehead
    ((63, 21), (57.6, 22), (52.4, 25.6), (49, 31), (46.8, 37), (45.6, 43)),
    ((59.4, 15.4), (53.4, 17), (47.6, 20), (43.4, 25), (41, 31), (39.6, 37.4), (39, 43.6)),
    ((52, 11.4), (46, 13.2), (40.4, 16.6), (36.4, 21.6), (34, 27.6), (32.6, 34), (32.4, 40.4),
     (33.4, 46.8), (35.4, 52.6)),
    ((44, 9.6), (38, 11.4), (32.6, 15), (28.8, 20), (26.6, 26), (25.8, 32.4), (26.2, 39),
     (27.4, 45.4), (29.8, 51.4), (33, 57)),
)


def curls(vase: Vase, colors: Paints, rings: Sequence[Points], radius: float,
          filling: Points) -> None:
    """Coiled curls in rows over a body of hair, some of them bleached."""
    spots = [spot for ring in rings for spot in ring]
    cover = vase.area(filling)
    for spot in spots:
        cover = np.maximum(cover, vase.stroke([spot, spot], radius * 2))
    mask = cover >= 0.5
    vase.rgb[rim(mask)] = colors.hair_edge
    vase.rgb[mask] = colors.hair
    bleached = lerp(colors.hair, colors.shine, 0.45)
    steps = round(radius * 3.2) if radius > 4 else 13
    for i, (x, y) in enumerate(reversed(spots)):
        vase.dot((x, y), radius * 2 - 0.6, bleached if i % 3 == 1 else colors.hair)
        turn = i * 2.4
        spiral = [(x + math.cos(turn + a * 0.5) * (radius - 0.4) * (1 - a / steps),
                   y + math.sin(turn + a * 0.5) * (radius - 0.4) * (1 - a / steps))
                  for a in range(steps)]
        vase.hair_line(spiral, colors.lock, mask)


def _curly(vase: Vase, colors: Paints, look: Look) -> None:
    """Thick curls that stand off all around the head."""
    curls(vase, colors, _CURL_RINGS, 4.7, ((60, 18), (48, 8.6), (36, 11), (27, 26), (26, 40),
                                           (31, 55), (38, 50), (45, 36)))


def _cropped(vase: Vase, colors: Paints, look: Look) -> None:
    """Small curls cut close to the skull."""
    curls(vase, colors, _CROPPED_RINGS, 3.6, ((60, 20), (48, 13), (36, 16), (30, 26), (29, 40),
                                              (34, 54), (39, 48), (46, 36)))


def _receding(vase: Vase, colors: Paints, look: Look) -> None:
    """Thin over the forehead, combed straight back and cut at the nape."""
    strands = (6, 7.4, 6.4, 0.8)
    hair_mass(vase, colors, curve((
        (54.6, 13), (48, 10.6), (39, 10.8), (30, 15.4), (24.4, 24), (22.6, 35), (24, 46),
        (28, 54), (34, 58), (39, 55), (41.6, 48), (44.6, 42.4), (48.4, 38), (49.6, 32),
        (47, 27), (48, 21), (52, 17), (54.6, 13))), (
        (((53, 14.4), (43, 13.4), (32, 17.6), (24.4, 27)), strands),
        (((49, 19.6), (39.6, 20), (30, 26), (22, 37)), strands),
        (((46.6, 25.6), (38, 28), (29.6, 36), (22.6, 46.4)), strands),
        (((47.6, 31.6), (40, 35.4), (32, 44), (25.4, 54.6)), strands),
        (((47.6, 36), (42, 41.6), (36.6, 50), (30, 60.4)), strands),
    ))


def _elder(vase: Vase, colors: Paints, look: Look) -> None:
    """A bald crown; long white hair hangs from the temples to the shoulders."""
    falling = (6, 9, 9, 8.4, 7, 4.6, 0.8)
    hair_mass(vase, colors, curve(((50, 28), (40, 23), (29, 24.6), (23, 33), (24, 46), (32, 54),
                               (44, 46), (49, 36), (50, 28))), (
        (((38, 28), (29, 32), (23, 41), (22, 52), (20.4, 62), (16, 69), (11.4, 70.6)), falling),
        (((41, 30), (32, 36), (27, 46), (26.4, 57), (24.6, 68), (19.6, 76), (15, 78)), falling),
        (((43, 32), (36, 41), (32.4, 52), (32, 63), (30, 74), (25, 82), (20.6, 84.4)), falling),
        (((45, 34), (40, 43), (37.6, 54), (37.4, 65), (36, 76), (32, 85), (28, 88.6)), falling),
        (((47, 36), (45.6, 43), (46.6, 49)), (4, 5, 3)),
    ))


def _bun(vase: Vase, colors: Paints, look: Look) -> None:
    """Hair combed up in waves and wound into a knot high at the back."""
    knot = hair_mass(vase, colors, curve(((29, 11.6), (20.6, 8.4), (12.6, 11), (8.4, 18.4),
                                          (10, 27), (16.6, 32), (25, 31), (31, 24), (31.4, 17),
                                          (29, 11.6))))
    for reach in (1.6, 4.4, 7.2):       # wound round
        vase.hair_line(curve([(26 - reach * 0.3, 17 - reach * 0.6),
                              (20.6 - reach * 0.7, 16.6 - reach), (18 - reach, 20.4),
                              (19.4 - reach * 0.8, 24 + reach * 0.5),
                              (24, 25.6 + reach * 0.7)]), colors.lock, knot)
    head = hair_mass(vase, colors, curve((
        (67.4, 26), (65.8, 18.4), (58.6, 12), (48, 9.4), (36.6, 11), (28, 17.6), (23.6, 28),
        (23.6, 40), (27.4, 50), (33, 57), (38.6, 58.4), (41, 53), (45.6, 50.4), (48.6, 45),
        (50.4, 40), (53.4, 36.4), (58.4, 32), (63.4, 29.4), (67.4, 27.4))))
    for i in range(4):                  # over the temple, along the hairline
        k = i * 3.4
        vase.hair_line(wavy([(65.6 - k * 0.7, 25 - k * 0.8), (56 - k * 0.8, 29 - k * 0.8),
                             (49 - k * 0.8, 37 - k * 0.8), (43.6 - k * 0.8, 47.6 - k * 0.3)],
                            0.9, 2, i * 0.5), colors.lock if i % 2 else colors.shine, head)
    for i in range(5):                  # up from the nape and over the crown to the knot
        k = i * 5.4
        vase.hair_line(curve([(54 - k * 0.8, 13 + k * 1.7), (45 - k * 0.5, 13.4 + k * 1.5),
                              (36 - k * 0.2, 16 + k * 1.1), (29.4 - k * 0.1, 21 + k * 0.6)]),
                       colors.shine if i % 2 else colors.lock, head)
    if look.headband:
        ribbon = curve(((57.6, 10.4), (51.4, 19), (43.4, 28.4), (35, 37), (25.6, 45)))
        vase.line(ribbon, 5, INK)
        vase.line(ribbon, 3.2, colors.band)
        vase.hair_line(beside(ribbon, 1), colors.band_light)
        tie = curve(((29.4, 9.4), (25.4, 16), (25, 23.4), (28.4, 31)))
        vase.line(tie, 4.4, INK)
        vase.line(tie, 2.6, colors.band)


def _combed_back(vase: Vase, colors: Paints, outline: Points, end: Point, lines: int = 7) -> None:
    """Hair drawn smoothly from the parting over the temples to one spot at the nape."""
    head = hair_mass(vase, colors, curve(outline))
    for i in range(lines):
        k = i / (lines - 1)
        way = [(65.4 - 25 * k, 25.4 - 12.4 * k), (56 - 19 * k, 30.6 - 13.4 * k),
               (47 - 17 * k, 40 - 14 * k), (38 - 12 * k, 49.6 - 11 * k), end]
        vase.hair_line(wavy(way, 0.7, 1.6, i * 0.6), colors.shine if i % 2 else colors.lock, head)


def _ribbon(vase: Vase, colors: Paints, way: Points) -> None:
    line = curve(way)
    vase.line(line, 5, INK)
    vase.line(line, 3.2, colors.band)
    vase.hair_line(beside(line, -0.8), colors.band_light)


_SLEEK = ((67.4, 26.4), (65.4, 18.4), (58.4, 12.6), (48.4, 10.4), (37.4, 11.8), (28.4, 18),
          (23.4, 28), (23, 39), (25.6, 48), (30.6, 55), (36.4, 57), (40.6, 53.6), (43.4, 48.6),
          (46.4, 43.4), (50.4, 38), (55.4, 33.4), (61.4, 29.8), (67.4, 27.8))


def _knot(vase: Vase, colors: Paints, look: Look) -> None:
    """Parted, combed down in waves and knotted low in the neck."""
    knot = hair_mass(vase, colors, curve(((29, 45.6), (22, 44.6), (15.4, 48.4), (13, 55),
                                          (15.6, 62), (22, 65.4), (29, 63.6), (33, 57.6),
                                          (33, 50), (29, 45.6))))
    for i, reach in enumerate((2.6, 5.4, 8)):           # wound round
        vase.hair_line(curve([(24 + reach * 0.8, 55 - reach * 0.6), (22.6, 54 - reach * 0.9),
                              (23 - reach, 55), (22.6 - reach * 0.4, 55.4 + reach * 0.8),
                              (25 + reach * 0.6, 56 + reach * 0.7)]),
                       colors.shine if i == 1 else colors.lock, knot)
    _combed_back(vase, colors, _SLEEK, (28, 51))
    if look.headband:
        _ribbon(vase, colors, ((62.6, 14.4), (55, 21.4), (44, 29.6), (33, 37), (23.4, 42.6)))


def _braid(vase: Vase, colors: Paints, look: Look) -> None:
    """A girl's hair, combed back and plaited over the shoulder."""
    way = curve(((32, 50), (28.6, 57), (27.6, 65), (29.4, 74), (31, 83), (30.6, 90)))
    plait = hair_mass(vase, colors, curve(((33, 48), (27, 52), (24, 60), (23.6, 70), (25.6, 80),
                                           (27.4, 90), (30.6, 95), (34, 90), (35, 80), (34, 70),
                                           (33, 61), (36, 53), (33, 48))))
    for i in range(9):                                  # strand over strand
        x, y = way[min(3 + i * 6, len(way) - 1)]
        side = 1 if i % 2 else -1
        vase.hair_line(curve([(x - side * 6, y - 2.6), (x - side * 1.4, y + 0.4),
                              (x + side * 2, y + 4.4)]), colors.lock, plait)
        vase.hair_line([(x - side * 3.8, y - 3.4), (x - side * 0.6, y - 1.4)], colors.shine, plait)
    _combed_back(vase, colors, _SLEEK, (31, 53), 6)
    for loose in (((64, 25), (62.4, 28.6), (62.8, 32)), ((57, 31), (54, 34.4), (54, 38))):
        vase.line(curve(loose), (3, 2, 0.8), colors.hair)       # what the comb did not catch
    if look.headband:
        _strip(vase, colors, ((66.4, 21.6), (56, 23), (45, 27), (35, 33), (24, 40)))
        tie = curve(((25.4, 87.4), (30, 88.4), (35, 87)))
        vase.line(tie, 4.4, INK)
        vase.line(tie, 2.8, colors.band)


def _kerchief(vase: Vase, colors: Paints, look: Look) -> None:
    """All hair wrapped in a cloth, tied at the back; only the front waves look out."""
    front = hair_mass(vase, colors, curve((
        (67.4, 26.6), (65, 20), (56, 18), (46, 24), (39, 34), (37, 46), (40, 53), (43.4, 49),
        (46.4, 43.4), (50.4, 38), (55.4, 33.4), (61.4, 29.8), (67.4, 28))))
    for i in range(3):
        k = i * 3.2
        vase.hair_line(wavy([(65 - k * 0.8, 26 - k), (55 - k, 30.6 - k), (47 - k, 39 - k),
                             (42.4 - k * 0.6, 48 - k * 0.4)], 0.8, 2, i),
                       colors.lock if i % 2 else colors.shine, front)
    bag = curve(((65, 21), (60.6, 13.6), (50, 9), (37, 9.4), (25, 16), (17, 27), (13.6, 40),
                 (16, 51), (23, 57.4), (31, 57.6), (36.6, 53), (38, 43), (42, 33), (50, 25.4),
                 (58, 21.6), (65, 21)))
    cover = vase.area(bag)
    vase.rgb[rim(cover >= 0.5)] = INK
    vase.paint(cover, colors.band)
    dark = lerp(colors.band, INK, 0.45)
    for i, fold in enumerate((((60, 16), (46, 17), (31, 28), (20, 43)),
                              ((52, 12), (38, 15), (25, 26), (17, 38)),
                              ((48, 24), (37, 33), (29, 44), (23, 53)))):
        vase.hair_line(curve(fold), dark)
        vase.hair_line(beside(curve(fold), 1.4)[6:-8], colors.band_light)
    edge = curve(((65, 21), (57, 22), (49, 26.4), (42, 34), (38, 44), (36.6, 53)))
    vase.line(edge, 3.8, INK)
    vase.line(edge, 2, colors.band_light)


HAIR: dict[str, Callable[[Vase, Paints, Look], None]] = {
    "short": _short, "tousled": _tousled, "curly": _curly, "cropped": _cropped,
    "receding": _receding, "elder": _elder, "bun": _bun, "knot": _knot, "braid": _braid,
    "kerchief": _kerchief,
}
_OWN_BAND = ("tousled", "bun", "knot", "braid", "kerchief")     # they lay their band themselves


# ── Worn on the head ─────────────────────────────────────────────────────────

def paint_headdress(vase: Vase, colors: Paints, look: Look) -> None:
    """The wreath or headband a person wears."""
    if look.wreath:
        _wreath(vase)
    if look.headband and look.hair_style not in _OWN_BAND:
        _strip(vase, colors, ((67.8, 23.8), (57, 27.4), (45, 29.6), (33, 30), (22.4, 28.6)))


def _strip(vase: Vase, colors: Paints, way: Points) -> None:
    """A woven band laid round the head."""
    vase.line(curve(way), 5.8, INK)
    vase.line(curve(way), 4, colors.band)
    vase.hair_line(curve([(x, y - 1) for x, y in way]), colors.band_light)


def _wreath(vase: Vase) -> None:
    """Leaves in pairs on a twig, tips to the front."""
    twig = curve(((23, 34), (33, 32), (43, 30.4), (53, 28.2), (61, 25.4), (67, 22)))
    vase.line(twig, 1.6, INK)
    leaves = []
    for i in range(6):
        k = 2 + i * 8
        x, y = twig[k]
        ahead = twig[min(k + 4, len(twig) - 1)]
        along = math.atan2(ahead[1] - y, ahead[0] - x)
        for side in (-1, 1):
            leaves.append((x + (2 if side > 0 else 0), y, along + side * 0.56))
    for x, y, a in leaves:
        tip = x + math.cos(a) * 10, y + math.sin(a) * 10
        mid = (x + tip[0]) / 2, (y + tip[1]) / 2
        vase.line([(x, y), mid, tip], (1.6, 6, 1.6), INK)
        vase.line([(x, y), mid, tip], (0.6, 4.2, 0.4), LEAF)
        vase.hair_line([(x + math.cos(a) * 2, y + math.sin(a) * 2), mid], LEAF_LIGHT)
