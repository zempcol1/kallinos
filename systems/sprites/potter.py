"""The potter's house: kiln, open workshop and home in a row, stepping up from the fire.

Everything here is on the single pixel grid (see ``paint``) and built from the same shell as
the farmhouse (see ``walls`` and ``roofing``).
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, joinery, pottery, roofing, walls
from systems.sprites.masonry import FIELDSTONES, fit, joints, lay_courses, stonework
from systems.sprites.paint import (
    Picture, box, distance, dome, fractal, grid, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

CLAY_WASH = Ramp((112, 74, 54), (152, 106, 72), (190, 142, 96), (214, 172, 122), (232, 200, 154))
SLIP_BLACK = Ramp((44, 30, 34), (64, 44, 44), (84, 58, 52), (108, 78, 66), (138, 106, 88))
KILN_CLAY = Ramp((86, 54, 46), (126, 84, 64), (166, 120, 88), (198, 154, 116), (224, 188, 148))
RAW_CLAY = Ramp((90, 70, 62), (136, 112, 92), (182, 156, 124), (212, 190, 156), (234, 218, 188))
WET_CLAY = Ramp((70, 48, 44), (104, 74, 62), (142, 106, 86), (178, 144, 118), (218, 194, 170))
GLAZED = Ramp((28, 22, 28), (44, 34, 38), (62, 48, 48), (96, 76, 72), (170, 142, 124))
EMBER = ((255, 206, 110), (240, 140, 60), (196, 78, 44), (120, 44, 40))

KILN = (37, 60)                     # its middle and its width
KILN_SMOKE = (KILN[0] + 1, 122)

# A horse in the old geometric manner, painted on the wall with a rest of slip
_HORSE = (
    "...........kk....",
    "..........kkkk...",
    ".........kkkkkkk.",
    ".........kkkk.kkk",
    "k.......kkkk...k.",
    "kk.....kkkkk.....",
    ".kkkkkkkkkk......",
    ".kkkkkkkkkk......",
    ".kkkk...kkk......",
    ".kkk....kk.k.....",
    ".kk.k...k..k.....",
    ".k..k...k..k.....",
    ".k..k...k...k....",
    ".kk.kk..kk..kk...",
)


@cached
def potters_house(w: int = 8, h: int = 6, variant: int = 0, door: int = 5) -> object:
    """The potter's: his kiln, his open workshop and the house, side by side (8x6 tiles).

    ``door`` is the tile column of the door (5 or 6).
    """
    pic = Picture(w * T, h * T)
    seed = ("potter", variant)
    width, base = w * T, h * T - 8
    split, right = 148, width - 8
    door_x = int(np.clip(door, 5, 6)) * T + T // 2
    window_x = 218 if door_x < 200 else 166

    _workshop(pic, 70, split + 4, base - 3, *seed)

    edge = walls.bent(width, base - 75, 1.6, 1.6, "eave", *seed)
    crest = walls.bent(width, 31, 3.0, 1.6, "crest", *seed)
    back = walls.bent(width, 8, 2.5, 1.6, "back", *seed)
    roof_left, roof_right = split - 7, width - 2
    roofing.tile_slope(pic, roofing.Slope(back, crest, roof_left, roof_right, 3.0, away=True),
                       "far", *seed, bright=-0.12, slipped=0.0)
    walls.wall(pic, split, right, edge - 2, base - 6, *seed, wash=CLAY_WASH, band=SLIP_BLACK,
               care=0.13, worn=((right - 5, base - 60, 10, 13), (split + 3, base - 34, 9, 13)))
    walls.socle(pic, split, right, base, *seed)
    walls.splashed(pic, split, right, base, *seed)
    joinery.window(pic, window_x, base - 58, 13, 15, *seed, open_=(False, True))
    joinery.door(pic, door_x - 16, base - 59, 32, 58, *seed, paint=None)
    _painted_horse(pic, door_x + 20 if door_x < 200 else door_x - 38, base - 46, *seed)
    walls.eave_shade(pic, edge, split, right, 11, *seed)
    walls.rafters(pic, edge, list(range(split + 7, right, 15)), *seed)
    walls.threshold(pic, door_x, base, *seed)
    front = roofing.Slope(crest, edge, roof_left, roof_right, 6.6)
    roofing.tile_slope(pic, front, "front", *seed, slipped=0.05)
    roofing.ridge(pic, crest, roof_left, roof_right, *seed)
    roofing.eave(pic, front, *seed, missing=0.0)

    _kiln(pic, KILN[0], base - 2, KILN[1] / 2, *seed)
    _fired_ware(pic, window_x + 6, base + 2, *seed)
    pic.outline()
    return pic.surface()


def _painted_horse(pic: Picture, x: int, y: int, *seed: object) -> None:
    """The potter tried out his slip on the wall."""
    worn = noise(pic.shape, 3, "horse", *seed)
    for row, marks in enumerate(_HORSE):
        for column, mark in enumerate(marks):
            if mark == "k":
                px, py = x + column, y + row
                pic.color[py, px] = mix(pic.color[py, px], SLIP_BLACK.mid,
                                        0.85 - 0.45 * worn[py, px])


def _workshop(pic: Picture, left: int, right: int, base: int, *seed: object) -> None:
    """The open front of the workshop: raw pots dry on planks, the wheel stands in the light."""
    width = pic.shape[1]
    foot = walls.bent(width, base - 55, 1.5, 1.6, "shop", *seed)
    crest = walls.bent(width, base - 112, 3, 1.6, "shop top", *seed)
    back = crest - 17
    y, x = grid(pic.shape)
    floor = base - 19
    within = (x > left) & (x < right)
    inside = within & (y > base - 58) & (y <= floor)
    plaster = 0.60 + 0.4 * (fractal(pic.shape, 12, "plaster", *seed) - 0.5)
    pic.paint(inside, tones(plaster, CLAY_WASH, speckle(pic.shape, "in", stretch=(1, 2)), 0.05))
    dark = 0.80 - 0.46 * np.clip((y - base + 54) / 36, 0, 1) ** 1.3
    ground = within & (y > floor) & (y < base - 1)
    into = (y - floor) / (base - floor)
    earth = 0.22 + 0.44 * into + 0.3 * (fractal(pic.shape, (4, 9), "floor", *seed) - 0.5)
    pic.paint(ground, tones(earth, walls.FLOOR, speckle(pic.shape, "floor", stretch=(1, 2)), 0.06))
    pic.shade(inside, dark, (34, 24, 36))
    pic.shade(within & (y > floor) & (y < floor + 3), 0.45)
    fringe = within & (y >= base - 1) & (y < base + 1.5 * noise(pic.shape, (99, 4), "sill", *seed))
    pic.color[fringe], pic.alpha[fringe] = walls.FLOOR.dark, 0.6

    dice = rng("shop", *seed)
    for shelf, tall, kinds in ((base - 37, 11, "cjbcajcb"), (base - 20, 15, "ajhaj")):
        joinery.beam(pic, left + 5, shelf, right - left - 12, 3, "shelf", *seed,
                     colors=joinery.OLD_TIMBER, bright=0.06)
        pic.shade(box(pic.shape, left + 5, shelf + 3, right - left - 12, 3), 0.40)
        place = left + 11.0
        for kind in kinds:
            size = tall * (0.9 + 0.2 * dice.random())
            wide = _raw_pot(pic, kind, place, shelf + 1, size, *seed, shelf,
                            bright=-0.06 if tall > 12 else -0.14)
            place += wide * 2 + 1.5 + 2 * dice.random()
            if place > right - 14:
                break
    _wheel(pic, left + 25, base - 1, *seed)
    _clay_heap(pic, right - 17, base - 2, *seed)
    joinery.pole(pic, [(left + 3, base + 3, 3.1), (left + 4, base - 28, 2.7),
                       (left + 3, base - 57, 2.6)], "post", *seed)
    slope = roofing.Slope(crest, foot, left - 5, right + 6, 4.4)
    roofing.tile_slope(pic, roofing.Slope(back, crest, left - 5, right + 6, 2.2, away=True),
                       "shop far", *seed, bright=-0.12, slipped=0.0)
    walls.eave_shade(pic, foot, left, right, 7, "shop", *seed)
    roofing.tile_slope(pic, slope, "shop", *seed, slipped=0.07)
    roofing.ridge(pic, crest, left - 5, right + 2, "shop", *seed)
    roofing.eave(pic, slope, "shop", *seed, missing=0.3)


def _raw_pot(pic: Picture, kind: str, cx: float, base: float, tall: float, *seed: object,
             bright: float) -> float:
    """One pot of unfired clay: a(mphora), j(ug), h(ydria), b(owl) or c(up); returns its radius."""
    more = {"colors": RAW_CLAY, "bright": bright}
    if kind == "a":
        pottery.amphora(pic, cx, base, tall, *seed, painted=False, grip=0.9, **more)
        return tall * 0.32 + 1
    if kind == "j":
        pottery.vessel(pic, cx, base, pottery.scaled(pottery.JUG, tall * 0.9, tall * 0.36),
                       RAW_CLAY, *seed, handles=((1, tall * 0.45, tall * 0.82, 1.4),),
                       bright=bright, grip=0.9)
        return tall * 0.36 + 1
    if kind == "h":
        pottery.vessel(pic, cx, base, pottery.scaled(pottery.PITHOS, tall, tall * 0.42), RAW_CLAY,
                       *seed, bright=bright)
        return tall * 0.42
    low = tall * (0.5 if kind == "b" else 0.36)
    pottery.vessel(pic, cx, base, pottery.scaled(pottery.BOWL, low, tall * 0.42), RAW_CLAY, *seed,
                   bright=bright)
    if kind == "c":                             # cups dry upside down on each other
        pottery.vessel(pic, cx, base - low, pottery.scaled(pottery.BOWL, low, tall * 0.42),
                       RAW_CLAY, *seed, bright=bright)
    return tall * 0.42


def _wheel(pic: Picture, cx: float, base: float, *seed: object) -> None:
    """The potter's wheel on its low pivot, a jar half thrown and still wet on it."""
    shape = pic.shape
    y, x = grid(shape)
    pic.shade((dome(shape, cx + 2, base - 2, 15, 4.5) > 0) & pic.mask, 0.42)
    joinery.beam(pic, cx - 3, base - 9, 6, 8, "pivot", *seed)
    side = ((x - cx) / 13) ** 2 + ((y - base + 9.5) / 4.6) ** 2 < 1
    disc = ((x - cx) / 13) ** 2 + ((y - base + 12) / 4.6) ** 2 < 1
    pic.paint(side, tones(0.24 - 0.008 * (x - cx), joinery.TIMBER))
    ring = np.hypot((x - cx) / 13, (y - base + 12) / 4.6)
    pic.paint(disc, tones(0.62 - 0.014 * (x - cx) + 0.06 * np.cos(ring * 14), joinery.OLD_TIMBER,
                          speckle(shape, "wheel", *seed, stretch=(1, 3)), 0.06))
    pottery.vessel(pic, cx, base - 11, ((0, 3.4), (3, 5.6), (8, 6.6), (12, 5.0), (14, 5.4)),
                   WET_CLAY, "thrown", *seed, bright=0.04)


