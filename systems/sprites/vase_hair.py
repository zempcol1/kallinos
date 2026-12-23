"""Hair, beards and headdresses for the red-figure portraits.

Dark hair is a mass of glaze, parted from the glaze behind it by a line of bare clay;
light hair is thinned glaze or white painted over the figure.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from systems.sprites.looks import Look
from systems.sprites.pixel_art import Color
from systems.sprites.vase_brush import (CLAY, CREAM, GOLD, HONEY, INK, RED, RED_LIGHT, STRAND,
                                        Point, Points, Vase, beside, curve, rim, solid,
                                        wavy)
from systems.sprites.vase_faces import chin_drop, paint_gap, sunk
from systems.sprites.vase_profiles import Face

Lock = tuple[Sequence[Point], Sequence[float]]

AUBURN = (138, 66, 36)          # hair in thinned glaze
LEAF = (168, 148, 74)
LEAF_LIGHT = (212, 194, 116)


def _tones(look: Look) -> tuple[Color, Color, Color]:
    """Mass, single hairs, and the line that parts the hair from the background."""
    r, g, b = look.hair[:3]
    if min(r, g, b) > 150:
        return CREAM, HONEY, INK
    if r - b > 85:
        return AUBURN, INK, CLAY
    return INK, STRAND, CLAY


def _mass(vase: Vase, look: Look, outline: Points, locks: Sequence[Lock]) -> np.ndarray:
    """Lay down a body of hair with its locks and draw a hair along each of them."""
    body, hairs, edge = _tones(look)
    cover = vase.area(outline)
    flows = [(curve(points, 12), widths) for points, widths in locks]
    for flow, widths in flows:
        cover = np.maximum(cover, vase.stroke(flow, widths))
    mask = solid(cover >= 0.5)
    vase.rgb[rim(mask)] = edge
    vase.rgb[mask] = body
    for flow, _ in flows:
        vase.hair_line(flow[8:-8], hairs, mask)
        if len(flow) > 40:              # a long lock shows a second one
            vase.hair_line(beside(flow, 2.3)[10:-20], hairs, mask)
    return mask


def _fringe(vase: Vase, look: Look, locks: Sequence[Points], width: float = 5) -> None:
    """Small locks over brow and temple, each running out in a point."""
    for points in locks:
        vase.line(curve(points), (width, width * 0.7, 0.9), _tones(look)[0])


# ── Styles ───────────────────────────────────────────────────────────────────

_TUFT, _LOOSE = (6, 7, 5.4, 3.4, 0.8), (6, 7, 4.6, 0.8)
_CROP = (                               # over the crown some fall forward, some back
    (((57, 20), (63, 15), (68.4, 15), (71.6, 18.8)), (6, 7.6, 5, 0.8)),
    (((52, 20), (57, 14.6), (62.4, 12), (67, 11.4), (69.6, 13)), _TUFT),
    (((46, 20), (50, 13.6), (54.4, 9.4), (59.4, 7.8), (62.4, 9)), _TUFT),
    (((54, 20), (52, 13.6), (48.6, 9.6), (44.4, 7.4), (41.4, 8)), _TUFT),
    (((42, 21), (37, 15), (35, 10.6), (36, 6.6), (38.4, 5)), _TUFT),
    (((38, 23), (31, 17.4), (27, 14.6), (23, 13.8), (20.4, 15)), _TUFT),
    (((35, 26), (27, 23.4), (22, 22.6), (18, 20.4), (17, 17.4)), _TUFT),
    (((34, 29), (26, 28), (21, 28.6), (17, 27.6), (15, 25)), _TUFT),
    (((37, 45), (32, 52), (29.4, 56), (29, 61)), _LOOSE),
    (((39, 47), (37, 55), (35.4, 60), (31.6, 64)), _LOOSE),
)
_CAP = ((66.4, 24), (65, 18), (58, 13), (47, 11), (37, 12.6), (29, 18), (24, 26), (23.4, 36),
        (27, 46), (34, 54), (38.6, 53), (39.4, 45), (42, 38), (48, 32), (57, 27), (66.4, 25))
_TEMPLE = ((66, 23), (58, 26.4), (51, 29.6), (47, 34), (44.6, 41), (42, 47), (38, 44), (42, 30),
           (56, 23), (66, 23))


def _tousled(vase: Vase, look: Look) -> None:
    """A short unruly crop, curling every way, that ends at the earlobe."""
    _mass(vase, look, curve(_CAP), _CROP)
    body, hairs, _ = _tones(look)
    vase.fill(curve(_TEMPLE), body)
    for strand in (((46, 31.4), (42.4, 35.6), (41, 41)), ((41, 31.6), (36.4, 36.4), (34, 43)),
                   ((36, 31.6), (31.4, 37.6), (30.6, 45))):
        vase.hair_line(curve(strand), hairs)
    _fringe(vase, look, [
        ((63, 24), (61.6, 26.6), (64.2, 28.4)), ((56.6, 26), (54.6, 28.8), (57.6, 30.6)),
        ((50.4, 29), (48.2, 33), (51.4, 35.6)), ((45.8, 34), (44.8, 41), (48.6, 44)),
        ((43.4, 41), (43.4, 47.6), (46.4, 51))])


def _short(vase: Vase, look: Look) -> None:
    """Close-cropped hair that lies in rays around the crown, with a fringe of small locks."""
    tufts = [(((34, 22), (28, 27), (23.6, 34), (24.4, 38)), (6, 6, 4, 0.8)),
             (((32, 30), (28, 38), (25, 44), (26.4, 48)), (6, 6, 4, 0.8)),
             (((34, 40), (31, 48), (28, 54), (29.4, 58)), (6, 6, 4, 0.8)),
             (((37, 48), (35.4, 56), (33, 61), (34.6, 64)), (6, 6, 4, 0.8))]
    outline = ((66.8, 23), (64.8, 17), (57.6, 11.6), (47, 9.8), (37, 12.4), (29, 19), (25.6, 29),
               (28, 41), (33, 53), (38, 56), (41.4, 49), (43.4, 41), (46, 34), (52, 28.6),
               (60, 25), (66.8, 24.4))
    hairs = _tones(look)[1]
    mask = _mass(vase, look, curve(outline), tufts)
    for x, y, bend in ((63, 22, -3), (57, 25, -2.6), (51, 28, -2), (46, 32, -2)):
        middle = (38 + x) / 2, (17 + y) / 2
        ray = curve([(41, 18), (middle[0] - bend, middle[1] + bend), (x, y)])
        vase.hair_line(ray[3:], hairs, mask)
    _fringe(vase, look, [
        ((63.4, 23), (61.8, 26), (64.6, 28)), ((58, 25), (56, 28.6), (59, 30.6)),
        ((52.6, 27.6), (50.4, 32), (53.4, 34.4)), ((47.8, 31), (46, 36.4), (49.4, 39.4)),
        ((44.8, 36), (44, 42), (47.2, 45)), ((43.4, 42), (43.4, 48), (46, 50.6))])


def _curly(vase: Vase, look: Look) -> None:
    """Thick curls, each one coiled."""
    body, coil, edge = _tones(look)
    radius = 4.7
    rings = (                           # from the forehead round to the nape
        ((62.6, 20.6), (56.6, 23.4), (50.8, 27.4), (46.6, 33.4), (44.6, 40.4)),
        ((60, 14), (53, 17), (46.4, 21), (41, 27), (38, 34), (36.4, 41)),
        ((54, 9.6), (47.4, 12), (41, 16), (36, 22), (31.6, 29), (29.4, 36.6), (29.8, 44.4),
         (32, 52)),
        ((45.6, 5.8), (38, 8), (31.8, 12.4), (27, 18.6), (24.4, 25.4), (22.4, 33.6), (22.6, 42),
         (25.4, 50), (29.6, 57.4), (35.4, 61.6)),
    )
    curls = [curl for ring in rings for curl in ring]
    cover = vase.area([(60, 18), (48, 8.6), (36, 11), (27, 26), (26, 40), (31, 55), (38, 50),
                       (45, 36)])
    for curl in curls:
        cover = np.maximum(cover, vase.stroke([curl, curl], radius * 2))
    mask = solid(cover >= 0.5)
    vase.rgb[rim(mask)] = edge
    vase.rgb[mask] = body
    for i, (x, y) in enumerate(reversed(curls)):
        vase.dot((x, y), radius * 2 - 0.6, body)
        turn, steps = i * 2.4, 15
        spiral = [(x + math.cos(turn + a * 0.5) * (radius - 0.4) * (1 - a / steps),
                   y + math.sin(turn + a * 0.5) * (radius - 0.4) * (1 - a / steps))
                  for a in range(steps)]
        vase.hair_line(spiral, coil, mask)


def _elder(vase: Vase, look: Look) -> None:
    """A bald brow; long hair falls from the temples over the nape."""
    falling = (5.4, 8, 8.4, 7.2, 5.6, 3.6, 0.8)
    locks = (
        (((42, 30), (34, 34), (30, 44), (31, 54), (26, 63), (20, 68), (15, 67)), falling),
        (((44, 32), (37, 40), (35, 50), (34, 60), (30, 69), (24, 75), (18.6, 75)), falling),
        (((46, 34), (41, 42), (39, 54), (38, 64), (35, 73), (30, 79.6), (24.6, 81)), falling),
        (((40, 28), (31, 30), (26, 38), (26, 48), (22, 56), (16.6, 60), (12.6, 58)), falling),
        (((47, 36), (45.6, 43), (46.6, 49)), (4, 5, 3)),
    )
    _mass(vase, look, curve(((50, 28), (40, 22), (29, 24), (24.4, 32), (27, 44), (34, 50), (44, 44),
                             (50, 36), (50, 28))), locks)


def _bun(vase: Vase, look: Look) -> None:
    """Hair combed back in waves and bound into a knot at the nape."""
    hairs = _tones(look)[1]
    knot = _mass(vase, look, curve(((27, 31), (20, 30), (13.6, 33.6), (11, 41), (13.4, 49),
                                    (20, 53.4), (27, 52), (32, 46), (31, 36), (27, 31))), ())
    for reach in (2, 5, 8):             # hair wound round the knot
        vase.hair_line(curve([
            (25 - reach * 0.3, 37 - reach * 0.55), (21.6 - reach * 0.9, 39.6 - reach * 0.3),
            (21 - reach, 43.4 + reach * 0.1), (23 - reach * 0.7, 47 + reach * 0.4)]), hairs, knot)
    head = _mass(vase, look, curve((
        (67, 26), (65.6, 19), (58.6, 13), (48, 11), (37, 13.6), (29, 20.4), (25.6, 30), (26, 41),
        (30, 50), (34.6, 56), (37.6, 56), (41, 50), (45.4, 47.4), (47.6, 43), (49.4, 39.4),
        (52.6, 37), (54.6, 33.6), (58.4, 31.8), (61.4, 29.4), (64.6, 29), (67, 27))), ())
    for i in range(3):                  # over the temple, along the hairline
        k = i * 3.5
        vase.hair_line(wavy([(65.4 - k * 0.5, 25 - k), (56 - k * 0.7, 28.6 - k * 0.9),
                             (48 - k * 0.7, 36 - k * 0.8), (42 - k * 0.5, 45 - k * 0.5)],
                            0.9, 2, i * 0.5), hairs, head)
    for i in range(4):                  # over the crown, down to the knot
        k = i * 5
        vase.hair_line(curve([
            (57 - k * 0.8, 15.4 + k * 0.6), (46 - k * 0.5, 14.6 + k), (36 - k * 0.1, 19 + k),
            (29.4 + k * 0.1, 29.4 + k * 0.9)]), hairs, head)


HAIR: dict[str, Callable[[Vase, Look], None]] = {
    "short": _short, "tousled": _tousled, "curly": _curly, "elder": _elder, "bun": _bun,
}


# ── Beard ────────────────────────────────────────────────────────────────────

_BEARD: Sequence[Lock] = (
    (((45, 47), (45.6, 57), (44, 67), (46.6, 76)), (4, 8, 7, 0.8)),
    (((49, 55), (51, 64), (48.8, 75), (51.6, 84)), (5, 9, 8, 0.8)),
    (((54, 59), (57, 68), (54.6, 80), (58, 90)), (6, 9, 8, 0.8)),
    (((59, 61), (62.6, 70), (60.6, 82), (64.6, 93)), (6, 9, 8, 0.8)),
    (((64, 62), (68, 70), (66.6, 80), (71, 89)), (5, 8, 7.4, 0.8)),
    (((67.6, 62.6), (71, 68), (71, 75), (75.4, 81.6)), (3, 6, 6, 0.8)),
)
_CHEEK = ((44, 46), (48, 53), (54, 57.6), (60, 59.4), (66, 59), (69.4, 60.6), (71, 62.6),
          (71.6, 68), (66, 78), (54, 76), (46, 66), (43, 54), (44, 46))
_MOUSTACHE = ((72.4, 56), (68, 56.4), (63.4, 58.8), (60.4, 63.4), (57, 67))


def paint_beard(vase: Vase, look: Look, face: Face, mouth: int) -> None:
    """A full beard in long waves; between it and the moustache lies the lower lip."""
    down = chin_drop(mouth)
    _mass(vase, look, curve(sunk(_CHEEK, down)), [(sunk(p, down), w) for p, w in _BEARD])
    body, hairs, _ = _tones(look)
    x, y = face.upper_lip[-1]
    gap = max(1, mouth * 1.4)
    paint_gap(vase, (x, y), gap)
    vase.line([(x - 2.8, y + gap + 1), (x + 1.2, y + gap + 1)], 2.4, INK)
    vase.line([(x - 2.4, y + gap + 0.7), (x + 1.2, y + gap + 0.5)], 1.7, CLAY)
    moustache = curve(_MOUSTACHE)
    vase.line(moustache, (2.4, 5, 5.4, 4.4, 2), INK)
    vase.line(moustache, (1.2, 3, 3.4, 2.6, 0.6), body)
    vase.hair_line(moustache[8:-8], hairs)


# ── Worn on the head ─────────────────────────────────────────────────────────

_BAND = ((66.8, 22.8), (57, 26.4), (45, 28.6), (33, 29), (24.4, 27.6))
_BAND_ENDS = (((23.4, 28), (20, 34), (18, 41), (20, 48), (16.6, 55)),
              ((24.4, 28.4), (23.6, 35), (24.6, 42), (27.4, 49), (25, 58)))


def paint_headdress(vase: Vase, look: Look) -> None:
    """The wreath or headband a person wears."""
    if look.wreath:
        _wreath(vase)
    if look.headband is None:
        return
    if look.hair_style == "bun":
        _stephane(vase)
        return
    vase.line(curve(_BAND), 5.6, INK)
    vase.line(curve(_BAND), 3.8, RED)
    vase.hair_line(curve([(x, y - 1) for x, y in _BAND]), RED_LIGHT)
    for end in _BAND_ENDS:              # knotted behind, hanging down over the nape
        vase.line(curve(end), (3.6, 4.6, 5, 5.4), INK)
        vase.line(curve(end), (1.8, 2.8, 3.2, 3.6), RED)
        vase.hair_line(curve([(x - 0.8, y) for x, y in end]), RED_LIGHT)
    vase.dot(_BAND[-1], 6, INK)
    vase.dot(_BAND[-1], 4.4, RED)


def _stephane(vase: Vase) -> None:
    """A golden band that holds the hair up."""
    band = curve(((63, 16.4), (55, 21), (46, 27.4), (38.4, 36), (32, 46.4)))
    vase.line(band, 4.6, INK)
    vase.line(band, 2.8, GOLD)
    for i in range(3, len(band) - 2, 4):
        vase.speck(band[i], RED)


def _wreath(vase: Vase) -> None:
    """Olive leaves in pairs on a twig, tips to the front."""
    twig = curve(((24, 35), (33, 31), (43, 28.4), (53, 25.6), (61, 22), (66, 18.6)))
    vase.line(twig, 1.6, INK)
    leaves = []
    for i in range(6):
        k = 3 + i * 8
        x, y = twig[k]
        ahead = twig[min(k + 4, len(twig) - 1)]
        along = math.atan2(ahead[1] - y, ahead[0] - x)
        for side in (-1, 1):
            leaves.append((x + (2 if side > 0 else 0), y, along + side * 0.62))
    for x, y, a in leaves:
        tip = x + math.cos(a) * 9.4, y + math.sin(a) * 9.4
        mid = (x + tip[0]) / 2, (y + tip[1]) / 2
        vase.line([(x, y), mid, tip], (1.6, 5, 1.6), INK)
        vase.line([(x, y), mid, tip], (0.6, 3.2, 0.4), LEAF)
        vase.hair_line([(x + math.cos(a) * 2, y + math.sin(a) * 2), mid], LEAF_LIGHT)
