"""The temple of Athena above the village: a Doric front, painted, seen a little from above.

Everything here is on the single pixel grid (see ``paint``). It is painted back to front: the
roof, the painted gable, the porch with its bronze doors in the shade of the beam, then the
six columns, the beam on top of them and the steps with what people have brought.
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, joinery, pottery
from systems.sprites.doric import (
    BLUE, HONEY, LIMESTONE, OCHRE, RED, STUCCO, bare, column, cuts, dressed, fillet,
    hanging, swag, weathered,
)
from systems.sprites.masonry import FIELDSTONES, fit, joints, lay_courses, stonework
from systems.sprites.paint import (
    Picture, box, distance, dome, fractal, grid, light, mix, noise, polygon, rng,
    speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pediment import GLAZE, Gable, entablature, palmette, pediment, roof, sphinx
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

BRONZE = Ramp((50, 38, 34), (88, 66, 46), (134, 104, 62), (180, 148, 90), (228, 206, 146))
GILT = Ramp((74, 44, 32), (124, 80, 42), (182, 130, 60), (224, 180, 98), (252, 228, 158))
IVORY = Ramp((104, 76, 62), (152, 118, 92), (200, 166, 130), (228, 202, 166), (246, 230, 200))
DIM = Ramp((24, 16, 24), (40, 27, 33), (64, 43, 43), (98, 66, 54), (136, 96, 68))

# Heights, in px up from the bottom of the sprite
GROUND = 6                          # the foot of the lowest step
RISE, TREAD = 10, 5                 # front and top side of a step
FLOOR = GROUND + 3 * RISE + 2 * TREAD               # the front edge of the porch
SHAFT = FLOOR + 7                   # the middle of a column's foot
WALL = FLOOR + 26                   # where the back wall meets the floor
COLUMN = 118                        # height of a column with its capital
SILL = WALL - 2                     # how far up people can walk, see ``ObjectType.sill``
DOOR = 82                           # height of the door
HALVES = (171, 164, 157)            # half widths of the steps, from the ground up
AXES = (31, 87, 139)                # the columns, from the middle outwards
BEAM = 151                          # half the length of the beam
CORNICE = 46                        # from the foot of the beam to the top of the cornice
RAKE = 54                           # how much higher the gable's point is than its eaves

SUN_BACK, SUN_ACROSS = 0.36, 0.68   # what a px of height casts on the floor (see ``terrain``)


@cached
def temple(w: int = 11, h: int = 10, variant: int = 0) -> object:
    """The temple, designed for 11x10 tiles; the way in is the middle tile column."""
    pic = Picture(w * T, h * T)
    seed = ("temple", variant)
    base, cx = h * T, w * T / 2
    foot = base - SHAFT                                 # the columns stand here
    beam_foot = foot - COLUMN + 1
    middles = _triglyphs(cx)

    # Big parts are painted on their strip of the picture only, which is much quicker
    crest = beam_foot - CORNICE
    gable = Gable(cx, BEAM + 15, crest, crest - RAKE, crest - RAKE - 5)
    above, *place = pic.cut(0, 0, w * T, crest + 12)
    roof(above, gable, *seed)
    pic.put(above, *place)
    _porch(pic, cx, base, beam_foot, *seed)
    hall, _, top = pic.cut(0, beam_foot - 2, w * T, base - FLOOR - beam_foot + 4)
    for axis in (-3, 3, -2, 2, -1, 1):
        x = cx + np.sign(axis) * AXES[abs(axis) - 1]
        _column_shade(hall, x, foot - top)
        column(hall, x, foot - top, COLUMN, 12.6, 10.2, *seed)
    pic.put(hall, 0, top)
    above, *place = pic.cut(0, 0, w * T, crest + 12)
    pediment(above, gable, crest, *seed)
    pic.put(above, *place)
    beam, _, top = pic.cut(0, crest - 2, w * T, CORNICE + 44)
    entablature(beam, cx - BEAM, cx + BEAM, beam_foot - top, middles, *seed)
    _garlands(beam, cx, beam_foot - top, *seed)
    pic.put(beam, 0, top)
    steps, _, top = pic.cut(0, base - FLOOR - 34, w * T, FLOOR + 34)
    _crepidoma(steps, cx, base - top, *seed)
    _offerings(steps, cx, base - top, *seed)
    pic.put(steps, 0, top)
    above, *place = pic.cut(0, 0, w * T, crest + 12)
    for side in (-1, 1):
        sphinx(above, cx + side * (gable.half - 13), gable.eave + 1, flip=side < 0, hair=GLAZE)
    palmette(above, cx, gable.ridge + 1, 36, *seed)
    pic.put(above, *place)
    pic.outline(0.5, 0.2)
    return pic.surface()


def _triglyphs(cx: float) -> list[float]:
    """One over every column and one between two; the last ones close the corners."""
    corner = BEAM - 6.5
    right = [AXES[0], (AXES[0] + AXES[1]) / 2, AXES[1], (AXES[1] + corner) / 2, corner]
    return [cx + dx for dx in (*(-dx for dx in reversed(right)), 0, *right)]


# ── Porch ────────────────────────────────────────────────────────────────────

def _porch(pic: Picture, cx: float, base: int, beam_foot: float, *seed: object) -> None:
    """The hall behind the columns: sun falls between them on the floor and the painted wall."""
    left, right = int(cx - HALVES[2]), int(cx + HALVES[2])
    whole, (pic, cut_x, cut_y) = pic, pic.cut(left, beam_foot - 4, right - left,
                                              base - FLOOR - beam_foot + 4)
    cx, base, beam_foot = cx - cut_x, base - cut_y, beam_foot - cut_y
    shape = pic.shape
    y, x = grid(shape)
    foot, wall_foot, front = base - SHAFT, base - WALL, base - FLOOR
    inner = BEAM - 3                                    # the side walls end here
    grain = speckle(shape, "porch", *seed, stretch=(1, 2))

    # Slabs of the floor, polished by feet towards the door
    floor = y > wall_foot
    slabs = light(1.3 * fractal(shape, 6, "floor", *seed)) + 0.04
    row = np.searchsorted((wall_foot + 7, wall_foot + 16), y[:, 0])
    joints = np.zeros(shape, bool)
    for index in range(3):
        for line in cuts(-20, shape[1] + 20, 36, "floor", index, *seed):
            slant = line + (line - cx) * 0.02 * (y - wall_foot)
            joints |= (row == index)[:, None] & (np.abs(x - slant) < 0.6)
    joints |= (np.abs(y - wall_foot - 7) < 0.6) | (np.abs(y - wall_foot - 16) < 0.6)
    pic.paint(floor, tones(slabs, LIMESTONE, grain, 0.045, steps=11))
    pic.shade(floor & joints & (noise(shape, 5, "floor joint", *seed) > 0.25), 0.32)

    # The wall: stucco over a red dado with a blue line, a painted band under the ceiling
    wall = ~floor & (np.abs(x - cx) < inner)
    up = wall_foot - y
    value = light(2.0 * fractal(shape, (13, 19), "wall", *seed)) - 0.04 \
        + 0.2 * (fractal(shape, 30, "wall tone", *seed) - 0.5)
    pic.paint(wall, tones(value, STUCCO, grain, 0.04, steps=12))
    worn = fractal(shape, 6, "dado", *seed)
    dado = wall & (up < 25) & (worn > 0.30)
    pic.paint(dado, tones(value - 0.16, RED, grain, 0.05), 0.88)
    for line, thick, paint in ((26.5, 1.1, OCHRE), (29.4, 0.9, BLUE)):
        pic.paint(wall & (np.abs(up - line) < thick) & (worn > 0.34),
                  tones(value - 0.1, paint, grain, 0.05))
    bare(pic, wall, 0.70, "wall", *seed, cell=11, more=0.10 * np.clip(1 - up / 16, 0, 1))
    pic.shade(wall & (up < 1.6), 0.4)
    pic.shade(floor & (up > -3), 0.24)

    _door(pic, cx, wall_foot, *seed)
    _dedications(pic, cx, wall_foot, *seed)

    # Shade: how high does the ray to each spot pass the line of columns?
    behind = np.where(floor, foot - y, foot - wall_foot)
    passes = np.maximum(behind, 0) / SUN_BACK + np.where(floor, 0, up)
    across = np.maximum(behind, 0) / SUN_BACK * SUN_ACROSS
    wobble = 1.4 * (noise(shape, 7, "ragged", *seed) - 0.5)
    dark = passes + wobble > COLUMN - 2
    for axis in AXES:
        for side in (-1, 1):
            away = np.abs(x - cx - side * axis - across + wobble)
            dark |= (away < np.where(passes > COLUMN - 13, 15, 12.4 - 0.02 * passes)) & (behind > 0)
    dark |= x < cx - inner + 0.9 * np.maximum(behind, 0)
    depth = 0.46 + 0.16 * np.clip(up / 90, 0, 1)
    dark &= ~((np.abs(x - cx) < 10.5) & (up > 0) & (up < DOOR))      # the lamps light this
    pic.shade(dark, depth, (54, 32, 46))
    soft = np.zeros(shape, bool)
    soft[:, 1:] = dark[:, :-1]
    pic.shade(soft & ~dark, 0.24, (54, 32, 46))
    pic.shade(up > 84, 0.35, (30, 20, 34))
    pic.alpha[(np.abs(x - cx) > inner) & (up > 0)] = 0
    whole.put(pic, cut_x, cut_y)


# Athena in the dusk of her house: gilded helmet, aegis and hem, an ivory face and arms
_GODDESS = (
    ".......r.......s.",
    ".....rrrrr.....g.",
    "....rrGgGRr....s.",
    "....rGlggmR....s.",
    "....GlgggmdR...s.",
    "....GgffeedR...s.",
    "....GEfEfeRR...s.",
    ".....fffee.R...s.",
    ".....fEEe......s.",
    "......feE......s.",
    "....GgfeEmG....s.",
    "...GlgmgmgmG..eg.",
    "..flGmgGmgmdeee..",
    "..ffGgmgmgmd.....",
    "..feGmgGmgmd.....",
    ".ff.gGmgmmd......",
    ".fe..Gggmd.......",
    ".ge..llmmd.......",
    "ggmG.lmlmmd......",
    "gGmd.lmlmmd......",
    ".Gd..lmlmmdd.....",
    ".....lmlmmdd.....",
    "....llmlmmdd.....",
    "....lmmlmmdd.....",
    "....lmmlmmdd.....",
    "....lmmlmmdd.....",
    "....lmmlmmddd....",
    "....lmmlmmddd....",
    "...llmmlmmddd....",
    "...GgGgGgGmdd....",
    "...llmmlmmddd....",
    "...lmmmlmmmdd....",
)


def _door(pic: Picture, cx: float, sill: float, *seed: object) -> None:
    """Tall doors plated with bronze stand open; lamps burn before the goddess inside."""
    shape = pic.shape
    y, x = grid(shape)
    top, half = sill - DOOR, 20.0
    grain = speckle(shape, "door", *seed)
    inside = (np.abs(x - cx) < half) & (y > top) & (y < sill)
    glow = np.clip(1 - np.hypot((x - cx) / 24, (y - sill + 34) / 48), 0, 1)
    pic.paint(inside, tones(0.10 + 0.66 * glow ** 1.2, DIM, grain, 0.05, steps=12))
    floor = inside & (y > sill - 26)
    pic.paint(floor, tones(0.42 + 0.012 * (y - sill) + 0.4 * glow - 0.10 * (y % 7 < 1), DIM, grain,
                           0.05, steps=12))
    beam = polygon(shape, [(cx - 14, sill), (cx + 4, sill), (cx + 15, sill - 14),
                           (cx - 2, sill - 14)])
    pic.paint(inside & beam, tones(0.80, OCHRE, grain, 0.06, shape=shape), 0.62)

    # The statue on its block, shining where the lamps reach it
    stand = sill - 24
    block = box(shape, cx - 9, stand - 1, 18, 8)
    pic.paint(block, tones(0.46 - 0.02 * (x - cx) - 0.10 * (y > stand + 2), HONEY, grain, 0.05))
    pic.shade(block & (y > stand + 1.4) & (y < stand + 2.6), 0.4)
    palette = {"G": GILT.glow, "g": GILT.light, "m": GILT.mid, "d": GILT.dark, "l": GILT.light,
               "r": RED.light, "R": RED.dark, "f": IVORY.light, "e": IVORY.mid, "E": IVORY.dark,
               "s": GILT.mid}
    left, head = int(cx) - 8, int(stand) - len(_GODDESS)
    for row, marks in enumerate(_GODDESS):
        for column_, mark in enumerate(marks):
            if mark != ".":
                far = 1.06 - 0.010 * abs(row - 8)
                greenery.dot(pic, left + column_, head + row,
                             tuple(c * far for c in palette[mark]))
    for side in (-1, 1):                                # oil lamps on stands
        lx = cx + side * 10.5
        halo = dome(shape, lx, stand - 13, 8, 10) * inside
        pic.color = pic.color + halo[..., None] * np.array((64, 34, 10))
        pic.paint(box(shape, lx - 0.6, stand - 9, 1.2, 14), GILT.dark)
        pic.paint(box(shape, lx - 2, stand - 10, 4, 1.4), GILT.light)
        for up, color in ((11, (255, 236, 170)), (12, (255, 214, 120)), (13, (240, 150, 70))):
            greenery.dot(pic, int(lx), int(stand - up), color)

    # The two leaves, swung inwards: we see them slanting away
    for side in (-1, 1):
        edge = cx + side * half
        into = np.abs(x - edge)
        leaf = inside & (into < 9.5) & (y < sill - 0.45 * into)
        rows = (y + 0.45 * into - top) / DOOR
        panel = (rows * 4) % 1
        frame = (into < 1.6) | (into > 8.2) | (panel < 0.09) | (panel > 0.93)
        value = 0.36 + 0.16 * frame - 0.03 * into * (side > 0) + 0.12 * (side < 0) * (into > 5) \
            + 0.4 * (fractal(shape, (9, 3), "leaf", side, *seed) - 0.5)
        value += 0.16 * (panel < 0.12) * (panel > 0.05)
        pic.paint(leaf, tones(value, BRONZE, grain, 0.07, steps=11))
        pic.shade(leaf & (into > 8.8), 0.3)
        for step in range(8):
            sy = int(top + (step + 0.62) * DOOR / 8)
            for reach in (3.4, 6.4):
                sx = edge - side * reach
                sy_here = int(sy - 0.45 * reach)
                greenery.dot(pic, int(sx), sy_here, BRONZE.glow)
                greenery.dot(pic, int(sx), sy_here + 1, BRONZE.deep)
        if side > 0:
            for dx, dy, tone in ((0, 0, "glow"), (-1, 1, "light"), (1, 1, "mid"), (0, 2, "dark")):
                greenery.dot(pic, int(edge - 5 + dx), int(sill - 40 + dy), getattr(GILT, tone))

    # The frame: jambs and a lintel with rosettes
    for side in (-1, 1):
        jamb = box(shape, cx + side * (half + 2.5) - 2.5, top - 2, 5, DOOR + 2)
        pic.paint(jamb, tones(0.60 - 0.06 * side + 0.3 * (fractal(shape, 6, "jamb", *seed) - 0.5),
                              STUCCO, grain, 0.04))
    lintel = box(shape, cx - half - 7, top - 9, 2 * half + 14, 8)
    pic.paint(lintel, tones(0.62 + 0.2 * (y < top - 7.6) - 0.2 * (y > top - 2.4), RED, grain, 0.05))
    pic.paint(box(shape, cx - half - 9, top - 12, 2 * half + 18, 3), tones(0.8, STUCCO, grain, 0.04,
                                                                       shape=shape))
    for index in range(7):
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            greenery.dot(pic, int(cx - 21 + 7 * index) + dx, int(top - 5) + dy,
                         OCHRE.light if dx or dy else RED.deep)
    pic.shade(inside & (y < top + 3), 0.5)


def _dedications(pic: Picture, cx: float, sill: float, *seed: object) -> None:
    """What hangs on the wall and stands before it: won shields, a wreath, a painted board."""
    shape = pic.shape
    y, x = grid(shape)
    grain = speckle(shape, "gifts", *seed)
    for sx, sy, r, paint in ((cx - 61, sill - 60, 10.5, RED), (cx + 60, sill - 58, 10, BLUE)):
        away = np.hypot(x - sx, y - sy)
        pic.shade((np.hypot(x - sx - 2, y - sy - 3) < r) & pic.mask, 0.4)
        bowl = dome(shape, sx, sy, r, r, r * 0.55)
        pic.mould(bowl, BRONZE, 0.04 + 0.14 * (away > r - 1.8), grain, above=0)
        pic.paint(away < r - 3, tones(light(bowl) - 0.02, paint, grain, 0.05), 0.85)
        for angle in np.linspace(0, 2 * np.pi, 7)[:-1]:         # a whirling star
            for reach in np.linspace(1, r - 4, 7):
                greenery.dot(pic, int(sx + np.cos(angle + reach * 0.16) * reach),
                             int(sy + np.sin(angle + reach * 0.16) * reach), OCHRE.glow)
    # A wreath of the last winner, dry by now
    ring = [(cx - 113 + 8.5 * np.cos(a), sill - 56 + 9 * np.sin(a))
            for a in np.linspace(-1.3, 4.4, 16)]
    swag(pic, ring, "wreath", *seed, thick=1.8, blooms=2)
    fillet(pic, cx - 113, sill - 46, 13, *seed)
    # A pinax: a painted board of cypress wood that shows a procession
    bx, by = int(cx + 102), int(sill - 68)
    pic.shade(box(shape, bx + 2, by + 3, 24, 18), 0.4)
    joinery.planks(pic, bx, by, 23, 17, "pinax", *seed, width=12, colors=joinery.TIMBER)
    pic.paint(box(shape, bx + 2, by + 2, 19, 13), tones(0.72, STUCCO, grain, 0.05, shape=shape))
    for index, paint in enumerate((RED, OCHRE, BLUE, RED)):
        px = bx + 4 + index * 4
        for dy in range(9):
            wide = 1 if dy < 3 else 2
            for dx in range(wide):
                greenery.dot(pic, px + dx, by + 5 + dy, paint.mid if dy > 2 else joinery.BARK.dark)


def _column_shade(pic: Picture, x: float, foot: float) -> None:
    """Where a column stands on the floor."""
    around = dome(pic.shape, x + 3, foot + 1, 16, 6)
    pic.shade((around > 0) & pic.mask & (grid(pic.shape)[0] > foot - 9), 0.5 * np.minimum(
        around * 1.6, 1))


# ── Steps ────────────────────────────────────────────────────────────────────

def _crepidoma(pic: Picture, cx: float, base: int, *seed: object) -> None:
    """Three high steps for a goddess, with low ones for people laid before the door."""
    shape = pic.shape
    y, x = grid(shape)
    dice = rng("steps", *seed)
    grain = speckle(shape, "tread", *seed, stretch=(1, 2))
    for level in (2, 1, 0):
        half = HALVES[level]
        nose = base - GROUND - level * (RISE + TREAD) - RISE
        left, right = cx - half, cx + half
        if level < 2:                                   # the porch floor is painted already
            dressed(pic, left, right, nose - TREAD, nose + 0.5, 41, "tread", level, *seed,
                    bright=0.16, bevel=0.3, rough=1.1)
            pic.shade(box(shape, left, nose - TREAD, 2 * half, 2), 0.32)
        dressed(pic, left, right, nose, nose + RISE, 41, "tread", level, *seed, bright=-0.24)
        lip = box(shape, left + 1, nose - 1, 2 * half - 2, 1.4) \
            & (noise(shape, (9, 5), "lip", level, *seed) > 0.18)
        pic.color = np.where(lip[..., None], mix(pic.color, LIMESTONE.glow, 0.5), pic.color)
        for _ in range(4):                              # edges knocked off long ago
            px, wide = left + dice.random() * 2 * half, 2 + 3.5 * dice.random()
            hole = dome(shape, px, nose, wide, 2.6, 1) \
                > 0.3 + 0.5 * noise(shape, 2.5, "chip", level, *seed)
            pic.paint(hole, tones(0.40 - 0.07 * (y - nose) - 0.05 * (x - px) / wide, LIMESTONE,
                                  grain, 0.08))
            pic.shade(hole & (y > nose + 1), 0.22)
    for level in (2, 1, 0):
        foot = base - GROUND - level * (RISE + TREAD) + 3
        half = 31 + 1.5 * (2 - level)
        dressed(pic, cx - half, cx + half, foot - 8, foot - 4.5, 30, "stair", level, *seed,
                bright=0.20, bevel=0.3, rough=0.8)
        dressed(pic, cx - half, cx + half, foot - 5, foot, 30, "stair", level, *seed, bright=-0.14,
                rough=1.0)
        lip = box(shape, cx - half + 1, foot - 6, 2 * half - 2, 1.3)
        pic.color = np.where(lip[..., None], mix(pic.color, LIMESTONE.glow, 0.4), pic.color)
        pic.shade(box(shape, cx - half, foot - 8.6, 2 * half, 1.4), 0.24)
        for side in (-1, 1):
            edge = cx + side * half
            pic.shade(box(shape, edge if side > 0 else edge - 2, foot - 6, 2, 5), 0.3)
    steps = (y > base - FLOOR) & pic.mask
    weathered(pic, steps, "steps", *seed, amount=0.9)
    pic.shade(steps & (y > base - GROUND - 3), 0.22, (92, 70, 52))
    # The lowest step has sunk in; its edge follows the ground
    sunk = 3.2 * noise(shape, (99, 13), "sunk", *seed) - 1.0
    pic.alpha[(y > base - GROUND + sunk) & (np.abs(x - cx) > 34)] = 0
    for _ in range(26):                                 # grass and herbs in the joints
        level = int(dice.integers(0, 3))
        px = cx + (dice.random() - 0.5) * 2 * HALVES[level]
        if abs(px - cx) > 38:
            greenery.grass_tuft(pic, px, base - GROUND - level * (RISE + TREAD) + 1,
                                3 + 3.5 * dice.random(), *seed, blades=5,
                                colors=greenery.STRAW if dice.random() < 0.4 else greenery.GRASS)


def _garlands(pic: Picture, cx: float, beam_foot: float, *seed: object) -> None:
    """Myrtle and ribbons on the beam: the feast was yesterday."""
    swag(pic, hanging(cx - 27, cx + 27, beam_foot + 3, 13, 11), "door", *seed, thick=2.8, blooms=5)
    for side, inner, outer, sag in ((-1, 35, 83, 11), (1, 35, 83, 9)):
        ends = sorted((cx + side * inner, cx + side * outer))
        swag(pic, hanging(*ends, beam_foot + 3, sag, 9), side, *seed, thick=2.3, blooms=3)
    for dx in (-87, -31, 31, 87):
        fillet(pic, cx + dx - 2, beam_foot + 3, 17, "a", *seed)
        fillet(pic, cx + dx + 2, beam_foot + 3, 13, "b", *seed, colors=STUCCO if dx < 0 else OCHRE)


def _offerings(pic: Picture, cx: float, base: int, *seed: object) -> None:
    """The gifts of the village on the steps: oil, figs, clay figures, lamps."""
    shape = pic.shape
    low, middle = base - GROUND - RISE - 1.5, base - GROUND - 2 * RISE - TREAD - 1.5
    top = base - FLOOR - 2
    for x, y, tall, colors in ((cx - 68, top, 25, pottery.TERRACOTTA), (cx - 57, top + 1, 19,
                                                                        pottery.BUFF)):
        pic.shade((dome(shape, x + 5, y - 1, 11, 4) > 0) & pic.mask, 0.4)
        pottery.amphora(pic, x, y, tall, *seed, colors=colors)
    _basket(pic, cx + 58, middle, *seed)
    pic.shade((dome(shape, cx + 122, top, 11, 4) > 0) & pic.mask, 0.36)
    pottery.hydria(pic, cx + 116, top + 1, 21, *seed)
    for index, (dx, y) in enumerate(((-118, middle), (-109, middle), (-101, middle), (76, low))):
        _figurine(pic, cx + dx, y, index, *seed)
    for index, dx in enumerate((-48, 47)):              # lamps, burnt out in the night
        pottery.vessel(pic, cx + dx, low + 0.5, ((0, 2.2), (1.4, 3.6), (3, 3.0)),
                       (pottery.TERRACOTTA, pottery.BUFF)[index], *seed, fill=(64, 40, 34))
    swag(pic, [(cx - 90, low - 1), (cx - 84, low + 0.5), (cx - 77, low - 0.5), (cx - 71, low + 1)],
         "laid down", *seed, thick=2.0, blooms=2, shadow=(1, 2))


def _basket(pic: Picture, cx: float, base: float, *seed: object) -> None:
    """Figs and grapes in a flat basket."""
    shape = pic.shape
    y, x = grid(shape)
    pic.shade((dome(shape, cx + 3, base, 12, 3.4) > 0) & pic.mask, 0.42)
    half = 8.5 + 0.28 * (base - y)
    side = (np.abs(x - cx) < half) & (y > base - 8) & (y < base + 0.6 - 0.02 * (x - cx) ** 2)
    weave = 0.24 * (((np.floor(x / 2) + np.floor(y / 2)) % 2) - 0.5)
    pic.paint(side, tones(0.52 + weave - 0.03 * (x - cx), joinery.WICKER))
    dice = rng("figs", *seed)
    for index in range(11):
        fx, fy = cx - 7.5 + 15 * ((index * 0.62) % 1), base - 8 - 3.4 * dice.random()
        fig = dome(shape, fx, fy, 2.4, 2.4, 2.2)
        kind = greenery.GRAPE if index % 3 else greenery.CAPER
        pic.mould(fig, kind, -0.05, above=0.2)
    rim = (np.abs(x - cx) < 11) & (np.abs(y - base + 7.4 - 0.012 * (x - cx) ** 2) < 1.1)
    pic.paint(rim, tones(0.66 + 0.2 * ((x % 4) < 2) - 0.03 * (x - cx), joinery.WICKER))


def _figurine(pic: Picture, cx: float, base: float, index: int, *seed: object) -> None:
    """A pressed clay woman, as long as a hand, bought from the potter for a prayer."""
    shape = pic.shape
    y, x = grid(shape)
    tall = 11 + (index * 7) % 4
    clay = (pottery.BUFF, pottery.TERRACOTTA, pottery.BUFF, pottery.TERRACOTTA)[index % 4]
    paint = (RED, BLUE, OCHRE, RED)[index % 4]
    pic.shade((dome(shape, cx + 2.5, base, 5, 2) > 0) & pic.mask, 0.36)
    up = base - y
    skirt = (np.abs(x - cx) < 2.0 + 0.10 * np.clip(tall * 0.6 - up, 0, 9)) & (up > 0) \
        & (up < tall * 0.66)
    pic.paint(skirt, tones(0.62 - 0.12 * (x - cx), clay))
    pic.paint(skirt & (np.abs(up - 2.4) < 0.7), paint.mid)
    pic.paint(skirt & (np.abs(up - tall * 0.42) < 0.6), paint.mid)
    for side in (-1, 1):
        arm = distance(shape, [(cx, base - tall * 0.62), (cx + side * 2.6, base - tall * 0.5)])
        pic.paint(arm < 0.8, tones(0.60 - 0.12 * side, clay, shape=shape))
    head = dome(shape, cx, base - tall * 0.8, 1.9, 2.2, 2)
    pic.mould(head, clay, above=0)


def temple_footprint(w: int, h: int) -> Rects:
    """House and steps; the steps before the door stay free, up to the sill."""
    base, cx = h * T, w * T // 2
    left, right = cx - HALVES[0], cx + HALVES[0]
    sill, porch, back = base - SILL, base - FLOOR + 2, base - WALL - 80
    wall_left, wall_right = cx - HALVES[2], cx + HALVES[2]
    way = T // 2 + 2                                    # half the gap between two columns
    return [(wall_left, back, 2 * HALVES[2], sill - back),
            (wall_left, sill, cx - way - wall_left, porch - sill),
            (cx + way, sill, wall_right - cx - way, porch - sill),
            (left, porch, cx - 34 - left, base - GROUND - porch),
            (cx + 34, porch, right - cx - 34, base - GROUND - porch)]


# ── The way up ───────────────────────────────────────────────────────────────

PIER = 15                           # px each pier beside the stairs is wide


@cached
def temple_steps(w: int = 4, h: int = 2, variant: int = 0) -> object:
    """Broad stairs of long slabs through a terrace wall of the same height, between piers."""
    pic = Picture(w * T, h * T)
    seed = ("temple steps", w, h, variant)
    shape = pic.shape
    dice = rng(*seed)
    height, width = shape
    y, x = grid(shape)
    brink, foot = 8, height - 4
    count = 3 * h
    pitch = (foot - brink) / count
    left, right = PIER - 1, width - PIER + 1
    grain = speckle(shape, "steps", *seed, stretch=(1, 2))
    rough = fractal(shape, 6, "steps", *seed, octaves=2)
    inside = (x > left) & (x < right)
    middle = np.clip(1 - ((x - width * 0.52) / (width * 0.27)) ** 2, 0, 1)     # where feet fall
    for step in range(count):
        front = brink + pitch * (step + 1)
        bend = 1.4 * (noise(shape, (99, 17), "nose", step, *seed) - 0.5)
        nose = front - pitch * 0.52 + bend + 1.1 * middle
        lines = cuts(left, right, 24 + 14 * dice.random(), "slabs", step, *seed)
        slab = np.clip(np.searchsorted(lines, x[0]) - 1, 0, len(lines) - 2)
        own = dice.random((2, len(lines)))[:, slab]
        joint = np.min([np.abs(x - line - 0.15 * (y - front)) for line in lines[1:-1]], axis=0)
        tread = inside & (y > (front - pitch if step else 0)) & (y <= nose)
        riser = inside & (y > nose) & (y < front + 1)
        lit = light(1.5 * rough - 1.6 * middle) + 0.01 + 0.09 * (own[0] - 0.5) \
            + 0.12 * (y > nose - 1.1) + 0.06 * middle
        shaded = 0.25 + 0.3 * (rough - 0.5) + 0.06 * (own[0] - 0.5) - 0.12 * (y > front - 0.6)
        for where, value in ((tread, lit), (riser, shaded)):
            for kind, batch in ((LIMESTONE, own[1] < 0.72), (FIELDSTONES[1], own[1] >= 0.72)):
                pic.paint(where & batch, tones(value, kind, grain, 0.05))
        pic.shade(tread & (joint < 0.6), 0.34)
        pic.shade(riser & (joint < 0.6), 0.5)
        pic.shade(tread & (y < front - pitch + 1.3) & (step > 0), 0.36)
        pic.shade((tread | riser) & (x < left + 7 + 0.8 * step) & (y > brink), 0.30)    # the pier's
    piers = np.zeros(shape, bool)
    for side in (0, 1):                                 # piers of the same stone as the wall
        start = -1 if side == 0 else width - PIER
        blocks = lay_courses(start, start + PIER + 1, brink - 2, foot + 1, (12.5, 13), "pier",
                             side, *seed, variety=0.35, cap=8.5)
        pier = fit(shape, blocks, "pier", side, *seed, warp=0.35)
        color, body = stonework(pier, "pier", side, *seed, bright=0.02)
        within = (x > start) & (x < start + PIER + 1) & (y > brink - 6) & (y < foot + 1)
        course = pier.of(4)
        cap = within & (course == course.max())
        cap &= y > brink - 5 + 2 * noise(shape, (99, 7), "cap", side, *seed)
        within &= ((course < course.max()) | cap) & (body | (y > brink))
        piers |= within
        beside = (x > start + PIER) & (x < start + PIER + 4) & (y > brink + 2)
        pic.shade(beside & pic.mask, 0.34)
        pic.paint(within, joints(shape, "pier", *seed))
        pic.paint(within & body, mix(color, (230, 214, 178), 0.22 * (cap & (y < brink + 1))))
        pic.shade(within & ~cap & (y < brink + 9) & np.roll(cap, 2, 0), 0.34)
        pic.shade(within & (x > start + PIER - 1.4), 0.26)
    weathered(pic, pic.mask, *seed, amount=0.7)
    sunk = foot + 2.6 * noise(shape, (99, 11), "sunk", *seed) - 0.4
    trodden = 0.5 + 4.5 * noise(shape, (99, 8), "trodden", *seed)
    pic.alpha[(y > sunk) | (~piers & ((y < trodden) | ((y < brink) & ~inside)))] = 0
    pic.shade((y > foot - 3) & pic.mask, 0.2, (92, 70, 52))
    pic.outline(0.42, 0.12)
    for _ in range(9 * h):                              # grass where nobody walks
        side = dice.random() < 0.5
        px = left + 4 + 13 * dice.random() ** 2 if side else right - 4 - 13 * dice.random() ** 2
        step = int(dice.integers(1, count + 1))
        greenery.grass_tuft(pic, px, brink + step * pitch, 3 + 3 * dice.random(), *seed, blades=4,
                            colors=greenery.STRAW if dice.random() < 0.35 else greenery.GRASS)
    for px in (3.0, 9.0, width - 11.0, width - 4.0):
        greenery.grass_tuft(pic, px, brink + 1, 6, *seed, blades=6, droop=0.4)
    return pic.surface()


def temple_steps_footprint(w: int, h: int) -> Rects:
    """Only the piers at both sides are in the way."""
    return [(0, 4, PIER - 2, h * T - 8), (w * T - PIER + 2, 4, PIER - 2, h * T - 8)]
