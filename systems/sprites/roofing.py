"""Roofs seen from above and in front: fired tiles laid in the Greek way, and reed thatch.

Everything here is on the single pixel grid (see ``paint``). A roof slope is a :class:`Slope`:
two bent lines, the upper and the lower edge, with one height each per column of pixels, so
that old roofs can sag. Big flat *pan tiles* lie side by side, and a narrow half-round *cover
tile* closes the gap between every two of them; at the eave the covers end in small painted
*antefixes*.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from systems.sprites import joinery
from systems.sprites.masonry import FIELDSTONES
from systems.sprites.paint import (
    Array, Picture, Shape, dome, fractal, grid, light, mix, noise, polygon, rng, speckle, tones,
)
from systems.sprites.palette import Ramp

# One clay, fired hotter or cooler in every batch
TILE_RED = Ramp((80, 48, 48), (118, 73, 60), (156, 99, 77), (187, 131, 101), (216, 170, 134))
TILE_BUFF = Ramp((84, 56, 52), (128, 88, 70), (169, 121, 93), (198, 152, 118), (222, 185, 149))
TILE_DARK = Ramp((70, 42, 46), (106, 64, 56), (144, 87, 70), (174, 116, 91), (202, 150, 118))
LICHEN = (168, 164, 116)
THATCH = Ramp((74, 58, 48), (112, 92, 68), (150, 128, 92), (182, 162, 120), (212, 196, 152))
UNDERLAY = (82, 56, 50)             # the clay bed under a slipped tile

PITCH = 15                          # px from cover tile to cover tile
COVER = 3.1                         # half the width of a cover tile

Point = tuple[float, float]


@dataclass
class Slope:
    """A roof surface between two bent lines, given as a y for every column of the picture."""

    top: Array
    foot: Array
    left: int
    right: int
    courses: float                  # rows of tiles from top to foot
    away: bool = False              # the side that falls away from us

    @property
    def seams(self) -> tuple[float, float]:
        """The x of the first cover tile, and px from one to the next: one lies on each verge."""
        span = self.right - self.left - 2 * COVER
        return self.left + COVER, span / max(1, round(span / PITCH))

    def place(self, shape: tuple[int, int]) -> tuple[Array, Array]:
        """Per pixel, how far down the slope it lies (0 to 1), and whether it is on it."""
        y, x = grid(shape)
        down = (y - self.top[None, :]) / np.maximum(self.foot - self.top, 1)[None, :]
        return down, (down >= 0) & (down < 1) & (x > self.left) & (x < self.right)


def tile_slope(pic: Picture, slope: Slope, *seed: object, bright: float = 0.0,
               slipped: float = 0.035, vent: tuple[int, int] | None = None) -> None:
    """Cover a slope with pan and cover tiles; ``vent`` is an (x, y) that is sooty."""
    shape = pic.shape
    dice = rng("tiles", *seed)
    down, where = slope.place(shape)
    if slope.away:
        down = 1 - down
    _, x = grid(shape)
    run = (slope.foot - slope.top)[None, :] / slope.courses         # px one course is high
    v = np.clip(down, 0, 1) * slope.courses
    first, pitch = slope.seams
    u = np.maximum(x - first, -pitch) / pitch + 1 + 0.05 * (noise(shape, 21, "lean", *seed) - 0.5)
    u = np.clip(u, 0, (slope.right - first) / pitch + 2)
    size = int(slope.courses) + 4, int((slope.right - slope.left) / pitch) + 6
    color, row = _tiles(shape, u, v, pitch, run, size, dice, *seed, bright=bright,
                        slipped=slipped, away=slope.away)
    ragged = (1.8 * dice.random((2, size[0])))[:, np.clip(row, 0, size[0] - 1)]
    where &= (x > slope.left + ragged[0]) & (x < slope.right - ragged[1])
    if vent:
        soot = np.clip(1 - np.hypot((x - vent[0]) / 20, (grid(shape)[0] - vent[1]) / 15), 0, 1)
        color = mix(color, (58, 44, 48), 0.62 * soot * (0.6 + 0.4 * noise(shape, 5, "soot")))
    pic.paint(where, color)


def tile_facet(pic: Picture, corner: Point, along: Point, down: Point, *seed: object,
               courses: float = 6, bright: float = 0.0, slipped: float = 0.02,
               within: Sequence[Point] | None = None) -> None:
    """Tiles on a roof side that is not turned to us, like both sides of a gable end.

    The side starts at the far end of the ridge (``corner``); ``along`` leads to its near
    end, ``down`` to its eave. ``within`` cuts it to a polygon, for the sides of a hipped roof.
    """
    ends = [corner, (corner[0] + along[0], corner[1] + along[1])]
    ends += [(x + down[0], y + down[1]) for x, y in ends]
    left, top = min(x for x, _ in ends), min(y for _, y in ends)
    whole, (pic, cut_x, cut_y) = pic, pic.cut(left - 1, top - 1, max(x for x, _ in ends) - left + 2,
                                              max(y for _, y in ends) - top + 2)
    y, x = grid(pic.shape)
    x, y = x + cut_x - corner[0], y + cut_y - corner[1]
    area = along[0] * down[1] - along[1] * down[0]
    far = (x * down[1] - y * down[0]) / area
    low = (y * along[0] - x * along[1]) / area
    where = (far > 0) & (far < 1) & (low > 0) & (low < 1)
    if within:
        where &= polygon(pic.shape, [(px - cut_x, py - cut_y) for px, py in within])
    length = np.hypot(*along)
    columns = max(1, round((length - 2 * COVER) / PITCH))
    pitch = abs(area) / np.hypot(*down) / columns                   # px across the cover tiles
    run = np.full((1, pic.shape[1]), np.hypot(*down) / courses)
    size = int(courses) + 4, columns + 6
    margin = COVER / length
    u = np.clip((far - margin) / (1 - 2 * margin) * columns, -1, columns + 1) + 1
    color, _ = _tiles(pic.shape, u, np.clip(low, 0, 1) * courses, pitch, run, size,
                      rng("facet", *seed), *seed, bright=bright, slipped=slipped)
    pic.paint(where, color)
    whole.put(pic, cut_x, cut_y)


def _tiles(shape: Shape, u: Array, v: Array, pitch: float, run: Array, size: tuple[int, int],
           dice: np.random.Generator, *seed: object, bright: float, slipped: float,
           away: bool = False) -> tuple[Array, Array]:
    """The colors of a tiled surface, and the row of the cover tile at each pixel.

    ``u`` counts tiles across the slope (cover tiles lie on whole numbers), ``v`` courses
    down it; ``pitch`` and ``run`` are how many px one of them measures.
    """
    rows, columns = size
    down = v / max(rows - 4, 1)
    column = np.floor(u).astype(int)
    v_pan = v + 1 + (0.26 * (dice.random(columns) - 0.5))[column]
    row = np.floor(v_pan).astype(int)
    into = (v_pan - row) * run                                      # px below the tile's top
    slip = np.where(dice.random((rows, columns)) < slipped,
                    2 + 4 * dice.random((rows, columns)), 0)
    slip[:2] = 0
    covered = (into < slip[np.maximum(row - 1, 0), column]) & (row > 1)     # slid over us
    gap = ~covered & (into < slip[row, column])
    tile_row = np.where(covered, row - 1, row)
    into = np.where(covered, into + run, into)

    seam = np.round(u).astype(int)
    beside = (u - seam) * pitch + (0.9 * (dice.random((rows, columns)) - 0.5))[
        np.clip(np.floor(v).astype(int) + 1, 0, rows - 1), seam]
    v_cover = v + 1 + (0.5 * dice.random(columns))[seam]
    cover_row = np.floor(v_cover).astype(int)
    cover_into = (v_cover - cover_row) * run
    is_cover = np.abs(beside) < COVER

    lift = 0.13
    pan = 1.0 + lift * into + 0.5 * np.clip(np.abs((u - column) - 0.5) * 2 - 0.55, 0, 1)
    cover = 2.0 + lift * cover_into + np.sqrt(np.clip(COVER ** 2 - beside ** 2, 0, None))
    height = np.where(is_cover, cover, pan) + 0.7 * fractal(shape, 5, "worn", *seed, octaves=2)

    ident = np.where(is_cover, cover_row * 131 + seam * 7 + 5, tile_row * 57 + column * 13)
    character = rng("batch", *seed).random((997, 2))
    tone, kind = character[ident % 997, 0], character[ident % 997, 1]
    value = light(height) - 0.16 + bright + 0.13 * (tone - 0.5)
    value += 0.22 * (fractal(shape, 30, "weather", *seed) - 0.5) - 0.10 * (down - 0.5)
    # The lip of every tile catches the sun, the next one lies in its shade
    lip = np.where(is_cover, cover_into, into)
    if not away:
        value += 0.10 * (lip > run - 1.6) - 0.24 * (lip < 1.2) - 0.08 * (lip < 2.4)
    else:
        value -= 0.14 * (lip < 1.0)
    value -= 0.20 * (~is_cover & (beside > 0) & (beside < COVER + 1.4))
    grain = speckle(shape, "clay", *seed, stretch=(2, 1))
    color = tones(value, TILE_RED, grain, 0.055)
    color = np.where((kind < 0.24)[..., None], tones(value, TILE_BUFF, grain, 0.055), color)
    color = np.where((kind > 0.86)[..., None], tones(value, TILE_DARK, grain, 0.055), color)
    color = np.where((gap & ~is_cover)[..., None], UNDERLAY, color)
    # Lichen grows in rounds where the rain stays, thickest near the lips
    spots = fractal(shape, 8, "lichen", *seed) + 0.28 * fractal(shape, 44, "damp", *seed)
    color = mix(color, mix(LICHEN, color, 0.45), np.clip((spots - 0.80) * 14, 0, 0.75))
    return color, cover_row


def hipped_roof(pic: Picture, left: float, right: float, edge: Array, depth: float, rise: float,
                *seed: object) -> Point:
    """A steep roof with four sides that meet in one point; returns that point.

    ``edge`` is its eave (a y per column), ``depth`` how far the roof reaches back and
    ``rise`` how high it is, both in px.
    """
    middle, half = (left + right) / 2, (right - left) / 2
    low = float(edge[int(middle)])
    top = (middle, low - depth / 2 - rise)
    corners = {side: (middle + side * half, low - depth) for side in (-1, 1)}
    for side, bright in ((-1, 0.05), (1, -0.14)):
        tile_facet(pic, (middle, low - depth - rise), (0, depth), (side * half, rise), "side",
                   side, *seed, courses=5, bright=bright,
                   within=(top, corners[side], (corners[side][0], low + 2)))
    front = Slope(np.full(pic.shape[1], top[1]), edge, int(left), int(right), 6)
    tile_facet(pic, (left, top[1]), (right - left, 0), (0, low - top[1] + 1), "front", *seed,
               courses=6, bright=-0.02, within=(top, (left, low + 1), (right, low + 1)))
    eave(pic, front, *seed)
    for side in (-1, 1):
        capping(pic, corners[side], top, "back hip", side, *seed, radius=3.2)
    for side in (1, -1):
        capping(pic, (middle + side * (half - 1), low - 1), top, "hip", side, *seed, radius=4.2)
    return top


def capping(pic: Picture, start: Point, end: Point, *seed: object, radius: float = 4.6) -> None:
    """Half-round tiles over the edge where two roof sides meet, from its low to its high end."""
    left, top = min(start[0], end[0]) - radius - 2, min(start[1], end[1]) - radius - 2
    whole, (pic, cut_x, cut_y) = pic, pic.cut(left, top, abs(end[0] - start[0]) + 2 * radius + 6,
                                              abs(end[1] - start[1]) + 2 * radius + 6)
    dice = rng("capping", *seed)
    y, x = grid(pic.shape)
    x, y = x + cut_x - start[0], y + cut_y - start[1]
    length = np.hypot(end[0] - start[0], end[1] - start[1])
    ax, ay = (end[0] - start[0]) / length, (end[1] - start[1]) / length
    along, away = x * ax + y * ay, y * ax - x * ay
    count = max(1, round(length / 15))
    piece = np.clip(np.floor(along / length * count), 0, count - 1).astype(int)
    into = along - piece * length / count                           # 0 at the lip of a tile
    wide = radius + 0.7 - 1.2 * into * count / length
    where = (along > -1) & (along < length + 1) & (np.abs(away) < wide)
    height = np.sqrt(np.clip(wide ** 2 - away ** 2, 0, None)) + 0.5 * noise(pic.shape, 4, *seed)
    value = light(height) - 0.10 + (0.16 * (dice.random(count) - 0.5))[piece] \
        + 0.10 * (into < 1.6) - 0.24 * (into > length / count - 1.3)
    behind = away * (ax - ay)                                       # on the side of the shadow
    pic.shade((along > 0) & (along < length) & (behind > 0) & (behind < radius + 2.6) & pic.mask,
              0.34)
    kinds = dice.integers(4, size=count)[piece]
    grain = speckle(pic.shape, "capping", *seed)
    for index, colors in enumerate((TILE_RED, TILE_BUFF, TILE_RED, TILE_DARK)):
        pic.paint(where & (kinds == index), tones(value, colors, grain, 0.06))
    whole.put(pic, cut_x, cut_y)


def ridge(pic: Picture, line: Array, left: int, right: int, *seed: object) -> None:
    """Big half-round tiles along the top, bedded in lime."""
    dice = rng("ridge", *seed)
    shape = pic.shape
    y, x = grid(shape)
    start = left - 1.0
    index = 0
    while start < right - 3:
        width = 15 + 4 * dice.random()
        end = min(start + width, right + 1)
        middle = line[int(np.clip((start + end) / 2, 0, shape[1] - 1))] + 0.8 * (
            dice.random() - 0.5)
        along = (x - start) / (end - start)
        radius = 4.4 + 0.7 * along
        away = y - middle - 0.4
        where = (along > 0) & (along < 1) & (np.abs(away) < radius)
        height = np.sqrt(np.clip(radius ** 2 - away ** 2, 0, None)) + 0.5 * noise(
            shape, 4, "ridge", index, *seed)
        value = light(height) - 0.10 + 0.14 * (dice.random() - 0.5) + 0.12 * (along > 0.9) \
            - 0.26 * (x - start < 1.3)
        colors = (TILE_RED, TILE_BUFF, TILE_RED, TILE_DARK)[int(dice.integers(4))]
        pic.paint(where, tones(value, colors, speckle(shape, "ridge", index, *seed), 0.06))
        start, index = end, index + 1
    below = (x > left) & (x < right) & (y > line[None, :] + 5) & (y < line[None, :] + 7.4)
    pic.shade(below, 0.34)


def eave(pic: Picture, slope: Slope, *seed: object, missing: float = 0.12) -> list[int]:
    """The lower edge from the front: the ends of the pan tiles and an antefix per cover.

    Returns the x of every antefix.
    """
    dice = rng("eave", *seed)
    y, x = grid(pic.shape)
    under = y - slope.foot[None, :]
    inside = (x > slope.left) & (x < slope.right)
    grain = speckle(pic.shape, "eave", *seed)
    pic.paint(inside & (under >= -0.5) & (under < 2.4),
              tones(0.60 - 0.13 * np.clip(under, 0, 3), TILE_RED, grain, 0.10))
    places = []
    first, pitch = slope.seams
    for column in range(round((slope.right - first - COVER) / pitch) + 1):
        cx = int(first + column * pitch + 0.8 * (dice.random() - 0.5))
        places.append(cx)
        cy = int(slope.foot[np.clip(cx, 0, pic.shape[1] - 1)])
        if dice.random() < missing:             # broken off: only the end of the cover tile
            end = dome(pic.shape, cx, cy, 3.6, 3.6, 2)
            pic.paint(end > 0, tones(light(end) - 0.34, TILE_DARK))
            continue
        antefix(pic, cx, cy - 5, *seed, column)
    return places


# A palmette on a rounded shield of clay, its paint almost gone
_ANTEFIX = ("..abb..", ".abrbc.", "abrwrbc", "arbrbrc", "abrwrbc", "abbrbcc", "abwwwcc",
            ".bbccd.")


def antefix(pic: Picture, cx: int, y: int, *seed: object) -> None:
    """The painted end of a cover tile, centered on ``cx``."""
    dice = rng("antefix", *seed)
    fade = 0.25 + 0.5 * dice.random()
    base = {"a": 0.92, "b": 0.72, "c": 0.48, "d": 0.26, "r": 0.66, "w": 0.80}
    paint = {"r": (134, 54, 48), "w": (238, 222, 190)}
    for row, marks in enumerate(_ANTEFIX):
        for column, mark in enumerate(marks):
            px, py = cx - 3 + column, y + row
            if mark == "." or not (0 <= px < pic.shape[1] and 0 <= py < pic.shape[0]):
                continue
            color = np.array(tones(np.full((1, 1), base[mark]), TILE_BUFF)[0, 0])
            if mark in paint:
                color = mix(paint[mark], color, fade)
            pic.color[py, px], pic.alpha[py, px] = color, 1.0


# A palmette of clay leaves between two scrolls, for the point of a roof
_PALMETTE = (
    ".......a.......",
    "......aab......",
    "...a..arb..b...",
    "...aa.arb.bb...",
    ".a.arbarbbrb.c.",
    ".aa.arbrbrb.bc.",
    "..arbarrrbbrc..",
    "...arbrrrbrc...",
    "....abrwrbc....",
    ".aab.bwwwb.bbc.",
    "ab.bb.bwb.bb.cc",
    "ab..bbbbbbb..cc",
    ".bbbb.bbb.bccc.",
    ".....bbbcc.....",
)


def palmette(pic: Picture, cx: int, y: int, *seed: object) -> None:
    """A painted acroterion, 15 px wide, with its middle on ``cx`` and its top at ``y``."""
    dice = rng("palmette", *seed)
    tone = {"a": 0.96, "b": 0.74, "c": 0.44, "r": 0.60, "w": 0.90}
    paint = {"r": (150, 60, 50), "w": (240, 226, 196)}
    halo = np.zeros(pic.shape, bool)
    for row, marks in enumerate(_PALMETTE):             # stand it off from the tiles behind
        for column, mark in enumerate(marks):
            if mark != ".":
                rows = slice(max(0, y + row - 1), y + row + 2)
                halo[rows, max(0, cx - 8 + column):cx - 5 + column] = True
    pic.shade(halo & pic.mask, 0.42)
    for row, marks in enumerate(_PALMETTE):
        for column, mark in enumerate(marks):
            px, py = cx - 7 + column, y + row
            if mark == "." or not (0 <= px < pic.shape[1] and 0 <= py < pic.shape[0]):
                continue
            color = np.array(tones(np.full((1, 1), tone[mark] + 0.1 * (dice.random() - 0.5)),
                                   TILE_BUFF)[0, 0])
            if mark in paint:
                color = mix(paint[mark], color, 0.25)
            pic.color[py, px], pic.alpha[py, px] = color, 1.0


def smoke_vent(pic: Picture, x: int, y: int, *seed: object) -> None:
    """An opaion tile: a cover tile with a hole, propped up to let the smoke of the hearth out."""
    shape = pic.shape
    hood = dome(shape, x, y, 12, 9, 7) + 0.8 * noise(shape, 4, "vent", *seed)
    py, px = grid(shape)
    where = (hood > 0.9) & (py < y + 4)
    pic.shade((dome(shape, x + 3, y + 5, 14, 5) > 0) & pic.mask, 0.4)
    pic.paint(where, tones(light(hood) - 0.10, TILE_BUFF, speckle(shape, "vent"), 0.07))
    hole = (np.abs(px - x) < 7.5 - 0.35 * np.clip(y - py, 0, 9)) & (py > y - 2) & (py < y + 4)
    pic.paint(hole, (34, 24, 32))
    pic.paint(where & (py > y + 2.6) & ~hole, TILE_BUFF.dark)
    pic.paint((py > y + 3.5) & (py < y + 5.5) & (np.abs(px - x) < 11), TILE_RED.light)
    pic.shade((py > y + 4.5) & (py < y + 5.5) & (np.abs(px - x) < 11), 0.4)
    pic.shade((dome(shape, x, y - 5, 7, 5) > 0) & where, 0.22, (40, 30, 38))


def thatch_slope(pic: Picture, slope: Slope, *seed: object, layers: int = 3) -> None:
    """Reed in thick layers, each with a ragged, shaded lower edge."""
    shape = pic.shape
    down, _ = slope.place(shape)
    y, x = grid(shape)
    straw = speckle(shape, "reed", *seed, stretch=(7, 1))
    fringe = (noise(shape, (99, 2.2), "fringe", *seed) - 0.5) * 0.10 \
        + (noise(shape, (99, 13), "sag", *seed) - 0.5) * 0.10
    inside = (x > slope.left) & (x < slope.right)
    for layer in range(layers):
        top, foot = layer / layers - 0.02, (layer + 1) / layers + 0.04
        where = inside & (down > max(0, top)) & (down + fringe < foot)
        along = (down - top) / (foot - top)
        streaks = fractal(shape, (24, 2.4), "streak", layer, *seed)
        value = 0.42 + 0.22 * along + 0.55 * (streaks - 0.5) + 0.22 * (
            fractal(shape, 20, "patch", *seed) - 0.5) - 0.02 * layer
        value -= 0.32 * np.clip(1 - along * 5, 0, 1) * (layer > 0)
        value -= 0.20 * (down + fringe > foot - 0.05)
        pic.paint(where, tones(value, THATCH, straw, 0.13))


def weigh_down(pic: Picture, left: int, right: int, top: int, high: int, *seed: object) -> None:
    """Poles and stones that hold the reed of a small roof down in the winter storms."""
    for share, tilt in ((0.30, 2.0), (0.72, -1.5)):
        height = top + high * share
        joinery.pole(pic, [(left + 4, height + tilt, 1.4), (right + 2, height - tilt, 1.3)],
                     "weight", share, *seed, colors=joinery.OLD_TIMBER)
        for px in (left + 16 + 20 * share, right - 8 - 10 * share):
            rock = dome(pic.shape, px, height - 1, 4, 3, 2.6)
            pic.shade((dome(pic.shape, px + 1, height + 1, 5, 3.4) > 0) & pic.mask, 0.36)
            pic.paint(rock > 0.3, tones(light(rock) - 0.10, FIELDSTONES[0],
                                        speckle(pic.shape, "stone", px), 0.06))
