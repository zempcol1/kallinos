"""Title screen art: sunset over the Aegean, seen from under an old olive tree.

The scene is painted at canvas size in layers, back to front: the sky with the sun, islands,
the sea, the headland with Athena's temple, and the near rock where a boy sits under the
olive. The main menu puts them together with what moves: clouds, a ship, glints, gulls.

The sun stands low in the middle, so everything is lit from there: the cape on the right
glows on its left side, the olive on the left is dark with a burning rim on its right.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import NamedTuple

import numpy as np
import pygame

import settings as s
from systems.sprites.cliffs import crag
from systems.sprites.foliage import Leaves
from systems.sprites.looks import PLAYER_LOOK
from systems.sprites.paint import (
    Array, Picture, distance, dome, fractal, grid, light, mix, noise, picture_of, polygon, rng,
    speckle, tones,
)
from systems.sprites.modelling import Model, Space
from systems.sprites.palette import Ramp, smooth
from systems.sprites.people_tones import cloth_tones, contour, hair_tones, skin_tones
from systems.sprites.pixel_art import cached, from_grid
from systems.sprites.skies import cloud
from systems.sprites.trees import OLIVE_BARK, olive_tree

WIDTH, HEIGHT = s.SCREEN_WIDTH, s.SCREEN_HEIGHT
HORIZON = 296
SUN = (322, HORIZON - 9)
SUN_RADIUS = 25

AIR = (226, 150, 128)               # what distance fades to
SKY = Ramp((44, 42, 78), (86, 66, 106), (150, 94, 118), (214, 134, 112), (246, 190, 122))
GLOW = (255, 226, 158)
DISC = Ramp((250, 176, 104), (255, 206, 128), (255, 226, 158), (255, 240, 190), (255, 248, 214))
CLOUD = Ramp((84, 62, 100), (126, 82, 112), (186, 112, 114), (240, 162, 114), (255, 214, 146))
FAR_HILLS = Ramp((96, 66, 104), (118, 78, 110), (148, 94, 114), (184, 116, 114), (222, 150, 118))
SEA = Ramp((26, 28, 58), (46, 44, 80), (84, 64, 102), (146, 92, 114), (216, 140, 112))
FIRE = Ramp((150, 84, 98), (206, 118, 100), (246, 168, 104), (255, 212, 138), (255, 244, 200))
CLIFF = Ramp((52, 40, 70), (92, 62, 84), (150, 98, 98), (212, 144, 108), (250, 198, 136))
SCRUB = Ramp((44, 44, 58), (72, 66, 66), (108, 92, 68), (160, 124, 76), (224, 172, 98))


# ── Sky ──────────────────────────────────────────────────────────────────────

@cached
def sky() -> pygame.Surface:
    """The evening sky, from the first dark down to the fire around the sinking sun."""
    pic = Picture(WIDTH, HORIZON + 2)
    shape = pic.shape
    y, x = grid(shape)
    down = y / HORIZON
    away = np.hypot((x - SUN[0]) / 1.9, (y - SUN[1]) * 1.25)
    strokes = 0.65 * noise(shape, (13, 230), "strokes") \
        + 0.35 * noise(shape, (4, 80), "wisps") - 0.5
    value = 0.02 + 0.8 * down ** 1.35 + 0.1 * np.exp(-(away / 170) ** 2) * down \
        - 0.1 * np.abs(x - SUN[0]) / WIDTH * down + 0.17 * strokes * (0.35 + down)
    pic.paint(np.ones(shape, bool), tones(value, SKY, steps=44))
    halo = np.round(np.clip(np.exp(-away / 62) * 1.15 + 0.04 * strokes, 0, 1) * 18) / 18
    pic.color = mix(pic.color, GLOW, 0.85 * halo)
    disc = np.hypot(x - SUN[0], y - SUN[1])
    pic.paint(disc < SUN_RADIUS, tones(0.95 - 0.55 * (disc / SUN_RADIUS) ** 3
                                       - 0.35 * np.clip((y - SUN[1]) / SUN_RADIUS, 0, 1), DISC,
                                       steps=12))
    return pic.surface()


@cached
def stars() -> list[tuple[int, int, float]]:
    """(x, y, phase of its twinkling) of the first stars, high up where it is dark."""
    dice = rng("stars")
    return [(int(x), int(y ** 1.6 * 120), float(phase) * math.tau)
            for x, y, phase in zip(dice.integers(0, WIDTH, 38), dice.random(38), dice.random(38))]


@cached
def far_shore() -> pygame.Surface:
    """Islands on the horizon, the farther the paler; hangs with its foot on the horizon."""
    pic = Picture(WIDTH, 44)
    shape = pic.shape
    y, x = grid(shape)
    columns = np.arange(WIDTH) + 0.5
    for number, (left, right, tall, haze) in enumerate((
            (380, 700, 25, 0.5), (120, 268, 13, 0.42), (430, 580, 15, 0.22))):
        t = np.clip((columns - left) / (right - left), 0, 1)
        ridge = fractal((1, WIDTH), (1, (right - left) / 5), "island", number, octaves=5)[0]
        rise = tall * np.sin(t * math.pi) ** 0.6 * (0.35 + 1.05 * ridge)
        hills = y > shape[0] - rise[None, :]
        folds = 9 * fractal(shape, (15, 17), "folds", number)
        warm = np.clip(1 - np.abs(x - SUN[0]) / 420, 0, 1)
        bright = 0.05 + 0.75 * light(folds, 0.6) - 0.25 + 0.28 * warm
        pic.paint(hills, mix(tones(bright, FAR_HILLS, steps=11), AIR, haze))
    return pic.surface()


# ── Sea ──────────────────────────────────────────────────────────────────────

class _Water(NamedTuple):
    """The waves as they are seen lying on the sea."""

    wave: Array                 # 0 to 1, how high the water stands
    slope: Array                # how far it leans towards us
    near: Array                 # 0 at the horizon, 1 at the lower edge


@cached
def _water() -> _Water:
    shape = HEIGHT - HORIZON, WIDTH
    y, x = grid(shape)
    near = y / shape[0]
    rows = np.cumsum(1 / (0.1 + 0.9 * near[:, 0]) ** 1.15)[:, None]
    aside = (x - WIDTH / 2) / (0.16 + 0.84 * near)
    wave = np.zeros(shape)
    for tall, wide, strength in ((7.5, 58, 0.5), (3.4, 21, 0.3), (1.7, 9, 0.2)):
        wave += strength * _knots(rows / tall, aside / wide + 0.35 * rows / tall, tall)
    slope = np.zeros(shape)
    slope[:-1] = wave[1:] - wave[:-1]
    return _Water(wave, slope, near)


def _knots(v: Array, u: Array, *seed: object) -> Array:
    """Smooth noise at any place (row, column) of an endless plane."""
    table = rng("water", *seed).random((64, 64)).astype(np.float32).ravel()
    v, u = np.broadcast_arrays(v.astype(np.float32), u.astype(np.float32))
    iv, iu = np.floor(v).astype(np.int32), np.floor(u).astype(np.int32)
    fv, fu = v - iv, u - iu
    fv, fu = fv * fv * (3 - 2 * fv), fu * fu * (3 - 2 * fu)
    left, right = iu & 63, iu + 1 & 63
    top, low = (iv & 63) << 6, (iv + 1 & 63) << 6
    upper = table.take(top + left) * (1 - fu) + table.take(top + right) * fu
    lower = table.take(low + left) * (1 - fu) + table.take(low + right) * fu
    return upper * (1 - fv) + lower * fv


def _fire(water: _Water) -> Array:
    """How strongly the sun burns on the water, by where a wave could throw it to us."""
    x = grid(water.wave.shape)[1]
    aside = np.abs(x - SUN[0]) / (SUN_RADIUS * 0.7 + 110 * water.near ** 0.8)
    return np.exp(-aside ** 1.7) * (1 - 0.62 * water.near)


_BURN = 0.76                        # how far the sun's road lifts a wave into the fire


@cached
def sea() -> pygame.Surface:
    """The wine-dark sea and the sun's road on it, broken by the waves."""
    water = _water()
    shape = water.wave.shape
    pic = Picture(shape[1], shape[0])
    y, x = grid(shape)
    rosy = np.exp(-((x - SUN[0]) / (190 + 260 * water.near)) ** 2)
    bright = 0.84 - 0.76 * water.near ** 0.32 + 0.16 * rosy * (1 - water.near) \
        + 2.0 * water.slope * (0.35 + water.near) + 0.16 * (water.wave - 0.5)
    pic.paint(np.ones(shape, bool), tones(bright, SEA, steps=20))
    road = _fire(water)
    burn = water.wave + _BURN * road
    lit = burn > 1.0
    pic.paint(lit, tones(0.2 + 0.75 * road + 0.9 * (burn - 1.0), FIRE, steps=9))
    return pic.surface()


