"""The upper half of the temple: frieze, cornice, painted pediment, acroteria, tiled roof.

Everything here is on the single pixel grid (see ``paint``) and painted straight onto the
:class:`~systems.sprites.paint.Picture` of the temple. A :class:`Gable` holds the lines all
of it hangs on.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from systems.sprites import greenery, roofing
from systems.sprites.doric import (
    BLUE, GREEN, LIMESTONE, OCHRE, RED, STUCCO, bare, cuts, weathered,
)
from systems.sprites.paint import (
    Array, Picture, box, dome, fractal, grid, light, limb, mix, noise, polygon, rng,
    speckle, tones,
)
from systems.sprites.palette import Ramp

GLAZE = Ramp((34, 24, 30), (50, 35, 38), (70, 49, 48), (100, 74, 66), (138, 108, 92))
PLUMAGE = Ramp((92, 62, 46), (134, 96, 62), (178, 138, 90), (212, 180, 128), (238, 218, 174))
HAIR = Ramp((50, 30, 32), (84, 50, 44), (120, 76, 60), (156, 108, 84), (190, 146, 114))
TERRACOTTA = Ramp((96, 58, 50), (144, 96, 72), (190, 140, 104), (218, 178, 138), (240, 214, 180))

COVER, PITCH = 3.0, 13.0            # half a cover tile, and from one to the next up the picture
COURSE = 21.0                       # px of slope one pan tile covers


@dataclass(frozen=True)
class Gable:
    """The front of the roof: its middle, half width, the eaves' and the ridge's y, its depth."""

    cx: float
    half: float
    eave: float
    ridge: float
    depth: float

    def edge(self, x: Array) -> Array:
        """The y of the outer edge of the gable at every x."""
        return self.ridge + (self.eave - self.ridge) * np.abs(x - self.cx) / self.half


# ── Roof ─────────────────────────────────────────────────────────────────────

def roof(pic: Picture, gable: Gable, *seed: object) -> None:
    """Two slopes of tiles that run back from the gable, seen from above."""
    shape = pic.shape
    y, x = grid(shape)
    sag = 1.6 * (noise(shape, (99, 60), "sag", *seed) - 0.5)
    back = gable.edge(x) + sag - y                      # px behind the gable's edge
    away = np.abs(x - gable.cx)                         # px from the ridge
    left = x < gable.cx
    dice = rng("roof", *seed)
    rows, columns = int(gable.depth / PITCH) + 3, int(gable.half / COURSE) + 4
    u = back / PITCH + 0.10 * (noise(shape, (40, 23), "lean", *seed) - 0.5) + 0.35
    v = away / COURSE
    row = np.clip(np.floor(u).astype(int), 0, rows - 1)
    shift = 0.14 * (dice.random((2, rows)) - 0.5)
    down = v + shift[left.astype(int), row] + 1
    course = np.clip(np.floor(down).astype(int), 0, columns - 1)
    into = (down - course) * COURSE
    seam = np.clip(np.round(u).astype(int), 0, rows - 1)
    beside = (u - seam) * PITCH + (0.8 * (dice.random((2, rows, columns)) - 0.5))[
        left.astype(int), seam, course]
    cover_down = v + 1.45 + (0.16 * dice.random((2, rows)))[left.astype(int), seam]
    cover_course = np.floor(cover_down).astype(int)
    cover_into = (cover_down - cover_course) * COURSE
    is_cover = np.abs(beside) < COVER

    lift = 0.12
    pan = 1.0 + lift * into
    cover = 2.2 + lift * cover_into + np.sqrt(np.clip(COVER ** 2 - beside ** 2, 0, None))
    height = np.where(is_cover, cover, pan) + 0.7 * fractal(shape, 5, "worn", *seed, octaves=2)
    ident = np.where(is_cover, cover_course * 131 + seam * 7 + 5, course * 57 + row * 13) \
        + 401 * left
    character = rng("batch", *seed).random((997, 2))
    tone, kind = character[ident % 997, 0], character[ident % 997, 1]
    lip = np.where(is_cover, cover_into, into)
    value = light(height) - 0.10 + 0.15 * (tone - 0.5) + np.where(left, 0.08, -0.10)
    value += 0.20 * (fractal(shape, 30, "weather", *seed) - 0.5)
    value += 0.10 * (lip > COURSE - 1.6) - 0.22 * (lip < 1.2) - 0.08 * (lip < 2.4)
    value -= 0.26 * (~is_cover & (beside < 0) & (beside > -COVER - 1.7))    # beside a cover
    value += np.where(is_cover, 0.05, -0.02)
    grain = speckle(shape, "clay", *seed, stretch=(1, 2))
    color = tones(value, roofing.TILE_RED, grain, 0.055)
    color = np.where((kind < 0.24)[..., None], tones(value, roofing.TILE_BUFF, grain, 0.055), color)
    color = np.where((kind > 0.86)[..., None], tones(value, roofing.TILE_DARK, grain, 0.055), color)
    spots = fractal(shape, 8, "lichen", *seed) + 0.28 * fractal(shape, 44, "damp", *seed)
    color = mix(color, mix(roofing.LICHEN, color, 0.45), np.clip((spots - 0.80) * 14, 0, 0.75))
    end = gable.half - 1.5 + 1.8 * (dice.random((2, rows, 1)))[left.astype(int), row, 0]
    where = (back > -2) & (back < gable.depth) & (away < end)
    pic.paint(where, color)
    pic.shade(where & (back < 5), 0.30)                 # the gutter of the gable stands higher

    _ridge(pic, gable, *seed)
    for index in range(1, rows - 1):                    # painted ends of the cover tiles
        for side in (-1, 1):
            cy = gable.eave - (index - 0.35) * PITCH + dice.random()
            if index * PITCH > gable.depth or dice.random() < 0.10:
                continue
            _verge_end(pic, gable.cx + side * gable.half, cy, side, index)


def _verge_end(pic: Picture, x: float, y: float, side: int, index: int) -> None:
    """An antefix at the long eave, seen from its edge."""
    bump = dome(pic.shape, x, y - 2, 2.6, 4.6, 2.6)
    pic.mould(bump, TERRACOTTA, -0.06 - 0.14 * (side > 0))
    greenery.dot(pic, int(x), int(y - 2), RED.mid if index % 2 else BLUE.dark)


def _ridge(pic: Picture, gable: Gable, *seed: object) -> None:
    """Half-round tiles on the ridge, running away from us."""
    y, x = grid(pic.shape)
    dice = rng("ridge", *seed)
    away = x - gable.cx - 0.6 * np.sin(y * 0.2)
    top, foot = gable.ridge - gable.depth, gable.ridge + 2
    height = np.sqrt(np.clip(25 - away ** 2, 0, None))
    start = top - 1.5
    while start < foot:
        end = start + 10 + 3 * dice.random()
        where = (np.abs(away) < 4.6) & (y > start) & (y < end) & (y < foot)
        value = light(height) - 0.08 + 0.14 * (dice.random() - 0.5) + 0.10 * (y > end - 1.4) \
            - 0.22 * (y < start + 1.3)
        kind = (roofing.TILE_RED, roofing.TILE_BUFF)[int(dice.random() < 0.4)]
        pic.paint(where, tones(value, kind, speckle(pic.shape, "ridge", start), 0.06))
        start = end
    pic.shade((away > 4.6) & (away < 7.5) & (y > top + 2) & (y < foot) & pic.mask, 0.34)


# ── Pediment ─────────────────────────────────────────────────────────────────

def pediment(pic: Picture, gable: Gable, floor: float, *seed: object) -> None:
    """The painted field with Athena's owl among olive branches, framed by its cornice."""
    shape = pic.shape
    y, x = grid(shape)
    edge = gable.edge(x)
    grain = speckle(shape, "tympanum", *seed)
    field = (y > edge + 9) & (y < floor)
    ground = light(1.4 * fractal(shape, 6, "tympanum", *seed)) - 0.17 \
        + 0.24 * (fractal(shape, 26, "faded", *seed) - 0.5)
    pic.paint(field, tones(ground, BLUE, grain, 0.04, steps=12))
    bare(pic, field, 0.76, "tympanum", *seed, cell=7)

    relief = Picture(shape[1], shape[0])
    _branches(relief, gable, floor, *seed)
    _serpents(relief, gable, floor, *seed)
    owl(relief, gable.cx, floor - 1, *seed)
    fallen = np.zeros(shape, bool)
    fallen[2:, 2:] = relief.mask[:-2, :-2]
    pic.shade(field & fallen, 0.42)
    relief.outline(0.45, 0.10)
    relief.alpha *= field
    pic.stamp(relief, 0, 0)
    under = y - edge - 9
    pic.shade(field & (under < 5), 0.50 - 0.05 * np.clip(under, 0, 5))
    pic.shade(field & (y > floor - 1.5), 0.2)
    _raking(pic, gable, floor, *seed)


