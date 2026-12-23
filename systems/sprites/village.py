"""Where a Greek village works, stores and rests: olive press, beehives, vine arbor, notice
board, cart, drying racks, troughs, a table laid with bread and wine.

Everything here is on the single pixel grid (see ``paint``). Stalls are in ``market.py``.
"""

from __future__ import annotations

import math

import numpy as np
import pygame

import settings as s
from systems.sprites import crops, details, greenery, joinery, pottery, wares
from systems.sprites.foliage import Leaves
from systems.sprites.masonry import FIELDSTONES, fit, joints, lay_courses, stonework
from systems.sprites.paint import (
    Picture, box, distance, dome, fractal, grid, light, limb, mix, noise, picture_of, rng,
    speckle, tones,
)
from systems.sprites.palette import BRONZE, INK, STONE, Ramp
from systems.sprites.pixel_art import cached, canvas, outline, scale, stamp
from systems.sprites.wares import ellipse
from systems.sprites.yard import CARVED

T = s.TILE
Rects = list[tuple[int, int, int, int]]

MILLSTONE = Ramp((66, 58, 60), (100, 90, 86), (138, 126, 114), (172, 160, 142), (204, 194, 172))
POMACE = Ramp((38, 30, 36), (62, 52, 44), (90, 80, 54), (124, 114, 72), (166, 158, 110))
MATS = Ramp((58, 44, 38), (90, 70, 50), (126, 102, 68), (160, 134, 92), (196, 172, 126))
OIL = (118, 112, 46)
WHITEWASH = Ramp((138, 124, 114), (178, 164, 146), (214, 202, 180), (234, 225, 206),
                 (247, 241, 226))
WATER = Ramp((38, 48, 54), (58, 72, 74), (86, 102, 100), (130, 146, 136), (192, 202, 186))
DRIED_FIG = Ramp((56, 38, 44), (88, 60, 60), (122, 88, 78), (156, 120, 100), (194, 162, 136))
SOOTY = (46, 32, 38)
SEE_THROUGH = (34, 26, 40)          # below tables and carts: the ground, in shade


def low_footprint(w: int, h: int) -> Rects:
    """Something about half a tile deep that fills its width."""
    return [(4, h * T - 17, w * T - 8, 14)]


def press_footprint(w: int, h: int) -> Rects:
    """The basin of the mill, or the bed of the press, with what stands beside it."""
    return [(6, h * T - 26, w * T - 12, 18)]


# ── The vine arbor ───────────────────────────────────────────────────────────

ARBOR_FOOT = (92, 54)               # where the near and the far posts stand, in 96 px
ARBOR_BEAM = (35, 5)                # and the beams on them


@cached
def grape_arbor(w: int = 3, h: int = 3, variant: int = 0) -> pygame.Surface:
    """Rough posts and poles roofed by an old vine; there is room to sit in its shade."""
    pic = Picture(w * T, h * T)
    seed = ("arbor", w, variant)
    dice = rng(*seed)
    shape = pic.shape
    width, down = shape[1], h * T - 96
    near, far = down + ARBOR_BEAM[0], down + ARBOR_BEAM[1]
    foot, back = down + ARBOR_FOOT[0], down + ARBOR_FOOT[1]
    flip = variant % 2 == 1
    for x in (13, width - 14):
        joinery.pole(pic, [(x, back, 2.1), (x + 0.6, far, 1.8)], "far", *seed,
                     colors=joinery.OLD_TIMBER)
    joinery.pole(pic, [(5, far + 1, 1.8), (width - 5, far, 1.7)], "far beam", *seed,
                 colors=joinery.OLD_TIMBER)
    y, x = grid(shape)
    pic.shade(pic.mask & (y < back - 6), 0.32)      # in the shade of the leaves
    spots = np.linspace(9, width - 9, max(4, w * 3 - 1))
    for spot in spots:                              # the poles the vine lies on
        lean = 2.4 * (dice.random() - 0.5)
        joinery.pole(pic, [(spot + lean, far - 1, 1.3), (spot, near + 3.5, 1.6)], "rafter", *seed,
                     colors=joinery.OLD_TIMBER)
    side = 7 if flip else width - 8
    for px in (6, width - 7):
        crook = 2.2 * (dice.random() - 0.5)
        joinery.pole(pic, [(px, foot + 1, 3.0), (px + crook, down + 64, 2.6),
                           (px + 0.4, near - 2, 2.4)], "near", *seed)
    joinery.pole(pic, [(1.5, near + 0.6, 2.3), (width / 2, near + 1.4, 2.2),
                       (width - 1.5, near, 2.1)], "beam", *seed)
    pic.shade(pic.mask & (y > near + 2.4) & (y < near + 9), 0.28)

    inward = 1 if flip else -1
    trunk = [(side + 4 * inward, foot + 1, 4.0), (side + 2.4 * inward, foot - 12, 3.1),
             (side - 2.2 * inward, foot - 25, 2.6), (side + 2.6 * inward, foot - 40, 2.3),
             (side - 0.5 * inward, near - 1, 2.0), (side + 12 * inward, near - 9, 1.7),
             (side + 34 * inward, near - 13, 1.4), (side + 62 * inward, near - 8, 1.0)]
    body = limb(shape, trunk)
    pic.shade((np.roll(body, (1, 2), (0, 1)) > 0.4) & pic.mask, 0.38)
    bark = fractal(shape, (7, 2), "vine", *seed)
    pic.paint(body > 0.4, tones(light(body + 1.6 * bark) - 0.10, crops.VINE_WOOD,
                                speckle(shape, "vine", *seed, stretch=(4, 1)), 0.12))

    canopy = Leaves(shape, *seed)
    rows = 5
    for row in range(rows):                         # far leaves first, near ones hang over
        v = row / (rows - 1)
        cy = far + 1.5 + v * (near - far - 3)
        count = w * 3 + row % 2
        start, end = 6 + 7 * dice.random(), width - 7 - 7 * dice.random()
        for i in range(count):
            u = (i + 0.5 + 0.35 * (dice.random() - 0.5)) / count
            if dice.random() < 0.18 and 0 < i < count - 1:
                continue                            # the ground, or a pole, shows through
            cx = start + 4 + u * (end - start - 8)
            bright = 0.86 - 0.22 * u - 0.10 * v + 0.12 * (dice.random() - 0.5)
            autumn = dice.uniform(0.5, 1.0) if dice.random() < 0.15 else dice.uniform(-0.2, 0.25)
            canopy.spray("vine", cx, cy + 4 * (dice.random() - 0.5), 6.4 + 2.6 * dice.random(),
                         4.4 + 1.6 * v, 6.2, low=0.30 * bright, high=bright, density=0.85,
                         fill=0.55, droop=0.5 + 0.4 * v, shade=0.34, hue=autumn)
    canopy.onto(pic, crops.VINE_LEAF, crops.VINE_RED, shade=0.44)
    picks = [i for i in range(w * 3) if dice.random() < 0.74]
    for i in picks:                                 # grapes hang from between the poles
        gx = 10 + (i + 0.7 * dice.random()) / (w * 3) * (width - 22)
        crops.bunch(pic, gx, near + 3 + 5 * dice.random(), long=dice.random() < 0.7)
    hanging = Leaves(shape, "hanging", *seed)
    for i in range(w * 4):
        gx = 9 + (i + dice.random()) / (w * 4) * (width - 18)
        hanging.spray("vine", gx, near + 3 + 2.4 * dice.random(), 4.6, 2.6, 6, low=0.22, high=0.56,
                      density=0.8, fill=0.2, droop=0.9, shade=0.2,
                      hue=0.7 if dice.random() < 0.16 else 0.0)
    for _ in range(2):                              # a shoot that nobody has cut
        gx = 14 + dice.random() * (width - 28)
        i = np.arange(5)
        hanging.put("vine", 4.6, gx + 1.4 * np.sin(i * 1.7), near + 7 + 3.0 * i,
                    1.57 + 0.9 * np.where(i % 2, 1, -1), 0.5 - 0.02 * i)
    hanging.onto(pic, crops.VINE_LEAF, crops.VINE_RED, shade=0.3)
    pic.outline(0.46, 0.12)
    return pic.surface()


