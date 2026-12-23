"""Things of wood for buildings and yards: hewn beams, planks, doors, shutters.

Everything here is on the single pixel grid (see ``paint``). Parts are painted straight onto
the :class:`~systems.sprites.paint.Picture` of the thing they belong to.
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites.paint import (
    Array, Picture, fractal, grid, limb, light, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

# Oak and pine that stood in the sun for years: silvery brown, dark only in the cracks
TIMBER = Ramp((58, 40, 38), (92, 66, 52), (134, 100, 72), (174, 138, 100), (208, 176, 134))
OLD_TIMBER = Ramp((54, 42, 42), (86, 70, 62), (124, 106, 90), (162, 144, 120), (196, 180, 152))
DOOR_WOOD = Ramp((44, 32, 34), (74, 56, 50), (106, 84, 72), (138, 116, 98), (172, 152, 130))
DOOR_PAINT = Ramp((62, 34, 38), (92, 50, 48), (122, 72, 64), (148, 98, 86), (176, 130, 114))
WICKER = Ramp((78, 52, 38), (120, 86, 54), (162, 122, 74), (198, 160, 102), (226, 196, 138))
REED = Ramp((86, 66, 50), (126, 102, 70), (164, 138, 94), (196, 172, 122), (222, 204, 158))
BARK = Ramp((48, 36, 36), (78, 60, 52), (110, 88, 72), (142, 120, 98), (174, 154, 130))
LOG_PALE = Ramp((104, 74, 54), (146, 110, 76), (186, 148, 104), (214, 182, 136), (234, 212, 172))
LOG_OLD = Ramp((86, 66, 56), (122, 100, 82), (156, 134, 110), (188, 168, 142), (214, 198, 172))
STUD = Ramp((50, 38, 34), (82, 62, 46), (124, 96, 62), (164, 134, 88), (204, 180, 132))


def beam(pic: Picture, x: float, y: float, w: float, h: float, *seed: object,
         colors: Ramp = TIMBER, bright: float = 0.0) -> None:
    """A hewn timber filling a rectangle; the grain runs along its longer side."""
    whole, (pic, left, top) = pic, pic.cut(x - 2, y - 2, w + 4, h + 4)
    seed = (*seed, x, y)
    x, y = x - left, y - top
    lying = w >= h
    py, px = grid(pic.shape)
    drift = (noise(pic.shape, (99, 9) if lying else (9, 99), "beam", *seed) - 0.5) * 1.6
    across, thick = (py - y - drift, h) if lying else (px - x - drift, w)
    along, length = (px - x, w) if lying else (py - y, h)
    where = (across > 0) & (across < thick) & (along > 0) & (along < length)
    half = thick / 2
    round_ = np.sqrt(np.clip(1 - ((across - half) / (half + 0.8)) ** 2, 0, 1)) * half * 0.8
    cracks = fractal(pic.shape, (2.2, 16) if lying else (16, 2.2), "grain", *seed)
    value = light(round_ + 1.1 * cracks) - 0.16 + bright
    value -= 0.22 * (along > length - 1)
    grain = speckle(pic.shape, "fibre", *seed, stretch=(1, 5) if lying else (5, 1))
    pic.paint(where, tones(value, colors, grain, 0.09))
    # The far edge lies in its own shade
    pic.shade(where & (across > thick - 1), 0.42)
    whole.put(pic, left, top)


def pole(pic: Picture, points: list[tuple[float, float, float]], *seed: object,
         colors: Ramp = TIMBER) -> None:
    """A round branch used as a post or rail, through (x, y, radius) points."""
    reach = max(r for *_, r in points) + 2
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    whole, (pic, left, top) = pic, pic.cut(min(xs) - reach, min(ys) - reach,
                                           max(xs) - min(xs) + 2 * reach,
                                           max(ys) - min(ys) + 2 * reach)
    points = [(x - left, y - top, r) for x, y, r in points]
    body = limb(pic.shape, points)
    where = body > 0.4
    bark = fractal(pic.shape, (9, 2.5), "bark", *seed) * where
    grain = speckle(pic.shape, "bark", *seed, stretch=(4, 1))
    pic.paint(where, tones(light(body + 1.2 * bark) - 0.08, colors, grain, 0.08))
    whole.put(pic, left, top)


def planks(pic: Picture, x: int, y: int, w: int, h: int, *seed: object,
           width: float = 6, colors: Ramp = DOOR_WOOD, bright: float = 0.0) -> None:
    """Upright boards side by side; each has its own tone, a lit left and a dark right edge."""
    whole, (pic, cut_x, cut_y) = pic, pic.cut(x, y, w, h)
    dice = rng("planks", x, y, *seed)
    x, y = x - cut_x, y - cut_y
    count = max(1, round(w / width))
    edges = np.linspace(x, x + w, count + 1)
    edges[1:-1] += (dice.random(count - 1) - 0.5) * 1.6
    edges = np.round(edges).astype(int)
    py, px = np.mgrid[0:pic.shape[0], 0:pic.shape[1]]
    fibre = fractal(pic.shape, (15, 1.8), "fibre", x, y, *seed)
    grain = speckle(pic.shape, "boards", x, y, *seed, stretch=(5, 1))
    for left, right in zip(edges, edges[1:]):
        where = (px >= left) & (px < right) & (py >= y) & (py < y + h)
        value = 0.44 + bright + 0.14 * (dice.random() - 0.5) + 0.42 * (fibre - 0.5)
        value = value + 0.16 * (px == left) - 0.30 * (px == right - 1)
        pic.paint(where, tones(value, colors, grain, 0.08))
    whole.put(pic, cut_x, cut_y)


def studs(pic: Picture, xs: list[int], y: int, colors: Ramp = STUD) -> None:
    """A row of round nail heads, 2 px each, with a shadow under them."""
    for x in xs:
        pic.color[y, x], pic.color[y, x + 1] = colors.glow, colors.light
        pic.color[y + 1, x], pic.color[y + 1, x + 1] = colors.mid, colors.dark
        pic.shade(_spot(pic, x, y + 2, 3, 1), 0.45)


def _spot(pic: Picture, x: int, y: int, w: int, h: int) -> Array:
    where = np.zeros(pic.shape, bool)
    where[max(0, y):y + h, max(0, x):x + w] = True
    return where


def shutter(pic: Picture, x: int, y: int, w: int, h: int, *seed: object,
            colors: Ramp = OLD_TIMBER) -> None:
    """One wooden shutter folded back against the wall: boards on two battens."""
    planks(pic, x, y, w, h, "shutter", *seed, width=4, colors=colors, bright=0.06)
    for batten in (y + 3, y + h - 5):
        beam(pic, x, batten, w, 3, *seed, colors=colors, bright=0.08)
    pic.shade(_spot(pic, x + w, y + 1, 2, h), 0.36)
    pic.shade(_spot(pic, x + 1, y + h, w + 1, 2), 0.42)


def window(pic: Picture, x: int, y: int, w: int, h: int, *seed: object,
           open_: tuple[bool, bool] = (True, True), colors: Ramp = OLD_TIMBER) -> None:
    """A small high window: a dark hole under a lintel, with its shutters open or closed."""
    hole = _spot(pic, x, y, w, h)
    py, px = np.mgrid[0:pic.shape[0], 0:pic.shape[1]]
    room = 0.12 + 0.30 * np.clip((py - y) / h, 0, 1) * np.clip((px - x) / w, 0, 1)
    pic.paint(hole, tones(room, Ramp((26, 18, 26), (44, 30, 34), (70, 48, 44), (98, 70, 56),
                                     (120, 90, 70))))
    # The thick wall shows on the side turned to the sun
    pic.paint(_spot(pic, x + w - 2, y + 1, 2, h - 1), (150, 124, 104))
    pic.shade(_spot(pic, x + w - 2, y, 2, 3), 0.5)
    for bar in range(x + 4, x + w - 3, 5):      # a wooden grating keeps the hens out
        pic.paint(_spot(pic, bar, y, 1, h), (92, 68, 54))
    leaf = w // 2 + 1
    if open_[0]:
        shutter(pic, x - leaf - 1, y - 1, leaf, h + 2, "left", *seed, colors=colors)
    else:
        planks(pic, x, y, w // 2, h, "shut", *seed, width=4, colors=colors, bright=-0.04)
        beam(pic, x, y + 3, w // 2, 3, *seed, colors=colors)
        beam(pic, x, y + h - 6, w // 2, 3, *seed, colors=colors)
    if open_[1]:
        shutter(pic, x + w + 1, y - 1, leaf, h + 2, "right", *seed, colors=colors)
    beam(pic, x - 3, y - 4, w + 6, 4, "lintel", *seed, bright=0.04)
    pic.shade(_spot(pic, x, y, w, 2), 0.5)
    beam(pic, x - 2, y + h, w + 4, 3, "sill", *seed, bright=0.14)
    pic.shade(_spot(pic, x - 1, y + h + 3, w + 5, 2), 0.36)


def _old_paint(pic: Picture, x: int, y: int, w: int, h: int, paint: Ramp, care: float,
               *seed: object) -> None:
    """A coat of paint that has worn down to the wood where hands, feet and rain reach."""
    part, left, top = pic.cut(x, y, w - 1, h - 1)
    grey = part.color.mean(axis=2) / 255
    coat = tones(grey * 1.12, paint, steps=12)
    wear = fractal(part.shape, (9, 2.6), "paint", *seed)
    down = np.linspace(0, 1, part.shape[0])[:, None]
    part.paint(wear + 0.30 * down < 0.72 + care, coat, 0.72 + 0.5 * care)
    pic.put(part, left, top)


def door(pic: Picture, x: int, y: int, w: int, h: int, *seed: object,
         paint: Ramp | None = DOOR_PAINT, care: float = 0.0, frame: Ramp = OLD_TIMBER) -> None:
    """A heavy double door in a timber frame; ``x, y, w, h`` is the whole frame.

    ``paint`` is its color, bare wood if None; ``care`` (0 to 0.3) how fresh the coat is.
    """
    post, lintel = 4, 6
    inner_x, inner_y = x + post, y + lintel
    inner_w, inner_h = w - 2 * post, h - lintel
    pic.paint(_spot(pic, x + 1, y + 2, w - 2, 8), OLD_TIMBER.deep)
    planks(pic, inner_x, inner_y, inner_w, inner_h, "door", *seed, width=5)
    if paint:
        _old_paint(pic, inner_x, inner_y, inner_w, inner_h, paint, care, *seed)
    middle = inner_x + inner_w // 2
    pic.shade(_spot(pic, middle - 1, inner_y, 1, inner_h), 0.75)
    for rail in (inner_y + 5, inner_y + inner_h // 2 - 1, inner_y + inner_h - 9):
        beam(pic, inner_x, rail, inner_w, 5, "rail", *seed, colors=DOOR_WOOD, bright=0.10)
        pic.shade(_spot(pic, middle - 1, rail, 1, 5), 0.6)
        pic.shade(_spot(pic, inner_x, rail + 5, inner_w, 1), 0.4)
        nails = [inner_x + 2, middle - 5, middle + 2, inner_x + inner_w - 4]
        studs(pic, nails, rail + 1)
    # A bronze ring to pull, worn bright
    ring_y = inner_y + inner_h // 2 + 5
    for dx, dy, color in ((0, 0, STUD.glow), (1, 0, STUD.light), (-1, 1, STUD.light),
                          (2, 1, STUD.mid), (-1, 2, STUD.mid), (2, 2, STUD.dark),
                          (0, 3, STUD.mid), (1, 3, STUD.dark)):
        pic.color[ring_y + dy, middle + 3 + dx] = color
    # Set back in the wall: the frame shades the top and the sunward side
    pic.shade(_spot(pic, inner_x, inner_y, inner_w, 3), 0.55)
    pic.shade(_spot(pic, inner_x, inner_y + 3, inner_w, 3), 0.28)
    pic.shade(_spot(pic, inner_x, inner_y, 2, inner_h), 0.45)
    pic.shade(_spot(pic, inner_x, inner_y + inner_h - 2, inner_w, 2), 0.35)
    beam(pic, x, y + 2, post, h - 2, "jamb", *seed, colors=frame, bright=0.04)
    beam(pic, x + w - post, y + 2, post, h - 2, "jamb", "r", *seed, colors=frame)
    beam(pic, x - 4, y, w + 8, lintel, "lintel", *seed, colors=frame, bright=0.10)
    pic.shade(_spot(pic, x - 3, y + lintel, w + 9, 2), 0.42)


def log_ends(pic: Picture, spots: list[tuple[float, float, float]], *seed: object) -> None:
    """The sawn ends of stacked logs at (x, y, radius): pale wood in a ring of bark."""
    dice = rng("logs", *seed)
    for cx, cy, r in spots:
        part, left, top = pic.cut(cx - r - 2, cy - r - 2, 2 * r + 5, 2 * r + 5)
        y, x = grid(part.shape)
        dx, dy = x - (cx - left), y - (cy - top)
        squash = 1 + 0.16 * (dice.random() - 0.5)
        turn = dice.random() * 3.1
        away = np.hypot((dx * np.cos(turn) + dy * np.sin(turn)) * squash,
                        (dy * np.cos(turn) - dx * np.sin(turn)) / squash)
        tone = 0.12 * (dice.random() - 0.5)
        colors = LOG_PALE if dice.random() < 0.72 else LOG_OLD
        part.shade((np.hypot(dx - 1, dy - 1) < r + 0.8) & part.mask, 0.5)
        part.paint(away < r, tones(0.34 - 0.22 * (dx + dy) / r, BARK,
                                   speckle(part.shape, "bark", cx, cy), 0.12))
        rings = 0.10 * np.cos(away * 2.6 + dice.random() * 6)
        part.paint(away < r - 1.05, tones(0.60 + tone + rings - 0.10 * (dx + dy) / r, colors,
                                          speckle(part.shape, "rings", cx, cy), 0.06))
        if dice.random() < 0.7:                 # it splits from the heart as it dries
            angle = dice.random() * 6.28
            for step in range(int(r)):
                qx, qy = int(cx - left + np.cos(angle) * step), int(cy - top + np.sin(angle) * step)
                part.shade(_spot(part, qx, qy, 1, 1), 0.45)
        pic.put(part, left, top)


# ── A gate ───────────────────────────────────────────────────────────────────

@cached
def wattle_gate(w: int = 2, h: int = 1, variant: int = 0) -> object:
    """Two rough posts and a leaf woven of withies, pushed open towards the yard."""
    pic = Picture(w * T, h * T)
    seed = ("gate", variant)
    shape = pic.shape
    dice = rng(*seed)
    y, x = grid(shape)
    foot = shape[0] - 3
    # The leaf hangs on the left post and swings away from us: its far end stands higher
    start, end, rise, tall = 8.0, 29.0, 8.0, 19.0
    along = (x - start) / (end - start)
    ground = foot - 2 - rise * along
    up = ground - y
    inside = (along > 0) & (along < 1)
    stakes = 5
    place = along * (stakes - 1)
    row = np.floor((up - 2.5) / 3.1)
    into = (up - 2.5) / 3.1 - row
    sway = 0.9 * (noise(shape, (3, 6), "withy", *seed) - 0.5)
    phase = np.cos(np.pi * (place + row))           # over one stake, behind the next
    woven = inside & (up + sway > 2) & (up + sway < tall - 1.5)
    tone = 0.50 + 0.17 * phase - 0.55 * np.clip(0.34 - into, 0, 1) - 0.2 * (into > 0.86) \
        + 0.22 * (rng("rows", *seed).random(40)[(row.astype(int) + 9) % 40] - 0.5)
    for stake in range(stakes):
        sx = start + 1 + (end - start - 2) * stake / (stakes - 1)
        sy = foot - 2 - rise * stake / (stakes - 1)
        pole(pic, [(sx, sy, 1.4), (sx + dice.random() - 0.5, sy - tall - 2 * dice.random(), 1.1)],
             "stake", stake, *seed, colors=OLD_TIMBER)
    front = woven & ((phase > -0.6) | ~pic.mask)
    pic.paint(front, tones(tone, WICKER, speckle(shape, "withy", *seed, stretch=(1, 4)), 0.10))
    for px, lean, high in ((5.0, 0.6, 27), (w * T - 5.0, -0.8, 25)):
        pole(pic, [(px, foot + 1, 3.0), (px + lean * 0.4, foot - high / 2, 2.6),
                   (px + lean, foot - high, 2.5)], "post", px, *seed)
        cap = ((x - px - lean) / 2.7) ** 2 + ((y - foot + high) / 1.7) ** 2 < 1
        pic.paint(cap, tones(0.74 - 0.06 * (x - px), LOG_PALE, shape=shape))
    for tie in (6, 17):                             # rope hinges
        knot = (np.abs(x - 6.2) < 3.8) & (np.abs(y - foot + tie + 2) < 1.6)
        pic.paint(knot, tones(0.60 - 0.3 * ((x + y) % 3 < 1), REED))
    pic.outline(0.5, 0.2)
    return pic.surface()


def gate_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    """The posts and the open leaf; the way between them stays free."""
    return [(2, h * T - 9, 7, 7), (8, h * T - 14, 21, 8), (w * T - 9, h * T - 9, 7, 7)]
