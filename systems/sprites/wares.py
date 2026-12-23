"""What people grow, bake, catch and sell: fruit in baskets, loaves, fish, sponges.

Everything here is on the single pixel grid (see ``paint``). The parts are painted straight
onto the :class:`~systems.sprites.paint.Picture` of the table, cart or yard they lie on;
``base`` is always the y where a thing touches what it stands on.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from systems.sprites import greenery
from systems.sprites.foliage import Leaves
from systems.sprites.joinery import REED, WICKER
from systems.sprites.paint import (
    Array, Picture, distance, dome, fractal, grid, light, limb, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp

FIG = Ramp((44, 28, 50), (72, 44, 74), (104, 66, 96), (142, 100, 124), (188, 152, 164))
GREEN_FIG = Ramp((70, 76, 42), (102, 110, 56), (138, 146, 76), (174, 178, 106), (206, 206, 146))
OLIVE = Ramp((58, 62, 36), (86, 92, 48), (118, 122, 62), (152, 154, 86), (194, 192, 128))
BLACK_OLIVE = Ramp((36, 26, 40), (56, 40, 56), (80, 58, 74), (112, 86, 98), (158, 134, 140))
ONION = Ramp((112, 66, 44), (156, 100, 58), (196, 142, 80), (222, 178, 112), (240, 212, 160))
GARLIC = Ramp((132, 112, 106), (176, 156, 140), (212, 196, 176), (232, 220, 200), (246, 238, 224))
CRUST = Ramp((92, 56, 40), (136, 88, 54), (178, 126, 78), (208, 162, 108), (230, 196, 146))
CHEESE = Ramp((150, 124, 96), (194, 170, 132), (226, 206, 168), (240, 226, 194), (250, 242, 220))
SPONGE = Ramp((98, 66, 46), (142, 100, 62), (184, 140, 88), (212, 174, 118), (234, 206, 154))
FERN = Ramp((34, 50, 40), (52, 76, 48), (80, 106, 58), (116, 138, 76), (160, 172, 108))
OREGANO = Ramp((56, 62, 46), (82, 90, 62), (112, 118, 80), (146, 148, 106), (186, 184, 144))
SILVER_FISH = Ramp((60, 64, 76), (94, 102, 108), (144, 150, 148), (194, 196, 184), (232, 230, 214))
RED_MULLET = Ramp((108, 50, 50), (150, 80, 68), (188, 118, 96), (214, 160, 132), (236, 206, 180))
DRY_FISH = Ramp((64, 56, 58), (98, 86, 80), (142, 126, 110), (184, 166, 142), (220, 206, 180))
OCTOPUS = Ramp(
(74, 42, 50), (114, 66, 68), (154, 98, 92), (188, 136, 122), (218, 180, 162))
CLOTH = Ramp((132, 116, 112), (174, 158, 142), (208, 194, 170), (228, 216, 192), (242, 234, 214))

Color = Sequence[float]


def ellipse(pic: Picture, cx: float, cy: float, rx: float, ry: float) -> Array:
    """The pixels of a flat ellipse."""
    y, x = grid(pic.shape)
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1


# ── Fruit ────────────────────────────────────────────────────────────────────

def fruit(pic: Picture, x: float, y: float, r: float, colors: Ramp, bright: float = 0.0,
          squash: float = 1.0) -> None:
    """One round fruit: lit at the top left, with a thin shade on what lies under it."""
    left, top = max(0, int(x - r - 1)), max(0, int(y - r - 1))
    right, bottom = min(pic.shape[1], int(x + r + 3)), min(pic.shape[0], int(y + r + 3))
    if left >= right or top >= bottom:
        return
    here = np.s_[top:bottom, left:right]
    py, px = np.mgrid[top:bottom, left:right] + 0.5
    dx, dy = (px - x) / r, (py - y) / (r * squash)
    below = ((dx - 0.8 / r) ** 2 + (dy - 0.9 / r) ** 2 < 1.1) & (pic.alpha[here] > 0)
    pic.color[here][below] = pic.color[here][below] * 0.55 + np.array((30, 20, 32)) * 0.45
    ball = dx * dx + dy * dy < 1
    value = 0.50 + bright - 0.30 * dx - 0.34 * dy
    pic.color[here][ball] = tones(value, colors)[ball]
    pic.alpha[here][ball] = 1.0


def heap(pic: Picture, cx: float, cy: float, rx: float, ry: float, high: float, r: float,
         colors: Sequence[Ramp], *seed: object, squash: float = 1.0) -> None:
    """Round fruit piled over an ellipse, ``high`` px in the middle; back to front."""
    dice = rng("heap", cx, cy, *seed)
    pic.paint(ellipse(pic, cx, cy - high * 0.3, rx * 0.86, ry + high * 0.4), colors[0].deep)
    spots = []
    rows = max(3, int(2 * ry / (r * 0.62)))
    for row in range(rows + 1):
        v = -1 + 2 * row / rows
        half = math.sqrt(max(0.0, 1 - v * v))
        count = max(1, int(2 * rx * half / (r * 1.6)))
        for i in range(count):
            u = half * ((i + 0.5 + 0.5 * (row % 2) - 0.25) / count * 2 - 1)
            lift = high * max(0.0, 1 - u * u - v * v) ** 0.6
            spots.append((cx + u * rx + dice.normal(0, 0.35), cy + v * ry - lift, u, v))
    for x, y, u, v in sorted(spots, key=lambda spot: spot[3]):
        fruit(pic, x, y, r * (0.88 + 0.24 * dice.random()), colors[dice.integers(len(colors))],
              0.10 - 0.12 * u - 0.08 * v + 0.10 * (dice.random() - 0.5), squash)


def basket(pic: Picture, cx: float, base: float, rx: float, tall: float, *seed: object,
           colors: Ramp = WICKER, flat: float = 0.40, foot: float = 0.74) -> tuple[float, float]:
    """An open basket woven of withies. Returns the (y, ry) of its mouth, to be filled."""
    seed = (*seed, cx, base)
    y, x = grid(pic.shape)
    top, ry = base - tall, rx * flat
    down = np.clip((y - top) / tall, 0, 1.2)
    half = rx * (1 - (1 - foot) * down ** 1.4)
    dx = np.clip((x - cx) / half, -1, 1)
    bow = np.sqrt(1 - dx ** 2)
    floor = base - ry * foot * 0.8 + ry * foot * 0.8 * bow
    body = (np.abs(x - cx) < half) & (y > top) & (y < floor)
    turn = np.arcsin(dx) * rx / 2.6                 # stakes, seen around the curve
    row = np.floor((y - ry * 0.8 * bow - top) / 2.2)
    over = np.cos(np.pi * (turn + row))
    value = 0.50 - 0.24 * dx + 0.16 * over - 0.16 * down \
        - 0.18 * (((y - ry * 0.8 * bow - top) / 2.2) % 1 > 0.6)
    grain = speckle(pic.shape, "basket", *seed, stretch=(1, 2))
    pic.paint(body, tones(value, colors, grain, 0.08))
    pic.paint(ellipse(pic, cx, top, rx, ry), tones(0.12 + 0.2 * (y - top + ry) / ry, colors))
    away = np.hypot((x - cx) / rx, (y - top) / ry)
    rim = (away < 1.06) & (away > 1 - 1.9 / rx)
    twist = ((np.arctan2(y - top, x - cx) * rx / 2.4) % 1) < 0.45
    pic.paint(rim, tones(0.62 - 0.16 * (x - cx) / rx + 0.14 * twist, colors))
    return top, ry


def full_basket(pic: Picture, cx: float, base: float, rx: float, tall: float, r: float,
                goods: Sequence[Ramp], *seed: object, high: float = 5, **more) -> None:
    """A basket heaped with fruit of radius ``r``."""
    top, ry = basket(pic, cx, base, rx, tall, *seed, **more)
    heap(pic, cx, top - 0.5, rx - 2.4, ry - 0.9, high, r, goods, *seed)
    y, x = grid(pic.shape)                          # the front of the rim holds the fruit in
    away = np.hypot((x - cx) / rx, (y - top) / ry)
    rim = (away < 1.06) & (away > 1 - 1.6 / rx) & (y > top + ry * 0.35)
    twist = ((np.arctan2(y - top, x - cx) * rx / 2.4) % 1) < 0.45
    pic.paint(rim, tones(0.64 - 0.18 * (x - cx) / rx + 0.14 * twist, WICKER))


def grape_basket(pic: Picture, cx: float, base: float, rx: float, tall: float,
                 *seed: object) -> None:
    """A shallow basket of grapes with a vine leaf or two thrown on top."""
    top, ry = basket(pic, cx, base, rx, tall, *seed)
    dice = rng("grape basket", cx, *seed)
    pic.paint(ellipse(pic, cx, top - 1.5, rx - 2.4, ry), greenery.GRAPE.deep)
    for i in range(11):
        u, v = ((i * 0.618) % 1) * 1.8 - 0.9, i / 10 * 1.5 - 0.9
        greenery.grapes(pic, int(cx + u * (rx - 4) + dice.random()),
                        int(top + v * ry * 0.7 - 5 + 3 * abs(u)), i, *seed)
    leaves = Leaves(pic.shape, "on grapes", *seed)
    leaves.put("vine", 5, [cx - rx * 0.5, cx + rx * 0.5], [top - 2, top - 3], [2.6, 0.5],
               [0.66, 0.54], 0.2)
    leaves.onto(pic, greenery.VINE, shade=0.4)


def onion(pic: Picture, x: float, y: float, r: float, *seed: object, lean: float = 0.0) -> None:
    """A golden onion with its dry neck."""
    fruit(pic, x, y, r, ONION, 0.04, 0.9)
    greenery.dot(pic, int(x + lean), int(y - r), ONION.light)
    greenery.dot(pic, int(x + lean * 1.6), int(y - r - 1), ONION.mid)
    for dx in (-1, 1):                              # the skin's veins
        greenery.dot(pic, int(x + dx * r * 0.4), int(y), ONION.dark if dx > 0 else ONION.mid)


def garland(pic: Picture, x: float, top: float, length: float, colors: Ramp, r: float,
            *seed: object) -> None:
    """Garlic (or small onions) plaited on a string that hangs from ``top``."""
    dice = rng("garland", x, top, *seed)
    pic.paint(distance(pic.shape, [(x, top - 3), (x, top + length)]) < 0.7, REED.mid)
    step = r * 1.35
    for i in range(int(length / step)):
        side = (-1 if i % 2 else 1) * r * 0.62
        fruit(pic, x + side, top + i * step + r, r * (0.9 + 0.2 * dice.random()), colors,
              0.06 - 0.08 * (side > 0))


def herbs(pic: Picture, x: float, top: float, length: float, *seed: object) -> None:
    """A bunch of oregano hung upside down to dry."""
    leaves = Leaves(pic.shape, "herbs", x, *seed)
    dice = leaves.rng
    n = 60
    down = dice.random(n) ** 0.7
    spread = np.clip(dice.normal(0, 1, n), -1.5, 1.5) * (0.5 + 2.3 * down)

    order = np.argsort(-down)
    leaves.put("oval", 3.4, (x + spread)[order], (top + 2 + down * (length - 4))[order],
               (1.57 - spread * 0.22)[order], (0.55 - 0.06 * spread + 0.1 * dice.random(n))[order])
    leaves.onto(pic, OREGANO)
    pic.paint(distance(pic.shape, [(x, top - 3), (x, top + 2)]) < 0.7, REED.dark)
    pic.paint((np.abs(grid(pic.shape)[1] - x) < 1.6) & (np.abs(grid(pic.shape)[0] - top - 1.5) < 1),
              REED.light)


# ── Bread and cheese ─────────────────────────────────────────────────────────

def loaf(pic: Picture, cx: float, base: float, rx: float, tall: float, *seed: object,
         cuts: bool = True) -> None:
    """A round barley loaf, scored in quarters so it can be broken, dusted with flour."""
    seed = (*seed, cx, base)
    shape = pic.shape
    y, x = grid(shape)
    cy = base - tall * 0.5
    body = dome(shape, cx, cy, rx, tall * 0.62, tall * 0.8)
    pic.shade((((x - cx - 1.5) / rx) ** 2 + ((y - base + 1) / 2.6) ** 2 < 1.2) & pic.mask, 0.4)
    crust = fractal(shape, 3.5, "crust", *seed)
    value = light(body + 0.8 * crust) - 0.10 + 0.14 * (crust - 0.5)
    pic.paint(body > 0.4, tones(value, CRUST, speckle(shape, "crumb", *seed), 0.05))
    if cuts:
        for line in ([(cx - rx * 0.62, cy - 0.6), (cx, cy - tall * 0.16), (cx + rx * 0.62, cy)],
                     [(cx - rx * 0.12, cy - tall * 0.44), (cx, cy), (cx + rx * 0.18, cy + 2.4)]):
            pic.shade((distance(shape, line) < 0.6) & (body > 1), 0.45, CRUST.deep)
    flour = (body > tall * 0.45) & (noise(shape, 2, "flour", *seed) > 0.66) & (x < cx + rx * 0.3)
    pic.paint(flour, CRUST.glow, 0.6)


def cheese(pic: Picture, cx: float, base: float, rx: float, tall: float, *seed: object,
           cut: bool = True) -> None:
    """A fresh round cheese with the pattern of its basket; a wedge has been sold."""
    y, x = grid(pic.shape)
    top, ry = base - tall - rx * 0.36, rx * 0.42
    side = (np.abs(x - cx) < rx) & (y > top) \
        & (y < top + tall + ry * np.sqrt(np.clip(1 - ((x - cx) / rx) ** 2, 0, 1)))
    ribs = 0.10 * (((x - cx) * 0.9) % 2.4 < 1.0)
    pic.paint(side, tones(0.50 - 0.20 * (x - cx) / rx - ribs, CHEESE))
    pic.paint(ellipse(pic, cx, top, rx, ry), tones(
        0.80 + 0.1 * (noise(pic.shape, 3, "curd", cx, *seed) - 0.5), CHEESE))
    if cut:
        angle = np.arctan2((y - top) / ry, (x - cx) / rx)
        wedge = ellipse(pic, cx, top, rx + 0.4, ry + 0.4) & (angle > 0.5) & (angle < 1.35)
        face = np.zeros(pic.shape, bool)
        for down in range(int(tall)):
            face[down:] |= wedge[:pic.shape[0] - down]
        pic.paint(face & (side | wedge), tones(0.34, CHEESE, shape=pic.shape))
        pic.paint(face & (side | wedge) & (x > cx + 3), tones(0.60, CHEESE, shape=pic.shape))


def napkin(pic: Picture, x0: float, x1: float, back: float, front: float, hang: float,
           *seed: object, colors: Ramp = CLOTH, border: Color | None = None) -> None:
    """A linen cloth laid over a table's edge at ``front``, hanging down unevenly."""
    shape = pic.shape
    y, x = grid(shape)
    seed = (*seed, x0)
    slant = 1.6 * (noise(shape, (99, 7), "cloth edge", *seed) - 0.5)
    folds = fractal(shape, (12, 4), "cloth folds", *seed)
    lying = (x > x0 + (front - y) * 0.16 + slant) & (x < x1 - (front - y) * 0.05 + slant) \
        & (y > back + slant) & (y <= front)
    hanging = (x > x0 + slant * 0.6) & (x < x1 + slant * 0.6) & (y > front) \
        & (y < front + hang + 2.4 * slant)
    pic.paint(lying, tones(0.72 + 0.34 * (folds - 0.5), colors))
    pic.paint(hanging, tones(light(3.4 * folds) - 0.22, colors))
    pic.shade(hanging & (y < front + 1), 0.15)
    if border:
        stripe = hanging & (y > front + hang + 2.4 * slant - 2.6) \
            & (y < front + hang + 2.4 * slant - 0.8)
        pic.paint(stripe, border, 0.75)