# ── What moves ───────────────────────────────────────────────────────────────

class Glint(NamedTuple):
    """A wave that catches the sun now and then."""

    left: int
    y: int
    width: int
    phase: float


@cached
def glints() -> list[Glint]:
    """Waves beside the sun's road that are almost high enough to burn, where land hides none."""
    water = _water()
    road = _fire(water)
    burn = water.wave + _BURN * road
    ready = (burn > 0.93) & (burn <= 1.0) & (road > 0.12)
    for land, (left, top) in (headland(), foreground()):
        hidden = pygame.surfarray.array_alpha(land).T[HORIZON - top:] > 0
        ready[:, left:left + land.get_width()] &= ~hidden
    dice = rng("glints")
    rows, columns = np.nonzero(ready)
    result = []
    for i in dice.permutation(len(rows))[:GLINTS]:
        row, left = int(rows[i]), int(columns[i])
        run = ready[row, left:left + 11]
        width = len(run) if run.all() else int(run.argmin())
        result.append(Glint(left, HORIZON + row, width, float(dice.random()) * math.tau))
    return result


GLINTS = 46
_BANKS = ((92, 30), (58, 15), (118, 21), (46, 10), (74, 17))        # half width, height
CLOUDS = len(_BANKS)


@cached
def drifting_cloud(number: int) -> pygame.Surface:
    """One of the :data:`CLOUDS`, lit from below by the sun that is almost gone."""
    half, tall = _BANKS[number]
    return cloud(half, tall, CLOUD, "title", number, from_below=True).surface()


