"""What stands in yards and on squares: well, benches, firewood, jars, notice board, baskets.

Everything here is on the single pixel grid (see ``paint``).
"""

from __future__ import annotations

import numpy as np
import pygame

import settings as s
from systems.sprites import joinery, pottery, wares
from systems.sprites.masonry import FIELDSTONES, fit, joints, lay_courses, stonework
from systems.sprites.marks import drawing, front_of, shifted
from systems.sprites.paint import (
    Picture, box, distance, dome, ellipse, fractal, grid, light, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

# Limestone from the quarry, worn smooth
CARVED = Ramp((88, 76, 72), (134, 120, 106), (178, 163, 138), (208, 195, 168), (232, 222, 196))
ROPE = Ramp((84, 62, 46), (126, 98, 66), (168, 138, 94), (200, 174, 126), (224, 204, 160))
WHITEWASH = Ramp((138, 124, 114), (178, 164, 146), (214, 202, 180), (234, 225, 206),
                 (247, 241, 226))
DRIED_FIG = Ramp((56, 38, 44), (88, 60, 60), (122, 88, 78), (156, 120, 100), (194, 162, 136))
WET = (52, 50, 66)
GAP_SHADE = (34, 26, 40)            # under benches and racks: see-through, the ground shows


def _rope(pic: Picture, points: list[tuple[float, float]]) -> None:
    """A twisted rope, one pixel wide with a shaded side."""
    near = distance(pic.shape, points)
    y, _ = grid(pic.shape)
    pic.paint(near < 0.75, tones(0.62 - 0.26 * ((y % 3) < 1), ROPE))


# ── The well ─────────────────────────────────────────────────────────────────

@cached
def well(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """A carved wellhead on a round step; the ropes of generations have sawn into its rim.

    Water is drawn by hand: a coil of rope lies ready, two hydriai wait to be filled.
    """
    pic = Picture(w * T, h * T)
    seed = ("well", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, cy = pic.shape[1] / 2, h * T - 18

    # The step: slabs laid in a ring, dark where water is spilled every day
    angle = np.arctan2((y - cy) * 2.1, x - cx)
    rim = 1 + 0.06 * (noise((1, 64), (1, 5), "ring", *seed)[0][
        ((angle + np.pi) / (2 * np.pi) * 62).astype(int)] - 0.5)
    step_top = ((x - cx) / (29.5 * rim)) ** 2 + ((y - cy) / (13.5 * rim)) ** 2 < 1
    step_face = front_of(step_top, 4)
    sector = np.floor((angle + 0.3) / (2 * np.pi) * 9).astype(int) % 9
    into = np.abs(((angle + 0.3) / (2 * np.pi) * 9) % 1 - 0.5)
    own = rng("slabs", *seed).random(9)[sector]
    stone = light(1.8 * fractal(shape, 7, "step", *seed)) - 0.04 + 0.13 * (own - 0.5)
    grain = speckle(shape, "step", *seed, stretch=(1, 2))
    pic.paint(step_face, tones(stone - 0.30, FIELDSTONES[2], grain, 0.05))
    pic.paint(step_top, tones(stone + 0.02, FIELDSTONES[2], grain, 0.05))
    reach = np.hypot(x - cx, (y - cy) * 2.1)
    pic.shade((step_top | step_face) & (into > 0.5 - 0.7 / (reach * 0.698 + 1)), 0.42)
    lip = step_top & ~shifted(step_top, 0, -1)
    pic.paint(lip, FIELDSTONES[2].glow, 0.4)
    splash = 1.25 - np.hypot((x - cx - 5) / 25, (y - cy - 3) / 13) \
        + 1.1 * (noise(shape, 5, "wet", *seed) - 0.5)
    pic.shade((step_top | step_face) & (splash > 0.15), 0.30, WET)
    pic.shade((step_top | step_face) & (splash > 0.42), 0.22, WET)
    glint = (splash > 0.42) & step_top & (noise(shape, (1.5, 6), "glint", *seed) > 0.72)
    pic.paint(glint, (160, 172, 180), 0.6)
    pic.shade(ellipse(pic.shape, cx + 2, cy + 1.5, 21.5, 10) & step_top, 0.34)

    # The wellhead, one block of limestone with a moulding below its rim
    tall = 25
    mouth_y = cy + 2 - tall
    pottery.vessel(pic, cx, cy + 2, ((0, 19.4), (3, 19.4), (4.5, 17.6), (17, 16.8), (18.5, 18.4),
                                     (20, 19.2), (tall, 19.6)), CARVED, *seed, mouth=False,
                   tilt=0.42, bright=-0.09)
    drum = (np.abs(x - cx) < 19) & (y > mouth_y + 8) & (y < cy + 10) & pic.mask
    damp = drum & (fractal(shape, 5, "moss", *seed) + 0.03 * (y - cy) > 0.66)
    pic.paint(damp, (112, 112, 74), 0.4)
    runs = drum & (noise(shape, (30, 2.6), "runs", *seed) > 0.66) & (y < cy + 4)
    pic.shade(runs, 0.16, WET)
    crack = [(cx + 9, mouth_y + 7), (cx + 11, mouth_y + 14), (cx + 8.5, mouth_y + 19),
             (cx + 10, cy + 6)]
    pic.shade((distance(shape, crack) < 0.6) & drum, 0.4)
    ring = ellipse(pic.shape, cx, mouth_y, 19.8, 8.4)
    hole = ellipse(pic.shape, cx, mouth_y + 0.5, 13.8, 5.4)
    worn = light(1.8 * fractal(shape, 5, "rim", *seed)) + 0.05 - 0.004 * (x - cx)
    pic.paint(ring, tones(worn, CARVED, speckle(shape, "rim", *seed), 0.05))
    depth = np.clip((y - mouth_y + 5) / 10, 0, 1)
    pic.paint(hole, tones(0.75 - 0.75 * depth, Ramp((22, 20, 32), (34, 30, 42), (56, 48, 54),
                                                  (92, 80, 76), (120, 106, 96))))
    pic.shade(hole & (x < cx - 6) & (y > mouth_y - 3), 0.4)
    for groove, deep in ((-9, 3.2), (-6, 4.6), (-2, 5.4), (1.5, 3.6), (8, 4.4)):
        inner = mouth_y + 0.5 + 5.4 * np.sqrt(1 - (groove / 13.8) ** 2)
        gx = cx + groove
        cut = (np.abs(x - gx) < 1.1) & (y > inner - 1) & (y < inner + 1.6 + deep)
        pic.paint(cut & (x < gx + 0.2), CARVED.deep, 0.75)
        pic.paint(cut & (x >= gx + 0.2), CARVED.light, 0.35)
    # The rope hangs down one of the grooves, its coil lies on the rim
    _rope(pic, [(cx - 13, mouth_y - 1.5), (cx - 9, mouth_y - 0.5), (cx - 6.5, mouth_y + 2),
                (cx - 6, mouth_y + 5)])
    rope_coil(pic, cx - 13.5, mouth_y + 0.5)

    # Women set their jars down where the stone is flat
    pic.shade(ellipse(pic.shape, 50, h * T - 7.5, 9, 3.4) & pic.mask, 0.34)
    pottery.hydria(pic, 56, h * T - 9, 23, *seed)
    pottery.hydria(pic, 44.5, h * T - 4, 19, *seed, colors=pottery.BUFF)
    pic.outline(0.5, 0.2)
    return pic.surface()


def rope_coil(pic: Picture, cx: float, cy: float) -> None:
    """A coil of rope: loose turns lying on each other around a dark middle."""
    y, x = grid(pic.shape)
    pic.shade(ellipse(pic.shape, cx + 1, cy + 1.6, 8.4, 4.4) & pic.mask, 0.45)
    for rx, ry, lift in ((7.6, 3.8, 0.0), (6.8, 3.3, 1.4), (5.6, 2.6, 2.4)):
        away = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy + lift) / ry) ** 2)
        strand = (away > 0.66) & (away < 1)
        twist = ((x + 2 * y) % 4) < 1.4
        pic.paint(strand, tones(0.70 - 0.035 * (x - cx) - 0.20 * twist - 0.05 * (y - cy + lift),
                                ROPE))
        pic.shade((away > 1) & (away < 1.22) & (y > cy - lift) & pic.mask, 0.34)
    pic.shade(ellipse(pic.shape, cx, cy - 2.2, 3.4, 1.5), 0.62)