def arbor_footprint(w: int, h: int) -> Rects:
    """Only the near posts block: the shade between them is for people."""
    return [(2, h * T - 10, 9, 7), (w * T - 13, h * T - 10, 11, 7)]


# ── Olives ───────────────────────────────────────────────────────────────────

@cached
def olive_press(w: int = 3, h: int = 3, variant: int = 0) -> pygame.Surface:
    """What turns olives into oil: 0 the mill that crushes them, 1 the lever that presses.

    The mill's basin fills two tiles; with three there is room for the full baskets beside it.
    The lever press needs three.
    """
    pic = Picture(w * T, h * T)
    seed = ("press", w, variant)
    if variant % 2 and w > 2:
        _lever_press(pic, h * T - 4, *seed)
    else:
        _olive_mill(pic, w * T - 32, h * T - 5, *seed)
        if w > 2:
            foot = h * T - 6
            wares.full_basket(pic, 21, foot - 13, 11, 10, 1.5,
                              (wares.OLIVE, wares.OLIVE, wares.BLACK_OLIVE), *seed)
            wares.full_basket(pic, 13, foot, 10.5, 9, 1.5,
                              (wares.BLACK_OLIVE, wares.BLACK_OLIVE, wares.OLIVE), "2", *seed)
    pic.outline(0.5, 0.16)
    return pic.surface()


def _olive_mill(pic: Picture, cx: float, foot: float, *seed: object) -> None:
    """A round basin of stone; a millstone on a beam goes round in it, pushed or pulled."""
    shape = pic.shape
    y, x = grid(shape)
    tall, rim_y = 15, foot - 13 - 15
    pottery.vessel(pic, cx, foot - 11.5, ((0, 26), (4, 27), (11, 27.6), (tall, 28.6)), MILLSTONE,
                   *seed, mouth=False, tilt=0.44, bright=-0.04)
    rough = fractal(shape, 5, "basin", *seed)
    side = pic.mask & (y > rim_y)
    pic.shade(side & (noise(shape, (26, 3), "oil runs", *seed) > 0.72), 0.16, POMACE.deep)
    pic.shade(side & (rough < 0.36), 0.16)
    ring = ellipse(pic, cx, rim_y, 29, 12.6)
    pic.paint(ring, tones(light(1.8 * rough) + 0.06 - 0.003 * (x - cx), MILLSTONE,
                          speckle(shape, "ring", *seed), 0.06))
    trough = ellipse(pic, cx, rim_y + 0.8, 23.6, 9.6)
    pic.paint(trough, tones(0.42 + 0.02 * (y - rim_y), MILLSTONE, shape=shape))
    mash = ellipse(pic, cx, rim_y + 2.4, 22.4, 8.6) & trough
    pulp = fractal(shape, 3, "pulp", *seed)
    pic.paint(mash, tones(light(3 * pulp) - 0.16, POMACE, speckle(shape, "pulp", *seed), 0.10))
    pic.paint(mash & (noise(shape, 2, "gloss", *seed) > 0.80), (186, 178, 118), 0.55)
    pic.shade(trough & (y < rim_y - 4), 0.46)
    pic.shade(trough & (x < cx - 14), 0.22)
    # The drum in the middle and its post
    pottery.vessel(pic, cx - 3, rim_y + 3, ((0, 7), (6, 6.4), (8, 6)), MILLSTONE, "drum", *seed,
                   mouth=False, tilt=0.4)
    pic.paint(ellipse(pic, cx - 3, rim_y - 5, 6.2, 2.6), tones(0.72, MILLSTONE, shape=shape))
    joinery.pole(pic, [(cx - 3, rim_y - 3, 2.6), (cx - 2.6, rim_y - 26, 2.2)], "post", *seed)
    joinery.pole(pic, [(cx - 14, rim_y - 17.4, 1.9), (cx - 3, rim_y - 15.6, 2.0)], "beam end",
                 *seed)
    # The stone: a thick wheel, its worn face towards us
    sx, sy, rx, ry, thick = cx + 13, rim_y - 9.4, 9.4, 14.2, 7
    pic.shade(ellipse(pic, sx + 1, rim_y + 5, 12, 4) & trough, 0.5)
    rim = np.zeros(shape, bool)
    for step in range(thick * 2 + 1):
        rim |= ellipse(pic, sx - step / 2, sy - step * 0.16, rx, ry)
    front = ellipse(pic, sx, sy, rx, ry)
    pic.paint(rim, tones(light(1.4 * rough) - 0.10 - 0.016 * (y - sy), MILLSTONE,
                         speckle(shape, "tread", *seed, stretch=(1, 3)), 0.09))
    away = np.hypot((x - sx) / rx, (y - sy) / ry)
    dish = 1.6 * np.cos(np.clip(away, 0, 1) * 5.4)
    pic.paint(front, tones(light(dish + 1.6 * rough) + 0.02, MILLSTONE,
                           speckle(shape, "face", *seed), 0.06))
    pic.shade(rim & ~front & (away < 1.12), 0.24)
    pic.shade((rim | front) & (y > sy + ry * 0.62), 0.34, POMACE.dark)
    joinery.pole(pic, [(sx - 1, sy, 2.2), (sx + 10, sy + 3.2, 2.0),
                       (shape[1] - 1, sy + 5.4, 1.7)], "push", *seed)
    pin = distance(shape, [(sx + 4.4, sy - 2.6), (sx + 3.4, sy + 5)]) < 1.2
    pic.paint(pin, tones(0.70 - 0.05 * (y - sy), joinery.LOG_OLD))
    _lashing(pic, cx - 2.8, rim_y - 15.8, 3.6, 2.6)



