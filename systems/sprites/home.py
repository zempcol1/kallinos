"""The furniture of a farmhouse: beds, shelves, table and stool, the chest, stores of grain.

Everything here is on the single pixel grid (see ``paint``). What stands against the back wall
shows its front and a little of its top; its feet are at the lower edge of its tiles.
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, joinery, pottery
from systems.sprites.joinery import DOOR_WOOD, LOG_OLD, REED, SMOKED, STUD, WICKER
from systems.sprites.paint import (
    Picture, box, distance, dome, fractal, grid, light, noise, polygon, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached
from systems.sprites.pottery import BUFF, TERRACOTTA
from systems.sprites.weaving import (
    FLEECE, MADDER, OLIVE, SAFFRON, WALL_SHADE, WALNUT, WOAD, cloth,
)

T = s.TILE

Rects = list[tuple[int, int, int, int]]

GAP_SHADE = (34, 24, 34)            # under furniture: see-through, the floor shows
STRAW = Ramp((112, 84, 52), (152, 122, 72), (190, 160, 98), (216, 190, 130), (236, 216, 166))
GLAZED = Ramp((22, 16, 20), (36, 26, 30), (54, 38, 38), (86, 62, 54), (150, 118, 96))
CHEESE = Ramp((128, 86, 50), (172, 126, 70), (206, 166, 100), (230, 200, 140), (246, 228, 184))
CRUST = Ramp((92, 54, 38), (136, 86, 52), (178, 124, 74), (208, 162, 106), (232, 200, 150))
LAVA = Ramp((54, 48, 54), (84, 76, 78), (118, 108, 104), (150, 138, 130), (186, 174, 160))
PAINTED = Ramp((58, 34, 38), (92, 50, 46), (128, 74, 58), (158, 104, 80), (190, 142, 112))


def _gap(pic: Picture, x: float, y: float, w: float, h: float, dark: float = 0.5) -> None:
    """The shade under a piece of furniture, where nothing is painted yet."""
    where = box(pic.shape, x, y, w, h) & (pic.alpha == 0)
    pic.color[where], pic.alpha[where] = GAP_SHADE, dark


def _beam(pic: Picture, x: float, y: float, w: float, h: float, *seed: object,
          bright: float = 0.0) -> None:
    joinery.beam(pic, x, y, w, h, *seed, colors=SMOKED, bright=bright)


def _pole(pic: Picture, points: list[tuple[float, float, float]], *seed: object) -> None:
    joinery.pole(pic, points, *seed, colors=SMOKED)


# ── Beds ─────────────────────────────────────────────────────────────────────

@cached
def bed(w: int = 2, h: int = 3, variant: int = 0) -> object:
    """A corded bed with a straw mattress, its head at the wall.

    Even variants belong to a boy who has just jumped out of it; odd ones were made at sunrise.
    """
    pic = Picture(w * T, h * T)
    seed = ("bed", variant)
    shape = pic.shape
    y, x = grid(shape)
    made = variant % 2 == 1
    cx, half = w * T / 2, w * T / 2 - (9.5 if made else 11.5)
    foot = shape[0] - 5.0
    head, end = foot - 60, foot - 14          # where the mattress starts and ends
    left, right = cx - half, cx + half

    # The headboard against the wall: two posts, two rails, a panel of reeds
    pic.color[box(shape, right + 2, head - 14, 5, 22)] = WALL_SHADE
    pic.alpha[box(shape, right + 2, head - 14, 5, 22)] = 0.26
    joinery.planks(pic, int(left), int(head - 12), int(2 * half), 16, *seed, width=5,
                   colors=DOOR_WOOD, bright=-0.04)
    _beam(pic, left - 1, head - 15, 2 * half + 2, 5, "rail", *seed, bright=0.10)
    for px in (left, right):
        _pole(pic, [(px, head + 6, 2.6), (px, head - 17, 2.4)], "head", px, *seed)
        knob = dome(shape, px, head - 18.5, 3.0, 2.5, 2.6)
        pic.paint(knob > 0, tones(light(knob), SMOKED))

    # The frame: side rails, wound with the cords that carry the mattress
    _gap(pic, left, end + 6, 2 * half, foot - end - 7)
    for px, tone in ((left - 2.2, 0.10), (right - 1.8, -0.12)):
        _beam(pic, px, head - 2, 4, end - head + 8, "side", *seed, bright=tone)
        for cord in np.arange(head + 6, end + 2, 5.2):
            pic.paint(box(shape, px - 0.4, cord, 4.6, 1.8),
                      tones(0.74 + tone - 0.12 * (y - cord), REED))
    bulge = 3.4 * np.clip(1 - ((x - cx) / (half - 1)) ** 4, 0, 1) ** 0.5
    top = (np.abs(x - cx) < half - 1.6) & (y > head - 1) & (y < end + 1)
    creased = 0 if made else 2.4 * fractal(shape, (11, 5), "crease", *seed) \
        - 2.6 * dome(shape, cx - 2, head + 24, half * 0.7, 17)          # where he lay
    tick = light(bulge + creased + 1.8 * fractal(shape, (7, 9), "tick", *seed)) - 0.04
    pic.paint(top, tones(tick, STRAW, speckle(shape, "tick", *seed, stretch=(1, 3)), 0.06))
    sheet = top & (y < end - 6 + 1.6 * noise(shape, (99, 7), "sheet", *seed))
    pic.paint(sheet, tones(tick + 0.05, FLEECE, speckle(shape, "sheet", *seed), 0.03))
    front = (np.abs(x - cx) < half - 1.6) & (y >= end + 1) & (y < end + 5)
    pic.paint(front, tones(0.34 + 0.3 * (fractal(shape, 5, "front", *seed) - 0.5), STRAW,
                           speckle(shape, "tick", *seed), 0.08))

    _pillow(pic, cx - (0 if made else 2), head + 5.5, half * (0.78 if made else 0.66), *seed)
    if made:
        _made_blanket(pic, cx, half, head + 13, end, *seed)
    else:
        _thrown_blanket(pic, cx, half, head + 14, end, *seed)

    # The foot of the bed: a rail with cords around it, two legs
    rail = end + 4.5
    _beam(pic, left - 2, rail, 2 * half + 4, 5, "foot", *seed, bright=0.06)
    dice = rng("cords", *seed)
    for cord in np.arange(left + 4, right - 4, 4.6):
        lean = 0.8 * (dice.random() - 0.5)
        turn = np.abs(x - cord - lean * (y - rail) / 3) < 1.1
        pic.paint(turn & (y > rail - 1) & (y < rail + 5), tones(0.80 - 0.09 * (y - rail), REED))
    if made:
        _overhang(pic, cx, half, end, *seed)
    for px in (left, right):
        _pole(pic, [(px, foot, 2.0), (px, foot - 5, 2.7), (px, rail - 2, 2.6)], "leg", px,
                     *seed)
        cap = dome(shape, px, rail - 2.6, 2.7, 2.0, 2)
        pic.paint(cap > 0, tones(light(cap) + 0.04, SMOKED))
    for _ in range(4):                          # straw that has worked its way out
        px, py = left + 5 + dice.random() * (2 * half - 10), foot - 5 + 3 * dice.random()
        greenery.dot(pic, int(px), int(py), STRAW.light)
        greenery.dot(pic, int(px) + 1, int(py), STRAW.mid)
    pic.outline(0.5, 0.16)
    return pic.surface()


def _pillow(pic: Picture, cx: float, cy: float, half: float, *seed: object) -> None:
    """A bolster stuffed with wool, dented by a head."""
    shape = pic.shape
    y, x = grid(shape)
    square = np.clip(1 - np.abs((x - cx) / half) ** 3.2 - np.abs((y - cy) / 5.6) ** 2.6, 0, 1)
    dent = dome(shape, cx + 1, cy - 0.5, half * 0.5, 3.6, 2.2)
    height = 4.6 * square ** 0.5 - dent + 0.9 * fractal(shape, 5, "pillow", *seed)
    under = 1 - np.abs((x - cx - 1.4) / half) ** 3.2 - np.abs((y - cy - 2) / 5.6) ** 2.6
    pic.shade((under > 0) & pic.mask, 0.26)
    pic.paint(square > 0, tones(light(height) + 0.03, FLEECE, speckle(shape, "linen", *seed), 0.03))
    seam = (square > 0) & (np.abs(np.abs(x - cx) - half * 0.80) < 0.6)
    pic.paint(seam, MADDER.light, 0.8)


_MADE = ((3, 5, "line", FLEECE), (6, 11, "tooth", SAFFRON), (12, 13, "line", FLEECE),
         (22, 23, "line", FLEECE), (24, 29, "diamond", SAFFRON), (30, 31, "line", FLEECE),
         (38, 40, "line", FLEECE))
_BOYS = ((2, 5, "line", FLEECE), (7, 8, "line", FLEECE), (16, 19, "line", FLEECE),
         (21, 22, "line", FLEECE), (30, 33, "line", FLEECE), (35, 36, "line", FLEECE))


def _made_blanket(pic: Picture, cx: float, half: float, start: float, end: float,
                  *seed: object) -> None:
    """Drawn smooth and tucked in, the edge folded back."""
    shape = pic.shape
    y, x = grid(shape)
    over = half + 1.6 + 0.8 * noise(shape, (9, 99), "side", *seed)
    where = (np.abs(x - cx) < over) & (y > start) & (y < end + 2)
    round_ = 7 * np.sqrt(np.clip(1 - ((x - cx) / (over + 1)) ** 2, 0, 1)) ** 0.8
    folds = 1.5 * fractal(shape, (26, 8), "folds", *seed)
    value = light(round_ + folds) - 0.03
    cloth(pic, where, x - cx + half, y - start, value, MADDER, _MADE, *seed)
    fold = (np.abs(x - cx) < over) & (y > start - 3.5) & (y < start + 2)
    pic.shade((np.abs(x - cx) < over) & (y >= start + 2) & (y < start + 4), 0.32)
    cloth(pic, fold, x - cx, y - start, value + 0.06, FLEECE, (), "fold", *seed)


def _overhang(pic: Picture, cx: float, half: float, end: float, *seed: object) -> None:
    """The blanket hangs over the foot of the bed, with a fringe."""
    shape = pic.shape
    y, x = grid(shape)
    hem = end + 9.5 + 1.3 * noise(shape, (99, 9), "hem", *seed)
    where = (np.abs(x - cx) < half - 3) & (y > end + 0.5) & (y < hem)
    folds = 1.8 * fractal(shape, (30, 5), "drape", *seed)
    value = light(folds) - 0.24
    pic.shade((np.abs(x - cx - 1) < half - 2) & (y > end + 6) & (y < hem + 2.5) & pic.mask, 0.34)
    cloth(pic, where, x - cx + half, y - end, value, MADDER, ((4, 6, "line", FLEECE),), *seed)
    fringe = (np.abs(x - cx) < half - 3) & (y >= hem) & (y < hem + 2) & (np.floor(x) % 2 == 0)
    pic.paint(fringe, FLEECE.mid)
    pic.shade((np.abs(x - cx) < half - 3) & (y > end + 0.5) & (y < end + 1.8), 0.2)


def _thrown_blanket(pic: Picture, cx: float, half: float, start: float, end: float,
                    *seed: object) -> None:
    """Kicked down to the foot of the bed, one corner on its way to the floor."""
    shape = pic.shape
    y, x = grid(shape)
    slope = start + 12 - 0.34 * (x - cx) + 5 * (noise(shape, (99, 11), "slope", *seed) - 0.5)
    over = half + 1.4 + 2.6 * (noise(shape, (8, 99), "side", *seed) - 0.3)
    where = (np.abs(x - cx) < over) & (y > slope) & (y < end + 3)
    down = polygon(shape, [(cx - half - 4, slope[0, 12] + 9), (cx - half + 9, slope[0, 12] + 6),
                           (cx - half + 11, end + 12), (cx - half + 2, end + 15),
                           (cx - half - 6, end + 10)])
    away = (y - slope) * 0.95
    crumple = 4.2 * fractal(shape, (8, 12), "crumple", *seed) \
        + 2.6 * np.sin(0.55 * away + 0.16 * (x - cx) + 5 * noise(shape, 14, "ridge", *seed)) \
        * np.clip(1 - away / 20, 0.15, 1)
    value = light(crumple) - 0.05
    pic.shade((np.abs(x - cx) < half - 1) & (y > slope - 2.4) & (y <= slope) & pic.mask, 0.22)
    drift = 3 * (noise(shape, 11, "drift", *seed) - 0.5)
    cloth(pic, where | down, x - cx + half + drift, away + drift, value - 0.10 * down, WOAD, _BOYS,
          *seed)
    pic.paint(where & (y < slope + 1.6), FLEECE.light)


def bed_footprint(w: int, h: int) -> Rects:
    """All of it that stands on the floor."""
    return [(8, h * T - 60, w * T - 16, 56)]


# ── Shelves ──────────────────────────────────────────────────────────────────

@cached
def shelf(w: int = 3, h: int = 3, variant: int = 0) -> object:
    """Open shelves: the good cups on top, bowls and cheese within reach, the heavy jars below."""
    pic = Picture(w * T, h * T)
    seed = ("shelf", variant)
    shape = pic.shape
    dice = rng(*seed)
    foot, left, right = shape[0] - 5.0, 8.0, shape[1] - 9.0
    boards = [foot - 7, foot - 33, foot - 57]
    top = foot - 78

    shade = box(shape, right + 2, top + 5, 6, foot - top - 12)      # its shadow on the wall
    pic.color[shade], pic.alpha[shade] = WALL_SHADE, 0.24
    for board, above in zip(boards, [*boards[1:], top + 4]):
        under = box(shape, left, above + 3, right - left, board - above - 3)
        pic.color[under], pic.alpha[under] = WALL_SHADE, 0.30
        under = box(shape, left, above + 3, right - left, 5)
        pic.color[under], pic.alpha[under] = WALL_SHADE, 0.52
    _gap(pic, left, boards[0] + 3, right - left, foot - boards[0] - 4, 0.55)
    for px in (left + 3, right - 3):                                # the back legs
        joinery.beam(pic, px - 1.5, top + 3, 3, foot - top - 7, "back", px, *seed,
                     colors=DOOR_WOOD, bright=-0.16)

    for board in boards:
        _board(pic, left - 1, board, right - left + 2, *seed)
    _stores(pic, left, right, boards[0], *seed)
    _daily_things(pic, left, right, boards[1], *seed)
    _good_cups(pic, left, right, boards[2], *seed)

    _beam(pic, left - 3, top - 1, right - left + 6, 5, "cornice", *seed, bright=0.08)
    for px in (left, right):
        _pole(pic, [(px, foot + 1, 2.3), (px + 0.4 * (dice.random() - 0.5), top - 3, 2.1)],
                     "post", px, *seed)
    _garlic(pic, int(left + 12), int(top + 4), *seed)
    _herbs(pic, int(right - 11), int(top + 3), *seed)
    pic.outline(0.48, 0.14)
    return pic.surface()


def _board(pic: Picture, x: float, y: float, w: float, *seed: object) -> None:
    """A shelf board: a strip of its top, then its front edge and the shade under it."""
    shape = pic.shape
    fibre = fractal(shape, (2, 15), "board", y, *seed)
    top = box(shape, x, y - 4, w, 6)
    pic.paint(top, tones(0.62 + 0.4 * (fibre - 0.5), SMOKED, speckle(shape, "b", y), 0.05))
    _beam(pic, x, y, w, 3, "edge", *seed, bright=0.06)
    pic.shade(box(shape, x + 2, y + 3, w - 4, 2.4) & (pic.alpha > 0), 0.45)


def _stores(pic: Picture, left: float, right: float, board: float, *seed: object) -> None:
    """The heavy things: oil, wine, a crock with a lid, a sack that leans."""
    base = board - 0.5
    _sack(pic, right - 13, base, 11, 17, *seed)
    pottery.vessel(pic, left + 12, base, pottery.scaled(pottery.PITHOS, 19, 8.4), TERRACOTTA,
                   "crock", *seed, mouth=False, bands=((11, 13, "line", pottery.SLIP),))
    _lid(pic, left + 12, base - 18.5, 6.8)
    pottery.amphora(pic, left + 29, base + 0.5, 21, *seed)
    pottery.amphora(pic, left + 43, base - 0.5, 20, *seed, colors=BUFF, lean=2)
    pottery.vessel(pic, left + 54, base + 1, pottery.scaled(pottery.JUG, 12, 5.4), BUFF, "oil",
                   *seed, handles=((1, 6, 11, 1.6),), bands=((5, 6.4, "line", pottery.SLIP),))


def _daily_things(pic: Picture, left: float, right: float, board: float, *seed: object) -> None:
    """Bowls stacked, a cheese that has been started, a basket of eggs, a jug."""
    base = board - 0.5
    shape = pic.shape
    y, x = grid(shape)
    for step, r in enumerate((6.8, 6.6, 6.2)):
        pottery.vessel(pic, left + 11, base - step * 2.6, ((0, r * 0.5), (2, r * 0.8), (4.4, r)),
                       (TERRACOTTA, BUFF, TERRACOTTA)[step], "bowl", step, *seed, mouth=step == 2)
    cx = left + 28                                          # the cheese on its board
    face = (np.abs(x - cx) < 7.6) & (y > base - 7) & (y < base)
    face &= ((x - cx) / 7.6) ** 2 + ((y - base + 3.4) / 3.8) ** 4 < 1.1
    pic.paint(face, tones(0.30 - 0.03 * (x - cx) + 0.2 * (noise(shape, 3, "rind", *seed) - 0.5)
                          + 0.10 * (np.floor(y) % 2), CHEESE))
    lid = ((x - cx) / 7.6) ** 2 + ((y - base + 6.6) / 2.7) ** 2 < 1
    pic.paint(lid, tones(0.86, CHEESE, speckle(shape, "rind", *seed), 0.06, shape=shape))
    slice_ = polygon(shape, [(cx + 0.5, base - 6.6), (cx + 9, base - 7.6), (cx + 6, base - 2.0),
                             (cx + 5, base), (cx + 1, base)])
    pic.paint(slice_ & (face | lid), tones(0.92 - 0.10 * (y > base - 2), CHEESE))
    pic.paint(slice_ & (face | lid) & (x > cx + 4 + 0.5 * (base - y)), CHEESE.deep)
    pottery.vessel(pic, left + 45, base, pottery.scaled(pottery.JUG, 15, 6.2), TERRACOTTA, "jug",
                   *seed, handles=((-1, 7, 14, 2.0),), bands=((7, 9.4, "wave", pottery.SLIP),))
    _egg_basket(pic, right - 14, base, *seed)


def _good_cups(pic: Picture, left: float, right: float, board: float, *seed: object) -> None:
    """Two black-glazed drinking cups, a small oil flask and the plate that stands up."""
    base = board - 0.5
    shape = pic.shape
    y, x = grid(shape)
    cx, cy = left + 40, base - 7.5
    plate = np.hypot(x - cx, y - cy)
    pic.shade(np.hypot(x - cx - 1.5, y - cy - 1) < 8, 0.3)
    pic.paint(plate < 7.8, tones(0.60 - 0.035 * (x - cx) - 0.03 * (y - cy), TERRACOTTA))
    pic.paint((plate < 6.6) & (plate > 5.2), GLAZED.mid)
    pic.paint(plate < 1.6, GLAZED.mid)
    turn = np.arctan2(y - cy, x - cx)
    pic.paint((plate > 2.4) & (plate < 4.8) & (np.cos(turn * 5) > 0.2), GLAZED.mid)
    for px, r in ((left + 23, 6.2), (right - 22, 5.8)):     # a kylix: wide bowl on a thin foot
        pottery.vessel(pic, px, base, ((0, 2.9), (0.8, 1.2), (2.6, 1.0), (3.6, 3.0), (5.4, r - 0.8),
                                       (7.4, r)), GLAZED, "kylix", px, *seed, bright=0.28,
                       handles=((-1, 5, 7, 1.8), (1, 5, 7, 1.8)),
                       bands=((4.4, 6.2, "tongues", (186, 116, 80)),), worn=0.1)


def _lid(pic: Picture, cx: float, y0: float, r: float, colors: Ramp = LOG_OLD) -> None:
    """A round wooden lid with a knob."""
    shape = pic.shape
    y, x = grid(shape)
    side = ((x - cx) / r) ** 2 + ((y - y0 - 1.6) / (r * 0.36)) ** 2 < 1
    pic.paint(side, tones(0.30, colors, shape=shape))
    top = ((x - cx) / r) ** 2 + ((y - y0) / (r * 0.36)) ** 2 < 1
    pic.paint(top, tones(0.66 - 0.03 * (x - cx) + 0.3 * (fractal(shape, (1.6, 7), "lid", cx) - 0.5),
                         colors))
    knob = dome(shape, cx, y0 - 1.4, 1.9, 1.7, 1.6)
    pic.shade(box(shape, cx - 1, y0, 4, 1), 0.3)
    pic.paint(knob > 0, tones(light(knob), colors))


SACKING = Ramp((82, 66, 54), (120, 98, 74), (158, 132, 98), (188, 162, 124), (214, 192, 154))


def _sack(pic: Picture, cx: float, base: float, half: float, tall: float, *seed: object) -> None:
    """A full sack tied at the neck."""
    shape = pic.shape
    y, x = grid(shape)
    up = (base - y) / tall
    wide = half * np.interp(up, (0, 0.12, 0.5, 0.75, 0.82, 1.0), (0.86, 1.0, 0.92, 0.5, 0.26, 0.5))
    body = (np.abs(x - cx - 1.5 * up) < wide) & (up > 0) & (up < 1)
    bulk = 7 * np.sqrt(np.clip(1 - ((x - cx) / (wide + 0.1)) ** 2, 0, 1)) \
        + 2.4 * fractal(shape, (12, 4), "sack", cx, *seed)
    weave = 0.05 * ((np.floor(x) + np.floor(y)) % 2)
    pic.paint(body, tones(light(bulk) - 0.08 + weave - 0.16 * np.clip(0.25 - up, 0, 1), SACKING))
    pic.paint(body & (np.abs(up - 0.81) < 0.05), REED.dark)


def _egg_basket(pic: Picture, cx: float, base: float, *seed: object) -> None:
    """A shallow wicker basket with this morning's eggs."""
    shape = pic.shape
    y, x = grid(shape)
    for dx, dy in ((-4.4, -7.4), (0, -8.6), (4.2, -7.6), (-2, -6.6), (2.4, -6.4)):
        egg = dome(shape, cx + dx, base + dy, 2.5, 2.1, 2)
        pic.paint(egg > 0, tones(light(egg) + 0.02, FLEECE))
    up = base - y
    half = 6.2 + 0.36 * up
    side = (np.abs(x - cx) < half) & (up > 0) & (up < 6.6)
    phase = np.cos(np.pi * (np.floor((x - cx) / 2.0) + np.floor(up / 2.2)))
    pic.paint(side, tones(0.52 - 0.03 * (x - cx) + 0.14 * phase - 0.16 * (up % 2.2 < 0.8), WICKER))
    pic.paint(side & (up > 5.4), tones(0.76 - 0.03 * (x - cx), WICKER))