def well_footprint(w: int, h: int) -> Rects:
    """The step."""
    return [(4, h * T - 29, w * T - 8, 24)]


# ── Seats and wood ───────────────────────────────────────────────────────────

@cached
def stone_bench(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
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
    pic.paint(moss, (124, 126, 72), 0.55)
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
def firewood(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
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


# ── Jars ─────────────────────────────────────────────────────────────────────

@cached
def amphorae(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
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
def pithoi(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Man-high storage jars; one is dug into the ground up to its shoulders and covered.

    On a single tile there is only the big one.
    """
    pic = Picture(w * T, h * T)
    seed = ("pithoi", variant)
    foot = h * T - 3
    if w == 1:
        pottery.pithos(pic, 16, foot - 4, 42, *seed)
    else:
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
    lid = ellipse(pic.shape, cx, base - 13, 10, 4.4)
    side = ellipse(pic.shape, cx, base - 11.4, 10, 4.4) & ~lid
    pic.paint(side, tones(0.30, FIELDSTONES[2], shape=pic.shape))
    pic.paint(lid, tones(light(1.4 * fractal(pic.shape, 5, "lid", *seed)) + 0.02,
                         FIELDSTONES[2], speckle(pic.shape, "lid"), 0.06))


def pithoi_footprint(w: int, h: int) -> Rects:
    """Where the jars stand."""
    return [(4, h * T - 27, w * T - 8, 24)]


# ── News ─────────────────────────────────────────────────────────────────────

_GOAT = ("k...k....", ".kk......", "kkkkkkkk.", "..kkkkkkk", "..kk..k.k", "..k.k.k.k")


@cached
def notice_board(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """A whitened board with painted lines, the village's news, under a little roof of boards."""
    pic = Picture(w * T, h * T)
    shape = pic.shape
    seed = ("notices", w, variant)
    dice = rng(*seed)
    y, x = grid(shape)
    foot, width = h * T - 3, w * T
    for px in (9, width - 9):
        joinery.pole(pic, [(px, foot + 1, 2.6), (px + dice.random() - 0.5, 9, 2.2)], "post", *seed)
    left, right, top, low = 6, width - 6, 17, 44
    board = box(shape, left, top, right - left, low - top)
    grain = fractal(shape, (2, 20), "board", *seed)
    pic.paint(board, tones(0.70 + 0.3 * (grain - 0.5) - 0.05 * (x - left) / width, WHITEWASH,
                           speckle(shape, "board", *seed, stretch=(1, 5)), 0.05))
    for seam in (26, 35):
        pic.shade(board & (np.abs(y - seam - 0.5) < 0.6), 0.22)
    bare = board & (fractal(shape, (3, 8), "flakes", *seed) > 0.70)
    pic.paint(bare, tones(0.62 + 0.4 * (grain - 0.5), joinery.OLD_TIMBER))
    column = left + 4
    for wide, ink in ((15, (122, 58, 50)), (width - 41, (74, 56, 54))):
        for row, line in enumerate(range(top + 4, low - 4, 3)):
            end = column + wide - (0 if dice.random() < 0.7 else wide * 0.4 * dice.random())
            if wide != 15 and row > 3:
                break
            cx = column
            while cx < end:                         # words, a dab for every letter or two
                size = int(dice.integers(1, 4))
                here = box(shape, cx, line, size, 2 if row == 0 else 1.2)
                pic.paint(here & board & ~bare, ink if row == 0 else (74, 56, 54), 0.78)
                cx += size + 1
        column += wide + 4
    drawing(pic, _GOAT, right - 17, low - 11, {"k": (112, 62, 48)})     # the one they look for
    joinery.beam(pic, left - 2, low - 1, right - left + 4, 3, "ledge", *seed, bright=0.06)
    for px in (left - 1, right - 2):
        joinery.beam(pic, px, top, 3, low - top, "frame", *seed, colors=joinery.OLD_TIMBER)
    pic.shade(board & (y < top + 6), np.clip(1 - (y - top) / 6, 0, 1) * 0.5)
    # The roof: overlapping boards, a ridge pole, moss
    for row, (ry, inset) in enumerate(((14, 0), (9, 1.5), (4.4, 3))):
        cx = 1 + inset
        while cx < width - 2 - inset:
            wide = 7 + 4 * dice.random()
            end = min(cx + wide, width - 1 - inset)
            shingle = box(shape, cx, ry - 5.4, end - cx - 0.4, 6.6 + dice.random())
            tone = 0.62 + 0.18 * (dice.random() - 0.5) - 0.004 * (cx - 20)
            pic.paint(shingle, tones(tone + 0.08 - 0.30 * (y > ry + 0.4) + 0.2 * (y < ry - 4),
                                     joinery.TIMBER if dice.random() < 0.4 else joinery.OLD_TIMBER,
                                     speckle(shape, "shingle", cx, *seed, stretch=(4, 1)), 0.12))
            pic.shade(shingle & (x > end - 1.4), 0.34)
            cx = end
        pic.shade((y > ry + 1) & (y < ry + 3.4) & pic.mask & (row > 0), 0.3)
    joinery.pole(pic, [(3.6, 2.6, 1.5), (width - 3.6, 2.2, 1.5)], "ridge", *seed)
    moss = (fractal(shape, 5, "moss", *seed) > 0.64) & (y < 15) & pic.mask
    pic.paint(moss, (124, 126, 72), 0.45)
    pic.outline(0.5, 0.16)
    return pic.surface()


def board_footprint(w: int, h: int) -> Rects:
    """Its two posts and the narrow strip between them."""
    return [(6, h * T - 9, w * T - 12, 6)]


# ── Drying and carrying ──────────────────────────────────────────────────────

@cached
def drying_rack(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
    """What the summer keeps for the winter: 0 split figs on a reed mat, 1 fish on a line."""
    pic = Picture(w * T, h * T)
    shape = pic.shape
    seed = ("rack", w, variant)
    dice = rng(*seed)
    y, x = grid(shape)
    foot, width = h * T - 3, w * T
    if variant % 2:
        top = max(3, foot - 36)
        for px in (6, width - 7):
            joinery.pole(pic, [(px - 2, foot + 1, 1.8), (px + 1.4, top - 1, 1.5)], "a", *seed)
            joinery.pole(pic, [(px + 3.4, foot - 1, 1.7), (px - 1.2, top - 1, 1.4)], "b", *seed,
                         colors=joinery.OLD_TIMBER)
        joinery.pole(pic, [(2, top + 2, 1.5), (width / 2, top + 3, 1.4), (width - 2, top + 2, 1.5)],
                     "line", *seed)
        count = (width - 22) // 7
        for i in range(count):                      # split and hung by the tail
            fx = 13 + i * (width - 26) / (count - 1)
            size = 15 + 3 * dice.random()
            pic.paint(distance(shape, [(fx, top + 1), (fx, top + 5)]) < 0.7, joinery.REED.dark)
            wares.fish(pic, fx, top + 4 + size, size, -1.57 + 0.14 * (dice.random() - 0.5),
                       wares.DRY_FISH if i % 3 else wares.SILVER_FISH, deep=0.16)
        pic.outline(0.5, 0.16)
        return pic.surface()
    back, front = foot - 23, foot - 9
    gap = box(shape, 6, front + 2, width - 12, foot - front - 3)
    pic.color[gap], pic.alpha[gap] = GAP_SHADE, 0.42
    for px in (8, width - 9):
        joinery.pole(pic, [(px, front, 1.8), (px + dice.random() - 0.5, foot + 1, 1.7)], "leg",
                     *seed, colors=joinery.OLD_TIMBER)
    slant = (y - back) / (front - back)
    edge = 5 - 2.4 * slant + 0.8 * np.sin(y * 2)
    mat = (slant > 0.12 * (noise(shape, (99, 5), "mat", *seed) - 0.5)) & (slant < 1) \
        & (x > edge) & (x < width - edge)
    reeds = fractal(shape, (12, 1.6), "reeds", *seed)
    pic.paint(mat, tones(0.62 + 0.6 * (reeds - 0.5), joinery.REED,
                         speckle(shape, "reeds", *seed, stretch=(4, 1)), 0.08))
    for tie in (0.24, 0.76):
        pic.shade(mat & (np.abs(slant - tie) < 0.05), 0.4)
    spots = [(row, i) for row in range(3) for i in range(int((width - 14) / 6.2))]
    for row, i in spots:
        if dice.random() < 0.10:
            continue
        fx = 9 + i * 6.2 + 3 * (row % 2) + 1.2 * (dice.random() - 0.5)
        fy = back + 3 + row * 4.4 + dice.random()
        if dice.random() < 0.55:                    # cut open, the flesh to the sun
            wares.fruit(pic, fx, fy, 2.4, DRIED_FIG, 0.0, 0.8)
            pic.paint(ellipse(pic.shape, fx, fy - 0.2, 1.7, 1.2), (176, 122, 94))
        else:
            wares.fruit(pic, fx, fy, 2.3, DRIED_FIG if dice.random() < 0.7 else wares.FIG, 0.06,
                        0.9)
    joinery.pole(pic, [(2.6, front + 0.6, 1.7), (width - 2.6, front + 1, 1.6)], "rail", *seed)
    pic.outline(0.5, 0.16)
    return pic.surface()


@cached
def baskets(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Baskets put down in a yard: 0 olives, 1 figs, 2 onions and garlic, 3 wool, 4 empty ones."""
    pic = Picture(w * T, h * T)
    foot = h * T - 3
    kind = variant % 5
    seed = ("baskets", w, variant)
    for tile in range(w):
        cx, own = 16 + tile * T, (kind + tile) % 5
        if own == 4:
            for i in range(3):                      # one in another
                wares.basket(pic, cx + i % 2, foot - 2 - 3 * i, 11.5 - 0.6 * i, 8, i, *seed)
            continue
        goods, r, high = (((wares.OLIVE, wares.OLIVE, wares.BLACK_OLIVE), 1.4, 4.4),
                          ((wares.FIG, wares.FIG, wares.FIG, wares.GREEN_FIG), 2.0, 5.4),
                          ((wares.ONION, wares.ONION, wares.GARLIC), 2.4, 5),
                          ((wares.CHEESE, wares.GARLIC), 3.6, 5))[own]
        wares.full_basket(pic, cx - 2, foot - 5, 11.6, 10, r, goods, *seed, high=high)
        if own != 3:
            wares.full_basket(pic, cx + 7, foot, 7.4, 6, r, goods, "small", *seed, high=high * 0.6)
    pic.outline(0.5, 0.16)
    return pic.surface()


def low_footprint(w: int, h: int) -> Rects:
    """Something about half a tile deep that fills its width."""
    return [(4, h * T - 17, w * T - 8, 14)]
