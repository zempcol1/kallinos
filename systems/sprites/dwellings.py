"""Village houses of mudbrick on a fieldstone foot, limewashed and tiled.

Everything here is on the single pixel grid (see ``paint``). A house is painted back to
front: the far roof slope, the front slope, the wall with its door and windows, then the
shade of the eave over it and at last what the people who live there have put outside.
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, household, joinery, pottery, roofing, walls
from systems.sprites.masonry import FIELDSTONES, fit, lay_courses, stonework
from systems.sprites.paint import (
    Array, Picture, box, distance, dome, fractal, grid, light, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

FLOOR = Ramp((52, 38, 40), (84, 62, 54), (122, 94, 72), (156, 126, 94), (184, 154, 118))

WALL_HIGH = 74                      # from the ground to the eave
VENT = (52, 57)                     # the smoke hole in the roof
SMOKE = (VENT[0], VENT[1] - 3)


@cached
def farmhouse(w: int = 7, h: int = 6, variant: int = 0, door: int = 3) -> object:
    """The house of a small farmer, designed for 7x6 tiles: one tiled room, one open shed.

    ``door`` is the tile column of the door (1 to 3).
    """
    pic = Picture(w * T, h * T)
    seed = ("farmhouse", variant)
    width, height = w * T, h * T
    base = height - 8                                   # where the walls meet the ground
    split = width - 70                                  # the house left of it, the shed right
    left, right = 10, split
    edge = walls.bent(width, base - WALL_HIGH, 2.0, 1.6, "eave", *seed)
    crest = walls.bent(width, 29, 4.5, 1.6, "crest", *seed)
    back = walls.bent(width, 5, 3.5, 1.6, "back", *seed)
    roof_left, roof_right = 3, split + 7

    _shed(pic, split - 2, width - 5, base - 3, *seed)

    door_x = int(np.clip(door, 1, 3)) * T + T // 2
    window_x = left + 26 if door >= 2 else right - 38
    far = roofing.Slope(back, crest, roof_left, roof_right, 3.0, away=True)
    roofing.tile_slope(pic, far, "far", *seed, bright=-0.12, slipped=0.0)
    walls.wall(pic, left, right, edge - 2, base - 6, *seed,
               worn=((right - 8, base - 26, 10, 14), (left + 5, base - 58, 9, 12),
                     (window_x + 24, base - 32, 12, 9)))
    walls.socle(pic, left, right, base, *seed)
    walls.splashed(pic, left, right, base, *seed)
    joinery.window(pic, window_x, base - 53, 15, 17, *seed, open_=(True, False))
    joinery.door(pic, door_x - 16, base - 59, 32, 58, *seed)
    niche_x = right - 11
    if right - door_x > 34:
        household.niche(pic, niche_x, base - 34, *seed)

    front = roofing.Slope(crest, edge, roof_left, roof_right, 7.0)
    walls.eave_shade(pic, edge, left, right, 11, *seed)
    ends = list(range(left + 6, right, 15))
    walls.rafters(pic, edge, ends, *seed)
    walls.threshold(pic, door_x, base, *seed)
    hung = ((window_x + 27, household.garlic), (window_x + 34, household.herbs),
            (window_x - 14, household.herbs))
    for index, (x, thing) in enumerate(hung):
        if abs(x - door_x) > 19:
            thing(pic, x, int(edge[x]) + 5, *seed, index)

    vent = VENT
    roofing.tile_slope(pic, front, "front", *seed, vent=vent)
    roofing.smoke_vent(pic, *vent, *seed)
    roofing.ridge(pic, crest, roof_left, roof_right, *seed)
    roofing.eave(pic, front, *seed)

    household.broom(pic, door_x + 22, base, *seed)
    _bench(pic, window_x - 6, base + 3, 36, *seed)
    _vine(pic, door_x - 25, base + 2, edge, door_x + 30, *seed)
    pic.outline()
    return pic.surface()


def _bench(pic: Picture, x: int, base: int, length: int, *seed: object) -> None:
    """A plank on two stones under the window, with a jug and a bowl of olives on it."""
    shape = pic.shape
    seat = base - 14
    pic.shade(box(shape, x + 1, seat + 2, length + 3, 11) & pic.mask, 0.46)
    for lx in (x + 5, x + length - 6):
        rock = dome(shape, lx, base - 4, 5.4, 6.4, 4.2)
        rock = np.minimum(rock, 3.4) + 0.8 * noise(shape, 3, "leg", lx) * (rock > 0)
        pic.paint((rock > 0.8) & (grid(shape)[0] > seat + 2),
                  tones(light(rock) - 0.16, FIELDSTONES[0], speckle(shape, "leg", lx), 0.06))
    joinery.beam(pic, x, seat - 4, length, 5, "seat", *seed, colors=joinery.OLD_TIMBER, bright=0.16)
    joinery.beam(pic, x, seat + 1, length, 3, "rim", *seed, colors=joinery.OLD_TIMBER, bright=-0.10)
    pic.shade(box(shape, x + 6, seat - 3, 12, 3), 0.25)
    pottery.jug(pic, x + 9, seat - 1, 15, *seed, colors=pottery.TERRACOTTA)
    pottery.vessel(pic, x + 24, seat - 1, pottery.scaled(pottery.BOWL, 5, 6), pottery.BUFF, *seed,
                   fill=(70, 76, 46))


def _vine(pic: Picture, x: int, base: int, edge: Array, reach: int, *seed: object) -> None:
    """An old grape vine that climbs beside the door and roofs it with its leaves."""
    dice = rng("vine", *seed)
    top = int(edge[x]) + 6
    wood = greenery.STEM
    shadow = distance(pic.shape, [(x + 5, base - 6), (x + 4, base - 34), (x + 8, top + 6)])
    pic.shade((shadow < 2.4) & pic.mask, 0.26)
    joinery.pole(pic, [(x - 3, base + 1, 2.0), (x + 1, base - 5, 2.6)], "root", *seed, colors=wood)
    joinery.pole(pic, [(x + 5, base + 1, 1.6), (x + 1, base - 6, 2.4)], "root r", *seed,
                 colors=wood)
    joinery.pole(pic, [(x + 1, base - 3, 3.0), (x - 1, base - 17, 2.5), (x + 2, base - 32, 2.1),
                       (x, top + 6, 1.9), (x + 5, top - 1, 1.6)], "trunk", *seed, colors=wood)
    joinery.pole(pic, [(x + 1, base - 5, 1.6), (x + 3, base - 20, 1.4), (x - 1, base - 36, 1.3),
                       (x - 6, top + 4, 1.2)], "second", *seed, colors=wood)
    # A pole on two brackets carries the canes over the door
    joinery.pole(pic, [(x - 8, top - 1, 1.4), (reach, top - 2, 1.4)], "trellis", *seed)
    clumps = []
    place = x - 9.0
    while place < reach + 2:
        over = np.sin(np.pi * np.clip((place - x + 9) / (reach - x + 11), 0, 1))
        clumps.append((place, top - 1 + 3.5 * dice.random() - 1.5 * over,
                       5.5 + 3 * dice.random(), 4.2 + 2.6 * over * dice.random()))
        place += 5.5 + 3.5 * dice.random()
    # First the shade the leaves throw on wall and door, then the leaves
    y, _ = grid(pic.shape)
    fallen = np.zeros(pic.shape, bool)
    leafy = noise(pic.shape, 3, "leafy", *seed)
    for cx, cy, rx, ry in clumps:
        dark = dome(pic.shape, cx + 4, cy + 7, rx + 1, ry + 3)
        fallen |= (dark > 0.55 * leafy) & (y > cy)
    pic.shade(fallen & pic.mask, 0.32)
    spots = []
    for cx, cy, rx, ry in clumps:
        spots += greenery.clump(cx, cy, rx, ry, int(rx * ry * 0.36), *seed)
    for cx, long in ((x - 8, 13), (reach - 4, 6), (reach - 15, 8)):    # canes hang down
        for step in range(long // 3):
            spots.append((cx + 2.4 * np.sin(step * 1.7), top + 5 + step * 3.2,
                          0.5 - 0.02 * step + 0.12 * (dice.random() - 0.5)))
    greenery.leaves(pic, sorted(spots, key=lambda spot: spot[1] + 4 * spot[2]),
                    (greenery.VINE_LEAF_SMALL, greenery.VINE_LEAF, greenery.VINE_LEAF_SMALL,
                     greenery.ROUND_LEAF), greenery.VINE, *seed)
    for cx in (x + 8, x + 19, reach - 9, reach - 1):
        greenery.grapes(pic, int(cx), top + 5 + int(dice.integers(0, 4)), *seed)


def _shed(pic: Picture, left: int, right: int, base: int, *seed: object) -> None:
    """An open shelter leaning on the house: reed roof on posts, firewood and jars inside."""
    width = pic.shape[1]
    foot = walls.bent(width, base - 50, 0, 2.0, "shed", *seed)
    top = walls.bent(width, base - 106, 1, 1.4, "shed top", *seed)
    y, x = grid(pic.shape)
    within = (x > left) & (x < right - 2)
    floor = base - 20                           # where the back wall meets the ground
    # The back wall: fieldstone, a last bit of sun on its foot, night under the roof
    blocks = lay_courses(left, right, base - 56, floor + 1, (8, 13), "back", *seed)
    color, stones = stonework(fit(pic.shape, blocks, "back", *seed), "back", *seed)
    rear = within & (y > base - 54) & (y <= floor)
    pic.paint(rear, (58, 44, 46))
    pic.paint(rear & stones, color)
    dark = 0.76 - 0.44 * np.clip((y - base + 48) / 32, 0, 1) ** 1.5 \
        - 0.10 * np.clip((x - left) / (right - left), 0, 1)
    pic.shade(rear, dark, (30, 22, 34))
    # The trodden floor is lit from the front
    ground = within & (y > floor) & (y < base - 1)
    into = (y - floor) / (base - floor)
    earth = 0.20 + 0.42 * into + 0.3 * (fractal(pic.shape, (4, 9), "floor", *seed) - 0.5)
    pic.paint(ground, tones(earth, FLOOR, speckle(pic.shape, "floor", stretch=(1, 2)), 0.06))
    pic.shade(within & (y > floor) & (y < floor + 3), 0.45)
    pic.shade(ground & (x < left + 7), 0.35)
    fringe = within & (y >= base - 1) & (y < base + 1.5 * noise(pic.shape, (99, 4), "sill", *seed))
    pic.color[fringe], pic.alpha[fringe] = FLOOR.dark, 0.6
    pic.shade((dome(pic.shape, right - 15, base - 7, 15, 5) > 0) & ground, 0.4)
    pottery.pithos(pic, right - 17, base - 7, 34, *seed, bright=-0.08)
    dice = rng("shed", *seed)
    logs = []
    for row in range(5):
        cx = left + 6 + (row % 2) * 3.0
        while cx < left + 25 - row * 1.4:
            r = 3.0 + 1.1 * dice.random()
            logs.append((cx, base - 9 - row * 5.6, r))
            cx += r * 1.86 + 0.3
    pic.shade(box(pic.shape, left + 4, base - 7, 25, 3) & ground, 0.35)
    pic.paint(box(pic.shape, left + 3, base - 31, 21, 25), (44, 32, 36))
    joinery.log_ends(pic, logs, "shed", *seed)
    pic.shade(within & (y > base - 54) & (y < base) & (pic.alpha > 0.9),
              0.60 * np.clip(1 - (y - base + 50) / 30, 0, 1))
    joinery.pole(pic, [(right - 4, base + 3, 3.2), (right - 5, base - 26, 2.7),
                       (right - 4, base - 52, 2.6)], "post", *seed)
    roof = roofing.Slope(top, foot, left - 4, right + 3, 3)
    roofing.thatch_slope(pic, roof, *seed)
    # Poles and stones hold the reed down in the winter storms
    for share, tilt in ((0.30, 2.0), (0.72, -1.5)):
        height = base - 106 + 56 * share
        joinery.pole(pic, [(left + 4, height + tilt, 1.4), (right + 2, height - tilt, 1.3)],
                     "weight", share, *seed, colors=joinery.OLD_TIMBER)
        for px in (left + 16 + 20 * share, right - 8 - 10 * share):
            rock = dome(pic.shape, px, height - 1, 4, 3, 2.6)
            pic.shade((dome(pic.shape, px + 1, height + 1, 5, 3.4) > 0) & pic.mask, 0.36)
            pic.paint(rock > 0.3, tones(light(rock) - 0.10, FIELDSTONES[0],
                                        speckle(pic.shape, "stone", px), 0.06))


def farmhouse_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    """The ground plan: the house and the shed set back beside it."""
    split, base = w * T - 70, h * T - 8
    return [(10, base - 78, split - 10, 80), (split, base - 70, 66, 66)]
