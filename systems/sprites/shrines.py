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
POPPY = Ramp((96, 30, 40), (146, 48, 46), (190, 74, 58), (216, 112, 84), (236, 160, 126))
DAISY = Ramp((150, 130, 110), (196, 178, 150), (226, 214, 188), (242, 234, 214), (252, 248, 236))
WOAD = Ramp((38, 44, 70), (54, 68, 98), (78, 98, 130), (114, 136, 160), (158, 176, 188))

# The bearded head of Hermes, in the old style: a row of snail curls, almond eyes, a wedge of
# beard. One digit per pixel, dark to light.
_HERMES = (
    "....777665....",
    "..7788877654..",
    ".778788777554.",
    ".787878767654.",
    "77575757565544",
    "76838383736344",
    "75888888776343",
    "75833887334343",
    "75862787623343",
    "75877887776343",
    "74788896765333",
    "73677886654333",
    "63755555565232",
    ".3656336564222",
    ".2676756554221",
    "..67575655421.",
    "..5675656431..",
    "...566554421..",
    "....5654432...",
    ".....55432....",
)


def _carving(pic: Picture, rows: tuple[str, ...], left: int, top: int, colors: Ramp) -> None:
    """Stamp a relief drawn in digits, one tone of the ramp per digit."""
    for row, marks in enumerate(rows):
        for column, mark in enumerate(marks):
            if mark != ".":
                greenery.dot(pic, left + column, top + row,
                             greenery.ramp_color(colors, int(mark) / 8.6))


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
    shaft_top = 19
    half = 6.6 - 0.9 * np.clip((y - shaft_top) / 32, 0, 1)
    shaft = (np.abs(x - 15.6) < half) & (y > shaft_top) & (y < foot - 9)
    value = 0.62 + 0.45 * (vein - 0.5) - 0.030 * (x - 16) + 0.16 * (x - 15.6 + half < 1.3) \
        - 0.26 * (15.6 + half - x < 1.8) - 0.10 * np.clip((y - 44) / 14, 0, 1)
    for side in (-1, 1):
        stump = box(shape, 15.6 + side * 7.4 - 2.4, shaft_top + 3, 4.8, 5)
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

    pic.shade(box(shape, 9, shaft_top, 14, 3), 0.4)
    _carving(pic, _HERMES, 9, 1, OLD_MARBLE)
    hair = np.zeros(shape, bool)
    hair[1:6, 9:23] = True
    beard = polygon(shape, [(10, 14), (22, 14), (19, 21), (14, 21)])
    pic.color = np.where(((hair | beard) & pic.mask)[..., None],        # a trace of old paint
                         mix(pic.color, (128, 74, 58), 0.18), pic.color)
    lichen = (fractal(shape, 5, "lichen", *seed) > 0.72) & pic.mask & (y > 22)
    pic.color = np.where(lichen[..., None], mix(pic.color, (170, 164, 104), 0.5), pic.color)

    # A fresh garland of myrtle over the stumps, with poppies and daisies in it
    spots = []
    for step in range(30):
        along = step / 29
        gx = 8 + 15.5 * along
        gy = 24.5 + 9.5 * np.sin(np.pi * along) + (dice.random() - 0.5) * 2.4
        spots.append((gx + (dice.random() - 0.5) * 2, gy,
                      0.62 - 0.26 * along + 0.16 * (dice.random() - 0.5)))
    for side in (8, 23.5):                          # loose ends
        spots += [(side + (dice.random() - 0.5) * 2, 25 + 2.2 * i, 0.5 - 0.04 * i)
                  for i in range(5)]
    greenery.leaves(pic, spots, (greenery.SMALL_LEAF, greenery.ROUND_LEAF, greenery.TINY_LEAF),
                    greenery.VINE, *seed)
    for along, colors in ((0.12, DAISY), (0.30, POPPY), (0.47, DAISY), (0.62, POPPY),
                          (0.84, DAISY)):
        gx, gy = 8 + 15.5 * along, 24.5 + 9.5 * np.sin(np.pi * along)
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
    roofing.antefix(pic, 16, int(ledge - 36), *seed)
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
