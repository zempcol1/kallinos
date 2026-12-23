"""Painted ground: grass, worn earth and paving that run into each other, not tiles.

``paint_ground`` turns *wear fields* into one picture for a whole map. A wear field says for
every pixel how far (in px) it lies inside a kind of ground: positive inside, negative
outside. Borders are therefore never straight: noise pushes them around, blades of grass
lean over them and paving stones thin out towards them.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from systems.sprites.paint import (
    Array, Shape, fractal, grid, grow, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp

# Late summer in the hills: olive grass, straw, a little deeper green where it is damp
MEADOW = Ramp((54, 72, 44), (82, 98, 52), (108, 122, 62), (134, 146, 76), (166, 172, 100))
DAMP = Ramp((52, 72, 48), (74, 96, 56), (96, 118, 64), (120, 140, 76), (150, 164, 96))
STRAW = Ramp((92, 82, 50), (126, 114, 64), (156, 144, 82), (182, 168, 102), (208, 196, 134))
EARTH = Ramp((98, 68, 54), (134, 100, 72), (166, 132, 92), (190, 158, 114), (214, 186, 142))
SLAB = Ramp((104, 88, 80), (136, 120, 102), (166, 150, 126), (188, 174, 146), (210, 198, 170))

BORDER_DRIFT = 20               # px: hills of the noise that bends a border,
BORDER_SWING = 11               # how far it pushes the border in and out,
BORDER_FRAY = 5.0               # and how ragged single blades make it
WORN_IN = 22                    # px from the border until the ground is fully trodden
SLAB_CELL = (15, 21)            # paving stones: average height and width
SLAB_GAP = 1.5                  # half the joint between two stones, px
NOWHERE = -999.0


@dataclass
class Ground:
    """The finished ground: its colors and where which material came to lie."""

    color: Array                # (h, w, 3), 0 to 255
    bare: Array                 # trodden earth or paving, no grass
    edge: Array                 # wear of the bare ground in px, with its bent border


def bend(wear: Array, *seed: object) -> Array:
    """Push the border of a wear field around so that it looks trodden, not drawn."""
    swing = fractal(wear.shape, BORDER_DRIFT, "bend", *seed) - 0.5
    return wear + swing * 2 * BORDER_SWING


def _grass(shape: Shape, seed: str) -> Array:
    """Meadow: broad patches of straw and damp green, made of single blades."""
    blades = speckle(shape, "blades", seed, stretch=(4, 1))
    fine = speckle(shape, "fine", seed, stretch=(2, 1))
    hills = fractal(shape, 70, "hills", seed)
    clumps = fractal(shape, (9, 13), "clumps", seed, octaves=2)
    brightness = 0.48 + (hills - 0.5) * 0.2 + (clumps - 0.5) * 0.34
    grain = 0.6 * blades + 0.4 * fine
    color = tones(brightness, MEADOW, grain, 0.17, steps=11)
    dry = fractal(shape, 110, "dry", seed) + 0.10 * blades + 0.16 * (clumps - 0.5)
    damp = fractal(shape, 90, "damp", seed) + 0.10 * fine + 0.16 * (clumps - 0.5)
    straw = tones(brightness + 0.03, STRAW, grain, 0.17, steps=11)
    green = tones(brightness, DAMP, grain, 0.17, steps=11)
    color = mix(color, green, np.clip((damp - 0.55) * 8, 0, 0.75))
    return mix(color, straw, np.clip((dry - 0.57) * 8, 0, 0.62))


def _earth(wear: Array, seed: str) -> Array:
    """Trodden earth: palest where most feet pass, dusted with grit and shallow dips."""
    shape = wear.shape
    dips = 5 * fractal(shape, (16, 26), "dips", seed) + 1.2 * noise(shape, 4, "grit", seed)
    worn = np.clip(wear / WORN_IN, 0, 1)
    patches = fractal(shape, 46, "patches", seed) - 0.5
    brightness = light(dips) - 0.27 + 0.13 * worn + 0.34 * patches
    grain = speckle(shape, "dust", seed, stretch=(1, 2))
    return tones(brightness, EARTH, grain, 0.055, steps=13)


def _slabs(wear: Array, base: Array, seed: str) -> Array:
    """Irregular paving stones laid over ``base``."""
    shape = wear.shape
    tall, wide = SLAB_CELL
    y, x = grid(shape)
    row, column = (y // tall).astype(int), (x // wide).astype(int)
    rows, columns = int(row.max()) + 3, int(column.max()) + 3
    dice = rng("slabs", seed)
    jitter = dice.random((rows, columns, 2)) * 0.72 + 0.14
    character = dice.random((rows, columns, 3))
    center_y = (np.arange(rows)[:, None] - 1 + jitter[..., 0]) * tall
    center_x = (np.arange(columns)[None, :] - 1 + jitter[..., 1]) * wide
    nearest = np.full(shape, np.inf)
    second = np.full(shape, np.inf)
    owner = np.zeros((*shape, 2), int)
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            r, c = row + dy, column + dx
            away = np.hypot((y - center_y[r, c]) * wide / tall, x - center_x[r, c])
            closer = away < nearest
            second = np.where(closer, nearest, np.minimum(second, away))
            nearest = np.where(closer, away, nearest)
            owner[closer] = np.stack((r[closer], c[closer]), axis=-1)
    r, c = owner[..., 0], owner[..., 1]
    # A stone lies whole or not at all, more and more rarely towards the border
    cy = np.clip(center_y.astype(int), 0, shape[0] - 1)
    cx = np.clip(center_x.astype(int), 0, shape[1] - 1)
    laid = np.clip(wear[cy, cx] / WORN_IN + 0.25, 0, 0.97) > character[..., 0]
    # Corners are worn round: a stone also ends at its own radius
    reach = np.minimum((second - nearest) / 2, wide * (0.53 + 0.1 * character[r, c, 2]) - nearest)
    rim = reach - SLAB_GAP + 1.6 * (noise(shape, 5, "rim", seed) - 0.5)
    stones = (rim > 0) & laid[r, c]
    height = 0.55 * np.sqrt(np.clip(rim, 0, 4) * 4) + 1.8 * fractal(shape, 10, "face", seed)
    brightness = light(np.where(stones, height, 0)) - 0.2 + (character[r, c, 1] - 0.5) * 0.26
    faces = tones(brightness, SLAB, speckle(shape, "slab grain", seed), 0.06, steps=12)
    faces = mix(faces, EARTH.mid, 0.12 + 0.3 * character[r, c, 2])
    # Joints lie in the shade of their stones, deepest below and to the right of them
    shade = np.zeros(shape)
    for step, depth in ((1, 0.42), (2, 0.2)):
        fallen = np.zeros(shape, bool)
        fallen[step:, step:] = stones[:-step, :-step]
        shade = np.maximum(shade, depth * (fallen | grow(stones, step)))
    ground = mix(base, (70, 50, 48), np.where(stones, 0, shade))
    return mix(ground, faces, stones.astype(float))


def _around(mask: Array, margin: int = 24) -> tuple[slice, slice]:
    """The window of the picture that holds everything set in ``mask``."""
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    if not len(rows):
        return slice(0, 1), slice(0, 1)
    return (slice(max(0, rows[0] - margin), rows[-1] + margin),
            slice(max(0, columns[0] - margin), columns[-1] + margin))


def paint_ground(shape: Shape, earth: Array | None, slabs: Array | None, seed: str) -> Ground:
    """The ground of a map from the wear fields of its bare earth and its paving."""
    color = _grass(shape, seed)
    if earth is None and slabs is None:
        return Ground(color, np.zeros(shape, bool), np.full(shape, NOWHERE))
    earth = np.full(shape, NOWHERE) if earth is None else bend(earth, "earth", seed)
    paved = np.full(shape, NOWHERE) if slabs is None else bend(slabs, "slabs", seed)
    wear = np.maximum(earth, paved + 4)         # paving lies on trodden earth
    fray = speckle(shape, "fray", seed, stretch=(4, 1)) * BORDER_FRAY
    islands = (fractal(shape, 11, "islands", seed) - 0.62) * 60     # grass left standing inside
    bare = wear + fray - np.clip(islands, 0, None) * np.clip(1.2 - wear / WORN_IN, 0, 1) > 0
    soil = _earth(wear, seed)
    if slabs is not None:
        area = _around(paved > -WORN_IN / 2)
        soil[area] = _slabs(paved[area], soil[area], seed)
    # The sward is a little higher than the path: it shades the earth right below it
    above = np.zeros(shape, bool)
    above[2:] = ~bare[:-2]
    soil = mix(soil, (74, 52, 48), np.where(above & bare, 0.3, 0.0))
    # Around the path the grass is trampled and dusty
    dusty = np.clip(1 + wear / 26, 0, 1) * 0.45 * noise(shape, 12, "dusty", seed)
    color = mix(color, tones(0.5, STRAW, speckle(shape, "dust blades", seed, stretch=(3, 1)),
                             0.2, shape=shape), dusty)
    return Ground(mix(color, soil, bare.astype(float)), bare, wear)
