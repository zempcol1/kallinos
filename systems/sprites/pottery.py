"""Clay vessels turned on a wheel: storage jars, amphorae, water jugs, bowls.

Everything here is on the single pixel grid (see ``paint``). A vessel is a profile, the
radius at every height, turned around its axis and seen a little from above: that bends its
painted bands and opens its mouth.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from systems.sprites.paint import (
    AMBIENT, SUN, Array, Picture, fractal, grid, limb, light, mix, rng, speckle, tones,
)
from systems.sprites.palette import Ramp

TERRACOTTA = Ramp((84, 46, 44), (130, 76, 58), (176, 112, 80), (208, 150, 110), (234, 192, 150))
BUFF = Ramp((98, 70, 56), (144, 110, 80), (190, 154, 112), (218, 188, 144), (240, 218, 180))
SLIP = (62, 38, 38)                 # iron slip that fires to a brown black

TILT = 0.24                         # how much of a circle we see from above

Profile = Sequence[tuple[float, float]]                 # (height, radius), bottom to top
Band = tuple[float, float, str, tuple[int, int, int]]   # from, to, pattern, color


def vessel(pic: Picture, cx: float, base: float, profile: Profile, colors: Ramp = TERRACOTTA,
           *seed: object, bands: Sequence[Band] = (), handles: Sequence[tuple] = (),
           lean: float = 0.0, mouth: bool = True, fill: tuple[int, int, int] | None = None,
           worn: float = 0.35, bright: float = 0.0, tilt: float = TILT,
           grip: float = 1.5) -> None:
    """Paint one vessel standing at ``(cx, base)``.

    ``handles`` are (side, low, high, reach) with side -1 or 1 and heights on the body;
    ``lean`` tips it over by px at its mouth; ``fill`` is what it is full of; ``tilt`` how
    much its bands bend; ``grip`` how thick its handles are.
    """
    seed = (*seed, cx, base)
    dice = rng("vessel", *seed)
    reach = max(p[1] for p in profile) + abs(lean) + 9
    tall = profile[-1][0]
    whole, (pic, cut_x, cut_y) = pic, pic.cut(cx - reach, base - tall - 9, 2 * reach, tall + 18)
    cx, base = cx - cut_x, base - cut_y
    shape = pic.shape
    levels = np.array([p[0] for p in profile], float)
    radii = np.array([p[1] for p in profile], float)
    top = levels[-1]
    fine = np.linspace(0, top, int(top * 4) + 1)
    curve = np.interp(fine, levels, radii)
    kernel = np.ones(9) / 9
    curve = np.convolve(np.pad(curve, 4, mode="edge"), kernel, mode="valid")

    def radius(level: Array) -> Array:
        return np.interp(level, fine, curve)

    for side, low, high, reach in handles:
        shift = lean * (low + high) / 2 / top
        foot, neck = radius(np.array(low)), radius(np.array(high))
        body = limb(shape, [
            (cx + shift + side * (foot - 0.5), base - low, grip),
            (cx + shift + side * (max(foot, neck) + reach), base - low - (high - low) * 0.62,
             grip + 0.1),
            (cx + shift + side * (neck + reach * 0.7), base - high - 0.5, grip),
            (cx + shift + side * (neck - 1), base - high + 0.5, grip - 0.1)])
        pic.paint(body > 0.45, tones(light(body) - 0.10 + bright - 0.05 * side, colors,
                                     speckle(shape, "handle", *seed), 0.05))

    y, x = grid(shape)
    level = base - y
    dx = x - cx - lean * np.clip(level, 0, top) / top
    for _ in range(3):                          # where on the bent surface are we looking?
        around = np.sqrt(np.clip(1 - (dx / np.maximum(radius(level), 0.1)) ** 2, 0, 1))
        level = base - y + tilt * radius(np.clip(level, 0, top)) * around
    r = radius(np.clip(level, 0, top))
    where = (np.abs(dx) < r) & (level >= 0) & (level <= top)
    nx = np.clip(dx / np.maximum(r, 0.1), -1, 1)
    nz = np.sqrt(1 - nx ** 2)
    slope = (radius(np.clip(level + 1.2, 0, top)) - radius(np.clip(level - 1.2, 0, top))) / 2.4
    up = -slope / np.sqrt(1 + slope ** 2)
    facing = (-nx * -SUN[0] * nz ** 0 + up * -SUN[1] + nz * SUN[2]) / np.sqrt(1 + 0.5 * up ** 2)
    value = AMBIENT + (1 - AMBIENT) * facing - 0.08 + bright
    value += 0.14 * (fractal(shape, 9, "fired", *seed) - 0.5)
    grain = speckle(shape, "potter", *seed, stretch=(1, 3))
    color = tones(value, colors, grain, 0.055)
    # Turning marks, then the painted bands, chipped where hands and ropes rub
    rub = fractal(shape, 5, "rub", *seed)
    for low, high, pattern, paint in bands:
        inside = (level >= low) & (level < high)
        turn = np.arcsin(nx) * r
        if pattern == "wave":
            middle = (low + high) / 2 + (high - low) * 0.32 * np.sin(turn * 0.95)
            inside &= np.abs(level - middle) < 1.0
        elif pattern == "dots":
            inside &= (np.abs((turn + 100) % 5 - 2.5) < 1.2)
        elif pattern == "tongues":
            inside &= ((turn + 100) % 4 < 2.2) | (level > high - 1)
        glaze = tones(value - 0.10, Ramp(*(tuple(int(c * k + add) for c in paint) for k, add in
                                           ((0.55, 0), (0.8, 0), (1.0, 6), (1.15, 26), (1.3, 60)))),
                      grain, 0.05)
        color = np.where((inside & (rub > worn - 0.05))[..., None], mix(color, glaze, 0.86), color)
    pic.paint(where, color)
    foot_shade = np.clip(1 - level / 5, 0, 1) * 0.35
    pic.shade(where, foot_shade)

    if mouth:
        mx, my, mr = cx + lean, base - top, curve[-1]
        ry = max(1.4, mr * 0.42)
        rim = ((x - mx) / (mr + 0.4)) ** 2 + ((y - my) / (ry + 0.3)) ** 2 < 1
        inner = ((x - mx) / max(mr - 1.5, 0.6)) ** 2 + ((y - my) / max(ry - 1.1, 0.5)) ** 2 < 1
        pic.paint(rim, tones(0.72 + bright - 0.25 * (x - mx) / mr, colors, grain, 0.05))
        inside = (34, 24, 30) if fill is None else fill
        pic.paint(inner, inside)
        pic.shade(inner & (y < my), 0.35)
    for _ in range(int(dice.integers(0, 3))):   # a chip or a hairline crack
        a, px = dice.random() * 6.28, cx + (dice.random() - 0.5) * curve.max()
        py = base - top * (0.3 + 0.5 * dice.random())
        for step in range(int(3 + 4 * dice.random())):
            qx, qy = int(px + np.cos(a) * step * 0.7), int(py + step)
            if 0 <= qy < shape[0] and 0 <= qx < shape[1] and where[qy, qx]:
                pic.color[qy, qx] = mix(pic.color[qy, qx], colors.deep, 0.45)
    whole.put(pic, cut_x, cut_y)


# ── The usual shapes ─────────────────────────────────────────────────────────

def scaled(profile: Profile, tall: float, wide: float) -> Profile:
    """A profile given in shares of its height and width, at a real size."""
    return [(level * tall, radius * wide) for level, radius in profile]


PITHOS = ((0, 0.40), (0.10, 0.56), (0.35, 0.92), (0.62, 1.0), (0.80, 0.84), (0.90, 0.60),
          (0.95, 0.58), (1.0, 0.70))
AMPHORA = ((0, 0.22), (0.05, 0.34), (0.25, 0.80), (0.48, 1.0), (0.64, 0.84), (0.74, 0.44),
           (0.92, 0.38), (0.97, 0.52), (1.0, 0.54))
JUG = ((0, 0.55), (0.12, 0.80), (0.38, 1.0), (0.60, 0.84), (0.76, 0.46), (0.92, 0.44), (1.0, 0.62))
HYDRIA = ((0, 0.40), (0.06, 0.46), (0.30, 0.86), (0.52, 1.0), (0.66, 0.90), (0.76, 0.46),
          (0.90, 0.40), (0.96, 0.62), (1.0, 0.66))
BOWL = ((0, 0.40), (0.3, 0.66), (0.75, 0.94), (1.0, 1.0))


def pithos(pic: Picture, cx: float, base: float, tall: float, *seed: object,
           colors: Ramp = TERRACOTTA, lean: float = 0.0, **more) -> None:
    """A big storage jar with rope bands of clay pressed around it."""
    wide = tall * 0.40
    vessel(pic, cx, base, scaled(PITHOS, tall, wide), colors, "pithos", *seed, lean=lean,
           bands=((tall * 0.70, tall * 0.76, "line", tuple(int(c * 0.86) for c in colors.dark)),
                  (tall * 0.52, tall * 0.64, "wave", tuple(int(c * 0.9) for c in colors.dark)),
                  (tall * 0.42, tall * 0.47, "line", tuple(int(c * 0.86) for c in colors.dark))),
           **more)


def amphora(pic: Picture, cx: float, base: float, tall: float, *seed: object,
            colors: Ramp = TERRACOTTA, lean: float = 0.0, painted: bool = True, **more) -> None:
    """A slender transport or table amphora with two handles."""
    wide = tall * 0.32
    bands = ((tall * 0.18, tall * 0.23, "line", SLIP), (tall * 0.26, tall * 0.29, "line", SLIP),
             (tall * 0.46, tall * 0.50, "line", SLIP), (tall * 0.52, tall * 0.63, "wave", SLIP),
             (tall * 0.80, tall * 1.0, "line", SLIP)) if painted else ()
    vessel(pic, cx, base, scaled(AMPHORA, tall, wide), colors, "amphora", *seed, lean=lean,
           bands=bands, handles=((-1, tall * 0.62, tall * 0.90, 1.6),
                                 (1, tall * 0.62, tall * 0.90, 1.6)), **more)


def jug(pic: Picture, cx: float, base: float, tall: float, *seed: object,
        colors: Ramp = BUFF, side: int = 1, **more) -> None:
    """A round-bellied water jug with one handle."""
    wide = tall * 0.40
    vessel(pic, cx, base, scaled(JUG, tall, wide), colors, "jug", *seed,
           bands=((tall * 0.44, tall * 0.50, "line", SLIP),
                  (tall * 0.54, tall * 0.58, "line", SLIP)),
           handles=((side, tall * 0.50, tall * 0.92, 2.4),), **more)


def hydria(pic: Picture, cx: float, base: float, tall: float, *seed: object,
           colors: Ramp = TERRACOTTA, **more) -> None:
    """The water jar carried on the head: two short handles to lift it, one behind to pour."""
    wide = tall * 0.39
    vessel(pic, cx, base, scaled(HYDRIA, tall, wide), colors, "hydria", *seed,
           bands=((tall * 0.20, tall * 0.25, "line", SLIP),
                  (tall * 0.42, tall * 0.46, "line", SLIP),
                  (tall * 0.49, tall * 0.61, "tongues", SLIP),
                  (tall * 0.84, tall * 1.0, "line", SLIP)),
           handles=((-1, tall * 0.44, tall * 0.60, 1.8), (1, tall * 0.44, tall * 0.60, 1.8)),
           **more)
