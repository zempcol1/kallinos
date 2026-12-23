"""What stands around a temple: the great altar, gifts to the goddess, water to wash hands.

Everything here is on the single pixel grid (see ``paint``).
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, pottery
from systems.sprites.doric import (
    BLUE, LAUREL, LIMESTONE, OCHRE, RED, STUCCO, bare, column, dressed, fillet, hanging, swag,
    weathered,
)
from systems.sprites.paint import (
    Picture, box, distance, dome, fractal, grid, light, limb, mix, noise, rng, speckle,
    tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pediment import owl, sphinx
from systems.sprites.pixel_art import cached
from systems.sprites.shrines import ASH, EMBERS

T = s.TILE

Rects = list[tuple[int, int, int, int]]

BRONZE = Ramp((44, 40, 36), (84, 68, 46), (136, 108, 62), (186, 154, 92), (234, 214, 152))
VERDIGRIS = Ramp((38, 58, 56), (58, 88, 80), (88, 124, 108), (126, 160, 138), (170, 194, 168))
MARBLE = Ramp((104, 90, 88), (152, 136, 124), (198, 182, 158), (224, 211, 187), (244, 235, 214))
WATER = Ramp((40, 58, 72), (62, 88, 102), (94, 124, 136), (142, 168, 174), (206, 220, 214))
CHAR = Ramp((24, 18, 24), (40, 30, 34), (62, 48, 50), (92, 76, 74), (130, 114, 106))
FADED_HAIR = Ramp((84, 66, 62), (122, 96, 84), (160, 130, 110), (192, 164, 140), (220, 198, 172))
BONE = Ramp((104, 86, 74), (156, 136, 114), (204, 186, 156), (230, 217, 190), (248, 240, 220))


def _plinth(pic: Picture, cx: float, foot: float, steps: tuple[tuple[float, float, float], ...],
            *seed: object, colors: Ramp = LIMESTONE) -> float:
    """Slabs on top of each other, each (half width, front height, top depth); returns the top."""
    shape = pic.shape
    y, x = grid(shape)
    grain = speckle(shape, "plinth", *seed, stretch=(1, 2))
    rough = fractal(shape, 5, "plinth", *seed)
    for index, (half, front, deep) in enumerate(steps):
        inside = np.abs(x - cx) < half
        face = inside & (y > foot - front) & (y <= foot)
        top = inside & (y > foot - front - deep) & (y <= foot - front)
        pic.paint(top, tones(light(1.4 * rough) + 0.08, colors, grain, 0.045))
        value = light(1.6 * rough) - 0.22 - 0.05 * np.clip((x - cx) / half, -1, 1)
        pic.paint(face, tones(value, colors, grain, 0.045))
        lip = inside & (np.abs(y - foot + front) < 0.6) & (noise(shape, 4, "lip", index) > 0.2)
        pic.color = np.where(lip[..., None], mix(pic.color, colors.glow, 0.45), pic.color)
        foot = foot - front - deep * 0.55
        pic.shade(inside & (y > foot - 0.5) & (y < foot + 1.6) & (np.abs(x - cx) < half - 1), 0.12)
    return foot


# ── The altar ────────────────────────────────────────────────────────────────

# An ox skull from the last great feast, hung up with its ribbons
_OX = (
    "b.............c",
    "ab...........cc",
    ".ab.........cb.",
    ".aabeddddddcbb.",
    "..aedddddddcb..",
    "....dkdddkc....",
    "....dkkdkkc....",
    "....eddddcc....",
    ".....edddc.....",
    ".....eddcc.....",
    ".....dkdkb.....",
    "......dccb.....",
    "......bab......",
)
ASH_ALTAR_SMOKE = (47, 8)


@cached
def ash_altar(w: int = 3, h: int = 2, variant: int = 0) -> object:
    """The great altar before the temple: blocks, scrolls at both ends, a hill of old ash."""
    pic = Picture(w * T, h * T)
    seed = ("ash altar", variant)
    shape = pic.shape
    y, x = grid(shape)
    dice = rng(*seed)
    cx, foot = shape[1] / 2, shape[0] - 3
    grain = speckle(shape, "altar", *seed, stretch=(1, 2))
    half = 36
    top = _plinth(pic, cx, foot, ((45, 5, 5), (41, 4, 4)), *seed)

    # The block, two courses of limestone under stucco, with a painted foot
    crown = top - 24
    dressed(pic, cx - half, cx + half, crown, top, 24, "body", *seed, rows=2, bright=-0.02)
    body = box(shape, cx - half, crown, 2 * half, top - crown)
    coat = light(1.6 * fractal(shape, 7, "coat", *seed)) - 0.05 - 0.07 * (x - cx) / half
    held = body & (fractal(shape, 10, "held", *seed) + 0.012 * (top - y) > 0.46)
    pic.paint(held, tones(coat, STUCCO, grain, 0.04, steps=12))
    under = body & ~held
    under[1:, 1:] &= held[:-1, :-1]
    pic.shade(under, 0.26)
    band = held & (y > top - 6) & (y < top - 2)
    pic.paint(band, tones(coat - 0.12, BLUE, grain, 0.05), 0.85)
    pic.paint(held & (np.abs(y - top + 7) < 0.6), RED.mid, 0.8)
    pic.shade(body & (y > top - 1.6), 0.36)

    # The slab on top: a red moulding, a bright edge, the table seen from above
    table = crown - 5
    pic.shade(box(shape, cx - half, crown, 2 * half, 4), 0.36)
    edge = box(shape, cx - half - 4, table, 2 * half + 8, 5.4)
    value = light(1.4 * fractal(shape, 5, "edge", *seed)) - 0.04 - 0.05 * (x - cx) / half
    pic.paint(edge, tones(value - 0.16 * (y > crown - 1), STUCCO, grain, 0.04, steps=12))
    pic.paint(edge & (np.abs(y - table - 3.6) < 0.7) & (noise(shape, 5, "red") > 0.25), RED.mid,
              0.8)
    deep = 14
    plate = box(shape, cx - half - 4, table - deep, 2 * half + 8, deep)
    soot = np.clip(1.1 - np.hypot((x - cx) / 30, (y - table + 6) / 10), 0, 1)
    pic.paint(plate, tones(light(1.5 * fractal(shape, 6, "table", *seed)) + 0.05, LIMESTONE, grain,
                           0.05))
    pic.shade(plate, 0.62 * soot, (58, 46, 48))
    for side in (-1, 1):                                # bolsters that end in scrolls
        sx = cx + side * (half - 2)
        roll = np.sqrt(np.clip(36 - (x - sx) ** 2, 0, None)) * box(shape, sx - 6, table - deep - 3,
                                                                    12, deep + 1)
        pic.mould(roll, STUCCO, -0.02 - 0.06 * side, grain, above=0.8)
        pic.shade((np.abs(x - sx) < 6) & (np.abs(y - table + 9) < 0.7), 0.3)
        disc = dome(shape, sx, table - 1.5, 6.8, 6.8, 2.4)
        pic.shade((dome(shape, sx + 1.4, table + 0.6, 7, 7) > 0) & pic.mask, 0.34)
        pic.mould(disc, STUCCO, 0.04 - 0.04 * side, grain, above=0)
        angle = np.arctan2(y - table + 1.5, (x - sx) * side)
        away = np.hypot(x - sx, y - table + 1.5)
        groove = np.abs((away - angle / (2 * np.pi) * 2.6) % 2.6 - 1.3) < 0.55
        pic.paint((disc > 0) & groove & (away > 1.4) & (away < 6), RED.dark, 0.75)
        greenery.dot(pic, int(sx), int(table - 1.5), OCHRE.light)
    bare(pic, body | edge, 0.78, *seed, cell=6)

    # A hill of ash, charred wood in it, embers that never quite go out
    ragged = fractal(shape, 5, "hill", *seed)
    hill = np.maximum(dome(shape, cx - 7, table - 5, 18, 11, 7), dome(shape, cx + 9, table - 4, 16,
                                                                    8.5, 5.5))
    hill = np.maximum(hill, dome(shape, cx, table - 2, 27, 6, 3))
    hill = hill * (0.75 + 0.5 * ragged) * (y < table + 2.4 * ragged - 0.6)
    pic.shade((np.roll(hill, (1, 3), (0, 1)) > 1.4) & plate, 0.3)
    pic.mould(0.6 * hill, ASH, -0.04 + 0.5 * (fractal(shape, 4, "ash", *seed) - 0.5),
              speckle(shape, "ash", *seed), 0.12, above=0.8)
    for sx, long in ((cx - 13, 7), (cx - 11, 4), (cx + 17, 5)):      # some has run over the edge
        run = distance(shape, [(sx, table - 1), (sx + 0.6, table + long)])
        pic.paint(run < 1.0, tones(0.62 - 0.03 * (y - table), ASH, shape=shape), 0.8)
    pit = dome(shape, cx - 1, table - 7.5, 14, 4.8)
    pic.shade((pit > 0.35 + 0.5 * ragged) & (hill > 1.3), 0.66, (48, 34, 38))
    for index in range(8):
        px, py = cx - 12 + 22 * dice.random(), table - 10 + 5.5 * dice.random()
        lean, long = 6 * (dice.random() - 0.5), 2.5 + 2.5 * dice.random()
        stick = distance(shape, [(px - long, py + lean * 0.5), (px + long, py - lean * 0.5)])
        pic.paint(stick < 0.95, tones(0.18 + 0.4 * (y < py) + 0.05 * index % 2, CHAR, shape=shape))
    for index in range(34):
        reach, turn = dice.random() ** 0.6, 6.28 * dice.random()
        greenery.dot(pic, int(cx - 1 + 11 * reach * np.cos(turn)),
                     int(table - 7.5 + 3.4 * reach * np.sin(turn)), EMBERS[index % 3])
    pic.color = pic.color + pit[..., None] * np.array((46, 18, 2))
    for bx, by in ((cx + 15, table - 5), (cx + 11, table - 9.5), (cx - 19, table - 4)):   # bones
        for dx in range(4):
            greenery.dot(pic, int(bx) + dx, int(by) - (dx > 1), BONE.glow if dx % 3 else BONE.light)

    # Ribbons, a garland and the skull of the ox
    middle = crown + 11
    swag(pic, hanging(cx - 29, cx - 7, crown + 4, 8, 8), "left", *seed, thick=2.2, blooms=3)
    swag(pic, hanging(cx + 7, cx + 29, crown + 4, 7, 8), "right", *seed, thick=2.2, blooms=3)
    for dx, long, paint in ((-30, 15, RED), (30, 16, RED), (-7, 11, STUCCO), (8, 12, STUCCO)):
        fillet(pic, cx + dx, crown + 3, long, *seed, colors=paint)
    tint = {"a": BONE.deep, "b": BONE.dark, "c": BONE.mid, "d": BONE.light, "e": BONE.glow,
            "k": (62, 46, 48)}
    for lift, look in ((2, None), (0, tint)):           # first its shadow, then itself
        for row, marks in enumerate(_OX):
            for column_, mark in enumerate(marks):
                at = int(middle) - 7 + row + lift, int(cx) - 7 + column_ + lift
                if mark != ".":
                    pic.color[at] = look[mark] if look else mix(pic.color[at], (62, 44, 62), 0.45)
    # A jug for the wine, a flat bowl, barley on the step
    ledge = foot - 9
    pottery.jug(pic, cx + 31, ledge + 0.5, 13, *seed, colors=pottery.TERRACOTTA)
    pottery.vessel(pic, cx - 33, ledge + 0.5, pottery.scaled(pottery.BOWL, 4, 6), pottery.BUFF,
                   *seed, fill=(88, 34, 48))
    weathered(pic, pic.mask & (y > crown), *seed, amount=0.7)
    for _ in range(5):
        greenery.grass_tuft(pic, cx - 42 + 84 * dice.random(), foot, 3 + 3 * dice.random(), *seed,
                            blades=4)
    pic.outline(0.5, 0.18)
    return pic.surface()


def ash_altar_footprint(w: int, h: int) -> Rects:
    """The lowest step."""
    return [(w * T // 2 - 45, h * T - 28, 90, 25)]


# ── Gifts ────────────────────────────────────────────────────────────────────

@cached
def bronze_tripod(w: int = 1, h: int = 2, variant: int = 0) -> object:
    """The prize of an old contest: a cauldron on three legs, set on a stone that tells of it."""
    pic = Picture(w * T, h * T)
    seed = ("tripod", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = 16.0, shape[0] - 3
    grain = speckle(shape, "bronze", *seed)

    ground = _plinth(pic, cx, foot, ((13.5, 4, 3), (11, 9, 6)), *seed, colors=MARBLE)
    face = foot - 15
    dice = rng("letters", *seed)
    for line in range(3):                               # who won it, and for whom
        lx = cx - 8.5 + dice.random()
        while lx < cx + 7.5 - 3 * (line == 2):
            for dy in range(2):
                if dice.random() < 0.8:
                    greenery.dot(pic, int(lx), int(face + 2.5 + line * 3) + dy, RED.dark
                                 if dice.random() < 0.7 else MARBLE.dark)
            lx += 1.5 + 1.2 * (dice.random() < 0.6)

    stone = pic.color.copy()
    bowl_y = ground - 24                                # the rim of the cauldron
    ring = limb(shape, [(cx - 6.5, ground - 11.5, 0.9), (cx, ground - 9.6, 0.9),
                        (cx + 6.5, ground - 11.5, 0.9)])
    back = limb(shape, [(cx, bowl_y + 8, 1.3), (cx, ground - 5.5, 1.1)])
    pic.mould(back, BRONZE, -0.32, grain)
    pic.mould(ring, BRONZE, -0.16, grain)
    for side in (-1, 1):
        leg = limb(shape, [(cx + side * 7.5, bowl_y + 5, 2.2), (cx + side * 7.8, ground - 12, 1.6),
                           (cx + side * 8.6, ground - 1.5, 1.5)])
        pic.mould(leg, BRONZE, 0.02 - 0.12 * (side > 0), grain, 0.07)
        paw = dome(shape, cx + side * 9.0, ground - 0.6, 2.8, 2.0, 2.2)
        pic.mould(paw, BRONZE, 0.04 - 0.08 * (side > 0), grain)
        brace = limb(shape, [(cx + side * 7.2, ground - 5, 0.7), (cx, ground - 15.5, 0.7)])
        pic.mould(brace, BRONZE, -0.10, grain, above=0.2)
    pottery.vessel(pic, cx, bowl_y + 13.5, ((0, 2), (1.2, 6), (4, 10), (8, 11.6), (11.5, 11.2),
                                            (13, 12)), BRONZE, *seed, tilt=0.26, bright=0.03,
                   fill=(54, 58, 52))
    for side in (-1, 1):                                # round handles stand on the rim
        hx, hy = cx + side * 7.4, bowl_y - 4.2
        away = np.hypot((x - hx) * 1.15, y - hy)
        handle = np.sqrt(np.clip(1.3 ** 2 - (away - 3.9) ** 2, 0, None))
        pic.mould(handle, BRONZE, 0.05 - 0.10 * (side > 0), grain, above=0.3)
    green = fractal(shape, 5, "verdigris", *seed) + 0.10 * (y > bowl_y + 6)
    metal = pic.mask & (pic.color != stone).any(axis=2)
    grey = pic.color.mean(axis=2) / 255
    pic.color = np.where((metal & (green > 0.62))[..., None],
                         mix(pic.color, tones(grey * 1.25, VERDIGRIS), 0.72), pic.color)
    if variant % 2:
        swag(pic, hanging(cx - 10.5, cx + 10.5, bowl_y + 3, 6, 8), *seed, thick=1.7, blooms=2,
             shadow=(1, 2))
    else:
        fillet(pic, cx - 9, bowl_y + 1.5, 13, *seed)
        fillet(pic, cx + 9.5, bowl_y + 1.5, 10, *seed, colors=STUCCO)
    pic.outline(0.5, 0.2)
    return pic.surface()


@cached
def votive_column(w: int = 1, h: int = 3, variant: int = 0) -> object:
    """A slim column with a painted sphinx on top; on odd variants the owl of the goddess."""
    pic = Picture(w * T, h * T)
    seed = ("votive column", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = 16.0, shape[0] - 3
    grain = speckle(shape, "votive", *seed)
    ground = _plinth(pic, cx, foot, ((12.5, 5, 4), (9.5, 5, 5)), *seed)
    pic.shade((dome(shape, cx + 2, ground, 8, 3) > 0) & pic.mask, 0.4)
    doric = variant % 2
    top = 25.0 if doric else 30.0
    column(pic, cx, ground - 1, ground - 1 - top, 5.2, 4.3, *seed, flutes=14,
           capital=11 if doric else 6, spread=2.0 if doric else 1.4)
    if doric:
        owl(pic, cx, top, *seed, small=True)
    else:                                               # an Ionic capital: two scrolls
        cushion = box(shape, cx - 8, top - 0.5, 16, 5)
        pic.paint(cushion, tones(0.60 - 0.02 * (x - cx) - 0.12 * (y > top + 3), STUCCO, grain,
                                 0.05))
        for side in (-1, 1):
            sx, sy = cx + side * 7.6, top + 4
            scroll = dome(shape, sx, sy, 4.2, 4.2, 2.2)
            pic.mould(scroll, STUCCO, 0.04 - 0.08 * side, grain, above=0)
            away = np.hypot(x - sx, y - sy)
            pic.shade((np.abs(away - 2.2) < 0.55) & (scroll > 0), 0.45, (110, 40, 40))
            greenery.dot(pic, int(sx), int(sy), OCHRE.light)
        pic.paint(box(shape, cx - 9.5, top - 2, 19, 2),
                  tones(0.80, STUCCO, grain, 0.05, shape=shape))
        pic.paint(box(shape, cx - 5, top + 2, 10, 1), RED.mid, 0.8)
        sphinx(pic, cx + 0.5, top - 1, flip=bool(variant % 4))
    fillet(pic, cx - 3.5, top + 12, 14, *seed)
    fillet(pic, cx + 0.5, top + 12, 10, *seed, colors=OCHRE)
    ribbon = distance(shape, [(cx - 5, top + 11.5), (cx, top + 13), (cx + 5, top + 11.5)])
    pic.paint((ribbon < 1.1) & pic.mask, tones(0.60 - 0.03 * (x - cx), RED))
    weathered(pic, pic.mask & (y > top + 14), *seed, amount=0.8)
    pic.outline(0.5, 0.2)
    return pic.surface()


@cached
def water_basin(w: int = 1, h: int = 2, variant: int = 0) -> object:
    """A marble basin on a foot: who enters the sanctuary washes his hands here."""
    pic = Picture(w * T, h * T)
    seed = ("basin", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = 15.5, shape[0] - 3
    ground = _plinth(pic, cx, foot, ((11, 5, 6),), *seed)
    pic.shade((dome(shape, cx + 2, ground, 9, 3) > 0) & pic.mask, 0.42)
    tall = 33.0
    pottery.vessel(pic, cx, ground, ((0, 7.4), (2.4, 7.2), (4, 4.6), (6, 4.0), (17, 3.4), (19, 4.8),
                                     (20.5, 4.4), (22, 6), (26, 12), (28, 13.6), (30, 14.4),
                                     (tall, 14.8)), MARBLE, *seed, tilt=0.30, mouth=False,
                   bright=-0.02)
    shaft = (np.abs(x - cx) < 4) & (y > ground - 18) & (y < ground - 5)
    pic.shade(shaft & ((np.floor(x - cx + 40) % 3) == 0), 0.22)
    pic.shade((np.abs(x - cx) < 9) & (y > ground - 24) & (y < ground - 15) & pic.mask, 0.26)
    rim_y = ground - tall
    letters = (np.abs(x - cx) < 9.5) & (np.abs(y - rim_y - 7 + 0.018 * (x - cx) ** 2) < 1.1) \
        & ((np.floor(x) % 3) < 2) & (speckle(shape, "word", *seed) > -0.5)
    pic.paint(letters & pic.mask, RED.dark, 0.6)
    ring = ((x - cx) / 15.2) ** 2 + ((y - rim_y) / 6.2) ** 2 < 1
    pool = ((x - cx) / 12.8) ** 2 + ((y - rim_y - 0.2) / 4.5) ** 2 < 1
    pic.paint(ring, tones(light(1.5 * fractal(shape, 5, "rim", *seed)) + 0.06 - 0.006 * (x - cx),
                          MARBLE, speckle(shape, "rim", *seed), 0.05))
    sky = 0.40 + 0.10 * (y - rim_y) + 0.03 * (cx - x) \
        + 0.4 * (noise(shape, (1.6, 6), "ripple", *seed) - 0.5)
    pic.paint(pool, tones(sky, WATER, steps=7))
    pic.shade(pool & (y < rim_y - 2.4 + 0.02 * (x - cx) ** 2), 0.42)
    spots = [(cx - 6 + 1.7 * step, rim_y + 1.2 - 0.3 * step, 0.55 + 0.05 * step)
             for step in range(6)]
    greenery.leaves(pic, spots, (greenery.TINY_LEAF, greenery.SMALL_LEAF), LAUREL, *seed, shade=0.2)
    wet = fractal(shape, (12, 3), "wet", *seed)
    pic.shade(pic.mask & (y > rim_y + 6) & (wet > 0.62), 0.22, (56, 62, 78))
    pottery.hydria(pic, 26.5, foot + 0.5, 15, *seed, colors=pottery.BUFF)
    pic.outline(0.5, 0.2)
    return pic.surface()


# ── The maiden ───────────────────────────────────────────────────────────────

# Her face: level brows, almond eyes painted long ago, cheeks lifted by the archaic smile.
# Digits are marble, dark to light; b brows, k e eyes, r lips, p the last blush
_MAIDEN = (
    "..56777665..",
    ".5677777654.",
    ".6777777665.",
    ".67bb77bb65.",
    ".6777777665.",
    ".67kk77kk55.",
    ".677e776e55.",
    ".5777785654.",
    ".5p5r77r4p..",
    "..577rr654..",
    "...566654...",
)
# Marble that a hundred summers have warmed
_PARIAN = Ramp((104, 88, 82), (152, 132, 114), (194, 174, 146), (218, 201, 172), (236, 223, 197))


@cached
def kore(w: int = 1, h: int = 2, variant: int = 0) -> object:
    """A painted marble maiden on a base, given by a family for a daughter; stiff and smiling."""
    pic = Picture(w * T, h * T)
    seed = ("kore", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = 16.0, shape[0] - 3
    grain = speckle(shape, "kore", *seed)
    first, second = ((RED, BLUE), (BLUE, OCHRE), (OCHRE, RED))[variant % 3]
    ground = _plinth(pic, cx, foot, ((12, 6, 5), (8.5, 2, 3)), *seed) - 0.5
    for index in range(6):                              # her name, or the giver's
        greenery.dot(pic, int(cx - 7 + index * 2.6), int(foot - 4), RED.dark)
        greenery.dot(pic, int(cx - 7 + index * 2.6), int(foot - 3), RED.dark)
    neck = ground - 33

    # The long dress: folds that fan out from the hand that gathers it
    up = ground - y
    half = np.interp(up, [0, 3, 13, 20, 24, 28.5, 31.5, 33.5],
                     [6.6, 6.2, 5.6, 5.2, 5.9, 6.9, 6.0, 2.6])
    dress = (np.abs(x - cx) < half) & (up > 0) & (up < 33.5)
    round_ = 4.6 * np.sqrt(np.clip(1 - ((x - cx) / (half + 0.6)) ** 2, 0, 1))
    fan = np.sin((x - cx + 0.10 * (up - 18)) * 1.75 + 0.3)
    round_ = round_ + 0.55 * fan * (up < 20) + 1.0 * dome(shape, cx - 2.6, neck + 7, 2.8, 2.8) \
        + 1.0 * dome(shape, cx + 2.6, neck + 7, 2.8, 2.8)
    pic.paint(dress, tones(light(round_) - 0.06, _PARIAN, grain, 0.04, steps=12))
    feet = (np.abs(np.abs(x - cx + 0.4) - 2.3) < 1.7) & (up > -1.6) & (up <= 0.4)
    pic.paint(feet, tones(0.62 - 0.03 * (x - cx), _PARIAN))
    worn = fractal(shape, 4, "worn", *seed) > 0.44
    mantle = dress & (up > 14) & (up < 31) & (x - cx > -6 + (31 - up) * 0.52) \
        if variant % 2 == 0 else dress & (up > 19) & (up < 34)
    pic.paint(mantle & worn, tones(light(round_) - 0.14, first, grain, 0.05), 0.72)
    hem = dress & (up < 3.4) & (up > 0.8) & worn
    pic.paint(hem, tones(light(round_) - 0.10, second, grain, 0.05), 0.85)
    pic.paint(dress & (np.abs(up - 4.6) < 0.5) & worn, first.mid, 0.7)
    seam = dress & (np.abs(x - cx) < 0.9) & (up < 19) & (up > 5) & worn
    pic.paint(seam & (np.floor(y) % 3 > 0),
              second.mid, 0.8)
    pic.paint(dress & (np.abs(up - 20.2) < 0.9), tones(0.6 - 0.04 * (x - cx), second), 0.85)

    # One arm straight down, drawing the dress aside; the other holds out a pomegranate
    for points, bright in (([(cx + 6.4, neck + 4, 1.9), (cx + 7.4, neck + 12, 1.6),
                             (cx + 6.2, neck + 19, 1.5)], -0.10),
                           ([(cx - 6.4, neck + 4, 1.9), (cx - 7.2, neck + 10, 1.7),
                             (cx - 3.6, neck + 13, 1.5)], 0.03)):
        arm = limb(shape, points)
        pic.shade((np.roll(arm, (1, 1), (0, 1)) > 0.3) & dress, 0.30)
        pic.mould(arm, _PARIAN, bright, grain, 0.04)
    fruit = dome(shape, cx - 2.4, neck + 12.4, 2.4, 2.4, 2.2)
    pic.mould(fruit, RED, 0.02, above=0.2)
    greenery.dot(pic, int(cx - 2.4), int(neck + 9.6), RED.dark)

    # Hair in long locks over the shoulders, a painted crown
    head = neck - 11
    pic.mould(limb(shape, [(cx, head + 4, 6.6), (cx, head + 8, 6.4)]), FADED_HAIR, -0.06, grain)
    pic.mould(limb(shape, [(cx, head + 9, 2.8), (cx, neck + 2, 2.6)]), _PARIAN, -0.10, grain)
    for dx in (-5.4, -3.6, 3.8, 5.6):
        lock = limb(shape, [(cx + dx * 0.95, head + 7, 1.3), (cx + dx * 0.9, neck + 8, 1.0)])
        waves = 0.18 * (np.floor(y) % 3 == 0)
        pic.mould(lock, FADED_HAIR, -0.02 - waves, above=0.3)
    skin = [greenery.ramp_color(_PARIAN, tone / 8 - 0.06) for tone in range(9)]
    for row, marks in enumerate(_MAIDEN):
        for column_, mark in enumerate(marks):
            if mark == ".":
                continue
            color = skin[int(mark)] if mark.isdigit() else \
                {"k": (92, 70, 64), "e": (158, 130, 112), "b": (172, 146, 120),
                 "r": (186, 124, 102), "p": (220, 184, 156)}[mark]
            greenery.dot(pic, int(cx) - 6 + column_, int(head) + 1 + row, color)
    fringe = limb(shape, [(cx - 5, head + 2.4, 1.2), (cx, head + 0.8, 1.5),
                          (cx + 5, head + 2.4, 1.2)])
    pic.mould(fringe, FADED_HAIR, 0.02 - 0.14 * (np.floor(x) % 2 == 0), above=0.3)
    crown = (np.abs(x - cx) < 5.6) & (y > head - 2.6 + 0.05 * (x - cx) ** 2) \
        & (y < head + 0.6 + 0.05 * (x - cx) ** 2)
    pic.paint(crown, tones(0.66 - 0.04 * (x - cx), OCHRE))
    band = np.abs(y - head + 0.8 - 0.05 * (x - cx) ** 2) < 0.8
    pic.paint(crown & band & (np.floor(x) % 3 == 0), second.dark)
    # Broken once and mended, stained by a hundred winters
    crack = [(cx - 7, neck + 24), (cx - 2, neck + 22.4), (cx + 2, neck + 24),
             (cx + 7, neck + 22.6)]
    pic.shade((distance(shape, crack) < 0.6) & dress, 0.38)
    weathered(pic, pic.mask & (y > neck), *seed, amount=0.9)
    pic.outline(0.5, 0.2)
    return pic.surface()


def votive_footprint(w: int, h: int) -> Rects:
    """The base of anything that stands on one stone."""
    return [(w * T // 2 - 13, h * T - 14, 26, 11)]

