"""The stalls on the square: an old cloth on four poles over a trestle table full of goods.

Everything here is on the single pixel grid (see ``paint``). Customers come from the front;
the seller stands behind the table, in the shade of the awning.
"""

from __future__ import annotations

import math

import numpy as np
import pygame

import settings as s
from systems.sprites import greenery, joinery, pottery, wares
from systems.sprites.paint import (
    Array, Picture, box, distance, fractal, grid, light, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE
Rects = list[tuple[int, int, int, int]]

# Undyed wool and linen that hung in the sun for years, and what is left of their dyes
SAILCLOTH = Ramp((112, 94, 88), (156, 136, 116), (198, 178, 146), (222, 206, 174), (238, 226, 200))
MADDER = Ramp((102, 52, 54), (142, 78, 70), (174, 110, 92), (198, 142, 118), (218, 174, 148))
WOAD = Ramp((58, 68, 88), (84, 100, 118), (116, 134, 146), (150, 166, 170), (184, 196, 192))
WELD = Ramp((116, 86, 48), (156, 122, 66), (190, 156, 90), (212, 184, 122), (230, 208, 158))
UNDER_TABLE = (34, 26, 40)          # see-through: the ground lies in shade there

DYES = (MADDER, WOAD, WELD)         # by variant: what kind of trader it is

# Heights in the 96 px of three tiles
FOOT = 92                           # where the front legs and poles stand
TABLE = (54, 68)                    # back and front edge of the table top
EDGE = 4                            # how thick its boards are
AWNING = (3, 17)                    # its far and near edge


@cached
def market_stall(w: int = 3, h: int = 3, variant: int = 0) -> pygame.Surface:
    """A trader's table: 0 what grows in gardens, 1 the potter's ware, 2 fish and sponges."""
    pic = Picture(w * T, h * T)
    down = h * T - 96
    kind = variant % len(DYES)
    seed = ("stall", w, variant)
    left, right = 5.0, w * T - 6.0
    back, front = down + TABLE[0], down + TABLE[1]
    for x in (left + 7, right - 7):                 # the far poles
        joinery.pole(pic, [(x, back + 4, 1.9), (x + 0.8, down + AWNING[0] + 2, 1.6)], "far", *seed,
                     colors=joinery.OLD_TIMBER)
    _trestle_table(pic, left + 1, right - 1, back, front, down + FOOT, *seed)
    _under(pic, kind, left, right, down + FOOT, *seed)
    _GOODS[kind](pic, left + 2, right - 2, back, front, *seed)
    for x, lean in ((left, 1.0), (right, -0.8)):
        joinery.pole(pic, [(x, down + FOOT + 1, 2.4), (x + lean, down + 50, 2.1),
                           (x + lean * 0.5, down + AWNING[1] - 4, 1.9)], "near", *seed)
    line = down + AWNING[1] + 5
    joinery.pole(pic, [(left - 2, line, 1.5), (w * T / 2, line + 0.8, 1.4), (right + 2, line, 1.5)],
                 "rail", *seed, colors=joinery.OLD_TIMBER)
    _HANGING[kind](pic, left, right, line + 1, *seed)
    fringe = _awning(pic, left, right, down + AWNING[0], down + AWNING[1], kind, *seed)
    pic.outline(0.5, 0.16)
    if kind != 2:                                   # threads too fine for a darker rim
        pic.paint(fringe, tones(0.50, SAILCLOTH, shape=pic.shape))
    return pic.surface()


def stall_footprint(w: int, h: int) -> Rects:
    """The table and the poles beside it; the seller's place behind it stays free."""
    return [(2, h * T - 25, w * T - 4, 21)]


# ── The stall itself ─────────────────────────────────────────────────────────

def _trestle_table(pic: Picture, left: float, right: float, back: float, front: float,
                   foot: float, *seed: object) -> None:
    """Three long boards on trestles."""
    y, x = grid(pic.shape)
    gap = box(pic.shape, left + 3, front + EDGE, right - left - 6, foot - front - EDGE - 2)
    pic.color[gap], pic.alpha[gap] = UNDER_TABLE, 0.44
    for cx in (left + 11, right - 11):              # crossed legs
        for lean in (5.5, -5.5):
            joinery.pole(pic, [(cx - lean * 0.6, front + EDGE, 1.7), (cx + lean, foot, 1.6)],
                         "leg", lean, *seed, colors=joinery.OLD_TIMBER)
    pic.shade(pic.mask & (y > front + EDGE) & (y < front + EDGE + 6) & (y < foot), 0.35)
    dice = rng("boards", *seed)
    rows = back + np.array([0, 0.34, 0.66, 1.0]) * (front - back)
    fibre = fractal(pic.shape, (1.8, 18), "fibre", *seed)
    grain = speckle(pic.shape, "boards", *seed, stretch=(1, 5))
    for top, bottom in zip(rows, rows[1:]):
        jut = 2.2 * (dice.random(2) - 0.5)
        board = (y > top) & (y < bottom) & (x > left - 2 + jut[0]) & (x < right + 2 + jut[1])
        value = 0.60 + 0.12 * (dice.random() - 0.5) + 0.36 * (fibre - 0.5) - 0.24 * (y > bottom - 1)
        pic.paint(board, tones(value, joinery.TIMBER, grain, 0.07))
    face = (y > front) & (y < front + EDGE) & (x > left - 1.4) & (x < right + 1.6)
    pic.paint(face, tones(0.40 + 0.4 * (fibre - 0.5) - 0.18 * (y > front + EDGE - 1),
                          joinery.TIMBER, grain, 0.07))
    shade = np.clip(1 - (y - back) / (0.6 * (front - back)), 0, 1)      # under the awning
    pic.shade((y > back - 1) & (y < front) & pic.mask, 0.30 * shade)


def _awning(pic: Picture, left: float, right: float, back: float, front: float, kind: int,
            *seed: object) -> Array:
    """A mended cloth tied to the poles: it sags between them, its dyed borders have faded.

    The fisherman's is an old sail, sewn of narrow lengths. Returns where threads hang down.
    """
    shape, dye = pic.shape, DYES[kind]
    dice = rng("awning", *seed)
    y, x = grid(shape)
    across = np.clip((x - left) / (right - left), 0, 1)
    sag = np.abs(np.sin(np.pi * across)) ** 0.8
    top = back + 2.4 * sag + 1.8 * (noise(shape, (99, 13), "top", *seed) - 0.5)
    hem = front + 4.4 * sag - 2.2 * np.exp(-((across - 0.52) / 0.07) ** 2) \
        + 1.6 * (noise(shape, (99, 9), "hem", *seed) - 0.5)        # tied up in the middle, too
    along = (y - top) / (hem - top)
    # It is a little narrower at the far edge
    edge = 3.4 - 5.6 * along + 0.8 * np.sin(y * 0.9)
    lying = (along > 0) & (along <= 1) & (x > left + edge) & (x < right - edge)
    drop = 5.2 + 1.8 * (noise(shape, (99, 6), "drop", *seed) - 0.5)
    hanging = (y > hem) & (y < hem + drop) & (x > left - 2.4) & (x < right + 2.4)

    pull = np.minimum(np.hypot(x - left, (y - front) * 1.6), np.hypot(x - right, (y - front) * 1.6))
    folds = 4.4 * fractal(shape, (26, 8), "folds", *seed) - 5 * sag * np.clip(along, 0, 1) \
        + 2.2 * np.sin(np.arctan2(y - front, np.minimum(x - left, right - x) + 1) * 9) \
        * np.clip(1 - pull / 30, 0, 1)
    weave = speckle(shape, "weave", *seed, stretch=(1, 2))
    value = light(folds) + 0.02 - 0.10 * along + 0.10 * (fractal(shape, 14, "stain", *seed) - 0.5)
    pic.paint(lying, tones(value, SAILCLOTH, weave, 0.045))
    bands = ((along > 0.60) & (along < 0.80)) | ((along > 0.88) & (along < 0.97)) \
        | (np.abs(np.minimum(x - left, right - x) - 5.4 + 2 * along) < 1.6)
    wear = fractal(shape, (4, 7), "wear", *seed)
    if kind == 2:
        bands = (along > 0.84) & (along < 0.95)
        pic.shade(lying & ((x + 1.2 * along * (across - 0.5) * 8) % 15 < 1), 0.22)
        pic.paint(lying, tones(value - 0.06, WELD, weave, 0.05), 0.35)
    pic.paint(lying & bands & (wear > 0.34), tones(value - 0.04, dye, weave, 0.05), 0.82)
    for third in dice.permutation(3)[:2]:           # patches, sewn on with big stitches
        px = left + 9 + (third + 0.5 * dice.random()) * (right - left - 24) / 3
        py = back + 3.4 + 3 * dice.random()
        pw, ph = 7 + 6 * dice.random(), 4.4 + 2.4 * dice.random()
        patch = box(shape, px, py, pw, ph) & lying
        pic.paint(patch, tones(value - 0.12, WELD if dye is not WELD else SAILCLOTH, weave, 0.06),
                  0.65)
        rim = patch & ~box(shape, px + 1, py + 1, pw - 2, ph - 2)
        pic.shade(rim & ((x.astype(int) + y.astype(int)) % 3 > 0), 0.34)
    flutes = light(4.2 * fractal(shape, (30, 5), "flutes", *seed)) - 0.20
    pic.paint(hanging, tones(flutes, SAILCLOTH, weave, 0.045))
    low = hem + drop
    trim = hanging & (y > low - 3.0) & (y < low - 0.9)
    pic.paint(trim & (wear > 0.3), tones(flutes - 0.02, dye), 0.8)
    pic.shade(hanging & (y < hem + 1), 0.10)
    fringe = (y >= low) & (y < low + 1.4) & (x > left - 2) & (x < right + 2) \
        & (x.astype(int) % 3 == 0)
    under = (y >= low) & (y < low + 3) & (x > left) & (x < right) & pic.mask
    pic.shade(under, 0.34)
    for x0 in (left, right):                        # tied to the poles, their tips stick out
        joinery.pole(pic, [(x0 + 0.4, front + 3, 1.9), (x0 + 0.6, front - 5, 1.7)], "tip", *seed)
        knot = (np.abs(x - x0 - 0.4) < 2.8) & (np.abs(y - front - 0.6) < 1.8)
        twist = (x.astype(int) + y.astype(int)) % 3 < 1
        pic.paint(knot, tones(0.62 - 0.26 * twist, joinery.REED))
    return fringe


def _under(pic: Picture, kind: int, left: float, right: float, foot: float,
           *seed: object) -> None:
    """What the trader keeps below the table, half in its shade."""
    middle = (left + right) / 2
    before = pic.color.copy(), pic.alpha.copy()
    if kind == 0:
        wares.full_basket(pic, middle - 13, foot - 2, 9.5, 8, 2.3, (wares.ONION,), "low", *seed)
        pottery.amphora(pic, middle + 9, foot - 2, 17, *seed, colors=pottery.BUFF)
        pottery.jug(pic, middle + 21, foot - 1, 13, *seed, colors=pottery.TERRACOTTA)
    elif kind == 1:
        _straw(pic, middle, foot - 1, 27, *seed)
        for i, (x, tall) in enumerate(((-19, 16), (-7, 17), (6, 16), (18, 17))):
            pottery.amphora(pic, middle + x, foot - 3 + i % 2, tall, i, *seed, painted=False,
                            colors=pottery.BUFF if i % 3 else pottery.TERRACOTTA)
        _straw(pic, middle, foot, 24, "front", *seed, high=4)
    else:
        top, ry = wares.basket(pic, middle - 12, foot - 1, 11, 9, "low", *seed)
        for i in range(6):
            wares.sponge(pic, middle - 12 + (i % 3 - 1) * 6, top - 1 - 3.4 * (i > 2) + i % 2, 4.2,
                         3.2, i, *seed)
        pottery.pithos(pic, middle + 15, foot - 1, 17, *seed)
    y, _ = grid(pic.shape)
    changed = (pic.alpha != before[1]) | (pic.color != before[0]).any(axis=2)
    top = foot - 20
    pic.shade(changed & (y < top + 12), np.clip(1 - (y - top) / 12, 0, 1) * 0.5)


def _straw(pic: Picture, cx: float, base: float, half: float, *seed: object,
           high: float = 6) -> None:
    """Straw stuffed between pots."""
    dice = rng("straw", cx, *seed)
    for _ in range(int(half * high * 0.55)):
        x, y = cx + (dice.random() * 2 - 1) * half, base - dice.random() * high
        dx, dy = 3.5 * (dice.random() - 0.3), 2.4 * (dice.random() - 0.5)
        pic.paint(distance(pic.shape, [(x, y), (x + dx, y + dy)], 2) < 0.6,
                  tones(0.40 + 0.5 * dice.random(), joinery.REED, shape=pic.shape))


# ── What is on it ────────────────────────────────────────────────────────────

def _harvest(pic: Picture, left: float, right: float, back: float, front: float,
             *seed: object) -> None:
    """Figs, olives, grapes and onions in baskets, barley loaves on a cloth, cheese."""
    wide = right - left
    wares.napkin(pic, left + 0.46 * wide, left + 0.72 * wide, back + 2, front, 7, *seed,
                 border=MADDER.mid)
    wares.full_basket(pic, left + 0.12 * wide, back + 9, 10, 7, 1.9, (wares.FIG,), *seed)
    wares.grape_basket(pic, left + 0.355 * wide, back + 7, 9, 5, *seed)
    wares.full_basket(pic, left + 0.88 * wide, back + 9, 9.6, 7, 2.2, (wares.ONION,), *seed)
    for u, base, rx in ((0.525, 6.5, 5.2), (0.655, 7.5, 5.4), (0.585, 13, 5.6)):
        wares.loaf(pic, left + u * wide, back + base, rx, 5.6, *seed)
    pottery.vessel(pic, left + 0.79 * wide, front - 0.4, ((0, 2.6), (2, 4), (4, 5.6), (5, 5.8)),
                   pottery.TERRACOTTA, "olives", *seed, fill=wares.OLIVE.deep)
    wares.heap(pic, left + 0.79 * wide, front - 5.6, 4.4, 1.6, 1.8, 1.15,
               (wares.OLIVE, wares.OLIVE, wares.BLACK_OLIVE), *seed)
    wares.cheese(pic, left + 0.355 * wide, front - 1, 5, 3, *seed)
    for i, (dx, dy) in enumerate(((0, 0), (5, 0.8), (2.4, -1.8))):          # a few loose figs
        wares.fruit(pic, left + 0.05 * wide + dx, front - 1.4 + dy, 1.9,
                    wares.GREEN_FIG if i == 1 else wares.FIG)


def _pots(pic: Picture, left: float, right: float, back: float, front: float,
          *seed: object) -> None:
    """The potter's best: a hydria, painted jars, cups and a row of lamps."""
    wide = right - left
    pottery.amphora(pic, left + 0.085 * wide, back + 6, 18, *seed)
    pottery.hydria(pic, left + 0.28 * wide, back + 7, 22, *seed)
    _plate(pic, left + 0.48 * wide, back + 5, 7.6, *seed)
    pottery.amphora(pic, left + 0.67 * wide, back + 6, 19, *seed, colors=pottery.BUFF)
    pottery.jug(pic, left + 0.91 * wide, back + 8, 15, *seed)
    for i, u in enumerate((0.79, 0.565)):
        _cup(pic, left + u * wide, back + 9 + 2 * i, 6.4, i, *seed)
    _cup(pic, left + 0.185 * wide, front - 2, 6.2, 2, *seed)
    for i in range(3):                              # bowls, one in another
        pottery.vessel(pic, left + 0.40 * wide, front - 1 - 2 * i, pottery.scaled(
            pottery.BOWL, 4.4, 5.6), pottery.TERRACOTTA if i % 2 else pottery.BUFF, i, *seed)
    for i in range(4):
        _lamp(pic, left + (0.70 + 0.085 * i) * wide, front - 1.6 + 0.8 * (i % 2), i, *seed)


def _plate(pic: Picture, cx: float, base: float, r: float, *seed: object) -> None:
    """A big plate leaning at the back of the table, a running hare painted in it."""
    y, x = grid(pic.shape)
    cy = base - r
    away = np.hypot((x - cx) / 0.94, y - cy)
    pic.shade((np.hypot((x - cx - 1.6) / 0.94, y - cy - 1) < r) & pic.mask, 0.4)
    value = 0.56 - 0.026 * (x - cx + y - cy) * np.where(away > r - 2, 1, -0.7)
    pic.paint(away < r, tones(value, pottery.TERRACOTTA, speckle(pic.shape, "plate", *seed), 0.05))
    ring = (away > r - 2.8) & (away < r - 1.6)
    pic.paint(ring, pottery.SLIP, 0.85)
    hare = ("......dd", ".ddddd.d", "ddddddd.", "d.d..d.d")
    for j, row in enumerate(hare):
        for i, mark in enumerate(row):
            if mark == "d":
                greenery.dot(pic, int(cx) - 4 + i, int(cy) - 2 + j, pottery.SLIP)


def _cup(pic: Picture, cx: float, base: float, r: float, *seed: object) -> None:
    """A kylix: a wide shallow drinking cup on a stem, two handles turned up at its rim."""
    y, x = grid(pic.shape)
    for side in (-1, 1):
        ear = [(cx + side * (r - 1), base - 5), (cx + side * (r + 2.4), base - 6.4),
               (cx + side * (r + 1.6), base - 7.6), (cx + side * (r - 0.6), base - 6.6)]
        pic.paint(distance(pic.shape, ear) < 0.7, tones(0.42 - 0.08 * side, pottery.TERRACOTTA,
                                                        shape=pic.shape))
    pottery.vessel(pic, cx, base, ((0, r * 0.5), (1, r * 0.42), (2, 1.3), (3.2, 1.6),
                                   (4.4, r * 0.7), (6.4, r), (7.2, r)),
                   pottery.TERRACOTTA, "cup", *seed, fill=(82, 50, 44),
                   bands=((4.8, 6.1, "tongues", pottery.SLIP), (0, 3, "line", pottery.SLIP)))


def _lamp(pic: Picture, cx: float, base: float, *seed: object) -> None:
    """A little oil lamp with its spout and thumb hole."""
    y, x = grid(pic.shape)
    pic.shade((((x - cx - 1) / 4.6) ** 2 + ((y - base) / 1.6) ** 2 < 1) & pic.mask, 0.4)
    body = (((x - cx) / 3.4) ** 2 + ((y - base + 1.8) / 2.0) ** 2 < 1) \
        | ((np.abs(y - base + 2.2) < 1.1) & (x < cx) & (x > cx - 5.4))
    pic.paint(body, tones(0.58 - 0.05 * (x - cx) - 0.10 * (y - base + 2), pottery.TERRACOTTA))
    greenery.dot(pic, int(cx), int(base - 3), pottery.SLIP)
    greenery.dot(pic, int(cx) + 1, int(base - 3), pottery.SLIP)
    greenery.dot(pic, int(cx - 4.4), int(base - 3), pottery.SLIP)


def _catch(pic: Picture, left: float, right: float, back: float, front: float,
           *seed: object) -> None:
    """The night's catch on wet bracken, sponges at the end of the table."""
    wide = right - left
    wares.fern_bed(pic, left + 1, left + 0.70 * wide, back + 2, front, *seed)
    dice = rng("catch", *seed)
    for i in range(3):                              # breams side by side
        wares.fish(pic, left + 0.05 * wide + 3.0 * i, back + 3 + 4.4 * i, 19 - 2 * dice.random(),
                   0.04 + 0.16 * (dice.random() - 0.5), wares.SILVER_FISH, i, *seed)
    for i in range(3):
        wares.fish(pic, left + 0.555 * wide - 2.4 * i, back + 3.4 + 4 * i, 14.5, math.pi + 0.06
                   + 0.2 * (dice.random() - 0.5), wares.RED_MULLET, i, *seed, deep=0.14)
    for i in range(4):                              # and a handful of sardines
        wares.fish(pic, left + (0.595 + 0.034 * i) * wide, front - 1 - 1.4 * (i % 2), 10,
                   -1.35 + 0.2 * i, wares.SILVER_FISH, i, *seed, deep=0.13)
    for dx, dy, rx, ry in ((0.80, 5, 7, 5), (0.93, 6, 6, 4.6), (0.865, 9.6, 7, 4.8),
                           (0.775, 11.4, 4.6, 3.4), (0.955, 11.6, 4.6, 3.6)):
        wares.sponge(pic, left + dx * wide, back + dy, rx, ry, *seed)


def _hang_harvest(pic: Picture, left: float, right: float, line: float, *seed: object) -> None:
    wares.herbs(pic, left + 8, line + 2, 13, *seed)
    wares.garland(pic, right - 8, line + 2, 16, wares.GARLIC, 2.1, *seed)
    _scale(pic, (left + right) / 2 + 20, line, *seed)


def _hang_pots(pic: Picture, left: float, right: float, line: float, *seed: object) -> None:
    for x, tall in ((left + 16, 8), (left + 23, 9), (right - 14, 9)):        # oil flasks
        pic.paint(distance(pic.shape, [(x, line - 1), (x, line + 5)]) < 0.7, joinery.REED.mid)
        pottery.vessel(pic, x, line + 5 + tall, ((0, 1), (1.4, 2.4), (tall * 0.45, 3.4),
                       (tall * 0.72, 1.4), (tall * 0.9, 1.1), (tall, 1.8)), pottery.TERRACOTTA,
                       "flask", *seed, bands=((tall * 0.4, tall * 0.55, "line", pottery.SLIP),))


def _hang_catch(pic: Picture, left: float, right: float, line: float, *seed: object) -> None:
    wares.octopus(pic, left + 12, line - 1, 20, *seed)
    dice = rng("string", *seed)
    x = right - 9
    pic.paint(distance(pic.shape, [(x, line - 1), (x, line + 18)]) < 0.7, joinery.REED.mid)
    for i in range(4):                              # sponges on a string
        wares.sponge(pic, x + dice.random() - 0.5, line + 4 + 4.6 * i, 3.6, 2.9, i, *seed)


def _scale(pic: Picture, x: float, line: float, *seed: object) -> None:
    """A bronze balance: a beam, and two pans on threads."""
    bronze = joinery.STUD
    pic.paint(distance(pic.shape, [(x, line), (x, line + 4)]) < 0.6, joinery.REED.dark)
    pic.paint(distance(pic.shape, [(x - 8, line + 5), (x + 8, line + 3.6)]) < 0.9, bronze.glow)
    for side, y0 in ((-1, line + 5), (1, line + 3.6)):
        px, low = x + side * 7.6, y0 + 8
        for dx in (-3, 3):
            pic.paint(distance(pic.shape, [(px, y0), (px + dx, low)]) < 0.5, joinery.REED.deep)
        y, gx = grid(pic.shape)
        pan = (np.abs(gx - px) < 4) & (y > low - 0.4) & (y < low + 2.2 - 0.12 * (gx - px) ** 2)
        pic.paint(pan, tones(0.80 - 0.09 * (gx - px), bronze))



_GOODS = (_harvest, _pots, _catch)
_HANGING = (_hang_harvest, _hang_pots, _hang_catch)
