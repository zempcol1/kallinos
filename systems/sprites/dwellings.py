"""Village houses of mudbrick on a fieldstone foot, limewashed and tiled.

Everything here is on the single pixel grid (see ``paint``). A house is painted back to
front: the far roof slope, the front slope, the wall with its door and windows, then the
shade of the eave over it and at last what the people who live there have put outside.
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, joinery, pottery, roofing
from systems.sprites.masonry import FIELDSTONES, fit, joints, lay_courses, stonework
from systems.sprites.paint import (
    Array, Picture, box, distance, dome, fractal, grid, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

LIME = Ramp((132, 110, 104), (178, 158, 138), (212, 196, 166), (230, 217, 188), (244, 234, 210))
MUDBRICK = Ramp((92, 62, 50), (128, 92, 66), (162, 124, 86), (190, 154, 112), (214, 182, 142))
OCHRE_RED = Ramp((92, 42, 42), (126, 60, 52), (154, 82, 66), (178, 108, 86), (200, 140, 114))

SOCLE = 15                          # height of the fieldstone foot
BAND = 11                           # height of the painted band above it


def wall(pic: Picture, left: int, right: int, top: Array, base: int, *seed: object,
         worn: tuple[tuple[float, float, float, float], ...] = (),
         band: Ramp = OCHRE_RED) -> None:
    """A limewashed mudbrick wall between two columns, from ``top`` (per column) to ``base``.

    ``worn`` are (x, y, rx, ry) places where the limewash has come off for sure.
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
    lime = tones(value, LIME, speckle(shape, "lime", *seed, stretch=(1, 2)), 0.035, steps=13)
    lime = mix(lime, (150, 138, 96), 0.22 * np.clip(1 - (up - SOCLE) / 20, 0, 1)
               * (noise(shape, 11, "damp", *seed) > 0.5))

    # The painted band, renewed every few years and rubbed off since
    edge = SOCLE + BAND + 1.4 * (noise(shape, (99, 15), "band", *seed) - 0.5)
    faded = fractal(shape, 6, "faded", *seed)
    painted = (up < edge) & (faded > 0.36)
    line = (np.abs(up - edge - 3.4) < 0.9) & (faded > 0.42)
    band_color = tones(value - 0.16, band, speckle(shape, "band", *seed, stretch=(1, 3)), 0.06)
    lime = np.where(painted[..., None], mix(lime, band_color, 0.62 + 0.3 * faded[..., None]), lime)
    lime = np.where(line[..., None], mix(lime, band_color, 0.62), lime)

    flakes = 0.72 * fractal(shape, 14, "flakes", *seed) + 0.28 * noise(shape, 4, "chips", *seed)
    flakes += 0.13 * np.clip(1 - (up - SOCLE) / 16, 0, 1)
    for wx, wy, rx, ry in worn:
        flakes += 0.38 * dome(shape, wx, wy, rx, ry)
    bare = flakes > 0.70
    shell = ~bare
    pic.paint(where, np.where(bare[..., None], color, lime))
    # The shell of lime has a thickness: it shades the bricks below it and has a lit rim
    shaded = bare & (_shifted(shell, 1, 0) | _shifted(shell, 0, 1) | _shifted(shell, 1, 1))
    pic.shade(where & shaded, 0.40)
    rim = shell & (_shifted(bare, -1, 0) | _shifted(bare, 0, -1))
    pic.color = np.where((where & rim)[..., None], mix(pic.color, LIME.glow, 0.45), pic.color)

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


def _bent(width: int, y: float, sag: float, wobble: float, *seed: object) -> Array:
    """A line across the picture that hangs through in the middle and is nowhere straight."""
    x = np.linspace(-1, 1, width)
    bumps = noise((1, width), (1, 34), "bent", *seed)[0] - 0.5
    return y + sag * (1 - x ** 2) + wobble * 2 * bumps


