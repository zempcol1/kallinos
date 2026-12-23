"""The old tower: stone below, doves above, and the low wing where a veteran lives.

Everything here is on the single pixel grid (see ``paint``) and built from the same shell as
the farmhouse (see ``walls`` and ``roofing``).
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, joinery, pottery, roofing, walls
from systems.sprites.masonry import FIELDSTONES, fit, joints, lay_courses, stonework
from systems.sprites.paint import (
    Picture, box, distance, dome, grid, light, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

ROSE = Ramp((124, 84, 78), (164, 118, 102), (202, 156, 132), (222, 184, 158), (240, 212, 188))
BRONZE = Ramp((62, 44, 34), (104, 74, 44), (152, 112, 62), (196, 156, 92), (236, 208, 150))
DOVE = {"w": (238, 230, 216), "l": (206, 198, 192), "g": (160, 154, 158), "d": (112, 106, 116),
        "e": (52, 40, 48), "o": (206, 132, 78)}

TOWER = (12, 104)                   # its left and right wall
TOWER_HIGH = 150                    # from the ground to its eave
STONE_HIGH = 82                     # how far up it is built of stone

_DOVE_SITS = ("..www......", ".wewwl.....", "oowwwl.....", "..wwwlll...", "..wwllllgg.",
              "..lwwllgggd", "...llllg.dd", "....ggg....", "....o.o....")
_DOVE_SLEEPS = ("...ww....", "..wwwll..", ".wwwllllg", ".lwllllgd", "..llgggd.")


@cached
def tower_house(w: int = 6, h: int = 8, variant: int = 0, door: int = 4) -> object:
    """An old tower with doves under its roof and a low wing: a veteran's house (6x8 tiles).

    ``door`` is the tile column of the door: 4 in the wing or 1 in the tower.
    """
    pic = Picture(w * T, h * T)
    seed = ("tower", variant)
    width, base = w * T, h * T - 8
    left, split = TOWER
    in_wing = door > 2
    door_x = (4 if in_wing else 1) * T + T // 2

    _wing(pic, split - 4, width - 10, base, door_x if in_wing else None, *seed)

    edge = walls.bent(width, base - TOWER_HIGH, 0.6, 1.2, "eave", *seed)
    walls.wall(pic, left, split, edge - 2, base - STONE_HIGH + 4, *seed, wash=ROSE, band=None,
               care=0.02, worn=((left + 6, base - 128, 9, 14), (split - 10, base - 92, 15, 9)))
    _stone_storey(pic, left, split, base, *seed)
    walls.splashed(pic, left, split, base, *seed)
    joinery.window(pic, 50, base - 119, 15, 19, *seed)
    _dove_holes(pic, left + 13, base - 141, 6, *seed)
    for x, y in ((left + 20, base - 62), (split - 20, base - 58)):
        if in_wing or abs(x - door_x) > 24:
            _slit(pic, x, y, *seed)
    if not in_wing:
        joinery.door(pic, door_x - 16, base - 57, 32, 56, *seed, paint=None)
        walls.threshold(pic, door_x, base, *seed)
    walls.eave_shade(pic, edge, left, split, 10, *seed)
    walls.rafters(pic, edge, list(range(left + 6, split, 15)), *seed)
    top = roofing.hipped_roof(pic, left - 7, split + 7, edge, 58, 46, *seed)
    _finial(pic, *top, *seed)
    for x, y, sits, flip in ((left + 3, int(edge[left]) - 16, True, False),
                             (top[0] + 21, int(top[1]) + 21, True, True),
                             (top[0] + 32, int(top[1]) + 34, False, True)):
        _dove(pic, x, y, _DOVE_SITS if sits else _DOVE_SLEEPS, flip)
    pic.outline()
    return pic.surface()


def _wing(pic: Picture, left: int, right: int, base: int, door_x: int | None,
          *seed: object) -> None:
    """The low part of the house, where people live today."""
    width = pic.shape[1]
    edge = walls.bent(width, base - 68, 1.0, 1.4, "wing", *seed)
    crest = walls.bent(width, base - 138, 2.0, 1.4, "wing top", *seed)
    walls.wall(pic, left, right, edge - 2, base - 6, "wing", *seed, wash=ROSE, care=0.06,
               worn=((right - 4, base - 30, 8, 12), (left + 12, base - 40, 7, 9)))
    walls.socle(pic, left, right, base, "wing", *seed)
    walls.splashed(pic, left, right, base, "wing", *seed)
    if door_x is None:
        door_x = left + 36
        joinery.window(pic, door_x - 8, base - 50, 15, 17, *seed)
    else:
        joinery.door(pic, door_x - 16, base - 57, 32, 56, *seed)
        walls.threshold(pic, door_x, base, *seed)
    walls.eave_shade(pic, edge, left, right, 9, "wing", *seed)
    walls.rafters(pic, edge, list(range(left + 12, right, 15)), "wing", *seed)
    _shield(pic, right - 12, base - 38, 11, *seed)
    _spear(pic, left + 16, base + 1, *seed)
    slope = roofing.Slope(crest, edge, left, right + 7, 6)
    roofing.tile_slope(pic, slope, "wing", *seed, slipped=0.05)
    # The tower throws its shadow across the low roof
    y, x = grid(pic.shape)
    reach = 27 + 0.16 * (y - crest[None, :]) + 1.5 * noise(pic.shape, (5, 99), "reach", *seed)
    pic.shade((x > left) & (x < left + reach) & (y > crest[None, :]) & (y < edge[None, :])
              & pic.mask, 0.34)
    roofing.ridge(pic, crest, left + 2, right + 7, "wing", *seed)
    roofing.eave(pic, slope, "wing", *seed)


def _stone_storey(pic: Picture, left: int, right: int, base: int, *seed: object) -> None:
    """The lower storey, built for bad times: fieldstone between corners of big hewn blocks."""
    dice = rng("tower", *seed)
    part = Picture(right - left + 10, STONE_HIGH + 12)
    shape = part.shape
    y, x = grid(shape)
    foot = STONE_HIGH + 5
    blocks = lay_courses(4, shape[1] - 4, 3, foot + 4, (10, 16), "tower", *seed)
    color, stones = stonework(fit(shape, blocks, "tower", *seed), "tower", *seed)
    inside = (x > 5) & (x < shape[1] - 5) & (y > 5) \
        & (y < foot + 2.4 * noise(shape, (99, 9), "sunk", *seed))
    part.paint(inside, joints(shape, *seed))
    part.paint(inside & stones, color)
    for side in (0, 1):                         # long and short blocks take turns at the corners
        cy, long, quoins = float(foot + 2), dice.random() < 0.5, []
        while cy > 4:
            high = 12 + 3 * dice.random()
            wide = (23 if long else 14) + 3 * dice.random()
            middle = 4 + wide / 2 if side == 0 else shape[1] - 4 - wide / 2
            quoins.append((middle, cy - high / 2, wide / 2, high / 2, 0))
            cy, long = cy - high, not long
        corner = fit(shape, quoins, "quoin", side, *seed, warp=0.5)
        color, stones = stonework(corner, "quoin", side, *seed, bright=0.04,
                                  colors=(FIELDSTONES[0], FIELDSTONES[2]))
        part.paint(inside & (corner.depth > -0.3), joints(shape, *seed))
        part.paint(inside & stones, color)
    part.outline(0.4, 0.0)
    pic.stamp(part, left - 5, base - STONE_HIGH - 5)
    joinery.beam(pic, left - 2, base - STONE_HIGH - 3, right - left + 4, 5, "belt", *seed,
                 colors=joinery.OLD_TIMBER, bright=0.08)
    pic.shade(box(pic.shape, left, base - STONE_HIGH + 2, right - left, 4), 0.36)


def _slit(pic: Picture, x: int, y: int, *seed: object) -> None:
    """A slit to look and shoot through, under one long stone."""
    shape = pic.shape
    pic.paint(box(shape, x - 2, y, 4, 17), (36, 26, 32))
    pic.paint(box(shape, x + 1, y + 2, 1, 15), FIELDSTONES[0].mid)
    stone = box(shape, x - 8, y - 6, 17, 6)
    pic.paint(stone, tones(0.62 - 0.05 * (grid(shape)[0] - y + 6), FIELDSTONES[0],
                           speckle(shape, "slit", x, *seed), 0.08))
    pic.shade(box(shape, x - 8, y - 1, 17, 1), 0.4)


def _dove_holes(pic: Picture, x: int, y: int, count: int, *seed: object) -> None:
    """A row of nesting holes under the eave with a ledge to land on."""
    shape = pic.shape
    dice = rng("doves", *seed)
    for hole in range(count):
        hx = x + hole * 13 + int(dice.integers(-1, 2))
        if 34 < hx - TOWER[0] < 56:
            continue
        dark = box(shape, hx - 3, y, 6, 7) | box(shape, hx - 2, y - 1, 4, 1)
        pic.paint(dark, (44, 32, 38))
        pic.paint(box(shape, hx + 2, y + 1, 1, 6), ROSE.dark)
        joinery.beam(pic, hx - 5, y + 7, 10, 3, "ledge", hole, *seed, colors=joinery.OLD_TIMBER,
                     bright=0.12)
        pic.shade(box(shape, hx - 4, y + 10, 10, 2), 0.3)
        streak = 4 + 9 * dice.random()
        pic.paint(box(shape, hx - 1 + int(dice.integers(-2, 3)), y + 9, 2, streak),
                  walls.LIME.glow, 0.45)


def _dove(pic: Picture, x: float, y: float, rows: tuple[str, ...], flip: bool) -> None:
    for down, row in enumerate(rows):
        for across, mark in enumerate(reversed(row) if flip else row):
            if mark != ".":
                greenery.dot(pic, int(x) + across, int(y) + down, DOVE[mark])


def _finial(pic: Picture, x: float, y: float, *seed: object) -> None:
    """A clay palmette on a ball at the top of the roof."""
    pottery.vessel(pic, x, y + 5, ((0, 7.5), (4, 6.4), (6, 3.4), (8, 3)), roofing.TILE_BUFF,
                   "finial", *seed, mouth=False)
    roofing.palmette(pic, int(x), int(y) - 15, *seed)


def _shield(pic: Picture, cx: float, cy: float, radius: float, *seed: object) -> None:
    """A hoplite's round shield on its peg, its bronze still polished on feast days."""
    shape = pic.shape
    y, x = grid(shape)
    away = np.hypot(x - cx, y - cy)
    pic.shade((np.hypot(x - cx - 2.5, y - cy - 3) < radius + 0.5) & pic.mask, 0.42)
    bowl = dome(shape, cx, cy, radius + 3, radius + 3, 7) + 0.5 * noise(shape, 3, "dents", *seed)
    value = light(bowl) - 0.08
    pic.paint(away < radius, tones(value, BRONZE, speckle(shape, "bronze", *seed), 0.04))
    pic.paint(away < radius - 2.4, tones(value - 0.04, Ramp(
        (62, 28, 36), (98, 42, 44), (134, 60, 54), (166, 90, 76), (204, 140, 118)),
        speckle(shape, "paint", *seed), 0.05))
    pic.shade((np.abs(away - radius + 2.2) < 0.7), 0.36)
    for row, marks in enumerate(_OWL):
        for column, mark in enumerate(marks):
            if mark != ".":
                greenery.dot(pic, int(cx) - 5 + column, int(cy) - 6 + row,
                             {"w": (236, 214, 164), "l": (206, 172, 114), "e": (50, 30, 34)}[mark])


