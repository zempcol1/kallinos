"""What stands in yards and on squares: the well, benches, jars, firewood.

Everything here is on the single pixel grid (see ``paint``).
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import joinery, pottery
from systems.sprites.masonry import FIELDSTONES, fit, joints, lay_courses, stonework
from systems.sprites.paint import (
    Array, Picture, box, distance, dome, fractal, grid, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

# Limestone from the quarry, worn smooth
CARVED = Ramp((88, 76, 72), (134, 120, 106), (178, 163, 138), (208, 195, 168), (232, 222, 196))
ROPE = Ramp((84, 62, 46), (126, 98, 66), (168, 138, 94), (200, 174, 126), (224, 204, 160))
WET = (52, 50, 66)
GAP_SHADE = (34, 26, 40)            # under a bench: see-through, the ground shows


def _ellipse(pic: Picture, cx: float, cy: float, rx: float, ry: float) -> Array:
    y, x = grid(pic.shape)
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1


def _rope(pic: Picture, points: list[tuple[float, float]]) -> None:
    """A twisted rope, one pixel wide with a shaded side."""
    near = distance(pic.shape, points)
    y, _ = grid(pic.shape)
    pic.paint(near < 0.75, tones(0.62 - 0.26 * ((y % 3) < 1), ROPE))


# ── The well ─────────────────────────────────────────────────────────────────

@cached
def well(w: int = 2, h: int = 2, variant: int = 0) -> object:
    """A carved wellhead on a round step, with a pulley between two posts."""
    pic = Picture(w * T, h * T)
    seed = ("well", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, cy = pic.shape[1] / 2, h * T - 17

    # The step: slabs laid in a ring, wet where the bucket is set down
    angle = np.arctan2((y - cy) * 2.2, x - cx)
    rim = 1 + 0.05 * (noise((1, 64), (1, 5), "ring", *seed)[0][
        ((angle + np.pi) / (2 * np.pi) * 62).astype(int)] - 0.5)
    step_top = ((x - cx) / (29.5 * rim)) ** 2 + ((y - cy) / (13 * rim)) ** 2 < 1
    step_face = np.zeros(shape, bool)
    for drop in range(1, 5):
        step_face[drop:] |= step_top[:-drop]
    step_face &= ~step_top
    sector = np.floor((angle + 0.3) / (2 * np.pi) * 9).astype(int) % 9
    into = np.abs(((angle + 0.3) / (2 * np.pi) * 9) % 1 - 0.5)
    own = rng("slabs", *seed).random(9)[sector]
    stone = light(1.8 * fractal(shape, 7, "step", *seed)) - 0.04 + 0.13 * (own - 0.5)
    grain = speckle(shape, "step", *seed, stretch=(1, 2))
    pic.paint(step_face, tones(stone - 0.30, FIELDSTONES[2], grain, 0.05))
    pic.paint(step_top, tones(stone + 0.02, FIELDSTONES[2], grain, 0.05))
    reach = np.hypot(x - cx, (y - cy) * 2.2)
    pic.shade((step_top | step_face) & (into > 0.5 - 0.7 / (reach * 0.698 + 1)), 0.42)
    lip = step_top & ~_moved_up(step_top)
    pic.color = np.where(lip[..., None], mix(pic.color, FIELDSTONES[2].glow, 0.4), pic.color)
    puddle = _ellipse(pic, cx + 15, cy + 7, 11, 4.5) & (noise(shape, 5, "wet", *seed) > 0.32)
    pic.shade(puddle & (step_top | step_face), 0.42, WET)
    glint = puddle & step_top & (noise(shape, (1.5, 6), "glint", *seed) > 0.74)
    pic.paint(glint, (176, 188, 196), 0.7)
    pic.shade(_ellipse(pic, cx + 3, cy + 1, 21, 9.5) & step_top, 0.36)

    # Posts stand on the step beside the wellhead, the beam rests in their forks
    for side in (-1, 1):
        px = cx + side * 23
        pic.shade(_ellipse(pic, px + 2, cy + 1, 5, 2.4) & pic.mask, 0.4)
        joinery.pole(pic, [(px, cy + 1, 2.7), (px - side * 1.0, cy - 22, 2.3),
                           (px - side * 1.5, 7, 2.1)], "post", side, *seed)
        joinery.pole(pic, [(px - side * 1.5, 11, 1.8), (px + side * 2.4, 3, 1.4)], "fork", side,
                     *seed)
    joinery.pole(pic, [(cx - 27, 8.5, 2.2), (cx, 7.5, 2.0), (cx + 28, 8, 2.3)], "beam", *seed)

    # The wellhead, one block of limestone; ropes have sawn grooves into its rim
    top, tall = cy - 19, 20
    pottery.vessel(pic, cx, cy + 1, ((0, 18), (2.5, 18), (3.5, 16.4), (13, 15.8), (14.5, 17.6),
                                     (tall, 18.2)), CARVED, *seed, mouth=False, tilt=0.42,
                   bright=-0.09)
    damp = (fractal(shape, 5, "moss", *seed) + 0.03 * (y - cy) > 0.66) & (y > top + 9) \
        & (np.abs(x - cx) < 18) & (y < cy + 7)
    pic.color = np.where((damp & pic.mask)[..., None], mix(pic.color, (112, 112, 74), 0.4),
                         pic.color)
    mouth_y = top
    ring = _ellipse(pic, cx, mouth_y, 18.4, 7.8)
    hole = _ellipse(pic, cx, mouth_y + 0.4, 13.2, 5.2)
    worn = light(1.6 * fractal(shape, 5, "rim", *seed)) + 0.06
    pic.paint(ring, tones(worn, CARVED, speckle(shape, "rim", *seed), 0.05))
    depth = np.clip((y - mouth_y + 5) / 10, 0, 1)
    pic.paint(hole, tones(0.75 - 0.75 * depth, Ramp((22, 20, 32), (34, 30, 42), (56, 48, 54),
                                                  (92, 80, 76), (120, 106, 96))))
    pic.shade(hole & (x < cx - 6) & (y > mouth_y - 3), 0.4)
    for groove in (-5, -1, 6):
        gx = cx + groove
        cut = (np.abs(x - gx) < 1.1) & (y > mouth_y + 4) & (y < mouth_y + 10.5) & ~hole
        pic.shade(cut, 0.36)
        pic.color[int(mouth_y + 9), int(gx + 1)] = CARVED.glow

    # Pulley, rope and the wooden bucket over the dark
    wheel = _ellipse(pic, cx + 1, 13, 4.6, 5)
    pic.paint(wheel, tones(0.62 - 0.05 * (x - cx) - 0.05 * (y - 13), joinery.OLD_TIMBER,
                           speckle(shape, "wheel"), 0.08))
    pic.shade(wheel & ~_ellipse(pic, cx + 1, 13, 3.4, 3.8), 0.4)
    pic.paint(_ellipse(pic, cx + 1, 13, 1.2, 1.3), joinery.STUD.dark)
    pic.paint(box(shape, cx, 8, 2, 4), joinery.OLD_TIMBER.dark)
    _rope(pic, [(cx - 3.6, 13), (cx - 3.4, mouth_y - 9)])
    _rope(pic, [(cx + 5.4, 13), (cx + 8, mouth_y - 4), (cx + 15, mouth_y + 1),
                (cx + 17.5, mouth_y + 5), (cx + 18.4, mouth_y + 12)])
    _bucket(pic, cx - 3.5, mouth_y + 2)
    pic.outline(0.5, 0.2)
    return pic.surface()


def _moved_up(mask: Array) -> Array:
    """The mask moved one pixel up."""
    moved = np.zeros_like(mask)
    moved[:-1] = mask[1:]
    return moved


def _bucket(pic: Picture, cx: float, base: float) -> None:
    """A stave bucket with two hoops, hanging by its bow."""
    y, x = grid(pic.shape)
    bow = distance(pic.shape, [(cx - 4, base - 8), (cx, base - 12), (cx + 4, base - 8)])
    pic.paint(bow < 0.7, ROPE.dark)
    half = 4.2 + 0.11 * (base - y)
    side = (np.abs(x - cx) < half) & (y > base - 8) & (
        y < base + 1.2 * np.sqrt(np.clip(1 - ((x - cx) / 5) ** 2, 0, 1)))
    staves = 0.52 - 0.075 * (x - cx) + 0.12 * ((np.floor(x - cx) % 3) == 0)
    hoop = (np.abs(y - base + 2) < 0.9) | (np.abs(y - base + 6) < 0.8)
    pic.paint(side, tones(staves - 0.2 * hoop, joinery.TIMBER, speckle(pic.shape, "staves"), 0.08))
    pic.paint(_ellipse(pic, cx, base - 8, 5.3, 2.0), joinery.TIMBER.light)
    pic.paint(_ellipse(pic, cx, base - 7.8, 4.2, 1.3), (62, 74, 92))
    pic.paint(_ellipse(pic, cx - 1, base - 8, 1.8, 0.7), (150, 168, 180))


def well_footprint(w: int, h: int) -> Rects:
    """The step."""
    return [(4, h * T - 28, w * T - 8, 22)]


# ── Seats and wood ───────────────────────────────────────────────────────────

@cached
def stone_bench(w: int = 2, h: int = 1, variant: int = 0) -> object:
    """A long slab on two blocks; on odd variants somebody left a cloak and a cup."""
    pic = Picture(w * T, h * T)
    seed = ("bench", w, variant)
    shape = pic.shape
    dice = rng(*seed)
    y, x = grid(shape)
    width, foot = shape[1], shape[0] - 3
    seat, front = foot - 24, foot - 16
    left, right = 3, width - 3
    gap = (x > left + 5) & (x < right - 3) & (y > front + 3) & (y < foot - 2)
    pic.color[gap], pic.alpha[gap] = GAP_SHADE, 0.46
    for bx, bw in ((left + 3, 11), (right - 15, 12), *(((width / 2 - 6, 12),) if w > 2 else ())):
        blocks = lay_courses(bx, bx + bw, front + 2, foot + 2, (7, 13), "leg", bx, *seed)
        leg = fit(shape, blocks, "leg", bx, *seed)
        color, body = stonework(leg, "leg", bx, *seed, bright=-0.08)
        inside = box(shape, bx, front + 2, bw, foot - front - 1 + dice.random() * 2)
        pic.paint(inside, joints(shape, *seed))
        pic.paint(inside & body, color)
        pic.shade(inside & (y < front + 9), 0.36)
    bend = 1.8 * (noise((1, width), (1, 9), "edge", *seed)[0] - 0.5)
    ends = 1.6 * (noise((shape[0], 1), (5, 1), "ends", *seed) - 0.5)
    inside = (x > left + ends) & (x < right + ends)
    top = inside & (y > seat + bend) & (y <= front + bend)
    face = inside & (y > front + bend) & (y < front + 5 + bend * 0.5)
    hollow = 2.2 * dome(shape, width * 0.42, front - 4, width * 0.3, 7) \
        - 1.5 * fractal(shape, 6, "slab", *seed)
    grain = speckle(shape, "slab", *seed, stretch=(1, 2))
    pic.paint(top, tones(light(-hollow) + 0.02 + 0.12 * (y > front + bend - 1.2), CARVED, grain,
                         0.05))
    pic.paint(face, tones(0.36 + 0.3 * (fractal(shape, 6, "face", *seed) - 0.5)
                          - 0.10 * (y > front + 4), CARVED, grain, 0.06))
    crack = [(width * 0.66, seat), (width * 0.64, seat + 5), (width * 0.68, front),
             (width * 0.67, front + 5)]
    pic.shade((distance(shape, crack) < 0.7) & (top | face), 0.4)
    moss = (fractal(shape, 5, "moss", *seed) + 0.25 * (x > width * 0.7) > 0.80) & (top | face)
    pic.color = np.where(moss[..., None], mix(pic.color, (124, 126, 72), 0.55), pic.color)
    if variant % 2:
        _folded_cloak(pic, left + 13, front - 1, *seed)
        pottery.vessel(pic, right - 14, front - 1, ((0, 1.6), (1.5, 1.4), (4, 3.2), (6, 3.6)),
                       pottery.TERRACOTTA, *seed)
    pic.outline(0.5, 0.16)
    return pic.surface()


def _folded_cloak(pic: Picture, cx: float, base: float, *seed: object) -> None:
    """A himation somebody took off, folded once and hanging over the edge."""
    shape = pic.shape
    y, x = grid(shape)
    wool = Ramp((78, 40, 54), (118, 62, 68), (158, 92, 86), (188, 128, 112), (214, 168, 146))
    folds = 1.8 * fractal(shape, (12, 3.2), "folds", *seed)
    pile = (np.abs(x - cx) < 9 + 0.6 * np.sin(y)) & (y > base - 7) & (y < base + 1)
    drape = (np.abs(x - cx - 2) < 5.5) & (y >= base) & (y < base + 7 + 1.5 * noise(
        shape, (99, 3), "hem", *seed))
    pic.shade((np.abs(x - cx - 2) < 11) & (y > base - 6) & (y < base + 2) & pic.mask, 0.3)
    pic.paint(pile, tones(light(folds) - 0.05 + 0.03 * (base - y), wool))
    pic.paint(drape, tones(light(folds) - 0.24, wool))


def bench_footprint(w: int, h: int) -> Rects:
    """The seat's ground plan."""
    return [(3, h * T - 15, w * T - 6, 12)]