GARLIC = Ramp((120, 96, 94), (170, 146, 132), (212, 194, 172), (236, 222, 200), (250, 242, 226))
DRIED = Ramp((62, 60, 44), (90, 90, 56), (120, 118, 72), (150, 144, 94), (182, 172, 124))


def _garlic(pic: Picture, x: int, y: int, *seed: object, bulbs: int = 4) -> None:
    """A short braid of garlic on a nail."""
    dice = rng("garlic", *seed)
    for step in range(bulbs):
        for side in (-1, 1):
            cx, cy = x + side * 1.7 + 0.5, y + 2 + step * 3.0 + (side > 0) * 1.2
            bulb = dome(pic.shape, cx, cy, 2.1, 1.9, 2)
            pic.paint(bulb > 0, tones(light(bulb) + 0.10 * (dice.random() - 0.5) - 0.05 * side,
                                      GARLIC))
        greenery.dot(pic, x, y + 3 + step * 3, (150, 128, 92))
    for dx, dy in ((-1, 0), (0, 1), (1, 0), (2, 2)):        # the dry stalks at its end
        greenery.dot(pic, x + dx, y + 2 + bulbs * 3 + dy, STRAW.mid)


def _herbs(pic: Picture, x: int, y: int, *seed: object) -> None:
    """A bunch of oregano hung up head down."""
    dice = rng("herbs", *seed)
    for blade in range(9):
        lean, length = (blade - 4) * 0.9, 8 + 4 * dice.random()
        for step in range(int(length)):
            along = step / length
            greenery.dot(pic, round(x + lean * along ** 1.3), y + step,
                         greenery.ramp_color(DRIED, 0.3 + 0.5 * along * dice.random() + 0.10
                                             * (blade < 4)))
    for dx in (-1, 0, 1):
        greenery.dot(pic, x + dx, y + 2, REED.light)