@cached
def ship() -> pygame.Surface:
    """A round merchantman far out under her square sail, on her way to somewhere else."""
    pic = Picture(40, 34)
    y, x = grid(pic.shape)
    hull = polygon(pic.shape, smooth([(4, 21), (10, 25), (28, 25), (34, 20), (37, 14), (36, 21),
                                      (31, 29), (22, 31), (10, 30), (5, 26)]))
    mast = np.abs(x - 19.5) < 0.8
    pic.paint(mast & (y > 2) & (y < 26), CLOUD.deep)
    sail = polygon(pic.shape, smooth([(8, 5), (20, 4), (32, 5), (33, 12), (31, 20), (20, 21.5),
                                      (9, 20), (6, 12)]))
    seams = np.abs(x % 6 - 3) < 0.6
    pic.paint(sail, tones(0.86 - 0.022 * (x - 6) - 0.10 * seams, CLOUD, steps=9))
    pic.paint((np.abs(y - 4.5) < 0.6) & (x > 6) & (x < 34), CLOUD.deep)
    pic.paint(hull, tones(0.34 - 0.016 * (y - 20) * 2, CLOUD, steps=7, shape=pic.shape))
    pic.paint(hull & (y < 25.5) & (x < 20), CLOUD[3], 0.4)
    return pic.surface()


_GULL = (                           # wings up, level, down
    ("ll.......ll", ".ddl...ldd.", "...ddddd...", ".....d.....", "..........."),
    ("...........", "lll.....lll", ".dddlllddd.", "....ddd....", "..........."),
    ("...........", "...........", "...lldll...", ".dddddddd..", "dd.......dd"),
)


@cached
def gull(beat: int) -> pygame.Surface:
    """A gull going home: wings up, level (gliding) or down."""
    return from_grid(_GULL[beat], {"l": (222, 158, 132), "d": (58, 44, 78)})


# ── The cape and the temple ──────────────────────────────────────────────────

_CAPE = 596                                     # left edge of the cape's picture
_SHORE_X = (0, 14, 60, 130, 230, 364)           # where the rock meets the water
_SHORE_Y = (384, 388, 404, 426, 452, 486)
_EDGE_X = (6, 12, 22, 34, 48, 66, 84, 110, 180, 364)      # the outline of the cape above
_EDGE_Y = (386, 366, 330, 312, 276, 252, 236, 231, 226, 217)


@cached
def headland() -> tuple[pygame.Surface, tuple[int, int]]:
    """The cape of the temple, its cliff in the last light; with where it goes on the canvas."""
    top = 96
    pic = Picture(WIDTH - _CAPE, HEIGHT - top)
    rock = np.s_[110:400]                       # rows with rock in them
    shape = pic.shape
    y, x = grid(shape)
    y = y + top
    columns = np.arange(shape[1]) + 0.5
    steep = np.clip((90 - columns) / 60, 0, 1)
    edge = np.interp(columns, _EDGE_X, _EDGE_Y) + 5 * (fractal(
        (1, shape[1]), (1, 13), "cape", octaves=3)[0] - 0.5)
    edge += 26 * steep * (np.round(3 * noise((1, shape[1]), (1, 7), "notches")[0]) / 3 - 0.5)
    shore = np.interp(columns, _SHORE_X, _SHORE_Y) + 13 * (fractal(
        (1, shape[1]), (1, 30), "bay")[0] - 0.5)
    under, above = y - edge[None, :], shore[None, :] - y
    land = (under > 0) & (above > 0) & (x > _EDGE_X[0])

    _mirrored_cliff(pic, above, x)
    bright = np.zeros(shape)
    bright[rock] = 1.25 * (crag(bright[rock].shape, 46, "cape") - 0.5) + 0.5
    bright += 0.26 - 0.6 * (x / shape[1]) ** 0.7 - 0.14 * np.clip(under / 220, 0, 1) \
        + 0.22 * np.exp(-(x - np.interp(y, _EDGE_Y[::-1], _EDGE_X[::-1])) / 26) \
        - 0.24 * np.clip(1 - above / 14, 0, 1)
    pic.paint(land, mix(tones(bright, CLIFF, steps=13), AIR, 0.08))
    _growth(pic, land, under, x)
    _surf(pic, shore - top)

    small = _temple()
    pic.stamp(small, 112, round(edge[210]) - top - small.shape[0] + 12)
    for cx, tall in ((88, 40), (98, 30), (322, 47), (336, 37), (352, 52)):
        _cypress(pic, cx, edge[cx] - top + 4, tall)
    _brush_on_edge(pic, edge - top)
    return pic.surface(), (_CAPE, top)


