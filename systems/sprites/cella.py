"""What stands and hangs in the hall of the goddess: columns, her curtain, the offering table,
braziers, and what the village has given her over the years.

Everything here is on the single pixel grid (see ``paint``). Things on the wall reach down to
its foot, where people stand to look at them. The statue itself is in ``cult_statue.py``.
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, joinery, pottery, wares
from systems.sprites.cult_statue import GOLD
from systems.sprites.doric import (
    BLUE, LAUREL, OCHRE, RED, STUCCO, column as doric_column, fillet, hanging, swag,
)
from systems.sprites.fireside import FLAME, flames
from systems.sprites.paint import (
    Array, Picture, box, distance, dome, fractal, grid, light, limb, noise, polygon, rng,
    speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached
from systems.sprites.votives import BRONZE, CHAR, MARBLE, VERDIGRIS

T = s.TILE

Rects = list[tuple[int, int, int, int]]

WINE = Ramp((42, 18, 32), (72, 28, 42), (106, 42, 52), (142, 64, 64), (180, 98, 86))
SAFFRON = Ramp((112, 66, 40), (164, 104, 48), (210, 148, 66), (234, 186, 104), (250, 220, 158))
PURPLE = Ramp((44, 26, 48), (72, 40, 70), (104, 60, 92), (140, 90, 116), (182, 136, 150))
WOOD = Ramp((52, 34, 34), (84, 56, 46), (120, 84, 62), (156, 116, 82), (194, 154, 114))
PALE_CLAY = Ramp((120, 84, 66), (164, 122, 92), (204, 164, 126), (228, 196, 158), (244, 222, 190))
SHADOW = (40, 26, 44)               # what hangs on the wall throws a thin shadow

DUSK = (58, 52, 78)                  # what the half-dark away from the fires adds to things
FIRELIGHT = np.array((74, 40, 8))    # and what a fire close by does

BRAZIER_LIGHT = (84, (136, 86, 34))     # radius (in 2 px) and color of the light cast


def _throw(pic: Picture, where: Array, right: int = 3, down: int = 3) -> None:
    """The shadow of something flat on the wall behind it, before it is painted itself."""
    fallen = np.zeros(pic.shape, bool)
    fallen[down:, right:] = where[:-down, :-right]
    pic.paint(fallen, SHADOW, 0.34)
    pic.alpha[fallen] = np.maximum(pic.alpha[fallen], 0.34)


def _drawing(pic: Picture, rows: tuple[str, ...], left: float, top: float,
             colors: dict[str, tuple[float, ...]]) -> None:
    """Paint a small drawing, one letter per pixel."""
    for row, marks in enumerate(rows):
        for column_, mark in enumerate(marks):
            if mark != ".":
                greenery.dot(pic, left + column_, top + row, colors[mark])


# ── The hall ─────────────────────────────────────────────────────────────────

@cached
def column(w: int = 1, h: int = 4, variant: int = 0) -> object:
    """An inner column: slimmer than the ones outside, on a slab of its own.

    It stands in the half-dark; a fire warms its right side on even variants, its left on odd.
    """
    pic = Picture(w * T, h * T)
    seed = ("inner column", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = w * T / 2, h * T - 3.0
    grain = speckle(shape, "slab", *seed, stretch=(1, 2))
    rough = fractal(shape, 5, "slab", *seed)
    pic.paint(box(shape, cx - 14, foot - 12, 28, 8),
              tones(light(rough) + 0.06, STUCCO, grain, 0.04))
    pic.paint(box(shape, cx - 14, foot - 4, 28, 4),
              tones(light(rough) - 0.24 - 0.006 * (x - cx), STUCCO, grain, 0.04))
    pic.paint(box(shape, cx - 14, foot - 4, 28, 1), STUCCO.glow, 0.5)
    pic.shade((dome(shape, cx + 2, foot - 7.5, 13, 4.6) > 0) & pic.mask, 0.36)
    doric_column(pic, cx, foot - 8, 108, 10.2, 8.0, *seed, flutes=18, capital=12, spread=1.75)
    pic.shade(pic.mask, 0.34, DUSK)
    toward = (x - cx) / 14 * (-1 if variant % 2 else 1)
    warm = np.clip(toward + 0.15, 0, 1) * np.clip(1.1 - (foot - y) / 130, 0, 1)
    pic.color = pic.color + (warm * pic.mask)[..., None] * FIRELIGHT
    pic.outline(0.46, 0.12)
    return pic.surface()


def column_footprint(w: int, h: int) -> Rects:
    """The slab under it."""
    return [(w * T // 2 - 13, h * T - 13, 26, 10)]


# Owls and olive sprigs, woven into the border of the curtain
_WOVEN = ("#.###.#...#....", "#######..###...", "#.###.#.#.#.#..", "##.#.##...#..#.",
          ".#####..###....", ".#####.#.#.#...", "..#.#....#.....")


@cached
def temple_curtain(w: int = 5, h: int = 5, variant: int = 0) -> object:
    """The great curtain behind the goddess: wine-red wool with a woven border, on a bronze rod."""
    pic = Picture(w * T, h * T)
    seed = ("curtain", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, half = w * T / 2, w * T / 2 - 8.0
    rail = 8.0
    dice = rng(*seed)
    rings = np.linspace(cx - half + 3, cx + half - 3, 10)
    # It hangs from its rings in shallow bows; below, the bows become long folds
    phase = (x - rings[0]) / (rings[1] - rings[0])
    drop = np.clip((y - rail) / 26, 0, 1)
    sway = 2.2 * (noise(shape, (70, 16), "sway", *seed) - 0.5) * drop
    folds = np.abs(np.sin((phase + sway * 0.18) * np.pi)) ** 0.8
    minor = np.sin((phase * 2.7 + 0.4 * np.sin(phase * 1.7)) * np.pi) * drop
    top = rail + 1.5 + 3.4 * folds
    foot = h * T - 9 + 2.2 * np.sin(phase * np.pi * 1.0 + 0.8) + 1.2 * minor
    cloth = (np.abs(x - cx) < half + 0.8 * np.sin(y / 17)) & (y > top) & (y < foot)
    _throw(pic, cloth, 4, 3)
    value = light(3.6 * (1 - folds) + 1.5 * minor) - 0.16 - 0.10 * folds
    value += 0.10 * (fractal(shape, (40, 12), "dyed", *seed) - 0.5)
    value -= 0.10 * np.clip((y - 90) / 60, 0, 1)
    grain = speckle(shape, "wool", *seed, stretch=(2, 1))
    pic.paint(cloth, tones(value, WINE, grain, 0.03, steps=13))

    # A saffron border on all sides, and scattered stars
    side = half - np.abs(x - cx)
    low = foot - y
    rim = np.minimum(side, low)
    for near, far, paint in ((2, 3.4, SAFFRON), (4.2, 13.4, PURPLE), (14.2, 15.6, SAFFRON)):
        pic.paint(cloth & (rim > near) & (rim < far), tones(value + 0.02, paint, grain, 0.04), 0.92)
    woven = np.array([[mark == "#" for mark in row] for row in _WOVEN])
    band = cloth & (low > 5.4) & (low < 12.4) & (side > 14)
    pick = woven[np.clip((12.4 - low).astype(int), 0, 6), x.astype(int) % 15]
    pic.paint(band & pick, tones(value + 0.10, SAFFRON, grain, 0.04))
    ladder = cloth & (side > 6) & (side < 12) & (low > 14)
    step = np.abs((y % 10) - 5) + np.abs(side - 9)
    pic.paint(ladder & (step < 3.2) & (step > 1.2), tones(value + 0.06, SAFFRON, grain, 0.04))
    for row in range(5):
        for index in range(7):
            sx = cx - 54 + index * 17.5 + (row % 2) * 8.7
            sy = rail + 24 + row * 19 + 2 * (dice.random() - 0.5)
            if abs(sx - cx) < half - 20 and sy < h * T - 32:
                star = (np.abs(x - sx) + np.abs(y - sy) < 2.2) & cloth
                pic.paint(star, tones(value + 0.04, SAFFRON, grain, 0.04), 0.85)

    pic.mould(limb(shape, [(cx - half - 4, rail, 1.9), (cx + half + 4, rail, 1.9)]), BRONZE, 0.06,
              speckle(shape, "rod", *seed))
    for rx in rings:
        ring = np.abs(np.hypot(x - rx, y - rail) - 2.8) < 0.8
        pic.paint(ring, tones(0.75 - 0.08 * (x - rx) - 0.06 * (y - rail), GOLD))
    for end in (-1, 1):
        pic.mould(dome(shape, cx + end * (half + 4), rail, 3.4, 3.4, 3), GOLD, 0.02, above=0.2)
    pic.shade(cloth & (y < rail + 12), 0.24 * np.clip((rail + 12 - y) / 8, 0, 1))
    return pic.surface()


# ── Before the goddess ───────────────────────────────────────────────────────

@cached
def offering_table(w: int = 3, h: int = 2, variant: int = 0) -> object:
    """The table of the goddess: painted marble on carved feet, with today's gifts on it."""
    pic = Picture(w * T, h * T)
    seed = ("trapeza", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot, half = w * T / 2, h * T - 3.0, 42.0
    grain = speckle(shape, "marble", *seed, stretch=(1, 2))
    rough = fractal(shape, 6, "marble", *seed)
    front = foot - 25                                   # the front edge of its top
    back = front - 15

    under = box(shape, cx - half + 5, front + 4, 2 * half - 10, 18)
    pic.paint(under, tones(0.12 + 0.2 * rough, CHAR))
    pic.alpha[under] = 0.45
    for side in (-1, 1):                                # each foot: a scroll above, a paw below
        fx = cx + side * (half - 10)
        leg = polygon(shape, [(fx - 7, front + 4), (fx + 7, front + 4), (fx + 4.6, front + 12),
                              (fx + 6.4, foot), (fx - 6.4, foot), (fx - 4.6, front + 12)])
        value = light(1.4 * rough + 0.6 * dome(shape, fx, front + 14, 8, 14, 4)) - 0.14 \
            - 0.05 * side
        pic.paint(leg, tones(value, MARBLE, grain, 0.04))
        scroll = dome(shape, fx, front + 8, 5.2, 4.6, 2.4)
        pic.mould(scroll, MARBLE, -0.02 - 0.05 * side, grain, above=0.2)
        away = np.hypot(x - fx, y - front - 8)
        pic.paint((np.abs(away - 2.7) < 0.6), RED.mid, 0.75)
        greenery.dot(pic, fx, front + 8, GOLD.light)
        for toe in (-4, 0, 4):
            pic.mould(dome(shape, fx + toe, foot - 1.6, 2.7, 2.2, 2), MARBLE, 0.02 - 0.05 * side,
                      above=0.2)
        pic.paint(box(shape, fx - 5, foot - 6.4, 10, 1), BLUE.mid, 0.75)

    top = polygon(shape, [(cx - half - 3, front), (cx - half + 1, back), (cx + half - 1, back),
                          (cx + half + 3, front)])
    pic.paint(top, tones(light(1.2 * rough) + 0.06, MARBLE, grain, 0.04, steps=12))
    veins = np.abs((x * 0.8 + y * 2.1 + 16 * fractal(shape, 14, "vein", *seed)) % 31 - 15) < 0.6
    pic.shade(top & veins, 0.16)
    edge = box(shape, cx - half - 3, front, 2 * half + 6, 5)
    pic.paint(edge, tones(light(1.2 * rough) - 0.12 - 0.05 * (x - cx) / half, MARBLE, grain, 0.04))
    pic.paint(box(shape, cx - half - 3, front, 2 * half + 6, 1), MARBLE.glow, 0.8)
    worn = noise(shape, 5, "worn", *seed) > 0.26
    tongue = edge & (y > front + 1.6) & (y < front + 4) & (np.floor(x) % 6 < 4) & worn
    pic.paint(tongue, tones(0.52 - 0.04 * (y - front), BLUE), 0.9)
    pic.paint(tongue & (np.floor(x / 6) % 2 == 0), RED.mid, 0.9)
    pic.shade(box(shape, cx - half - 1, front + 5, 2 * half + 2, 3), 0.45)

    # Olive branches laid across, an oil flask, a bowl of oil, honey cakes and pomegranates
    for x0, y0, x1, y1 in ((cx - 34, front - 9, cx - 14, front - 4),
                           (cx - 31, front - 3, cx - 11, front - 7)):
        pic.shade((distance(shape, [(x0 + 1, y0 + 2), (x1 + 1, y1 + 2)]) < 2.2) & pic.mask, 0.3)
        pic.paint(distance(shape, [(x0, y0), (x1, y1)]) < 0.7, WOOD.mid)
        spots = []
        for share in np.linspace(0.05, 1.05, 9):
            for off in (-1.9, 1.9):
                spots.append((x0 + (x1 - x0) * share + 0.5 * off, y0 + (y1 - y0) * share + off,
                              0.60 - 0.10 * np.sign(off) + 0.1 * share))
        greenery.leaves(pic, spots, (greenery.TINY_LEAF, greenery.SMALL_LEAF), LAUREL, x0, *seed,
                        shade=0.3)
        wares.fruit(pic, (x0 + x1) / 2, (y0 + y1) / 2 + 1.6, 1.5, wares.BLACK_OLIVE)
    lekythos = ((0, 0.62), (0.05, 0.62), (0.10, 0.9), (0.55, 1.0), (0.64, 0.86), (0.72, 0.34),
                (0.86, 0.30), (0.92, 0.6), (1.0, 0.66))
    pottery.vessel(pic, cx - 6, front - 5, pottery.scaled(lekythos, 21, 4.4), STUCCO, *seed,
                   bands=((0, 2, "line", pottery.SLIP), (13, 14, "line", pottery.SLIP),
                          (15.4, 21, "line", pottery.SLIP), (5, 11, "dots", (150, 70, 56))),
                   handles=((1, 13, 18.4, 1.4),), grip=1.0)
    pottery.vessel(pic, cx + 6, front - 2, ((0, 3.4), (1.4, 6.0), (3, 7.6), (3.8, 7.8)), BRONZE,
                   *seed, fill=(172, 150, 60), tilt=0.36, bright=0.08)
    greenery.dot(pic, cx + 4, front - 6, (228, 212, 136))
    pottery.vessel(pic, cx + 27, front - 4, ((0, 4.5), (1.2, 9.2), (2, 10.4)), pottery.TERRACOTTA,
                   *seed, tilt=0.36)
    for dx, dy in ((-5, 0), (1, 0.6), (6, -0.4), (-2, -3.2), (3.6, -3.4)):
        wares.loaf(pic, cx + 27 + dx, front - 5 + dy, 3.6, 4.4, *seed, cuts=False)
        greenery.dot(pic, cx + 26 + dx, front - 8.6 + dy, SAFFRON.glow)
    for dx, dy in ((15.6, -9.4), (19.4, -10.4)):
        wares.fruit(pic, cx + dx, front + dy, 2.6, RED, 0.04)
        greenery.dot(pic, cx + dx, front + dy - 3, RED.dark)
    swag(pic, hanging(cx - 24, cx + 24, front + 4, 7, 11), *seed, thick=1.9, blooms=4,
         shadow=(1, 3))
    for dx in (-24, 24):
        fillet(pic, cx + dx, front + 3, 13, *seed, colors=OCHRE if dx > 0 else RED)
    pic.outline(0.5, 0.14)
    return pic.surface()


def table_footprint(w: int, h: int) -> Rects:
    """From one foot to the other."""
    return [(w * T // 2 - 40, h * T - 20, 80, 17)]


@cached
def _stand(w: int, h: int, variant: int) -> Picture:
    """The brazier without its fire."""
    pic = Picture(w * T, h * T)
    seed = ("brazier", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = w * T / 2, h * T - 3.0
    grain = speckle(shape, "bronze", *seed)
    rim = foot - 38
    pic.mould(limb(shape, [(cx, rim + 9, 1.5), (cx + 0.5, foot - 6, 1.3)]), BRONZE, -0.30, grain)
    hoop = [(cx - 8.4, foot - 13), (cx - 4, foot - 11.4), (cx + 4, foot - 11.4),
            (cx + 8.4, foot - 13)]
    pic.mould(limb(shape, [(*spot, 1.1) for spot in hoop]), BRONZE, -0.08, grain, above=0.2)
    for side in (-1, 1):
        leg = limb(shape, [(cx + side * 9, rim + 5, 2.6), (cx + side * 7.0, rim + 14, 2.0),
                           (cx + side * 8.6, foot - 9, 1.5), (cx + side * 10.4, foot - 2.5, 1.7)])
        pic.mould(leg, BRONZE, 0.04 - 0.12 * (side > 0), grain, 0.07)
        pic.mould(dome(shape, cx + side * 11, foot - 1.6, 3.4, 2.3, 2.4), BRONZE,
                  0.06 - 0.10 * (side > 0), grain, above=0.3)
        mask = dome(shape, cx + side * 9.2, rim + 6, 3.2, 3.2, 3)      # a lion's head
        pic.mould(mask, GOLD, 0.02 - 0.10 * (side > 0), grain, above=0.3)
    pottery.vessel(pic, cx, rim + 9, ((0, 4), (1.6, 8.4), (4.4, 12.2), (7.4, 13.4), (9, 14.4)),
                   BRONZE, *seed, tilt=0.30, bright=0.04, fill=CHAR.deep)
    band = (np.abs(y - rim - 4.6 - 0.020 * (13 ** 2 - (x - cx) ** 2) ** 1) < 1.0) \
        & (np.abs(x - cx) < 12)
    pic.paint(band & (np.floor(x) % 3 > 0) & pic.mask, GOLD.light, 0.8)
    bed = ((x - cx) / 12.4) ** 2 + ((y - rim) / 4.8) ** 2 < 1
    coals = noise(shape, 2.4, "coals", *seed)
    pic.paint(bed, tones(0.10 + 0.5 * coals, CHAR))
    pic.paint(bed & (coals > 0.5), FLAME[1])
    pic.paint(bed & (coals > 0.68), FLAME[2])
    warm = np.clip(1 - np.abs(y - rim - 2) / 12, 0, 1) * np.clip(1 - np.abs(x - cx) / 17, 0, 1)
    pic.color = pic.color + (warm * pic.mask)[..., None] * np.array((52, 24, 4))
    pic.outline(0.5, 0.14)
    return pic


@cached
def brazier(w: int = 1, h: int = 3, variant: int = 0, frame: int = 0) -> object:
    """A bronze fire bowl on three lion's feet; it burns day and night."""
    pic, _, _ = _stand(w, h, variant).cut(0, 0, w * T, h * T)
    cx, rim = w * T / 2, h * T - 41.0
    flames(pic, cx, rim + 3, 22, 32, frame, "brazier", variant, count=5, sparks=4)
    y, x = grid(pic.shape)                              # the near rim is in front of the fire
    near = (((x - cx) / 14.6) ** 2 + ((y - rim) / 6.2) ** 2 < 1) \
        & (((x - cx) / 12.6) ** 2 + ((y - rim + 0.6) / 4.8) ** 2 > 1) & (y > rim + 1)
    pic.paint(near, tones(0.86 - 0.02 * (x - cx), BRONZE))
    return pic.surface()


def brazier_footprint(w: int, h: int) -> Rects:
    """Its three feet."""
    return [(w * T // 2 - 11, h * T - 12, 22, 9)]


# ── What people have given ───────────────────────────────────────────────────

@cached
def wall_gifts(w: int = 2, h: int = 4, variant: int = 0) -> object:
    """Gifts on the wall: 0 old shields, 1 wreaths from the games, 2 painted tablets, 3 an oar."""
    pic = Picture(w * T, h * T)
    paint = (_shields, _wreaths, _tablets, _oar)[variant % 4]
    paint(pic, w * T / 2, "gifts", variant)
    pic.shade(pic.alpha > 0.5, 0.24, DUSK)
    return pic.surface()


def gifts_footprint(w: int, h: int) -> Rects:
    """The foot of the wall below them: where people stop to look."""
    return [(6, h * T - 5, w * T - 12, 4)]


_COCK = (".....rr....", "....rrkk...", ".....kkko..", "k....kkr...", "kk..kkkk...", "bkkkkkkk...",
         "bbkkkkkk...", ".bkkkkk....", "...kkk.....", "...o.o.....", "..oo.oo....")


def _shields(pic: Picture, cx: float, *seed: object) -> None:
    """Two round shields and a spear, hung up after a war that is long over."""
    shape = pic.shape
    y, x = grid(shape)
    grain = speckle(shape, "shields", *seed)
    spear = limb(shape, [(cx + 16, 112, 1.4), (cx - 14, 12, 1.2)])
    _throw(pic, spear > 0.3)
    pic.mould(spear, WOOD, 0.08, grain, above=0.2)
    pic.mould(limb(shape, [(cx - 13.6, 13, 1.6), (cx - 14.6, 8, 2.4), (cx - 16.6, 1, 0.6)]), BRONZE,
              0.05, grain, above=0.2)
    for sx, sy, r, face, own in ((cx - 9, 36, 19.5, RED, 0), (cx + 10, 73, 18.5, STUCCO, 1)):
        away = np.hypot(x - sx, y - sy)
        _throw(pic, away < r, 4, 4)
        bulge = 6.5 * np.sqrt(np.clip(1 - (away / (r + 3)) ** 2, 0, 1))
        dent = 2.6 * dome(shape, sx + 7, sy + 6, 5.5, 4.6) if own else 0
        value = light(bulge - dent + 0.7 * fractal(shape, 6, "beaten", own, *seed)) - 0.06
        pic.paint(away < r, tones(value, BRONZE, grain, 0.05, steps=12))
        pic.shade((away < r - 2.6) & (away > r - 3.8), 0.45)
        worn = fractal(shape, 6, "worn", own, *seed)
        field = (away < r - 3.6) & (worn < 0.66)
        pic.paint(field, tones(value - 0.06, face, grain, 0.05))
        if own:
            ink = {"k": (54, 34, 40), "r": RED.mid, "o": OCHRE.mid, "b": BLUE.dark}
            _drawing(pic, _COCK, sx - 6, sy - 6, ink)
        else:                                           # a star with curved rays
            turn = np.arctan2(y - sy, x - sx) + 0.09 * away
            rays = field & (np.cos(turn * 6) > 0.1 + 0.055 * away) & (away < 13.5)
            pic.paint(rays, tones(value + 0.04, STUCCO, grain, 0.05))
            pic.paint(away < 2.4, BRONZE.light)
        pic.paint((away < r) & (away > r - 1.3) & (x - sx + y - sy < -4), BRONZE.glow, 0.7)
        pic.paint((away < r) & (away > r - 1.2) & (x - sx + y - sy > 5), BRONZE.deep, 0.7)


def _wreaths(pic: Picture, cx: float, *seed: object) -> None:
    """Wreaths with ribbons, brought home from games; the oldest has nearly fallen to dust."""
    shape = pic.shape
    straw = Ramp((92, 72, 50), (130, 104, 64), (166, 138, 86), (196, 170, 116), (222, 202, 154))
    for wx, wy, r, colors, blooms, ribbon in ((cx - 12, 24, 12.5, LAUREL, 3, RED),
                                              (cx + 14, 44, 11, straw, 0, STUCCO),
                                              (cx - 9, 76, 13, greenery.CAPER, 4, OCHRE)):
        turns = np.linspace(-0.40 * np.pi, 1.40 * np.pi, 19)
        ring = [(wx + r * np.cos(a), wy + r * 1.02 * np.sin(a)) for a in turns]
        _throw(pic, distance(shape, ring) < 2.8, 3, 3)
        peg = (wx, wy - r - 3)
        pic.paint(box(shape, peg[0] - 1.2, peg[1] - 1, 2.4, 3), BRONZE.mid)
        swag(pic, ring, wx, *seed, thick=2.8, colors=colors, blooms=blooms, shadow=(0, 0))
        for dx, long in ((-2.5, 13), (1.5, 17)):
            fillet(pic, wx + dx, wy + r - 1, long, *seed, colors=ribbon)
        knot = dome(shape, wx, wy + r, 3.2, 2.2, 2)
        pic.mould(knot, ribbon, 0.06, above=0.2)


# Painted on wood by someone who was afraid, and then was not: letters are colors
_PICTURES = (
    ("....w.....k....", "...ww.....kww..", "..www..k..kwww.", ".wwww..kk.kwww.", "......kkk.k....",
     "k...rkkkkkkk..k", "kk.krkkrkkrkkkk", ".kkkkkkkkkkkkk.", "..bb.kkkkkk.bb.", "bbwwbbbbbbbbwwb",
     "bwbbwwbbbwwbbbb"),
    ("..k.k.......", "..kkk.......", ".kkwk.......", ".kkkkk......", "...kkkkkkkk.", "...kkkkkkkkk",
     "...kkkkkkkkk", "...kk....kk.", "...kk....kk.", "..gkkg.ggkkg", "gggggggggggg"),
    ("....kk....", "...kkkk...", "...koo....", "...oo.....", "..rrrr.oo.", ".rrrroooww",
     ".rrroowwww", ".rrrrrrww.", ".rrrrrr...", ".rrrrrrr..", ".rrrrrrr.."),
    ("..ooo...", "..ooo...", "..ooo...", "..ooo...", "..oooo..", "..ooooo.", "..oooooo",
     "...ooooo"),
    ("...kkk....", "..kookk...", "...ook....", "...www..k.", "..owwwo.k.", ".o.www.ok.",
     "...www..k.", "...o.o..k.", "...o.o..k.", "..oo.oo.k."),
)


def _tablets(pic: Picture, cx: float, *seed: object) -> None:
    """Small painted boards: a ship in a storm, a donkey, a baby, a foot, someone who came back."""
    shape = pic.shape
    y, x = grid(shape)
    grain = speckle(shape, "tablets", *seed, stretch=(1, 2))
    ink = {"k": (58, 38, 42), "r": RED.mid, "b": BLUE.mid, "w": STUCCO.glow, "o": (178, 112, 78),
           "g": (112, 122, 70)}
    places = ((-28, 20, 0, 0.0), (3, 12, 1, 0.03), (8, 38, 2, -0.02), (-26, 46, 4, 0.02),
              (-7, 63, 3, 0.0))
    for (dx, top, index, lean), ground in zip(places, (STUCCO, PALE_CLAY, STUCCO, OCHRE, STUCCO)):
        rows = _PICTURES[index]
        wide, tall = len(rows[0]) + 8, len(rows) + 9
        left = cx + dx
        slope = lean * (x - left)
        gable = (index == 0) * (wide / 2 - np.abs(x - left - wide / 2)) * 0.36
        board = (x > left) & (x < left + wide) & (y > top + slope - gable) \
            & (y < top + tall + slope)
        nail = (left + wide / 2, top - 4 - 3 * (index == 0))
        for end in (left + 4, left + wide - 4):         # it hangs on a cord
            pic.paint(distance(shape, [(end, top + 1), nail]) < 0.55, WOOD.mid)
        greenery.dot(pic, *nail, BRONZE.light)
        _throw(pic, board, 2, 3)
        value = 0.58 + 0.22 * (fractal(shape, (4, 12), "board", index, *seed) - 0.5)
        pic.paint(board, tones(value - 0.06, WOOD, grain, 0.08))
        inner = board & (x > left + 1) & (x < left + wide - 1) & (y > top + 1 + slope - gable) \
            & (y < top + tall - 1 + slope)
        pic.paint(inner, tones(value + 0.12, ground, grain, 0.04))
        worn = fractal(shape, 4, "rubbed", index, *seed) > 0.68
        pic.paint(inner & worn, tones(value, WOOD, grain, 0.08), 0.6)
        pic.shade(board & (y > top + tall - 1 + slope), 0.4)
        for row, marks in enumerate(rows):
            for column_, mark in enumerate(marks):
                if mark != ".":
                    px = left + 4 + column_
                    greenery.dot(pic, px, top + 4 + row + round(lean * (px - left)), ink[mark])


def _oar(pic: Picture, cx: float, *seed: object) -> None:
    """The oar and the net of a man who came home, with corks and one bronze fish hook."""
    shape = pic.shape
    y, x = grid(shape)
    grain = speckle(shape, "oar", *seed, stretch=(2, 1))
    # The net hangs in a bow from two pegs, folded double
    bow = 34 + 26 * (1 - ((x - cx - 2) / 27) ** 2)
    top = 14 + 9 * (1 - ((x - cx - 2) / 27) ** 2)
    net = (np.abs(x - cx - 2) < 26) & (y > top) & (y < bow)
    mesh = (np.abs((x + 0.6 * y) % 5 - 2.5) < 0.6) | (np.abs((x - 0.6 * y) % 5 - 2.5) < 0.6)
    cord = Ramp((86, 64, 52), (126, 98, 74), (162, 134, 102), (194, 168, 132), (220, 200, 168))
    pic.paint(net, SHADOW)
    pic.alpha[net] = 0.30
    pic.paint(net & mesh, tones(0.62 - 0.012 * (x - cx) + 0.3 * (fractal(shape, 6, "net") - 0.5),
                                cord))
    for line in (top, bow):
        rope = (np.abs(x - cx - 2) < 26) & (np.abs(y - line) < 1.1)
        pic.paint(rope, tones(0.66 - 0.2 * (y - line), cord, grain, 0.08))
    for index in range(7):
        px = cx - 22 + index * 8
        py = 34 + 26 * (1 - ((px - cx - 2) / 27) ** 2) + 1.5
        wares.fruit(pic, px, py, 2.6, pottery.TERRACOTTA if index % 2 else WOOD, squash=0.8)
    oar = limb(shape, [(cx - 19, 2, 1.7), (cx + 11, 78, 1.8)])
    blade = limb(shape, [(cx + 10, 76, 2.2), (cx + 13, 84, 4.8), (cx + 20.5, 102, 5.2)])
    whole = np.maximum(oar, blade * 0.55)
    _throw(pic, whole > 0.35, 3, 4)
    pic.mould(oar, WOOD, 0.10, grain, 0.06, above=0.2)
    pic.mould(blade * 0.55, WOOD, 0.12, grain, 0.06, above=0.2)
    pic.paint((blade > 0.5) & (y > 92) & (y < 97), tones(0.62 - 0.02 * (x - cx), RED), 0.85)
    pic.paint((blade > 0.5) & (y > 98.5) & (y < 100), BLUE.mid, 0.85)
    for px, py in ((cx - 12, 23), (cx + 24, 18), (cx + 4, 64)):
        pic.paint(box(shape, px - 1.4, py - 1.4, 2.8, 2.8), BRONZE.light)
    fillet(pic, cx - 15, 14, 17, *seed)


# The goddess gets a new dress every few years; this is the scene woven into its front
_WEAVE = ("#.#", "###", ".#.", "...", "#..", "##.", ".##", "...", ".#.", "###", "#.#", "...")


@cached
def peplos_stand(w: int = 1, h: int = 2, variant: int = 0) -> object:
    """The robe the women of the village are weaving for the goddess, on a wooden stand."""
    pic = Picture(w * T, h * T)
    seed = ("peplos", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = w * T / 2, h * T - 3.0
    grain = speckle(shape, "wool", *seed, stretch=(1, 2))
    top = foot - 52
    for side in (-1, 1):
        joinery.pole(pic, [(cx, foot - 7, 1.6), (cx + side * 9, foot - 1.2, 1.7)], side, *seed)
    joinery.pole(pic, [(cx, foot - 1, 1.7), (cx, top - 4, 1.6)], "post", *seed)
    pic.mould(dome(shape, cx, top - 5, 2.6, 2.6, 2.4), GOLD, above=0.2)
    joinery.pole(pic, [(cx - 14, top + 2, 1.5), (cx + 14, top + 1, 1.5)], "bar", *seed)

    up = foot - y
    half = np.interp(up, [5, 20, 30, 34, 46, 51], [14.6, 11.6, 7.8, 8.6, 12.6, 11.8])
    dx = x - cx
    hem = 6.5 + 1.4 * np.sin(dx * 0.62 + 0.8)
    neck = 51 - np.where(np.abs(dx) < 6.5, 5.5 * np.sqrt(np.clip(1 - (dx / 6.5) ** 2, 0, 1)), 0)
    behind = (np.abs(dx) < 6.5) & (up > neck - 1) & (up < 50.4)
    pic.paint(behind, tones(0.24 + 0.05 * np.sin(dx), SAFFRON))
    cloth = (np.abs(dx) < half) & (up > hem) & (up < neck)
    folds = np.sin(dx / half * 10.5 + 0.4 * np.sin(up / 9) + 0.5)
    value = light(1.5 * folds + 6 * np.sqrt(np.clip(1 - (dx / 14) ** 2, 0, 1))) - 0.06
    pic.paint(cloth, tones(value, SAFFRON, grain, 0.03, steps=12))
    over = 23.5 + 1.4 * np.sin(dx * 0.7)                # the part folded over to the hips
    pic.shade(cloth & (up < over) & (up > over - 2.4), 0.36)
    pic.paint(cloth & (np.abs(up - over - 1.4) < 1.2), tones(value - 0.04, PURPLE, grain, 0.04))
    pic.paint(cloth & (up < hem + 4) & (up > hem + 1.2), tones(value - 0.04, PURPLE, grain, 0.04))
    pic.paint(cloth & (np.abs(up - 31) < 1.4), tones(value, PURPLE, grain, 0.04))
    pic.shade(cloth & (np.abs(up - 29) < 0.8), 0.34)
    strip = cloth & (np.abs(dx) < 3.4) & (up < over - 1)
    pic.paint(strip, tones(value - 0.02, PURPLE, grain, 0.04))
    for row in range(int(foot - 22), int(foot - 9)):
        for column_, mark in enumerate(_WEAVE[row % len(_WEAVE)]):
            if mark == "#" and strip[row, int(cx) - 2 + column_]:
                greenery.dot(pic, int(cx) - 2 + column_, row, SAFFRON.glow)
    for side in (-1, 1):                                # pins at the shoulders
        pic.mould(dome(shape, cx + side * 9, top + 3.4, 2.0, 2.0, 1.8), GOLD, 0.1, above=0.1)
    pic.outline(0.5, 0.16)
    return pic.surface()


def peplos_footprint(w: int, h: int) -> Rects:
    """The feet of the stand."""
    return [(w * T // 2 - 11, h * T - 11, 22, 8)]


# Bronze and clay figures as the smith at the harbor makes them: a-e metal, dark to light
_SMALL_GIFTS = (
    ("..ed.........", ".eedd........", "eddcd........", "..dcc.......b", "..dcc......bb",
     "..edddddddcb.", "..eddddddccb.", "..ddddddccb..", "..dc.....cb..", "..dc.....cb..",
     "..dc.....cb..", ".ddc....ccb.."),
    ("e.......e...", ".e.....d....", ".eeddddc....", ".edkddkcdddc", "..eddddddddc", "..edddddddcb",
     "...dddddddcb", "...ddcccccb.", "...dc...cb..", "...dc...cb..", "..ddc..ccb.."),
    ("....de...", "...dedd..", "...eddc..", "....dc...", "..eeddc..", ".ed.ddcc.", ".d.edcb.c",
     "...edc..c", "...edcb..", "...dccb..", "..dc..cb.", "..dc..cb.", "..dc..cb.", ".ddc..ccb"),
    ("..eeed..", "..eddc..", "..eddc..", "..eddc..", "..eddcc.", "..edddcc", ".eedddddc",
     ".eddddddcc", "ddddddddcb"),
)


@cached
def small_bronzes(w: int = 2, h: int = 2, variant: int = 0) -> object:
    """A low stone shelf of small gifts: a horse, a bull, a wrestler, a clay foot that healed."""
    pic = Picture(w * T, h * T)
    seed = ("small gifts", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot = w * T / 2, shape[0] - 3.0
    grain = speckle(shape, "bench", *seed, stretch=(1, 2))
    rough = fractal(shape, 6, "bench", *seed)
    half, front = w * T / 2 - 4, foot - 12
    for side in (-1, 1):
        block = box(shape, cx + side * (half - 9) - 6, front + 3, 12, 9)
        pic.paint(block, tones(light(1.6 * rough) - 0.26 - 0.04 * side, MARBLE, grain, 0.05))
    gap = box(shape, cx - half + 14, front + 3, 2 * half - 28, 7)
    pic.paint(gap, CHAR.deep)
    pic.alpha[gap] = 0.6
    pic.paint(box(shape, cx - half, front - 10, 2 * half, 10),
              tones(light(1.2 * rough) + 0.02, MARBLE, grain, 0.04))
    pic.paint(box(shape, cx - half, front, 2 * half, 4),
              tones(light(1.4 * rough) - 0.18 - 0.05 * (x - cx) / half, MARBLE, grain, 0.04))
    pic.paint(box(shape, cx - half, front, 2 * half, 1), MARBLE.glow, 0.7)
    pic.shade(box(shape, cx - half + 1, front + 4, 2 * half - 2, 2), 0.4)
    left = cx - half + 3
    for index, (rows, ramp) in enumerate(zip(_SMALL_GIFTS, (BRONZE, VERDIGRIS, BRONZE, PALE_CLAY))):
        colors = {mark: ramp[tone] for tone, mark in enumerate("abcde")}
        colors["k"] = CHAR.deep
        base = front - 2 - (index % 2) * 3
        wide = len(rows[-1])
        pic.shade((((x - left - wide / 2 - 2) / (wide / 2 + 2)) ** 2 + ((y - base) / 2.2) ** 2 < 1)
                  & pic.mask, 0.36)
        _drawing(pic, rows, left, base - len(rows) + 1, colors)
        left += wide + 1.6
    pic.outline(0.5, 0.16)
    return pic.surface()


def bench_footprint(w: int, h: int) -> Rects:
    """The whole shelf."""
    return [(4, h * T - 17, w * T - 8, 14)]


@cached
def offering_chest(w: int = 1, h: int = 1, variant: int = 0) -> object:
    """A chest with a slot in its lid, for whoever has a coin to spare; a few lie beside it."""
    pic = Picture(w * T, h * T)
    seed = ("offering chest", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot, half = w * T / 2, h * T - 3.0, 13.0
    grain = speckle(shape, "chest", *seed, stretch=(1, 3))
    rough = fractal(shape, (3, 11), "chest", *seed)
    front = foot - 13
    body = box(shape, cx - half, front, 2 * half, 13)
    pic.paint(body, tones(0.40 + 0.4 * (rough - 0.5) - 0.008 * (x - cx), WOOD, grain, 0.07))
    pic.shade(body & (np.abs((y - front) % 6.4 - 0.4) < 0.5), 0.4)
    lid = box(shape, cx - half - 1, front - 10, 2 * half + 2, 10)
    curve = 3.2 * np.sin(np.clip((y - front + 10) / 10, 0, 1) * np.pi)
    pic.paint(lid, tones(light(curve) + 0.02 + 0.3 * (rough - 0.5), WOOD, grain, 0.06))
    pic.paint(box(shape, cx - half - 1, front - 1, 2 * half + 2, 2.4), WOOD.dark)
    pic.paint(box(shape, cx - half - 1, front - 1.6, 2 * half + 2, 1), WOOD.glow, 0.7)
    for bx in (-9.5, 9.5):                              # bronze bands with nails
        strap = (np.abs(x - cx - bx) < 1.6) & (y > front - 10) & (y < foot)
        pic.paint(strap, tones(light(curve) * (y < front) + 0.5 * (y >= front), BRONZE, grain,
                               0.07))
        for ny in (front - 7, front + 4, front + 10):
            greenery.dot(pic, cx + bx - 0.5, ny, BRONZE.glow)
    pic.paint(box(shape, cx - 3.5, front - 6.6, 7, 1.6), CHAR.deep)
    pic.paint(box(shape, cx - 3.5, front - 7.6, 7, 1), BRONZE.light)
    pic.mould(dome(shape, cx, front + 4.4, 3.0, 3.4, 2.4), BRONZE, 0.06, grain, above=0.2)
    greenery.dot(pic, cx, front + 4.6, CHAR.deep)
    greenery.dot(pic, cx, front + 5.6, CHAR.deep)
    for px, py in ((cx + 5, front - 3.4), (cx - 7, front - 5), (cx + 4, front - 8)):  # coins
        pic.paint(wares.ellipse(pic, px, py, 1.7, 1.1), MARBLE.light)
        greenery.dot(pic, px + 0.6, py + 0.6, CHAR.light)
    for px, own in ((cx - half + 2, 0), (cx + half - 2, 1)):
        pic.paint(box(shape, px - 2, foot - 2, 4, 2), tones(0.3 - 0.05 * own, WOOD, shape=shape))
    pic.outline(0.5, 0.18)
    return pic.surface()


def chest_footprint(w: int, h: int) -> Rects:
    """The chest."""
    return [(3, h * T - 14, w * T - 6, 11)]
