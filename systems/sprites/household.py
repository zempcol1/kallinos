"""What people hang on their houses and lean against them: garlic, herbs, a broom, a lamp.

Everything here is on the single pixel grid (see ``paint``) and painted straight onto the
:class:`~systems.sprites.paint.Picture` of the house.
"""

from __future__ import annotations

import numpy as np

from systems.sprites import greenery, joinery, pottery
from systems.sprites.masonry import FIELDSTONES
from systems.sprites.paint import (
    Picture, box, distance, dome, grid, light, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp

NICHE_SHADE = Ramp((34, 24, 34), (54, 40, 44), (82, 62, 56), (114, 88, 70), (150, 120, 92))
GARLIC = Ramp((120, 96, 94), (170, 146, 132), (212, 194, 172), (236, 222, 200), (250, 242, 224))
DRIED = Ramp((62, 60, 44), (90, 90, 56), (120, 118, 72), (150, 144, 94), (182, 172, 126))


def niche(pic: Picture, cx: int, y: int, *seed: object) -> None:
    """A little arch in the wall for Hermes of the door: a clay figure, a lamp, soot above."""
    shape = pic.shape
    py, px = grid(shape)
    soot = dome(shape, cx, y - 9, 5, 9)
    pic.shade((soot > 0) & (py < y - 6), 0.30 * soot, (60, 46, 48))
    arch = ((np.abs(px - cx) < 5) & (py > y - 6) & (py < y + 5)) \
        | (((px - cx) / 5) ** 2 + ((py - y + 6) / 4.6) ** 2 < 1)
    pic.paint(arch, tones(0.06 + 0.040 * np.clip(px - cx + 5, 0, 10), NICHE_SHADE))
    body = (np.abs(px - cx) < 1.6 + 0.10 * (py - y + 5)) & (py > y - 4) & (py < y + 5)
    pic.paint(body, tones(0.62 - 0.14 * (px - cx), pottery.BUFF))
    head = dome(shape, cx, y - 5.4, 1.9, 2.1, 2)
    pic.paint(head > 0, tones(light(head), pottery.BUFF))
    joinery.beam(pic, cx - 7, y + 5, 14, 3, "shelf", *seed, colors=joinery.OLD_TIMBER, bright=0.08)
    pic.shade(box(shape, cx - 6, y + 8, 14, 2), 0.34)


def garlic(pic: Picture, x: int, y: int, *seed: object) -> None:
    """A braid of garlic drying under the eave."""
    dice = rng("garlic", *seed)
    pic.shade(box(pic.shape, x, y + 3, 5, 19), 0.26)
    greenery.dot(pic, x, y - 1, (92, 72, 54))
    for step in range(6):
        for side in (-1, 1):
            cx, cy = x + side * 1.7 + 0.5, y + 2 + step * 3.0 + (side > 0) * 1.2
            bulb = dome(pic.shape, cx, cy, 2.1, 1.9, 2)
            tone = light(bulb) + 0.05 + 0.10 * (dice.random() - 0.5) - 0.05 * side
            pic.paint(bulb > 0, tones(tone, GARLIC))
        greenery.dot(pic, x, y + 3 + step * 3, (150, 128, 92))


def herbs(pic: Picture, x: int, y: int, *seed: object) -> None:
    """A bunch of oregano hung up head down."""
    dice = rng("herbs", *seed)
    pic.shade(box(pic.shape, x - 1, y + 4, 7, 12), 0.24)
    for blade in range(9):
        lean, length = (blade - 4) * 0.9, 9 + 4 * dice.random()
        for step in range(int(length)):
            along = step / length
            greenery.dot(pic, round(x + lean * along ** 1.3), y + step,
                         greenery.ramp_color(DRIED, 0.3 + 0.5 * along * dice.random() + 0.10
                                             - 0.05 * lean))
    for dx in (-1, 0, 1):
        greenery.dot(pic, x + dx, y + 2, (170, 142, 98))


def broom(pic: Picture, x: int, base: int, *seed: object) -> None:
    """A besom leaning beside the door."""
    shape = pic.shape
    shadow = distance(shape, [(x + 3, base - 30), (x + 5, base - 6)])
    pic.shade((shadow < 1.6) & pic.mask, 0.26)
    joinery.pole(pic, [(x - 1, base - 37, 1.0), (x + 2, base - 11, 1.1)], "stick", *seed,
                 colors=joinery.OLD_TIMBER)
    dice = rng("broom", *seed)
    for twig in range(11):
        lean, length = (twig - 5) * 0.55, 10 + 2.5 * dice.random()
        for step in range(int(length)):
            greenery.dot(pic, round(x + 2 + lean * step / length * 1.2), base - 11 + step,
                         greenery.ramp_color(joinery.REED, 0.62 - 0.05 * twig
                                             - 0.25 * (step in (2, 3)) + 0.2 * dice.random()))


def stone_seat(pic: Picture, x: int, base: int, length: int, *seed: object) -> None:
    """A plank on two stones before the house, 14 px high."""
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
