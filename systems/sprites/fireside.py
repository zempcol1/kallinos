"""Fire in the house: the round hearth with its pot, and lamps.

Everything here is on the single pixel grid (see ``paint``). A fire is painted once and only
its flames are drawn again for every frame.
"""

from __future__ import annotations

import numpy as np

import settings as s
from systems.sprites import greenery, joinery, pottery
from systems.sprites.masonry import FIELDSTONES
from systems.sprites.paint import (
    Picture, blur, distance, dome, fractal, grid, light, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

Rects = list[tuple[int, int, int, int]]

FLAME = ((166, 58, 38), (214, 96, 44), (240, 148, 60), (252, 200, 104), (255, 240, 182))
FLAME_LEVELS = (0.04, 0.22, 0.42, 0.62, 0.80)       # how hot each of these colors is
FIRE_FRAMES = 6
FIRE_FRAME_MS = 110
HEARTH_LIGHT = (46, (74, 40, 14))   # radius (in 2 px) and color of the light cast
LAMP_LIGHT = (20, (54, 34, 14))
STONES = 15                         # in the kerb of the hearth
GLOW = np.array((66, 26, 2))        # what firelight adds to the stones around it

COAL = Ramp((26, 20, 26), (44, 34, 38), (72, 58, 58), (112, 98, 94), (158, 146, 138))
EMBER = Ramp((60, 26, 30), (128, 44, 34), (206, 84, 42), (244, 150, 66), (255, 214, 130))
SOOT = Ramp((30, 22, 28), (52, 38, 40), (82, 60, 56), (122, 88, 74), (168, 126, 100))
IRON = Ramp((30, 26, 34), (50, 44, 50), (78, 70, 72), (112, 102, 98), (152, 142, 130))
PORRIDGE = (204, 176, 126)


def flames(pic: Picture, cx: float, base: float, wide: float, tall: float, frame: int,
           *seed: object, count: int = 5, sparks: int = 5) -> None:
    """Tongues of fire standing on ``(cx, base)``; the frames run round without a jump."""
    y, x = grid(pic.shape)
    dice = rng("flames", *seed)
    turn = 2 * np.pi * frame / FIRE_FRAMES
    heat = np.zeros(pic.shape)
    for tongue in range(count):
        place = (tongue + 0.5) / count * 2 - 1
        phase = dice.random() * 2 * np.pi
        foot = base - 1.2 * (tongue % 2) - 1.5 * (1 - abs(place))
        high = tall * (1 - 0.55 * abs(place) ** 1.4) * (0.82 + 0.18 * dice.random()
                                                       + 0.13 * np.sin(turn + phase))
        up = (foot - y) / high
        sway = 0.11 * wide * np.clip(up, 0, 1) * np.sin(3.6 * up - turn + phase)
        lean = -0.10 * wide * place * np.clip(up, 0, 1)
        half = wide * 0.24 * (1 - 0.25 * abs(place)) * np.sqrt(np.clip(up * 4 + 0.45, 0, 1)) \
            * np.clip(1 - up, 0, 1) ** 0.72
        inside = np.clip(1 - np.abs(x - cx - place * wide * 0.42 - sway - lean)
                         / np.maximum(half, 0.4), 0, 1)
        inside *= np.clip(1.25 - 0.75 * up, 0, 1.1) * (up > -0.12) * (up < 1)
        heat = np.maximum(heat, inside)
    heat = 0.4 * heat + 0.6 * blur(heat, 1)
    for level, color in zip(FLAME_LEVELS, FLAME):
        pic.paint(heat > level, color)
    for _ in range(sparks):
        life = (frame / FIRE_FRAMES + dice.random()) % 1
        px = cx + (dice.random() - 0.5) * wide * 0.9 + 2 * np.sin(6 * life + dice.random() * 6)
        py = base - tall * (0.55 + 0.75 * life)
        if life < 0.8:
            greenery.dot(pic, round(px), round(py), FLAME[3 - int(life * 4)])


def _warm(pic: Picture, cx: float, cy: float, rx: float, ry: float, strength: float = 1) -> None:
    """Firelight on what is painted around a spot."""
    halo = dome(pic.shape, cx, cy, rx, ry) ** 1.6
    pic.color = pic.color + strength * halo[..., None] * GLOW


class _Kerb:
    """A round kerb of flat stones set in clay: a ring of blocks, each cut a little different.

    A stone is its top seen from above, pushed up by its height; what it leaves behind on the
    way is the side that looks at us.
    """

    def __init__(self, pic: Picture, frame: tuple[float, float, float, float], count: int,
                 *seed: object) -> None:
        self.pic, self.seed = pic, seed
        self.cx, self.cy, self.rx, self.ry = frame
        dice = rng("kerb", *seed)
        turns = 0.7 + 0.7 * dice.random(count)
        self.cuts = np.concatenate(([0.0], np.cumsum(turns) / turns.sum()))
        self.tall = np.round(8 + 3 * dice.random(count)).astype(int)
        self.start = dice.random()
        middles = (self.cuts[1:] + self.cuts[:-1]) / 2 + self.start
        self.near = np.sin(middles * 2 * np.pi)             # -1 far from us, 1 close to us
        self.order = np.argsort(self.near)

    def lay(self, far: bool) -> None:
        """Paint the half behind the fire, or the half before it."""
        for stone in self.order:
            if (self.near[stone] < 0.12) == far:
                self._stone(int(stone))

    def _stone(self, stone: int) -> None:
        pic, shape = self.pic, self.pic.shape
        dice = rng("stone", stone, *self.seed)
        tall = self.tall[stone]
        y, x = grid(shape)
        dx, dy = (x - self.cx) / self.rx, (y + tall - self.cy) / self.ry
        reach = np.hypot(dx, dy)
        place = (np.arctan2(dy, dx) / (2 * np.pi) - self.start) % 1
        low, high = self.cuts[stone], self.cuts[stone + 1]
        around = np.minimum(place - low, high - place) * 2 * np.pi * reach * self.rx * 0.8
        wide = 0.05 * (dice.random(2) - 0.5)
        across = np.minimum(reach - 0.70 - wide[0], 1.0 + wide[1] - reach) * self.rx * 0.75
        edge = np.minimum(around, across) + 1.2 * (noise(shape, 4, "edge", stone, *self.seed) - 0.5)
        top = edge > 0.15
        side = np.zeros(shape, bool)
        for drop in range(1, tall + 1):
            side[drop:] |= top[:-drop]
        side &= ~top
        colors = FIELDSTONES[int(dice.integers(3))]
        own = 0.14 * (dice.random() - 0.5)
        grain = speckle(shape, "stone", stone, *self.seed, stretch=(1, 2))
        rough = fractal(shape, 5, "stone", stone, *self.seed)
        height = 2.6 * np.clip(edge / 3.2, 0, 1) ** 0.6 + 1.6 * rough
        pic.paint(side, tones(0.36 + own + 0.4 * (rough - 0.5) - 0.012 * (x - self.cx) * (dy > 0),
                              colors, grain, 0.05))
        below = np.cumsum(side, axis=0) * side / tall
        pic.shade(side, np.clip(below - 0.55, 0, 1) * 0.7)
        ends = side & ~(np.roll(side, 1, 1) & np.roll(side, -1, 1))
        pic.shade(ends, 0.35)
        pic.paint(top, tones(light(height) - 0.03 + own, colors, grain, 0.05))


def _hearth_frame(w: int, h: int) -> tuple[float, float, float, float]:
    """The middle of the fire and the half width and height of the ring of stones."""
    return w * T / 2, h * T - 26.0, w * T / 2 - 10.0, 21.0


@cached
def _hearth_behind(w: int, h: int, variant: int) -> Picture:
    """What lies behind the flames: the far stones, ash, coals and the burning logs."""
    pic = Picture(w * T, h * T)
    seed = ("hearth", w, variant)
    shape = pic.shape
    dice = rng(*seed)
    y, x = grid(shape)
    cx, cy, rx, ry = _hearth_frame(w, h)
    reach = np.hypot((x - cx) / (rx * 0.80), (y - cy) / (ry * 0.80))
    lumps = fractal(shape, 5, "ash", *seed)
    bed = reach + 0.16 * (lumps - 0.5) < 1
    pic.paint(bed, tones(0.20 + 0.75 * np.clip(reach - 0.35, 0, 1) * lumps + 0.10 * lumps, COAL,
                         speckle(shape, "ash", *seed), 0.12))
    glowing = bed & (reach + 0.9 * (noise(shape, 3.2, "coals", *seed) - 0.5) < 0.52)
    pic.paint(glowing, tones(0.86 - 0.75 * reach + 0.5 * (noise(shape, 2.2, "hot", *seed) - 0.5),
                             EMBER, speckle(shape, "hot", *seed), 0.14))
    _Kerb(pic, (cx, cy, rx, ry), STONES, *seed).lay(far=True)
    pic.shade(bed & (y < cy - ry * 0.4) & (y > cy - ry * 0.72), 0.34)
    for lx, ly, lean, long in ((-9, 2, -0.35, 13), (8, 4, 0.30, 13), (-1, 7, 0.06, 12)):
        ends = [(cx + lx - long, cy + ly - lean * long, 2.3),
                (cx + lx + long, cy + ly + lean * long, 2.6)]
        joinery.pole(pic, ends, "log", lx, *seed, colors=COAL)
        near = distance(shape, [ends[0][:2], ends[1][:2]])
        burning = (near < 2.4) & (noise(shape, 3, "burn", lx, *seed) > 0.50) & (reach < 0.75)
        pic.paint(burning, tones(0.45 + 0.4 * noise(shape, 2, "b", lx, *seed), EMBER))
    for _ in range(9):                                  # bits of charcoal at the edge
        angle, far = dice.random() * 6.28, 0.66 + 0.2 * dice.random()
        bx, by = cx + np.cos(angle) * rx * far, cy + 1 + np.sin(angle) * ry * far
        lump = dome(shape, bx, by, 1.9, 1.4, 1.6)
        pic.paint(lump > 0, tones(light(lump) - 0.25, COAL))
    _warm(pic, cx, cy - 1, rx + 6, ry + 8)
    return pic


@cached
def _hearth_front(w: int, h: int, variant: int) -> Picture:
    """What stands before the flames: the pot on its tripod and the near stones."""
    pic = Picture(w * T, h * T)
    seed = ("hearth", w, variant)
    cx, cy, rx, ry = _hearth_frame(w, h)
    if variant % 2 == 0:
        _pot_on_tripod(pic, cx + rx * 0.24, cy + 2, *seed)
    _Kerb(pic, (cx, cy, rx, ry), STONES, *seed).lay(far=False)
    _warm(pic, cx, cy - 4, rx + 2, ry + 9, 0.8)
    return pic


def _pot_on_tripod(pic: Picture, cx: float, foot: float, *seed: object) -> None:
    """A sooty cooking pot over the fire, a ladle standing in the porridge."""
    ring = foot - 17
    for dx, dy in ((-14, -5), (14, -4)):
        joinery.pole(pic, [(cx + dx * 1.04, foot + dy, 1.2), (cx + dx * 0.80, ring, 1.2)],
                     "leg", dx, *seed, colors=IRON)
    pottery.vessel(pic, cx, foot - 9, ((0, 5), (2, 8.5), (6, 12.4), (11, 13.4), (16, 11.2),
                                       (19, 9.4), (21, 10.4), (22, 10.8)), SOOT, "pot", *seed,
                   handles=((-1, 13, 19, 3.0), (1, 13, 19, 3.0)), fill=PORRIDGE, tilt=0.42,
                   bright=0.02)
    y, x = grid(pic.shape)
    top = foot - 31
    bubbles = (((x - cx) / 7.6) ** 2 + ((y - top - 0.6) / 2.6) ** 2 < 1)
    pic.paint(bubbles & (speckle(pic.shape, "bubbles") > 0.35), (226, 204, 158))
    band = distance(pic.shape, [(cx - 12.6, ring), (cx - 6, ring + 4), (cx + 6, ring + 4),
                                (cx + 12.6, ring)])
    pic.paint(band < 1.1, tones(0.62 - 0.02 * (x - cx) - 0.2 * (y - ring - 2) / 3, IRON))
    joinery.pole(pic, [(cx + 1.5, foot + 1, 1.3), (cx + 0.5, ring + 4, 1.3)], "leg", *seed,
                 colors=IRON)
    joinery.pole(pic, [(cx - 3, top + 1, 1.1), (cx - 10, top - 13, 1.2)], "ladle", *seed,
                 colors=joinery.LOG_OLD)
    glow = np.clip((y - foot + 17) / 12, 0, 1) * (np.abs(x - cx) < 13) * (y < foot - 6)
    pic.color = pic.color + (glow * pic.mask)[..., None] * np.array((92, 34, 4))


@cached
def hearth(w: int = 3, h: int = 3, variant: int = 0, frame: int = 0) -> object:
    """The round hearth in the middle of the house, Hestia's own place.

    Even variants cook porridge in a pot on a tripod; odd ones only burn.
    """
    behind, front = _hearth_behind(w, h, variant), _hearth_front(w, h, variant)
    pic, _, _ = behind.cut(0, 0, w * T, h * T)
    cx, cy, rx, _ = _hearth_frame(w, h)
    flames(pic, cx - rx * 0.10, cy + 5, rx * 0.86, 31, frame, "hearth", variant, count=6)
    pic.stamp(front, 0, 0)
    return pic.surface()


def hearth_footprint(w: int, h: int) -> Rects:
    """The ring of stones."""
    top = h * T - 46
    return [(20, top, w * T - 40, 40), (8, top + 10, w * T - 16, 22)]


HEARTH_SMOKE = (44, 14)             # where its smoke rises, in the sprite


@cached
def _stand(w: int, h: int, variant: int) -> Picture:
    """The lampstand without its flame."""
    pic = Picture(w * T, h * T)
    seed = ("lamp", variant)
    shape = pic.shape
    cx, foot, top = w * T / 2, shape[0] - 3.0, shape[0] - 47.0
    for dx, dy in ((0.5, -4), (-7.5, 0), (8, -0.5)):
        joinery.pole(pic, [(cx, foot - 11, 1.3), (cx + dx * 0.8, foot - 5 + dy * 0.5, 1.2),
                           (cx + dx, foot + dy, 1.5)], "leg", dx, *seed, colors=IRON)
    joinery.pole(pic, [(cx, foot - 9, 1.4), (cx + 0.6, foot - 26, 1.2), (cx, top + 4, 1.4)],
                 "stem", *seed, colors=IRON)
    for level in (foot - 11, foot - 27):
        knot = dome(shape, cx + 0.3, level, 2.6, 1.8, 1.8)
        pic.paint(knot > 0, tones(light(knot), IRON))
    pottery.vessel(pic, cx, top + 5, ((0, 1.5), (1, 3.6), (2.6, 6.6), (3.4, 6.8)), IRON, *seed,
                   fill=COAL.dark, tilt=0.4, bright=0.1)
    lamp = dome(shape, cx + 1, top - 0.6, 5.0, 2.8, 2.6)
    nose = distance(shape, [(cx - 2, top - 0.6), (cx - 6.4, top - 2)])
    pic.paint(nose < 1.4, tones(0.66, pottery.TERRACOTTA, shape=shape))
    pic.paint(lamp > 0, tones(light(lamp) + 0.04, pottery.TERRACOTTA))
    greenery.dot(pic, int(cx + 1), int(top - 2), COAL.deep)
    pic.outline(0.45, 0.16)
    return pic


@cached
def lampstand(w: int = 1, h: int = 2, variant: int = 0, frame: int = 0) -> object:
    """A clay lamp on a tall iron stand: a wick floating in olive oil."""
    pic, _, _ = _stand(w, h, variant).cut(0, 0, w * T, h * T)
    turn = 2 * np.pi * frame / FIRE_FRAMES
    cx, base = w * T / 2 - 6.6, h * T - 49.0
    y, x = grid(pic.shape)
    up = (base - y) / (7.4 + 0.8 * np.sin(turn))
    inside = 1 - np.abs(x - cx - 0.7 * np.sin(turn + 2 * up) * up) \
        / np.maximum(1.9 * np.sqrt(np.clip(up * 3 + 0.3, 0, 1)) * np.clip(1 - up, 0, 1) ** 0.7, 0.3)
    inside = np.where((up > -0.1) & (up < 1), inside, 0)
    for level, color in zip((0.02, 0.30, 0.62), (FLAME[1], FLAME[3], FLAME[4])):
        pic.paint(inside > level, color)
    return pic.surface()


def lampstand_footprint(w: int, h: int) -> Rects:
    """Its three feet."""
    return [(w * T // 2 - 8, h * T - 9, 16, 7)]
