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
SHADE_WALL = Ramp((34, 24, 34), (54, 40, 44), (82, 62, 56), (114, 88, 70), (150, 120, 92))
FLOOR = Ramp((52, 38, 40), (84, 62, 54), (122, 94, 72), (156, 126, 94), (184, 154, 118))
GARLIC = Ramp((120, 96, 94), (170, 146, 132), (212, 194, 172), (236, 222, 200), (250, 242, 224))
DRIED = Ramp((62, 60, 44), (90, 90, 56), (120, 118, 72), (150, 144, 94), (182, 172, 126))

WALL_HIGH = 74                      # from the ground to the eave
VENT = (52, 57)                     # the smoke hole in the roof
SMOKE = (VENT[0], VENT[1] - 3)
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
    edge = _bent(width, base - WALL_HIGH, 2.0, 1.6, "eave", *seed)
    crest = _bent(width, 29, 4.5, 1.6, "crest", *seed)
    back = _bent(width, 5, 3.5, 1.6, "back", *seed)
    roof_left, roof_right = 3, split + 7

    _shed(pic, split - 2, width - 5, base - 3, *seed)

    door_x = int(np.clip(door, 1, 3)) * T + T // 2
    window_x = left + 26 if door >= 2 else right - 38
    far = roofing.Slope(back, crest, roof_left, roof_right, 3.0, away=True)
    roofing.tile_slope(pic, far, "far", *seed, bright=-0.12, slipped=0.0)
    wall(pic, left, right, edge - 2, base - 6, *seed,
         worn=((right - 8, base - 26, 10, 14), (left + 5, base - 58, 9, 12),
               (window_x + 24, base - 32, 12, 9)))
    socle(pic, left, right, base, *seed)
    _splashed(pic, left, right, base, *seed)
    joinery.window(pic, window_x, base - 53, 15, 17, *seed, open_=(True, False))
    joinery.door(pic, door_x - 16, base - 59, 32, 58, *seed)
    niche_x = right - 11
    if right - door_x > 34:
        _niche(pic, niche_x, base - 34, *seed)

    front = roofing.Slope(crest, edge, roof_left, roof_right, 7.0)
    eave_shade(pic, edge, left, right, 11, *seed)
    ends = list(range(left + 6, right, 15))
    rafters(pic, edge, ends, *seed)
    _threshold(pic, door_x, base, *seed)
    for index, (x, thing) in enumerate(((window_x + 27, _garlic), (window_x + 34, _herbs),
                                        (window_x - 14, _herbs))):
        if abs(x - door_x) > 19:
            thing(pic, x, int(edge[x]) + 5, *seed, index)

    vent = VENT
    roofing.tile_slope(pic, front, "front", *seed, vent=vent)
    roofing.smoke_vent(pic, *vent, *seed)
    roofing.ridge(pic, crest, roof_left, roof_right, *seed)
    roofing.eave(pic, front, *seed)

    _broom(pic, door_x + 22, base, *seed)
    _bench(pic, window_x - 6, base + 3, 36, *seed)
    _vine(pic, door_x - 25, base + 2, edge, door_x + 30, *seed)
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


def _splashed(pic: Picture, left: int, right: int, base: int, *seed: object) -> None:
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


def _niche(pic: Picture, cx: int, y: int, *seed: object) -> None:
    """A little arch in the wall for Hermes of the door: a clay figure, a lamp, soot above."""
    shape = pic.shape
    py, px = grid(shape)
    soot = dome(shape, cx, y - 9, 5, 9)
    pic.shade((soot > 0) & (py < y - 6), 0.30 * soot, (60, 46, 48))
    arch = ((np.abs(px - cx) < 5) & (py > y - 6) & (py < y + 5)) \
        | (((px - cx) / 5) ** 2 + ((py - y + 6) / 4.6) ** 2 < 1)
    pic.paint(arch, tones(0.06 + 0.040 * np.clip(px - cx + 5, 0, 10), SHADE_WALL))
    body = (np.abs(px - cx) < 1.6 + 0.10 * (py - y + 5)) & (py > y - 4) & (py < y + 5)
    pic.paint(body, tones(0.62 - 0.14 * (px - cx), pottery.BUFF))
    head = dome(shape, cx, y - 5.4, 1.9, 2.1, 2)
    pic.paint(head > 0, tones(light(head), pottery.BUFF))
    joinery.beam(pic, cx - 7, y + 5, 14, 3, "shelf", *seed, colors=joinery.OLD_TIMBER, bright=0.08)
    pic.shade(box(shape, cx - 6, y + 8, 14, 2), 0.34)


