"""Clouds for the big views: the title and the places of fights."""

from __future__ import annotations

import numpy as np

from systems.sprites.paint import Picture, blur, dome, fractal, grid, light, rng, tones
from systems.sprites.palette import Ramp

STEPS = 14                          # tones in a cloud
FOOT = 9                            # px of a cloud's picture below its flat foot


def cloud(half: float, tall: float, colors: Ramp, *seed: object,
          from_below: bool = False) -> Picture:
    """A heaped evening cloud with a flat foot, thin at its frayed edges.

    ``half`` is its half width, ``tall`` its height in px. The sun stands to the left, high or
    (``from_below``) already lower than the cloud.
    """
    pic = Picture(round(2.6 * half) + 24, round(2 * tall) + 8 + FOOT)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = shape[1] / 2, shape[0] - FOOT
    dice = rng("cloud", *seed)
    heap = np.zeros(shape)
    count = max(4, round(half / 9))
    stretch = 2.6 if from_below else 1.5
    for i in range(count):
        aside = (i + 0.5) / count * 2 - 1 + dice.normal(0, 0.12)
        rise = tall * (1 - abs(aside) ** 1.7) * dice.uniform(0.45, 1.0)
        r = max(5.0, tall * dice.uniform(0.34, 0.6) * (1 - 0.4 * abs(aside)))
        puff = dome(shape, cx + aside * half, foot - rise + r * 0.5, r * stretch, r, r)
        heap = np.maximum(heap, puff)
    body = np.maximum(heap, dome(shape, cx, foot, half * 1.05, tall * 0.3, tall * 0.3))
    frayed = body + (8 if from_below else 4.5) * (fractal(shape, (6, 12), "cloud", *seed) - 0.62)
    under = np.clip((foot - y + 2) / 5, 0, 1)
    where = (body > 0) & (frayed * under > 0.4)
    puffs = blur(np.where(where, body, 0), 1) + 2.0 * fractal(shape, 9, "puff", *seed)
    low = np.clip((y - foot + tall * 0.45) / tall, 0, 1)
    if from_below:
        puffs = blur(puffs, 2) + 3.0 * fractal(shape, (5, 26), "streak", *seed)
        bright = -0.06 + 0.7 * light(puffs[::-1], 0.8)[::-1] + 0.5 * low
    else:
        bright = 0.18 + 0.72 * light(puffs, 0.55) - 0.3 * low
    pic.color = tones(bright, colors, steps=STEPS)
    pic.alpha = where * np.clip(frayed * under / 4, 0.35, 0.92)
    return pic