def _branches(pic: Picture, gable: Gable, floor: float, *seed: object) -> None:
    """Two olive branches that grow from below the owl into the corners."""
    dice = rng("branches", *seed)
    for side in (-1, 1):
        points = [(6, 5, 1.9), (24, 13, 1.7), (44, 15, 1.4), (66, 10, 1.2), (88, 8.5, 0.9)]
        line = [(gable.cx + side * dx, floor - up, r) for dx, up, r in points]
        spots = np.array(line)
        along = np.linspace(0, len(line) - 1, 21)
        px = np.interp(along, range(len(line)), spots[:, 0])
        py = np.interp(along, range(len(line)), spots[:, 1])
        leaves = []
        for index, (lx, ly) in enumerate(zip(px, py)):
            room = floor - gable.edge(np.array(lx)) - 12
            size = min(9.5, 4.5 + room * 0.17) * (0.85 + 0.3 * dice.random())
            for up in (-1, 1):
                if (index + (up > 0)) % 2:
                    continue
                angle = np.radians(28 + 34 * dice.random())
                leaves.append((lx, ly, lx + side * size * np.cos(angle),
                               ly + up * size * np.sin(angle), up))
        for lx, ly, tip_x, tip_y, up in leaves:
            mid = ((lx + tip_x) / 2, (ly + tip_y) / 2)
            blade = limb(pic.shape, [(lx, ly, 0.5), (*mid, 1.75), (tip_x, tip_y, 0.4)])
            silver = up > 0
            pic.mould(blade, GREEN, 0.10 if silver else -0.02, above=0.35)
        wood = limb(pic.shape, line)
        pic.mould(wood, OCHRE, -0.05, above=0.35)
        for lx, ly in ((26, 20), (33, 9), (49, 9), (58, 17), (74, 5)):
            fruit = dome(pic.shape, gable.cx + side * (lx + 1.5 * dice.random()), floor - ly,
                         2.3, 2.7, 2.4)
            pic.mould(fruit, greenery.GRAPE, -0.02, above=0.3)