def shelf_footprint(w: int, h: int) -> Rects:
    """Its legs and the lowest board."""
    return [(5, h * T - 14, w * T - 11, 10)]


# ── Table and stool ──────────────────────────────────────────────────────────

@cached
def table(w: int = 2, h: int = 1, variant: int = 0) -> object:
    """A low table on three legs. Even variants are laid: barley bread, olives, a cup."""
    pic = Picture(w * T, h * T)
    seed = ("table", variant)
    shape = pic.shape
    y, x = grid(shape)
    left, right, top, front, foot = 4.0, shape[1] - 4.0, 8.0, 20.0, shape[0] - 2.0
    _gap(pic, left + 5, front + 3, right - left - 10, foot - front - 5)
    joinery.pole(pic, [(shape[1] / 2 + 4, front, 2.0), (shape[1] / 2 + 5, foot - 4, 1.7)], "back",
                 *seed, colors=DOOR_WOOD)
    for px, out in ((left + 6, -2), (right - 6, 2)):        # legs that end in lion's feet
        _pole(pic, [(px, front, 2.6), (px + out * 0.3, foot - 4, 2.0),
                           (px + out, foot - 0.8, 2.3)], "leg", px, *seed)
    fibre = fractal(shape, (1.8, 17), "top", *seed)
    slant = 2.0 * (y - front) / (front - top)
    board = (x > left - slant) & (x < right + slant) & (y > top) & (y < front)
    seam = np.abs((y - top) % 6.2 - 6) < 0.5
    value = 0.60 + 0.42 * (fibre - 0.5) - 0.24 * seam + 0.10 * (y < top + 1.2)
    pic.paint(board, tones(value, SMOKED, speckle(shape, "top", *seed, stretch=(1, 4)), 0.06))
    _beam(pic, left, front, right - left, 4, "edge", *seed, bright=0.06)
    for spot, r in (((shape[1] * 0.62, 15.5), 3.2), ((shape[1] * 0.30, 11), 2.2)):  # old rings
        ring = np.abs(np.hypot(x - spot[0], (y - spot[1]) * 1.6) - r) < 0.6
        pic.shade(ring & board, 0.16)
    if variant % 2 == 0:
        _loaf(pic, 17, 13.5, *seed)
        pottery.vessel(pic, 34, 18, ((0, 2.4), (1.5, 3.8), (4.6, 5.8)), TERRACOTTA, "olives",
                       *seed, fill=(70, 70, 44), tilt=0.42)
        for dx, dy, color in ((-2, -5, OLIVE.light), (1, -5, GLAZED.light), (3, -4, OLIVE.mid),
                              (-3, -4, GLAZED.mid), (0, -4, OLIVE.light), (0, -6, OLIVE.mid)):
            greenery.dot(pic, 34 + dx, 18 + dy, color)
        pottery.vessel(pic, 49, 17.5, ((0, 2.4), (2, 3.2), (4.5, 4.4), (7.6, 4.8)), TERRACOTTA,
                       "cup", *seed, handles=((-1, 4, 7, 1.8), (1, 4, 7, 1.8)), fill=(96, 40, 50),
                       bands=((4.6, 6.8, "line", pottery.SLIP),), worn=0.1, tilt=0.42)
        for px, py in ((26, 17), (28, 12), (24, 18)):       # crumbs and an olive stone
            greenery.dot(pic, px, py, CRUST.glow)
        greenery.dot(pic, 41, 18, GLAZED.dark)
    pic.outline(0.5, 0.16)
    return pic.surface()


