"""Where fights take place: full-screen views, painted back to front at canvas size.

A place is a function in :data:`PLACES` that gets the spots where the fighters stand (their
feet) and returns the finished :class:`~systems.sprites.paint.Picture`. A map names its place
with ``battle_place``, an enemy with ``place``; without either it is the :data:`GARDEN`.

Distance is made of three things: the ground is painted with the tools of the maps and then
laid back (:func:`_lie_back`: its rows move together, nothing is ever enlarged), what is far
away takes on the color of the air (:func:`_hazed`), and detail gets smaller.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np
import pygame

import settings as s
from systems.sprites import greenery, masonry
from systems.sprites.ground import EARTH, paint_ground
from systems.sprites.paint import (
    Array, Picture, Shape, blur, distance, dome, fractal, grid, light, mix, noise, picture_of,
    rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached
from systems.sprites.scatter import DRY, FRESH, GOLD, GRASS, blades, scatter
from systems.sprites.trees import CYPRESS_SUN, olive_tree

Point = tuple[float, float]
SIZE = (s.SCREEN_WIDTH, s.SCREEN_HEIGHT)
GARDEN = "garden"

AIR = (226, 190, 152)           # what distance fades to, a late afternoon in summer
SKY = Ramp((104, 128, 150), (138, 154, 162), (186, 180, 164), (228, 200, 152), (248, 222, 166))
CLOUD = Ramp((158, 138, 150), (190, 160, 156), (222, 188, 162), (244, 216, 174), (253, 238, 206))
SEA = Ramp((62, 54, 78), (80, 72, 98), (106, 96, 120), (152, 132, 142), (232, 196, 154))
FAR_HILLS = Ramp((112, 112, 136), (130, 126, 144), (152, 144, 152), (176, 162, 158),
                 (200, 180, 164))
CLIFF = Ramp((96, 78, 84), (134, 108, 100), (172, 142, 118), (206, 176, 142), (232, 208, 170))
SCRUB = Ramp((64, 74, 62), (90, 98, 68), (120, 124, 78), (152, 150, 94), (184, 176, 116))
TEMPLE_STONE = Ramp((126, 104, 112), (168, 144, 134), (208, 186, 158), (236, 218, 184),
                    (250, 238, 210))


# ── Tools for any place ──────────────────────────────────────────────────────

def _hazed(picture: Picture, amount: Array | float) -> Picture:
    """What is painted, seen through ``amount`` (0 to 1) of evening air."""
    picture.color = mix(picture.color, AIR, amount)
    return picture


def _sky(pic: Picture, horizon: int, glow: Point) -> None:
    """The open sky, golden around ``glow``, in broad soft strokes."""
    shape = (horizon, pic.shape[1])
    y, x = grid(shape)
    near = np.exp(-np.hypot((x - glow[0]) / 520, (y - glow[1]) / 120) ** 1.5)
    strokes = 0.7 * noise(shape, (15, 210), "strokes") + 0.3 * noise(shape, (5, 90), "wisps") - 0.5
    value = 0.08 + 0.62 * (y / horizon) ** 1.4 + 0.42 * near + 0.12 * strokes
    pic.paint(np.pad(np.ones(shape, bool), ((0, pic.shape[0] - horizon), (0, 0))),
              _fitted(tones(value, SKY, steps=34), pic.shape))


def _fitted(color: Array, shape: Shape) -> Array:
    """A band of colors as the top of a whole picture."""
    whole = np.zeros((*shape, 3))
    whole[:color.shape[0]] = color
    return whole


def _clouds(pic: Picture, horizon: int, banks: Sequence[tuple[float, float, float, float]]) -> None:
    """Heaped evening clouds (x, y of the flat foot, half width, height), lit from the left."""
    for number, (cx, foot, half, tall) in enumerate(banks):
        left, top = max(0, round(cx - 1.3 * half - 12)), max(0, round(foot - 2 * tall - 8))
        here = np.s_[top:min(horizon, round(foot) + 9), left:round(cx + 1.3 * half + 12)]
        under_it = pic.color[here]
        shape = under_it.shape[:2]
        y, x = grid(shape)
        cx, foot = cx - left, foot - top
        seed = ("cloud", number)
        dice = rng(*seed)
        heap = np.zeros(shape)
        count = max(4, round(half / 9))
        for i in range(count):
            aside = (i + 0.5) / count * 2 - 1 + dice.normal(0, 0.12)
            rise = tall * (1 - abs(aside) ** 1.7) * dice.uniform(0.45, 1.0)
            r = max(5.0, tall * dice.uniform(0.34, 0.6) * (1 - 0.4 * abs(aside)))
            heap = np.maximum(heap, dome(shape, cx + aside * half, foot - rise + r * 0.5,
                                         r * 1.5, r, r))
        body = np.maximum(heap, dome(shape, cx, foot, half * 1.05, tall * 0.3, tall * 0.3))
        frayed = body + 4.5 * (fractal(shape, (6, 12), *seed) - 0.62)
        under = np.clip((foot - y + 2) / 5, 0, 1)
        where = (body > 0) & (frayed * under > 0.4)
        soft = blur(np.where(where, body, 0), 1)
        bright = 0.18 + 0.72 * light(soft + 2.0 * fractal(shape, 9, "puff", *seed), 0.55) \
            - 0.3 * np.clip((y - foot + tall * 0.45) / tall, 0, 1)
        thin = where * np.clip(frayed * under / 4, 0.35, 0.92)
        pic.color[here] = mix(under_it, tones(bright, CLOUD, steps=14), thin)


def _lie_back(shape: Shape, squeeze: float, spread: float) -> tuple[Array, Array, Shape]:
    """How a flat ground is seen by somebody standing on it.

    Returns for every pixel the row and column of the flat ground it shows, and the size the
    flat ground must have. At the far edge rows are ``squeeze`` times and columns ``spread``
    times as dense as at the near one, where a pixel is a pixel.
    """
    height, width = shape
    far = 1 - (np.arange(height) + 0.5) / height
    rows = np.cumsum(1 + (squeeze - 1) * far ** 1.6)
    dense = 1 + (spread - 1) * far
    flat = (math.ceil(rows[-1]) + 2, math.ceil(width * spread) + 2)
    columns = flat[1] / 2 + (np.arange(width) + 0.5 - width / 2) * dense[:, None]
    return np.broadcast_to(rows[:, None], shape), columns, flat


def _evening(pic: Picture, sun: Point) -> None:
    """Low golden light over everything, strongest towards the ``sun``."""
    y, x = grid(pic.shape)
    glow = np.exp(-np.hypot((x - sun[0]) / 620, (y - sun[1]) / 380) ** 2)
    warm = np.array((1.0, 0.965, 0.87))
    pic.color = np.clip(pic.color * warm * (0.95 + 0.15 * glow[..., None])
                        + glow[..., None] * (14, 8, -4), 0, 255)


def _dab(pic: Picture, x: float, y: float, rx: float, ry: float, amount: float) -> None:
    """A small shadow on the ground, dark in the middle."""
    part, left, top = pic.cut(x - rx - 1, y - ry - 1, 2 * rx + 2, 2 * ry + 2)
    if part.alpha.size:
        pool = dome(part.shape, x - left, y - top, rx, ry)
        part.shade(pool > 0, amount * np.where(pool > 0.6, 1.0, 0.55))
        pic.put(part, left, top)


def _tufts(pic: Picture, spots: Sequence[tuple[float, float, float]], *seed: object) -> None:
    """Grass standing at (x, y, height), the far ones first."""
    dice = rng("tufts", *seed)
    for number, (x, y, tall) in enumerate(sorted(spots, key=lambda spot: spot[1])):
        kind = dice.choice(4, p=(0.5, 0.12, 0.18, 0.2))
        colors, ears = ((GRASS, None), (FRESH, None), (DRY, DRY), (GOLD, GOLD))[kind]
        tuft = blades("battle tuft", number, colors, (0.8 * tall, 1.15 * tall),
                      (0.9 * tall, 1.5 * tall), (8 + 0.5 * tall, 13 + 0.8 * tall), ears=ears)
        height, width = tuft.shape
        _dab(pic, x + width * 0.14, y - 0.5, width * 0.46, 1.5 + 0.12 * tall, 0.34)
        row, column = min(int(y), pic.shape[0] - 1), min(max(int(x), 0), pic.shape[1] - 1)
        tuft.color = mix(tuft.color, pic.color[row, column], 0.3)       # of this very meadow
        pic.stamp(tuft, round(x - width / 2), round(y - height + 1), flip=bool(dice.random() < 0.5))


# ── The garden above the sea ─────────────────────────────────────────────────

_HORIZON = 170                          # where sky and sea meet
_SHORE = 226                            # what lies below is hidden by the wall
_WALL = (222, 262)                      # top and foot of the garden wall
_GAP = (352, 414)                       # the way out, down to the sea
_FIELD = 254                            # the far edge of the meadow
_WAY = ((398, 266), (386, 246), (368, 232), (362, 220), (376, 210), (388, 202), (376, 193),
        (352, 187), (345, 180), (362, 174), (392, 168), (412, 162))     # up to the temple
_TREE = (834, 322)                      # where the great olive stands


def _garden(spots: Sequence[Point]) -> Picture:
    """The olive garden over the Aegean: a trodden clearing, the wall, the headland beyond."""
    pic = Picture(*SIZE)
    _sky(pic, _HORIZON + 2, (60, _HORIZON - 10))
    _clouds(pic, _HORIZON, ((430, 66, 74, 26), (610, 104, 60, 17), (356, 132, 52, 11),
                            (150, 150, 90, 14), (930, 92, 70, 24), (520, 146, 80, 9)))
    _bay(pic)
    _headland(pic)
    _grove(pic)
    _way_up(pic)
    _meadow(pic, spots)
    _garden_wall(pic)
    _olive(pic)
    _foreground(pic, spots)
    _evening(pic, (0, 60))
    return pic


def _bay(pic: Picture) -> None:
    """The wine-dark sea with the light of the west on it, and the hills across the water."""
    shape = pic.shape
    y, x = grid(shape)
    for number, (level, tall, start, haze) in enumerate(((0.62, 30, 500, 0.42),
                                                         (0.5, 20, 640, 0.24))):
        ridge = fractal((1, shape[1]), (1, 90 - 25 * number), "ridge", number, octaves=5)[0]
        rise = tall * np.clip((np.arange(shape[1]) - start) / 170, 0, 1) * (0.35 + 1.2 * ridge)
        hills = (y < _HORIZON + 1) & (y > _HORIZON - rise[None, :])
        folds = fractal(shape, (14, 20), "folds", number)
        bright = 0.3 + 0.75 * light(9 * folds + 0.9 * np.clip(_HORIZON - y, 0, 40), 0.5) - 0.2
        pic.paint(hills, mix(tones(bright, FAR_HILLS, steps=9), AIR, haze))
    island = _HORIZON - 9 * np.clip(1 - ((x - 262) / 46) ** 2, 0, 1) \
        * (0.6 + 0.8 * fractal((1, shape[1]), (1, 16), "island")[0][None, :])
    pic.paint((y > island) & (y < _HORIZON + 1), mix(FAR_HILLS.mid, AIR, 0.35))

    water = (y >= _HORIZON) & (y < _SHORE + 30)
    depth = np.clip((y - _HORIZON) / (_SHORE - _HORIZON), 0, 1)
    swell = speckle(shape, "swell", stretch=(1, 14)) * 0.6 + speckle(shape, "ripple",
                                                                     stretch=(1, 5)) * 0.4
    road = np.exp(-((x - 120) / (90 + 190 * depth)) ** 2)           # the light of the low sun
    bright = 0.5 - 0.42 * depth ** 0.7 + 0.42 * road * (1 - 0.4 * depth)
    bright += swell * (0.09 + 0.22 * road)
    pic.paint(water, tones(bright, SEA, steps=16))
    pic.paint(water & (y < _HORIZON + 1), mix(SEA.light, AIR, 0.5))


def _headland(pic: Picture) -> None:
    """A limestone cape running out into the bay, a small temple and cypresses on top."""
    shape = pic.shape
    y, x = grid(shape)
    top = np.interp(np.arange(shape[1]), (296, 306, 330, 372, 420, 470, 520, 590),
                    (_SHORE + 6, 190, 168, 161, 159, 166, 184, _SHORE + 4))
    top = top + 5 * (fractal((1, shape[1]), (1, 14), "cape", octaves=3)[0] - 0.5)
    land = (y > top[None, :]) & (y < _WALL[1])
    under = y - top[None, :]
    slope = np.interp(np.arange(shape[1]), (296, 330, 420, 590), (0.22, 0.1, -0.02, -0.2))
    bed = (y + 0.12 * x + 24 * fractal(shape, (40, 46), "beds", octaves=3)) / 11   # limestone
    layer, within = np.floor(bed).astype(int), bed % 1
    broken = noise((layer.max() + 1, shape[1]), (1, 9), "blocks")[layer, x.astype(int)]
    face = fractal(shape, (22, 8), "buttress") + 0.4 * noise(shape, 3, "grit")
    bright = 0.6 + 0.26 * (broken - 0.5) + 0.75 * (face - 0.7) + slope[None, :]
    edge = np.clip(1.6 * noise(shape, (4, 12), "ledges") - 0.3, 0, 1)       # they come and go
    bright += edge * (0.16 * (within < 0.2) - 0.24 * (within > 0.86)) \
        - 0.14 * np.clip(under / 60, 0, 1)
    pic.paint(land, mix(tones(bright, CLIFF, steps=11), AIR, 0.2))
    green = under < 5 + 26 * fractal(shape, (12, 20), "maquis") * np.clip((x - 300) / 70, 0, 1)
    grain = speckle(shape, "maquis", stretch=(2, 2))
    tint = tones(0.5 + slope[None, :] - 0.012 * under, SCRUB, grain, 0.24, steps=9)
    pic.paint(land & green, mix(tint, AIR, 0.22))

    small = _temple()
    pic.stamp(small, 392, round(top[424]) - small.shape[0] + 3)
    for cx, tall in ((372, 34), (381, 25), (466, 29), (482, 22), (491, 27)):
        _far_cypress(pic, cx, round(top[cx]) + 2, tall)


def _way_up(pic: Picture) -> None:
    """The meadow at the foot of the cape, and the path that climbs it to the temple."""
    part, left, top = pic.cut(296, 156, 280, _WALL[1] - 156)
    shape = part.shape
    y, x = grid(shape)
    y, x = y + top, x + left
    brow = np.interp(x[0], (296, 326, 372, 420, 500, 540, 566),
                     (232, 214, 197, 203, 212, 222, 270))
    brow = brow + 16 * (fractal((1, shape[1]), (1, 22), "brow", octaves=4)[0] - 0.5)
    below = y - brow[None, :]
    grain = speckle(shape, "slope", stretch=(3, 1))
    lie = fractal(shape, (7, 26), "slope", octaves=3) - 0.5
    grass = tones(0.60 + 0.5 * lie - 0.003 * below, GRASS, grain, 0.2, steps=9)
    ragged = below + 5 * grain > 2
    part.paint(ragged & part.mask, mix(grass, AIR, 0.17))
    scrub = ragged & (below < 34) & (fractal(shape, (5, 9), "scrub", octaves=2) > 0.64)
    part.paint(scrub, mix(tones(0.46 + 0.4 * lie, SCRUB, grain, 0.24, steps=9), AIR, 0.18))

    course = [(px - left, py - top) for px, py in _WAY]
    wide = np.interp(y, (166, 200, 226, _WALL[1]), (0.7, 1.5, 4.5, 15))
    trodden = distance(shape, course) < wide * (0.75 + 0.5 * noise(shape, (3, 5), "trodden"))
    earth = tones(0.66 + 0.3 * lie, EARTH, speckle(shape, "way", stretch=(1, 3)), 0.08)
    part.paint(trodden & part.mask, mix(earth, AIR, 0.17))
    pic.put(part, left, top)


def _far_cypress(pic: Picture, x: float, foot: float, tall: float) -> None:
    """A slender cypress some way off."""
    part, left, top = pic.cut(x - 7, foot - tall - 2, 14, tall + 3)
    y, px = grid(part.shape)
    up = (foot - top - y) / tall
    wide = tall * 0.13 * np.sqrt(np.clip(up * 5, 0, 1) * np.clip(1.06 - up, 0, 1)) \
        * (0.8 + 0.5 * noise(part.shape, 3, "cypress", x))
    aside = (px - (x - left)) / np.maximum(wide, 0.1)
    grain = speckle(part.shape, "cypress", x, stretch=(3, 1))
    color = tones(0.42 - 0.24 * aside, CYPRESS_SUN, grain, 0.16, steps=7)
    part.paint((np.abs(aside) < 1) & (up > 0) & (up < 1), mix(color, AIR, 0.2))
    pic.put(part, left, top)


def _temple() -> Picture:
    """The painted temple of the headland, small with distance: columns, blue and red above."""
    pic = Picture(66, 46)
    left, right, floor = 5, 58, 43
    for step in range(3):
        pic.paint(_rows(pic, left - 3 + step, right + 5 - step, floor - step, 1),
                  TEMPLE_STONE[3 - step])
    base, eaves = floor - 3, floor - 25
    pic.paint(_rows(pic, left + 2, right, eaves, base - eaves + 1), (92, 72, 92))   # the shady hall
    pic.paint(_rows(pic, left + 13, right - 11, eaves, base - eaves + 1), (118, 90, 98))
    for i in range(7):
        x = left + round(i * 8.2)
        for dx, value in enumerate((0.9, 0.98, 0.7, 0.4)):
            pic.paint(_rows(pic, x + dx, x + dx + 1, eaves, base - eaves + 1),
                      tones(value, TEMPLE_STONE, shape=pic.shape))
        pic.paint(_rows(pic, x - 1, x + 5, eaves - 1, 1), TEMPLE_STONE.glow)
    pic.paint(_rows(pic, left - 1, right + 1, eaves - 4, 3), TEMPLE_STONE.light)
    for i in range(14):                                             # triglyphs under a red band
        pic.paint(_rows(pic, left + 4 * i, left + 4 * i + 2, eaves - 7, 3), (88, 108, 142))
        pic.paint(_rows(pic, left + 4 * i + 2, left + 4 * i + 4, eaves - 7, 3), TEMPLE_STONE.glow)
    pic.paint(_rows(pic, left - 1, right + 1, eaves - 8, 1), (172, 84, 70))
    for row in range(9):                                            # the gable
        half = 30 - row * 3.3
        middle = (left + right) / 2
        color = TEMPLE_STONE.light if row in (0, 8) else (150, 82, 72)
        pic.paint(_rows(pic, middle - half, middle + half, eaves - 9 - row, 1), color)
        pic.paint(_rows(pic, middle - half, middle - half + 4, eaves - 9 - row, 1),
                  TEMPLE_STONE.glow)
        pic.paint(_rows(pic, middle + half - 4, middle + half, eaves - 9 - row, 1),
                  TEMPLE_STONE.mid)
    return _hazed(pic, 0.14)


def _rows(pic: Picture, left: float, right: float, top: int, tall: int) -> Array:
    y, x = grid(pic.shape)
    return (x > left) & (x < right) & (y > top) & (y < top + tall)


def _grove(pic: Picture) -> None:
    """The next garden: a slope of olives between low terrace walls, seen over the wall."""
    shape = pic.shape
    y, x = grid(shape)
    slopes = ((560, 206, 40, 0.34), (600, 220, 20, 0.2))
    for number, (start, level, rise, haze) in enumerate(slopes):
        crest = level - rise * np.clip((np.arange(shape[1]) - start) / 300, 0, 1) ** 0.8
        crest = crest + 5 * (fractal((1, shape[1]), (1, 50), "crest", number)[0] - 0.5)
        crest += 40 * np.clip((start + 40 - np.arange(shape[1])) / 90, 0, 1)
        hill = (y > crest[None, :]) & (y < _WALL[1])
        grain = speckle(shape, "slope", number, stretch=(2, 1))
        patches = fractal(shape, (8, 40), "slope", number) - 0.5
        pic.paint(hill, mix(tones(0.55 + 0.5 * patches, SCRUB, grain, 0.12, steps=11), AIR, haze))
        ledge = np.abs(y - crest[None, :] - 13 - 2 * noise(shape, (99, 30), "ledge", number)) < 1.6
        pic.paint(hill & ledge & (x > start + 30),
                  mix(tones(0.6 + 0.3 * speckle(shape, "stones", number, stretch=(2, 5)), CLIFF,
                            steps=7), AIR, haze))
        dice = rng("grove", number)
        for i in range(9):
            cx = start + 34 + i * (44 + 8 * number) + dice.uniform(-9, 9)
            if cx > shape[1] + 20:
                break
            tree = picture_of(olive_tree(2 - (number == 0 and i % 3 == 1), 1 + number, i % 3))
            foot = crest[min(shape[1] - 1, round(cx))] + 4 + 5 * number
            pic.stamp(_hazed(tree, haze), round(cx - tree.shape[1] / 2),
                      round(foot - tree.shape[0] + 2))


def _wear(flat: Shape, rows: Array, columns: Array, spots: Sequence[Point]) -> Array:
    """How trodden the flat ground is: around both fighters and along the way through."""
    def on_ground(x: float, y: float) -> Point:
        row = int(np.clip(y - _FIELD, 0, rows.shape[0] - 1))
        column = int(np.clip(x, 0, rows.shape[1] - 1))
        return float(columns[row, column]) + (x - column), float(rows[row, column])

    y, x = grid(flat)
    (px, py), (ex, ey) = (on_ground(*spot) for spot in spots)
    way = [on_ground(-90, 470), (px, py), ((px + ex) / 2 + 20, (py + ey) / 2 + 18), (ex - 40, ey)]
    out = [((px + ex) / 2, (py + ey) / 2 + 20), on_ground(430, 292),
           on_ground(sum(_GAP) / 2, _WALL[1] - 6)]
    field = 44 - distance(flat, way, 200)
    field = np.maximum(field, 26 - distance(flat, out, 200))
    for (cx, cy), wide, tall in (((px, py), 150, 74), ((ex, ey), 165, 66)):
        ring = np.hypot((x - cx) / wide, (y - cy) / tall)
        field = np.maximum(field, (1 - ring) * tall)
    return field


def _meadow(pic: Picture, spots: Sequence[Point]) -> None:
    """Dry summer grass, painted flat like the ground of a map and laid back."""
    shape = (pic.shape[0] - _FIELD, pic.shape[1])
    rows, columns, flat = _lie_back(shape, 2.6, 1.6)
    ground = paint_ground(flat, _wear(flat, rows, columns, spots), None, "garden fight")
    seen = ground.color[rows.astype(int), columns.astype(int)]
    y, x = grid(shape)
    far = 1 - y / shape[0]
    seen = mix(seen, AIR, 0.3 * far ** 2.2)
    seen = mix(seen, (52, 44, 58), 0.16 * np.clip(1 - far * 2.2, 0, 1)       # nearer, calmer
               + 0.1 * np.clip((x - 620) / 300, 0, 1) * (1 - far))
    pic.color[_FIELD:], pic.alpha[_FIELD:] = seen, 1


def _garden_wall(pic: Picture) -> None:
    """The dry-stone wall at the end of the garden, open where the path goes to the temple."""
    top, foot = _WALL
    for number, (left, right) in enumerate(((-6, _GAP[0]), (_GAP[1], SIZE[0] + 6))):
        width, height = right - left + 24, foot - top + 26
        wall = Picture(width, height)
        seed = ("garden wall", number)
        blocks = masonry.lay_courses(12, width - 12, 12, height - 8, (12.5, 25), *seed, cap=10)
        stones = masonry.fit(wall.shape, blocks, *seed)
        color, body = masonry.stonework(stones, *seed)
        y, _ = grid(wall.shape)
        hull = np.maximum.accumulate(body, axis=0) \
            & np.maximum.accumulate(body[::-1], axis=0)[::-1]
        wall.paint(hull, masonry.joints(wall.shape, *seed))
        wall.paint(body, color)
        wall.shade(hull, 0.3 * np.clip((y - height + 26) / 18, 0, 1))
        wall.outline(0.42, 0.1)
        _hazed(wall, 0.12)
        base = top - 12
        y, x = grid((14, SIZE[0]))                      # its shade on the meadow
        dark = np.zeros(pic.shape)
        dark[foot - 5:foot + 9] = np.where((x > left) & (x < right + 8), 0.36 - 0.03 * y, 0)
        pic.shade(dark > 0, dark)
        pic.stamp(wall, left - 12, base)
    dice = rng("wall foot")
    for _ in range(70):
        x = dice.uniform(0, SIZE[0])
        if not _GAP[0] - 4 < x < _GAP[1] + 4:
            greenery.grass_tuft(pic, x, foot + dice.uniform(0, 4), dice.uniform(5, 12), "foot",
                                colors=greenery.STRAW if dice.random() < 0.4 else greenery.GRASS)
    for x, size in ((96, 15), (500, 12), (676, 14)):
        greenery.caper(pic, x, top + 5, size, "garden")


def _olive(pic: Picture) -> None:
    """The great old olive that frames the fight, with its shade on the grass."""
    tree = picture_of(olive_tree(12, 10, 0))
    x, foot = _TREE
    height, width = tree.shape
    leaves = fractal(pic.shape, (7, 16), "tree shade", octaves=2)
    y, px = grid(pic.shape)
    pool = 1 - np.hypot((px - x - 70) / 260, (y - foot - 6) / 42)
    shade = (y > _WALL[1] - 2) & (pool + 0.9 * (leaves - 0.5) > 0.12)
    pic.shade(shade, 0.34)
    pic.shade((y > _WALL[1]) & (np.hypot((px - x - 14) / 130, (y - foot + 5) / 13) < 1), 0.3)
    pic.stamp(tree, x - width // 2, foot - height)
    dice = rng("olive foot")
    for _ in range(26):
        aside = dice.uniform(-1, 1)
        greenery.grass_tuft(pic, x + 118 * aside, foot - 14 * abs(aside) + dice.uniform(-1, 3),
                            dice.uniform(7, 15), "olive foot")


def _foreground(pic: Picture, spots: Sequence[Point]) -> None:
    """Grass, stones and flowers on the meadow, taller the nearer they stand."""
    dice = rng("garden growth")

    def trodden(x: float, y: float) -> bool:
        return any(math.hypot((x - sx) / 170, (y - sy) / 48) < 1 for sx, sy in spots) \
            or (_GAP[0] - 20 < x < _GAP[1] + 30 and y < 300)

    grass = []
    for _ in range(46):                             # it grows in groups, tall in the middle
        near = dice.random() ** 0.75
        cx, cy = dice.uniform(0, SIZE[0]), _FIELD + 14 + near * (SIZE[1] - _FIELD - 4)
        size = (5 + 21 * near) * dice.uniform(0.55, 1.25)
        for _ in range(int(dice.integers(2, 7))):
            aside, ahead = dice.normal(0, 1), dice.normal(0, 1)
            x, y = cx + aside * size * 1.1, cy + ahead * size * 0.3
            if not trodden(x, y) and y > _FIELD + 10:
                grass.append((x, y, max(4.0, size * (1 - 0.3 * abs(aside)) * dice.uniform(0.6, 1))))
    _tufts(pic, grass, "garden")
    for kind, count in (("pebble", 16), ("stone", 5)):
        for i in range(count):
            x, y = dice.uniform(20, SIZE[0] - 20), _FIELD + 26 + dice.random() * 240
            stone = picture_of(scatter(kind, i))
            _dab(pic, x + 2, y + 1, stone.shape[1] / 2, stone.shape[0] / 2, 0.3)
            pic.stamp(stone, round(x - stone.shape[1] / 2), round(y - stone.shape[0] / 2))


PLACES: dict[str, Callable[[Sequence[Point]], Picture]] = {GARDEN: _garden}


@cached
def combat_backdrop(player_feet: tuple[int, int], enemy_feet: tuple[int, int],
                    place: str | None = None) -> pygame.Surface:
    """The view of a place (see :data:`PLACES`) with room where the fighters stand."""
    return PLACES[place or GARDEN]((player_feet, enemy_feet)).surface()


# ── Shadows of the fighters ──────────────────────────────────────────────────

SHADOW_INK = (38, 28, 46)
SHADOW_DEPTH = 0.44
SHADOW_REACH = (0.62, -0.17)            # where a px of height throws its shadow: right, behind
SHADOW_BELOW = 5                        # px the shadow reaches below the soles


@cached
def cast_shadow(sprite: pygame.Surface) -> pygame.Surface:
    """The shadow that a fighter's sprite throws over the ground in the low sun.

    Blit it with its bottom left where the sprite has its own, :data:`SHADOW_BELOW` px lower.
    """
    solid = pygame.surfarray.array_alpha(sprite).T > 128
    height, width = solid.shape
    tall = round(-height * SHADOW_REACH[1]) + SHADOW_BELOW + 2
    dark = np.zeros((tall, width + round(height * SHADOW_REACH[0]) + 4))
    for rise in range(height):
        row = tall - 1 - SHADOW_BELOW + round(rise * SHADOW_REACH[1])
        left = round(rise * SHADOW_REACH[0])
        line = solid[height - 1 - rise] * (1 - 0.55 * rise / height)
        for lower in range(SHADOW_BELOW if rise < 8 else 1):
            part = dark[row + lower, left:left + width]
            np.maximum(part, line, out=part)
    dark = np.round(blur(dark, 1) * 6) / 6                              # soft in steps
    pixels = np.dstack((*(np.full(dark.shape, tone) for tone in SHADOW_INK),
                        dark * SHADOW_DEPTH * 255))
    return pygame.image.frombytes(pixels.astype(np.uint8).tobytes(), dark.shape[::-1], "RGBA")