def _serpents(pic: Picture, gable: Gable, floor: float, *seed: object) -> None:
    """The house snakes of Athena fill the corners, heads raised to the branch."""
    y, x = grid(pic.shape)
    for side in (-1, 1):
        points = []
        for step in range(15):
            along = step / 14
            points.append((gable.cx + side * (124 - 24 * along),
                           floor - 2.4 - 1.6 * (1 - along) * np.sin(along * 13)
                           - 5.5 * max(0, along - 0.62) / 0.38, 0.9 + 1.1 * min(1, along * 2)))
        body = limb(pic.shape, points)
        scales = 0.10 * (np.floor(x / 2 + y / 2) % 2 == 0)
        pic.mould(body, OCHRE, -scales, above=0.35)
        head_x, head_y, _ = points[-1]
        head = dome(pic.shape, head_x - side * 1.8, head_y - 0.5, 3.0, 2.0, 2)
        pic.mould(head, OCHRE, 0.05, above=0.2)
        greenery.dot(pic, int(head_x - side * 2), int(head_y - 1), GLAZE.deep)
        greenery.dot(pic, int(head_x - side * 5), int(head_y), RED.mid)


# The face of the owl: big eyes in pale rings, a short beak. a-e are plumage, dark to light
_OWL_FACE = (
    "...ccddddddddcc...",
    "..cdddeeddeedddc..",
    ".cdeeeeeddeeeeedc.",
    "cdeeyyyeeeeyyyeedc",
    "ceeyyyyyeeyyyyyeec",
    "ceyykkkyeeykkkyyec",
    "ceyykwkyeeykwkyyec",
    "ceyykkkyooykkkyyeb",
    "ceeyyyyeooeyyyyedb",
    ".ceeyyeeooeeyyedb.",
    ".bdeeeedoodeeeedb.",
    "..bdddddccdddddb..",
    "...bbcccbbcccbb...",
)