def _garlic(pic: Picture, x: int, y: int, *seed: object) -> None:
    """A braid of garlic drying under the eave."""
    dice = rng("garlic", *seed)
    pic.shade(box(pic.shape, x, y + 3, 5, 19), 0.26)
    greenery.dot(pic, x, y - 1, (92, 72, 54))
    for step in range(6):
        for side in (-1, 1):
            cx, cy = x + side * 1.7 + 0.5, y + 2 + step * 3.0 + (side > 0) * 1.2
            bulb = dome(pic.shape, cx, cy, 2.1, 1.9, 2)
            tone = light(bulb) + 0.05 + 0.10 * (dice.random() - 0.5) - 0.05 * side
            pic.paint(bulb > 0, tones(tone, GARLIC))
        greenery.dot(pic, x, y + 3 + step * 3, (150, 128, 92))


def _herbs(pic: Picture, x: int, y: int, *seed: object) -> None:
    """A bunch of oregano hung up head down."""
    dice = rng("herbs", *seed)
    pic.shade(box(pic.shape, x - 1, y + 4, 7, 12), 0.24)
    for blade in range(9):
        lean, length = (blade - 4) * 0.9, 9 + 4 * dice.random()
        for step in range(int(length)):
            along = step / length
            greenery.dot(pic, round(x + lean * along ** 1.3), y + step,
                         greenery.ramp_color(DRIED, 0.3 + 0.5 * along * dice.random() + 0.10
                                             - 0.05 * lean))
    for dx in (-1, 0, 1):
        greenery.dot(pic, x + dx, y + 2, (170, 142, 98))


def _broom(pic: Picture, x: int, base: int, *seed: object) -> None:
    """A besom leaning beside the door."""
    shape = pic.shape
    shadow = distance(shape, [(x + 3, base - 30), (x + 5, base - 6)])
    pic.shade((shadow < 1.6) & pic.mask, 0.26)
    joinery.pole(pic, [(x - 1, base - 37, 1.0), (x + 2, base - 11, 1.1)], "stick", *seed,
                 colors=joinery.OLD_TIMBER)
    dice = rng("broom", *seed)
    for twig in range(11):
        lean, length = (twig - 5) * 0.55, 10 + 2.5 * dice.random()
        for step in range(int(length)):
            greenery.dot(pic, round(x + 2 + lean * step / length * 1.2), base - 11 + step,
                         greenery.ramp_color(joinery.REED, 0.62 - 0.05 * twig
                                             - 0.25 * (step in (2, 3)) + 0.2 * dice.random()))


def _bench(pic: Picture, x: int, base: int, length: int, *seed: object) -> None:
    """A plank on two stones under the window, with a jug and a bowl of olives on it."""
    shape = pic.shape
    seat = base - 14
    pic.shade(box(shape, x + 1, seat + 2, length + 3, 11) & pic.mask, 0.46)
    for lx in (x + 5, x + length - 6):
        rock = dome(shape, lx, base - 4, 5.4, 6.4, 4.2)
        rock = np.minimum(rock, 3.4) + 0.8 * noise(shape, 3, "leg", lx) * (rock > 0)
        pic.paint((rock > 0.8) & (grid(shape)[0] > seat + 2),
                  tones(light(rock) - 0.16, FIELDSTONES[0], speckle(shape, "leg", lx), 0.06))
    joinery.beam(pic, x, seat - 4, length, 5, "seat", *seed, colors=joinery.OLD_TIMBER, bright=0.16)
    joinery.beam(pic, x, seat + 1, length, 3, "rim", *seed, colors=joinery.OLD_TIMBER, bright=-0.10)
    pic.shade(box(shape, x + 6, seat - 3, 12, 3), 0.25)
    pottery.jug(pic, x + 9, seat - 1, 15, *seed, colors=pottery.TERRACOTTA)
    pottery.vessel(pic, x + 24, seat - 1, pottery.scaled(pottery.BOWL, 5, 6), pottery.BUFF, *seed,
                   fill=(70, 76, 46))