def _clay_heap(pic: Picture, cx: float, base: float, *seed: object) -> None:
    """Clay from the river bed, kneaded into loaves and kept wet."""
    shape = pic.shape
    for dx, dy, rx, ry in ((-6, 0, 7.5, 5), (6, 0, 7, 5.2), (0, -5.5, 7, 5)):
        loaf = dome(shape, cx + dx, base - 5 + dy, rx, ry, 4.4) + 0.6 * noise(shape, 3, "loaf", dx)
        where = dome(shape, cx + dx, base - 5 + dy, rx, ry) > 0.12
        pic.shade((dome(shape, cx + dx + 1, base - 4 + dy, rx + 1.5, ry + 1) > 0) & pic.mask, 0.34)
        pic.paint(where, tones(light(loaf) - 0.10, WET_CLAY, speckle(shape, "heap", dx), 0.05))


def _kiln(pic: Picture, cx: int, base: int, radius: float, *seed: object) -> None:
    """A small updraft kiln: stones around the fire below, over them a beehive of clay.

    It is built up and broken open again for every firing, so it is all patches and soot.
    """
    shape = pic.shape
    y, x = grid(shape)
    low = 17
    pottery.vessel(pic, cx, base - 1, ((0, radius - 1), (low, radius - 1), (low + 1, radius - 2),
                                       (low + 13, radius - 2.6), (low + 25, radius - 7),
                                       (low + 33, radius - 13), (low + 38, radius - 19),
                                       (low + 41, radius - 20)), KILN_CLAY, "kiln", *seed,
                   tilt=0.30, fill=(24, 18, 24))
    drum = pic.mask & (np.abs(x - cx) < radius) & (y > base - low - 50) & (y < base + 12)
    across = np.clip((x - cx) / radius, -1, 1)
    sag = 0.30 * radius * np.sqrt(1 - across ** 2)          # we look down on it a little
    lumps = light(3.4 * fractal(shape, (7, 10), "lumps", *seed)) - 0.70
    pic.color = np.where(drum[..., None], pic.color * (1 + 0.75 * lumps[..., None]), pic.color)
    patches = drum & (fractal(shape, 9, "patches", *seed) > 0.62)
    pic.color = np.where(patches[..., None], mix(pic.color, CLAY_WASH.light, 0.30), pic.color)
    for crack in ([(-20, 40), (-15, 33), (-17, 26)], [(-7, 57), (-9, 46), (-5, 39), (-7, 34)]):
        crack = [(cx + dx, base - up) for dx, up in crack]
        pic.shade(drum & (distance(shape, crack) < 0.7), 0.42)
    # Hatch where the ware goes in, walled up with clay and sherds
    hatch = ((x - cx - 9) / 10.5) ** 2 + ((y - base + low + 9) / 13) ** 2
    seam = drum & (np.abs(np.sqrt(hatch) - 1) < 0.10) & (y < base - low + 7)
    pic.shade(seam, 0.50)
    filling = drum & (hatch < 0.86) & (y < base - low + 7)
    blocks = lay_courses(cx - 3, cx + 21, base - low - 24, base - low + 8, (6, 9), "hatch", *seed)
    color, bricks = stonework(fit(shape, blocks, "hatch", *seed), "hatch", *seed,
                              colors=(KILN_CLAY, roofing.TILE_RED), bevel=1.6)
    pic.paint(filling, mix(color, pic.color, 0.35))
    pic.shade(filling & ~bricks, 0.22)
    # The ring of stones around the fire
    ring = drum & (y > base - low + sag - 7)
    blocks = lay_courses(cx - radius, cx + radius, base - low - 6, base + 11, (9, 12), "ring",
                         *seed)
    warped = Picture(shape[1], shape[0])
    color, stones = stonework(fit(shape, blocks, "ring", *seed), "ring", *seed)
    warped.paint(np.ones(shape, bool), joints(shape, "ring", *seed))
    warped.paint(stones, color)
    rows = np.clip(np.round(y - 0.5 - sag + 7).astype(int), 0, shape[0] - 1)
    columns = (x - 0.5).astype(int)
    pic.paint(ring, warped.color[rows, columns])
    pic.shade(ring, np.clip(0.02 + 0.36 * across, 0, 1))
    pic.shade(drum & (np.abs(y - base + low - sag + 8) < 1), 0.3)
    # Soot: out of the top, and over the mouth of the fire
    top = np.clip(1 - np.hypot((x - cx - 2) / 17, (y - base + low + 41) / 19), 0, 1)
    pic.color = np.where(drum[..., None], mix(pic.color, (44, 34, 40), np.clip(
        1.5 * top * (0.5 + 0.8 * noise(shape, (12, 3), "top", *seed)), 0, 0.8)), pic.color)
    fire_x, fire_y = cx - 9, base + 6
    licked = np.clip(1 - np.hypot((x - fire_x) / 13, (y - fire_y + 20) / 17), 0, 1)
    pic.color = np.where(drum[..., None], mix(pic.color, (40, 30, 36), np.clip(
        1.3 * licked * (0.5 + 0.7 * noise(shape, (10, 3), "lick", *seed)), 0, 0.75)), pic.color)
    _fire_mouth(pic, fire_x, fire_y, *seed)


