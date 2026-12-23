"""The weaver's house: a flat roof full of dyed wool, the loom beside the door.

Everything here is on the single pixel grid (see ``paint``) and built from the same shell as
the farmhouse (see ``walls`` and ``roofing``).
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import joinery, pottery, roofing, walls
from systems.sprites.marks import dot
from systems.sprites.masonry import FIELDSTONES
from systems.sprites.paint import (
    Array, Picture, box, distance, dome, fractal, grid, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

MADDER = Ramp((84, 34, 42), (128, 50, 52), (170, 76, 66), (200, 110, 90), (226, 154, 126))
SAFFRON = Ramp((116, 70, 38), (164, 108, 46), (206, 150, 62), (230, 184, 92), (246, 214, 140))
WOAD = Ramp((40, 46, 72), (58, 72, 104), (86, 106, 140), (122, 144, 172), (166, 184, 200))
FLEECE = Ramp((126, 106, 96), (170, 150, 132), (208, 192, 168), (232, 220, 198), (248, 240, 222))
WELD = Ramp((66, 66, 38), (96, 98, 50), (132, 134, 70), (164, 166, 98), (198, 198, 140))
PACKED_CLAY = Ramp((112, 84, 66), (152, 120, 90), (190, 158, 118), (216, 188, 146), (234, 212, 176))
GREEN_PAINT = Ramp((42, 54, 48), (66, 82, 66), (96, 116, 90), (130, 148, 118), (170, 182, 152))
FIG = Ramp((44, 30, 46), (72, 46, 68), (104, 68, 88), (142, 100, 112), (186, 148, 148))

PARAPET = 84                        # from the ground to the brim of the flat roof
TERRACE = 70                        # px of roof we see behind it


@cached
def weavers_house(w: int = 6, h: int = 6, variant: int = 0, door: int = 2) -> object:
    """The weaver's: a flat roof to dry wool and figs on, her loom beside the door (6x6 tiles).

    ``door`` is the tile column of the door (2 or 3).
    """
    pic = Picture(w * T, h * T)
    seed = ("weaver", variant)
    width, base = w * T, h * T - 8
    left, right = 12, width - 12
    door_x = int(np.clip(door, 2, 3)) * T + T // 2
    brim = walls.bent(width, base - PARAPET, 0.8, 1.6, "brim", *seed)

    _terrace(pic, left, right, brim, *seed)
    walls.wall(pic, left, right, brim, base - 6, *seed, band=WOAD, care=0.10,
               worn=((right - 5, base - 42, 9, 15), (left + 4, base - 66, 9, 8),
                     (door_x + 36, base - 24, 10, 7)))
    walls.socle(pic, left, right, base, *seed)
    walls.splashed(pic, left, right, base, *seed)
    _coping(pic, left, right, brim, *seed)
    walls.rafters(pic, brim + 13, list(range(left + 10, right - 4, 17)), *seed)
    joinery.door(pic, door_x - 16, base - 57, 32, 56, *seed, paint=GREEN_PAINT, care=0.10)
    walls.threshold(pic, door_x, base, *seed)

    _cloth(pic, door_x + 23, brim, 21, 32, MADDER, *seed, stripe=FLEECE)
    _cloth(pic, door_x + 47, brim, 16, 25, SAFFRON, *seed)
    _loom(pic, door_x - 67, base + 1, 42, 57, *seed)
    _dye_vats(pic, door_x + 24, base + 1, *seed)
    ladder_x = right - 19 if door_x < 100 else left + 5
    _ladder(pic, ladder_x, base + 4, ladder_x + 6, int(brim[ladder_x]) - 13, *seed)
    pic.outline()
    return pic.surface()


def _terrace(pic: Picture, left: int, right: int, brim: Array, *seed: object) -> None:
    """The flat roof behind its parapet: packed clay, figs on mats, wool on a line."""
    shape = pic.shape
    y, x = grid(shape)
    far = brim - TERRACE - 6
    floor = (x > left) & (x < right) & (y > far[None, :] + 6) & (y < brim[None, :])
    wavy = light(3.0 * fractal(shape, (12, 18), "roof", *seed)) - 0.02
    wavy += 0.20 * (fractal(shape, 26, "stains", *seed) - 0.5)
    pic.paint(floor, tones(wavy, PACKED_CLAY, speckle(shape, "roof", *seed, stretch=(1, 2)), 0.05))
    # The low walls around it: we see the inner face of the far one, the tops of the others
    face = (x > left) & (x < right) & (y > far[None, :] + 5) & (y < far[None, :] + 14)
    lime = light(2.0 * fractal(shape, 11, "rim", *seed)) - 0.02
    grain = speckle(shape, "rim", *seed, stretch=(1, 2))
    pic.paint(face, tones(lime - 0.14, walls.LIME, grain, 0.05))
    pic.shade(floor & (y > far[None, :] + 14) & (y < far[None, :] + 17), 0.26)
    top = (x > left - 1) & (x < right + 1) & (y > far[None, :] - 1) & (y < far[None, :] + 6)
    sides = ((np.abs(x - left - 3) < 4) | (np.abs(x - right + 3) < 4)) & (y > far[None, :]) \
        & (y < brim[None, :] + 2)
    pic.shade(floor & (x > left + 7) & (x < left + 13 + 2 * noise(shape, 6, "cast", *seed)), 0.36)
    pic.paint(top | sides, tones(lime + 0.06, walls.LIME, grain, 0.05))
    pic.shade(sides & (x > left + 6) & (x < left + 7.2), 0.3)
    pic.shade(sides & (x > right - 8) & (x < right - 5.8), 0.22)

    back = int(far[len(far) // 2]) + 20
    _drying_mat(pic, left + 21, back, 40, 17, FIG, *seed)
    _awning(pic, right - 58, right - 3, back - 25, back + 22, *seed)
    _fleece(pic, right - 47, back + 27, *seed)
    _wool_line(pic, left + 16, right - 56, back + 12, back + 47, *seed)


def _coping(pic: Picture, left: int, right: int, brim: Array, *seed: object) -> None:
    """Flat slabs on the parapet that keep the rain off the wall, and their shade."""
    shape = pic.shape
    y, x = grid(shape)
    dice = rng("coping", *seed)
    under = y - brim[None, :]
    inside = (x > left - 3) & (x < right + 3)
    walls.eave_shade(pic, brim + 3, left, right, 4, "coping", *seed)
    start = left - 3.0
    while start < right + 3:
        end = start + 13 + 9 * dice.random()
        end = end if right + 3 - end > 8 else right + 4
        slab = inside & (x > start) & (x < end - 0.6)
        tone = 0.12 * (dice.random() - 0.5)
        kind = FIELDSTONES[int(dice.integers(3))]
        flat = light(1.6 * fractal(shape, 6, "slab", start, *seed)) + 0.05 + tone
        sag = dice.random() - 0.5
        pic.paint(slab & (under > -5 + sag) & (under < 1 + sag),
                  tones(flat, kind, speckle(shape, "slab", start), 0.05))
        pic.paint(slab & (under >= 1 + sag) & (under < 4 + sag),
                  tones(0.34 + tone, kind, speckle(shape, "edge", start), 0.06))
        pic.shade(inside & (np.abs(x - end) < 0.8) & (under > -5) & (under < 4), 0.45)
        start = end


def _cloth(pic: Picture, x: int, brim: Array, w: int, h: int, colors: Ramp, *seed: object,
           stripe: Ramp | None = None) -> None:
    """A dyed cloth hung over the parapet to dry, its folds pulled down by its own weight."""
    shape = pic.shape
    py, px = grid(shape)
    under = py - brim[None, :]
    hem = h + 3 * (noise(shape, (99, 6), "hem", x, *seed) - 0.5)
    drift = 1.6 * (noise(shape, (16, 99), "edge", x, *seed) - 0.5)
    where = (px > x + drift) & (px < x + w + drift) & (under > -5) & (under < hem)
    pic.shade((px > x + 2) & (px < x + w + 4) & (under > 4) & (under < hem + 4) & pic.mask, 0.34)
    folds = 3.4 * fractal(shape, (40, 5.5), "folds", x, *seed, octaves=2)
    value = light(folds) - 0.12 + 0.10 * (under < 1) - 0.06 * np.clip(under / h, 0, 1)
    fibre = speckle(shape, "weave", x, stretch=(2, 1))
    pic.paint(where, tones(value, colors, fibre, 0.05))
    if stripe:
        for low, high in ((h - 9, h - 7), (h - 5.5, h - 3.5)):
            pic.paint(where & (under > low) & (under < high), tones(value, stripe, fibre, 0.05))
    pic.shade(where & (under > 1) & (under < 2.6), 0.22)
    fringe = where & (under > hem - 2) & (px.astype(int) % 2 == 0)
    pic.shade(fringe, 0.40)


def _wool_line(pic: Picture, left: int, right: int, top: int, foot: int, *seed: object) -> None:
    """Freshly dyed skeins on a rope between two poles; the wool drips and glows in the sun."""
    shape = pic.shape
    dice = rng("wool", *seed)
    y, x = grid(shape)
    dyes = (MADDER, MADDER, MADDER, SAFFRON, SAFFRON, FLEECE, WOAD, WOAD, WELD, MADDER)
    for px in (left, right):
        joinery.pole(pic, [(px, foot, 1.8), (px + 0.6, top - 5, 1.4)], "line", px, *seed)
    for px in range(left, right):
        along = (px - left) / (right - left)
        dot(pic, px, round(top + 5 * np.sin(np.pi * along)), (112, 86, 62))
    place, index = left + 7.5, 0
    while place < right - 5:
        along = (place - left) / (right - left)
        high = top + 5 * np.sin(np.pi * along)
        long, wide = 19 + 5 * dice.random(), 3.6 + 0.7 * dice.random()
        pic.shade((dome(shape, place + 15, foot - 9, wide + 0.6, long * 0.34) > 0) & pic.mask, 0.28)
        _skein(pic, place, high - 1, wide, long, dyes[index % len(dyes)], index, *seed)
        place += wide * 2 + 0.6 + 1.6 * dice.random()
        index += 1


def _skein(pic: Picture, cx: float, top: float, wide: float, long: float, dye: Ramp,
           *seed: object) -> None:
    """A loop of yarn over a rope: two strands that belly out and close at the bottom."""
    shape = pic.shape
    y, x = grid(shape)
    down = (y - top) / long
    half = wide * (0.62 + 0.38 * np.sin(np.pi * np.clip(down * 1.15 - 0.1, 0, 1)))
    half *= np.sqrt(np.clip((1 - down) / 0.13, 0, 1)) * (down > 0)
    away = np.abs(x - cx)
    slit = 0.9 * np.sin(np.pi * np.clip((down - 0.28) / 0.6, 0, 1))
    where = (away < half) & (down < 1)
    beside = (away - half / 2 - slit / 2) / np.maximum(half / 2, 0.5)
    strand = np.sqrt(np.clip(1 - beside ** 2, 0, 1))
    yarn = 1.6 * strand + 1.2 * noise(shape, (14, 1.5), "yarn", *seed)
    value = light(yarn) - 0.05 - 0.05 * (x - cx) / wide - 0.24 * (away < slit)
    pic.paint(where, tones(value, dye, speckle(shape, "skein", *seed, stretch=(3, 1)), 0.08))
    pic.shade(where & (np.abs(down * long - 3.6) < 0.8), 0.34)


def _awning(pic: Picture, left: int, right: int, top: int, foot: int, *seed: object) -> None:
    """Reed on four sticks at the back of the roof: a place to sit and, in summer, to sleep."""
    shape = pic.shape
    y, x = grid(shape)
    low = walls.bent(shape[1], top + 23, 2.5, 1.6, "awning", *seed)
    pic.shade((x > left + 3) & (x < right) & (y > low[None, :]) & (y < foot + 1) & pic.mask, 0.46)
    couch = box(shape, left + 13, foot - 11, 34, 9)
    joinery.beam(pic, left + 12, foot - 5, 36, 4, "couch", *seed)
    pic.paint(couch, tones(light(2.2 * fractal(shape, (12, 5), "couch", *seed)) - 0.22
                           - 0.10 * (y > foot - 6), WOAD, speckle(shape, "blanket"), 0.05))
    for low_, high in ((8, 10), (24, 26)):
        pic.paint(couch & (x > left + 13 + low_) & (x < left + 13 + high), SAFFRON.mid, 0.8)
    cushion = dome(shape, left + 42, foot - 12, 6, 4, 3)
    pic.paint(cushion > 0.4, tones(light(cushion) - 0.16, MADDER))
    for px in (left + 3, right - 4):
        joinery.pole(pic, [(px, foot + 2, 1.7), (px + 0.5, top + 20, 1.5)], "awning", px, *seed)
    slope = roofing.Slope(low - 24, low, left - 3, right + 2, 2)
    roofing.thatch_slope(pic, slope, "awning", *seed, layers=2)
    for share in (0.25, 0.8):
        height = float(low[left]) - 24 + 24 * share
        joinery.pole(pic, [(left - 1, height, 1.1), (right + 1, height + 1, 1.0)], "lath", share,
                     *seed, colors=joinery.OLD_TIMBER)


def _drying_mat(pic: Picture, x: int, y: int, w: int, h: int, fruit: Ramp, *seed: object) -> None:
    """A reed mat with halved figs laid out in the sun."""
    shape = pic.shape
    dice = rng("mat", x, *seed)
    py, px = grid(shape)
    slant = (py - y) * 0.12
    mat = (px > x + slant) & (px < x + w + slant) & (py > y) & (py < y + h)
    pic.shade((px > x + 2) & (px < x + w + 4) & (py > y + 2) & (py < y + h + 2) & pic.mask, 0.30)
    weave = 0.58 + 0.12 * ((py.astype(int) % 3) == 0) - 0.12 * ((px.astype(int) % 7) == 0)
    pic.paint(mat, tones(weave, joinery.REED, speckle(shape, "mat", x, stretch=(1, 3)), 0.10))
    for row in range(int(h / 4.6)):
        for column in range(int((w - 4) / 4.6)):
            if dice.random() < 0.12:
                continue
            fx = x + 4 + column * 4.6 + dice.random() * 1.4 + row * 0.5
            fy = y + 3 + row * 4.5 + dice.random()
            fig = dome(shape, fx, fy, 1.9, 1.7, 1.8)
            pic.shade((dome(shape, fx + 0.8, fy + 0.8, 2.2, 2) > 0) & mat, 0.3)
            pic.paint(fig > 0.2, tones(light(fig) + 0.04, fruit))


def _fleece(pic: Picture, x: int, y: int, *seed: object) -> None:
    """A washed fleece spread out to bleach."""
    shape = pic.shape
    curls = noise(shape, 3.2, "curls", *seed)
    body = dome(shape, x + 15, y + 8, 17, 9.5, 5) + 2.4 * curls
    where = dome(shape, x + 15, y + 8, 17, 9.5) + 0.35 * (curls - 0.5) > 0.30
    pic.shade((dome(shape, x + 17, y + 10, 18, 10) > 0.2) & pic.mask, 0.30)
    pic.paint(where, tones(light(body) - 0.02, FLEECE, speckle(shape, "fleece", *seed), 0.05))


def _loom(pic: Picture, x: int, base: int, w: int, h: int, *seed: object) -> None:
    """An upright loom leaning at the wall: the cloth grows from the top, weights hold the warp."""
    shape = pic.shape
    dice = rng("loom", *seed)
    py, px = grid(shape)
    top = base - h
    inner, outer = x + 7, x + w - 7
    pic.shade((px > x + 6) & (px < x + w + 5) & (py > top + 5) & (py < base - 6) & pic.mask, 0.30)
    # Warp threads and the clay weights that pull them straight
    cloth_end, weights = top + 32, base - 12
    warp = (px > inner) & (px < outer) & (py > cloth_end - 2) & (py < weights)
    pic.shade(warp, 0.22)
    pic.paint(warp & (px.astype(int) % 2 == 0), tones(0.62, FLEECE, shape=shape), 0.85)
    for index, wx in enumerate(np.arange(inner + 2.5, outer - 1, 4.6)):
        wy = weights + 2 + 1.4 * dice.random()
        clay = dome(shape, wx, wy, 2.4, 3.0, 2.2)
        kind = pottery.TERRACOTTA if index % 3 else pottery.BUFF
        pic.shade((dome(shape, wx + 1, wy + 1, 2.6, 3.2) > 0) & pic.mask, 0.3)
        pic.paint(clay > 0.1, tones(light(clay) - 0.06, kind))
    # What is woven so far: a border with a pattern, then plain madder
    woven = (px > inner - 1) & (px < outer + 1) & (py > top + 4) & (py < cloth_end)
    down, across = py - top - 4, px - inner
    folds = light(1.6 * fractal(shape, (30, 9), "woven", *seed)) - 0.10
    fibre = speckle(shape, "woven", *seed, stretch=(1, 2))
    pic.paint(woven, tones(folds, MADDER, fibre, 0.05))
    zigzag = np.abs((across + 60) % 8 - 4)
    bands = ((3, 5, SAFFRON, None), (6, 12, WOAD, np.abs(down - 7 - zigzag) < 1.2),
             (6, 12, FLEECE, np.abs(down - 7 - zigzag) < 1.2), (13, 15, SAFFRON, None),
             (20, 22, FLEECE, (across.astype(int) % 4) < 2))
    for index, (low, high, dye, marks) in enumerate(bands):
        inside = woven & (down > low) & (down < high)
        if marks is not None:
            inside &= ~marks if index == 1 else marks
        pic.paint(inside, tones(folds, dye, fibre, 0.05))
    pic.shade(woven & (py > cloth_end - 1.5), 0.3)
    # The frame, and the rods that lift every other thread
    for rod in (cloth_end + 5, cloth_end + 10):
        joinery.pole(pic, [(x + 2, rod, 1.0), (x + w - 2, rod + 0.6, 1.0)], "rod", rod, *seed,
                     colors=joinery.OLD_TIMBER)
    for foot, head in ((x + 1, x + 3), (x + w - 1, x + w - 3)):
        joinery.pole(pic, [(foot, base + 2, 2.2), (head, top - 3, 1.9)], "loom", foot, *seed)
    joinery.pole(pic, [(x - 3, top + 1, 2.5), (x + w + 3, top + 2, 2.5)], "beam", *seed)
    pic.shade(woven & (py < top + 6), 0.35)


def _dye_vats(pic: Picture, x: int, base: int, *seed: object) -> None:
    """Two vats with dye on stones, and a basket of wool that waits for its turn."""
    shape = pic.shape
    y, px = grid(shape)
    pic.shade(box(shape, x, base - 6, 46, 6) & pic.mask, 0.36)
    pottery.vessel(pic, x + 9, base - 4, ((0, 6), (3, 8), (9, 10), (15, 9.4), (17, 10.4)),
                   pottery.TERRACOTTA, "vat", *seed, fill=WOAD.dark, tilt=0.3)
    pottery.vessel(pic, x + 29, base, ((0, 6), (3, 8.4), (9, 10.4), (14, 9.8), (16, 10.8)),
                   pottery.BUFF, "vat", *seed, fill=MADDER.mid, tilt=0.3)
    for cx, top, dye in ((x + 9, base - 21, WOAD), (x + 29, base - 16, MADDER)):
        glint = (((px - cx + 3) / 4) ** 2 + ((y - top - 1) / 1.2) ** 2 < 1)
        pic.paint(glint, dye.light, 0.6)
        runs = (np.abs(px - cx) < 9) & (y > top + 3) & pic.mask \
            & (y < top + 3 + 34 * (noise(shape, (99, 1.7), "runs", cx) - 0.55))
        pic.color = np.where(runs[..., None], mix(pic.color, dye.dark, 0.6), pic.color)
    joinery.pole(pic, [(x + 25, base - 16, 1.0), (x + 38, base - 37, 1.0)], "stir", *seed,
                 colors=joinery.OLD_TIMBER)


def _ladder(pic: Picture, foot_x: int, foot: int, head_x: int, head: int, *seed: object) -> None:
    """A ladder of two poles with lashed rungs, worn pale where people step."""
    shape = pic.shape
    shadow = np.minimum(distance(shape, [(foot_x + 1, foot - 6), (head_x + 9, head + 12)]),
                        distance(shape, [(foot_x + 15, foot - 6), (head_x + 21, head + 12)]))
    pic.shade((shadow < 1.6) & pic.mask, 0.28)
    count = round((foot - head) / 10)
    for rung in range(1, count):
        along = (rung + 0.1) / count
        rx, ry = foot_x + (head_x - foot_x) * along, foot + (head - foot) * along
        joinery.pole(pic, [(rx - 1, ry, 1.2), (rx + 14, ry - 0.8, 1.2)], "rung", rung, *seed,
                     colors=joinery.REED)
    for side in (0, 13):
        joinery.pole(pic, [(foot_x + side, foot, 1.9), (head_x + side, head, 1.6)], "ladder", side,
                     *seed)


def weavers_footprint(w: int, h: int) -> Rects:
    """The ground plan of the house."""
    base = h * T - 8
    return [(12, base - 74, w * T - 24, 76)]