def _vine(pic: Picture, x: int, base: int, edge: Array, reach: int, *seed: object) -> None:
    """An old grape vine that climbs beside the door and roofs it with its leaves."""
    dice = rng("vine", *seed)
    top = int(edge[x]) + 6
    wood = greenery.STEM
    shadow = distance(pic.shape, [(x + 5, base - 6), (x + 4, base - 34), (x + 8, top + 6)])
    pic.shade((shadow < 2.4) & pic.mask, 0.26)
    joinery.pole(pic, [(x - 3, base + 1, 2.0), (x + 1, base - 5, 2.6)], "root", *seed, colors=wood)
    joinery.pole(pic, [(x + 5, base + 1, 1.6), (x + 1, base - 6, 2.4)], "root r", *seed,
                 colors=wood)
    joinery.pole(pic, [(x + 1, base - 3, 3.0), (x - 1, base - 17, 2.5), (x + 2, base - 32, 2.1),
                       (x, top + 6, 1.9), (x + 5, top - 1, 1.6)], "trunk", *seed, colors=wood)
    joinery.pole(pic, [(x + 1, base - 5, 1.6), (x + 3, base - 20, 1.4), (x - 1, base - 36, 1.3),
                       (x - 6, top + 4, 1.2)], "second", *seed, colors=wood)
    # A pole on two brackets carries the canes over the door
    joinery.pole(pic, [(x - 8, top - 1, 1.4), (reach, top - 2, 1.4)], "trellis", *seed)
    clumps = []
    place = x - 9.0
    while place < reach + 2:
        over = np.sin(np.pi * np.clip((place - x + 9) / (reach - x + 11), 0, 1))
        clumps.append((place, top - 1 + 3.5 * dice.random() - 1.5 * over,
                       5.5 + 3 * dice.random(), 4.2 + 2.6 * over * dice.random()))
        place += 5.5 + 3.5 * dice.random()
    # First the shade the leaves throw on wall and door, then the leaves
    y, _ = grid(pic.shape)
    fallen = np.zeros(pic.shape, bool)
    leafy = noise(pic.shape, 3, "leafy", *seed)
    for cx, cy, rx, ry in clumps:
        dark = dome(pic.shape, cx + 4, cy + 7, rx + 1, ry + 3)
        fallen |= (dark > 0.55 * leafy) & (y > cy)
    pic.shade(fallen & pic.mask, 0.32)
    spots = []
    for cx, cy, rx, ry in clumps:
        spots += greenery.clump(cx, cy, rx, ry, int(rx * ry * 0.36), *seed)
    for cx, long in ((x - 8, 13), (reach - 4, 6), (reach - 15, 8)):    # canes hang down
        for step in range(long // 3):
            spots.append((cx + 2.4 * np.sin(step * 1.7), top + 5 + step * 3.2,
                          0.5 - 0.02 * step + 0.12 * (dice.random() - 0.5)))
    greenery.leaves(pic, sorted(spots, key=lambda spot: spot[1] + 4 * spot[2]),
                    (greenery.VINE_LEAF_SMALL, greenery.VINE_LEAF, greenery.VINE_LEAF_SMALL,
                     greenery.ROUND_LEAF), greenery.VINE, *seed)
    for cx in (x + 8, x + 19, reach - 9, reach - 1):
        greenery.grapes(pic, int(cx), top + 5 + int(dice.integers(0, 4)), *seed)


def _shed(pic: Picture, left: int, right: int, base: int, *seed: object) -> None:
    """An open shelter leaning on the house: reed roof on posts, firewood and jars inside."""
    width = pic.shape[1]
    foot = _bent(width, base - 50, 0, 2.0, "shed", *seed)
    top = _bent(width, base - 106, 1, 1.4, "shed top", *seed)
    y, x = grid(pic.shape)
    within = (x > left) & (x < right - 2)
    floor = base - 20                           # where the back wall meets the ground
    # The back wall: fieldstone, a last bit of sun on its foot, night under the roof
    blocks = lay_courses(left, right, base - 56, floor + 1, (8, 13), "back", *seed)
    color, stones = stonework(fit(pic.shape, blocks, "back", *seed), "back", *seed)
    rear = within & (y > base - 54) & (y <= floor)
    pic.paint(rear, (58, 44, 46))
    pic.paint(rear & stones, color)
    dark = 0.76 - 0.44 * np.clip((y - base + 48) / 32, 0, 1) ** 1.5 \
        - 0.10 * np.clip((x - left) / (right - left), 0, 1)
    pic.shade(rear, dark, (30, 22, 34))
    # The trodden floor is lit from the front
    ground = within & (y > floor) & (y < base - 1)
    into = (y - floor) / (base - floor)
    earth = 0.20 + 0.42 * into + 0.3 * (fractal(pic.shape, (4, 9), "floor", *seed) - 0.5)
    pic.paint(ground, tones(earth, FLOOR, speckle(pic.shape, "floor", stretch=(1, 2)), 0.06))
    pic.shade(within & (y > floor) & (y < floor + 3), 0.45)
    pic.shade(ground & (x < left + 7), 0.35)
    fringe = within & (y >= base - 1) & (y < base + 1.5 * noise(pic.shape, (99, 4), "sill", *seed))
    pic.color[fringe], pic.alpha[fringe] = FLOOR.dark, 0.6
    pic.shade((dome(pic.shape, right - 15, base - 7, 15, 5) > 0) & ground, 0.4)
    pottery.pithos(pic, right - 17, base - 7, 34, *seed, bright=-0.08)
    dice = rng("shed", *seed)
    logs = []
    for row in range(5):
        cx = left + 6 + (row % 2) * 3.0
        while cx < left + 25 - row * 1.4:
            r = 3.0 + 1.1 * dice.random()
            logs.append((cx, base - 9 - row * 5.6, r))
            cx += r * 1.86 + 0.3
    pic.shade(box(pic.shape, left + 4, base - 7, 25, 3) & ground, 0.35)
    pic.paint(box(pic.shape, left + 3, base - 31, 21, 25), (44, 32, 36))
    joinery.log_ends(pic, logs, "shed", *seed)
    pic.shade(within & (y > base - 54) & (y < base) & (pic.alpha > 0.9),
              0.60 * np.clip(1 - (y - base + 50) / 30, 0, 1))
    joinery.pole(pic, [(right - 4, base + 3, 3.2), (right - 5, base - 26, 2.7),
                       (right - 4, base - 52, 2.6)], "post", *seed)
    roof = roofing.Slope(top, foot, left - 4, right + 3, 3)
    roofing.thatch_slope(pic, roof, *seed)
    # Poles and stones hold the reed down in the winter storms
    for share, tilt in ((0.30, 2.0), (0.72, -1.5)):
        height = base - 106 + 56 * share
        joinery.pole(pic, [(left + 4, height + tilt, 1.4), (right + 2, height - tilt, 1.3)],
                     "weight", share, *seed, colors=joinery.OLD_TIMBER)
        for px in (left + 16 + 20 * share, right - 8 - 10 * share):
            rock = dome(pic.shape, px, height - 1, 4, 3, 2.6)
            pic.shade((dome(pic.shape, px + 1, height + 1, 5, 3.4) > 0) & pic.mask, 0.36)
            pic.paint(rock > 0.3, tones(light(rock) - 0.10, FIELDSTONES[0],
                                        speckle(pic.shape, "stone", px), 0.06))


def farmhouse_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    """The ground plan: the house and the shed set back beside it."""
    split, base = w * T - 70, h * T - 8
    return [(10, base - 78, split - 10, 80), (split, base - 70, 66, 66)]