def _lashing(pic: Picture, cx: float, cy: float, rx: float, ry: float) -> None:
    """Rope wound around two crossing timbers."""
    y, x = grid(pic.shape)
    where = (np.abs(x - cx) < rx) & (np.abs(y - cy) < ry) & pic.mask
    pic.paint(where, tones(0.64 - 0.28 * ((x.astype(int) + y.astype(int)) % 3 < 1), joinery.REED))


def _lever_press(pic: Picture, foot: float, *seed: object) -> None:
    """A tree trunk held down at one end and weighted at the other squeezes a pile of mats."""
    shape = pic.shape
    y, x = grid(shape)
    dice = rng("lever", *seed)
    # Two posts hold the short end of the lever down
    joinery.pole(pic, [(8, foot - 7, 3.2), (8.6, foot - 66, 2.8)], "far post", *seed,
                 colors=joinery.OLD_TIMBER)
    # The bed: a slab with a channel and a spout, on rough stones
    bed_x, bed_y = 36, foot - 15
    blocks = lay_courses(bed_x - 17, bed_x + 17, bed_y + 3, foot - 1, (6.5, 11), "bed", *seed)
    color, body = stonework(fit(shape, blocks, "bed", *seed), "bed", *seed, bright=-0.06)
    base = box(shape, bed_x - 17, bed_y + 2, 34, foot - bed_y - 3)
    pic.paint(base, joints(shape, *seed))
    pic.paint(base & body, color)
    pic.shade(base & (y < bed_y + 8), 0.36)
    slab, side = ellipse(pic, bed_x, bed_y, 20.5, 8), np.zeros(shape, bool)
    slab |= box(shape, bed_x + 12, bed_y + 0.6, 13.5, 5.4)          # the spout
    for drop in range(1, 5):
        side[drop:] |= slab[:-drop]
    rough = fractal(shape, 5, "slab", *seed)
    pic.paint(side & ~slab, tones(0.34 + 0.3 * (rough - 0.5), MILLSTONE))
    pic.paint(slab, tones(light(1.6 * rough) + 0.04, MILLSTONE, speckle(shape, "slab", *seed),
                          0.06))
    channel = np.abs(np.hypot((x - bed_x) / 17, (y - bed_y) / 6) - 1) < 0.11
    channel |= (np.abs(y - bed_y - 3.2) < 1.2) & (x > bed_x + 14) & (x < bed_x + 26)
    pic.paint(channel & slab, tones(0.42, Ramp(*(tuple(int(c * k) for c in OIL) for k in
                                                 (0.4, 0.6, 0.9, 1.3, 1.7))), shape=shape))
    pic.shade(ellipse(pic, bed_x + 1, bed_y + 1, 15, 5.4) & slab, 0.44)
    # Woven bags full of mash, one on the other, dripping
    level = bed_y - 0.5
    for i in range(5):
        rx, high = 12.8 - 2.2 * dice.random(), 3.8 + 0.8 * dice.random()
        shift = 2.4 * (dice.random() - 0.5)
        pic.shade(ellipse(pic, bed_x + shift + 0.6, level + 1, rx + 0.8, 5) & pic.mask, 0.6)
        edge = ellipse(pic, bed_x + shift, level, rx, 4.6) | \
            (box(shape, bed_x + shift - rx, level - high, 2 * rx, high)
             & (np.abs(x - bed_x - shift) < rx - 0.8 * (np.abs(y - level + high / 2) > high * 0.3)))
        weave = 0.12 * ((x + 2 * y).astype(int) % 3 < 1)
        pic.paint(edge, tones(0.46 - 0.028 * (x - bed_x) + weave - 0.3 * (
            y > level + 4.6 * np.sqrt(np.clip(1 - ((x - bed_x - shift) / rx) ** 2, 0, 1)) - 1.2),
            MATS))
        level -= high
        pic.paint(ellipse(pic, bed_x + shift, level, rx, 4.6),
                  tones(0.60 - 0.014 * (x - bed_x) + weave, MATS))
    drip = (np.abs(x - bed_x) < 12) & (y > level + 5) & (y < bed_y + 4) \
        & (noise(shape, (30, 2), "drips", *seed) > 0.70)
    pic.paint(drip & pic.mask, OIL, 0.42)
    block = box(shape, bed_x - 9, level - 5, 18, 5) | ellipse(pic, bed_x, level, 9, 2.4)
    pic.paint(block, tones(0.42 - 0.02 * (x - bed_x), joinery.LOG_OLD,
                           speckle(shape, "block", *seed, stretch=(1, 4)), 0.08))
    pic.paint(ellipse(pic, bed_x, level - 5, 9, 2.6), tones(0.70, joinery.LOG_OLD, shape=shape))
    # The lever, a trunk with its bark off
    beam_y = level - 8.6
    end = pic.shape[1] - 2
    lever = [(3, beam_y - 1.6, 4.6), (bed_x, beam_y, 4.3), (end - 12, beam_y + 3.2, 3.4),
             (end, beam_y + 4.4, 3.0)]
    joinery.pole(pic, lever, "lever", *seed, colors=joinery.TIMBER)
    for knot in (20, 58):
        pic.shade(ellipse(pic, knot, beam_y + 0.4, 1.8, 1.2), 0.4)
    joinery.pole(pic, [(15, foot + 1, 3.4), (14.4, foot - 64, 2.9)], "near post", *seed)
    pin = distance(shape, [(6, beam_y - 7.4), (18, beam_y - 6.6)]) < 1.7
    pic.paint(pin, tones(0.66 - 0.1 * (y - beam_y + 7), joinery.LOG_OLD))
    for tie in (beam_y - 12, foot - 56):
        _lashing(pic, 11.4, tie, 6.4, 1.8)
    # Field stones hang from its long end
    for hx, low, rx, ry in ((end - 21, foot - 11, 6.4, 8), (end - 7, foot - 8, 7, 8.8)):
        top_y = beam_y + 3.4
        for dx in (-1.8, 1.8):
            pic.paint(distance(shape, [(hx + dx, top_y - 4), (hx + dx * 1.6, low - ry + 3)]) < 0.8,
                      tones(0.56 - 0.24 * ((y.astype(int)) % 3 < 1), joinery.REED))
        bulge = 1.4 * (noise(shape, 6, "bulge", hx) - 0.5)
        rock = np.minimum(dome(shape, hx, low, rx + bulge, ry + bulge, 7), 4.4) \
            + 1.6 * fractal(shape, 5, hx, *seed)
        where = dome(shape, hx, low, rx + bulge, ry + bulge) > 0
        pic.paint(where, tones(light(rock) - 0.13, MILLSTONE, speckle(shape, "weight", hx), 0.07))
        around = where & (np.abs(y - low + 0.2 * ry - 0.05 * (x - hx) ** 2) < 1)
        pic.shade(np.roll(around, 1, 0) & where, 0.4)
        pic.paint(around, tones(0.60 - 0.24 * (x.astype(int) % 3 < 1), joinery.REED))
    pottery.vessel(pic, bed_x + 25, foot + 1, pottery.scaled(pottery.PITHOS, 13, 7.4),
                   pottery.TERRACOTTA, "catch", *seed, fill=OIL)


