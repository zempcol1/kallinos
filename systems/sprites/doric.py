"""Dressed stone and Doric pieces for a sanctuary: squared blocks, fluted columns, garlands.

Everything here is on the single pixel grid (see ``paint``). The temple of a small place is
local limestone under a coat of fine stucco; colors are laid on the stucco and renewed when
there is money for it. Where the coat has come off, the honey-colored stone shows.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from systems.sprites import greenery
from systems.sprites.paint import (
    AMBIENT, SUN, Array, Picture, distance, fractal, grid, light, mix, noise, rng, speckle,
    tones,
)
from systems.sprites.palette import Ramp

STUCCO = Ramp((122, 98, 90), (174, 148, 120), (213, 192, 156), (235, 218, 182), (249, 237, 207))
LIMESTONE = Ramp((84, 70, 64), (128, 111, 94), (174, 155, 128), (206, 190, 160), (232, 219, 191))
HONEY = Ramp((88, 66, 54), (136, 108, 80), (180, 148, 108), (208, 180, 138), (230, 208, 170))

# The colors of the painter: madder and ochre red, Egyptian blue, yellow ochre, all sun-worn
RED = Ramp((82, 34, 40), (122, 50, 48), (160, 74, 60), (190, 106, 84), (216, 148, 120))
BLUE = Ramp((38, 46, 72), (54, 72, 104), (80, 106, 136), (116, 142, 164), (160, 180, 188))
OCHRE = Ramp((104, 70, 44), (152, 108, 58), (198, 152, 84), (224, 186, 120), (242, 216, 162))
GREEN = Ramp((48, 60, 48), (72, 90, 64), (104, 122, 84), (142, 156, 112), (182, 190, 146))
BLOOMS = (Ramp((150, 130, 110), (196, 178, 150), (226, 214, 188), (242, 234, 214), (252, 248, 236)),
          Ramp((90, 34, 40), (134, 52, 48), (174, 78, 62), (202, 114, 88), (226, 160, 128)))
LAUREL = Ramp((42, 54, 40), (62, 80, 50), (92, 110, 64), (128, 144, 86), (170, 180, 122))

TILT = 0.26                         # how much of a circle we see from above


def cuts(left: float, right: float, size: float, *seed: object) -> Array:
    """Uneven places to divide a course of blocks at, both ends included."""
    dice = rng("cuts", *seed)
    count = max(1, round((right - left) / size))
    parts = 0.72 + 0.56 * dice.random(count)
    return left + np.concatenate(([0], np.cumsum(parts))) / parts.sum() * (right - left)


def dressed(pic: Picture, left: float, right: float, top: float, bottom: float, size: float,
            *seed: object, colors: Ramp = LIMESTONE, rows: int = 1, bright: float = 0.0,
            bevel: float = 1.6, rough: float = 1.5) -> None:
    """Courses of squared blocks, each with its own tone; the joints are fine and chipped."""
    whole, (pic, cut_x, cut_y) = pic, pic.cut(left - 1, top - 1, right - left + 2, bottom - top + 2)
    left, right, top, bottom = left - cut_x, right - cut_x, top - cut_y, bottom - cut_y
    shape = pic.shape
    y, x = grid(shape)
    bend_x = 1.1 * (noise(shape, 5, "joint x", *seed) - 0.5)
    bend_y = 1.0 * (noise(shape, (4, 9), "joint y", *seed) - 0.5) if rows > 1 else 0.0
    where = (x > left) & (x < right) & (y > top) & (y < bottom)
    tall = (bottom - top) / rows
    row = np.clip(np.floor((y + bend_y - top) / tall), 0, rows - 1).astype(int)
    into = y + bend_y - top - row * tall
    edge = np.minimum(into, tall - into)
    ident = np.zeros(shape, int)
    for course in range(rows):
        shift = size * 0.5 * (course % 2)
        lines = cuts(left - shift, right + size * 0.5 - shift * 0.5, size, course, *seed)
        here = row == course
        index = np.clip(np.searchsorted(lines, x[0] + 0.0, side="right") - 1, 0, len(lines) - 2)
        a, b = lines[index][None, :], lines[index + 1][None, :]
        side = np.minimum(np.abs(x + bend_x - a), np.abs(b - x - bend_x))
        edge = np.where(here, np.minimum(edge, side), edge)
        ident = np.where(here, course * 37 + index[None, :], ident)
    own = rng("own", *seed).random(997)
    chips = fractal(shape, 4, "chips", *seed, octaves=2)
    height = bevel * np.clip((edge - 0.9 * (chips > 0.66)) / 1.8, 0, 1) \
        + rough * fractal(shape, 6, "tooled", *seed)
    value = light(height) - 0.05 + bright + 0.13 * (own[ident % 997] - 0.5)
    value += 0.16 * (fractal(shape, (16, 24), "weather", *seed) - 0.5)
    color = tones(value, colors, speckle(shape, "tooled", *seed, stretch=(1, 2)), 0.045, steps=11)
    pic.paint(where, color)
    joint = where & (edge < 0.62) & (noise(shape, 6, "mortar", *seed) > 0.22)
    pic.shade(joint, 0.40)
    whole.put(pic, cut_x, cut_y)


def weathered(pic: Picture, where: Array, *seed: object, amount: float = 0.5) -> None:
    """Rain streaks, grey lichen and a warm patina over what is painted already."""
    shape = pic.shape
    streak = fractal(shape, (40, 3.5), "streaks", *seed)
    pic.shade(where, amount * 0.55 * np.clip(streak - 0.55, 0, 1), (92, 70, 58))
    lichen = fractal(shape, 5, "lichen", *seed) + 0.3 * fractal(shape, 30, "damp", *seed)
    grown = amount * np.clip((lichen - 0.84) * 8, 0, 0.6) * where
    pic.color = mix(pic.color, (164, 158, 112), grown)


def bare(pic: Picture, where: Array, limit: float, *seed: object, cell: float = 9,
         more: Array | float = 0.0) -> Array:
    """Let the stucco come off in flakes; returns where the stone shows (``more`` = likelier)."""
    shape = pic.shape
    loss = 0.7 * fractal(shape, cell, "flakes", *seed) + 0.3 * noise(shape, 3, "nibbled", *seed)
    gone = where & (loss + more > limit)
    grey = pic.color.mean(axis=2) / 255
    stone = tones(1.25 * grey - 0.42 + 0.3 * (fractal(shape, 4, "stone", *seed) - 0.5), HONEY,
                  speckle(shape, "stone", *seed), 0.07)
    pic.paint(gone, stone)
    shell = where & ~gone
    under = np.zeros(shape, bool)
    under[1:, 1:] = shell[:-1, :-1]
    pic.shade(gone & under, 0.30)
    rim = np.zeros(shape, bool)
    rim[:-1, :-1] = gone[1:, 1:]
    pic.color = np.where((rim & shell)[..., None], mix(pic.color, STUCCO.glow, 0.35), pic.color)
    return gone


def column(pic: Picture, cx: float, foot: float, tall: float, low: float, high: float,
           *seed: object, flutes: int = 20, capital: float = 13, spread: float = 1.5,
           colors: Ramp = STUCCO) -> None:
    """A Doric column without a base: a fluted, swelling shaft, a round cushion, a square slab.

    ``foot`` is the y of the middle of its lowest circle, ``tall`` its height with the capital,
    ``low`` and ``high`` its radius at the bottom and under the capital, which is ``spread``
    times as wide.
    """
    seed = (*seed, round(cx))
    slab = high * spread                         # half the width of the square slab
    part, cut_x, cut_y = pic.cut(cx - slab - 3, foot - tall - 2, 2 * slab + 6, tall + 14)
    shape = part.shape
    cx, foot = cx - cut_x, foot - cut_y
    y, x = grid(shape)
    dx = x - cx
    neck, cushion, plate = tall - capital, tall - capital * 0.46, tall
    levels = np.array([0, tall * 0.25, tall * 0.5, tall * 0.75, neck, neck + 1.2,
                       (neck + cushion) / 2, cushion - 1.0, cushion])
    radii = np.array([low, low - (low - high) * 0.16, low - (low - high) * 0.42,
                      low - (low - high) * 0.74, high, high + 0.8,
                      high + (slab - high) * 0.66, slab - 0.6, slab - 1.2])
    level = foot - y
    for _ in range(3):
        r = np.interp(np.clip(level, 0, cushion), levels, radii)
        around = np.sqrt(np.clip(1 - (dx / r) ** 2, 0, 1))
        level = foot - y + TILT * r * around
    body = (np.abs(dx) < r) & (level > 0) & (level < cushion)
    shaft = body & (level < neck)

    turn = np.arcsin(np.clip(dx / r, -1, 1))
    step = 2 * np.pi / flutes
    across = ((turn / step + 0.5) % 1) * 2 - 1          # -1 to 1 inside one flute
    rubbed = fractal(shape, (13, 4), "rubbed", *seed)
    depth = 1.15 * np.clip(1.5 - 1.4 * rubbed, 0.35, 1)
    normal = turn - np.where(shaft, depth * across, 0)
    rising = np.gradient(np.interp(np.arange(0, tall + 1), levels, radii))
    up = -np.interp(np.clip(level, 0, cushion), np.arange(0, tall + 1), rising)
    facing = (-np.sin(normal) * -SUN[0] + up * 0.45 * -SUN[1] + np.cos(normal) * SUN[2] * 1.02) \
        / np.sqrt(1 + 0.6 * up ** 2)
    value = AMBIENT + (1 - AMBIENT) * facing - 0.10
    value += 0.10 * (np.abs(across) > 0.80) * shaft * (rubbed < 0.62)
    value -= 0.10 * np.clip(turn, 0, 2)                 # the side away from the sun
    value += 0.18 * (fractal(shape, (30, 11), "age", *seed) - 0.5)
    grain = speckle(shape, "stucco", *seed, stretch=(2, 1))
    part.paint(body, tones(value, colors, grain, 0.035, steps=13))
    dice = rng("drums", *seed)
    for joint in np.cumsum(neck * (0.20 + 0.06 * dice.random(4))):      # drum on drum
        seam = shaft & (np.abs(level - joint) < 0.6) & (noise(shape, 4, "seam", *seed) > 0.35)
        part.shade(seam, 0.26)
    bare(part, shaft, 0.735, *seed, cell=11,
         more=0.12 * np.clip(1 - level / 26, 0, 1) - 0.05 * (level > tall * 0.6))
    part.shade(shaft, 0.26 * np.clip(1 - level / 12, 0, 1), (70, 50, 46))
    part.shade(shaft & (level > neck - 9), 0.34 * np.clip((level - neck + 9) / 9, 0, 1))
    # Painted rings where shaft and cushion meet
    for ring, paint in ((neck - 0.4, RED), (neck + 1.8, BLUE)):
        line = body & (np.abs(level - ring) < 0.8)
        part.paint(line, tones(value - 0.10, paint, grain, 0.05), 0.85)
    part.shade(body & (level > cushion - 1.6), 0.30)

    plate_top, plate_foot = foot - plate, foot - cushion + TILT * 2
    square = (np.abs(dx) < slab) & (y > plate_top) & (y < plate_foot)
    face = light(1.2 * fractal(shape, 5, "slab", *seed)) + 0.03
    face = face + 0.12 * (y < plate_top + 1.2) - 0.16 * (y > plate_foot - 1.2) \
        - 0.12 * (dx > slab - 1.4) + 0.08 * (dx < -slab + 1.2)
    part.paint(square, tones(face, colors, grain, 0.04, steps=13))
    bare(part, square, 0.74, "slab", *seed, cell=6)
    pic.put(part, cut_x, cut_y)


# ── Festive things ───────────────────────────────────────────────────────────

def swag(pic: Picture, points: Sequence[tuple[float, float]], *seed: object, thick: float = 2.6,
         colors: Ramp = LAUREL, blooms: int = 4, shadow: tuple[float, float] = (3, 4)) -> None:
    """A garland of leaves along a line of (x, y) points, flowers bound into it."""
    dice = rng("swag", *seed)
    if shadow != (0, 0):
        dark = distance(pic.shape, [(px + shadow[0], py + shadow[1]) for px, py in points],
                        thick + 2)
        pic.shade((dark < thick) & pic.mask, 0.32)
    line = np.array(points, float)
    lengths = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))))
    count = int(lengths[-1] / 1.25)
    spots = []
    for step in range(count):
        at = lengths[-1] * (step + dice.random()) / count
        px, py = np.interp(at, lengths, line[:, 0]), np.interp(at, lengths, line[:, 1])
        off_x, off_y = (dice.random(2) - 0.5) * thick * 1.5
        spots.append((px + off_x, py + off_y,
                      0.50 - 0.09 * off_y - 0.05 * off_x + 0.18 * (dice.random() - 0.5)))
    greenery.leaves(pic, spots, (greenery.SMALL_LEAF, greenery.TINY_LEAF, greenery.ROUND_LEAF),
                    colors, *seed)
    for index in range(blooms):
        at = lengths[-1] * (index + 0.3 + 0.4 * dice.random()) / blooms
        px, py = np.interp(at, lengths, line[:, 0]), np.interp(at, lengths, line[:, 1])
        kind = BLOOMS[index % 2]
        greenery.leaves(pic, [(px, py, 0.6)], (greenery.ROUND_LEAF,), kind, index, *seed, shade=0.3)
        greenery.dot(pic, round(px), round(py), (214, 168, 78) if index % 2 == 0 else (54, 26, 34))


def hanging(x0: float, x1: float, y: float, sag: float, count: int = 9
            ) -> list[tuple[float, float]]:
    """The curve of a garland hung up at both ends."""
    share = np.linspace(0, 1, count)
    return [(x0 + (x1 - x0) * t, y + sag * 4 * t * (1 - t)) for t in share]


def fillet(pic: Picture, x: float, y: float, long: float, *seed: object, colors: Ramp = RED,
           width: float = 1.0) -> None:
    """A woollen ribbon tied to a gift; it hangs down and turns in the wind."""
    dice = rng("fillet", x, y, *seed)
    sway = 1.4 * (dice.random() - 0.3)
    points = [(x, y), (x + sway, y + long * 0.35), (x - sway * 0.4, y + long * 0.7),
              (x + sway * 0.7, y + long)]
    line = distance(pic.shape, points, width + 4)
    pic.shade((distance(pic.shape, [(px + 1.5, py + 1) for px, py in points], width + 4) < width)
              & pic.mask, 0.24)
    py, _ = grid(pic.shape)
    pic.paint(line < width, tones(0.62 - 0.20 * np.sin((py - y) * 0.8), colors))