# ── From the sea ─────────────────────────────────────────────────────────────

def fish(pic: Picture, x: float, y: float, length: float, angle: float = 0.0,
         colors: Ramp = SILVER_FISH, *seed: object, deep: float = 0.17) -> None:
    """A fish on its side, its head at (x, y), the tail ``length`` px away along ``angle``."""
    py, px = grid(pic.shape)
    cos, sin = math.cos(angle), math.sin(angle)
    along = ((px - x) * cos + (py - y) * sin) / length
    across = ((py - y) * cos - (px - x) * sin) / length
    body = np.clip(np.sin(np.pi * np.clip(along / 0.86, 0, 1) ** 0.72), 0, 1) ** 0.75 * deep
    tail = np.where((along > 0.76) & (along < 1), 0.05 + (along - 0.76) * 0.62, 0)
    where = ((np.abs(across) < body) & (along > 0) & (along < 0.88)) | (np.abs(across) < tail)
    lower = np.roll(where, (1, 1), (0, 1)) & ~where & pic.mask
    pic.shade(lower | (np.roll(where, 1, 0) & ~where & pic.mask), 0.62)
    side = across / np.maximum(body, 0.03) * (1 if cos >= 0 else -1)        # its belly is pale
    value = 0.52 + 0.46 * side - 0.18 * (side < -0.5) - 0.16 * (along > 0.8)
    value = value + 0.10 * np.sin(along * length * 1.9) * (along > 0.3) * (along < 0.8)
    pic.paint(where, tones(value, colors))
    pic.shade(where & (np.abs(along - 0.25) < 0.7 / length) & (np.abs(side) < 0.8), 0.32)
    ex, ey = x + 0.13 * length * cos + 0.05 * length * sin, \
        y + 0.13 * length * sin - 0.05 * length * cos
    greenery.dot(pic, int(ex), int(ey), (28, 24, 34))
    greenery.dot(pic, int(ex) + (1 if cos >= 0 else -1), int(ey), colors.glow)


