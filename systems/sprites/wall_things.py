"""What hangs on the inner wall of a house or is let into it: window, niche, pegs with clothes.

Everything here is on the single pixel grid (see ``paint``) and flat against the wall, so it
is baked into the picture of the room and nobody bumps into it.
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, joinery, pottery
from systems.sprites.household import STRAW
from systems.sprites.paint import (
    Array, Picture, box, distance, dome, fractal, grid, light, noise, polygon, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached
from systems.sprites.weaving import FLEECE, MADDER, SAFFRON, WALL_SHADE, WALNUT, cloth

T = s.TILE

REVEAL = Ramp((96, 76, 70), (138, 114, 96), (178, 154, 126), (212, 190, 158), (242, 228, 198))
MORNING = Ramp((112, 134, 134), (142, 162, 156), (176, 190, 176), (212, 214, 186), (242, 232, 200))
FAR_HILLS = Ramp((74, 92, 88), (92, 110, 98), (112, 128, 106), (132, 146, 116), (152, 162, 128))
BLADE = Ramp((48, 40, 44), (78, 68, 70), (116, 106, 104), (158, 150, 142), (208, 202, 188))
SHELL = Ramp((50, 32, 32), (84, 54, 42), (124, 84, 54), (164, 120, 74), (202, 166, 112))
LAMP_FLAME = ((255, 242, 190), (255, 206, 112), (232, 128, 58))


def _veil(pic: Picture, amount: Array, color: tuple[int, int, int]) -> None:
    """A see-through tint on the bare wall around a thing: its shadow, or light."""
    bare = (pic.alpha < 0.5) & (amount > 0.01)
    over = np.maximum(pic.alpha, 0) * (1 - amount)
    whole = np.maximum(over + amount, 0.001)
    blend = (pic.color * over[..., None] + np.array(color) * amount[..., None]) / whole[..., None]
    pic.color = np.where(bare[..., None], blend, pic.color)
    pic.alpha = np.where(bare, whole, pic.alpha)


# ── The window ───────────────────────────────────────────────────────────────

@cached
def wall_window(w: int = 2, h: int = 2, variant: int = 0) -> object:
    """A small high window, its shutters folded back: morning over the hills, a pot of basil."""
    pic = Picture(w * T, h * T)
    seed = ("window", variant)
    shape = pic.shape
    y, x = grid(shape)
    wide, tall = 21, 21
    left, top = w * T // 2 - wide // 2, 17
    right, sill = left + wide, top + tall

    hole = box(shape, left, top, wide, tall)
    haze = (y - top) / tall
    pic.paint(hole, tones(0.34 + 0.66 * haze + 0.10 * (noise(shape, (4, 11), "sky", *seed) - 0.5),
                          MORNING))
    ridge = sill - 7 + 3.2 * np.sin(x * 0.16 + variant) + 1.4 * noise(shape, (99, 5), "r", *seed)
    pic.paint(hole & (y > ridge), tones(0.75 - 0.05 * (y - ridge), FAR_HILLS))
    for cx, high in ((left + 7, 10), (left + 10, 7)):       # two cypresses far away
        tree = (np.abs(x - cx) < 1.5 * np.sqrt(np.clip((y - sill + high + 2) / high, 0, 1))) \
            & (y > sill - high - 2)
        pic.paint(hole & tree, FAR_HILLS.deep)
    # The thickness of the wall, lit on the side that looks at the morning
    lime = 0.3 * (fractal(shape, 5, "reveal", *seed) - 0.5)
    side = [(right - 4, top + 3), (right, top), (right, sill), (right - 4, sill - 4)]
    pic.paint(polygon(shape, side) & hole, tones(0.86 + lime, REVEAL))
    pic.paint(polygon(shape, [(left, sill), (left + 1.5, sill - 4), (right - 4, sill - 4),
                              (right, sill)]) & hole, tones(0.96 + lime, REVEAL))
    pic.paint(box(shape, left, top, 1.5, tall), tones(0.24, REVEAL, shape=shape))
    pic.paint(box(shape, left, top, wide, 2.4), tones(0.10, REVEAL, shape=shape))
    for bar in (left + 5, left + 11):
        joinery.pole(pic, [(bar + 0.5, top, 1.0), (bar + 0.5, sill - 2, 1.0)], "bar", bar, *seed,
                     colors=joinery.OLD_TIMBER)

    leaf = 11
    for side, px in (("l", left - leaf - 1), ("r", right + 1)):
        pic.color[box(shape, px + 2, top + 1, leaf + 1, tall + 2)] = WALL_SHADE
        pic.alpha[box(shape, px + 2, top + 1, leaf + 1, tall + 2)] = 0.34
        joinery.planks(pic, px, top, leaf, tall, side, *seed, width=5, colors=joinery.OLD_TIMBER,
                       bright=0.10 if side == "l" else 0.0)
        for batten in (top + 3, sill - 6):
            joinery.beam(pic, px, batten, leaf, 3, side, *seed, colors=joinery.OLD_TIMBER,
                         bright=0.12)
    joinery.beam(pic, left - 5, top - 5, wide + 10, 5, "lintel", *seed, bright=0.02)
    joinery.beam(pic, left - 4, sill, wide + 8, 4, "sill", *seed, bright=0.18)

    pottery.vessel(pic, right - 7, sill + 1, ((0, 2.6), (3, 3.6), (5.6, 4.2), (6.6, 4.4)),
                   pottery.TERRACOTTA, *seed, fill=(70, 50, 42))
    leaves = greenery.clump(right - 7, sill - 8, 5.2, 3.4, 22, *seed)
    greenery.leaves(pic, leaves, (greenery.TINY_LEAF, greenery.SMALL_LEAF), greenery.VINE, *seed,
                    shade=0.3)
    _veil(pic, 0.30 * box(shape, left - 2, sill + 4, wide + 6, 2.5), WALL_SHADE)
    _veil(pic, 0.20 * dome(shape, w * T / 2, top + 12, 30, 28) ** 1.4, (255, 242, 210))
    pic.outline(0.42, 0.10)
    return pic.surface()


# ── The household gods ───────────────────────────────────────────────────────

@cached
def wall_niche(w: int = 1, h: int = 2, variant: int = 0) -> object:
    """A niche for the gods of the house: a clay goddess, a lamp that is never forgotten."""
    pic = Picture(w * T, h * T)
    seed = ("niche", variant)
    shape = pic.shape
    y, x = grid(shape)
    cx, sill, half = w * T / 2, 48.0, 9.0
    arch = sill - 18
    frame = ((np.abs(x - cx) < half + 2.6) & (y > arch) & (y < sill + 1)) \
        | (np.hypot(x - cx, (y - arch) * 1.05) < half + 2.6) & (y <= arch)
    rough = fractal(shape, 5, "frame", *seed)
    pic.paint(frame, tones(0.50 + 0.4 * (rough - 0.5) - 0.012 * (x - cx), MADDER,
                           speckle(shape, "frame", *seed), 0.05))
    hole = ((np.abs(x - cx) < half) & (y > arch) & (y < sill)) \
        | (np.hypot(x - cx, (y - arch) * 1.05) < half) & (y <= arch)
    lit = np.clip(1.1 - np.hypot(x - cx - 5, (y - sill + 9) * 0.8) / 19, 0, 1)
    pic.paint(hole, tones(0.10 + 0.52 * lit + 0.016 * (x - cx), Ramp(
        (56, 38, 42), (92, 62, 52), (140, 98, 68), (190, 142, 92), (232, 192, 130))))
    pic.shade(hole & ((x < cx - half + 2.2) | (np.hypot(x - cx, (y - arch) * 1.05) > half - 2)
                      & (y <= arch)), 0.42)
    soot = dome(shape, cx + 4, arch - 5, 5, 8)
    pic.shade(hole & (y < arch + 3) & (soot > 0.2), 0.34)

    _figurine(pic, cx - 2.4, sill)
    lamp = dome(shape, cx + 5.2, sill - 1.8, 3.4, 2.2, 2)
    nose = distance(shape, [(cx + 4, sill - 2), (cx + 1.6, sill - 3)])
    pic.paint((lamp > 0) | (nose < 0.9), tones(light(lamp) + 0.02, pottery.TERRACOTTA))
    for dy, color in enumerate(LAMP_FLAME[::-1]):
        greenery.dot(pic, int(cx + 1), int(sill - 4 - dy), color)
    greenery.dot(pic, int(cx + 1), int(sill - 7), LAMP_FLAME[1])

    joinery.beam(pic, cx - half - 5, sill, 2 * half + 10, 4, "ledge", *seed, bright=0.12)
    twigs = [(cx - half - 3 + step * 1.55, sill + 1.2 + 3.0 * np.sin(np.pi * step / 14)
              + 0.8 * (step % 2), 0.60 - 0.02 * step) for step in range(15)]
    greenery.leaves(pic, twigs, (greenery.SMALL_LEAF, greenery.TINY_LEAF), greenery.CAPER, *seed)
    for step, color in ((3, SAFFRON.light), (8, FLEECE.glow), (12, SAFFRON.light)):
        greenery.dot(pic, int(twigs[step][0]), int(twigs[step][1]), color)
    _veil(pic, 0.26 * box(shape, cx - half - 3, sill + 4, 2 * half + 9, 2), WALL_SHADE)
    _veil(pic, 0.26 * dome(shape, cx + 2, sill - 8, 16, 27) ** 1.5, (255, 198, 110))
    pic.outline(0.4, 0.12)
    return pic.surface()


def _figurine(pic: Picture, cx: float, base: float) -> None:
    """A little seated goddess of baked clay, her dress painted, a high crown on her head."""
    shape = pic.shape
    y, x = grid(shape)
    clay = pottery.BUFF
    skirt = np.abs(x - cx) < 2.6 + 0.20 * np.clip(y - base + 9, 0, 9)
    skirt &= (y > base - 9) & (y < base)
    chest = (np.abs(x - cx) < 2.6) & (y > base - 14) & (y <= base - 8)
    pic.shade((np.abs(x - cx + 1.8) < 4) & (y > base - 17) & (y < base) & pic.mask, 0.3)
    pic.paint(chest, tones(0.62 + 0.10 * (x - cx), clay))
    pic.paint(skirt, tones(0.56 + 0.10 * (x - cx) - 0.18 * (np.abs(x - cx) < 0.6), clay))
    pic.paint(skirt & (np.abs(y - base + 2.5) < 1.1), MADDER.mid)
    for side in (-1, 1):                                    # hands on her knees
        arm = distance(shape, [(cx + side * 2.6, base - 13), (cx + side * 3.6, base - 10),
                               (cx + side * 1.6, base - 8)])
        pic.paint(arm < 0.85, tones(0.60 + 0.12 * side, clay, shape=shape))
    head = dome(shape, cx, base - 16.5, 2.2, 2.6, 2)
    pic.paint(head > 0, tones(light(head) + 0.05 * (x - cx) + 0.05, clay))
    pic.paint(box(shape, cx - 2.5, base - 21.5, 5, 3), tones(0.55 + 0.1 * (x - cx), MADDER))


# ── Pegs ─────────────────────────────────────────────────────────────────────

@cached
def wall_pegs(w: int = 2, h: int = 2, variant: int = 0) -> object:
    """A board with pegs: a cloak, a sun hat and a sickle; on odd variants a lyre and a bag."""
    pic = Picture(w * T, h * T)
    seed = ("pegs", variant)
    shape = pic.shape
    width = w * T
    top = 9
    joinery.beam(pic, 4, top, width - 8, 4, "board", *seed, colors=joinery.OLD_TIMBER, bright=0.06)
    _veil(pic, 0.3 * box(shape, 6, top + 4, width - 9, 2), WALL_SHADE)
    if variant % 2:
        _lyre(pic, 24, top + 4, *seed)
        _bag(pic, 49, top + 4, *seed)
        pegs = (24, 49)
    else:
        _cloak(pic, 16, top + 3, 40, *seed)
        _sickle(pic, 36, top + 3, *seed)
        _sun_hat(pic, 50, top + 12, *seed)
        pegs = (16, 35, 50)
    for px in pegs:
        peg = dome(shape, px + 0.5, top + 1.6, 2.0, 2.0, 2)
        pic.shade((dome(shape, px + 1.2, top + 2.8, 2.4, 2.2) > 0) & pic.mask, 0.4)
        pic.paint(peg > 0, tones(light(peg) + 0.06, joinery.LOG_PALE))
    pic.outline(0.45, 0.14)
    return pic.surface()


def _cloak(pic: Picture, cx: float, top: float, tall: float, *seed: object) -> None:
    """A heavy cloak hung up by its middle: folds run from the peg to the hem."""
    shape = pic.shape
    y, x = grid(shape)
    down = np.clip((y - top) / tall, 0, 1)
    half = 2.2 + 9.2 * down ** 0.55
    hem = top + tall - 3.4 * np.abs((x - cx) / 11) + 2.2 * np.sin(x * 0.9)
    where = (np.abs(x - cx - 0.8 * down) < half) & (y > top - 1) & (y < hem)
    _veil(pic, 0.28 * (np.roll(where, (2, 3), (0, 1)) & ~where), WALL_SHADE)
    fan = (x - cx) / np.maximum(half, 1)
    folds = 2.4 * np.sin(fan * 8.4 + 0.7 * np.sin(down * 4) + 0.6) * np.clip(down * 3, 0.3, 1) \
        + 1.2 * fractal(shape, (15, 4), "folds", *seed)
    value = light(folds) - 0.08 - 0.10 * fan
    cloth(pic, where, fan * 11, hem - y, value, WALNUT,
          ((2, 4, "line", SAFFRON), (5, 6, "line", SAFFRON)), *seed)
    pic.shade(where & (y < top + 3), 0.25)


def _sun_hat(pic: Picture, cx: float, cy: float, *seed: object) -> None:
    """The petasos: a broad straw hat hanging by its chin strap, seen from the crown."""
    shape = pic.shape
    y, x = grid(shape)
    for side in (-1, 1):
        strap = distance(shape, [(cx + 0.5, cy - 10), (cx + side * 4.5, cy + 1)])
        pic.paint(strap < 0.7, WALNUT.dark)
    warp = 0.5 * np.sin(np.arctan2(y - cy - 6, x - cx) * 3 + 1)
    reach = np.hypot(x - cx, (y - cy - 6) * 1.06) + warp
    brim = reach < 11
    _veil(pic, 0.28 * (np.roll(brim, (2, 2), (0, 1)) & ~brim), WALL_SHADE)
    braid = np.floor(reach / 1.6) % 2
    value = 0.58 - 0.014 * (x - cx) - 0.022 * (y - cy - 6) + 0.09 * braid
    pic.paint(brim, tones(value, STRAW, speckle(shape, "straw", *seed), 0.08))
    crown = dome(shape, cx - 0.4, cy + 5.6, 5.2, 5.0, 4.4)
    pic.shade((np.hypot(x - cx - 0.8, y - cy - 6.6) < 5.9) & brim, 0.30)
    pic.paint(crown > 0, tones(light(crown) + 0.05 * braid - 0.02, STRAW,
                               speckle(shape, "straw", *seed), 0.06))
    band = (np.hypot(x - cx + 0.4, y - cy - 5.6) < 5.3) & (np.hypot(x - cx + 0.4, y - cy - 5.6) > 4)
    pic.paint(band, tones(0.55 - 0.05 * (x - cx + y - cy - 6), MADDER))


def _sickle(pic: Picture, cx: float, top: float, *seed: object) -> None:
    """The sickle for the barley, hung up by the bend of its blade."""
    shape = pic.shape
    y, x = grid(shape)
    turn = np.linspace(-2.9, 0.9, 14)
    arc = [(cx + 1 + 7.4 * np.cos(a), top + 9 + 8.4 * np.sin(a)) for a in turn]
    line = distance(shape, arc)
    place = np.arctan2(y - top - 9, x - cx - 1)
    thick = np.interp(place, (-2.9, -1, 0.9), (0.6, 1.5, 1.9))
    blade = line < thick
    tang = [arc[-1], (arc[-1][0] - 3.4, arc[-1][1] + 4)]
    _veil(pic, 0.26 * (np.roll(blade, (2, 2), (0, 1)) & ~blade), WALL_SHADE)
    outer = np.hypot((x - cx - 1) / 7.4, (y - top - 9) / 8.4)
    rust = noise(shape, 3, "rust", *seed) - 0.5
    pic.paint(blade, tones(0.46 + 0.9 * (1.0 - outer) + 0.2 * rust, BLADE))
    handle = [(*tang[0], 1.6), (tang[1][0] - 2, tang[1][1] + 8, 2.0)]
    joinery.pole(pic, handle, "handle", *seed, colors=joinery.LOG_OLD)


def _lyre(pic: Picture, cx: float, top: float, *seed: object) -> None:
    """A tortoise-shell lyre: two curved arms, a yoke, seven strings."""
    shape = pic.shape
    y, x = grid(shape)
    base = top + 33.0
    strap = distance(shape, [(cx, top - 3), (cx - 7, top + 5)])
    strap = np.minimum(strap, distance(shape, [(cx, top - 3), (cx + 7, top + 5)]))
    pic.paint(strap < 0.7, MADDER.mid)
    shell_body = dome(shape, cx, base, 9.6, 8.6, 5)
    _veil(pic, 0.28 * (np.roll(shell_body > 0, (2, 3), (0, 1)) & (shell_body <= 0)), WALL_SHADE)
    for side in (-1, 1):
        arm = [(cx + side * 6.5, base - 4, 1.7), (cx + side * 9.6, base - 12, 1.6),
               (cx + side * 9.0, base - 20, 1.4), (cx + side * 6.4, base - 28, 1.2)]
        joinery.pole(pic, arm, "arm", side, *seed, colors=joinery.LOG_PALE)
    joinery.pole(pic, [(cx - 9.5, base - 26, 1.3), (cx + 9.5, base - 26.4, 1.3)], "yoke", *seed,
                 colors=joinery.LOG_OLD)
    pic.paint(shell_body > 0, tones(light(shell_body) - 0.04, SHELL))
    skin = dome(shape, cx, base - 0.6, 7.4, 6.6, 1.5)
    pic.paint(skin > 0, tones(light(skin) - 0.02 + 0.2 * (noise(shape, 4, "hide", *seed) - 0.5),
                              FLEECE))
    for hole in (-3, 3):
        pic.paint(np.hypot(x - cx - hole, y - base + 1.6) < 1.1, SHELL.deep)
    for string in range(7):
        sx = cx - 3.9 + string * 1.3
        line = distance(shape, [(sx * 1.0, base - 26), (cx + (sx - cx) * 0.7, base + 3)], 2)
        pic.paint(line < 0.42, FLEECE.glow if string % 2 else FLEECE.light, 0.85)
    joinery.beam(pic, cx - 4, base + 3, 8, 2, "bridge", *seed)


def _bag(pic: Picture, cx: float, top: float, *seed: object) -> None:
    """A shepherd's bag of goatskin on its strap, worn shiny."""
    shape = pic.shape
    y, x = grid(shape)
    for side in (-1, 1):
        strap = distance(shape, [(cx + 0.5, top - 3), (cx + side * 6.4, top + 13)])
        pic.paint(strap < 0.8, SHELL.dark)
    square = np.clip(1 - np.abs((x - cx) / 8.6) ** 3 - np.abs((y - top - 20) / 9) ** 3, 0, 1)
    body = square > 0
    _veil(pic, 0.28 * (np.roll(body, (2, 3), (0, 1)) & ~body), WALL_SHADE)
    bulk = 5 * square ** 0.5 + 1.6 * fractal(shape, (8, 5), "hide", *seed)
    pic.paint(body, tones(light(bulk) - 0.04, SHELL, speckle(shape, "hide", *seed), 0.05))
    flap = body & (y < top + 20 - 0.05 * (x - cx) ** 2 + 2)
    pic.paint(flap, tones(light(bulk) + 0.04, SHELL, speckle(shape, "flap", *seed), 0.05))
    pic.shade(body & ~flap & (y < top + 24 - 0.05 * (x - cx) ** 2), 0.4)
    knob = dome(shape, cx, top + 21, 1.8, 1.8, 1.6)
    pic.paint(knob > 0, tones(light(knob), joinery.LOG_PALE))
