"""The shell of a house: mudbrick walls on a fieldstone foot, and how weather and roof mark them.

Everything here is on the single pixel grid (see ``paint``). The parts are painted straight
onto the :class:`~systems.sprites.paint.Picture` of a house; ``base`` is always the y where
its walls meet the ground, ``edge`` the y of its eave, one per column.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from systems.sprites import joinery, roofing
from systems.sprites.masonry import FIELDSTONES, fit, joints, lay_courses, stonework
from systems.sprites.paint import (
    Array, Picture, box, distance, dome, fractal, grid, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp

LIME = Ramp((132, 110, 104), (178, 158, 138), (212, 196, 166), (230, 217, 188), (244, 234, 210))
MUDBRICK = Ramp((92, 62, 50), (128, 92, 66), (162, 124, 86), (190, 154, 112), (214, 182, 142))
OCHRE_RED = Ramp((92, 42, 42), (126, 60, 52), (154, 82, 66), (178, 108, 86), (200, 140, 114))

FLOOR = Ramp((52, 38, 40), (84, 62, 54), (122, 94, 72), (156, 126, 94), (184, 154, 118))

SOCLE = 15                          # height of the fieldstone foot
BAND = 11                           # height of the painted band above it

Patch = tuple[float, float, float, float]               # x, y, half width, half height


def wall(pic: Picture, left: int, right: int, top: Array, base: int, *seed: object,
         worn: Sequence[Patch] = (), band: Ramp | None = OCHRE_RED, wash: Ramp = LIME,
         care: float = 0.0) -> None:
    """A limewashed mudbrick wall between two columns, from ``top`` (per column) to ``base``.

    ``worn`` are (x, y, rx, ry) places where the limewash has come off for sure; ``care``
    (0 to 0.3) is how well people keep up the rest of it. ``wash`` is what it is coated
    with, ``band`` the paint at its foot.
    """
    shape = pic.shape
    y, x = grid(shape)
    where = (x > left) & (x < right) & (y > top[None, :]) & (y < base)
    up = base - y

    # Mudbrick: soft-edged courses, straw in the clay
    course = np.floor((up - SOCLE) / 7)
    shift = (course % 2) * 8 + 2 * noise(shape, 30, "bond", *seed)
    along, across = (x + shift) % 16, (up - SOCLE) % 7
    seam = (along < 1.2) | (across < 1.1)
    ident = (course * 31 + np.floor((x + shift) / 16) * 17).astype(int) % 61
    clay = 0.46 + 0.22 * (rng("bricks", *seed).random(61)[ident] - 0.5) \
        + 0.3 * (fractal(shape, 6, "clay", *seed) - 0.5) - 0.20 * seam
    color = tones(clay, MUDBRICK, speckle(shape, "straw", *seed, stretch=(1, 3)), 0.09)

    # Limewash over it, trowelled by hand, streaked by rain, dirty at the foot
    relief = 2.4 * fractal(shape, (13, 19), "trowel", *seed)
    streak = fractal(shape, (46, 4), "rain", *seed)
    value = light(relief) - 0.05 + 0.20 * (fractal(shape, 34, "lime", *seed) - 0.5)
    value -= 0.30 * np.clip(streak - 0.56, 0, 1) * np.clip(1.2 - (y - top[None, :]) / 60, 0, 1)
    value -= 0.16 * np.clip(1 - (up - SOCLE) / 26, 0, 1) * (0.5 + noise(shape, 8, "mud", *seed))
    lime = tones(value, wash, speckle(shape, "lime", *seed, stretch=(1, 2)), 0.035, steps=13)
    lime = mix(lime, (150, 138, 96), 0.22 * np.clip(1 - (up - SOCLE) / 20, 0, 1)
               * (noise(shape, 11, "damp", *seed) > 0.5))

    # The painted band, renewed every few years and rubbed off since
    edge = SOCLE + BAND + 1.4 * (noise(shape, (99, 15), "band", *seed) - 0.5)
    faded = fractal(shape, 6, "faded", *seed)
    painted = (up < edge) & (faded > 0.36 - care)
    line = (np.abs(up - edge - 3.4) < 0.9) & (faded > 0.42 - care)
    if band:
        band_color = tones(value - 0.16, band, speckle(shape, "band", *seed, stretch=(1, 3)), 0.06)
        lime = np.where(painted[..., None],
                        mix(lime, band_color, 0.62 + 0.3 * faded[..., None]), lime)
        lime = np.where(line[..., None], mix(lime, band_color, 0.62), lime)

    flakes = 0.72 * fractal(shape, 14, "flakes", *seed) + 0.28 * noise(shape, 4, "chips", *seed)
    flakes += 0.13 * np.clip(1 - (up - SOCLE) / 16, 0, 1)
    for wx, wy, rx, ry in worn:
        flakes += 0.38 * dome(shape, wx, wy, rx, ry)
    bare = flakes > 0.70 + care
    shell = ~bare
    pic.paint(where, np.where(bare[..., None], color, lime))
    # The shell of lime has a thickness: it shades the bricks below it and has a lit rim
    shaded = bare & (_shifted(shell, 1, 0) | _shifted(shell, 0, 1) | _shifted(shell, 1, 1))
    pic.shade(where & shaded, 0.40)
    rim = shell & (_shifted(bare, -1, 0) | _shifted(bare, 0, -1))
    pic.color = np.where((where & rim)[..., None], mix(pic.color, wash.glow, 0.45), pic.color)

    # Cracks run out of the worn places
    dice = rng("cracks", *seed)
    for wx, wy, rx, ry in worn:
        cx, cy, angle = wx, wy + ry * 0.6, 1.0 + dice.random()
        points = [(cx, cy)]
        for _ in range(4):
            angle += (dice.random() - 0.5) * 1.6
            cx, cy = cx + 5 * np.cos(angle), cy + 5 * abs(np.sin(angle))
            points.append((cx, cy))
        pic.shade(where & shell & (distance(shape, points) < 0.6) & (up > SOCLE), 0.32)


def socle(pic: Picture, left: int, right: int, base: int, *seed: object) -> None:
    """The fieldstone foot that keeps the mudbrick dry; its lower edge is uneven."""
    height = SOCLE + 6
    foot = Picture(right - left + 8, height)
    blocks = lay_courses(3, foot.shape[1] - 3, 3, height + 1, (8.5, 15), "socle", *seed)
    color, stones = stonework(fit(foot.shape, blocks, "socle", *seed), "socle", *seed)
    y, x = grid(foot.shape)
    upper = 3.0 + 2.0 * noise(foot.shape, (99, 7), "upper", *seed)
    whole = (x > 4) & (x < foot.shape[1] - 4) & (y > upper) & (
        y < SOCLE + 3.2 + 2.2 * noise(foot.shape, (99, 9), "sunk", *seed))
    foot.paint(whole, joints(foot.shape, "socle", *seed))
    foot.paint(whole & stones, color)
    foot.outline(0.4, 0.0)
    pic.stamp(foot, left - 4, base - SOCLE - 3)


def _shifted(mask: Array, down: int, right: int) -> Array:
    """The mask moved by a pixel or so; what comes in from outside is empty."""
    moved = np.roll(mask, (down, right), (0, 1))
    if down > 0:
        moved[:down] = False
    elif down < 0:
        moved[down:] = False
    if right > 0:
        moved[:, :right] = False
    elif right < 0:
        moved[:, right:] = False
    return moved


def eave_shade(pic: Picture, edge: Array, left: int, right: int, depth: float,
               *seed: object) -> None:
    """The shadow an overhanging roof throws on the wall: deep, with a soft lower border."""
    y, x = grid(pic.shape)
    under = y - edge[None, :] + 1.6 * (noise(pic.shape, (99, 11), "shade", *seed) - 0.5)
    inside = (x > left) & (x < right) & (under > 0) & pic.mask
    pic.shade(inside & (under < depth), 0.52 - 0.12 * np.clip(under / depth, 0, 1))
    pic.shade(inside & (under >= depth) & (under < depth + 2), 0.24)


def rafters(pic: Picture, edge: Array, places: list[int], *seed: object) -> None:
    """The ends of the roof beams under the eave, each with a slanting shadow on the wall."""
    shape = pic.shape
    dice = rng("rafters", *seed)
    y, x = grid(shape)
    for place in places:
        px = place + int(dice.integers(-1, 2))
        top = int(edge[np.clip(px, 0, shape[1] - 1)]) + 2
        fallen = (x > px - 2 + (y - top) * 0.45) & (x < px + 4 + (y - top) * 0.45) \
            & (y > top + 4) & (y < top + 13)
        pic.shade(fallen & pic.mask, 0.22)
        end = box(shape, px - 2.5, top, 5, 5)
        pic.paint(end, tones(0.34 + 0.16 * (y < top + 1) - 0.18 * (y > top + 4)
                             - 0.14 * (x > px + 1.5), joinery.TIMBER,
                             speckle(shape, "end", px, *seed), 0.10))


def bent(width: int, y: float, sag: float, wobble: float, *seed: object) -> Array:
    """A line across the picture that hangs through in the middle and is nowhere straight."""
    x = np.linspace(-1, 1, width)
    bumps = noise((1, width), (1, 34), "bent", *seed)[0] - 0.5
    return y + sag * (1 - x ** 2) + wobble * 2 * bumps


def threshold(pic: Picture, cx: int, base: int, *seed: object) -> None:
    """A slab before the door, hollowed by generations of feet."""
    shape = pic.shape
    y, x = grid(shape)
    slab = (np.abs(x - cx) < 20 - 0.4 * np.abs(y - base - 1)) & (y > base - 3) & (y < base + 6)
    hollow = 2.5 * dome(shape, cx + 1, base - 1, 13, 5) + 0.8 * fractal(shape, 5, "slab", *seed)
    value = light(-hollow) - 0.02 - 0.26 * (y > base + 2.6)
    pic.paint(slab, tones(value, FIELDSTONES[0], speckle(shape, "slab", *seed), 0.05))
    pic.shade(slab & (y > base + 2.2) & (y < base + 3.2), 0.25)


def splashed(pic: Picture, left: int, right: int, base: int, *seed: object) -> None:
    """Rain throws earth against the foot of the wall; stones and sherds gather there."""
    shape = pic.shape
    dice = rng("splash", *seed)
    y, x = grid(shape)
    up = base - y
    reach = 9 + 15 * fractal(shape, (99, 9), "splash", *seed)
    mud = np.clip(1 - up / reach, 0, 1) * (0.55 + 0.45 * noise(shape, 3, "drops", *seed))
    pic.color = np.where(((x > left - 4) & (x < right + 4) & pic.mask)[..., None],
                         mix(pic.color, (116, 84, 62), 0.62 * mud), pic.color)
    for _ in range(7):
        cx, rx = left + dice.random() * (right - left), 2.5 + 2.8 * dice.random()
        cy = base + 2.4 + dice.random()
        rock = dome(shape, cx, cy, rx, rx * 0.68, rx * 0.6)
        pic.shade((dome(shape, cx + 1, cy - 1, rx + 1.4, rx * 0.8) > 0) & pic.mask, 0.35)
        kind = roofing.TILE_RED if dice.random() < 0.35 else FIELDSTONES[int(dice.integers(3))]
        pic.paint(rock > 0.3, tones(light(rock) - 0.12, kind, speckle(shape, "bit", cx), 0.06))


def open_front(pic: Picture, left: int, right: int, base: int, high: int, *seed: object) -> Array:
    """The inside of an open shed: a fieldstone wall in the dark, a floor the sun reaches.

    ``high`` is how far up we look in below the roof. Returns where the floor is.
    """
    shape = pic.shape
    y, x = grid(shape)
    within = (x > left) & (x < right - 2)
    floor = base - 20                           # where the back wall meets the ground
    blocks = lay_courses(left, right, base - high - 2, floor + 1, (8, 13), "back", *seed)
    color, stones = stonework(fit(shape, blocks, "back", *seed), "back", *seed)
    rear = within & (y > base - high) & (y <= floor)
    pic.paint(rear, (58, 44, 46))
    pic.paint(rear & stones, color)
    dark = 0.76 - 0.44 * np.clip((y - base + 48) / 32, 0, 1) ** 1.5 \
        - 0.10 * np.clip((x - left) / (right - left), 0, 1)
    pic.shade(rear, dark, (30, 22, 34))
    ground = within & (y > floor) & (y < base - 1)
    into = (y - floor) / (base - floor)
    earth = 0.20 + 0.42 * into + 0.3 * (fractal(shape, (4, 9), "floor", *seed) - 0.5)
    pic.paint(ground, tones(earth, FLOOR, speckle(shape, "floor", stretch=(1, 2)), 0.06))
    pic.shade(within & (y > floor) & (y < floor + 3), 0.45)
    pic.shade(ground & (x < left + 7), 0.35)
    fringe = within & (y >= base - 1) & (y < base + 1.5 * noise(shape, (99, 4), "sill", *seed))
    pic.color[fringe], pic.alpha[fringe] = FLOOR.dark, 0.6
    return ground