def octopus(pic: Picture, x: float, top: float, length: float, *seed: object) -> None:
    """An octopus hung over a line to dry in the sun, its arms curling at the tips."""
    dice = rng("octopus", x, *seed)
    y, _ = grid(pic.shape)
    arms = np.zeros(pic.shape)
    for i, spread in enumerate((-6, 6.4, -3.6, 4.2, -1.3, 1.6)):
        reach = length * (0.72 + 0.28 * dice.random())
        curl = 1.8 * (1 if spread > 0 else -1)
        arm = limb(pic.shape, [(x + spread * 0.3, top + 4, 1.7), (x + spread * 0.85,
                               top + reach * 0.5, 1.4), (x + spread, top + reach * 0.86, 1.1),
                               (x + spread + curl, top + reach, 0.8),
                               (x + spread + 1.6 * curl, top + reach - 2, 0.7)])
        pic.shade((np.roll(arm, (1, 1), (0, 1)) > 0.5) & pic.mask, 0.3)
        pic.paint(arm > 0.5, tones(light(arm) - 0.10 - 0.02 * spread, OCTOPUS))
        suckers = (arm > 1.0) & ((y.astype(int) + i) % 3 == 0) & (i > 1)
        pic.paint(suckers, OCTOPUS.glow, 0.45)
        arms = np.maximum(arms, arm)
    head = dome(pic.shape, x, top + 1, 4.0, 5.2, 4.4)
    pic.paint(head > 0.6, tones(light(head) - 0.04, OCTOPUS,
                                speckle(pic.shape, "octopus", *seed), 0.08))
    for dx in (-2, 1):
        greenery.dot(pic, int(x + dx), int(top + 4), (40, 26, 36))