# ── Bees ─────────────────────────────────────────────────────────────────────

HIVE_FRAMES = 12
HIVE_FRAME_MS = 130
_BEES = 9
BEE = ((226, 170, 72), (58, 40, 38))


@cached
def beehives(w: int = 2, h: int = 2, variant: int = 0, frame: int = 0) -> pygame.Surface:
    """Clay tubes lying on a stone bench, their closed ends to the sun; bees come and go."""
    pic = picture_of(_hives(w, h, variant))
    height, width = pic.shape
    for i in range(_BEES):
        dice = rng("bee", i, variant)
        way, a, b = math.tau * (frame / HIVE_FRAMES + dice.random()), *dice.integers(1, 3, 2)
        x = width * (0.1 + 0.8 * dice.random()) + 6 * math.sin(a * way)
        y = height * (0.14 + 0.5 * dice.random()) + 4 * math.sin(b * way + 2)
        greenery.dot(pic, int(x), int(y), BEE[0])
        greenery.dot(pic, int(x) + (1 if math.cos(way) < 0 else -1), int(y), BEE[1])
    return pic.surface()


@cached
def _hives(w: int, h: int, variant: int) -> pygame.Surface:
    pic = Picture(w * T, h * T)
    shape = pic.shape
    seed = ("hives", w, variant)
    dice = rng(*seed)
    y, x = grid(shape)
    foot, left, right = h * T - 3, 3, w * T - 3
    top = foot - 17
    blocks = lay_courses(left, right, top + 2, foot + 1, (7.5, 13), *seed)
    color, body = stonework(fit(shape, blocks, *seed), *seed, bright=-0.04)
    bench = box(shape, left, top, right - left, foot - top - 1 + dice.random())
    pic.paint(bench, joints(shape, *seed))
    pic.paint(bench & body, color)
    slab = (y > top - 5) & (y < top + 2.4 + noise(shape, (99, 8), "slab", *seed)) \
        & (x > left - 1.4) & (x < right + 1.4)
    rough = fractal(shape, 6, "slab", *seed)
    pic.paint(slab, tones(light(1.6 * rough) - 0.26 * (y > top), FIELDSTONES[2],
                          speckle(shape, "slab", *seed), 0.05))
    pic.shade(bench & ~slab & (y < top + 6), 0.4)

    r = 8.6
    count = int((right - left) // (2 * r + 1))
    gap = (right - left) / count
    rows = [[(left + gap * (i + 0.5), top - r + 1.6) for i in range(count)],
            [(left + gap * (i + 1), top - 2.7 * r + 2.4) for i in range(count - 1)]]
    _brushwood(pic, rows[1][0][0] - r - 4, rows[1][-1][0] + r + 4, rows[1][0][1] - r - 7,
               rows[1][0][1] - r + 3, *seed)
    for row in reversed(rows):
        for cx, cy in row:
            _hive_end(pic, cx + dice.random() - 0.5, cy, r, *seed)
    pic.outline(0.5, 0.16)
    return pic.surface()


def _hive_end(pic: Picture, cx: float, cy: float, r: float, *seed: object) -> None:
    """The mouth of one tube: its thick rim, a lid sealed with mud, the slot the bees use."""
    seed = (*seed, cx, cy)
    dice = rng("hive", *seed)
    y, x = grid(pic.shape)
    clay = pottery.TERRACOTTA if dice.random() < 0.6 else pottery.BUFF
    away = np.hypot(x - cx, y - cy)
    tube = np.zeros(pic.shape, bool)                # the tube runs back, away from us
    for step in range(1, 6):
        tube |= np.hypot(x - cx, y - cy + step) < r
    pic.paint(tube, tones(0.50 - 0.030 * (x - cx), clay, speckle(pic.shape, *seed), 0.06))
    pic.shade((np.hypot(x - cx - 1.4, y - cy - 1.2) < r + 0.4) & pic.mask, 0.42)
    pic.paint(away < r, tones(0.56 - 0.032 * (x - cx) - 0.036 * (y - cy), clay,
                              speckle(pic.shape, "rim", *seed), 0.05))
    pic.shade((away < r - 1.6), 0.5, clay.deep)
    mud = fractal(pic.shape, 4, "mud", *seed)
    lid = away < r - 2.2
    pic.paint(lid, tones(light(1.6 * mud) - 0.04 - 0.020 * (x - cx), FIELDSTONES[1],
                         speckle(pic.shape, "lid", *seed), 0.05))
    pic.shade(lid & (y < cy - r + 4.4), 0.3)
    hole_x = cx + 3 * (dice.random() - 0.5)
    pic.shade(lid & (np.hypot((x - hole_x) / 3.6, (y - cy - 3.6) / 3) < 1), 0.26, (92, 62, 30))
    pic.paint(np.hypot((x - hole_x) / 1.5, (y - cy - 3.4) / 1.1) < 1, SOOTY)


def _brushwood(pic: Picture, left: float, right: float, top: float, foot: float,
               *seed: object) -> None:
    """A mat of reeds that keeps the noon sun off, held down by stones."""
    shape = pic.shape
    y, x = grid(shape)
    ragged = 3.2 * (noise(shape, (99, 3), "ragged", *seed) - 0.5)
    where = (x > left + 1.4 * np.sin(y)) & (x < right + 1.2 * np.sin(1.7 * y)) \
        & (y > top + ragged * 0.6 + 1.6 * np.abs(x - (left + right) / 2) / (right - left)) \
        & (y < foot + 2 + ragged)
    stalks = fractal(shape, (14, 1.7), "stalks", *seed)
    pic.paint(where, tones(0.62 + 0.8 * (stalks - 0.5) - 0.026 * (y - top), joinery.REED,
                           speckle(shape, "stalks", *seed, stretch=(5, 1)), 0.10))
    pic.shade(where & (np.abs(y - top - 5) < 0.7), 0.4)
    for cx, rx in ((left + 9, 4.4), (right - 10, 5)):
        rock = dome(shape, cx, top + 3.4, rx, 3.2, 3.6)
        pic.shade((np.roll(rock, (1, 1), (0, 1)) > 0) & where, 0.42)
        pic.paint(rock > 0.3, tones(light(rock + noise(shape, 3, cx)) - 0.08, FIELDSTONES[0]))


# ── News ─────────────────────────────────────────────────────────────────────

_GOAT = ("k...k....", ".kk......", "kkkkkkkk.", "..kkkkkkk", "..kk..k.k", "..k.k.k.k")


@cached
def notice_board(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """A whitened board with painted lines, the village's news, under a little roof of boards."""
    pic = Picture(w * T, h * T)
    shape = pic.shape
    seed = ("notices", w, variant)
    dice = rng(*seed)
    y, x = grid(shape)
    foot, width = h * T - 3, w * T
    for px in (9, width - 9):
        joinery.pole(pic, [(px, foot + 1, 2.6), (px + dice.random() - 0.5, 9, 2.2)], "post", *seed)
    left, right, top, low = 6, width - 6, 17, 44
    board = box(shape, left, top, right - left, low - top)
    grain = fractal(shape, (2, 20), "board", *seed)
    pic.paint(board, tones(0.70 + 0.3 * (grain - 0.5) - 0.05 * (x - left) / width, WHITEWASH,
                           speckle(shape, "board", *seed, stretch=(1, 5)), 0.05))
    for seam in (26, 35):
        pic.shade(board & (np.abs(y - seam - 0.5) < 0.6), 0.22)
    bare = board & (fractal(shape, (3, 8), "flakes", *seed) > 0.70)
    pic.paint(bare, tones(0.62 + 0.4 * (grain - 0.5), joinery.OLD_TIMBER))
    column = left + 4
    for wide, ink in ((15, (122, 58, 50)), (width - 41, (74, 56, 54))):
        for row, line in enumerate(range(top + 4, low - 4, 3)):
            end = column + wide - (0 if dice.random() < 0.7 else wide * 0.4 * dice.random())
            if wide != 15 and row > 3:
                break
            cx = column
            while cx < end:                         # words, a dab for every letter or two
                size = int(dice.integers(1, 4))
                here = box(shape, cx, line, size, 2 if row == 0 else 1.2)
                pic.paint(here & board & ~bare, ink if row == 0 else (74, 56, 54), 0.78)
                cx += size + 1
        column += wide + 4
    for j, line in enumerate(_GOAT):                # the one they are looking for
        for i, mark in enumerate(line):
            if mark == "k":
                greenery.dot(pic, right - 17 + i, low - 11 + j, (112, 62, 48))
    joinery.beam(pic, left - 2, low - 1, right - left + 4, 3, "ledge", *seed, bright=0.06)
    for px in (left - 1, right - 2):
        joinery.beam(pic, px, top, 3, low - top, "frame", *seed, colors=joinery.OLD_TIMBER)
    pic.shade(board & (y < top + 6), np.clip(1 - (y - top) / 6, 0, 1) * 0.5)
    # The roof: overlapping boards, a ridge pole, moss
    for row, (ry, inset) in enumerate(((14, 0), (9, 1.5), (4.4, 3))):
        cx = 1 + inset
        while cx < width - 2 - inset:
            wide = 7 + 4 * dice.random()
            end = min(cx + wide, width - 1 - inset)
            shingle = box(shape, cx, ry - 5.4, end - cx - 0.4, 6.6 + dice.random())
            tone = 0.62 + 0.18 * (dice.random() - 0.5) - 0.004 * (cx - 20)
            pic.paint(shingle, tones(tone + 0.08 - 0.30 * (y > ry + 0.4) + 0.2 * (y < ry - 4),
                                     joinery.TIMBER if dice.random() < 0.4 else joinery.OLD_TIMBER,
                                     speckle(shape, "shingle", cx, *seed, stretch=(4, 1)), 0.12))
            pic.shade(shingle & (x > end - 1.4), 0.34)
            cx = end
        pic.shade((y > ry + 1) & (y < ry + 3.4) & pic.mask & (row > 0), 0.3)
    joinery.pole(pic, [(3.6, 2.6, 1.5), (width - 3.6, 2.2, 1.5)], "ridge", *seed)
    moss = (fractal(shape, 5, "moss", *seed) > 0.64) & (y < 15) & pic.mask
    pic.color = np.where(moss[..., None], mix(pic.color, (124, 126, 72), 0.45), pic.color)
    pic.outline(0.5, 0.16)
    return pic.surface()


def board_footprint(w: int, h: int) -> Rects:
    """Its two posts and the narrow strip between them."""
    return [(6, h * T - 9, w * T - 12, 6)]


# ── The cart ─────────────────────────────────────────────────────────────────

@cached
def cart(w: int = 3, h: int = 2, variant: int = 0) -> pygame.Surface:
    """A two-wheeled cart without its donkey, the shafts on the ground: 0 wine jars, 1 straw."""
    pic = Picture(w * T, h * T)
    shape = pic.shape
    seed = ("cart", w, variant)
    dice = rng(*seed)
    y, x = grid(shape)
    foot = h * T - 4
    axle_x, axle_y, r = w * T - 38, foot - 13, 13.5
    left, right, floor = axle_x - 26, axle_x + 29, axle_y - 9

    _wheel(pic, axle_x + 7, axle_y - 6, r - 0.6, "far", *seed)
    pic.shade(pic.mask, 0.52)

    joinery.pole(pic, [(left + 16, floor - 3, 1.8), (left - 8, foot - 14, 1.7), (4, foot - 6, 1.5)],
                 "far shaft", *seed, colors=joinery.OLD_TIMBER)
    # The far side of the box, then the load, then the near side
    joinery.beam(pic, left + 2, floor - 13, right - left - 4, 3, "far rail", *seed,
                 colors=joinery.OLD_TIMBER)
    if variant % 2:
        _straw_load(pic, (left + right) / 2, floor - 3, (right - left) / 2, *seed)
    else:
        for i, u in enumerate((0.13, 0.31, 0.50, 0.70, 0.88)):
            pottery.amphora(pic, left + u * (right - left), floor - 5 - i % 2, 23 + i % 3, i, *seed,
                            colors=pottery.BUFF if i % 3 else pottery.TERRACOTTA,
                            lean=2.4 * (dice.random() - 0.4), painted=i == 3)
        for i, u in enumerate((0.22, 0.41, 0.60, 0.80)):
            pottery.amphora(pic, left + u * (right - left), floor - 1, 22 + i % 2, "near", i, *seed,
                            colors=pottery.TERRACOTTA if i % 2 else pottery.BUFF,
                            lean=2.6 * (dice.random() - 0.5), painted=i == 0)
        straw = box(shape, left + 2, floor - 10, right - left - 4, 8) \
            & (noise(shape, (4, 3), "stuffing", *seed) > 0.42 - 0.05 * (y - floor + 6))
        pic.paint(straw, tones(0.56 + 0.5 * (fractal(shape, (2, 5), "straw", *seed) - 0.5),
                               joinery.REED, speckle(shape, "straw", *seed, stretch=(1, 4)), 0.14))
    _hurdle(pic, left, right, floor - 9, floor, *seed)
    joinery.beam(pic, left - 3, floor - 1, right - left + 6, 4, "bed", *seed, bright=0.04)
    joinery.pole(pic, [(left + 20, floor + 2.4, 2.2), (left - 6, foot - 9, 2.0),
                       (3, foot - 0.5, 1.7)], "shaft", *seed)
    pic.shade(pic.mask & (y > floor + 3) & (y < floor + 7) & (x > left) & (x < right), 0.3)
    _wheel(pic, axle_x, axle_y, r, *seed)
    pic.outline(0.5, 0.16)
    return pic.surface()


def _wheel(pic: Picture, cx: float, cy: float, r: float, *seed: object) -> None:
    """A farm wheel of the time: no spokes, one stout bar across and two thinner ones."""
    y, x = grid(pic.shape)
    turn = 0.5
    along = (x - cx) * math.cos(turn) + (y - cy) * math.sin(turn)
    across = (y - cy) * math.cos(turn) - (x - cx) * math.sin(turn)
    away = np.hypot(x - cx, y - cy)
    inside = away < r - 1
    grain = speckle(pic.shape, "wheel", *seed)
    lit = 0.62 - 0.020 * (x - cx) - 0.022 * (y - cy)
    behind = np.roll(np.roll(away, 2, 0), 1, 1)
    pic.shade((np.abs(behind - r + 1.6) < 1.6) & pic.mask & (away > r), 0.4)
    for offset in (-4.8, 4.8):                      # the thin bars run through the stout one
        bar = inside & (np.abs(along - offset) < 1.0)
        pic.paint(bar, tones(lit - 0.06, joinery.TIMBER, grain, 0.06))
    stout = inside & (np.abs(across) < 2.2)
    pic.paint(stout, tones(lit + 0.04 - 0.16 * (across > 1.4), joinery.TIMBER, grain, 0.06))
    rim = (away > r - 3.4) & (away < r)
    facing = np.where(away > r - 1.2, 0.10, -0.06)
    pic.paint(rim, tones(lit + facing, joinery.TIMBER, grain, 0.06))
    joint = np.abs(np.sin(1.5 * (np.arctan2(y - cy, x - cx) - 0.9)))
    pic.shade(rim & (joint < 0.06), 0.5)            # the rim is made of three pieces
    pic.shade((away < 3.6) & (away > 2.6), 0.4)
    pic.paint(away < 2.8, tones(0.70 - 0.08 * (x - cx + y - cy), joinery.LOG_OLD))
    greenery.dot(pic, int(cx), int(cy), joinery.TIMBER.deep)


def _hurdle(pic: Picture, left: float, right: float, top: float, foot: float,
            *seed: object) -> None:
    """The low woven side of a cart."""
    shape = pic.shape
    y, x = grid(shape)
    wavy = 1.2 * (noise(shape, (99, 6), *seed) - 0.5)
    where = (x > left) & (x < right) & (y > top + wavy) & (y < foot)
    pic.shade((x > left + 1) & (x < right) & (y > top - 2) & (y < top + 1) & pic.mask, 0.3)
    row = np.floor((y - top) / 2.7)
    phase = np.cos(np.pi * ((x - left) / 7.2 + row))
    into = ((y - top) / 2.7) % 1
    pic.paint(where, tones(0.48 + 0.17 * phase - 0.24 * (into > 0.68), joinery.WICKER,
                           speckle(shape, "hurdle", *seed, stretch=(1, 4)), 0.10))
    stakes = where & (np.abs((x - left + 3.6) % 7.2 - 3.6) < 1.1) & (phase * 1.0 < 0.3)
    pic.paint(stakes, tones(0.52, joinery.OLD_TIMBER, shape=shape))
    for px in (left + 1, right - 1):
        joinery.pole(pic, [(px, foot, 1.7), (px, top - 5, 1.5)], "stake", *seed)


def _straw_load(pic: Picture, cx: float, base: float, half: float, *seed: object) -> None:
    """A load of barley straw, higher than its cart, tied down with a rope."""
    shape = pic.shape
    y, x = grid(shape)
    ragged = 2.4 * (noise(shape, 2.4, "edge", *seed) - 0.5)
    pile = dome(shape, cx, base + 4, half + 3 + ragged, 27 + 1.4 * ragged, 12)
    stalks = fractal(shape, (3, 7), "stalks", *seed)
    where = (pile > 0.8) & (y < base + 6)
    pic.paint(where, tones(light(pile + 3.4 * stalks) - 0.02, joinery.REED,
                           speckle(shape, "stalk", *seed, stretch=(1, 5)), 0.16))
    dice = rng("ends", *seed)
    for _ in range(26):                             # single stalks stick out
        a = math.pi * (1.02 + 0.96 * dice.random())
        px, py = cx + math.cos(a) * half, base + 3 + math.sin(a) * 24
        pic.paint(distance(shape, [(px, py), (px + 4 * math.cos(a) + 2 * dice.random() - 1,
                                              py + 3 * math.sin(a))]) < 0.6, joinery.REED.light)
    for u in (-0.42, 0.38):
        rope = [(cx + u * half - 1, base + 4), (cx + u * half * 1.05, base - 12),
                (cx + u * half * 0.8, base - 21)]
        pic.shade((distance(shape, rope) < 1.8) & where, 0.34)
        pic.paint((distance(shape, rope) < 0.8) & where, joinery.REED.deep)


def cart_footprint(w: int, h: int) -> Rects:
    """The wheels and the box; the shafts lie in front of it."""
    return [(w * T - 60, h * T - 17, 46, 10), (6, h * T - 10, w * T - 66, 5)]



# ── Drying, drinking, eating ─────────────────────────────────────────────────

@cached
def drying_rack(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
    """What the summer keeps for the winter: 0 split figs on a reed mat, 1 fish on a line."""
    pic = Picture(w * T, h * T)
    shape = pic.shape
    seed = ("rack", w, variant)
    dice = rng(*seed)
    y, x = grid(shape)
    foot, width = h * T - 3, w * T
    if variant % 2:
        top = max(3, foot - 36)
        for px in (6, width - 7):
            joinery.pole(pic, [(px - 2, foot + 1, 1.8), (px + 1.4, top - 1, 1.5)], "a", *seed)
            joinery.pole(pic, [(px + 3.4, foot - 1, 1.7), (px - 1.2, top - 1, 1.4)], "b", *seed,
                         colors=joinery.OLD_TIMBER)
        joinery.pole(pic, [(2, top + 2, 1.5), (width / 2, top + 3, 1.4), (width - 2, top + 2, 1.5)],
                     "line", *seed)
        count = (width - 22) // 7
        for i in range(count):                      # split and hung by the tail
            fx = 13 + i * (width - 26) / (count - 1)
            size = 15 + 3 * dice.random()
            pic.paint(distance(shape, [(fx, top + 1), (fx, top + 5)]) < 0.7, joinery.REED.dark)
            wares.fish(pic, fx, top + 4 + size, size, -1.57 + 0.14 * (dice.random() - 0.5),
                       wares.DRY_FISH if i % 3 else wares.SILVER_FISH, i, *seed, deep=0.16)
        pic.outline(0.5, 0.16)
        return pic.surface()
    back, front = foot - 23, foot - 9
    gap = box(shape, 6, front + 2, width - 12, foot - front - 3)
    pic.color[gap], pic.alpha[gap] = SEE_THROUGH, 0.42
    for px in (8, width - 9):
        joinery.pole(pic, [(px, front, 1.8), (px + dice.random() - 0.5, foot + 1, 1.7)], "leg",
                     *seed, colors=joinery.OLD_TIMBER)
    slant = (y - back) / (front - back)
    edge = 5 - 2.4 * slant + 0.8 * np.sin(y * 2)
    mat = (slant > 0.12 * (noise(shape, (99, 5), "mat", *seed) - 0.5)) & (slant < 1) \
        & (x > edge) & (x < width - edge)
    reeds = fractal(shape, (12, 1.6), "reeds", *seed)
    pic.paint(mat, tones(0.62 + 0.6 * (reeds - 0.5), joinery.REED,
                         speckle(shape, "reeds", *seed, stretch=(4, 1)), 0.08))
    for tie in (0.24, 0.76):
        pic.shade(mat & (np.abs(slant - tie) < 0.05), 0.4)
    spots = [(row, i) for row in range(3) for i in range(int((width - 14) / 6.2))]
    for row, i in spots:
        if dice.random() < 0.10:
            continue
        fx = 9 + i * 6.2 + 3 * (row % 2) + 1.2 * (dice.random() - 0.5)
        fy = back + 3 + row * 4.4 + dice.random()
        if dice.random() < 0.55:                    # cut open, the flesh to the sun
            wares.fruit(pic, fx, fy, 2.4, DRIED_FIG, 0.0, 0.8)
            pic.paint(ellipse(pic, fx, fy - 0.2, 1.7, 1.2), (176, 122, 94))
        else:
            wares.fruit(pic, fx, fy, 2.3, DRIED_FIG if dice.random() < 0.7 else wares.FIG, 0.06,
                        0.9)
    joinery.pole(pic, [(2.6, front + 0.6, 1.7), (width - 2.6, front + 1, 1.6)], "rail", *seed)
    pic.outline(0.5, 0.16)
    return pic.surface()


@cached
def trough(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Water for the animals in a block of stone (0) or a hollowed trunk (1)."""
    pic = Picture(w * T, h * T)
    shape = pic.shape
    seed = ("trough", w, variant)
    y, x = grid(shape)
    wood = variant % 2 == 1
    foot, left, right = h * T - 3, 3, w * T - 3
    back, front = foot - 22, foot - 12
    rough = fractal(shape, (3, 14) if wood else 6, "trough", *seed)
    grain = speckle(shape, "trough", *seed, stretch=(1, 5) if wood else (1, 2))
    colors = joinery.OLD_TIMBER if wood else CARVED
    ends = 1.8 * (noise(shape, (5, 99), "ends", *seed) - 0.5)
    outer = (np.abs((x - (left + right) / 2) / ((right - left) / 2 + ends)) ** 7
             + np.abs((y - (back + front) / 2) / 6.4) ** 4) < 1
    face = np.zeros(shape, bool)
    for drop in range(1, foot - front - 1):
        face[drop:] |= outer[:-drop]
    under = 1.6 * noise(shape, (99, 7), "foot", *seed)
    face &= ~outer & (y < foot + under - 0.6)
    if wood:                                        # the round of the trunk, its bark still on
        colors = joinery.BARK
    round_ = 0.14 - 0.05 * (y - front) if wood else -0.10 * (y > foot - 3)
    pic.paint(face, tones(light(1.8 * rough) - 0.20 + round_, colors, grain, 0.07))
    pic.paint(outer, tones(light(1.6 * rough) + 0.05, joinery.TIMBER if wood else colors, grain,
                           0.06))
    inner = (np.abs((x - (left + right) / 2) / ((right - left) / 2 - 4 + ends)) ** 7
             + np.abs((y - (back + front) / 2 - 0.4) / 4.4) ** 4) < 1
    water = inner & (y > back + 4.4)
    pic.paint(inner, tones(0.16, colors, shape=shape))
    ripple = noise(shape, (1.4, 9), "ripple", *seed)
    pic.paint(water, tones(0.30 + 0.05 * (y - back) + 0.22 * (ripple > 0.66), WATER))
    pic.paint(water & (ripple > 0.84), WATER.glow, 0.8)
    pic.shade(inner & (x < left + 9), 0.3)
    wet = face & (noise(shape, (30, 3), "spilled", *seed) > 0.66) & (y < foot - 1)
    pic.shade(wet, 0.28, (44, 44, 56))
    moss = (fractal(shape, 5, "moss", *seed) + 0.02 * (y - front) > 0.70) & (face | outer) & ~inner
    pic.color = np.where(moss[..., None], mix(pic.color, (110, 116, 66), 0.5), pic.color)
    if wood:
        for cx, tone in ((left + 1.6, 0.2), (right - 1.6, 0.0)):
            end = ellipse(pic, cx, front + 3, 2.2, 7) & pic.mask
            pic.paint(end, tones(0.5 + tone, joinery.LOG_OLD, shape=shape))
    crack = [(left + 0.7 * (right - left), front), (left + 0.68 * (right - left), foot - 5)]
    pic.shade((distance(shape, crack) < 0.7) & face, 0.42)
    pic.outline(0.5, 0.16)
    return pic.surface()


@cached
def table(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
    """A low table for two or three: 0 bread, olives and wine, 1 work left lying, 2 nothing."""
    pic = Picture(w * T, h * T)
    shape = pic.shape
    seed = ("table", w, variant)
    dice = rng(*seed)
    y, x = grid(shape)
    foot, left, right = h * T - 2, 3, w * T - 3
    back, front = foot - 24, foot - 13
    gap = box(shape, left + 4, front + 3, right - left - 8, foot - front - 5)
    pic.color[gap], pic.alpha[gap] = SEE_THROUGH, 0.44
    for near in (False, True):
        for px, lean in ((left + 4.5, -0.8), (right - 4.5, 0.8)):
            joinery.pole(pic, [(px, front + 1, 2.0), (px + lean, foot + 0.6 - 4 * (not near), 1.7)],
                         "leg", near, *seed,
                         colors=joinery.TIMBER if near else joinery.OLD_TIMBER)

    pic.shade(pic.mask & (y > front + 2) & (y < front + 6), 0.4)
    fibre = fractal(shape, (1.8, 18), "fibre", *seed)
    grain = speckle(shape, "top", *seed, stretch=(1, 5))
    rows = np.linspace(back, front, 4)
    for top, low in zip(rows, rows[1:]):
        jut = dice.random(2)
        plank = (y > top) & (y < low) & (x > left - jut[0]) & (x < right + jut[1])
        pic.paint(plank, tones(0.60 + 0.12 * (dice.random() - 0.5) + 0.36 * (fibre - 0.5)
                               - 0.22 * (y > low - 1), joinery.TIMBER, grain, 0.07))
    edge = (y > front) & (y < front + 3.4) & (x > left - 0.6) & (x < right + 0.6)
    pic.paint(edge, tones(0.40 + 0.3 * (fibre - 0.5) - 0.16 * (y > front + 2.4), joinery.TIMBER,
                          grain, 0.07))
    if variant % 3 == 0:
        _meal(pic, left, right, back, front, *seed)
    elif variant % 3 == 1:
        _mending(pic, left, right, back, front, *seed)
    pic.outline(0.5, 0.16)
    return pic.surface()


def _meal(pic: Picture, left: float, right: float, back: float, front: float,
          *seed: object) -> None:
    """Bread broken by hand, olives, a jug of wine and two cups; somebody will be right back."""
    middle = (left + right) / 2
    pottery.jug(pic, left + 10, back + 8.4, 13.5, *seed, colors=pottery.TERRACOTTA, side=-1)
    wares.loaf(pic, middle - 5, back + 8, 6.2, 6.4, *seed)
    wares.loaf(pic, middle + 4.6, back + 9.6, 3.2, 4, "torn", *seed, cuts=False)
    pic.paint(ellipse(pic, middle + 3.4, back + 7.2, 1.8, 1.4), wares.CRUST.glow)
    for i, (cx, base) in enumerate(((left + 20, front - 0.6), (right - 8, back + 8))):
        pottery.vessel(pic, cx, base, ((0, 2), (1, 1.6), (2, 1.8), (4.4, 3.8), (5.4, 4)),
                       pottery.TERRACOTTA, "cup", i, *seed, fill=(70, 28, 42),
                       bands=((3, 4.2, "line", pottery.SLIP),))
    pottery.vessel(pic, right - 18, front - 0.8, ((0, 2.4), (1.6, 4), (3.4, 5)), pottery.BUFF,
                   "bowl", *seed, fill=wares.OLIVE.deep)
    wares.heap(pic, right - 18, front - 4.6, 3.6, 1.2, 1.4, 1.1,
               (wares.OLIVE, wares.BLACK_OLIVE), *seed)
    for dx in (0, 2.6):                             # olive stones on the boards
        greenery.dot(pic, int(middle + 8 + dx), int(front - 2 + dx / 3), joinery.TIMBER.deep)


def _mending(pic: Picture, left: float, right: float, back: float, front: float,
             *seed: object) -> None:
    """A cloth half mended, balls of wool in a flat basket, a lamp jug."""
    wares.napkin(pic, left + 5, left + 27, back + 2, front, 5, *seed, border=(150, 84, 74))
    wool = (Ramp((86, 44, 48), (126, 66, 62), (164, 94, 82), (194, 130, 112), (220, 170, 150)),
            Ramp((60, 68, 84), (86, 98, 112), (116, 130, 140), (150, 164, 168), (188, 198, 194)),
            wares.CHEESE)
    wares.full_basket(pic, right - 15, front - 1, 10, 5, 3.0, wool, *seed, high=2.6)
    pottery.jug(pic, left + 33, back + 8, 11, *seed)


@cached
def baskets(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Baskets put down in a yard: 0 olives, 1 figs, 2 onions and garlic, 3 wool, 4 empty ones."""
    pic = Picture(w * T, h * T)
    foot = h * T - 3
    kind = variant % 5
    seed = ("baskets", w, variant)
    for tile in range(w):
        cx, own = 16 + tile * T, (kind + tile) % 5
        if own == 4:
            for i in range(3):                      # one in another
                wares.basket(pic, cx + i % 2, foot - 2 - 3 * i, 11.5 - 0.6 * i, 8, i, *seed)
            continue
        goods, r, high = (((wares.OLIVE, wares.OLIVE, wares.BLACK_OLIVE), 1.4, 4.4),
                          ((wares.FIG, wares.FIG, wares.FIG, wares.GREEN_FIG), 2.0, 5.4),
                          ((wares.ONION, wares.ONION, wares.GARLIC), 2.4, 5),
                          ((wares.CHEESE, wares.GARLIC), 3.6, 5))[own]
        wares.full_basket(pic, cx - 2, foot - 5, 11.6, 10, r, goods, *seed, high=high)
        if own != 3:
            wares.full_basket(pic, cx + 7, foot, 7.4, 6, r, goods, "small", *seed, high=high * 0.6)
    pic.outline(0.5, 0.16)
    return pic.surface()


# ── Gods at the roadside ─────────────────────────────────────────────────────

@cached
def bronze_tripod(w: int = 1, h: int = 2, variant: int = 0) -> pygame.Surface:
    """A victor's bronze tripod cauldron, dedicated on a stone base."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    cx, base = pw // 2, ph - 7
    for x in (cx - 5, cx + 1):                                               # ring handles
        stamp(surf, [".gl.", "g..m", "l..m", ".md."],
              {"g": BRONZE.glow, "l": BRONZE.light, "m": BRONZE.mid, "d": BRONZE.dark}, (x, 2))
    stamp(surf, ["gggglllllmmd", "lkgklkmkmkmd", ".gllllmmmdd.", ".lglllmmmdd.",
                 "..llmmmddd..", "...mmmdd...."],
          {"g": BRONZE.glow, "l": BRONZE.light, "m": BRONZE.mid, "d": BRONZE.dark,
           "k": BRONZE.deep}, (cx - 6, 6))
    pygame.draw.rect(surf, STONE.light, (1, base, 14, 6))
    pygame.draw.line(surf, STONE.glow, (1, base), (12, base))
    pygame.draw.rect(surf, STONE.mid, (2, base + 2, 12, 4))
    details.meander(surf, 3, 13, base + 2, STONE.dark)
    surf = outline(surf, INK)
    # The slender legs go on afterwards: outlined, they would close into a box
    for y in range(11, base):
        spread = 4 + (y - 11) * 2 // (base - 11)
        for x, color in ((cx - 1 - spread, BRONZE.deep), (cx - spread, BRONZE.light),
                         (cx - 1 + spread, BRONZE.mid), (cx + spread, BRONZE.deep)):
            surf.set_at((x, y), color)
        if y > 12:
            surf.set_at((cx - 1, y), BRONZE.light)
            surf.set_at((cx, y), BRONZE.dark)
    pygame.draw.line(surf, BRONZE.mid, (cx - 4, base - 5), (cx + 3, base - 5))
    return scale(surf)