@cached
def firewood(w: int = 2, h: int = 1, variant: int = 0) -> object:
    """Split and round logs stacked between two stakes, twigs for kindling on top."""
    pic = Picture(w * T, h * T)
    seed = ("firewood", w, variant)
    shape = pic.shape
    dice = rng(*seed)
    y, x = grid(shape)
    width, foot = shape[1], shape[0] - 3
    left, right = 6, width - 7
    joinery.pole(pic, [(left - 1, foot, 1.9), (left - 2, 3, 1.5)], "stake", *seed)
    joinery.pole(pic, [(right + 1, foot, 1.9), (right + 2.4, 4, 1.5)], "stake r", *seed)

    # The logs lie away from us: their barks make the top, their ends the front
    crest = 11 + 3.5 * ((x - width * 0.46) / (width * 0.5)) ** 2 \
        + 2 * (noise(shape, (99, 6), "crest", *seed) - 0.5)
    barks = (x > left) & (x < right) & (y > crest - 6) & (y < crest + 4)
    round_ = 1.6 * np.abs(np.sin(x * 0.55 + 2 * noise(shape, (99, 9), "logs", *seed)))
    pic.paint(barks, tones(light(round_) - 0.12, joinery.BARK,
                           speckle(shape, "barks", *seed, stretch=(4, 1)), 0.10))
    front = (x > left) & (x < right) & (y > crest + 2) & (y < foot)
    pic.paint(front, (40, 30, 36))
    spots = []
    for row in range(3):
        cx = left + 2.4 + (row % 2) * 3.4 + dice.random()
        while cx < right - 1:
            r = 3.4 + 1.1 * dice.random()
            cy = foot - 3.6 - row * 5.9 + 0.8 * (dice.random() - 0.5)
            spots.append((cx, cy, r))
            if dice.random() < 0.6:             # thin branches fill the gaps
                spots.insert(0, (cx + r + 0.4, cy - 3.2, 1.7))
            cx += r * 1.86 + 0.3
    joinery.log_ends(pic, spots, *seed)
    for _ in range(9):                          # olive prunings thrown on top
        tx, ty = left + 6 + dice.random() * (right - left - 14), crest[0, width // 2] - 4
        span = 8 + 8 * dice.random()
        joinery.pole(pic, [(tx - span / 2, ty + 3 * dice.random(), 0.75),
                           (tx + span / 2, ty - 2 * dice.random(), 0.6)], "twig", *seed,
                     colors=joinery.OLD_TIMBER)
    pic.outline(0.5, 0.2)
    return pic.surface()


def stack_footprint(w: int, h: int) -> Rects:
    """The ground plan of something as wide as its tiles, standing at their lower edge."""
    return [(4, h * T - 17, w * T - 8, 14)]


# ── Jars ─────────────────────────────────────────────────────────────────────

@cached
def amphorae(w: int = 1, h: int = 1, variant: int = 0) -> object:
    """A few vessels put down together: one tile holds two or three, two tiles hold five."""
    pic = Picture(w * T, h * T)
    seed = ("amphorae", w, variant)
    foot = h * T - 2
    turn = variant % 3
    if w == 1:
        if turn == 0:
            pottery.amphora(pic, 11, foot - 3, 26, *seed)
            pottery.jug(pic, 22, foot, 16, *seed)
        elif turn == 1:
            pottery.jug(pic, 10, foot - 3, 19, *seed, colors=pottery.TERRACOTTA, side=-1)
            pottery.amphora(pic, 21, foot - 1, 25, *seed, colors=pottery.BUFF, lean=-3)
        else:
            pottery.amphora(pic, 16, foot - 1, 27, *seed, colors=pottery.BUFF)
    else:
        pottery.amphora(pic, 13, foot - 4, 26, *seed, colors=pottery.BUFF)
        pottery.amphora(pic, 26, foot - 5, 25, *seed, lean=-4)
        pottery.amphora(pic, 38, foot - 3, 26, *seed, lean=-5, painted=False)
        pottery.jug(pic, 52, foot - 2, 18, *seed)
        pottery.vessel(pic, 21, foot, pottery.scaled(pottery.BOWL, 7, 7), pottery.TERRACOTTA,
                       *seed, fill=(74, 78, 44))
    pic.outline(0.5, 0.14)
    return pic.surface()


def jars_footprint(w: int, h: int) -> Rects:
    """Where the vessels stand."""
    return [(5, h * T - 13, w * T - 10, 10)]


@cached
def pithoi(w: int = 2, h: int = 2, variant: int = 0) -> object:
    """Man-high storage jars; one is dug into the ground up to its shoulders and covered."""
    pic = Picture(w * T, h * T)
    seed = ("pithoi", variant)
    foot = h * T - 3
    pottery.pithos(pic, 19, foot - 10, 44, *seed)
    pottery.pithos(pic, 46, foot - 7, 36, *seed, colors=pottery.BUFF, lean=-2)
    _sunken_jar(pic, 29, foot, *seed)
    pic.outline(0.5, 0.14)
    return pic.surface()


def _sunken_jar(pic: Picture, cx: float, base: float, *seed: object) -> None:
    """The shoulders of a buried jar with a stone lid on it."""
    pottery.vessel(pic, cx, base, ((0, 13), (5, 12), (9, 8.5), (11, 8.4), (13, 9.5)),
                   pottery.TERRACOTTA, "sunken", *seed,
                   bands=((2.5, 4.5, "line", pottery.TERRACOTTA.dark),))
    lid = _ellipse(pic, cx, base - 13, 10, 4.4)
    side = _ellipse(pic, cx, base - 11.4, 10, 4.4) & ~lid
    pic.paint(side, tones(0.30, FIELDSTONES[2], shape=pic.shape))
    pic.paint(lid, tones(light(1.4 * fractal(pic.shape, 5, "lid", *seed)) + 0.02,
                         FIELDSTONES[2], speckle(pic.shape, "lid"), 0.06))


def pithoi_footprint(w: int, h: int) -> Rects:
    """Where the jars stand."""
    return [(4, h * T - 27, w * T - 8, 24)]