def _surf(pic: Picture, shore: Array) -> None:
    """Fallen rocks at the foot of the cliff and the white water around them."""
    dice = rng("surf")
    shape = pic.shape
    y, x = grid(shape)
    for _ in range(22):
        cx = dice.uniform(4, shape[1])
        size = dice.uniform(4, 13) * (0.55 + 0.6 * cx / shape[1])
        foot = shore[min(int(cx), len(shore) - 1)] + dice.uniform(-1, 9) * (0.3 + cx / shape[1])
        part, left, top = pic.cut(cx - 1.4 * size, foot - size, 2.8 * size, 1.3 * size)
        rock = dome(part.shape, cx - left, foot - top, 1.2 * size, 0.8 * size, 0.9 * size) \
            + 0.35 * size * (noise(part.shape, 0.5 * size, "rock", cx) - 0.4)
        low = grid(part.shape)[0]
        tone = 0.62 - 0.4 * cx / shape[1]
        part.paint((rock > 0.3 * size) & (low < foot - top + 1),
                   tones(light(rock, 1.1) - 0.72 + tone, CLIFF, steps=9))
        part.paint(np.abs(low - foot + top - 1) + 0.12 * np.abs(grid(part.shape)[1] - cx + left)
                   < 1.4 + 0.6 * noise(part.shape, 3, "spray", cx), (222, 168, 150), 0.7)
        pic.put(part, left, top)
    lace = noise(shape, (4, 9), "lace")
    drift = y - shore[None, :] - 4 * noise((1, shape[1]), (1, 13), "swash")
    pic.paint((np.abs(drift) < 3.4 * lace - 1) & (x > 6), (216, 160, 148), 0.62)
    far = y - shore[None, :] - 9 - 5 * noise((1, shape[1]), (1, 21), "backwash")
    pic.paint((np.abs(far) < 2.6 * lace - 1.2) & (x > 10), (150, 110, 130), 0.5)


def _mirrored_cliff(pic: Picture, above: Array, x: Array) -> None:
    """The dark cliff in the water at its foot."""
    wave = fractal(pic.shape, (3, 26), "mirror")
    deep = np.clip(1 + above / (70 + 60 * wave), 0, 1)
    pic.alpha = np.where((above <= 0) & (x > 4 + 10 * wave), np.round(0.62 * deep * 8) / 8, 0)
    pic.color[:] = (38, 32, 60)


def _growth(pic: Picture, land: Array, under: Array, x: Array) -> None:
    """Dry grass on the back of the cape, hanging over the edge and holding on in the ledges."""
    shape = pic.shape
    hang = 5 + 26 * fractal(shape, (30, 16), "hang") ** 2 * np.clip((x - 40) / 60, 0, 1)
    ledges = (fractal(shape, (9, 24), "tufts") > 0.72) & (under < 150)
    where = land & ((under < hang) | ledges)
    tint = 0.62 - 0.36 * (x / shape[1]) ** 0.8 - 0.012 * np.minimum(under, 26)
    pic.paint(where, mix(tones(tint, SCRUB, speckle(shape, "scrub", stretch=(3, 1)), 0.2, steps=9),
                         AIR, 0.08))


def _brush_on_edge(pic: Picture, edge: Array) -> None:
    """Low bushes along the top, their left side in the sun."""
    dice = rng("cape bushes")
    for _ in range(22):
        cx = dice.uniform(66, pic.shape[1])
        size = dice.uniform(3.5, 8)
        foot = edge[min(int(cx), len(edge) - 1)] + dice.uniform(1, 5)
        part, left, top = pic.cut(cx - 1.6 * size, foot - 1.4 * size, 3.2 * size, 1.6 * size)
        bush = dome(part.shape, cx - left, foot - top, 1.4 * size, size, size) \
            + 2.4 * noise(part.shape, 2.4, "bush", cx)
        part.paint((bush > 2.5) & (grid(part.shape)[0] < foot - top),
                   tones(light(bush, 0.8) - 0.28, SCRUB, steps=8))
        pic.put(part, left, top)


def _cypress(pic: Picture, x: float, foot: float, tall: float) -> None:
    """A cypress against the sky, one edge burning."""
    part, left, top = pic.cut(x - 8, foot - tall - 2, 17, tall + 3)
    y, px = grid(part.shape)
    up = (foot - top - y) / tall
    wide = tall * 0.12 * np.sqrt(np.clip(up * 6, 0, 1) * np.clip(1.05 - up, 0, 1)) \
        * (0.8 + 0.5 * noise(part.shape, 3, "cypress", x))
    aside = (px - (x - left)) / np.maximum(wide, 0.1)
    grain = speckle(part.shape, "cypress", x, stretch=(4, 1))
    part.paint((np.abs(aside) < 1) & (up > 0) & (up < 1),
               tones(0.2 - 0.34 * aside, SCRUB, grain, 0.14, steps=8))
    pic.put(part, left, top)


