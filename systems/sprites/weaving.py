"""Wool in all its states: woven cloth with its patterns, the loom, the basket, the mat.

Everything here is on the single pixel grid (see ``paint``). Cloth is painted by
:func:`cloth` wherever a mask says, so blankets, cloaks and rugs share their weave.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

import settings as s
from systems.sprites import greenery, joinery
from systems.sprites.paint import (
    Array, Picture, box, distance, dome, fractal, grid, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached
from systems.sprites.pottery import BUFF, TERRACOTTA

T = s.TILE

Rects = list[tuple[int, int, int, int]]
Stripe = tuple[float, float, str, Ramp]         # from, to (px along the cloth), pattern, dye

# Wool as it comes off the sheep, and in the dyes a village has
FLEECE = Ramp((106, 88, 78), (152, 132, 110), (196, 178, 148), (222, 208, 180), (240, 230, 208))
WALNUT = Ramp((50, 36, 38), (78, 56, 50), (108, 80, 64), (142, 110, 86), (176, 144, 114))
MADDER = Ramp((74, 32, 40), (112, 48, 48), (152, 70, 58), (182, 102, 80), (210, 142, 114))
WOAD = Ramp((36, 42, 62), (52, 66, 90), (76, 96, 120), (108, 130, 148), (148, 166, 174))
SAFFRON = Ramp((108, 70, 42), (150, 104, 52), (192, 142, 72), (216, 176, 104), (238, 208, 150))
OLIVE = Ramp((52, 52, 42), (78, 78, 54), (108, 108, 70), (140, 138, 94), (174, 170, 126))

WALL_SHADE = (52, 38, 50)       # the shadow a thing throws on the wall behind it


def _pattern(kind: str, across: Array, along: Array, tall: float) -> Array:
    """Which threads of a stripe show its dye; ``along`` runs from 0 to ``tall``."""
    if kind == "line":
        return np.ones(across.shape, bool)
    if kind == "dash":
        return across % 5 < 3
    if kind == "zigzag":
        turn = np.abs(across % 8 - 4) / 4
        return np.abs(along - 0.8 - turn * (tall - 1.8)) < 1.1
    if kind == "tooth":
        return along < np.abs(across % 6 - 3) / 3 * tall
    if kind == "diamond":
        return np.abs(across % 10 - 5) / 5 + np.abs(along - tall / 2) / (tall / 2) < 0.95
    if kind == "key":
        rows = ("######.", "#....#.", "#.##.#.", "#..#.#.", "##.#.##")
        key = np.array([[cell == "#" for cell in row] for row in rows])
        return key[np.clip(along / tall * 5, 0, 4).astype(int), across.astype(int) % 7]
    raise ValueError(f"no such pattern: {kind}")


def cloth(pic: Picture, where: Array, across: Array, along: Array, value: Array, base: Ramp,
          stripes: Sequence[Stripe] = (), *seed: object, worn: float = 0.0) -> None:
    """Woven wool on the masked pixels, ``value`` bright (0 to 1), with its stripes.

    ``across`` and ``along`` say where on the cloth every pixel lies, in px, so stripes follow
    its folds. ``worn`` (0 to 1) lets the dye fade in patches.
    """
    shape = pic.shape
    across, along = across + 700, along
    rib = 0.045 * (np.floor(across) % 2) - 0.03 * (np.floor(along) % 2)
    value = value + rib + 0.10 * (fractal(shape, (3, 13), "yarn", *seed) - 0.5)
    grain = speckle(shape, "wool", *seed, stretch=(1, 2))
    color = tones(value, base, grain, 0.05, steps=12)
    rub = fractal(shape, 7, "rub", *seed)
    for start, end, kind, dye in stripes:
        here = (along >= start) & (along < end)
        here &= _pattern(kind, np.floor(across), np.floor(along - start), end - start)
        fade = 0.94 - 0.8 * worn * np.clip((rub - 0.45) * 4, 0, 1)
        color = np.where(here[..., None], mix(color, tones(value, dye, grain, 0.05, steps=12),
                                              fade), color)
    pic.paint(where, color)


# ── The loom ─────────────────────────────────────────────────────────────────

# Left half of an owl, seen from the front: '#' brown wool, 's' saffron, 'k' the pupils,
# 'w' white, 'o' the speckles of its breast, 'b' the beak. It looks a little cross.
_OWL = (
    "..#.........",
    "..##........",
    "..####......",
    "..######....",
    "..#########.",
    "..#sss######",
    "..#ssssss###",
    "..#skkssss##",
    "..#skkkkss#b",
    "..#sskkkss#b",
    "..##sssss##b",
    "...##sss###b",
    "...#########",
    "..##########",
    ".##w#o##o##o",
    ".#www##o##o#",
    "##wwww######",
    "##ww#w#o##o#",
    "##w#www#o##o",
    "##wwww######",
    "##ww#ww#o#o#",
    ".##wwww##o##",
    ".##w#ww#####",
    "..##www##o#o",
    "...##ww#####",
    "....########",
)


def _owl(pic: Picture, cx: int, top: int, end: Array, value: Array) -> None:
    """Weave the owl into the cloth, as far as the cloth goes (``end`` = its edge per column)."""
    dyes = {"#": WALNUT, "s": SAFFRON, "k": Ramp(*(WALNUT.deep,) * 5), "w": FLEECE, "o": FLEECE,
            "b": SAFFRON}
    for row, half in enumerate(_OWL):
        for column, mark in enumerate(half + half[::-1]):
            px, py = cx - len(half) + column, top + row
            if mark != "." and py < end[px] - 0.5:
                bright = value[py, px] + 0.05 * ((px + py) % 2) + (0.14 if mark in "w" else 0)
                greenery.dot(pic, px, py, greenery.ramp_color(dyes[mark], bright))


def _sprig(pic: Picture, x: int, y: int, end: Array) -> None:
    """The olive twig beside Athena's owl."""
    for step in range(12):
        greenery.dot(pic, x + step // 4, y + step, OLIVE.dark)
        if step % 3 == 0:
            for side in (-1, 1):
                for reach in (1, 2):
                    greenery.dot(pic, x + step // 4 + side * reach, y + step - reach,
                                 OLIVE.mid if side < 0 else OLIVE.dark)


@cached
def loom(w: int = 3, h: int = 4, variant: int = 0) -> object:
    """An upright loom leaning on the wall: cloth grows down from its beam, weights pull the warp.

    The owl on it is finished down to its belly; its feet are still to come.
    """
    pic = Picture(w * T, h * T)
    seed = ("loom", variant)
    shape = pic.shape
    dice = rng(*seed)
    y, x = grid(shape)
    foot, top = shape[0] - 5, shape[0] - 91
    left, right = 8.0, shape[1] - 8.0
    x0, x1 = 17, shape[1] - 17
    woven = foot - 41 + 2.2 * (noise((1, shape[1]), (1, 9), "edge", *seed)[0] - 0.5)

    # Its shadow on the wall and the light that gets lost between the threads
    pic.color[:], shade = WALL_SHADE, np.zeros(shape)
    shade[box(shape, x0 + 5, top + 6, x1 - x0, foot - 20 - top)] = 0.30
    shade[box(shape, right, top + 4, 7, foot - 24 - top)] = 0.24
    shade[box(shape, x0, woven.mean(), x1 - x0, foot - 8 - woven.mean())] = 0.36
    pic.alpha = shade

    # Threads in two layers, each bundle tied to a clay weight
    ends = []
    count = 8
    for layer, (base, tone) in enumerate(((foot - 13, 0.06), (foot - 4, 0.80))):
        for bundle in range(count - (layer == 0)):
            wx = x0 + (bundle + (0.5 if layer else 1.0)) * (x1 - x0) / count
            wx = round(wx + 0.8 * (dice.random() - 0.5)) + 0.5
            wy = base + 1.8 * (dice.random() - 0.5)
            for strand in (-3, -1, 1, 3):
                start = (wx + strand, float(woven.mean()) - 3)
                line = distance(shape, [start, (wx + strand, wy - 17), (wx, wy - 6)], 3)
                fade = tone + 0.14 * (dice.random() - 0.5) - 0.14 * (y > foot - 24)
                pic.paint(line < 0.54, tones(fade, FLEECE, shape=shape))
            ends.append((wx, wy, layer))
    for wx, wy, layer in ends:
        _weight(pic, wx, wy, 0.52 if layer else 0.22, "weight", wx, wy)

    # The cloth: a heading band, a key, then the owl in a field of undyed wool
    across, along = x - x0, y - top - 4
    folds = 1.6 * fractal(shape, (40, 9), "hang", *seed)
    value = light(folds) - 0.02 - 0.10 * np.clip(1 - along / 8, 0, 1)
    sheet = (across > 0) & (x < x1) & (along > 0) & (y < woven[None, :])
    cloth(pic, sheet, across, along, value, FLEECE,
          ((0, 3, "line", MADDER), (4, 5, "line", WALNUT), (6, 11, "key", MADDER),
           (12, 13, "line", WALNUT), (14, 17, "tooth", SAFFRON)), *seed)
    for edge in (x0 + 1, x1 - 4):
        side = sheet & (np.abs(x - edge - 1.5) < 1.5) & (along > 17)
        cloth(pic, side, across, along, value - 0.04, MADDER, (), *seed)
    middle = (x0 + x1) // 2
    _owl(pic, middle, top + 22, woven, value)
    _sprig(pic, middle - 21, top + 26, woven)
    pic.paint(sheet & (y > woven[None, :] - 1.4), FLEECE.glow)
    pic.shade((x > x0) & (x < x1) & (y >= woven[None, :]) & (y < woven[None, :] + 2), 0.4)

    # Two posts on the floor, leaning back; the cloth beam in their forks, the rods in between
    for px, lean in ((left, 1.2), (right, -1.0)):
        joinery.pole(pic, [(px, foot, 3.0), (px + lean * 0.5, foot - 45, 2.6),
                           (px + lean, top - 5, 2.3)], "post", px, *seed,
                      colors=joinery.SMOKED)
    for py, radius, out in ((foot - 32, 1.9, 5), (foot - 22, 1.5, 1)):
        pic.shade(box(shape, x0, py + radius, x1 - x0, 2.4) & (pic.alpha > 0.5), 0.42)
        joinery.pole(pic, [(left - out, py + 0.6, radius), (right + out, py - 0.4, radius)],
                     "rod", py, *seed)
    for tie in range(int(x0) + 3, int(x1) - 1, 4):          # the heddles that lift the threads
        for dy, tone in ((-2, 0.75), (-1, 0.9), (0, 0.7), (1, 0.5)):
            greenery.dot(pic, tie, int(foot - 32 + dy), greenery.ramp_color(FLEECE, tone))
    pic.shade(box(shape, x0, top + 3, x1 - x0, 3), 0.4)
    joinery.pole(pic, [(left - 6, top + 0.6, 3.1), (right + 6, top - 0.4, 3.1)], "beam", *seed,
                 colors=joinery.SMOKED)
    for tie in range(int(x0) + 2, int(x1), 5):              # the cloth is sewn to the beam
        for dy, tone in ((-2, 0.9), (-1, 0.95), (0, 0.8), (1, 0.6), (2, 0.4)):
            greenery.dot(pic, tie + (dy < 0), int(top + dy), greenery.ramp_color(FLEECE, tone))
    for px in (left, right):                                # rope around the crossings
        for turn in range(3):
            line = [(px - 3.4, top + 1 - turn * 1.8), (px + 3.4, top - 1 - turn * 1.8 + 2)]
            pic.paint(distance(shape, line, 3) < 0.7, tones(0.72 - 0.16 * turn, joinery.REED,
                                                            shape=shape))
    pic.outline(0.45, 0.12)
    return pic.surface()


def _weight(pic: Picture, cx: float, base: float, bright: float, *seed: object) -> None:
    """A loom weight of baked clay, like a little pyramid with a hole."""
    dice = rng(*seed)
    y, x = grid(pic.shape)
    up = base - y
    half = 3.2 - 0.26 * up
    body = (np.abs(x - cx) < half) & (up > 0) & (up < 7.2)
    colors = BUFF if dice.random() < 0.3 else TERRACOTTA
    value = bright + 0.10 * (dice.random() - 0.5) - 0.12 * (x - cx) + 0.03 * up
    pic.paint(body, tones(value, colors))
    pic.shade(body & (np.abs(up - 5) < 0.6) & (np.abs(x - cx) < 0.6), 0.6)
    pic.shade(body & (x > cx + half - 1.1), 0.3)


def loom_footprint(w: int, h: int) -> Rects:
    """Its posts and the row of weights."""
    return [(4, h * T - 13, w * T - 8, 9)]


# ── Wool ─────────────────────────────────────────────────────────────────────

def ball(pic: Picture, cx: float, cy: float, r: float, dye: Ramp, *seed: object) -> None:
    """A ball of yarn, wound this way and that."""
    y, x = grid(pic.shape)
    round_ = dome(pic.shape, cx, cy, r, r * 0.94, r * 0.8)
    turn = rng("ball", cx, cy, *seed).random() * 3
    wound = np.sin((x * np.cos(turn) + y * np.sin(turn)) * 2.1) \
        * (np.hypot(x - cx + 1, y - cy) < r * 0.75)
    pic.shade((dome(pic.shape, cx + 0.8, cy + 0.9, r + 1, r + 1) > 0) & pic.mask, 0.36)
    pic.paint(round_ > 0, tones(light(round_) - 0.02 + 0.09 * wound, dye))


@cached
def wool_basket(w: int = 1, h: int = 1, variant: int = 0) -> object:
    """The kalathos: a basket narrow at the foot, full of yarn, a spindle stuck in it."""
    pic = Picture(w * T, h * T)
    seed = ("wool", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, foot, tall = w * T / 2 - 0.5, h * T - 3.0, 16.0
    dyes = (FLEECE, MADDER, WOAD, SAFFRON)
    mouth = foot - tall
    pic.paint(((x - cx) / 11.4) ** 2 + ((y - mouth) / 4.4) ** 2 < 1, WALNUT.deep)
    joinery.pole(pic, [(cx + 5, mouth, 0.9), (cx + 10.4, mouth - 11, 0.8)], "spindle", *seed,
                 colors=joinery.LOG_OLD)
    whorl = dome(shape, cx + 9.4, mouth - 8.6, 2.7, 1.7, 1.6)
    pic.paint(whorl > 0, tones(light(whorl), TERRACOTTA))
    for index, (dx, dy, r) in enumerate(((-5.5, -2.4, 4.4), (1.2, -4.2, 4.6), (6.0, -0.8, 3.6),
                                         (-1.4, -0.2, 4.2))):
        ball(pic, cx + dx, mouth + dy, r, dyes[(index + variant) % len(dyes)], index, *seed)

    # Withies round the staves; the basket opens towards the top like a flower
    up = (foot - y) / tall
    half = 7.2 + 4.4 * np.clip(up, 0, 1) ** 1.3
    place = np.clip((x - cx) / half, -1, 1)
    bent = foot - y + 0.24 * half * np.sqrt(1 - place ** 2)     # rows bend with the round body
    side = (np.abs(x - cx) < half) & (bent > 0.6) & (bent < tall)
    turn = np.arcsin(place) * 6.4
    row = np.floor(bent / 2.7)
    phase = np.cos(np.pi * (turn / 1.6 + row))
    into = bent / 2.7 - row
    value = 0.50 - 0.24 * place + 0.13 * phase - 0.42 * np.clip(0.30 - into, 0, 1)
    pic.paint(side, tones(value, joinery.WICKER, speckle(shape, "withy", *seed, stretch=(1, 2)),
                          0.07))
    for low, dye in ((8.1, MADDER),):
        band = side & (bent > low) & (bent < low + 2.7) & (phase > -0.2)
        pic.paint(band, tones(value, dye))
    rim = side & (bent > tall - 2.2)
    pic.paint(rim, tones(0.72 - 0.22 * place - 0.2 * ((np.floor(turn * 1.2) % 3) < 1),
                         joinery.WICKER))
    end = distance(shape, [(cx - 7, mouth + 1), (cx - 10.5, mouth + 4), (cx - 10, mouth + 10),
                           (cx - 11.5, mouth + 13)])
    pic.paint(end < 0.6, FLEECE.light)                          # a thread has got away
    pic.outline(0.5, 0.16)
    return pic.surface()


def basket_footprint(w: int, h: int) -> Rects:
    """The foot of a basket or jar standing in the middle of its tiles."""
    return [(w * T // 2 - 9, h * T - 12, 18, 9)]


# ── On the floor ─────────────────────────────────────────────────────────────

RUSH = Ramp((94, 70, 54), (130, 101, 72), (163, 131, 94), (188, 158, 116), (212, 186, 142))

_MATS = (       # field, stripes at both ends (from the end inwards)
    (WOAD, ((3, 5, "line", FLEECE), (6, 11, "zigzag", SAFFRON), (12, 14, "line", FLEECE))),
    (MADDER, ((3, 5, "line", FLEECE), (6, 11, "diamond", FLEECE), (12, 14, "line", WALNUT))),
    (FLEECE, ((3, 5, "line", MADDER), (6, 11, "tooth", WOAD), (12, 14, "line", WALNUT))),
)


@cached
def rug(w: int = 3, h: int = 2, variant: int = 0) -> object:
    """A flat woven mat, trodden thin in the middle, its ends knotted into fringes.

    Variants 0 to 2 are wool (blue, red, undyed), every fourth one is plaited from rushes.
    """
    if variant % 4 == 3:
        return _rush_mat(w, h, variant)
    pic = Picture(w * T, h * T)
    seed = ("mat", w, h, variant)
    shape = pic.shape
    dice = rng(*seed)
    y, x = grid(shape)
    field, ends = _MATS[variant % 4]
    left, right, top, foot = 8.0, shape[1] - 8.0, 6.0, shape[0] - 6.0
    sag = 2.6 * (noise((1, shape[1]), (1, 26), "sag", *seed)[0] - 0.5)
    pull = 2.2 * (noise((shape[0], 1), (20, 1), "pull", *seed) - 0.5)
    skew = 0.05 * (1 if variant % 2 else -1) * (y - shape[0] / 2)       # nobody laid it straight
    across, along = y - top - sag[None, :] - 0.02 * (x - left), x - left - pull - skew
    wide, long = foot - top, right - left
    where = (across > 0) & (across < wide) & (along > 0) & (along < long)
    pic.color[:] = WALL_SHADE
    pic.alpha = 0.34 * (np.roll(where, (1, 1), (0, 1)) & ~where)
    for edge, out in ((left, -1), (right, 1)):              # fringes
        for row in range(int(top) + 1, int(foot) - 1, 2):
            reach = 3 + 2.5 * dice.random()
            for step in range(int(reach) + 1):
                px = edge + out * step + pull[row, 0] + skew[row, 0]
                greenery.dot(pic, round(px - 0.5), round(row + sag[int(edge) - (out > 0)]
                                                         + (dice.random() - 0.5) * step * 0.4),
                             greenery.ramp_color(FLEECE, 0.62 - 0.12 * step * (out > 0)))
    waves = 1.8 * fractal(shape, (16, 22), "waves", *seed)
    value = light(waves) - 0.08
    stripes = [*ends, *((long - b, long - a, kind, dye) for a, b, kind, dye in ends)]
    middle = long / 2
    stripes += [(middle - 9, middle - 7, "line", ends[0][3]), (middle - 5, middle + 5, "diamond",
                                                               ends[1][3]),
                (middle + 7, middle + 9, "line", ends[0][3])]
    cloth(pic, where, across, along, value, field, stripes, *seed, worn=0.8)
    dusty = mix(pic.color, WALNUT.light, 0.14)
    pic.color = np.where(where[..., None], dusty, pic.color)
    trodden = dome(shape, shape[1] * 0.48, shape[0] * 0.55, long * 0.36, wide * 0.42)
    thin = where & (trodden + 0.9 * (fractal(shape, 6, "thin", *seed) - 0.5) > 0.62)
    pic.color = np.where(thin[..., None], mix(pic.color, FLEECE.dark, 0.34), pic.color)
    pic.outline(0.34, 0.10)
    return pic.surface()


def _rush_mat(w: int, h: int, variant: int) -> object:
    """A mat plaited from rushes, for sitting on the floor: ragged, a corner turned up."""
    pic = Picture(w * T, h * T)
    seed = ("rushes", w, h, variant)
    shape = pic.shape
    y, x = grid(shape)
    ragged = 2.4 * (speckle(shape, "ends", *seed, stretch=(1, 3)) * 0.5
                    + noise(shape, (9, 24), "rim", *seed) - 0.5)
    inside = np.minimum(np.minimum(x - 7, shape[1] - 7 - x) + ragged,
                        np.minimum(y - 7, shape[0] - 7 - y) + 0.6 * ragged)
    where = inside > 0
    pic.color[:] = WALL_SHADE
    pic.alpha = 0.30 * (np.roll(where, (1, 1), (0, 1)) & ~where)
    column, row = np.floor(x / 5), np.floor(y / 3)
    over = (column + row) % 2 == 0                          # one strand over, one under
    rounded = np.where(over, np.abs(y % 3 - 1.5) / 1.5, np.abs(x % 5 - 2.5) / 2.5)
    value = 0.50 - 0.13 * rounded - 0.05 * ~over + 0.34 * (fractal(shape, 15, "mat", *seed) - 0.5)
    pic.paint(where, tones(value, RUSH, speckle(shape, "rush", *seed, stretch=(1, 4)), 0.08))
    border = where & (inside < 4)
    pic.paint(border, tones(value - 0.04 + 0.12 * np.sin((x + y) * 1.4), RUSH))
    pic.shade(where & (np.abs(inside - 4) < 0.6), 0.22)
    pic.outline(0.34, 0.10)
    return pic.surface()
