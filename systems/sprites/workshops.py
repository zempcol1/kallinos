"""Houses that show the trade of the people in them: the potter, the weaver, the fisherman.

Everything here is on the single pixel grid (see ``paint``) and built from the same shell as
the farmhouse (see ``walls`` and ``roofing``). Each house has its own outline: the potter's
steps down from the house over the open workshop to the kiln.
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, joinery, pottery, roofing, walls
from systems.sprites.masonry import FIELDSTONES, fit, joints, lay_courses, stonework
from systems.sprites.paint import (
    Array, Picture, box, distance, dome, fractal, grid, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

FLOOR = Ramp((52, 38, 40), (84, 62, 54), (122, 94, 72), (156, 126, 94), (184, 154, 118))


# ── The potter ───────────────────────────────────────────────────────────────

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
                pic.color[py, px] = mix(pic.color[py, px], SLIP_BLACK.mid, 0.85 - 0.45 * worn[py, px])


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
    pic.paint(ground, tones(earth, FLOOR, speckle(pic.shape, "floor", stretch=(1, 2)), 0.06))
    pic.shade(inside, dark, (34, 24, 36))
    pic.shade(within & (y > floor) & (y < floor + 3), 0.45)
    fringe = within & (y >= base - 1) & (y < base + 1.5 * noise(pic.shape, (99, 4), "sill", *seed))
    pic.color[fringe], pic.alpha[fringe] = FLOOR.dark, 0.6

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
        pottery.vessel(pic, cx, base, pottery.scaled(pottery.JUG, tall * 0.9, tall * 0.36), RAW_CLAY,
                       *seed, handles=((1, tall * 0.45, tall * 0.82, 1.4),), bright=bright,
                       grip=0.9)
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
    pottery.vessel(pic, cx, base - 11, ((0, 3.4), (3, 5.6), (8, 6.6), (12, 5.0), (14, 5.4)), WET_CLAY,
                   "thrown", *seed, bright=0.04)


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
    for crack in (((cx - 20, base - 40), (cx - 15, base - 33), (cx - 17, base - 26)),
                  ((cx - 7, base - 57), (cx - 9, base - 46), (cx - 5, base - 39), (cx - 7, base - 34))):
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
    blocks = lay_courses(cx - radius, cx + radius, base - low - 6, base + 11, (9, 12), "ring", *seed)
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
                   red, *seed, bands=((5, 7, "line", pottery.SLIP), (9.5, 14, "tongues", pottery.SLIP)),
                   handles=((-1, 9, 15, 1.2), (1, 9, 15, 1.2)), worn=0.2)


def potters_footprint(w: int, h: int) -> Rects:
    """The house, the workshop set back beside it, and the kiln."""
    base = h * T - 8
    return [(148, base - 78, w * T - 156, 80), (70, base - 70, 78, 68), (8, base - 40, 60, 40)]


# ── The weaver ───────────────────────────────────────────────────────────────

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
        greenery.dot(pic, px, round(top + 5 * np.sin(np.pi * along)), (112, 86, 62))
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
    strand = np.sqrt(np.clip(1 - ((away - half / 2 - slit / 2) / np.maximum(half / 2, 0.5)) ** 2, 0, 1))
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
