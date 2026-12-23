"""Small holy places by the road and in the yard: the herm at the crossing, the house shrine.

Everything here is on the single pixel grid (see ``paint``).
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, pottery, roofing
from systems.sprites.masonry import FIELDSTONES, fit, joints, lay_courses, stonework
from systems.sprites.paint import (
    Picture, box, distance, dome, fractal, grid, light, mix, noise, polygon, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

# Island marble after a hundred winters: grey gold in the sun, grey violet in the folds
OLD_MARBLE = Ramp((82, 72, 74), (126, 114, 104), (170, 156, 134), (200, 187, 160), (226, 215, 190))
POPPY = Ramp((90, 34, 40), (134, 52, 48), (174, 78, 62), (202, 114, 88), (226, 160, 128))
DAISY = Ramp((150, 130, 110), (196, 178, 150), (226, 214, 188), (242, 234, 214), (252, 248, 236))
WOAD = Ramp((42, 46, 64), (60, 70, 90), (86, 100, 120), (120, 136, 148), (160, 172, 176))

LIMEWASH = Ramp((126, 106, 102), (168, 150, 134), (204, 189, 162), (226, 213, 186), (242, 232, 210))
ASH = Ramp((70, 62, 64), (104, 96, 94), (142, 134, 128), (180, 172, 162), (212, 206, 196))
BARLEY = Ramp((110, 82, 48), (150, 118, 66), (190, 158, 92), (216, 190, 124), (238, 220, 164))

# One stone: only a brown shimmer of paint is left in his hair and beard
PAINTED_HAIR = Ramp((78, 64, 60), (120, 101, 87), (161, 140, 116), (191, 171, 141), (215, 199, 170))

# The bearded head of Hermes, in the old style: two rows of snail curls, almond eyes, a wedge
# of beard. One tone per pixel, dark to light: digits are skin, letters (a to i) are hair.
_HERMES = (
    ".....hhggf......",
    "...hihhhggfed...",
    "..hgihhghgfedc..",
    ".hgfhigfhgfdecb.",
    ".gfhgfhgfhfedcb.",
    "hchchdidhdgcfbcb",
    "gbgbhbhbgbfbebca",
    "gd566666655543ba",
    "fd554456544443ba",
    "fc532246532233ba",
    "ed654456544443ba",
    "dd666656555543ba",
    "cc56654444543cba",
    ".chgfeddeefgdcb.",
    ".dghihgeghhgdcb.",
    ".dgfhc322cgfcdb.",
    ".cfghgffghgedba.",
    "..fghgfhgfedcb..",
    "..egfhgfhefdb...",
    "...fghgefedc....",
    "....efgfedb.....",
    ".....eefdc......",
    "......dcb.......",
)


def _carving(pic: Picture, rows: tuple[str, ...], left: int, top: int, skin: Ramp,
             hair: Ramp) -> None:
    """Stamp a relief drawn in tones, digits in one material and letters in the other."""
    for row, marks in enumerate(rows):
        for column, mark in enumerate(marks):
            if mark.isdigit():
                greenery.dot(pic, left + column, top + row,
                             greenery.ramp_color(skin, int(mark) / 8))
            elif mark != ".":
                greenery.dot(pic, left + column, top + row,
                             greenery.ramp_color(hair, (ord(mark) - ord("a")) / 8))


@cached
def herm(w: int = 1, h: int = 2, variant: int = 0) -> object:
    """A marble pillar with the head of Hermes, guardian of roads, wreathed by the neighbours."""
    pic = Picture(w * T, h * T)
    seed = ("herm", variant)
    shape = pic.shape
    dice = rng(*seed)
    y, x = grid(shape)
    foot = shape[0] - 3
    grain = speckle(shape, "marble", *seed, stretch=(2, 1))
    vein = fractal(shape, (13, 6), "vein", *seed)

    # Two steps of limestone, sunk in a little on one side
    for half, top, tall in ((13, foot - 7, 8), (10, foot - 12, 8)):
        tilt = 0.05 * (x - 16)
        upper = (np.abs(x - 16) < half) & (y > top + tilt) & (y < top + 4 + tilt)
        face = (np.abs(x - 16) < half) & (y >= top + 4 + tilt) & (y < top + tall + tilt)
        pic.paint(upper, tones(0.72 + 0.4 * (vein - 0.5), FIELDSTONES[2], grain, 0.05))
        pic.paint(face, tones(0.40 + 0.4 * (vein - 0.5) - 0.02 * (x - 16), FIELDSTONES[2], grain,
                              0.05))
        pic.shade((np.abs(x - 16) < half) & (np.abs(y - top - 4 - tilt) < 0.6), 0.16)
    pic.shade(box(shape, 11, foot - 12, 13, 3), 0.34)

    # The shaft tapers downwards; short stumps for hanging wreaths at the shoulders
    shaft_top = 20
    half = 7.4 - 1.0 * np.clip((y - shaft_top) / 32, 0, 1)
    shaft = (np.abs(x - 15.6) < half) & (y > shaft_top) & (y < foot - 9)
    value = 0.62 + 0.45 * (vein - 0.5) - 0.030 * (x - 16) + 0.16 * (x - 15.6 + half < 1.3) \
        - 0.26 * (15.6 + half - x < 1.8) - 0.10 * np.clip((y - 44) / 14, 0, 1)
    for side in (-1, 1):
        stump = box(shape, 15.6 + side * 8.2 - 2.4, shaft_top + 3, 4.8, 5)
        pic.paint(stump, tones(0.62 - 0.12 * side - 0.05 * (y - shaft_top - 5), OLD_MARBLE, grain,
                               0.04))
    pic.paint(shaft, tones(value, OLD_MARBLE, grain, 0.04))
    stain = np.clip((noise(shape, (22, 3), "stain", *seed) - 0.62) * 4, 0, 0.4)
    pic.color = np.where(shaft[..., None], mix(pic.color, (128, 120, 88), stain), pic.color)
    crack = [(20, 34), (18, 38), (19.5, 42), (17, 47)]
    pic.shade((distance(shape, crack) < 0.6) & shaft, 0.35)
    for line in (39, 42, 45):                       # a worn dedication, no longer readable
        letters = shaft & (y > line) & (y < line + 1) & (np.abs(x - 14.6) < 4) \
            & (speckle(shape, "letters", line) > -0.1)
        pic.shade(letters, 0.26)

    pic.paint(shaft & (y < shaft_top + 3), tones(0.86 - 0.02 * x, OLD_MARBLE, grain, 0.04))
    pic.shade(box(shape, 11, shaft_top, 12, 5) & shaft, 0.42)
    _carving(pic, _HERMES, 8, 0, OLD_MARBLE, PAINTED_HAIR)
    head = box(shape, 8, 0, 16, 24) & pic.mask & ~shaft     # mottled like the shaft
    pic.color = np.where(head[..., None], pic.color * (0.92 + 0.4 * (vein - 0.5))[..., None],
                         pic.color)
    lichen = (fractal(shape, 5, "lichen", *seed) > 0.72) & pic.mask & (y > 22)
    pic.color = np.where(lichen[..., None], mix(pic.color, (170, 164, 104), 0.5), pic.color)

    # A fresh garland of myrtle over the stumps, with poppies and daisies in it
    spots = []
    for step in range(30):
        along = step / 29
        gx = 7 + 17.5 * along
        gy = 26.5 + 9 * np.sin(np.pi * along) + (dice.random() - 0.5) * 2.4
        spots.append((gx + (dice.random() - 0.5) * 2, gy,
                      0.62 - 0.26 * along + 0.16 * (dice.random() - 0.5)))
    for side in (7, 24.5):                          # loose ends
        spots += [(side + (dice.random() - 0.5) * 2, 27 + 2.2 * i, 0.5 - 0.04 * i)
                  for i in range(5)]
    greenery.leaves(pic, spots, (greenery.SMALL_LEAF, greenery.ROUND_LEAF, greenery.TINY_LEAF),
                    greenery.VINE, *seed)
    for along, colors in ((0.12, DAISY), (0.30, POPPY), (0.47, DAISY), (0.62, POPPY),
                          (0.84, DAISY)):
        gx, gy = 7 + 17.5 * along, 26.5 + 9 * np.sin(np.pi * along)
        greenery.leaves(pic, [(gx, gy, 0.6)], (greenery.ROUND_LEAF,), colors, along, *seed,
                        shade=0.3)
        greenery.dot(pic, round(gx), round(gy),
                     (214, 168, 78) if colors is DAISY else (54, 26, 34))
    # What a traveller left: a little cup, two figs
    pottery.vessel(pic, 24.5, foot - 3.5, ((0, 1.4), (1, 1.4), (3.5, 2.8), (5, 3.0)),
                   pottery.TERRACOTTA, *seed)
    for fx in (6.5, 9.5):
        fig = dome(shape, fx, foot - 4.6, 1.9, 2.1, 2)
        pic.paint(fig > 0, tones(light(fig) - 0.1, greenery.GRAPE))
    pic.outline(0.5, 0.16)
    return pic.surface()


@cached
def votive_shrine(w: int = 1, h: int = 2, variant: int = 0) -> object:
    """A house for a god, no bigger than a beehive, on a fieldstone pillar."""
    pic = Picture(w * T, h * T)
    seed = ("shrine", variant)
    shape = pic.shape
    dice = rng(*seed)
    y, x = grid(shape)
    foot = shape[0] - 3
    grain = speckle(shape, "shrine", *seed)

    blocks = lay_courses(7, 25, foot - 24, foot + 1, (7.5, 11), *seed)
    pillar = fit(shape, blocks, *seed)
    color, body = stonework(pillar, *seed)
    inside = (x > 7) & (x < 25) & (y > foot - 24)
    hull = inside & (pillar.depth > -0.8)
    pic.paint(hull, joints(shape, *seed))
    pic.paint(hull & body, color)
    pic.shade(hull, 0.02 * np.clip(x - 16, 0, 9))
    pic.shade(hull & (y < foot - 18), 0.4)

    # The ledge with the offerings, the cella, its gable
    ledge = foot - 26
    pic.paint(box(shape, 3, ledge, 26, 4), tones(0.74 + 0.3 * (fractal(shape, 6, "ledge") - 0.5),
                                                 OLD_MARBLE, grain, 0.05))
    pic.paint(box(shape, 3, ledge + 4, 26, 2), tones(0.36, OLD_MARBLE, grain, 0.05))
    cella = box(shape, 6, ledge - 19, 20, 20)
    plaster = light(1.4 * fractal(shape, 5, "plaster", *seed)) - 0.02
    pic.paint(cella, tones(plaster, DAISY, grain, 0.04))
    niche = ((np.abs(x - 16) < 6.5) & (y > ledge - 11) & (y < ledge + 1)) \
        | (((x - 16) / 6.5) ** 2 + ((y - ledge + 11) / 5) ** 2 < 1)
    pic.paint(niche, tones(0.12 + 0.05 * np.clip(y - ledge + 14, 0, 16) - 0.02 * (x - 16), WOAD,
                           grain, 0.05))
    pic.shade(niche & ((x < 11.2) | (y < ledge - 13)), 0.45)
    _goddess(pic, 16, ledge + 0.5)
    for px in (7.5, 24.5):                          # painted pilasters
        pic.paint(box(shape, px - 1.5, ledge - 19, 3, 20),
                  tones(0.62 - 0.12 * (x > px), OLD_MARBLE, grain, 0.04))
        pic.paint(box(shape, px - 1.5, ledge - 17, 3, 2), POPPY.dark)
    gable = polygon(shape, [(3, ledge - 18), (16, ledge - 28), (29, ledge - 18)])
    pic.paint(gable, tones(0.58, WOAD, grain, 0.05, shape=shape))
    rosette = dome(shape, 16, ledge - 21, 2.8, 2.8, 2)
    pic.paint(rosette > 0, tones(light(rosette), DAISY))
    greenery.dot(pic, 16, int(ledge - 22), (214, 168, 78))
    roof = np.abs(y - (ledge - 29.5 + 0.77 * np.abs(x - 16))) < 2.3
    roof &= (np.abs(x - 16) < 15)
    lit = np.where(x < 16, 0.70, 0.40)
    pic.paint(roof, tones(lit - 0.10 * (y > ledge - 29 + 0.77 * np.abs(x - 16))
                          - 0.18 * ((x % 5) < 1), roofing.TILE_RED, grain, 0.07))
    pic.paint(box(shape, 3, ledge - 19, 26, 2), tones(0.70, OLD_MARBLE, grain, 0.05, shape=shape))
    pic.shade(box(shape, 6, ledge - 17, 20, 2) & cella, 0.4)
    for dx, high in ((-3, 2), (-2, 4), (-1, 5), (0, 6), (1, 5), (2, 4), (3, 2)):     # a palmette
        for step in range(high):
            greenery.dot(pic, 16 + dx, int(ledge - 31 - step),
                         greenery.ramp_color(pottery.BUFF, 0.75 - 0.08 * dx - 0.3 * (step == 0)))
    # Wool ribbons for a wish, an oil lamp, a bunch of grapes
    for rx, long, colors in ((5, 14, POPPY), (27, 11, WOAD), (28, 16, DAISY)):
        sway = [(rx, ledge - 16), (rx + 1.2, ledge - 16 + long * 0.5),
                (rx - 0.6, ledge - 16 + long)]
        pic.paint(distance(shape, sway) < 0.95, tones(0.62 - 0.02 * (y - ledge + 16), colors))
    greenery.grapes(pic, 9, int(ledge - 1), *seed)
    lamp = dome(shape, 24, ledge + 0.6, 3.4, 2, 2)
    pic.paint(lamp > 0, tones(light(lamp) - 0.05, pottery.TERRACOTTA))
    for dy, color in ((0, (255, 226, 150)), (1, (255, 190, 96)), (2, (224, 120, 58))):
        greenery.dot(pic, 21, int(ledge - 4 + dy), color)
    for _ in range(3):
        greenery.grass_tuft(pic, 8 + 16 * dice.random(), foot - 6 - 14 * dice.random(), 3, *seed,
                            blades=3)
    pic.outline(0.5, 0.18)
    return pic.surface()


def _goddess(pic: Picture, cx: float, base: float) -> None:
    """A clay figurine of a standing goddess with raised arms, her dress once painted."""
    shape = pic.shape
    y, x = grid(shape)
    clay = pottery.BUFF
    skirt = (np.abs(x - cx) < 2.2 + 0.18 * np.clip(y - base + 8, 0, 8)) & (y > base - 8) \
        & (y < base)
    pic.paint(skirt, tones(0.62 - 0.12 * (x - cx), clay))
    pic.paint(skirt & (np.abs(y - base + 2.5) < 0.6), POPPY.mid)
    for side in (-1, 1):
        arm = distance(shape, [(cx, base - 7.5), (cx + side * 3.2, base - 8.5),
                               (cx + side * 3.8, base - 11.5)])
        pic.paint(arm < 0.8, tones(0.60 - 0.14 * side, clay, shape=shape))
    head = dome(shape, cx, base - 11, 1.9, 2.2, 2)
    pic.paint(head > 0, tones(light(head), clay))
    pic.paint(box(shape, cx - 2, base - 14, 4, 1.4), POPPY.mid)


def shrine_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    """The base of the pillar."""
    return [(w * T // 2 - 12, h * T - 14, 24, 11)]


EMBERS = ((255, 214, 128), (244, 150, 70), (196, 84, 48))
ALTAR_SMOKE = (16, 8)               # where the smoke of the altar rises, in the sprite


@cached
def household_altar(w: int = 1, h: int = 1, variant: int = 0) -> object:
    """The small limewashed block in the yard where the family gives the gods their share."""
    pic = Picture(w * T, h * T)
    seed = ("altar", variant)
    shape = pic.shape
    dice = rng(*seed)
    y, x = grid(shape)
    foot, cx = shape[0] - 3, 16
    grain = speckle(shape, "altar", *seed, stretch=(1, 2))
    rough = fractal(shape, 5, "altar", *seed)
    lime = light(1.8 * rough) - 0.03

    # A plinth of fieldstone, the block, a slab with raised ends
    blocks = lay_courses(cx - 12, cx + 12, foot - 5, foot + 1.5, (6, 10), *seed)
    plinth = fit(shape, blocks, *seed)
    color, body = stonework(plinth, *seed)
    inside = (np.abs(x - cx) < 11.5) & (y > foot - 6)
    pic.paint(inside, joints(shape, *seed))
    pic.paint(inside & body, color)
    block = (np.abs(x - cx) < 9 + 0.4 * np.sin(y)) & (y > foot - 18) & (y < foot - 4)
    pic.paint(block, tones(lime - 0.14 - 0.012 * (x - cx) - 0.10 * (y > foot - 7), LIMEWASH, grain,
                           0.04))
    band = block & (np.abs(y - foot + 9.5) < 1.7) & (rough > 0.28)
    pic.paint(band, tones(0.46 + 0.5 * (rough - 0.5), POPPY, grain, 0.06), 0.9)
    bare = block & (fractal(shape, 7, "bare", *seed) > 0.70) & ~band
    pic.paint(bare, tones(0.44 + 0.5 * (rough - 0.5), FIELDSTONES[1], grain, 0.06))
    pic.shade(box(shape, cx - 10, foot - 18, 20, 3) & block, 0.36)
    top = (np.abs(x - cx) < 11.4) & (y > foot - 27) & (y < foot - 19)
    edge = (np.abs(x - cx) < 11.4) & (y >= foot - 19) & (y < foot - 16)
    pic.paint(top, tones(lime + 0.05, LIMEWASH, grain, 0.04))
    pic.paint(edge, tones(lime - 0.24, LIMEWASH, grain, 0.05))
    for side in (-1, 1):                            # the raised ends keep the fire together
        horn = box(shape, cx + side * 9.7 - 1.9, foot - 28.5, 3.8, 9.5)
        pic.paint(horn, tones(lime + 0.08 - 0.12 * (side > 0), LIMEWASH, grain, 0.04))
        pic.shade(box(shape, cx + side * 9.7 - 1.9, foot - 20, 3.8, 1.2), 0.2)

    ash = (((x - cx) / 7) ** 2 + ((y - foot + 23.2) / 3.2) ** 2) + 0.7 * (rough - 0.5) < 1
    pic.paint(ash, tones(0.42 + 0.7 * (rough - 0.5), ASH, speckle(shape, "ash", *seed), 0.14))
    for _ in range(5):                              # charred sticks, embers in between
        px, py = cx - 4 + 8 * dice.random(), foot - 24.5 + 2.6 * dice.random()
        lean = 3.2 * (dice.random() - 0.5)
        pic.paint(distance(shape, [(px - 2.4, py + lean * 0.4), (px + 2.4, py - lean * 0.4)]) < 0.7,
                  (54, 40, 40))
    glowing = ((-2, -23), (1, -24), (2, -22), (-1, -22), (4, -23), (0, -23))
    for index, (dx, dy) in enumerate(glowing):
        greenery.dot(pic, cx + dx, foot + dy, EMBERS[index % 3])
    halo = dome(shape, cx, foot - 23, 7.5, 4.2)
    pic.color = np.where((halo > 0)[..., None], pic.color + halo[..., None] * np.array((34, 14, 2)),
                         pic.color)

    # Barley and a cup of wine for the first libation
    for stalk in range(5):
        bx = cx + 5 + stalk * 0.9
        for step in range(5):
            greenery.dot(pic, round(bx + step * 0.7), foot - 17 - step + stalk // 2,
                         greenery.ramp_color(BARLEY, 0.35 + 0.12 * step + 0.05 * stalk))
    pottery.vessel(pic, cx - 9, foot - 16.4, ((0, 1.3), (1, 1.2), (2.6, 2.6), (4.4, 3.0)),
                   pottery.TERRACOTTA, *seed, fill=(88, 34, 48))
    pic.outline(0.5, 0.18)
    return pic.surface()


def household_altar_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    """The plinth."""
    return [(4, h * T - 14, 24, 11)]
