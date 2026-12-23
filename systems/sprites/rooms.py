"""Painted rooms: floors, back walls and the cut edge of a house without its roof.

Everything is on the single pixel grid (see ``paint``) and painted for a whole room at once,
so nothing repeats from tile to tile. ``systems/interior.py`` puts the parts together and
lights them. A new kind of room is a painter in ``FLOORS`` or ``WALLS``.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from systems.sprites.joinery import beam
from systems.sprites.paint import (
    Array, Picture, Shape, fractal, grid, grow, light, mix, noise, rng, speckle,
    tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.tiles import (
    CLAY_ID, MARBLE_ID, PLANK_ID, PLASTER_WALL_ID, TEMPLE_WALL_ID,
)

# By the light of a door and a fire: warmer and deeper than the same things outside
FLOOR_CLAY = Ramp((96, 66, 54), (130, 94, 72), (160, 122, 92), (186, 148, 112), (212, 180, 140))
FLOOR_WOOD = Ramp((56, 38, 36), (88, 62, 50), (124, 90, 66), (154, 118, 86), (186, 152, 114))
FLOOR_MARBLE = Ramp((104, 96, 104), (142, 132, 132), (178, 166, 156), (204, 193, 176),
                    (228, 219, 200))
LIME = Ramp((132, 112, 100), (170, 148, 126), (202, 182, 154), (222, 206, 178), (238, 226, 202))
BRICK = Ramp((82, 56, 46), (116, 82, 62), (148, 110, 82), (174, 136, 102), (198, 164, 126))
MADDER = Ramp((74, 40, 38), (102, 56, 48), (130, 76, 60), (152, 96, 74), (178, 122, 96))
ASHLAR = Ramp((108, 100, 104), (146, 136, 134), (182, 170, 158), (208, 197, 180), (232, 223, 206))
AZURE = Ramp((26, 34, 62), (38, 54, 90), (56, 78, 118), (80, 106, 142), (120, 146, 172))
GILT = Ramp((104, 70, 40), (146, 104, 54), (186, 142, 74), (214, 176, 104), (238, 210, 148))
CUT_EDGE = Ramp((46, 34, 32), (66, 50, 44), (88, 70, 58), (114, 94, 76), (148, 126, 102))

DADO = 27                       # px: height of the painted foot of a house wall
SLAB = (40, 52)                 # marble floor slabs, tall and wide
KEY = ("#######.", "#.....#.", "#.###.#.", "#...#.#.", "#####.##")       # Greek key, per 8 px


# ── Floors ───────────────────────────────────────────────────────────────────

def clay_floor(where: Array, seed: str) -> Array:
    """Beaten clay, swept every morning: worn pale where people walk, cracked at the sides."""
    shape = where.shape
    inner = np.clip(_inside(where, 60) / 46, 0, 1)
    dips = (1.6 - 0.7 * inner) * fractal(shape, (12, 19), "dips", seed) * 2.2
    patches = fractal(shape, 44, "patches", seed) - 0.5
    value = light(dips) - 0.3 + 0.16 * inner + 0.3 * patches
    color = tones(value, FLOOR_CLAY, speckle(shape, "dust", seed, stretch=(1, 2)), 0.045, steps=13)
    dice = rng("clay", seed)
    for _ in range(where.sum() // 60000):                               # hairline cracks
        color = _crack(color, where, dice, FLOOR_CLAY.dark, 0.6)
    for _ in range(where.sum() // 2600):                                # straw from the beds
        x, y = dice.random() * shape[1], dice.random() * shape[0]
        lean, length = dice.random() * np.pi, 2 + 4 * dice.random()
        end = (x + np.cos(lean) * length, y + np.sin(lean) * length * 0.6)
        _line(color, (x, y), end, FLOOR_CLAY.glow, 0.75)
    return color


def plank_floor(where: Array, seed: str) -> Array:
    """Broad old boards (upper rooms, ships, the inn)."""
    shape = where.shape
    dice = rng("planks", seed)
    pic = Picture(shape[1], shape[0])
    y = 0
    while y < shape[0]:
        height = int(dice.integers(9, 13))
        x = -int(dice.integers(0, 90))
        while x < shape[1]:
            length = int(dice.integers(80, 170))
            beam(pic, x, y, length, height, "board", seed, colors=FLOOR_WOOD,
                 bright=0.12 * (dice.random() - 0.5))
            x += length
        y += height
    return pic.color


def marble_floor(where: Array, seed: str) -> Array:
    """Slabs of marble, dull where people walk, framed by an inlaid border along the walls."""
    shape = where.shape
    y, x = grid(shape)
    dice = rng("marble", seed)
    tall, wide = SLAB
    row = (y // tall).astype(int)
    shift = dice.random(row.max() + 1) * wide
    column = ((x + shift[row]) // wide).astype(int)
    across, down = (x + shift[row]) % wide, y % tall
    character = dice.random((row.max() + 1, column.max() + 1, 2))[row, column]
    clouds = fractal(shape, (16, 26), "clouds", seed)
    value = 0.5 + 0.17 * (character[..., 0] - 0.5) + 0.3 * (clouds - 0.5)
    # Veins: streaks that run slantwise through a slab and change with the next one
    lean = np.where(character[..., 1] > 0.5, 0.55, -0.4)
    drift = 26 * fractal(shape, 26, "drift", seed) + 90 * character[..., 0]
    streak = np.abs((x + lean * y * 1.6 + drift) % 47 - 23)
    fading = fractal(shape, 17, "veins", seed) > 0.54
    value -= fading * (0.075 * (streak < 0.7) + 0.035 * (streak < 2.2))
    rim = np.minimum(np.minimum(across, wide - across), np.minimum(down, tall - down))
    chipped = noise(shape, 4, "chips", seed)
    value = np.where(rim < 1, 0.16 + 0.2 * chipped, value)
    value += 0.08 * ((rim >= 1) & (rim < 2) & ((across < 2) | (down < 2)))
    color = tones(value, FLOOR_MARBLE, speckle(shape, "grain", seed), 0.03, steps=14)
    color = mix(color, FLOOR_CLAY.light, 0.08 * (character[..., 1] > 0.7))
    inside = _inside(_without_doors(where), 30)
    for near, far, ramp in ((15, 21, AZURE), (23, 25, GILT)):
        band = (inside >= near) & (inside < far) & (rim >= 1)
        worn = fractal(shape, 7, "inlay", seed) > 0.68
        color = np.where((band & ~worn)[..., None],
                         tones(0.45 + 0.5 * (clouds - 0.5), ramp, speckle(shape, "inlay", seed),
                               0.05), color)
    return color


# ── Walls ────────────────────────────────────────────────────────────────────

def plaster_wall(shape: Shape, seed: str) -> Array:
    """The back wall of a house: lime plaster over mud brick, a red foot, a beam on top."""
    height, width = shape
    pic = Picture(width, height)
    y, x = grid(shape)
    trowel = fractal(shape, (7, 20), "trowel", seed)
    stains = fractal(shape, 42, "stains", seed) - 0.5
    value = light(2.4 * trowel) - 0.12 + 0.3 * stains
    grain = speckle(shape, "lime", seed, stretch=(1, 2))
    everywhere = np.ones(shape, bool)
    pic.paint(everywhere, tones(value, LIME, grain, 0.04, steps=13))

    foot = height - DADO + 1.4 * (noise(shape, (99, 13), "dado", seed) - 0.5)
    dado = y > foot
    pic.paint(dado, tones(value - 0.06, MADDER, grain, 0.05, steps=12))
    rubbed = fractal(shape, (8, 12), "rubbed", seed) + 0.25 * (y > height - 9)
    pic.paint(dado & (rubbed > 0.74), tones(value - 0.05, LIME, grain, 0.05), 0.7)
    pic.paint((y > foot - 5) & (y < foot - 3) & (rubbed < 0.66), MADDER.dark, 0.85)

    # Here and there the plaster has come off and shows the bricks it covers
    gone = fractal(shape, (22, 34), "gone", seed, octaves=2)
    gone = (gone > np.quantile(gone[12:], 0.986)) & (y > 12)
    bricks = _courses(shape, [9] * (height // 9 + 1), 21, seed, BRICK, joint=0.3, bright=-0.04)
    pic.paint(gone, bricks)
    pic.shade(gone & ~np.roll(gone, (2, 2), (0, 1)), 0.5)              # the plaster is thick
    pic.paint(grow(gone) & ~gone & np.roll(gone, (-1, -1), (0, 1)), LIME.glow, 0.6)
    dice = rng("wall", seed)
    for _ in range(width // 200 + 1):
        pic.color = _crack(pic.color, everywhere, dice, LIME.deep, 0.55, steep=True)

    pic.shade(everywhere, 0.42 * np.clip(1 - (y - 8) / 34, 0, 1) ** 1.5)     # under the roof
    pic.shade(everywhere, 0.3 * np.clip(1 - (height - y) / 7, 0, 1))
    beam(pic, -8, 0, width + 16, 9, "plate", seed, bright=-0.16)
    pic.shade((y >= 9) & (y < 12), 0.4)
    return pic.color


def temple_wall(shape: Shape, seed: str) -> Array:
    """The back wall of a temple: tall slabs at the foot, courses of marble, a painted band."""
    height, width = shape
    base, band = round(height * 0.34), 21
    count = max(1, round((height - base - band) / 15))
    courses = [(height - base - band) / count] * count
    color = _courses(shape, [base, *courses, band], 58, seed, ASHLAR, joint=0.55)
    pic = Picture(width, height)
    everywhere = np.ones(shape, bool)
    pic.paint(everywhere, color)
    y, x = grid(shape)
    grain = speckle(shape, "paint", seed)
    worn = fractal(shape, (6, 10), "worn", seed)
    painted = (y < band) & (worn < 0.72)
    pic.paint(painted, tones(0.42 + 0.4 * (worn - 0.5), AZURE, grain, 0.05))
    key = np.array([[cell == "#" for cell in row] for row in KEY]).repeat(2, 0).repeat(2, 1)
    strip = np.zeros(shape, bool)
    strip[5:15] = np.tile(key, (1, width // key.shape[1] + 1))[:, :width]
    gilt = tones(0.6 + 0.5 * (worn - 0.5), GILT, grain, 0.06)
    pic.paint(strip & painted, gilt)
    pic.paint(((y < 2) | (y > band - 2)) & (y < band + 1), gilt)
    skirt = y > height - 7
    pic.paint(skirt, tones(0.42 + 0.5 * (worn - 0.5), MADDER, grain, 0.05))
    pic.paint((y > height - 9) & ~skirt, gilt)
    pic.shade(everywhere, 0.34 * np.clip(1 - y / 40, 0, 1) ** 1.4)
    pic.shade((y >= band) & (y < band + 3), 0.3)
    pic.shade(everywhere, 0.3 * np.clip(1 - (height - y) / 6, 0, 1))
    return pic.color


def cut_edge(shape: Shape, seed: str) -> Array:
    """The top of a wall whose roof is taken away: rubble and clay between two skins."""
    rough = fractal(shape, (5, 7), "core", seed)
    value = light(2.6 * rough) - 0.24 + 0.3 * (fractal(shape, 30, "edge", seed) - 0.5)
    return tones(value, CUT_EDGE, speckle(shape, "cut", seed), 0.05, steps=11)


FLOORS: dict[int, Callable[[Array, str], Array]] = {
    CLAY_ID: clay_floor, PLANK_ID: plank_floor, MARBLE_ID: marble_floor}
WALLS: dict[int, Callable[[Shape, str], Array]] = {
    PLASTER_WALL_ID: plaster_wall, TEMPLE_WALL_ID: temple_wall}


# ── Building blocks ──────────────────────────────────────────────────────────

def _inside(where: Array, reach: int) -> Array:
    """How many px each floor pixel lies away from the walls, up to ``reach`` (doors count)."""
    depth = np.zeros(where.shape)
    left = where.copy()
    for _ in range(reach):
        depth += left
        left = left & ~grow(~left, corners=True)
    return depth


def _without_doors(where: Array, width: int = 20) -> Array:
    """The floor without its narrow parts (openings in a wall, up to 2 × ``width`` px)."""
    return grow(_inside(where, width) >= width, width, corners=True) & where


def _courses(shape: Shape, heights: list[float], width: float, seed: str, colors: Ramp,
             joint: float, bright: float = 0.0) -> Array:
    """Squared blocks in level courses from the foot up, every joint a little different."""
    dice = rng("ashlar", seed, width)
    y, x = grid(shape)
    value = np.full(shape, 0.5)
    bottom = float(shape[0])
    clouds = fractal(shape, (9, 15), "block clouds", seed) - 0.5
    for height in heights:
        here = (y <= bottom) & (y > bottom - height)
        cuts = np.cumsum(width * (0.8 + 0.4 * dice.random(int(shape[1] / width) + 4)))
        cuts -= width * (0.3 + dice.random())
        block = np.searchsorted(cuts, x)
        edges = np.concatenate(([-width], cuts, [cuts[-1] + width]))
        across = np.minimum(x - edges[block], edges[block + 1] - x)
        down, up = y - (bottom - height), bottom - y
        tone = 0.5 + 0.16 * (dice.random(len(cuts) + 1)[block] - 0.5) + 0.26 * clouds
        tone += 0.09 * ((down < 2) | (x - edges[block] < 2))            # lit upper edge
        tone -= 0.12 * (up < 2)
        tone = np.where(np.minimum(across, down) < 1, 0.5 - joint * (0.7 + clouds), tone)
        value = np.where(here, tone, value)
        bottom -= height
    return tones(value + bright, colors, speckle(shape, "block grain", seed), 0.035, steps=13)


def _line(color: Array, start: tuple[float, float], end: tuple[float, float],
          tone: tuple[int, int, int], opacity: float) -> None:
    """A thin line laid over a picture in place, clipped at its edges."""
    steps = int(max(abs(end[0] - start[0]), abs(end[1] - start[1]))) + 2
    xs = np.linspace(start[0], end[0], steps).astype(int)
    ys = np.linspace(start[1], end[1], steps).astype(int)
    fits = (xs >= 0) & (xs < color.shape[1]) & (ys >= 0) & (ys < color.shape[0])
    xs, ys = xs[fits], ys[fits]
    color[ys, xs] = color[ys, xs] * (1 - opacity) + np.array(tone) * opacity


def _crack(color: Array, where: Array, dice: np.random.Generator, tone: tuple[int, int, int],
           opacity: float, steep: bool = False) -> Array:
    """A crack that wanders off from some spot, forking once."""
    spots = np.argwhere(where)
    y, x = spots[dice.integers(len(spots))]
    lean = (np.pi / 2 if steep else 0) + (dice.random() - 0.5) * 1.2
    for _ in range(2):
        px, py, angle = float(x), float(y), lean
        for _ in range(int(dice.integers(4, 9))):
            angle += (dice.random() - 0.5) * 0.9
            nx, ny = px + np.cos(angle) * 5, py + np.sin(angle) * 4
            _line(color, (px, py), (nx, ny), tone, opacity)
            px, py = nx, ny
        lean += 0.8
    return color
