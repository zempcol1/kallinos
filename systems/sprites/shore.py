"""What fishermen leave on a beach, and the threshing floor above it.

Everything here is on the single pixel grid (see ``paint``).
"""

from __future__ import annotations

import numpy as np
import pygame

import settings as s
from systems.sprites import fisher, joinery, stable, yard
from systems.sprites.masonry import FIELDSTONES
from systems.sprites.paint import (
    Array, Picture, distance, dome, fractal, grid, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

PITCH = Ramp((34, 28, 34), (50, 42, 44), (70, 59, 56), (94, 81, 73), (124, 108, 94))
RED = Ramp((84, 36, 36), (120, 52, 44), (154, 74, 58), (180, 102, 78), (204, 138, 108))
WHITE = Ramp((126, 112, 108), (170, 156, 144), (206, 194, 174), (228, 218, 196), (242, 234, 214))
BLUE = Ramp((34, 48, 70), (48, 70, 98), (68, 98, 128), (98, 132, 156), (140, 170, 184))
OCHRE = Ramp((108, 72, 42), (146, 102, 54), (182, 136, 74), (206, 166, 104), (226, 196, 142))
LINEN = Ramp((118, 100, 90), (164, 146, 124), (202, 186, 158), (226, 212, 184), (242, 232, 210))
FLOOR = Ramp((92, 78, 68), (130, 115, 97), (168, 152, 126), (197, 182, 152), (220, 208, 178))
UNDER_WATER = (24, 44, 54)

BOATS = ((PITCH, RED, WHITE, BLUE), (PITCH, BLUE, OCHRE, RED))      # from the keel to the rail


# ── The boat ─────────────────────────────────────────────────────────────────

@cached
def fishing_boat(w: int = 5, h: int = 2, variant: int = 0) -> pygame.Surface:
    """A small boat pulled up on two logs, her bow with the painted eye towards the sea (right).

    0 is red and white with net, sail and oars aboard; 1 is blue, and empty.
    """
    pic = Picture(w * T, h * T)
    shape, seed = pic.shape, ("boat", variant)
    y, x = grid(shape)
    width, foot = w * T, h * T - 6
    middle, half = width / 2 - 1, width / 2 - 7
    along = (np.arange(width) + 0.5 - middle) / half            # -1 stern, 1 bow
    inside = np.abs(along) < 1
    ends = np.clip(np.abs(along), 0, 1)
    rail = foot - 23 - 17 * ends ** 2.6 - 3 * np.clip(along, 0, 1) ** 2
    keel = foot - 28 * ends ** 4.4
    opening = 13 * np.sqrt(1 - np.minimum(ends / 0.93, 1) ** 2.2)
    far = rail - opening

    for lx in (width * 0.27, width * 0.71):                     # the logs she was rolled up on
        end = np.hypot(x - lx, y - foot - 1.5)
        pic.paint(end < 4.6, tones(0.62 - 0.05 * (y - foot) + 0.12 * (end % 2 < 1),
                                   joinery.LOG_OLD))
    _inside_of_boat(pic, rail, far, inside, *seed)
    if variant % 2 == 0:
        _load(pic, rail, middle, half, *seed)

    down = np.clip((y - rail) / np.maximum(keel - rail, 1), -1, 2)
    hull = (down > 0) & (down < 1) & inside
    boards = down * 5 + 0.10 * noise(shape, (99, 40), "boards", *seed)
    belly = 0.60 - 0.42 * np.clip(down, 0, 1) ** 1.7 - 0.16 * np.clip(along, 0, 1) ** 3 \
        + 0.14 * np.clip(-along - 0.55, 0, 1)
    wood = fractal(shape, (2.4, 18), "hull", *seed) - 0.5
    grain = speckle(shape, "hull", *seed, stretch=(1, 4))
    value = belly + 0.34 * wood
    # Every spring they paint her; by late summer the sea has taken half of it back
    worn = 0.62 * fractal(shape, (4, 13), "worn", *seed) \
        + 0.38 * noise(shape, (2, 5), "chips", *seed)
    tar, wide, band, line = BOATS[variant % len(BOATS)]
    color = tones(value - 0.04, joinery.OLD_TIMBER, grain, 0.08)
    for top, bottom, paint, left in ((0.55, 2, tar, 0.26), (0.26, 0.55, wide, 0.37),
                                     (0.08, 0.26, band, 0.35), (-1, 0.08, line, 0.30)):
        where = (down >= top) & (down < bottom) & (worn > left)
        color = np.where(where[..., None], tones(value, paint, grain, 0.05), color)
    pic.paint(hull, color)
    seam = np.abs(boards - np.round(boards)) < 0.07
    pic.shade(hull & seam & (down > 0.1), 0.26)
    pic.shade(hull & (down > 0.86), 0.30)
    rim = inside & (np.abs(y - rail) < 1.5)                      # the rail itself
    pic.paint(rim, tones(0.74 + 0.4 * wood, joinery.OLD_TIMBER, grain, 0.08))
    pic.shade(inside & (y > rail + 1.5) & (y < rail + 3.4), 0.34)

    _posts(pic, rail, middle, half, *seed)
    _eye(pic, int(middle + half * 0.80), int(rail[int(middle + half * 0.80)]) + 9)
    if variant % 2 == 0:
        _leaning_oar(pic, int(middle - 24), foot, *seed)
    pic.outline(0.5, 0.2)
    return pic.surface()


def _inside_of_boat(pic: Picture, rail: Array, far: Array, inside: Array, *seed: object) -> None:
    """The far side seen from within, ribs, floor and the benches across."""
    shape = pic.shape
    y, x = grid(shape)
    hollow = inside & (y > far) & (y < rail + 1)
    deep = np.clip((y - far) / np.maximum(rail - far, 1), 0, 1)
    ribs = (x % 11) < 2.2
    value = 0.50 - 0.40 * deep + 0.14 * ribs + 0.3 * (fractal(shape, (2, 14), "inner", *seed) - 0.5)
    pic.paint(hollow, tones(value, joinery.DOOR_WOOD))
    pic.paint(inside & (y > far - 1.6) & (y < far + 1), tones(
        0.62 + 0.2 * (noise(shape, (9, 6), "far rail", *seed) - 0.5), joinery.OLD_TIMBER))
    for share in (0.30, 0.50, 0.69):
        bx = shape[1] * share
        lean = (y - rail) * -0.12
        bench = (np.abs(x - bx - lean) < 4.2) & (y > far + 2.5) & (y < rail)
        pic.shade((np.abs(x - bx - lean - 5) < 2) & hollow, 0.4)
        pic.paint(bench, tones(0.72 - 0.05 * (x - bx - lean), joinery.OLD_TIMBER,
                               speckle(shape, "bench", share, *seed, stretch=(3, 1)), 0.08))


def _load(pic: Picture, rail: Array, middle: float, half: float, *seed: object) -> None:
    """What she carries: a heap of net at the stern, the sail rolled round its yard."""
    shape = pic.shape
    y, x = grid(shape)
    cx = middle - half * 0.56
    cy = float(rail[int(cx)])
    folds = noise(shape, (4, 5), "folds", *seed)
    heap = dome(shape, cx, cy + 3, 19, 15, 9)
    net = (heap > 1.4 - 1.2 * folds) & (y < cy + 4)
    threads = ((x + y * 0.7 + 5 * folds) % 4 < 1.2) | ((x - y * 0.7 + 5 * folds) % 4 < 1.2)
    pic.paint(net, tones(light(heap + 3 * folds) - 0.24 + 0.15 * threads, fisher.NET,
                         speckle(shape, "net", *seed), 0.08))
    for i, (dx, dy) in enumerate(((-12, -7), (-5, -11), (3, -10), (10, -6), (0, -5))):
        cork = dome(shape, cx + dx, cy + dy, 2.7, 2.3, 2.3)
        pic.paint(cork > 0.3, tones(light(cork) - 0.02, fisher.CORK))
    left, right = middle - half * 0.26, middle + half * 0.66
    ends = [(left - 5, float(rail[int(left)]) - 6), (right + 7, float(rail[int(right)]) - 4)]
    joinery.pole(pic, [(*ends[0], 1.4), (*ends[1], 1.3)], "yard", *seed, colors=joinery.OLD_TIMBER)
    share = np.clip((x - left) / (right - left), 0, 1)
    line = ends[0][1] + (ends[1][1] - ends[0][1]) * share - 1
    thick = 4.6 + 1.1 * noise(shape, (99, 9), "roll", *seed) - 1.6 * np.abs(share - 0.5) ** 2 * 4
    across = (y - line) / thick
    roll = (np.abs(across) < 1) & (x > left) & (x < right)
    creases = fractal(shape, (2.4, 15), "creases", *seed) - 0.5
    pic.shade((np.abs(y - line - 5) < 3) & (x > left) & (x < right) & pic.mask, 0.4)
    pic.paint(roll, tones(0.66 - 0.30 * across + 0.5 * creases, LINEN))
    pic.shade(roll & ((x - left + 3 * across) % 15 < 1.8), 0.42)             # tied with cord


def _posts(pic: Picture, rail: Array, middle: float, half: float, *seed: object) -> None:
    """The stem at the bow, straight and proud, and the stern bent inwards like a plume."""
    bow, stern = middle + half, middle - half
    high_bow, high_stern = float(rail[int(bow - 3)]), float(rail[int(stern + 3)])
    joinery.pole(pic, [(bow - 9, high_bow + 21, 2.2), (bow - 2, high_bow + 7, 2.5),
                       (bow + 2, high_bow - 6, 2.2), (bow + 3, high_bow - 11, 1.8)], "stem", *seed,
                 colors=RED)
    joinery.pole(pic, [(stern + 9, high_stern + 21, 2.2), (stern + 1, high_stern + 6, 2.6),
                       (stern - 2, high_stern - 5, 2.2), (stern + 1, high_stern - 12, 1.8),
                       (stern + 7, high_stern - 14, 1.3)], "stern", *seed, colors=RED)
    y, x = grid(pic.shape)
    for px, py in ((bow + 2.4, high_bow - 5), (stern - 1.4, high_stern - 4)):
        pic.paint((np.abs(x - px) < 3) & (np.abs(y - py) < 1.6) & pic.mask,
                  tones(0.7 - 0.08 * (x - px), WHITE))


EYE = ("...kkkkkkk...", ".kkwwwwwwwkk.", "kwwwwbbbwwwwk", "wwwwbbkbbwwww", "rwwwbkkkbwwwr",
       ".wwwbbkbbwww.", "..rwwbbbwwr..", "....rrrrr....")
EYE_COLORS = {"k": (40, 32, 38), "w": (236, 228, 206), "b": (62, 104, 138), "r": (158, 72, 58)}


def _eye(pic: Picture, cx: int, cy: int) -> None:
    """The eye she sees with, and a brow over it."""
    top, left = cy - len(EYE) // 2, cx - len(EYE[0]) // 2
    for row, line in enumerate(EYE):
        for column, key in enumerate(line):
            if key != "." and pic.alpha[top + row, left + column] > 0.5:
                pic.color[top + row, left + column] = EYE_COLORS[key]


def _leaning_oar(pic: Picture, x: int, foot: int, *seed: object) -> None:
    """An oar put down against her side, its blade on the ground."""
    shape = pic.shape
    y, px = grid(shape)
    tip, head = (x, foot + 3), (x + 33, foot - 43)
    pic.shade((distance(shape, [(tip[0] + 6, tip[1] - 2), (head[0] + 4, head[1] + 14)]) < 1.6)
              & pic.mask & (y > foot - 24), 0.32)
    joinery.pole(pic, [(x + 9, foot - 9, 1.5), (*head, 1.3)], "oar", *seed,
                 colors=joinery.OLD_TIMBER)
    along = np.clip(((px - tip[0]) * 33 + (y - tip[1]) * -46) / (33 ** 2 + 46 ** 2) * 57, 0, 57)
    beside = np.abs((px - tip[0]) * 46 + (y - tip[1]) * 33) / 56.6
    blade = (beside < 3.6 * np.sqrt(np.clip(1 - (along / 21) ** 3, 0, 1))) \
        & (along > 0.5) & (along < 20)
    value = 0.66 - 0.03 * (px - x) + 0.3 * (fractal(shape, (9, 3), "blade", *seed) - 0.5)
    pic.paint(blade, tones(value, joinery.OLD_TIMBER, speckle(shape, "blade", *seed), 0.06))
    pic.paint(blade & (along > 5) & (along < 12), tones(value, BLUE), 0.85)
    pic.shade(blade & (beside < 0.7), 0.25)


def boat_footprint(w: int, h: int) -> Rects:
    """Her keel and the room under her sides."""
    return [(16, h * T - 24, w * T - 34, 18)]


# ── The jetty ────────────────────────────────────────────────────────────────

DECK_TOP, DECK_DEEP = 8, 36         # px from the top of the sprite, and from there to the front


@cached
def jetty(w: int = 5, h: int = 2, variant: int = 0) -> pygame.Surface:
    """A landing of old planks on posts, going out over the water to the right."""
    pic = Picture(w * T, h * T)
    shape, seed = pic.shape, ("jetty", w, variant)
    y, x = grid(shape)
    dice = rng(*seed)
    width, front = w * T - 6, DECK_TOP + DECK_DEEP

    under = (x > 14) & (x < width - 1 - 0.4 * (y - front)) \
        & (y > front) & (y < front + 11 + 2 * noise(shape, 9, *seed))
    pic.color[under], pic.alpha[under] = UNDER_WATER, 0.55
    posts = [20 + i * (width - 30) / (w - 1) for i in range(w)]
    for px in posts:                                    # with their weed and their reflection
        joinery.pole(pic, [(px, front - 2, 3.0), (px + 0.6, front + 13, 2.8)], "post", px, *seed,
                     colors=joinery.OLD_TIMBER)
        pic.shade((np.abs(x - px) < 4) & (y > front + 7) & (y < front + 17) & pic.mask, 0.45,
                  (40, 52, 40))
        ripple = (np.abs(x - px - 1.4 * np.sin(y * 1.3)) < 2.4) \
            & (y > front + 15) & (y < front + 19)
        pic.color[ripple], pic.alpha[ripple] = UNDER_WATER, 0.42
    joinery.beam(pic, 6, front - 1, width - 6, 5, "front", *seed, colors=joinery.OLD_TIMBER,
                 bright=-0.10)
    pic.shade((y > front - 1) & (y < front + 1.6) & (x > 6) & (x < width), 0.4)

    edge, wood = 2.0, fractal(shape, (24, 1.8), "planks", *seed) - 0.5
    grain = speckle(shape, "planks", *seed, stretch=(5, 1))
    while edge < width - 3:
        wide = 6 + 3.4 * dice.random()
        top, bottom = DECK_TOP + 3 * dice.random() - 1.5, front + 2.4 * dice.random() - 1
        lean = (dice.random() - 0.5) * 1.6 * (y - front) / DECK_DEEP
        board = (x > edge + lean) & (x < edge + wide - 0.9 + lean) & (y > top) & (y < bottom)
        gap = (x > edge - 1.4 + lean) & (x < edge + wide + lean) & (y > top + 2) & (y < bottom - 1)
        pic.paint(gap & ~pic.mask, UNDER_WATER)
        tone = 0.60 + 0.20 * (dice.random() - 0.5)
        value = tone + 0.55 * wood + 0.12 * (x < edge + 1 + lean) \
            - 0.18 * (x > edge + wide - 2 + lean)
        pic.paint(board, tones(value, joinery.OLD_TIMBER, grain, 0.09))
        pic.shade(board & (y > bottom - 1.2), 0.4)
        for ny in (DECK_TOP + 6, front - 6):
            pic.paint((np.abs(x - edge - wide / 2) < 1) & (np.abs(y - ny) < 1), (66, 52, 48), 0.8)
        edge += wide
    sandy = np.clip(1 - x / 26, 0, 1) * (0.5 + 0.8 * noise(shape, 5, "blown", *seed))
    pic.color = mix(pic.color, (194, 170, 132), np.clip(sandy, 0, 0.8) * (y < front))
    for px, py in ((width - 7, DECK_TOP + 2), (width - 7, front - 1), (posts[1], front - 1)):
        _bollard(pic, px, py, *seed)                    # what the boats are tied to
    yard.rope_coil(pic, width - 26, front - 9)
    pic.outline(0.45, 0.16)
    return pic.surface()


def _bollard(pic: Picture, px: float, foot: float, *seed: object) -> None:
    y, x = grid(pic.shape)
    pic.shade((np.hypot((x - px - 3) / 5, (y - foot - 1) / 2.4) < 1) & pic.mask, 0.4)
    joinery.pole(pic, [(px, foot + 1, 3.2), (px, foot - 9, 3.0)], "bollard", px, foot, *seed,
                 colors=joinery.TIMBER)
    pic.paint(np.hypot((x - px) / 3.1, (y - foot + 10) / 1.7) < 1, joinery.LOG_OLD.light)
    turns = (np.abs(x - px) < 3.6) & (y > foot - 7) & (y < foot - 2)
    pic.paint(turns, tones(0.70 - 0.10 * (x - px) - 0.3 * ((y + 0.3 * x) % 2 < 0.8), yard.ROPE))


def jetty_walkway(w: int, h: int) -> Rects:
    """The planks one can walk on."""
    return [(0, DECK_TOP, w * T - 16, DECK_DEEP - 4)]


# ── Gear ─────────────────────────────────────────────────────────────────────

@cached
def drying_net(w: int = 3, h: int = 3, variant: int = 0) -> pygame.Surface:
    """A net hung over a pole to dry, its floats along the hem, an anchor stone below."""
    pic = Picture(w * T, h * T)
    fisher.net_rack(pic, 4, w * T - 5, h * T - 5, "beach", variant)
    pic.outline()
    return pic.surface()


def net_footprint(w: int, h: int) -> Rects:
    return [(4, h * T - 14, w * T - 8, 10)]


@cached
def anchor_stones(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Anchors: heavy stones with a hole for the rope, and small ones for the hem of a net."""
    pic = Picture(w * T, h * T)
    shape, seed = pic.shape, ("anchors", variant)
    y, x = grid(shape)
    turn = -1 if variant % 2 else 1
    middle, foot = w * T / 2, h * T - 4
    for index, (dx, rx, ry, back) in enumerate(((5, 7.4, 9.5, 5), (-6, 8.4, 11, 0))):
        cx, cy = middle + turn * dx, foot - ry + 1 - back
        slab = np.minimum(dome(shape, cx, cy, rx, ry, 7), 4.4) + 0.9 * noise(shape, 4, index, *seed)
        body = np.hypot((x - cx) / rx / (1 - 0.030 * (cy - y)), (y - cy) / ry) < 1
        pic.shade((np.hypot((x - cx - 3) / rx, (y - cy - 1) / ry) < 1) & pic.mask, 0.36)
        pic.paint(body, tones(light(slab) - 0.10, FIELDSTONES[(index + variant) % 3],
                              speckle(shape, index, *seed), 0.07))
        hole = np.hypot(x - cx, y - cy + ry * 0.48)
        pic.paint(hole < 2.2, (48, 38, 42))
        pic.shade((hole > 2.2) & (hole < 3.3) & (y > cy - ry * 0.48), 0.2)
    yard.rope_coil(pic, middle + turn * 6, foot - 3)
    for dx, dy in ((-13, 1), (-9, 3), (-3, 2.4)):
        weight = dome(shape, middle + turn * dx, foot + dy - 2, 2.4, 2.1, 2)
        pic.paint(weight > 0.3, tones(light(weight) - 0.08, FIELDSTONES[2]))
    pic.outline()
    return pic.surface()


def anchors_footprint(w: int, h: int) -> Rects:
    return [(5, h * T - 14, w * T - 10, 10)]


# ── The threshing floor ──────────────────────────────────────────────────────

RING = 10.0                         # px from one ring of stones to the next, seen from above
FLAT = 0.78                         # how much the round floor is flattened by looking across it


@cached
def threshing_floor(w: int = 5, h: int = 4, variant: int = 0) -> pygame.Surface:
    """A round floor of flat stones laid in rings, a low kerb around it, straw left at the edge."""
    pic = Picture(w * T, h * T)
    shape, seed = pic.shape, ("halos", w, variant)
    y, x = grid(shape)
    dice = rng(*seed)
    cx, cy, radius = w * T / 2, h * T / 2, min(w * T / 2 - 6, (h * T / 2 - 5) / FLAT)
    dx = x - cx + 6 * (noise(shape, 19, "wx", *seed) - 0.5)
    dy = (y - cy) / FLAT + 6 * (noise(shape, 19, "wy", *seed) - 0.5)
    away, angle = np.hypot(dx, dy), np.arctan2(dy, dx) / (2 * np.pi) + 0.5
    rings = int(radius // RING)
    step = radius / rings
    ring = np.clip((away / step).astype(int), 0, rings)
    counts = np.array([1, *(max(4, round(2 * np.pi * (r + 0.5) * step / 15))
                            for r in range(1, rings + 1))])
    turns = dice.random(rings + 1)
    place = (angle + turns[ring]) % 1 * counts[ring]
    place += 0.5 * np.sin(2 * np.pi * (place + turns[ring])) * 0.5       # some stones are longer
    stone = place.astype(int) % counts[ring]
    apart = np.minimum(place % 1, 1 - place % 1) * 2 * np.pi * np.maximum(away, 4) / counts[ring]
    apart = np.where(ring == 0, 99, apart)
    between = np.minimum(away % step, step - away % step)
    between = np.where((ring == 0) & (away < step / 2), 99, between)
    gap = np.minimum(apart, between) - 0.7 + 0.9 * (noise(shape, 4, "rim", *seed) - 0.5)
    luck = dice.random((rings + 1, int(counts.max()) + 1, 2))
    tone, laid = luck[ring, stone, 0], luck[ring, stone, 1]
    where = away < radius
    kerb = where & (ring == rings - 1)
    stones = where & (gap > 0) & (~kerb | (laid > 0.10))
    height = np.sqrt(np.clip(gap, 0, 4)) * (1.0 + 0.8 * kerb) + 1.5 * fractal(shape, 8, "f", *seed)
    value = light(np.where(stones, height, 0)) - 0.16 + 0.24 * (tone - 0.5) + 0.07 * kerb
    faces = tones(value, FLOOR, speckle(shape, "stone", *seed), 0.05, steps=12)
    chaff = np.clip(1.25 - 0.9 * away / radius, 0, 1) * noise(shape, 9, "chaff", *seed)
    faces = mix(faces, stable.HAY.light, 0.34 * chaff)                  # polished by hooves
    pic.paint(where, tones(0.34 + 0.4 * noise(shape, 3, "joint", *seed), joinery.REED))
    pic.shade(where & ~stones, 0.42)
    pic.paint(stones, faces)
    inner = np.abs(away - radius + step) < 1.6
    pic.shade(where & inner & (dx + dy < 0), 0.34)                      # the kerb stands higher
    ragged = (away > radius - 1.5) & (noise(shape, 6, "ragged", *seed) > 0.60)
    pic.alpha[ragged] = 0

    drift = fractal(shape, (12, 18), "drift", *seed)                    # what the wind left over
    heap = (away > radius * 0.80) & (away < radius * 1.06)
    thick = heap & (drift + 0.16 * np.sin(angle * 2 * np.pi + 2.4) > 0.56)
    pic.paint(thick, tones(0.52 + 0.9 * (drift - 0.56), stable.HAY,
                           speckle(shape, "straw", *seed, stretch=(1, 4)), 0.26))
    lit = 0.62 + 0 * y
    stable.strokes(pic, 220, heap & (drift > 0.50), lit, "edge", *seed)
    stable.strokes(pic, 90, where, lit, "floor", *seed)
    return pic.surface()


@cached
def straw_heap(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """The straw after the winnowing, with the fork that threw it into the wind."""
    pic = Picture(w * T, h * T)
    seed = ("straw heap", variant)
    base = h * T - 8
    stable.hay_heap(pic, w * T / 2 + 1, base, w * T / 2 - 5, 36, *seed)
    stable.hay_heap(pic, w * T / 2 - 14, base + 3, 13, 15, "small", *seed)
    stable.hay_fork(pic, w * T - 14, base + 4, *seed)
    pic.outline(0.45, 0.1)
    return pic.surface()


def heap_footprint(w: int, h: int) -> Rects:
    return [(5, h * T - 24, w * T - 10, 19)]