STONE = Ramp((86, 62, 98), (136, 96, 116), (206, 150, 126), (246, 202, 148), (255, 232, 188))
TILES = Ramp((64, 40, 62), (98, 56, 70), (140, 76, 74), (188, 104, 82), (230, 146, 100))
PAINTED_BLUE = Ramp((42, 42, 78), (58, 62, 100), (78, 88, 124), (110, 116, 140), (150, 148, 158))
LAMP = (255, 202, 116)


def _temple() -> Picture:
    """Athena's temple from its corner: the front with its painted gable in the sun, the long
    colonnade in the blue shade."""
    pic = Picture(230, 128)
    shape = pic.shape
    y, x = grid(shape)
    corner, base, eye = 94, 120, 190            # the near corner; the horizon lies below

    def at(front: float, side: float, up: float) -> tuple[float, float]:
        """A point so far along the front (to the left) and the long side (to the right)."""
        far = 1 / (1 + 0.05 * front + 0.10 * side)
        return corner + (-80 * front + 122 * side) * far, eye - (eye - base + up) * far

    def face(points: Sequence[tuple[float, float, float]]) -> Array:
        return polygon(shape, [at(*spot) for spot in points])

    def front(left: float, right: float, low: float, high: float, side: float = 0.0) -> Array:
        return face(((left, side, low), (right, side, low),
                     (right, side, high), (left, side, high)))

    def flank(near: float, far: float, low: float, high: float, inset: float = 0.0) -> Array:
        return face(((inset, near, low), (inset, far, low),
                     (inset, far, high), (inset, near, high)))

    for step in range(3):
        out, low = 0.045 - 0.015 * step, 3 * step
        pic.paint(front(-out, 1 + out, low, low + 3), STONE.light)
        pic.paint(front(-out, 1 + out, low + 2.2, low + 3), STONE.glow)
        pic.paint(flank(-out, 1 + out, low, low + 3), STONE.dark)
        pic.paint(flank(-out, 1 + out, low + 2.2, low + 3), mix(STONE.dark, STONE.mid, 0.5))
    foot, head, beam, frieze_top, eaves = 9, 58, 65, 73, 77

    pic.paint(front(0.0, 1.0, foot, head + 1), (70, 46, 72))                # the porch
    glow = np.hypot((x - at(0.5, 0, 0)[0]) / 13, (y - at(0.5, 0, 26)[1]) / 26)
    pic.paint(front(0.06, 0.94, foot, head), (118, 68, 78), 0.6)
    pic.paint(front(0.41, 0.59, foot, 45), mix(LAMP, (170, 88, 74), np.clip(glow, 0, 1)))
    pic.paint(flank(0.0, 1.0, foot, head + 1), (44, 36, 66))                # behind the long side
    pic.paint(flank(0.0, 1.0, foot, head + 1, 0.16), (62, 48, 80))
    pic.paint(flank(0.0, 1.0, foot, 20, 0.16), (84, 48, 74))

    def column(front_at: float, side_at: float, tone: float, steep: float) -> None:
        (cx, low), (_, high) = at(front_at, side_at, foot), at(front_at, side_at, head)
        up = np.clip((low - y) / (low - high), 0, 1)
        wide = (3.6 - 0.9 * up) * (1 - 0.1 * side_at)
        aside = (x - cx) / wide
        flute = 0.05 * (np.abs(aside * 3 % 1 - 0.5) < 0.22)
        pic.paint((np.abs(aside) < 1) & (y < low + 0.5) & (y > high),
                  tones(tone - steep * aside - flute, STONE, steps=11))
        for lift, half in ((0, 4.9), (1.6, 4.3)):
            cap = (np.abs(x - cx) < half * (1 - 0.1 * side_at)) & (np.abs(y - high - lift) < 1)
            pic.paint(cap, tones(tone + 0.12 - steep * 0.6 * (x - cx) / half, STONE, steps=9))

    for i in range(9, 0, -1):
        column(0.0, i / 9 * 0.985, 0.27, 0.2)
    for i in range(5, -1, -1):
        column(0.03 + 0.94 * i / 5, 0.0, 0.72, 0.36)

    # Beam and painted frieze
    pic.paint(front(-0.01, 1.01, head, beam), STONE.light)
    pic.paint(flank(-0.01, 1.0, head, beam), STONE.dark)
    pic.paint(front(-0.01, 1.01, beam, frieze_top), (222, 158, 122))
    pic.paint(flank(-0.01, 1.0, beam, frieze_top), (120, 82, 104))
    for i in range(11):
        pic.paint(front(i / 11 + 0.022, i / 11 + 0.064, beam, frieze_top), PAINTED_BLUE[3])
    for i in range(17):
        pic.paint(flank(i / 17 + 0.012, i / 17 + 0.036, beam, frieze_top), PAINTED_BLUE.dark)
    pic.paint(front(-0.03, 1.03, frieze_top, eaves), STONE.glow)
    pic.paint(flank(-0.03, 1.02, frieze_top, eaves), STONE.mid)
    pic.paint(front(-0.03, 1.03, frieze_top, frieze_top + 1.1), (190, 92, 82))

    # Roof and gable
    peak = 106
    slope = face(((-0.05, -0.02, eaves), (-0.05, 1.03, eaves),
                  (0.5, 1.03, peak), (0.5, -0.02, peak)))
    down = np.clip((y - at(0.5, 0.5, peak)[1]) / 30, 0, 1)
    rows = np.sin((x + 0.55 * y) * 1.26) * 0.10 + 0.08 * (noise(shape, (5, 7), "tiles") - 0.5)
    pic.paint(slope, tones(0.36 - 0.12 * down + rows, TILES, steps=9))
    pic.paint(face(((-0.05, 0, eaves), (1.05, 0, eaves), (0.5, 0, peak + 2))), STONE.glow)
    for right, blue in ((0.05, PAINTED_BLUE.mid), (0.5, PAINTED_BLUE.light)):   # the sunny half
        pic.paint(face(((right, 0, eaves + 2), (0.95, 0, eaves + 2), (0.5, 0, peak - 4))), blue)
    owl = at(0.5, 0, eaves + 8)
    pic.paint(np.hypot((x - owl[0]) / 3.2, (y - owl[1]) / 5) < 1, (250, 206, 126))
    for aside in (0.26, 0.74):
        spot = at(aside, 0, eaves + 5)
        pic.paint(np.hypot((x - spot[0]) / 7, (y - spot[1]) / 1.4) < 1, (226, 172, 104))
    ridge = distance(shape, [at(0.5, 0, peak + 1), at(0.5, 1.03, peak + 1)])
    pic.paint(ridge < 1.1, TILES.glow)
    for place, tall in (((0.5, 0, peak + 1), 8), ((1.05, 0, eaves), 6), ((-0.05, 0, eaves), 6),
                        ((0.5, 1.03, peak), 6)):
        px, py = at(*place)
        crest = np.hypot((x - px) / (0.46 * tall), (y - py + 0.4 * tall) / (0.62 * tall)) < 1
        pic.paint(crest, tones(0.85 - 0.12 * (x - px), STONE, steps=7))
    return pic


