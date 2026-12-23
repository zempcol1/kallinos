"""Living rock: cliffs and outcrops broken into planes, ledges and cracks.

Everything here is on the single pixel grid (see ``paint``). Rock breaks along planes, so it
is not drawn as soft hills: :func:`shards` divides a picture into irregular blocks, and
:func:`crag` gives each its own tilt towards the light, in big faces and small ones.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

from systems.sprites.paint import Array, Shape, fractal, grid, light, noise, rng


class Shards(NamedTuple):
    """A picture divided into irregular blocks."""

    tone: Array                 # every block's own random number, 0 to 1
    across: Array               # where a pixel lies in its block, about -1 (left) to 1
    down: Array
    seam: Array                 # how far it is to the next block, 0 on the crack


def shards(shape: Shape, cell: tuple[float, float], *seed: object, warp: float = 0.35) -> Shards:
    """Blocks of about ``cell`` (tall, wide) px; ``warp`` bends their edges."""
    y, x = grid(shape)
    tall, wide = cell
    down = (y / tall + warp * (fractal(shape, (tall, wide), "warp y", *seed, octaves=2) - 0.5) * 2
            ).astype(np.float32)
    across = (x / wide + warp * (fractal(shape, (tall, wide), "warp x", *seed, octaves=2) - 0.5) * 2
              ).astype(np.float32)
    rows, columns = int(shape[0] / tall) + 5, int(shape[1] / wide) + 5
    own, middle_y, middle_x = rng("shards", *seed).random((3, rows * columns)).astype(np.float32)
    row, column = np.divmod(np.arange(rows * columns, dtype=np.float32), columns)
    middle_y, middle_x = row - 1.85 + 0.7 * middle_y, column - 1.85 + 0.7 * middle_x
    home = (np.floor(down).astype(np.int32) + 2) * columns + np.floor(across).astype(np.int32) + 2
    first = np.full(shape, 9, np.float32)
    second = first
    nearest = home
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            block = home + (dy * columns + dx)
            off_y, off_x = down - middle_y.take(block), across - middle_x.take(block)
            away = off_y * off_y + off_x * off_x
            closer = away < first
            second = np.where(closer, first, np.minimum(second, away))
            first = np.minimum(first, away)
            nearest = np.where(closer, block, nearest)
    return Shards(own.take(nearest), 1.4 * (across - middle_x.take(nearest)),
                  1.4 * (down - middle_y.take(nearest)), np.sqrt(second) - np.sqrt(first))


def crag(shape: Shape, size: float, *seed: object) -> Array:
    """How bright a rock face is in the light from the left, 0 to 1.

    Buttresses and gullies of about ``size`` px run down it; they are split into upright
    plates and broken off at ledges.
    """
    y, x = grid(shape)
    lean = x + 0.22 * y
    form = size * (0.62 * fractal(shape, (2.6 * size, 0.9 * size), "buttress", *seed, octaves=2)
                   + 0.25 * fractal(shape, (0.8 * size, 0.45 * size), "bulge", *seed, octaves=2))
    bright = 0.46 + 1.1 * (light(form, 1.0) - 0.7)
    plates = shards(shape, (0.72 * size, 0.24 * size), "plates", *seed, warp=0.5)
    chips = shards(shape, (0.2 * size, 0.15 * size), "chips", *seed, warp=0.6)
    bright += 0.34 * (plates.tone - 0.5) - 0.11 * plates.across - 0.07 * plates.down
    bright += 0.17 * (chips.tone - 0.5) - 0.05 * chips.across
    layer = (y + 0.16 * lean + 0.5 * size * fractal(shape, (size, 1.6 * size), "strata", *seed)) \
        / (0.42 * size) % 1
    broken = noise(shape, (0.3 * size, 0.5 * size), "broken", *seed)
    bright += np.where(broken > 0.56, 0.12 * (layer < 0.1) - 0.24 * (layer > 0.9), 0)
    split = noise(shape, (0.7 * size, 0.3 * size), "split", *seed) > 0.52
    return bright - 0.3 * (split & (plates.seam < 0.09)) \
        + 0.1 * (noise(shape, 2.4, "grit", *seed) - 0.5)
