"""Athena's temple from afar, seen from its corner: for the title screen and for fights.

The front with its painted gable looks left, into the evening sun; the long colonnade runs off
to the right in the shade. Drawn in one-point perspective at any size (``scale`` 1 is 230 px
wide), in the colors of the hour (:class:`Hour`).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np

from systems.sprites.paint import Array, Picture, distance, grid, mix, noise, polygon, tones
from systems.sprites.palette import Ramp

Color = tuple[float, float, float]
SIZE = (230, 128)                   # of the picture at scale 1
_COLUMNS = (6, 10)                  # on the front, on the long side
_FRIEZE = (11, 17)                  # triglyphs: front, long side
_FOOT, _HEAD, _BEAM, _FRIEZE_TOP, _EAVES, _PEAK = 9, 58, 65, 73, 77, 106     # heights


class Hour(NamedTuple):
    """The colors of the temple in the light of a time of day."""

    stone: Ramp
    tiles: Ramp
    blue: Ramp                      # the paint on triglyphs and gable
    red: Color                      # the painted line under the cornice, and the same in shade
    red_shade: Color
    metopes: Color                  # the panels between the triglyphs: in the sun, in the shade
    metopes_shade: Color
    porch: tuple[Color, Color]      # the depth of the front hall and its lighter middle
    aisle: tuple[Color, Color, Color]       # behind the long side: gap, wall, its red foot
    door: tuple[Color, Color]       # its frame, and the light inside
    gold: Color                     # the figures in the gable
    sunny: float                    # how bright the front stands, and the long side
    shady: float


def corner_temple(hour: Hour, scale: float = 1.0) -> Picture:
    """The whole temple; its near corner stands at 0.41 of the width, 8 px * scale above the
    foot of the picture."""
    pic = Picture(round(SIZE[0] * scale), round(SIZE[1] * scale))
    shape = pic.shape
    y, x = grid(shape)
    corner, base, eye = 94 * scale, 120 * scale, 190 * scale    # the horizon lies below
    stone, tiles, blue = hour.stone, hour.tiles, hour.blue

    def at(front: float, side: float, up: float) -> tuple[float, float]:
        """A point so far along the front (to the left) and the long side (to the right)."""
        far = 1 / (1 + 0.05 * front + 0.10 * side)
        return (corner + (-80 * front + 122 * side) * scale * far,
                eye - (eye - base + up * scale) * far)

    def face(points: Sequence[tuple[float, float, float]]) -> Array:
        return polygon(shape, [at(*spot) for spot in points])

    def front(left: float, right: float, low: float, high: float) -> Array:
        return face(((left, 0, low), (right, 0, low), (right, 0, high), (left, 0, high)))

    def flank(near: float, far: float, low: float, high: float, inset: float = 0.0) -> Array:
        return face(((inset, near, low), (inset, far, low),
                     (inset, far, high), (inset, near, high)))

    def line(points: Sequence[tuple[float, float, float]], wide: float) -> Array:
        return distance(shape, [at(*spot) for spot in points]) < wide

    for step in range(3):
        out, low = 0.045 - 0.015 * step, 3 * step
        pic.paint(front(-out, 1 + out, low, low + 3), stone.light)
        pic.paint(front(-out, 1 + out, low + 2.2, low + 3), stone.glow)
        pic.paint(flank(-out, 1 + out, low, low + 3), stone.dark)
        pic.paint(flank(-out, 1 + out, low + 2.2, low + 3), mix(stone.dark, stone.mid, 0.5))

    # The halls behind the columns
    pic.paint(front(0.0, 1.0, _FOOT, _HEAD + 1), hour.porch[0])
    glow = np.hypot((x - at(0.5, 0, 0)[0]) / 13, (y - at(0.5, 0, 26)[1]) / 26) / scale
    pic.paint(front(0.06, 0.94, _FOOT, _HEAD), hour.porch[1], 0.6)
    pic.paint(front(0.41, 0.59, _FOOT, 45), mix(hour.door[1], hour.door[0], np.clip(glow, 0, 1)))
    pic.paint(flank(0.0, 1.0, _FOOT, _HEAD + 1), hour.aisle[0])
    pic.paint(flank(0.12, 1.0, _FOOT, _HEAD + 1, 0.16), hour.aisle[1])
    pic.paint(flank(0.12, 1.0, _FOOT, 20, 0.16), hour.aisle[2])

    def column(front_at: float, side_at: float, tone: float, steep: float) -> None:
        (cx, low), (_, high) = at(front_at, side_at, _FOOT), at(front_at, side_at, _HEAD)
        near = scale * (1 - 0.1 * side_at)
        up = np.clip((low - y) / (low - high), 0, 1)
        aside = (x - cx) / ((3.6 - 0.9 * up) * near)
        flute = 0.05 * (np.abs(aside * 3 % 1 - 0.5) < 0.22)
        pic.paint((np.abs(aside) < 1) & (y < low + 0.5) & (y > high),
                  tones(tone - steep * aside - flute, stone, steps=11))
        for lift, half in ((0, 4.9), (1.6, 4.3)):
            cap = (np.abs(x - cx) < half * near) \
                & (np.abs(y - high - lift * scale) < max(0.6, scale))
            pic.paint(cap, tones(tone + 0.12 - steep * 0.6 * (x - cx) / (half * near), stone,
                                 steps=9))

    for i in range(_COLUMNS[1] - 1, 0, -1):
        column(0.0, i / (_COLUMNS[1] - 1) * 0.985, hour.shady, 0.2)
    for i in range(_COLUMNS[0] - 1, -1, -1):
        column(0.03 + 0.94 * i / (_COLUMNS[0] - 1), 0.0, hour.sunny, 0.36)

    # Beam and painted frieze
    pic.paint(front(-0.01, 1.01, _HEAD, _BEAM), stone.light)
    pic.paint(flank(-0.01, 1.0, _HEAD, _BEAM), stone.dark)
    pic.paint(front(-0.01, 1.01, _BEAM, _FRIEZE_TOP), hour.metopes)
    pic.paint(flank(-0.01, 1.0, _BEAM, _FRIEZE_TOP), hour.metopes_shade)
    for i in range(_FRIEZE[0]):
        pic.paint(front(i / 11 + 0.022, i / 11 + 0.064, _BEAM, _FRIEZE_TOP), blue.light)
    for i in range(_FRIEZE[1]):
        pic.paint(flank(i / 17 + 0.012, i / 17 + 0.036, _BEAM, _FRIEZE_TOP), blue.dark)
    pic.paint(line(((-0.01, 0, _BEAM), (1.01, 0, _BEAM)), 0.55), hour.red)
    pic.paint(line(((-0.01, 0, _BEAM), (-0.01, 1.0, _BEAM)), 0.55), hour.red_shade)
    pic.paint(front(-0.03, 1.03, _FRIEZE_TOP, _EAVES), stone.glow)
    pic.paint(flank(-0.03, 1.02, _FRIEZE_TOP, _EAVES), stone.mid)
    pic.paint(line(((-0.03, 0, _FRIEZE_TOP + 0.6), (1.03, 0, _FRIEZE_TOP + 0.6)), 0.55), hour.red)

    # Roof: rows of tiles run down to the eaves, each ending in a small painted palmette
    slope = face(((-0.05, -0.02, _EAVES), (-0.05, 1.03, _EAVES),
                  (0.5, 1.03, _PEAK), (0.5, -0.02, _PEAK)))
    down = np.clip((y - at(0.5, 0.5, _PEAK)[1]) / (30 * scale), 0, 1)
    rough = 0.08 * (noise(shape, (5, 7), "tiles") - 0.5)
    pic.paint(slope, tones(0.40 - 0.12 * down + rough, tiles, steps=9))
    rows = round(31 * scale)
    for i in range(rows + 1):
        side = -0.02 + 1.02 * i / rows
        rib = line(((-0.05, side, _EAVES), (0.5, side, _PEAK)), 0.5)
        pic.shade(rib & slope, 0.2)
        px, py = at(-0.05, side, _EAVES)
        pic.paint((np.abs(x - px) < 0.6) & (np.abs(y - py) < 1.1 * max(0.8, scale)),
                  stone.light if i % 2 else hour.red_shade)

    # Gable: Athena between those who come to her, gold on blue
    pic.paint(face(((-0.05, 0, _EAVES), (1.05, 0, _EAVES), (0.5, 0, _PEAK + 2))), stone.glow)
    for right, sky in ((0.05, blue.mid), (0.5, blue.light)):            # the sunny half
        pic.paint(face(((right, 0, _EAVES + 2), (0.95, 0, _EAVES + 2), (0.5, 0, _PEAK - 4))), sky)
    for number, (aside, tall) in enumerate(((0.5, 20), (0.37, 13.5), (0.63, 13.5), (0.26, 9),
                                            (0.74, 9), (0.16, 5), (0.84, 5))):
        (px, low), (_, high) = at(aside, 0, _EAVES + 2), at(aside, 0, _EAVES + 2 + tall)
        up = np.clip((low - y) / (low - high), 0, 1)
        px = px + (0.5 - aside) * 0.35 * tall * scale * up                  # all turn to her
        half = np.interp(up, (0, 0.45, 0.76, 0.83, 0.84, 0.93, 1), (3.1, 2, 3, 1.6, 1.3, 1.6, 0.8))
        half = np.maximum(scale * (0.4 + 0.03 * tall) * half, 0.8)
        robe = (hour.gold, stone.glow, hour.red)[(number + 1) // 2 % 3]
        color = np.where((up > 0.83)[..., None], stone.glow, robe)
        pic.paint((np.abs(x - px) < half) & (y < low) & (y > high),
                  mix(color, blue.deep, 0.35 * (x > px + 0.3 * half)))
    pic.paint(line(((0.45, 0, _EAVES + 2), (0.45, 0, _EAVES + 21)), 0.5), hour.gold)    # her spear
    pic.paint(line(((0.05, 0, _EAVES + 1.6), (0.95, 0, _EAVES + 1.6)), 0.5), stone.mid)
    pic.paint(line(((0.03, 0, _EAVES + 1), (0.5, 0, _PEAK - 1.6)), 0.5), hour.red)
    pic.paint(line(((0.97, 0, _EAVES + 1), (0.5, 0, _PEAK - 1.6)), 0.5), hour.red)

    pic.paint(line(((0.5, 0, _PEAK + 1), (0.5, 1.03, _PEAK + 1)), 1.1 * scale), tiles.glow)
    for place, tall in (((0.5, 0, _PEAK + 1), 9), ((1.05, 0, _EAVES), 7), ((-0.05, 0, _EAVES), 7),
                        ((0.5, 1.03, _PEAK), 7)):
        _palmette(pic, *at(*place), tall * scale, stone)
    return pic


def _palmette(pic: Picture, x: float, foot: float, tall: float, stone: Ramp) -> None:
    """The ornament on a corner of the roof: leaves that fan out from a narrow foot."""
    row, column = grid(pic.shape)
    x = np.floor(x) + 0.5                               # the same on both sides
    aside, up = np.abs(column - x) / tall, (foot - row) / tall
    angle = np.arctan2(aside, up - 0.3)                 # from the root of the leaves
    leaf = np.cos(angle * 3.4) ** 2
    fan = (np.hypot(1.15 * aside, up - 0.3) < 0.52 + 0.14 * leaf) & (up > 0.2)
    foot = (aside < 0.2 + 0.2 * (up < 0.06)) & (up > -0.1) & (up < 0.5)
    pic.paint(fan | foot, tones(0.52 + 0.42 * leaf - 0.1 * np.sign(column - x), stone, steps=7))
