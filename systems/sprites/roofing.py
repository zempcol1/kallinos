"""Roofs seen from above and in front: fired tiles laid in the Greek way, and reed thatch.

Everything here is on the single pixel grid (see ``paint``). A roof slope is a :class:`Slope`:
two bent lines, the upper and the lower edge, with one height each per column of pixels, so
that old roofs can sag. Big flat *pan tiles* lie side by side, and a narrow half-round *cover
tile* closes the gap between every two of them; at the eave the covers end in small painted
*antefixes*.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from systems.sprites.paint import (
    Array, Picture, dome, fractal, grid, light, mix, noise, rng, speckle, tones,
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
    rows, columns = int(slope.courses) + 4, int((slope.right - slope.left) / pitch) + 6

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
    if not slope.away:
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
    ragged = (1.8 * dice.random((2, rows)))[:, np.clip(cover_row, 0, rows - 1)]
    where &= (x > slope.left + ragged[0]) & (x < slope.right - ragged[1])
    spots = fractal(shape, 8, "lichen", *seed) + 0.28 * fractal(shape, 44, "damp", *seed)
    color = mix(color, mix(LICHEN, color, 0.45), np.clip((spots - 0.80) * 14, 0, 0.75))
    if vent:
        soot = np.clip(1 - np.hypot((x - vent[0]) / 20, (grid(shape)[0] - vent[1]) / 15), 0, 1)
        color = mix(color, (58, 44, 48), 0.62 * soot * (0.6 + 0.4 * noise(shape, 5, "soot")))
    pic.paint(where, color)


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