# ── The near rock, the olive and the boy ─────────────────────────────────────

NEAR_ROCK = Ramp((26, 22, 42), (46, 36, 56), (78, 56, 70), (136, 88, 82), (232, 158, 104))
GRASS = Ramp((30, 30, 42), (54, 50, 54), (92, 80, 60), (156, 124, 72), (238, 186, 104))
DUSK_LEAF = Ramp((24, 26, 40), (40, 46, 54), (68, 74, 66), (112, 106, 78), (190, 150, 96))
DUSK_BARK = Ramp((28, 22, 40), (52, 40, 56), (88, 66, 70), (138, 98, 82), (222, 152, 104))
RIM = (255, 196, 118)

ROOTS = 64                                      # the olive's roots begin this high
_LEDGE_X = (0, 60, 130, 190, 226, 250, 286, 293, 306, 326, 344)
_LEDGE_Y = (384, 376, 380, 392, 403, 408, 411, 424, 464, 504, 545)


@cached
def foreground() -> tuple[pygame.Surface, tuple[int, int]]:
    """The rock we stand on, with the old olive and the boy; with where it goes."""
    top, width = 62, 352
    pic = Picture(width, HEIGHT - top)
    shape = pic.shape
    columns = np.arange(width) + 0.5
    ledge = np.interp(columns, _LEDGE_X, _LEDGE_Y) - top + 5 * (fractal(
        (1, width), (1, 17), "ledge")[0] - 0.5)

    tree, left = _against_the_light(olive_tree(11, 10, 2)), -72
    foot = round(ledge[70])
    under = np.clip(np.arange(tree.shape[1]) + left, 70, width - 1)
    _bend_roots(tree, ledge[under] - foot + np.clip((under - 90) / 4, 0, 8))
    pic.stamp(tree, left, foot - tree.shape[0] + 9)
    _near_rock(pic, ledge)
    _tall_grass(pic, ledge)
    return pic.surface(), (0, top)


def _bend_roots(tree: Picture, falls: Array) -> None:
    """Let the roots follow the ground, which ``falls`` so many pixels below each column."""
    height, width = tree.shape
    y, x = np.mgrid[:height, :width]
    low = np.clip((y - height + ROOTS) / ROOTS, 0, 1)
    source = np.clip(np.round(y - low * np.maximum(falls, 0)).astype(int), 0, height - 1)
    tree.color, tree.alpha = tree.color[source, x], tree.alpha[source, x]