def _loaf(pic: Picture, cx: float, cy: float, *seed: object) -> None:
    """A round barley loaf scored for breaking, and the piece somebody has broken off."""
    shape = pic.shape
    y, x = grid(shape)
    pic.shade((dome(shape, cx + 1.4, cy + 1.6, 9.6, 5.6) > 0) & pic.mask, 0.34)
    bread = dome(shape, cx, cy, 8.8, 5.4, 5.4)
    turn = np.arctan2((y - cy + 1.4) * 1.6, x - cx)
    reach = np.hypot(x - cx, (y - cy + 1.4) * 1.6)
    scored = (np.abs(np.sin(turn * 2 + 0.7)) * reach < 0.8) & (reach < 6.8)
    value = light(bread) - 0.03 - 0.30 * scored + 0.10 * np.roll(scored, 1, 0)
    pic.paint(bread > 0, tones(value, CRUST, speckle(shape, "crust", *seed), 0.09))
    piece = dome(shape, cx + 8.6, cy + 3.4, 3.4, 2.3, 2.4)      # torn off already
    pic.shade((dome(shape, cx + 9.4, cy + 4.4, 3.8, 2.4) > 0) & pic.mask, 0.34)
    pic.paint(piece > 0, tones(light(piece) + 0.02, CRUST))
    pic.paint((piece > 0) & (x < cx + 8.2 - 0.5 * (y - cy)), CHEESE.light)