@cached
def farmhouse(w: int = 7, h: int = 6, variant: int = 0, door: int = 3) -> object:
    """The house of a small farmer, designed for 7x6 tiles: one tiled room, one open shed.

    ``door`` is the tile column of the door (1 to 3).
    """
    pic = Picture(w * T, h * T)
    seed = ("farmhouse", variant)
    width, height = w * T, h * T
    base = height - 8                                   # where the walls meet the ground
    split = width - 70                                  # the house left of it, the shed right
    left, right = 10, split
    eave_y = base - 66
    edge = _bent(width, eave_y, 1.5, 1.4, "eave", *seed)
    crest = _bent(width, 33, 4.0, 1.2, "crest", *seed)
    back = _bent(width, 9, 3.0, 1.2, "back", *seed)
    roof_left, roof_right = 3, split + 7

    _shed(pic, split - 2, width - 5, base - 4, *seed)

    far = roofing.Slope(back, crest, roof_left, roof_right, 3.0, away=True)
    roofing.tile_slope(pic, far, "far", *seed, bright=-0.12, slipped=0.0)
    wall(pic, left, right, edge - 2, base - 6, *seed,
         worn=((right - 9, base - 24, 11, 13), (left + 6, base - 48, 9, 12),
               (left + 52, base - 27, 13, 8)))
    socle(pic, left, right, base, *seed)

    door_x = int(np.clip(door, 1, 3)) * T + T // 2 - 16
    window_x = left + 30 if door >= 2 else right - 40
    joinery.window(pic, window_x, base - 47, 15, 16, *seed, open_=(True, False))
    joinery.door(pic, door_x, base - 51, 32, 50, *seed)

    front = roofing.Slope(crest, edge, roof_left, roof_right, 7.0)
    eave_shade(pic, edge, left, right, 11, *seed)
    rafters(pic, edge, list(range(left + 6, right, 15)), *seed)
    vent = (roof_left + 48, 62)
    roofing.tile_slope(pic, front, "front", *seed, vent=vent)
    roofing.smoke_vent(pic, *vent, *seed)
    roofing.ridge(pic, crest, roof_left, roof_right, *seed)
    roofing.eave(pic, front, *seed)
    _threshold(pic, door_x + 16, base, *seed)
    pic.outline()
    return pic.surface()


def _threshold(pic: Picture, cx: int, base: int, *seed: object) -> None:
    """A slab before the door, hollowed by generations of feet."""
    shape = pic.shape
    y, x = grid(shape)
    slab = (np.abs(x - cx) < 20 - 0.4 * np.abs(y - base - 1)) & (y > base - 3) & (y < base + 6)
    hollow = 2.5 * dome(shape, cx + 1, base - 1, 13, 5) + 0.8 * fractal(shape, 5, "slab", *seed)
    value = light(-hollow) - 0.02 - 0.26 * (y > base + 2.6)
    pic.paint(slab, tones(value, FIELDSTONES[0], speckle(shape, "slab", *seed), 0.05))
    pic.shade(slab & (y > base + 2.2) & (y < base + 3.2), 0.25)


def _shed(pic: Picture, left: int, right: int, base: int, *seed: object) -> None:
    """An open shelter leaning on the house: reed roof on posts, firewood and jars inside."""
    width = pic.shape[1]
    foot = _bent(width, base - 45, 0, 2.0, "shed", *seed)
    top = _bent(width, base - 104, 1, 1.4, "shed top", *seed)
    y, x = grid(pic.shape)
    inside = (x > left) & (x < right - 3) & (y > base - 48) & (y < base)
    gloom = 0.10 + 0.34 * np.clip((y - base + 40) / 40, 0, 1) ** 2 \
        + 0.10 * (fractal(pic.shape, 7, "gloom", *seed) - 0.5)
    pic.paint(inside, tones(gloom, Ramp((34, 24, 34), (58, 42, 44), (88, 66, 56), (120, 92, 70),
                                        (150, 120, 92))))
    pottery.pithos(pic, right - 19, base - 1, 34, *seed, bright=-0.12)
    roof = roofing.Slope(top, foot, left - 4, right + 3, 3)
    pic.shade(inside, 0.45 * np.clip(1 - (y - base + 48) / 34, 0, 1))
    joinery.pole(pic, [(right - 4, base + 2, 3.2), (right - 5, base - 26, 2.7),
                       (right - 4, base - 48, 2.6)], "post", *seed)
    roofing.thatch_slope(pic, roof, *seed)


def farmhouse_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    """The ground plan: the house and the shed set back beside it."""
    split, base = w * T - 70, h * T - 8
    return [(10, base - 78, split - 10, 80), (split, base - 70, 66, 66)]
