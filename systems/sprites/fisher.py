"""The fisherman's house: round-ended under thatch, with nets, oars and supper on a line.

Everything here is on the single pixel grid (see ``paint``) and built from the same shell as
the farmhouse (see ``walls`` and ``roofing``).
"""

from __future__ import annotations

import numpy as np
import pygame

import settings as s
from systems.sprites import joinery, pottery, roofing, walls, weaver, yard
from systems.sprites.marks import dot
from systems.sprites.masonry import FIELDSTONES
from systems.sprites.paint import (
    Array, Picture, distance, dome, fractal, grid, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

SEA_WASH = Ramp((120, 100, 92), (164, 144, 126), (204, 186, 160), (226, 212, 186), (242, 232, 210))
DRIFTWOOD = Ramp((66, 56, 56), (102, 90, 86), (142, 130, 120), (180, 170, 156), (212, 204, 188))
NET = Ramp((78, 56, 46), (118, 90, 68), (158, 128, 96), (190, 162, 124), (218, 194, 156))
CORK = Ramp((86, 58, 44), (132, 94, 66), (176, 134, 94), (208, 170, 126), (232, 202, 162))
SEA_PAINT = Ramp((38, 56, 64), (58, 84, 90), (88, 118, 120), (126, 154, 150), (172, 192, 182))
OCTOPUS = Ramp((74, 40, 48), (116, 66, 68), (158, 98, 92), (192, 136, 122), (222, 178, 160))
FISH = Ramp((58, 60, 70), (88, 94, 100), (126, 134, 134), (166, 172, 164), (212, 212, 196))

ROUND_END = 46                      # px over which the wall bends away at the round end


@cached
def fishers_house(w: int = 7, h: int = 6, variant: int = 0, door: int = 3) -> pygame.Surface:
    """The fisherman's: a round-ended house under thatch, nets drying beside it (7x6 tiles).

    ``door`` is the tile column of the door (3 or 4).
    """
    pic = Picture(w * T, h * T)
    seed = ("fisher", variant)
    width, base = w * T, h * T - 8
    left, right = 66, width - 10
    door_x = int(np.clip(door, 3, 4)) * T + T // 2
    y, x = grid(pic.shape)
    columns = np.arange(width) + 0.5

    # The house is painted flat and then bent around its end, as houses were built long ago
    flat = Picture(width, h * T)
    top = np.full(width, base - 68.0)
    walls.wall(flat, left, right, top, base - 6, *seed, wash=SEA_WASH, band=None, care=0.02,
               worn=((right - 14, base - 34, 12, 13), (left + 5, base - 26, 9, 9),
                     (door_x + 24, base - 22, 8, 5)))
    walls.socle(flat, left, right, base, *seed)
    walls.splashed(flat, left, right, base, *seed)
    turn = np.clip((columns - right + ROUND_END) / ROUND_END, 0, 1)
    lift = np.round(17 * (1 - np.sqrt(1 - (turn * 0.99) ** 2))).astype(int)
    rows = np.arange(h * T)[:, None] + lift[None, :]
    inside = rows < h * T
    rows = np.minimum(rows, h * T - 1)
    pic.color = flat.color[rows, np.arange(width)[None, :]]
    pic.alpha = flat.alpha[rows, np.arange(width)[None, :]] * inside
    pic.shade(pic.mask, 0.50 * turn[None, :] ** 1.6)

    joinery.window(pic, left + 10, base - 49, 12, 14, *seed, open_=(True, False), colors=DRIFTWOOD)
    joinery.door(pic, door_x - 16, base - 55, 32, 54, *seed, paint=SEA_PAINT, care=0.04,
                 frame=DRIFTWOOD)
    walls.threshold(pic, door_x, base, *seed)
    edge = base - 60 - lift + 1.6 * np.sin(columns / 23.0)
    walls.eave_shade(pic, edge, left, right, 10, *seed)
    _thatched_roof(pic, left - 9, right + 9, edge, *seed)

    _octopus_line(pic, door_x + 21, right - (34 if door_x < 130 else 7), edge, *seed)
    _oars(pic, right - 32 if door_x < 130 else left + 37, base + (0 if door_x < 130 else 2), *seed)
    net_rack(pic, 5, left - 6, base + 1, *seed)
    _catch(pic, door_x + 34 if door_x < 130 else door_x + 32, base + 3, *seed)
    pic.outline()
    return pic.surface()


def _thatched_roof(pic: Picture, left: int, right: int, edge: Array, *seed: object) -> None:
    """Thick thatch that comes down round over the end of the house, tied down with ropes."""
    shape = pic.shape
    y, x = grid(shape)
    columns = np.arange(shape[1]) + 0.5
    start = np.clip((columns - left) / 14, 0, 1)
    end = np.clip((right - columns) / 74, 0, 1)
    crest = float(edge[left + 20]) - 86
    top = crest + 7 * (1 - np.sqrt(1 - (1 - start) ** 2)) + 66 * (1 - np.sqrt(1 - (1 - end) ** 2)) \
        + 2.2 * np.sin(columns / 31)
    slope = roofing.Slope(top, edge + 2, left, right, 4)
    pic.shade((x > left + 4) & (x < right - 3) & (y > edge[None, :]) & (y < edge[None, :] + 5)
              & pic.mask, 0.3)
    before = pic.mask
    pic.paint((x > left) & (x < right) & (y > top[None, :]) & (y < edge[None, :]),
              roofing.THATCH.dark)
    roofing.thatch_slope(pic, slope, *seed, layers=4)
    straw = (x > left) & (x < right) & (y > top[None, :] - 1) & (y < edge[None, :] + 6)
    # Round over: bright along the back of the roof, dark where it turns away from the sun
    down = np.clip((y - top[None, :]) / np.maximum(edge - top, 1)[None, :], 0, 1)
    pic.color = np.where((straw & ~before | straw & (y < edge[None, :]))[..., None],
                         mix(pic.color, roofing.THATCH.glow,
                             np.clip(0.30 * (1 - down * 3.4), 0, 0.3) * (end[None, :] > 0.6)),
                         pic.color)
    around = np.clip(1 - end, 0, 1)[None, :]
    pic.shade(straw & (y < edge[None, :] + 3), 0.46 * around ** 1.5)
    # The ridge is laid extra thick and pegged; ropes with stones hold the rest in a gale
    ridge = top + 5.5
    tail = np.clip((right - 48 - x) / 26, 0, 1) ** 0.5          # it runs out over the round end
    lump = (np.abs(y - ridge[None, :]) < 6.5 * tail) & (x > left + 1)
    bundle = light(3.0 * np.sqrt(np.clip(1 - ((y - ridge[None, :]) / 7) ** 2, 0, 1))
                   + 1.4 * noise(shape, (12, 2), "ridge", *seed)) - 0.10
    pic.paint(lump, tones(bundle - 0.14 * ((x % 12) < 1.4), roofing.THATCH,
                          speckle(shape, "ridge", *seed, stretch=(3, 1)), 0.12))
    pic.shade((np.abs(y - ridge[None, :] - 7.2 * tail) < 1.2 * tail) & (x > left + 1), 0.34)
    for share in (0.42, 0.72):
        line = top + (edge - top) * share + 1.5 * np.sin(columns / 13 + share * 9)
        on = (np.abs(y - line[None, :]) < 0.9) & (x > left + 1) & (x < right - 5)
        pic.shade((np.abs(y - line[None, :] - 1.4) < 0.9) & (x > left + 1) & (x < right - 5), 0.34)
        pic.paint(on, tones(0.52 - 0.3 * ((x % 4) < 1.4), joinery.REED))
    dice = rng("weights", *seed)
    place = left + 9.0
    while place < right - 8:
        rope_end = float(edge[int(place)]) + 7 + 3 * dice.random()
        start_y = float(top[int(place)]) + (edge[int(place)] - top[int(place)]) * 0.72
        near = distance(shape, [(place, start_y), (place + 0.6, rope_end)])
        pic.paint(near < 0.8, tones(0.46 - 0.3 * ((y % 4) < 1.4), joinery.REED))
        rock = dome(shape, place + 0.6, rope_end + 2, 3.6, 3.2, 3)
        pic.shade((dome(shape, place + 2, rope_end + 4, 4, 3.4) > 0) & pic.mask & (rock <= 0), 0.3)
        pic.paint(rock > 0.4, tones(light(rock) - 0.10, FIELDSTONES[int(dice.integers(3))],
                                    speckle(shape, "weight", place), 0.06))
        place += 27 + 9 * dice.random()


def net_rack(pic: Picture, left: int, right: int, base: int, *seed: object) -> None:
    """A net hung over a pole between two forked posts, its floats along one hem."""
    shape = pic.shape
    y, x = grid(shape)
    top = base - 66
    middle, half = (left + right) / 2, (right - left) / 2
    joinery.pole(pic, [(left + 4, base - 10, 2.0), (left + 6, top - 3, 1.7)], "rack", *seed,
                 colors=DRIFTWOOD)
    joinery.pole(pic, [(right - 4, base - 10, 2.0), (right - 6, top - 3, 1.7)], "rack r", *seed,
                 colors=DRIFTWOOD)
    joinery.pole(pic, [(left - 1, top + 1, 1.7), (right + 2, top - 1, 1.6)], "rail", *seed,
                 colors=DRIFTWOOD)
    across = (x - middle) / half
    # It hangs in swags from where it was thrown over the pole
    swag = np.abs(np.sin((across * 1.25 + 0.35) * np.pi))
    hang = top + 1 + 5.0 * swag * (y > top + 2) * 0.4
    hem = base - 30 + 12 * swag + 5 * noise(shape, (99, 12), "hem", *seed)
    net = (np.abs(across) < 0.86 + 0.05 * np.sin(y / 7)) & (y > hang - 2) & (y < hem)
    pull = np.clip((y - top) / 46, 0, 1)
    folds = noise(shape, (70, 5.5), "folds", *seed) * (1 - 0.35 * pull) + 0.35 * pull * swag
    # Meshes hang as diamonds; where the net lies in folds they close up and darken
    slip = 4.0 * folds + 1.2 * np.sin(y / 11)
    thread = ((x + slip + y * 0.7) % 5 < 1.3) | ((x + slip - y * 0.7) % 5 < 1.3)
    tone = light(5.0 * folds) - 0.24 - 0.06 * across
    grain = speckle(shape, "net", *seed)
    fresh = net & ~pic.mask
    knots = tones(tone + 0.20 * thread, NET, grain, 0.08)
    pic.color[fresh], pic.alpha[fresh] = NET.deep, 0.62         # some ground shines through
    pic.shade(net & ~fresh, 0.45)
    where = net & (thread | (folds < 0.42))
    pic.color[where], pic.alpha[where] = knots[where], 1.0
    rope = net & (y > hem - 1.6)
    pic.color[rope], pic.alpha[rope] = NET.mid, 1.0
    over = (np.abs(across) < 0.86) & (np.abs(y - top - 0.5) < 2.4)
    pic.paint(over, tones(0.60 + 0.3 * (folds - 0.5) - 0.05 * (y - top), NET, grain, 0.10))
    dice = rng("floats", *seed)
    for cx in np.arange(left + 8, right - 7, 6.6):
        cy = float(hem[0, int(cx)]) + dice.random()
        cork = dome(shape, cx, cy, 3.2, 2.7, 2.6)
        pic.paint(cork > 0.3, tones(light(cork) - 0.04, CORK, speckle(shape, "cork", cx), 0.08))
    # A coil of rope and the stone anchor at the foot of a post
    anchor = np.minimum(dome(shape, left + 9, base - 6, 8, 8, 5), 3.6) \
        + 0.8 * noise(shape, 4, "anchor")
    solid = dome(shape, left + 9, base - 6, 8, 8) > 0.25
    pic.paint(solid, tones(light(anchor) - 0.10, FIELDSTONES[2], speckle(shape, "anchor"), 0.06))
    pic.paint(np.hypot(x - left - 9, y - base + 9) < 2, (44, 36, 42))
    pic.paint(np.hypot((x - right + 12) / 7.6, (y - base + 5) / 4.6) < 1, yard.ROPE.deep)
    yard.rope_coil(pic, right - 12, base - 4)


def _oars(pic: Picture, x: int, base: int, *seed: object) -> None:
    """Two oars leaning under the eave, their blades still painted."""
    shape = pic.shape
    y, px = grid(shape)
    for index, (foot, head, tall) in enumerate(((x + 9, x + 3, 74), (x, x + 8, 70))):
        pic.shade((distance(shape, [(foot + 3, base - 6), (head + 8, base - tall + 12)]) < 1.6)
                  & pic.mask, 0.28)
        joinery.pole(pic, [(foot, base - 16, 1.5), (head, base - tall, 1.3)], "oar", index, *seed,
                     colors=DRIFTWOOD)
        along = np.clip((base - y) / 24, 0, 1)
        half = 3.7 * np.sqrt(np.clip(1 - along ** 3, 0, 1)) * np.clip((base - y) * 0.6, 0, 1)
        beside = np.abs(px - foot - (head - foot) * along * 0.32)
        blade = (beside < half) & (y < base) & (y > base - 25)
        value = 0.62 - 0.05 * (px - foot) + 0.3 * (fractal(shape, (9, 2), "blade", index) - 0.5)
        pic.paint(blade, tones(value, DRIFTWOOD, speckle(shape, "blade", index), 0.06))
        paint = SEA_PAINT if index else weaver.MADDER
        pic.paint(blade & (y > base - 18) & (y < base - 11), tones(value, paint), 0.8)
        pic.shade(blade & (beside < 0.7), 0.25)


def _octopus_line(pic: Picture, left: int, right: int, edge: Array, *seed: object) -> None:
    """Supper dries in the wind: an octopus and a few fish on a line under the eave."""
    shape = pic.shape
    y, x = grid(shape)
    high = [float(edge[left]) + 13, float(edge[min(right, shape[1] - 1)]) + 14]
    for px in range(left, right):
        along = (px - left) / (right - left)
        dot(pic, px, round(high[0] + (high[1] - high[0]) * along
                           + 3 * np.sin(np.pi * along)), (116, 90, 66))
    line = high[0] + (high[1] - high[0]) * 0.4 + 2.6
    cx = left + (right - left) * 0.30
    dice = rng("octopus", *seed)
    pic.shade((dome(shape, cx + 4, line + 15, 9, 14) > 0.3) & pic.mask, 0.26)
    for arm in range(7):
        lean = (arm - 3) * 1.9
        length = 15 + 5 * dice.random() - abs(lean) * 0.7
        points = [(cx + lean * 0.3, line + 8, 1.5), (cx + lean, line + 8 + length * 0.5, 1.2),
                  (cx + lean * 1.1 + dice.random() * 2 - 1, line + 8 + length, 0.7)]
        joinery.pole(pic, points, "arm", arm, *seed, colors=OCTOPUS)
    head = dome(shape, cx, line + 4.5, 4.4, 6.2, 4)
    pic.paint(head > 0.4, tones(light(head) - 0.06, OCTOPUS, speckle(shape, "skin", *seed), 0.08))
    for index in range(max(0, int((right - cx - 14) / 8))):
        fx = cx + 14 + index * 8
        fy = line + 1 + dice.random() * 2 - (high[0] - high[1]) * 0.05 * index
        long = 11 + 4 * dice.random()
        body = dome(shape, fx, fy + long * 0.55, 2.5, long * 0.5, 2.4)
        tail = (np.abs(x - fx) < 0.5 + 0.55 * (y - fy - long + 1)) & (y > fy + long - 1) \
            & (y < fy + long + 3)
        cast = dome(shape, fx + 2.5, fy + long * 0.6 + 2, 2.7, long * 0.55)
        pic.shade((cast > 0) & pic.mask, 0.26)
        pic.paint((body > 0.3) | tail, tones(light(body) - 0.20 + 0.10 * (x > fx), FISH,
                                             speckle(shape, "fish", index), 0.05))
        dot(pic, int(fx - 1), int(fy + 2), FISH.deep)


def _catch(pic: Picture, cx: int, base: int, *seed: object) -> None:
    """A flat basket with this morning's sardines and a round fish trap."""
    shape = pic.shape
    y, x = grid(shape)
    dice = rng("catch", *seed)
    pic.shade((dome(shape, cx + 3, base - 3, 19, 5) > 0) & pic.mask, 0.40)
    pottery.vessel(pic, cx + 12, base - 4, ((0, 6), (4, 8), (11, 8.6), (17, 5.6), (20, 6.2)),
                   joinery.WICKER, "creel", *seed)
    creel = (np.abs(x - cx - 12) < 9) & (y > base - 21) & (y < base - 1)
    twined = ((x + 3 * (np.floor((y - base) / 2) % 2)) % 6) < 3
    pic.shade(creel & twined & (np.hypot(x - cx - 12, (y - base + 24) * 2) > 6), 0.16)
    pic.shade(creel & ((y - base) % 4 < 1) & (y > base - 19), 0.22)
    side = (np.abs(x - cx + 6) < 12 - 0.35 * (y - base + 8)) & (y > base - 7) & (y < base)
    weave = 0.52 - 0.022 * (x - cx + 6) + 0.16 * (((x + 3 * np.floor(y / 2)) % 6) < 3) \
        - 0.12 * ((y % 2) < 1)
    pic.paint(side, tones(weave, joinery.WICKER))
    brim = ((x - cx + 6) / 12.6) ** 2 + ((y - base + 8) / 4.4) ** 2 < 1
    pic.paint(brim, tones(0.72 - 0.02 * (x - cx + 6), joinery.WICKER,
                          speckle(shape, "brim", *seed), 0.10))
    inner = ((x - cx + 6) / 10.6) ** 2 + ((y - base + 8) / 3.0) ** 2 < 1
    pic.paint(inner, (60, 50, 52))
    for _ in range(9):
        fx, fy = cx - 6 + 15 * (dice.random() - 0.5), base - 8.5 + 3 * (dice.random() - 0.5)
        fish = dome(shape, fx, fy, 4.2, 1.3, 1.5)
        pic.paint((fish > 0.2) & (y < base - 5), tones(light(fish) - 0.08, FISH))


def fishers_footprint(w: int, h: int) -> Rects:
    """The house with its round end, and the net beside it."""
    base = h * T - 8
    round_end = w * T - 22
    return [(66, base - 66, round_end - 66, 68), (round_end, base - 58, 14, 48),
            (6, base - 12, 54, 12)]
