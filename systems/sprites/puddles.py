"""Puddles: a little sky lying in the mud."""

from __future__ import annotations

import numpy as np
import pygame

import settings as s
from systems.sprites.paint import Array, Picture, Shape, fractal, grid, noise, speckle, tones
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

MUD = Ramp((52, 40, 36), (74, 56, 46), (98, 76, 58), (126, 100, 74), (156, 128, 96))
WATER = Ramp((44, 50, 50), (66, 78, 80), (98, 116, 120), (142, 162, 164), (198, 210, 204))
WET = (46, 36, 34)              # what water does to the color of earth and grass
GLINT = (232, 236, 220)

DAMP = 7                        # px around the water where the ground is soaked,
MUDDY = 3.5                     # and where nothing but mud is left
BANK = 2.6                      # px of the far bank that mirror in the water


@cached
def puddle(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Shallow water with a muddy rim."""
    pic = Picture(w * T, h * T)
    shape = pic.shape
    seed = ("puddle", w, h, variant)
    deep = _hollow(shape, seed)
    ragged = 2.4 * speckle(shape, "ragged", *seed, stretch=(2, 1))
    soaked = 0.3 + 1.1 * noise(shape, (7, 12), "soaked", *seed)     # no even ring around it
    pic.paint(deep > ragged - DAMP * soaked, WET, 0.24)
    pic.paint(deep > 0.8 * ragged - (DAMP + MUDDY) / 2 * soaked, WET, 0.34)
    clods = fractal(shape, (4, 6), "clods", *seed)
    pic.paint(deep > 0.4 * ragged - MUDDY * soaked ** 2,
              tones(0.22 + 0.4 * clods, MUD, speckle(shape, "mud", *seed), 0.1))
    _fill(pic, deep, seed)
    return pic.surface()


def _hollow(shape: Shape, seed: tuple) -> Array:
    """How many pixels inside the water every pixel lies: a big hollow and a smaller one."""
    height, width = shape
    y, x = grid(shape)

    def bowl(cx: float, cy: float, rx: float, ry: float) -> Array:
        return (1 - np.hypot((x - cx) / rx, (y - cy) / ry)) * min(rx, ry)

    rx, ry = width / 2 - 1.5 * DAMP, height / 2 - DAMP
    deep = np.maximum(bowl(width * 0.5, height * 0.46, rx * 0.95, ry),
                      bowl(width * 0.62, height * 0.62, rx * 0.7, ry * 0.7))
    return deep + 4.4 * (noise(shape, (6, 10), "shore", *seed) - 0.5)


def _fill(pic: Picture, deep: Array, seed: tuple) -> None:
    """Clear at the edge, then the bright sky; the far bank stands on its head in it."""
    shape = pic.shape
    inside = deep > 0
    above = np.zeros(shape)                                 # px of water between here and the bank
    for row in range(1, shape[0]):
        above[row] = np.where(inside[row], above[row - 1] + 1, 0)
    y, _ = grid(shape)
    bright = 0.42 + 0.34 * np.clip(y / shape[0], 0, 1) \
        + 0.24 * (noise(shape, (3, 12), "sky", *seed) - 0.5)
    bright = np.where(above < BANK + 2.4 * noise(shape, 5, "bank", *seed), 0.1, bright)
    pic.paint(inside, tones(bright, WATER, steps=8))
    pic.paint(inside & (deep < 1.3) & (above > BANK), tones(0.34, MUD, shape=shape), 0.6)
    streaks = noise(shape, (1.6, 9), "streaks", *seed)
    pic.paint((deep > 2) & (above > BANK + 2) & (streaks > 0.8), GLINT, 0.7)