# Athena's owl looks at everybody who comes to the door
_OWL = ("..w.....w..", "..wwwwwww..", ".wewwlwwew.", ".weewlweew.", "..wwlelww..", "..lwwlwwl..",
        "..lwlwlwl..", "..llwlwll..", "...llwll...", "....l.l....", "...ll.ll...")


def _spear(pic: Picture, x: int, base: int, *seed: object) -> None:
    """The spear that leaned here since the last war, with its bronze point."""
    top = base - 62
    pic.shade((distance(pic.shape, [(x + 3, base - 5), (x + 9, top + 14)]) < 1.1) & pic.mask, 0.26)
    joinery.pole(pic, [(x, base, 1.0), (x + 4, top + 8, 0.9)], "spear", *seed)
    point = ("..g..", ".gl..", ".gl..", "ggld.", "ggld.", ".gld.", ".gld.", "..l..", "..d..")
    for down, row in enumerate(point):
        for across, mark in enumerate(row):
            if mark != ".":
                greenery.dot(pic, x + 2 + across, top + down,
                             {"g": BRONZE.glow, "l": BRONZE.light, "d": BRONZE.dark}[mark])


def tower_footprint(w: int, h: int) -> Rects:
    """The tower and the wing beside it."""
    base = h * T - 8
    left, split = TOWER
    return [(left, base - 70, split - left, 72), (split, base - 70, w * T - 10 - split, 72)]