# The same face for the small gift on a column
_OWLET_FACE = (
    "..bcddddcb..",
    ".cdeeddeedc.",
    "ceyyeeeeyyec",
    "cykkyeeykkyb",
    "cykwyooykwyb",
    "ceyyeooeyyeb",
    ".cdeeooeedb.",
    "..bcddddcb..",
)


def owl(pic: Picture, cx: float, base: float, *seed: object, small: bool = False) -> None:
    """The little owl of Athena, facing us, in painted relief of ochre and brown."""
    shape = pic.shape
    y, x = grid(shape)
    k = 0.72 if small else 1.0
    face = _OWLET_FACE if small else _OWL_FACE
    grain = speckle(shape, "owl", *seed)
    tail = limb(shape, [(cx, base - 8 * k, 4.5 * k), (cx, base - 1, 3.2 * k)])
    pic.mould(tail, PLUMAGE, -0.24, grain)
    body = dome(shape, cx, base - 14 * k, 10.5 * k, 12.5 * k, 7.5 * k)
    pic.mould(body, PLUMAGE, 0.02, grain, above=0.6)
    flecks = (body > 0.6) & ((np.floor(x) - int(cx) + 2 * (np.floor(y / 3) % 2)) % 4 < 1.6) \
        & (np.floor(y) % 3 == 0) & (np.abs(x - cx) < 6.5 * k)
    pic.shade(flecks, 0.55, (84, 50, 44))
    for side in (-1, 1):
        wing = limb(shape, [(cx + side * 8.2 * k, base - 20 * k, 3.4 * k),
                            (cx + side * 9.2 * k, base - 12 * k, 3.8 * k),
                            (cx + side * 6.0 * k, base - 3.5 * k, 1.6 * k)])
        feathers = 0.16 * ((np.floor(y - 0.6 * np.abs(x - cx)) % 4) < 1)
        pic.mould(wing, PLUMAGE, -0.20 - feathers, grain)
        leg = box(shape, cx + side * 3.4 * k - 1.5, base - 3.5 * k, 3, 3.5 * k)
        pic.paint(leg, tones(0.62 - 0.1 * side, OCHRE, shape=shape))
        for toe in (-2, 0, 2):
            greenery.dot(pic, int(cx + side * 3.4 * k + toe), int(base), OCHRE.dark)
    palette = {"b": PLUMAGE.dark, "c": PLUMAGE.mid, "d": PLUMAGE.light, "e": PLUMAGE.glow,
               "y": (214, 162, 78), "k": GLAZE.deep, "w": (246, 238, 214), "o": (120, 76, 52)}
    wide = len(face[0])
    left, top = int(cx) - wide // 2, int(base - 20 * k) - len(face)
    for row, marks in enumerate(face):
        for column, mark in enumerate(marks):
            if mark != ".":
                shade = 1 - 0.012 * max(0, column - wide / 2)
                greenery.dot(pic, left + column, top + row, tuple(c * shade for c in palette[mark]))


def _raking(pic: Picture, gable: Gable, floor: float, *seed: object) -> None:
    """The sloping cornice: a painted gutter over a plain slab that shades the field."""
    shape = pic.shape
    y, x = grid(shape)
    down = y - gable.edge(x)
    side = np.where(x < gable.cx, 0.05, -0.05)
    inside = np.abs(x - gable.cx) < gable.half
    grain = speckle(shape, "raking", *seed, stretch=(1, 2))
    rough = fractal(shape, 5, "raking", *seed)
    slab = inside & (down > 3) & (down < 9.5) & (y < floor + 1)
    value = light(1.3 * rough) + side - 0.05 + 0.10 * (down < 5.8) - 0.20 * (down > 8)
    along = np.abs(x - gable.cx) * 1.05
    for joint in cuts(0, gable.half, 34, "raking", *seed)[1:-1]:
        value = value - 0.22 * (np.abs(along - joint - 0.3 * down) < 0.6)
    pic.paint(slab, tones(value, STUCCO, grain, 0.04, steps=12))
    bare(pic, slab, 0.74, "raking", *seed, cell=6)
    gutter = inside & (down > -2.5) & (down <= 4)
    value = light(1.2 * rough) + side + 0.02 + 0.14 * (down < -1.3) - 0.14 * (down > 2.8)
    pic.paint(gutter, tones(value, STUCCO, grain, 0.04, steps=12))
    # Tongues in madder and blue, one by one with a brush, some washed away
    place = np.floor(along / 5).astype(int)
    tongue = gutter & (np.abs(along % 5 - 2.4) < 1.6) & (down > -0.8) & (down < 2.7) \
        & ~((np.abs(along % 5 - 2.4) > 0.9) & (down > 1.7))
    left_over = noise(shape, 6, "tongues", *seed) > 0.24
    for turn, paint in ((0, RED), (1, BLUE)):
        pic.paint(tongue & (place % 2 == turn) & left_over,
                  tones(value - 0.10, paint, grain, 0.05), 0.85)
    pic.shade(inside & (np.abs(down - 3.6) < 0.6), 0.34)
    weathered(pic, slab | gutter, "raking", *seed, amount=0.45)


