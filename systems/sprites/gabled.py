"""The best kept house in Kyrillos: its painted gable to the street, a wreath on a blue door.

Everything here is on the single pixel grid (see ``paint``) and built from the same shell as
the farmhouse (see ``walls`` and ``roofing``).
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, household, joinery, pottery, roofing, walls
from systems.sprites.masonry import FIELDSTONES
from systems.sprites.paint import (
    Picture, box, fractal, grid, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

BLUE_PAINT = Ramp((32, 42, 66), (48, 68, 100), (70, 100, 136), (106, 138, 166), (156, 182, 196))
MARBLE = Ramp((112, 100, 100), (158, 146, 138), (202, 190, 174), (226, 216, 200), (244, 238, 224))
LAUREL = Ramp((36, 50, 38), (56, 76, 48), (84, 106, 62), (118, 138, 86), (160, 174, 124))

GABLE_HIGH = 72                     # from the ground to the eaves at both sides
GABLE_RISE = 40                     # and from there to the point
GABLE_DEPTH = 84


@cached
def gabled_house(w: int = 6, h: int = 7, variant: int = 0, door: int = 2) -> object:
    """The best kept house, its painted gable to the street: careful people (6x7 tiles).

    ``door`` is the tile column of the door (2 or 3).
    """
    pic = Picture(w * T, h * T)
    seed = ("gabled", variant)
    width, base = w * T, h * T - 8
    left, right = 16, width - 16
    middle, half = width / 2, (right - left) / 2
    eave, point = base - GABLE_HIGH, base - GABLE_HIGH - GABLE_RISE
    door_x = int(np.clip(door, 2, 3)) * T + T // 2

    out = half + 8                                      # the roof reaches over the side walls
    rise = GABLE_RISE * out / half
    for side, bright in ((-1, 0.05), (1, -0.13)):
        roofing.tile_facet(pic, (middle, point - GABLE_DEPTH), (0, GABLE_DEPTH), (side * out, rise),
                           "side", side, *seed, courses=6, bright=bright, slipped=0.0)
        roofing.capping(pic, (middle + side * out, point - GABLE_DEPTH + rise),
                        (middle, point - GABLE_DEPTH), "rear", side, *seed, radius=3.0)

    columns = np.arange(width) + 0.5
    rake = point + GABLE_RISE * np.abs(columns - middle) / half
    walls.wall(pic, left, right, rake, base - 6, *seed, care=0.17,
               worn=((right - 4, base - 26, 6, 8),))
    walls.socle(pic, left, right, base, *seed)
    walls.splashed(pic, left, right, base, *seed)
    _painted_borders(pic, left, right, eave, base, *seed)
    _roundel(pic, middle, point + 23, *seed)
    for window_x, small in (((30, True), (132, False)) if door_x < 96 else
                            ((45, False), (148, True))):
        size = (12, 15) if small else (16, 18)
        joinery.window(pic, window_x, base - 57, *size, *seed, colors=BLUE_PAINT)
    joinery.door(pic, door_x - 18, base - 61, 36, 60, *seed, paint=BLUE_PAINT, care=0.24,
                 frame=MARBLE)
    walls.threshold(pic, door_x, base, *seed)
    _wreath(pic, door_x, base - 38, *seed)
    walls.eave_shade(pic, rake + 5, left, right, 8, *seed)

    for side in (-1, 1):
        _raking_edge(pic, (middle + side * out, point + rise), (middle, point), side, *seed)
    roofing.capping(pic, (middle, point - 1), (middle, point - GABLE_DEPTH), "ridge", *seed)
    for x, y in ((middle, point - 14), (middle - out + 6, eave - 10),
                 (middle + out - 6, eave - 10)):
        roofing.palmette(pic, int(x), int(y), *seed)

    far_side = 1 if door_x < 96 else -1
    _street_pillar(pic, door_x - far_side * 32, base + 3, *seed)
    household.stone_seat(pic, door_x + (34 if far_side > 0 else -72), base + 3, 38, *seed)
    _potted_laurel(pic, door_x + far_side * 82, base + 2, *seed)
    pic.outline()
    return pic.surface()


def _painted_borders(pic: Picture, left: int, right: int, eave: int, base: int,
                     *seed: object) -> None:
    """A frieze under the gable and a key pattern over the red foot, both fresh this spring."""
    shape = pic.shape
    y, x = grid(shape)
    inside = (x > left) & (x < right) & pic.mask
    rub = fractal(shape, 5, "rub", *seed)
    drift = 1.2 * (noise(shape, (99, 30), "drift", *seed) - 0.5)
    down = y - eave - 1 - drift
    red, black = walls.OCHRE_RED.mid, (58, 42, 46)
    pic.paint(inside & (down > 0) & (down < 2) & (rub > 0.22), black, 0.75)
    pic.paint(inside & (down > 2) & (down < 7) & (rub > 0.22), red, 0.80)
    dots = np.hypot((x - left) % 9 - 4.5, down - 4.5) < 1.5
    pic.paint(inside & dots & (rub > 0.22), walls.LIME.glow, 0.85)
    pic.paint(inside & (down > 7) & (down < 9) & (rub > 0.22), black, 0.75)
    key = ("kkkkkkk.", "k.....k.", "k.kkk.k.", "k.k...k.", "k.kkkkk.", "........")
    top = base - walls.SOCLE - walls.BAND - 10
    for row, marks in enumerate(key):
        line = inside[top + row]
        on = np.array([marks[(column - left) % 8] == "k" for column in range(shape[1])])
        worn = rub[top + row] > 0.26
        where = np.zeros(shape, bool)
        where[top + row] = line & on & worn
        pic.paint(where, walls.OCHRE_RED.dark, 0.85)


def _roundel(pic: Picture, cx: float, cy: float, *seed: object) -> None:
    """A painted disc of clay high in the gable: rings around a rosette, like a small sun."""
    y, x = grid(pic.shape)
    away, angle = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
    pic.shade((np.hypot(x - cx - 2.5, y - cy - 3) < 10) & pic.mask, 0.36)
    lit = 0.70 - 0.022 * (x - cx) - 0.016 * (y - cy) + 0.16 * (np.abs(away - 8.6) < 0.7)
    grain = speckle(pic.shape, "roundel", *seed)
    pic.paint(away < 9.6, tones(lit, roofing.TILE_BUFF, grain, 0.05))
    pic.paint((away > 6.2) & (away < 7.8) & (np.cos(angle * 12) > -0.1), (70, 48, 52), 0.8)
    pic.paint(away < 5.9, tones(lit - 0.10, walls.OCHRE_RED, grain, 0.05))
    petals = away < 2.2 + 3.0 * np.abs(np.cos(angle * 3 + 0.3))
    pic.paint(petals, tones(lit + 0.12, walls.LIME, grain, 0.04))
    pic.paint(away < 1.5, (70, 48, 52))


def _raking_edge(pic: Picture, low: tuple[float, float], high: tuple[float, float], side: int,
                 *seed: object) -> None:
    """The painted gutter tiles along the edge of the gable, from an eave to the point."""
    shape = pic.shape
    y, x = grid(shape)
    length = np.hypot(high[0] - low[0], high[1] - low[1])
    ax, ay = (high[0] - low[0]) / length, (high[1] - low[1]) / length
    along = (x - low[0]) * ax + (y - low[1]) * ay
    under = ((y - low[1]) * ax - (x - low[0]) * ay) * (1 if ax > 0 else -1)      # below the edge
    inside = (along > -1) & (along < length + 2) & ((x - high[0]) * side > -0.6)
    tile = np.floor(along / 21).astype(int)
    tone = (0.12 * (rng("gutter", side, *seed).random(12) - 0.5))[np.clip(tile, 0, 11)]
    grain = speckle(shape, "gutter", side, *seed)
    face = inside & (under > -4) & (under < 7)
    clay = roofing.TILE_BUFF
    pic.paint(face, tones(0.70 + tone - 0.05 * side - 0.018 * under, clay, grain, 0.05))
    pic.paint(inside & (under > -5) & (under < -3), tones(0.92 + tone, clay, grain, 0.05))
    tongue = (along % 7 < 4.4) & (under > -1.5) & (under < 3.2 - 0.5 * np.abs(along % 7 - 2.2))
    red = ((along // 7).astype(int) % 2 == 0)[..., None]
    pic.paint(inside & tongue, np.where(red, (150, 62, 52), (64, 58, 78)), 0.85)
    pic.paint(inside & (under > 4) & (under < 5.4), (150, 62, 52), 0.75)
    pic.shade(face & (along % 21 < 1), 0.32)
    pic.shade(inside & (under > 5.8) & (under < 7), 0.42)


def _wreath(pic: Picture, cx: float, cy: float, *seed: object) -> None:
    """Olive twigs wound with wool, hung on the door for a good year."""
    dice = rng("wreath", *seed)
    spots = []
    for step in range(26):
        angle = step / 26 * 2 * np.pi
        spots.append((cx + 6.4 * np.cos(angle) + dice.random() - 0.5,
                      cy + 6.4 * np.sin(angle) + dice.random() - 0.5,
                      0.52 - 0.16 * np.cos(angle) - 0.20 * np.sin(angle)))
    greenery.leaves(pic, spots, (greenery.SMALL_LEAF, greenery.TINY_LEAF), LAUREL, *seed)
    for angle in (0.6, 2.4, 4.0, 5.4):
        for reach in (5, 6, 7):
            greenery.dot(pic, round(cx + reach * np.cos(angle)), round(cy + reach * np.sin(angle)),
                         (238, 222, 196) if angle != 2.4 else (186, 76, 66))


def _street_pillar(pic: Picture, cx: int, base: int, *seed: object) -> None:
    """Apollo of the Street: a pointed stone beside the door, dark with oil, hung with laurel."""
    shape = pic.shape
    y, x = grid(shape)
    pic.shade(box(shape, cx - 6, base - 8, 19, 7) & pic.mask, 0.36)
    joinery.beam(pic, cx - 9, base - 6, 18, 7, "plinth", *seed, colors=FIELDSTONES[2], bright=0.06)
    before = pic.alpha.copy()
    stone = Picture(shape[1], shape[0])
    pottery.vessel(stone, cx, base - 5, ((0, 6.2), (12, 6.0), (24, 4.9), (31, 3.6), (34, 2.0)),
                   FIELDSTONES[0], "apollo", *seed, mouth=False, bright=0.02)
    pits = light(2.4 * fractal(shape, 4, "pits", *seed)) - 0.70
    stone.color *= (1 + 0.7 * pits)[..., None]
    oiled = np.clip(1 - (y - base + 40) / 13, 0, 1) * (0.5 + 0.7 * noise(shape, (14, 2), "oil"))
    stone.color = mix(stone.color, (78, 58, 48), np.clip(0.75 * oiled, 0, 0.7))
    pic.paint(stone.mask, stone.color)
    pic.alpha = np.maximum(pic.alpha, before)
    spots = [(cx + dx, base - 27 + 0.16 * (6 - abs(dx)) ** 1.6 + (dx % 2), 0.55 - 0.03 * dx)
             for dx in range(-6, 7)]
    spots += [(cx + 5 + step % 2, base - 25 + 2.4 * step, 0.40) for step in range(5)]
    greenery.leaves(pic, spots, (greenery.SMALL_LEAF, greenery.TINY_LEAF), LAUREL, "pillar", *seed)
    for dx, dy, color in ((-4, -25, (232, 214, 184)), (0, -22, (182, 76, 64)),
                          (5, -13, (182, 76, 64)), (6, -12, (150, 58, 52))):
        greenery.dot(pic, cx + dx, base + dy, color)


def _potted_laurel(pic: Picture, cx: int, base: int, *seed: object) -> None:
    """Apollo's tree in a jar that lost its neck."""
    dice = rng("laurel", *seed)
    pottery.vessel(pic, cx, base, ((0, 5), (3, 6.6), (9, 8.4), (13, 8), (15, 9)),
                   pottery.TERRACOTTA, "tub", *seed, fill=(70, 50, 42),
                   bands=((9, 11.5, "wave", pottery.SLIP),))
    joinery.pole(pic, [(cx, base - 15, 1.4), (cx + 1, base - 26, 1.1)], "stem", *seed,
                 colors=greenery.STEM)
    spots = []
    for dx, dy, rx, ry in ((0, -40, 5, 7), (-5, -30, 6.5, 6), (5, -29, 6.5, 6), (0, -25, 7, 5)):
        spots += greenery.clump(cx + dx, base + dy, rx, ry, 24, *seed)
    greenery.leaves(pic, sorted(spots, key=lambda spot: spot[1] + 4 * spot[2] + dice.random()),
                    (greenery.SMALL_LEAF, greenery.ROUND_LEAF, greenery.TINY_LEAF), LAUREL, *seed)


def gabled_footprint(w: int, h: int) -> Rects:
    """The ground plan of the house."""
    base = h * T - 8
    return [(16, base - 78, w * T - 32, 80)]