def table_footprint(w: int, h: int) -> Rects:
    """What stands on the floor, a little less than the top."""
    return [(5, h * T - 18, w * T - 10, 15)]


@cached
def stool(w: int = 1, h: int = 1, variant: int = 0) -> object:
    """A stool: even variants have a seat of dyed cord, odd ones are a slab on three legs."""
    pic = Picture(w * T, h * T)
    seed = ("stool", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = 16.0, shape[0] - 3.0
    if variant % 2:
        for dx, dy in ((2, -4), (-7, 0), (7.5, -0.5)):
            _pole(pic, [(cx + dx * 0.7, foot - 11, 1.8), (cx + dx, foot + dy, 1.5)], "leg",
                         dx, *seed)
        seat = ((x - cx) / 10.4) ** 2 + ((y - foot + 13) / 5) ** 2 < 1
        side = np.roll(seat, 3, 0) & ~seat
        pic.paint(side, tones(0.36, SMOKED, speckle(shape, "side"), 0.06, shape=shape))
        pic.paint(seat, tones(0.66 + 0.4 * (fractal(shape, (2, 9), "seat", *seed) - 0.5), SMOKED))
        pic.outline(0.5, 0.16)
        return pic.surface()
    _gap(pic, cx - 8, foot - 10, 16, 8)
    for dx, dy in ((-7, -5), (8, -5)):
        joinery.pole(pic, [(cx + dx, foot - 14, 1.5), (cx + dx, foot + dy, 1.4)], "back", dx, *seed,
                     colors=DOOR_WOOD)
    seat = box(shape, cx - 9.5, foot - 20, 19, 10)
    warp = np.floor((x - cx + 9.5) / 3.2) + np.floor((y - foot + 20) / 2.5)
    pic.paint(seat, tones(0.52 + 0.13 * np.cos(np.pi * warp) - 0.02 * (x - cx)
                          - 0.10 * (dome(shape, cx, foot - 15, 8, 4) > 0.3), MADDER,
                          speckle(shape, "cord", *seed, stretch=(1, 2)), 0.08))
    _beam(pic, cx - 10, foot - 11, 20, 3, "front", *seed, bright=0.06)
    _beam(pic, cx - 9, foot - 5, 18, 2, "rung", *seed, bright=-0.08)
    for dx in (-9, 9):
        _pole(pic, [(cx + dx, foot, 1.5), (cx + dx, foot - 12, 1.9)], "leg", dx, *seed)
        cap = dome(shape, cx + dx, foot - 12.4, 2.2, 1.8, 2)
        pic.paint(cap > 0, tones(light(cap) + 0.05, SMOKED))
    pic.outline(0.5, 0.16)
    return pic.surface()


def stool_footprint(w: int, h: int) -> Rects:
    """Its four legs."""
    return [(6, h * T - 13, 20, 10)]


# ── The chest ────────────────────────────────────────────────────────────────

@cached
def chest(w: int = 2, h: int = 2, variant: int = 0, ripe: bool = True) -> object:
    """The painted chest of the bride: closed while something is hidden in it, open afterwards."""
    pic = Picture(w * T, h * T)
    seed = ("chest", variant)
    shape = pic.shape
    y, x = grid(shape)
    foot = shape[0] - 4.0
    left, right = 13.0, shape[1] - 13.0
    front, back = foot - 19, foot - 32          # upper edge of its front, and of its far side
    if not ripe:
        _open_lid(pic, left, right, back, *seed)
    for px in (left + 3, right - 3):                                    # carved feet
        _beam(pic, px - 3, foot - 4, 6, 5, "foot", px, *seed, bright=-0.06)
    _gap(pic, left + 6, foot - 3, right - left - 12, 3)
    joinery.planks(pic, int(left), int(front), int(right - left), 17, *seed, width=11,
                   colors=DOOR_WOOD, bright=0.02)
    panel = box(shape, left + 6, front + 4, right - left - 12, 9)
    worn = fractal(shape, 5, "worn", *seed)
    grain = speckle(shape, "paint", *seed)
    pic.paint(panel, tones(0.46 + 0.4 * (worn - 0.5), PAINTED, grain, 0.05))
    across, along = np.floor(x - left - 6), np.floor(y - front - 4)
    wave = np.abs(along - 4 - 2.4 * np.sin(across * 0.72)) < 1.1
    pic.paint(panel & wave & (worn > 0.34), tones(0.66 + 0.3 * (worn - 0.5), STRAW))
    pic.paint(panel & ((along < 1) | (along > 7)), STRAW.dark, 0.8)
    for px in (left, right - 5):
        _beam(pic, px, front, 5, 17, "stile", px, *seed, bright=0.04)
        joinery.studs(pic, [int(px) + 1], int(front) + 3)
        joinery.studs(pic, [int(px) + 1], int(front) + 11)
    pic.shade(box(shape, left, front, right - left, 2.4), 0.36)
    pic.shade((x > right - 3) & (y > front) & pic.mask, 0.16)
    if ripe:
        _closed_lid(pic, left, right, back, front, *seed)
    else:
        _inside(pic, left, right, back, front, *seed)
    pic.outline(0.5, 0.16)
    return pic.surface()


def _closed_lid(pic: Picture, left: float, right: float, back: float, front: float,
                *seed: object) -> None:
    """The lid: boards seen from above, a moulded edge, a cord around two knobs as a lock."""
    shape = pic.shape
    y, x = grid(shape)
    lid = box(shape, left - 2, back, right - left + 4, front - back)
    fibre = fractal(shape, (1.8, 15), "lid", *seed)
    seam = np.abs(y - back - 6.5) < 0.5
    pic.paint(lid, tones(0.60 + 0.42 * (fibre - 0.5) - 0.24 * seam + 0.08 * (y < back + 1.2),
                         SMOKED, speckle(shape, "lid", *seed, stretch=(1, 4)), 0.06))
    for px in (left + 5, right - 8):
        _beam(pic, px, back, 3, front - back, "batten", px, *seed, bright=0.08)
    _beam(pic, left - 3, front - 1, right - left + 6, 4, "edge", *seed, bright=0.12)
    middle = (left + right) / 2
    cord = [(middle, front + 1), (middle + 0.4, front + 7), (middle - 1.8, front + 12)]
    pic.paint(distance(shape, cord) < 0.9, tones(0.62 - 0.2 * (y % 2 < 1), REED))
    for dy in (1.0, 7.0):
        knob = dome(shape, middle, front + dy, 2.1, 1.9, 1.8)
        pic.shade((dome(shape, middle + 0.8, front + dy + 1, 2.5, 2.3) > 0) & pic.mask, 0.45)
        pic.paint(knob > 0, tones(light(knob) + 0.02, STUD))


def _open_lid(pic: Picture, left: float, right: float, back: float, *seed: object) -> None:
    """The lid leans against the wall; we see its bare inner side."""
    shape = pic.shape
    shadow = box(shape, right + 2, back - 11, 5, 12)
    pic.color[shadow], pic.alpha[shadow] = WALL_SHADE, 0.26
    joinery.planks(pic, int(left - 1), int(back - 14), int(right - left + 2), 15, "inner", *seed,
                   width=99, colors=joinery.OLD_TIMBER, bright=-0.02)
    for px in (left + 5, right - 8):
        _beam(pic, px, back - 13, 3, 14, "batten", px, *seed, bright=-0.02)
    _beam(pic, left - 2, back - 16, right - left + 4, 4, "rim", *seed, bright=0.12)


def _inside(pic: Picture, left: float, right: float, back: float, front: float,
            *seed: object) -> None:
    """Winter blankets, folded, and a hollow where the figs were."""
    shape = pic.shape
    y, x = grid(shape)
    hole = box(shape, left, back, right - left, front - back + 1)
    pic.paint(hole, tones(0.10 + 0.02 * (y - back), DOOR_WOOD, shape=shape))
    _beam(pic, left - 1, back, 3, front - back + 1, "l", *seed, bright=0.12)
    _beam(pic, right - 2, back, 3, front - back + 1, "r", *seed, bright=-0.06)
    piles = ((left + 3, 15.5, SAFFRON, ((2, 4, "line", MADDER), (6, 7, "line", MADDER))),
             (left + 19.5, 15.5, FLEECE, ((3, 5, "line", WALNUT), (7, 9, "line", WOAD))))
    for px, wide, dye, stripes in piles:
        slump = 1.2 * noise(shape, (99, 7), "slump", px, *seed)
        fold = (x > px) & (x < px + wide) & (y > back + 3 + slump) & (y < front)
        height = 2.6 * np.clip((y - back - 3) / 3, 0, 1) + 1.4 * fractal(shape, 6, "pile", px)
        cloth(pic, fold, y, x - px, light(height) - 0.06 - 0.02 * (y - back - 5), dye, stripes, px,
              *seed)
        pic.shade(fold & (np.abs((y - back - slump) % 4.5 - 4) < 0.5), 0.28)
    pic.shade(box(shape, left, back, right - left, 3.5), 0.5)
    _beam(pic, left - 1, front - 1, right - left + 2, 3, "lip", *seed, bright=0.16)


def chest_footprint(w: int, h: int) -> Rects:
    """The box itself."""
    return [(11, h * T - 17, w * T - 22, 13)]


# ── Stores and tools ─────────────────────────────────────────────────────────

@cached
def grain_jars(w: int = 2, h: int = 2, variant: int = 0) -> object:
    """The year's barley: two tall jars with lids and a sack that is still full."""
    pic = Picture(w * T, h * T)
    seed = ("grain", variant)
    foot = h * T - 4.0
    pottery.pithos(pic, 18, foot - 9, 42, *seed)
    _lid(pic, 18, foot - 51.5, 12.4)
    pottery.pithos(pic, 45, foot - 5, 35, *seed, colors=BUFF)
    _lid(pic, 45, foot - 40.5, 10.4)
    pic.shade(box(pic.shape, 20, foot - 14, 20, 14) & pic.mask, 0.22)
    _sack(pic, 29, foot, 9.5, 21, *seed)
    pic.outline(0.5, 0.14)
    return pic.surface()


def grain_jars_footprint(w: int, h: int) -> Rects:
    """Where the jars and the sack stand."""
    foot = h * T
    return [(6, foot - 24, 25, 13), (34, foot - 21, 24, 13), (20, foot - 13, 20, 10)]


@cached
def quern(w: int = 1, h: int = 1, variant: int = 0) -> object:
    """The hand mill: a stone hollowed by years of rubbing, barley on one side, flour below."""
    pic = Picture(w * T, h * T)
    seed = ("quern", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = 16.0, shape[0] - 5.0
    cy = foot - 11
    rough = fractal(shape, 4, "stone", *seed)
    grain = speckle(shape, "lava", *seed)
    plan = 1 + 0.16 * (noise(shape, 9, "plan", *seed) - 0.5)
    reach = np.hypot((x - cx) / (14 * plan), (y - cy) / (8.2 * plan))
    top = reach < 1
    side = np.zeros(shape, bool)
    for drop in range(1, 6):
        side |= np.roll(top, drop, 0)
    side &= ~top
    pic.paint(side, tones(0.34 - 0.012 * (x - cx) + 0.4 * (rough - 0.5), LAVA, grain, 0.10))
    pic.paint(top, tones(0.66 + 0.4 * (rough - 0.5) - 0.006 * (x - cx), LAVA, grain, 0.08))
    hollow = np.hypot((x - cx) / 11, (y - cy - 0.4) / 5.8) + 0.10 * (rough - 0.5) < 1
    pic.paint(hollow, tones(0.60 + 0.03 * (y - cy) + 0.5 * (rough - 0.5), FLEECE, grain, 0.06))
    pic.shade(hollow & (np.hypot((x - cx - 1.5) / 11, (y - cy - 1.8) / 5.8) > 1), 0.42)
    barley = hollow & (np.hypot(x - cx + 6.5, (y - cy) * 1.5) + 3 * (rough - 0.5) < 4.6)
    pic.paint(barley, tones(0.62, STRAW, speckle(shape, "corn", *seed), 0.34, shape=shape))
    stone = dome(shape, cx + 3, cy - 2.4, 7.0, 4.6, 5.4)
    pic.shade((dome(shape, cx + 4.2, cy + 0.2, 7.4, 4.6) > 0) & pic.mask, 0.45)
    pic.paint(stone > 0, tones(light(stone + 0.9 * rough) - 0.02, LAVA, grain, 0.08))
    heap = dome(shape, cx - 3, foot - 0.2, 7.0, 3.2, 3.0) * (y < foot + 2)
    pic.paint(heap > 0.2, tones(light(heap) - 0.02, FLEECE, grain, 0.03))
    for px, dy in ((4, 2), (24, 1), (21, 2), (28, -1), (18, 3)):        # flour and husks
        greenery.dot(pic, px, int(foot + dy), FLEECE.mid)
    pic.outline(0.5, 0.16)
    return pic.surface()


def quern_footprint(w: int, h: int) -> Rects:
    """The stone."""
    return [(3, h * T - 20, w * T - 6, 15)]


# A horse of baked clay on wheels, seen from the side: digits are tones of the clay, 'm' its
# painted mane and harness, 'k' the eye, 'w' and 'v' the wheels
_HORSE = (
    "...........m.....",
    "..........m66....",
    ".........mm676...",
    ".........m66k66..",
    "........mm665666.",
    "........m665..55.",
    "m......mm665.....",
    "mm66666m6664.....",
    "m.6766mm6554.....",
    "..6665mm5544.....",
    "..5555mm4443.....",
    "..554.....43.....",
    "..54......43.....",
    ".vwwv.....43.....",
    "vw44wv...........",
    "vw44wv.vwwv......",
    ".vwwv.vw44wv.....",
    "......vw44wv.....",
    ".......vwwv......",
)


@cached
def toys(w: int = 1, h: int = 1, variant: int = 0) -> object:
    """What lies beside a boy's bed: a clay horse that has lost its wheels, knucklebones."""
    pic = Picture(w * T, h * T)
    seed = ("toys", variant)
    paints = {"m": FLEECE.light, "k": GLAZED.deep, "w": SMOKED.light, "v": SMOKED.dark}
    left, top = 5, h * T - len(_HORSE) - 6
    for row, marks in enumerate(_HORSE):
        for column, mark in enumerate(marks):
            if mark != ".":
                color = paints.get(mark) or greenery.ramp_color(TERRACOTTA, int(mark) / 7)
                greenery.dot(pic, left + column, top + row, color)
    dice = rng(*seed)
    for px, py in ((23, h * T - 8), (27, h * T - 5), (22, h * T - 4)):      # knucklebones
        for dx, dy, tone in ((0, 0, 0.9), (1, 0, 0.7), (2, 0, 0.8), (0, 1, 0.5), (2, 1, 0.35)):
            greenery.dot(pic, px + dx, py + dy,
                         greenery.ramp_color(FLEECE, tone - 0.1 * dice.random()))
    pic.outline(0.4, 0.14)
    return pic.surface()


def toys_footprint(w: int, h: int) -> Rects:
    """The horse."""
    return [(6, h * T - 10, 13, 4)]