def sponge(pic: Picture, cx: float, cy: float, rx: float, ry: float, *seed: object) -> None:
    """A golden bath sponge full of holes."""
    seed = (*seed, cx, cy)
    shape = pic.shape
    edge = 1.6 * (noise(shape, 2.6, "sponge", *seed) - 0.5)
    body = dome(shape, cx, cy, rx + edge, ry + edge, ry * 0.9)
    pic.shade((np.roll(body, (1, 1), (0, 1)) > 0.4) & (body <= 0.4) & pic.mask, 0.42)
    value = light(body + 1.2 * noise(shape, 2.4, "lumps", *seed)) - 0.10
    pic.paint(body > 0.4, tones(value, SPONGE))
    holes = (rng("holes", *seed).random(shape) > 0.86) & (body > ry * 0.3)
    pic.shade(holes, 0.5, SPONGE.deep)


def fern_bed(pic: Picture, x0: float, x1: float, back: float, front: float,
             *seed: object) -> None:
    """Wet bracken that keeps fish fresh, hanging a little over the front edge."""
    leaves = Leaves(pic.shape, "fern", *seed)
    dice = leaves.rng
    n = int((x1 - x0) * (front - back) / 7)
    y = np.sort(back + dice.random(n) * (front - back + 1))
    x = x0 + dice.random(n) * (x1 - x0)
    angle = np.where(dice.random(n) < 0.5, 0.35, math.pi - 0.35) + dice.normal(0, 0.5, n)
    angle = np.where(y > front - 2, 1.57 + dice.normal(0, 0.5, n), angle)
    leaves.put("lance", 7, x, y, angle, 0.42 + 0.26 * dice.random(n))
    leaves.onto(pic, FERN, shade=0.3)
    glint = leaves.cover & (rng("wet", *seed).random(pic.shape) > 0.95)
    pic.paint(glint, (196, 210, 200), 0.6)