# ── Acroteria ────────────────────────────────────────────────────────────────

def palmette(pic: Picture, cx: float, base: float, tall: float, *seed: object) -> None:
    """A fan of painted clay leaves over two scrolls, for the top of the gable."""
    shape = pic.shape
    grain = speckle(shape, "palmette", *seed)
    whole = Picture(shape[1], shape[0])
    heart = (cx, base - tall * 0.34)
    plinth = polygon(shape, [(cx - tall * 0.34, base + 3), (cx - tall * 0.22, base - 3),
                             (cx + tall * 0.22, base - 3), (cx + tall * 0.34, base + 3)])
    whole.paint(plinth, tones(0.56 + 0.02 * (cx - grid(shape)[1]), TERRACOTTA, grain, 0.05))
    kinds = (BLUE, STUCCO, RED, OCHRE)
    for turn in (-82, 82, -55, 55, -28, 28, 0):
        angle = np.radians(turn)
        reach = tall * (0.66 - 0.17 * abs(turn) / 82)
        tip = (heart[0] + np.sin(angle) * reach, heart[1] - np.cos(angle) * reach)
        near = (heart[0] + np.sin(angle) * reach * 0.68, heart[1] - np.cos(angle) * reach * 0.68)
        bright = 0.04 - 0.05 * np.sin(angle)
        whole.mould(limb(shape, [(*heart, 1.0), (*near, tall * 0.098), (*tip, tall * 0.066)]),
                    TERRACOTTA, bright - 0.06, grain)
        whole.mould(limb(shape, [(*heart, 0.4), (*near, tall * 0.066), (*tip, tall * 0.034)]),
                    kinds[(82 - abs(turn)) // 27], bright + 0.04, grain)
    for side in (-1, 1):
        eye = (cx + side * tall * 0.24, base - tall * 0.17)
        y, x = grid(shape)
        away = np.hypot(x - eye[0], y - eye[1])
        scroll = dome(shape, *eye, tall * 0.17, tall * 0.17, tall * 0.13)
        whole.mould(scroll, TERRACOTTA, 0.02, grain)
        whole.shade(np.abs(away - tall * 0.09) < 0.7, 0.42)
        greenery.dot(whole, int(eye[0]), int(eye[1]), RED.mid)
    knob = dome(shape, *heart, 2.6, 2.6, 2.4)
    whole.mould(knob, OCHRE)
    whole.outline(0.62, 0.34)
    fallen = np.zeros(shape, bool)
    fallen[:, 3:] = whole.mask[:, :-3]
    pic.shade(fallen & pic.mask, 0.30)
    pic.stamp(whole, 0, 0)


def sphinx(pic: Picture, cx: float, base: float, flip: bool = False, colors: Ramp = STUCCO,
           hair: Ramp = HAIR) -> None:
    """A painted sphinx sitting upright, about 27 px tall, looking right (``flip``: left)."""
    box_w, box_h = 30, 33
    whole = Picture(box_w, box_h)
    shape = whole.shape
    grain = speckle(shape, "sphinx")

    def place(*points: tuple[float, float, float]) -> list[tuple[float, float, float]]:
        return [(2 + x, box_h - 29 + y, r) for x, y, r in points]

    def part(*points: tuple[float, float, float], paint: Ramp = colors, bright: float = 0.0,
             opacity: float = 1.0) -> None:
        whole.mould(limb(shape, place(*points)), paint, bright, grain, opacity=opacity)

    part((4, 24, 1.2), (0.8, 21, 1.1), (1.0, 16.5, 1.0), (3.4, 14.4, 0.9), bright=-0.08)
    part((14.2, 15, 1.8), (14.0, 21, 1.5), (14.4, 26, 1.4), (17, 26.3, 1.1), bright=-0.26)
    part((9, 19, 4.6), (12.5, 15, 4.2), (15, 11.5, 3.2))
    part((7.2, 21.6, 4.9), (8.4, 20.6, 4.4))
    part((6.4, 26, 1.5), (12.4, 26.3, 1.2), bright=-0.04)
    part((16.4, 13, 2.3), (17.2, 20, 1.7), (17.0, 25.8, 1.5), (20, 26.3, 1.2), bright=0.04)
    # The wing: four rows of feathers that curl forward at the top
    for step, paint in ((3, BLUE), (2, STUCCO), (1, RED), (0, OCHRE)):
        out = step * 1.9
        part((14.2 - out * 0.35, 13.8 + out * 0.5, 1.5), (9.4 - out, 10.2 + out * 0.4, 1.7),
             (6.6 - out, 5.0 + out * 0.5, 1.5), (7.8 - out, 0.6 + out * 0.9, 1.0), paint=paint,
             bright=0.05 - 0.05 * step)
    # Long hair in locks, a round face, a low crown
    part((14.2, 3.6, 2.6), (13.0, 8.0, 2.4), (13.2, 12.0, 1.6), paint=hair, bright=0.02)
    part((16.0, 11, 2.2), (16.8, 7.4, 2.0))
    part((17.6, 4.6, 3.5), (18.0, 5.8, 3.1), bright=0.10)
    part((14.0, 2.2, 1.9), (17.8, 0.9, 1.5), paint=hair, bright=0.05)
    part((14.6, -0.4, 1.1), (18.0, -0.9, 1.1), paint=RED)
    for x, y, color in ((18.6, 4.4, GLAZE.deep), (19.2, 6.8, RED.dark), (18.4, 6.8, RED.mid),
                        (20.4, 5.4, colors.mid), (14.2, 9.4, hair.deep), (13.4, 7.0, hair.deep)):
        (px, py, _), = place((x, y, 0))
        greenery.dot(whole, int(px), int(py), color)
    whole.outline(0.6, 0.3)
    left, top = round(cx - box_w / 2), round(base - box_h + 1)
    solid = whole.mask[:, ::-1] if flip else whole.mask
    dark = np.zeros(pic.shape, bool)
    y0, x0 = max(0, top + 2), max(0, left + 3)
    rows, columns = min(box_h, pic.shape[0] - y0), min(box_w, pic.shape[1] - x0)
    dark[y0:y0 + rows, x0:x0 + columns] = solid[:rows, :columns]
    pic.shade(dark & pic.mask, 0.30)
    pic.stamp(whole, left, top, flip)


# ── Frieze and cornice ───────────────────────────────────────────────────────

# What the potter painted on the clay plates between the triglyphs. k glaze, r madder,
# b blue, o ochre, w white; the ground stays bare.
METOPES = {
    "owl": (".kkkkk.", "kwwkwwk", "kwkkwkk", "kwwowwk", ".kkokk.", "okokoko", "kokokok", "okokoko",
            "kokokok", ".kkkkk.", "..o.o.."),
    "gorgon": ("..kkkkkkk..", ".koookoook.", "kowwokowwok", "kowkokowkok", "koooooooook",
               "kororrrorok", ".kowwwwwok.", ".kooorooko.", "..kkkkkkk..", ".k.k...k.k."),
    "helmet": ("..rrrrr..", ".rrrrrrr.", "rr.kkk.rr", "r.kkkkk.r", "..kkkkkk.", ".kkkkkkk.",
               ".kkkwwok.", ".kkkkoo..", ".kkkk.k..", ".kkk..k..", "..kk....."),
    "sprig": (".....k...", "...bbkbb.", "..bbbk.bb", ".kk.k....", "bbb.k.bb.", "bb.rkbbb.",
              "...kkr...", ".bbk..bb.", "bbbk.bbb.", "...k.....", "..k......"),
    "amphora": ("...kkk...", "..kkkkk..", ".k.kkk.k.", "k..kkk..k", "k.kkkkk.k", ".kkkkkkk.",
                "kkoowookk", "kkowoookk", ".kkkkkkk.", "..rrrrr..", "...kkk...", "..kkkkk.."),
    "horse": (".......kk.", "......kkkk", ".....rkkok", "....rkkk.k", ".kkkkkkk..", "kkkkkkkk..",
              "k.kkkkkkk.", "k.kk...k.k", "..k.k..k..", "..k.k.k...", ".kk.kk.kk."),
    "ship": ("....k.....", "..wwkww...", ".wrwkwrw..", ".wrwkwrw..", ".wwwkwww..", "k...k....k",
             "kk..k...kk", ".kkkkkkkk.", ".okowokok.", "..kkkkkk..", "b.b.bb.b.b"),
    "rosette": ("...rrr...", ".oorrroo.", ".ooorooo.", "rroowoorr", "rrrwkwrrr", "rroowoorr",
                ".ooorooo.", ".oorrroo.", "...rrr..."),
}
_ORDER = ("ship", "sprig", "helmet", "amphora", "owl", "gorgon", "horse", "rosette", "sprig",
          "amphora")


def frieze(pic: Picture, left: float, right: float, top: float, foot: float,
           middles: list[float], *seed: object) -> None:
    """Blue triglyphs at ``middles`` and painted clay plates between them."""
    shape = pic.shape
    y, x = grid(shape)
    where = box(shape, left, top, right - left, foot - top)
    grain = speckle(shape, "frieze", *seed)
    rough = fractal(shape, 5, "frieze", *seed)
    pic.paint(where, tones(light(1.4 * rough) - 0.10, TERRACOTTA, grain, 0.04, steps=12))
    half = 6.5
    ink = {"k": GLAZE.mid, "r": RED.mid, "b": BLUE.dark, "o": OCHRE.mid, "w": STUCCO.glow}
    faded = fractal(shape, 6, "faint", *seed)
    for index, (a, b) in enumerate(zip(middles, middles[1:])):
        rows = METOPES[_ORDER[index % len(_ORDER)]]
        wide = len(rows[0])
        px = round((a + b) / 2 - wide / 2)
        py = round((top + foot + 1.5) / 2 - len(rows) / 2)
        for row, marks in enumerate(rows):
            for column, mark in enumerate(marks):
                at = (py + row, px + column)
                if mark != "." and faded[at] > 0.24:
                    pic.color[at] = mix(pic.color[at], ink[mark], 0.60 + 0.35 * faded[at])
        inside = where & (x > a + half) & (x < b - half)
        pic.shade(inside & (x < a + half + 2.0), 0.34)          # the triglyph stands proud
        pic.shade(inside & (x > b - half - 1.0), 0.12)
    for middle in middles:
        dx = x - middle
        plate = where & (np.abs(dx) < half)
        bar = np.abs((dx + half) % (half * 2 / 3) - half / 3)    # 0 in a bar's middle
        groove = (bar > 1.35) & (y > top + 2.6)
        value = 0.56 + 0.30 * (rough - 0.5) - 0.018 * dx - 0.38 * groove \
            + 0.16 * (y < top + 2.4) + 0.10 * ((dx + half) % (half * 2 / 3) < 1.6) * ~groove
        pic.paint(plate, tones(value, BLUE, grain, 0.05, steps=12))
    bare(pic, where, 0.775, "frieze", *seed, cell=6)


# ΑΘΗΝΑΙ, "to Athena"
_LETTERS = {"Α": ("..#..", ".#.#.", ".###.", "#...#", "#...#"),
            "Θ": (".###.", "#...#", "#.#.#", "#...#", ".###."),
            "Η": ("#...#", "#...#", "#####", "#...#", "#...#"),
            "Ν": ("#...#", "##..#", "#.#.#", "#..##", "#...#"), "Ι": ("#",) * 5}


def _inscription(pic: Picture, cx: float, top: float, text: str = "ΑΘΗΝΑΙ") -> None:
    """Whose house it is, cut into the beam over the door and filled with red."""
    gap = 6
    x = cx - (sum(len(_LETTERS[letter][0]) for letter in text) + gap * (len(text) - 1)) / 2
    for letter in text:
        rows = _LETTERS[letter]
        for row, marks in enumerate(rows):
            for column, mark in enumerate(marks):
                if mark == "#":
                    at = int(top) + row, int(x) + column
                    pic.color[at] = mix(pic.color[at], RED.dark, 0.80)
                    under = at[0] + 1, at[1]
                    pic.color[under] = mix(pic.color[under], STUCCO.glow, 0.35)
        x += len(rows[0]) + gap


def entablature(pic: Picture, left: float, right: float, foot: float, middles: list[float],
                *seed: object) -> float:
    """The beam on the columns, frieze and cornice, from ``foot`` up; returns the cornice's top."""
    shape = pic.shape
    y, x = grid(shape)
    grain = speckle(shape, "beam", *seed, stretch=(1, 2))
    beam_top, band_top, frieze_top = foot - 14, foot - 17, foot - 37
    beam = box(shape, left, beam_top, right - left, foot - beam_top)
    value = light(1.6 * fractal(shape, 6, "beam", *seed)) - 0.04 \
        + 0.16 * (fractal(shape, (12, 40), "tone", *seed) - 0.5) - 0.14 * (y > foot - 1.4)
    pic.paint(beam, tones(value, STUCCO, grain, 0.04, steps=13))
    pic.shade(beam & (x > right - 2.5), 0.2)
    for joint in middles[2:-2:2]:                       # the blocks meet over the columns
        pic.shade(beam & (np.abs(x - joint - 0.4 * np.sin(y)) < 0.6)
                  & (noise(shape, 4, "beam joint", *seed) > 0.25), 0.36)
    _inscription(pic, (left + right) / 2, beam_top + 5)
    bare(pic, beam, 0.735, "beam", *seed, cell=9)
    frieze(pic, left, right, frieze_top, band_top, middles, *seed)
    band = box(shape, left - 1, band_top, right - left + 2, 3)
    tone = 0.60 + 0.30 * (fractal(shape, 6, "band", *seed) - 0.5) - 0.20 * (y > beam_top - 1)
    pic.paint(band, tones(tone, RED, grain, 0.05))
    pic.shade(beam & (y < beam_top + 1.6), 0.30)
    for middle in middles:                              # little red bars with six drops
        pic.paint(box(shape, middle - 6.5, beam_top, 13, 1.6), tones(tone - 0.05, RED, grain, 0.05))
        for drop in range(6):
            greenery.dot(pic, int(middle - 6 + drop * 2.3), int(beam_top + 2), STUCCO.glow)
            greenery.dot(pic, int(middle - 6 + drop * 2.3), int(beam_top + 3), STUCCO.dark)

    # The cornice: slanting blue plates in its shade, a plain edge, its top side seen from above
    out, soffit = 8, frieze_top - 3
    pic.shade(box(shape, left, frieze_top, right - left, 7), 0.34)
    pic.shade(box(shape, left, frieze_top + 7, right - left, 2), 0.16)
    below = (x > left - out + (y - soffit)) & (x < right + out - (y - soffit)) \
        & (y > soffit) & (y < frieze_top)
    pic.paint(below, tones(0.20, STUCCO, grain, 0.04, shape=shape))
    for middle in middles:
        pic.paint(below & (np.abs(x - middle) < 6.5) & (y < frieze_top - 0.8), BLUE.dark)
    edge_top, crest = soffit - 6, soffit - 9
    face = box(shape, left - out, edge_top, right - left + 2 * out, 6)
    value = light(1.4 * fractal(shape, 5, "corona", *seed)) - 0.03 + 0.08 * (y < edge_top + 1.4) \
        - 0.16 * (y > soffit - 1.4)
    for joint in cuts(left, right, 47, "corona", *seed)[1:-1]:
        value = value - 0.24 * (np.abs(x - joint) < 0.6)
    pic.paint(face, tones(value, STUCCO, grain, 0.04, steps=13))
    bare(pic, face, 0.72, "corona", *seed, cell=6)
    line = face & (np.abs(y - soffit + 2.6) < 0.7) & (noise(shape, 7, "line", *seed) > 0.3)
    pic.paint(line, tones(0.55, RED, grain, 0.06, shape=shape), 0.8)
    top = box(shape, left - out, crest, right - left + 2 * out, 3)
    pic.paint(top, tones(0.80 + 0.3 * (fractal(shape, 5, "crest", *seed) - 0.5), LIMESTONE, grain,
                         0.05))
    weathered(pic, beam | face | top, "beam", *seed, amount=0.7)
    return crest

