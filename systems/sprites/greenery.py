"""Plants that grow on walls and houses: grass on a ledge, capers in the joints, a grape vine.

Everything here is on the single pixel grid (see ``paint``). Leaves are small hand-drawn
stamps laid over each other from back to front, each in the light of its clump.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import numpy as np

from systems.sprites.paint import Picture, rng
from systems.sprites.palette import Ramp

GRASS = Ramp((54, 66, 42), (80, 92, 50), (110, 120, 62), (142, 148, 80), (180, 180, 112))
STRAW = Ramp((88, 78, 48), (122, 110, 62), (152, 140, 80), (180, 166, 102), (206, 194, 134))
CAPER = Ramp((48, 58, 44), (70, 84, 56), (98, 112, 70), (130, 142, 92), (170, 176, 126))
VINE = Ramp((46, 56, 38), (70, 84, 46), (100, 114, 58), (136, 146, 76), (178, 182, 110))
GRAPE = Ramp((44, 26, 48), (74, 40, 72), (108, 62, 96), (150, 104, 132), (204, 172, 190))
STEM = Ramp((54, 38, 36), (88, 62, 50), (124, 94, 70), (160, 128, 96), (192, 164, 126))

# Leaf shapes: a brightness step per pixel, '.' is empty
_STEPS = {"a": 0.20, "b": 0.06, "c": -0.10, "d": -0.24}
ROUND_LEAF = (".ab.", "abbc", "bbcd", ".cd.")
SMALL_LEAF = ("ab.", "bbc", ".cd")
TINY_LEAF = ("ab", "cd")
VINE_LEAF = (".a..b..", "aab.bb.", "abbabbc", ".bbabcc", "bbcbcc.", ".bccd..", "...d...")
VINE_LEAF_SMALL = ("a.b..", "abbbc", ".bacc", "bbccd", "..d..")

Spot = tuple[float, float, float]       # x, y, brightness 0 to 1


def dot(pic: Picture, x: float, y: float, color: Sequence[float]) -> None:
    """One pixel, if it is on the picture."""
    x, y = int(x), int(y)
    if 0 <= y < pic.shape[0] and 0 <= x < pic.shape[1]:
        pic.color[y, x] = color
        pic.alpha[y, x] = 1.0


def ramp_color(colors: Ramp, value: float) -> tuple[float, ...]:
    """The tone of a ramp at a brightness 0 to 1, between its steps."""
    place = min(max(value, 0.0), 1.0) * (len(colors) - 1)
    low = min(int(place), len(colors) - 2)
    share = place - low
    return tuple(a + (b - a) * share for a, b in zip(colors[low], colors[low + 1]))


def grass_tuft(pic: Picture, x: float, y: float, size: float, *seed: object,
               colors: Ramp = GRASS, blades: int = 7, droop: float = 0.0) -> None:
    """Blades fanning out from one root; ``droop`` makes the tips hang back over an edge."""
    dice = rng("tuft", x, y, *seed)
    for blade in range(blades):
        lean = (blade + 0.5) / blades * 2 - 1 + (dice.random() - 0.5) * 0.5
        length = max(2, int(size * (0.65 + 0.5 * dice.random()) * (1 - 0.25 * abs(lean))))
        bright = 0.34 + 0.32 * dice.random() - 0.12 * lean
        for step in range(length):
            along = (step + 1) / length
            height = step * (1 - 0.35 * abs(lean)) - droop * length * along ** 3
            dot(pic, round(x + lean * size * 0.62 * along ** 1.5), round(y - height),
                ramp_color(colors, bright - 0.22 + 0.42 * along))


def leaves(pic: Picture, spots: Iterable[Spot], shapes: Sequence[Sequence[str]], colors: Ramp,
           *seed: object, shade: float = 0.4) -> None:
    """Lay leaves over each other, each with a thin shadow on what is below it."""
    dice = rng("leaves", *seed)
    height, width = pic.shape
    for x, y, bright in spots:
        rows = shapes[int(dice.integers(len(shapes)))]
        flip = dice.random() < 0.5
        left, top = round(x) - len(rows[0]) // 2, round(y) - len(rows) // 2
        pixels = [(left + (len(row) - 1 - i if flip else i), top + j, mark)
                  for j, row in enumerate(rows) for i, mark in enumerate(row) if mark != "."]
        for px, py, _ in pixels:
            if 0 <= px + 1 < width and 0 <= py + 1 < height and pic.alpha[py + 1, px + 1]:
                pic.color[py + 1, px + 1] *= 1 - shade
                pic.color[py + 1, px + 1] += np.array((26, 24, 40)) * shade
        for px, py, mark in pixels:
            dot(pic, px, py, ramp_color(colors, bright + _STEPS[mark]))


def clump(cx: float, cy: float, rx: float, ry: float, count: int, *seed: object) -> list[Spot]:
    """Places for the leaves of one clump, back to front, bright towards the sun."""
    dice = rng("clump", cx, cy, *seed)
    spots = []
    for _ in range(count):
        angle, reach = dice.random() * 2 * np.pi, dice.random() ** 0.5
        dx, dy = np.cos(angle) * reach, np.sin(angle) * reach
        spots.append((cx + dx * rx, cy + dy * ry,
                      0.42 - 0.18 * dx - 0.22 * dy + 0.12 * (dice.random() - 0.5)))
    return sorted(spots, key=lambda spot: spot[1] + 3 * spot[2])


def caper(pic: Picture, x: float, y: float, size: float, *seed: object) -> None:
    """A caper bush rooted in a joint: arching stems of round dusty leaves that hang down."""
    dice = rng("caper", x, y, *seed)
    spots = []
    stems = int(5 + size / 3)
    for stem in range(stems):
        lean = ((stem + 0.5) / stems * 2 - 1) * size * (0.9 + 0.4 * dice.random())
        drop = size * (0.35 + 0.75 * dice.random()) * (1.15 - 0.5 * abs(lean) / size)
        pieces = int(size * 0.9)
        for step in range(pieces):
            along = (step + 1) / pieces
            px, py = x + lean * along, y + drop * along ** 1.8 - 2.2 * np.sin(np.pi * along)
            dot(pic, round(px), round(py), ramp_color(STEM, 0.3))
            if (step + stem) % 2 == 0:
                spots.append((px, py, 0.46 - 0.16 * lean / size - 0.12 * along
                              + 0.16 * (dice.random() - 0.5)))
    leaves(pic, sorted(spots, key=lambda spot: spot[1] + 5 * spot[2]),
           (SMALL_LEAF, TINY_LEAF, SMALL_LEAF, ROUND_LEAF), CAPER, "caper", x, y, *seed)
    fx, fy, _ = spots[int(dice.integers(len(spots)))]           # one flower: pale, long stamens
    for dx, dy, color in ((0, 0, (232, 220, 214)), (1, 0, (214, 194, 200)), (0, 1, (206, 186, 190)),
                          (1, -1, (178, 128, 156))):
        dot(pic, round(fx) + dx, round(fy) + dy, color)


def grapes(pic: Picture, x: int, y: int, *seed: object, colors: Ramp = GRAPE) -> None:
    """A hanging bunch, wide at the top, each berry with its glint."""
    dice = rng("grapes", x, y, *seed)
    for row, berries in enumerate((3, 3, 2, 1)):
        for berry in range(berries):
            bx = x + berry * 2 - berries + (row % 2)
            by = y + row * 2
            bright = 0.5 - 0.09 * berry - 0.05 * row + 0.1 * dice.random()
            for dx, dy, step in ((0, 0, 0.26), (1, 0, 0), (0, 1, -0.05), (1, 1, -0.24)):
                dot(pic, bx + dx, by + dy, ramp_color(colors, bright + step))