def _against_the_light(sprite: pygame.Surface) -> Picture:
    """A tree in the evening: dark towards us, its right edges burning in the low sun."""
    pic = picture_of(sprite)
    y, x = grid(pic.shape)
    height, width = pic.shape
    value = pic.color @ (0.0033, 0.0044, 0.0014)                # its own light and shade
    green = pic.color[..., 1] >= pic.color[..., 0]
    solid = pic.mask
    beyond = np.zeros_like(solid)
    beyond[:, :-2] = solid[:, 2:]
    beyond[1:, :-1] |= solid[:-1, 1:]
    open_ = solid & ~beyond
    aside = np.clip((x - 0.3 * width) / (0.6 * width), 0, 1)
    low = np.clip(y / height, 0, 1)
    bright = 0.46 * value + 0.18 * aside - 0.10
    leaves, bark = tones(bright, DUSK_LEAF, steps=11), tones(bright, DUSK_BARK, steps=11)
    pic.color = np.where(green[..., None], leaves, bark)
    pic.color = mix(pic.color, RIM, open_ * np.round((0.2 + 0.7 * aside) * (0.6 + low) * 4) / 5)
    return pic


def _near_rock(pic: Picture, ledge: Array) -> None:
    """The outcrop itself: bare rock in its own shade, dry grass on top."""
    shape = pic.shape
    y, x = grid(shape)
    under = y - ledge[None, :]
    rows = np.s_[int(ledge.min()) - 1:]
    bright = np.zeros(shape)
    bright[rows] = crag(bright[rows].shape, 58, "near")[:, ::-1]       # lit from the right
    bright = 0.24 + 0.7 * (bright - 0.5) + 0.34 * np.clip((x - 210) / 110, 0, 1) \
        - 0.12 * np.clip(under / 120, 0, 1)
    pic.paint(under > 0, tones(bright, NEAR_ROCK, steps=12))
    soil = under < 7 + 16 * fractal(shape, (40, 22), "soil")
    pic.paint((under > 0) & soil & (x < 240 + 12 * noise(shape, 5, "bare")),
              tones(0.42 + 0.16 * x / shape[1] - 0.02 * under, GRASS,
                    speckle(shape, "sward", stretch=(4, 1)), 0.22, steps=9))


def _tall_grass(pic: Picture, ledge: Array) -> None:
    """Dry grass along the edge, bent by the wind from the sea, its tips on fire."""
    dice = rng("title grass")
    x = (dice.uniform(0, 246, (46, 1)) + dice.normal(0, 4.5, (46, 13))).ravel()
    x = dice.permutation(x[(x > 0) & (x < 250)])
    foot = ledge[x.astype(int)] + dice.uniform(0, 8, len(x))
    tall = dice.gamma(9, 1.5, len(x))
    lean, bend = dice.normal(-0.1, 0.2, len(x)), dice.uniform(-0.55, 0.1, len(x))
    tone = 0.1 + 0.34 * x / 250 + dice.normal(0, 0.09, len(x))
    for up in np.linspace(0, 1, 26):
        rows = (foot - up * tall).astype(int)
        columns = (x + tall * up * (lean + bend * up)).astype(int)
        inside = (columns >= 0) & (columns < pic.shape[1])
        color = tones(tone + up ** 2 * (0.25 + 0.35 * x / 250), GRASS)
        pic.color[rows[inside], columns[inside]] = color[inside]
        pic.alpha[rows[inside], columns[inside]] = 1


# The boy, painted facing left in the light from the left, then turned round
_SEAT = Space(76, 100)
_SEAT_UP = 34                                   # how high the rock is that he sits on
BOY = (243, 348)                                # where his picture goes
BOY_FRAMES = 4