def _fire_mouth(pic: Picture, cx: float, base: float, *seed: object) -> None:
    """The stoking hole: two boulders and a lintel, embers inside, brushwood ready beside it."""
    shape = pic.shape
    y, x = grid(shape)
    hole = (np.abs(x - cx) < 7) & (y > base - 15) & (y < base) | (
        ((x - cx) / 7) ** 2 + ((y - base + 14) / 4) ** 2 < 1)
    pic.paint(hole, (30, 20, 26))
    dice = rng("embers", *seed)
    for _ in range(26):
        ex, ey = cx + 11 * (dice.random() - 0.5), base - 1 - 7 * dice.random() ** 1.8
        heat = int(np.clip((base - ey) / 2.4 + 1.2 * (dice.random() - 0.3), 0, 3))
        greenery.dot(pic, int(ex), int(ey), EMBER[heat])
    glow = np.clip(1 - np.hypot((x - cx) / 9, (y - base + 1) / 13), 0, 1)
    pic.color = np.where(hole[..., None], mix(pic.color, (206, 96, 48), 0.55 * glow), pic.color)
    for dx, rx, ry in ((-9.5, 4.6, 8), (9.5, 4.4, 7.4)):
        rock = np.minimum(dome(shape, cx + dx, base - 6, rx, ry, 4.4), 3.2) \
            + 0.8 * noise(shape, 3, "cheek", dx) * (dome(shape, cx + dx, base - 6, rx, ry) > 0)
        pic.paint(rock > 0.7, tones(light(rock) - 0.12, FIELDSTONES[0],
                                    speckle(shape, "cheek", dx), 0.06))
    lintel = np.minimum(dome(shape, cx + 0.5, base - 17, 13, 4.2, 4), 2.8)
    pic.paint(lintel > 0.6, tones(light(lintel) - 0.20, FIELDSTONES[2],
                                  speckle(shape, "lintel", *seed), 0.06))
    pic.shade((lintel > 0.6) & (np.abs(x - cx) < 7), 0.36, (30, 22, 30))
    for twig in range(9):
        start = cx + 14 + twig * 1.5 + dice.random()
        joinery.pole(pic, [(start, base + 1 - 1.5 * dice.random(), 0.9),
                           (start + 9 + 6 * dice.random(), base - 5 - 5 * dice.random(), 0.7)],
                     "twig", twig, *seed, colors=joinery.BARK)


