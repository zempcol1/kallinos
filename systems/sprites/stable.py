"""The stable: an open shed with hay, a manger and the tools of a small farm.

Everything here is on the single pixel grid (see ``paint``) and built from the same shell as
the farmhouse (see ``walls`` and ``roofing``).
"""

from __future__ import annotations

import numpy as np
import pygame

import settings as s
from systems.sprites import joinery, roofing, walls
from systems.sprites.marks import dot, ramp_color
from systems.sprites.masonry import FIELDSTONES
from systems.sprites.paint import (
    Array, Picture, distance, dome, fractal, grid, light, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

HAY = Ramp((96, 72, 44), (138, 108, 60), (178, 146, 84), (208, 178, 114), (232, 208, 152))
LEATHER = Ramp((52, 34, 32), (84, 54, 44), (120, 80, 58), (156, 112, 80), (190, 148, 110))

STABLE_OPEN = 52                    # how far up one looks in from the front


@cached
def stable(w: int = 5, h: int = 4, variant: int = 0) -> pygame.Surface:
    """An open shed for a donkey: hay in the manger, straw on the floor, the plough outside."""
    pic = Picture(w * T, h * T)
    seed = ("stable", variant)
    width, base = w * T, h * T - 7
    left, right = 8, width - 8
    foot = walls.bent(width, base - 49, 2.5, 2.2, "stable", *seed)
    top = walls.bent(width, base - 113, 3.0, 1.8, "stable top", *seed)

    ground = walls.open_front(pic, left, right, base, STABLE_OPEN, *seed)
    _straw(pic, ground, *seed)
    _manger(pic, right - 72, base - 15, 58, *seed)
    hay_heap(pic, left + 24, base - 6, 22, 31, *seed)
    y, x = grid(pic.shape)
    pic.shade((x > left) & (x < right) & (y > base - STABLE_OPEN) & (y < base - 18) & pic.mask,
              0.50 * np.clip(1 - (y - base + STABLE_OPEN) / 26, 0, 1))
    middle = left + 60
    for px, lean in ((left + 3, 0.5), (middle, -1.2), (right - 5, -0.6)):
        joinery.pole(pic, [(px, base + 3, 3.3), (px + lean, base - 26, 2.8),
                           (px + lean * 0.4, base - 53, 2.6)], "post", px, *seed)
    joinery.pole(pic, [(left - 2, base - 47, 2.2), (right + 1, base - 46, 2.2)], "plate", *seed)
    _harness(pic, middle - 1, base - 40, *seed)

    roofing.thatch_slope(pic, roofing.Slope(top, foot, left - 6, right + 6, 3), *seed)
    roofing.weigh_down(pic, left - 3, right + 3, base - 112, 60, *seed)
    hay_fork(pic, left + 13, base + 3, *seed)
    _plough(pic, right - 42, base + 3, *seed)
    pic.outline()
    return pic.surface()


def strokes(pic: Picture, count: int, where: Array, brightness: Array, *seed: object) -> None:
    """Stalks lying in all directions, each three to six pixels long."""
    dice = rng("strokes", *seed)
    rows, columns = np.nonzero(where)
    if not rows.size:
        return
    for pick in dice.integers(rows.size, size=count):
        px, py = float(columns[pick]), float(rows[pick])
        angle, tone = (dice.random() - 0.5) * 2.4, 0.26 * (dice.random() - 0.5)
        for step in range(int(3 + 4 * dice.random())):
            ix, iy = int(px + step * np.cos(angle)), int(py + step * np.sin(angle) * 0.8)
            if 0 <= iy < pic.shape[0] and 0 <= ix < pic.shape[1] and pic.alpha[iy, ix] > 0.5:
                dot(pic, ix, iy, ramp_color(HAY, brightness[iy, ix] + tone))


def _straw(pic: Picture, ground: Array, *seed: object) -> None:
    """Bedding, trodden thin at the front."""
    y, x = grid(pic.shape)
    thick = fractal(pic.shape, (5, 14), "straw", *seed)
    lit = 0.30 + 0.018 * (y - y[ground].min())
    pic.paint(ground & (thick > 0.42), tones(lit, HAY, speckle(pic.shape, "straw", *seed,
                                                              stretch=(1, 4)), 0.14))
    strokes(pic, 150, ground, lit + 0.06, "floor", *seed)


def hay_heap(pic: Picture, cx: float, base: float, wide: float, high: float,
             *seed: object) -> None:
    """A heap of hay, thrown down here with the fork."""
    shape = pic.shape
    y, x = grid(shape)
    lumps = noise(shape, 6, "heap", *seed)
    body = dome(shape, cx, base, wide, high, 13)
    hem = base - 2 + 5 * noise(shape, (99, 7), "hem", *seed)
    where = (body > 3.4 - 3 * lumps) & (y < hem) & (body > 0)
    pic.shade((dome(shape, cx + 4, base, wide + 5, 7) > 0) & pic.mask, 0.42)
    value = light(body * 1.1 + 3.6 * lumps) - 0.10
    pic.paint(where, tones(value, HAY, speckle(shape, "heap", *seed, stretch=(2, 3)), 0.14))
    strokes(pic, 260, where, value, "heap", *seed)


def _manger(pic: Picture, x: int, base: int, w: int, *seed: object) -> None:
    """A trough hollowed from a log on two stones, heaped with hay."""
    shape = pic.shape
    y, px = grid(shape)
    top = base - 17
    pic.shade((px > x + 2) & (px < x + w + 5) & (y > base - 5) & (y < base + 3) & pic.mask, 0.45)
    for lx in (x + 9, x + w - 10):
        rock = np.minimum(dome(shape, lx, base - 2, 6, 5, 4), 3)
        pic.paint(rock > 0.6, tones(light(rock) - 0.20, FIELDSTONES[2], speckle(shape, "leg", lx),
                                    0.06))
    joinery.beam(pic, x, top + 1, w, 13, "trough", *seed, colors=joinery.OLD_TIMBER, bright=-0.04)
    heap = top + 2 - (7 + 5 * noise(shape, (99, 8), "feed", *seed)) \
        * np.sqrt(np.clip(1 - ((px - x - w / 2) / (w / 2 - 2)) ** 2, 0, 1))
    hay = (y > heap) & (y < top + 3) & (px > x + 3) & (px < x + w - 3)
    value = 0.66 - 0.035 * (y - heap) - 0.10 * (px - x) / w
    pic.paint(hay, tones(value, HAY, speckle(shape, "feed", *seed, stretch=(2, 2)), 0.16))
    strokes(pic, 60, hay, value, "feed", *seed)
    for index in range(9):                      # some hangs over the rim
        hx = x + 6 + index * (w - 12) / 8
        for step in range(int(2 + 4 * rng("over", index, *seed).random())):
            dot(pic, int(hx), top + 2 + step, ramp_color(HAY, 0.62 - 0.06 * step))


def _harness(pic: Picture, x: int, y: int, *seed: object) -> None:
    """A halter and reins on a peg."""
    shape = pic.shape
    loops = [(x - 2, y), (x - 5, y + 9), (x - 3, y + 17), (x + 1, y + 18), (x + 3, y + 9),
             (x + 1, y)]
    near = distance(shape, loops)
    pic.shade((distance(shape, [(px + 2, py + 2) for px, py in loops]) < 1) & pic.mask, 0.3)
    strap = 1.5 * np.sqrt(np.clip(1 - near ** 2, 0, 1))
    pic.paint(near < 0.95, tones(light(strap) + 0.04, LEATHER))
    joinery.beam(pic, x - 2, y - 2, 5, 3, "peg", *seed)
    for dx, dy in ((-5, 9), (1, 18), (3, 9)):
        dot(pic, x + dx, y + dy, (206, 170, 104))
        dot(pic, x + dx, y + dy + 1, (140, 104, 62))


def hay_fork(pic: Picture, x: int, base: int, *seed: object) -> None:
    """A fork grown from one forked branch, leaning at the post."""
    head = base - 55
    pic.shade((distance(pic.shape, [(x + 3, base - 6), (x - 3, head + 8)]) < 1.2) & pic.mask, 0.3)
    joinery.pole(pic, [(x, base, 1.5), (x - 3, base - 26, 1.3), (x - 5, head + 13, 1.3)], "fork",
                 *seed, colors=joinery.REED)
    for tip, bend in ((-7, -5), (0, 0), (6, 5)):
        joinery.pole(pic, [(x - 5, head + 13, 1.2), (x - 5 + bend, head + 8, 1.1),
                           (x - 6 + tip, head - 1, 0.8)], "tine", tip, *seed, colors=joinery.REED)


def _plough(pic: Picture, x: int, base: int, *seed: object) -> None:
    """The ard: a hooked beam, a sole with an iron point, one handle to steer."""
    wood = joinery.OLD_TIMBER
    pic.shade((dome(pic.shape, x + 14, base - 3, 22, 4) > 0) & pic.mask, 0.36)
    joinery.pole(pic, [(x + 6, base - 4, 1.9), (x - 1, base - 20, 1.6), (x - 6, base - 31, 1.4)],
                 "stilt", *seed, colors=wood)
    joinery.pole(pic, [(x - 9, base - 30, 1.4), (x - 3, base - 32, 1.4)], "grip", *seed,
                 colors=wood)
    joinery.pole(pic, [(x + 10, base - 4, 2.2), (x + 17, base - 17, 2.3), (x + 29, base - 24, 2.0),
                       (x + 45, base - 27, 1.6)], "beam", *seed)
    joinery.pole(pic, [(x + 1, base - 3, 2.2), (x + 18, base - 2, 2.6)], "sole", *seed, colors=wood)
    iron = Ramp((44, 40, 48), (70, 66, 74), (104, 100, 104), (146, 142, 140), (192, 188, 180))
    joinery.pole(pic, [(x + 17, base - 2, 2.4), (x + 26, base - 0.5, 0.8)], "share", *seed,
                 colors=iron)


def stable_footprint(w: int, h: int) -> Rects:
    """The whole shed: what stands inside is looked at from outside."""
    base = h * T - 7
    return [(8, base - 58, w * T - 16, 60)]
