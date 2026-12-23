"""What hangs in the air of a fight for a moment: dust, a swing's trail, a voice on the ground.

Each is a short row of pictures (``step``), painted once at canvas size.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pygame

from systems.sprites.paint import (
    Array, Picture, blur, dome, fractal, grid, light, noise, rng, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

# The dry earth of the path, stirred up
_DUST = Ramp((150, 118, 82), (178, 146, 104), (204, 174, 128), (224, 198, 152), (238, 218, 176))
CLOUD_STEPS, KICK_STEPS, CLUMPS = 14, 7, 3
_CLOUD = (196, 150)                 # px, the canvas of a cloud; it bursts in the middle

_TRAIL = ((255, 250, 226), (240, 224, 178), (214, 192, 140))    # from its edge to its tail
# Where the trail begins and ends in each step, in degrees around him: 180 is behind him,
# 270 in front (towards us), 360 on the side of the enemy
TRAIL_STEPS = ((180, 226), (184, 292), (204, 356), (262, 372), (316, 378), (352, 382))
_TRAIL_CENTER = (14, 112)           # (x, up) px from his feet
_TRAIL_SQUASH = 0.25                # the circle seen from a little above


def _dust(shape: tuple[int, int], puffs: Sequence[tuple[float, float, float, float]],
          worn: float, cover: float, seed: str) -> pygame.Surface:
    """Puffs (x, y, half width, half height) run together into one cloud.

    ``worn`` (0-1) is how far it has fallen apart, ``cover`` how much its thick parts hide.
    """
    pic, field = Picture(shape[1], shape[0]), np.zeros(shape)
    for x, y, wide, tall in puffs:
        field = np.maximum(field, dome(shape, x, y, wide, tall, (wide + tall) / 2))
    field = blur(field, 2)
    ragged = fractal(shape, (7, 11), "dust", seed, octaves=2)
    depth = field - 2 - (2 + 11 * worn) * ragged            # thin parts go first
    lit = light(blur(field + 5 * ragged, 1), 0.55)
    pic.paint(depth > 0, tones(0.3 + 0.62 * lit, _DUST, steps=6))
    pic.alpha = cover * np.select([depth > 5, depth > 2, depth > 0], [1.0, 0.72, 0.4], 0.0)
    return pic.surface()


@cached
def dust_cloud(step: int) -> pygame.Surface:
    """A handful of dust that has burst: it swells, hangs, sinks and thins out."""
    width, height = _CLOUD
    t = step / (CLOUD_STEPS - 1)
    spread, dice = 0.35 + 0.65 * (1 - (1 - t) ** 3), rng("dust cloud")
    puffs = []
    for number in range(20):
        way, far = number * 2.4, math.sqrt((number + 0.5) / 20)
        big = dice.uniform(13, 21) * (0.6 + 0.4 * spread) * (1.15 - 0.45 * far)
        puffs.append((width / 2 + 62 * far * spread * math.cos(way) + 8 * t,
                      height / 2 + 36 * far * spread * math.sin(way) + 14 * t * t,
                      big * 1.2, big * 0.9))
    return _dust((height, width), puffs, t ** 1.5, 0.94 * (1 - 0.76 * t ** 1.3), "cloud")


@cached
def dust_clump(size: int) -> pygame.Surface:
    """Dust on its way through the air: 0 is the biggest clump, the last one a wisp."""
    big = 15 - 2.5 * size
    puffs = [(32 + big * dx, 22 + big * dy, big * r * 1.1, big * r * 0.8)
             for dx, dy, r in ((0, 0, 1), (-1.0, 0.3, 0.75), (0.75, -0.3, 0.8), (-0.4, -0.5, 0.6))]
    return _dust((44, 64), puffs, 0.05 + 0.1 * size, 0.92 - 0.14 * size, f"clump {size}")


@cached
def kicked_dust(step: int) -> pygame.Surface:
    """Dust that feet have stirred up: two low heaps that roll apart over the ground."""
    t = step / (KICK_STEPS - 1)
    out, dice, puffs = 1 - (1 - t) ** 2, rng("kicked dust"), []
    for way, share in ((-1, 1.0), (1, 0.8)):
        for number in range(5):
            far = (6 + 5 * number) + (12 + 5 * number) * out
            tall = share * dice.uniform(0.75, 1.2) * (9.5 - 1.3 * abs(number - 1.5 - 1.5 * t))
            tall *= 0.75 + 0.35 * math.sin(math.pi * min(1.0, 0.2 + 0.7 * t))
            puffs.append((60 + way * far, 32 - tall * 0.6 - dice.uniform(0, 5) * out,
                          tall * dice.uniform(1.0, 1.35), tall))
    return _dust((40, 120), puffs, 0.12 + 0.5 * t, 0.8 * (1 - 0.7 * t), "kick")


@cached
def swing_trail(step: int, reach: int) -> pygame.Surface:
    """A slim bright arc that follows the end of a weapon around him.

    The canvas has his feet in the middle of its lower edge, like his own. ``reach`` is how
    far the end of the weapon is from him.
    """
    start, end = TRAIL_STEPS[step]
    pic = Picture(2 * reach + 60, 200)
    y, x = grid(pic.shape)
    cx, cy = pic.shape[1] / 2 + _TRAIL_CENTER[0], pic.shape[0] - _TRAIL_CENTER[1]
    dx, dy = x - cx, (y - cy) / _TRAIL_SQUASH
    turn = np.degrees(np.arctan2(-dy, dx)) % 360            # 0 to the right, 90 away from us
    turn = np.where(turn < 90, turn + 360, turn)
    along = (turn - start) / (end - start)                  # 0 at the tail, 1 at the edge
    flat = _TRAIL_SQUASH + (1 - _TRAIL_SQUASH) * np.abs(np.cos(np.radians(turn)))
    inward = (reach - np.hypot(dx, dy)) * flat              # px from the rim of the circle
    inside = (along > 0) & (along < 1) & (inward > 0)
    wide = 14 * np.clip(along, 0, 1) ** 0.8 * np.clip((1.04 - along) * 9, 0, 1) ** 0.5
    fade = 1 - step / len(TRAIL_STEPS) * 0.6
    for share, color, cover in ((1.0, _TRAIL[2], 0.45), (0.62, _TRAIL[1], 0.7),
                                (0.3, _TRAIL[0], 0.95)):
        band = inside & (inward < wide * share) & (along > 0.5 - 0.5 * share)
        pic.color[band] = color
        pic.alpha[band] = cover * fade
    return pic.surface()


RING_STEPS = 9
_RING = 420                         # px, how far a voice rolls
_RING_SQUASH = 0.3
_RING_BEHIND = 20                   # px of the ring behind him: there the ground ends


def ring_middle() -> tuple[int, int]:
    """Where the voice comes from on a :func:`sound_ring`."""
    return _RING, _RING_BEHIND


@cached
def sound_ring(step: int) -> pygame.Surface:
    """A voice that rolls over the ground to the left: a low wave of light and shade."""
    t = step / (RING_STEPS - 1)
    half = 78 + (_RING - 90) * (1 - (1 - t) ** 1.7)
    pic = Picture(_RING + 60, _RING_BEHIND + int(_RING * _RING_SQUASH) + 8)
    y, x = grid(pic.shape)
    dx, dy = x - _RING, (y - _RING_BEHIND) / _RING_SQUASH
    turn = np.degrees(np.arctan2(dy, -dx))                  # 0 straight ahead, 90 towards us
    flat = _RING_SQUASH + (1 - _RING_SQUASH) * np.abs(np.cos(np.radians(turn)))
    away = (np.hypot(dx, dy) - half) * flat                 # px outside of the ring
    waver = 3.4 * (noise(pic.shape, (8, 26), "ring", step) - 0.5)
    ends = np.clip(1.25 - np.abs(turn - 20) / 72, 0, 1)     # it has no hard ends
    broken = _ragged(pic.shape) < 0.35 + ends * (0.75 - 0.5 * t)
    wide = (4.6 - 2.4 * t) * ends
    for low, high, color, cover in ((-1.0, 0.25, (84, 70, 40), 0.3),
                                    (0.0, 1.0, (244, 230, 178), 0.62)):
        band = (away + waver > low * wide) & (away + waver < high * wide) & broken & (ends > 0.12)
        pic.color[band] = color
        pic.alpha[band] = cover * (1 - 0.75 * t)
    return pic.surface()


def _ragged(shape: tuple[int, int]) -> Array:
    return fractal(shape, (6, 16), "ring gaps", octaves=2)