@cached
def boy(frame: int = 0) -> pygame.Surface:
    """Kallinos on the edge of the rock with his branch, looking out to sea.

    We see him from behind; the ends of his headband move in the wind (``BOY_FRAMES``).
    """
    look = PLAYER_LOOK
    model = Model(_SEAT)
    form = _SEAT.form
    skin, cloth, hair = skin_tones(look.skin), cloth_tones(look.tunic), hair_tones(look.hair)

    def leg(aside: float, dim: float) -> None:
        shin = form(((-13 + aside, 37, 4.6), (-15 + aside, 27, 4), (-15.5 + aside, 17, 2.7)))
        foot = form(((-15 + aside, 15, 2.6), (-21 + aside, 12.5, 1.9)))
        model.lay(np.maximum(shin, foot), skin, dim=dim, steps=6)
        model.lay(form(((6 + aside, 38, 7), (-12 + aside, 38.5, 5))), skin, dim=dim, steps=6)

    leg(-4, 0.2)
    model.lay(form(((-2, 58, 4), (-9, 51, 3), (-15, 54, 2.6))), skin, dim=0.16, steps=6)
    branch = form(((-13, 35, 2), (-16, 52, 2), (-17.5, 70, 1.8), (-22, 88, 1.1)),
                  ((-17, 66, 1.4), (-12, 78, 0.9)))
    model.lay(branch, OLIVE_BARK, steps=5)
    leg(0, 0.02)
    model.lay(form(((8, 40, 9), (-5, 40.5, 6.6))), cloth, relief=0.7, steps=6)
    back = form(((8, 41, 8.6), (7, 52, 7.6), (4, 60, 7.4)), ((9, 60, 4.6), (-1, 61, 4.4)))
    model.lay(back, skin, steps=6)
    y, x = grid(_SEAT.shape)
    folds = 0.7 * np.sin(0.9 * x + 0.16 * y)
    tunic = (back > 0.5) & (x + 0.8 * y > 68)
    model.lay(back + folds, cloth, where=tunic, shadow=0.0, steps=6)
    model.lay(form(((0, 47.5, 1.4), (9, 45.6, 1.5), (15, 47, 1.3))), cloth_tones(look.belt),
              steps=4, shadow=0.2)
    model.lay(form(((10, 60, 4.2), (17, 50, 3.3), (17.5, 38, 2.4), (14, 35.5, 2.4))), skin,
              dim=0.04, steps=6)
    model.lay(form(((-14.5, 54.5, 2.8), (-16.5, 53.5, 2.6))), skin, steps=5)

    model.lay(form(((3, 62, 3.6), (1, 68, 3.6))), skin, dim=0.16, steps=5)
    model.lay(form(((-1, 73, 8), (-3, 70.5, 6.4)), ((-9, 72, 1.8),)), skin, steps=6)
    wave = math.sin(frame / BOY_FRAMES * math.tau)
    red = cloth_tones(look.headband)
    for drop, dim in ((4.5, 0.12), (0, 0.0)):
        tail = form(((9, 73, 1.6), (15, 72 - drop + wave, 1.8),
                     (22, 71 - 1.4 * drop - 1.6 * wave, 0.9)))
        model.lay(tail, red, dim=dim, steps=4, shadow=0)
    locks = [((2 + 6 * math.cos(turn), 76 + 6 * math.sin(turn), 4.2),
              (2 + 11 * math.cos(turn + 0.2), 76 + 10.6 * math.sin(turn + 0.2), 2.2),
              (2 + tip * math.cos(turn + 0.5), 76 + tip * math.sin(turn + 0.5), 0.9))
             for turn, tip in ((-1.35, 12), (-0.8, 14), (-0.2, 13), (0.35, 14.4), (0.9, 13),
                               (1.4, 14), (1.95, 12.6), (2.4, 12))]
    mop = form(((2, 75.5, 9), (1, 77.5, 8.4)), *locks)
    model.lay(mop, hair, texture=0.3 * (noise(_SEAT.shape, 2.8, "boy hair") - 0.5), steps=6)
    band = distance(_SEAT.shape, [_SEAT.at(*spot) for spot in ((-9, 76.5), (0, 75), (10, 73.5))])
    model.lay(2 - band, red, where=band < 1.4, steps=4, shadow=0)
    contour(model.pic)
    _dusk(model.pic)
    leaves = Leaves(_SEAT.shape, "boy branch")
    dice = leaves.rng
    for (x0, up0), (x1, up1), count in (((-17, 68), (-22, 90), 13), ((-16, 70), (-11, 80), 7)):
        t = np.linspace(0, 1, count)
        fx, fy = _SEAT.at(x0 + (x1 - x0) * t, up0 + (up1 - up0) * t)
        lean = np.where(np.arange(count) % 2, 0.8, -0.8) + dice.normal(0, 0.2, count)
        lean[-1] = 0
        leaves.put("oval", 6.4, fx, fy, lean + math.atan2(up0 - up1, x1 - x0),
                   np.linspace(0.5, 0.85, count) + dice.normal(0, 0.1, count), relief=0.3)
    leaves.onto(model.pic, DUSK_LEAF, shade=0.2)
    return pygame.transform.flip(model.pic.surface(), True, False)


def _dusk(pic: Picture) -> None:
    """What is lit by the last sun from the left: dark towards us, the edge to it burning."""
    solid = pic.mask
    beyond = np.zeros_like(solid)
    beyond[:, 1:] = solid[:, :-1]
    beyond[1:, 1:] &= solid[:-1, 1:] | solid[:-1, :-1]
    edge = solid & ~beyond
    inner = np.zeros_like(solid)
    inner[:, 1:] = edge[:, :-1]
    grey = pic.color.mean(axis=2, keepdims=True)
    pic.color = mix(pic.color, grey, 0.2) * (0.72, 0.60, 0.60) + (6, 3, 20)
    pic.color = mix(pic.color, RIM, 0.75 * edge + 0.3 * (inner & solid & ~edge))