def _fired_ware(pic: Picture, cx: float, base: float, *seed: object) -> None:
    """The good pieces stand outside for everybody to see: black glaze and red clay."""
    red = pottery.TERRACOTTA
    pic.shade(box(pic.shape, cx - 14, base - 6, 34, 5) & pic.mask, 0.34)
    pottery.vessel(pic, cx + 11, base - 3, pottery.scaled(pottery.AMPHORA, 27, 8.6), GLAZED, *seed,
                   bands=((12, 17.5, "line", (190, 116, 78)), (4, 5.4, "line", (190, 116, 78))),
                   handles=((-1, 16, 24.5, 1.8), (1, 16, 24.5, 1.8)), worn=0.1)
    pottery.vessel(pic, cx - 7, base - 1, ((0, 5), (2, 4), (4, 6), (9, 9.4), (15, 9.8), (17, 10.6)),
                   red, *seed, worn=0.2,
                   bands=((5, 7, "line", pottery.SLIP), (9.5, 14, "tongues", pottery.SLIP)),
                   handles=((-1, 9, 15, 1.2), (1, 9, 15, 1.2)))


def potters_footprint(w: int, h: int) -> Rects:
    """The house, the workshop set back beside it, and the kiln."""
    base = h * T - 8
    return [(148, base - 78, w * T - 156, 80), (70, base - 70, 78, 68), (8, base - 40, 60, 40)]
