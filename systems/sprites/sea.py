"""The edge of the sea: a beach that runs out of the grass, and calm water in a few frames.

Everything follows one field, ``depth``: how many px a spot lies inside the water (negative on
land). The beach is painted once with the ground, and goes on under the water as its bed. The
water is a short loop of pictures (:func:`paint_water`): every pixel has a place in the swell
(``phase``), so a new frame only looks its light up again, which is quick.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from systems.sprites.paint import (
    SHADOW_TINT, Array, Picture, Shape, enlarge, fractal, grid, grow, light, mix,
    noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.plants import block, paint_rock

SAND = Ramp((120, 98, 78), (160, 135, 104), (194, 170, 132), (215, 195, 158), (232, 217, 184))
WET_SAND = Ramp((82, 70, 64), (108, 93, 80), (134, 117, 97), (158, 142, 119), (190, 178, 154))
WRACK = Ramp((58, 48, 44), (80, 66, 54), (106, 88, 68), (136, 114, 86), (168, 146, 112))
PEBBLES = (Ramp((86, 80, 82), (118, 111, 108), (150, 142, 134), (178, 170, 158), (206, 198, 184)),
           Ramp((120, 110, 99), (158, 148, 136), (194, 184, 168), (218, 210, 194), (238, 232, 216)),
           Ramp((92, 66, 56), (130, 96, 76), (164, 126, 98), (192, 156, 124), (216, 186, 154)),
           Ramp((64, 60, 66), (88, 84, 88), (114, 109, 110), (142, 136, 133), (170, 164, 158)))
ALGAE = (74, 78, 56)

# The water over px of depth: clear over sand, turquoise, then the blue-green of the open sea
WATER = ((0, (166, 188, 158)), (24, (138, 178, 154)), (54, (104, 156, 143)), (96, (76, 130, 128)),
         (156, (60, 109, 114)), (236, (52, 94, 104)), (340, (48, 84, 97)))
CLEARNESS = ((0, 0.20), (14, 0.42), (50, 0.74), (110, 0.94), (150, 1.0))    # how much hides the bed
SEAGRASS = (48, 76, 72)
FOAM = (238, 234, 218)
SKY_LIGHT = (176, 206, 192)             # what a crest reflects,
GLINT = (246, 238, 208)                 # and where it catches the sun itself
TROUGH = (34, 62, 76)

BEACH = 84                              # px of sand between grass and water, on average
SHORE_SWING = 15                        # how far noise bends the shoreline, px
WET = 10                                # px of sand the water reaches again and again
WRACK_LINE = 21                         # px above the water where the last storm left its weed
SWASH = 3.4                             # how far the water's edge creeps in and out, px
ROCK_REACH = 12                         # px around a rock where the water knows it is there
FAR = 999.0
SWELL = 13                              # px from one ripple to the next
COARSE = 4
FRAMES = 10
FRAME_MS = 270

MID, DARK, LIGHT, SPARK = range(4)      # how the light falls on a bit of water

Rock = tuple[float, float, float]       # x, y of its middle and its half width, px


@dataclass
class Sea:
    """The sea of a map, in the window ``[top:, left:]`` of it that sea and beach need."""

    left: int
    top: int
    depth: Array
    rocks: list[Rock] = field(default_factory=list)

    @property
    def window(self) -> tuple[slice, slice]:
        height, width = self.depth.shape
        return slice(self.top, self.top + height), slice(self.left, self.left + width)


def _broad(shape: Shape, cell: float | tuple[float, float], *seed: object) -> Array:
    """:func:`fractal` for wide hills: measured every few px only, which is much quicker."""
    tall, wide = cell if isinstance(cell, tuple) else (cell, cell)
    small = (shape[0] // COARSE + 2, shape[1] // COARSE + 2)
    return enlarge(fractal(small, (tall / COARSE, wide / COARSE), *seed), COARSE, shape)


def bend_shore(depth: Array, seed: str) -> Array:
    """Give a drawn shoreline its small bays and tongues."""
    shape = depth.shape
    swing = 0.75 * (_broad(shape, 46, "shore", seed) - 0.5) \
        + 0.25 * (noise(shape, 9, "shore edge", seed) - 0.5)
    return depth + swing * 2 * SHORE_SWING


# ── The beach ────────────────────────────────────────────────────────────────

def paint_beach(depth: Array, seed: str) -> tuple[Array, Array]:
    """The sand with its pebbles and weed, and how far (px) inside the sand every spot lies."""
    shape = depth.shape
    land = -depth
    broad = BEACH * (0.5 + _broad(shape, 100, "broad", seed))
    inside = broad - land + 14 * (_broad(shape, 24, "dunes", seed) - 0.5)
    dips = 2.6 * fractal(shape, (13, 9), "sand", seed) + 0.7 * noise(shape, 3, "grit", seed)
    hills = _broad(shape, 44, "sand hills", seed) - 0.5
    grain = speckle(shape, "sand", seed)
    brightness = light(dips) - 0.16 + 0.34 * hills
    color = tones(brightness, SAND, grain, 0.05, steps=13)

    # Where the water comes and goes the sand is dark, with a paler rim that dries already
    reach = WET + 7 * (noise(shape, 22, "wet", seed) - 0.5)
    wet = tones(brightness + 0.02, WET_SAND, grain, 0.03, steps=13)
    share = np.where(land < reach, 1.0, np.where(land < reach + 4, 0.45, 0))
    color = mix(color, wet, share * np.where(land > -7, 1.0, 0.25))

    patches = np.clip((_broad(shape, 38, "shingle", seed) - 0.37) * 5, 0, 1)
    berm = np.exp(-((land - 36) / 13) ** 2)
    edge = np.exp(-((land - 2) / 13) ** 2)
    color = _pebbles(color, np.clip(0.06 + (0.95 * berm + 0.85 * edge + 0.16) * patches, 0, 0.95)
                     * (inside > 8), land, seed)
    return _wrack(color, land, inside, seed), inside


def _pebbles(ground: Array, density: Array, land: Array, seed: str, cell: int = 6) -> Array:
    """Small round stones pressed into the sand, each with its own color and a lit side."""
    shape = density.shape
    rows, columns = shape[0] // cell + 3, shape[1] // cell + 3
    dice = rng("pebbles", seed)
    center_y = (np.arange(rows)[:, None] - 1 + 0.2 + 0.6 * dice.random((rows, columns))) * cell
    center_x = (np.arange(columns)[None, :] - 1 + 0.2 + 0.6 * dice.random((rows, columns))) * cell
    size = 1.3 + 2.7 * dice.random((rows, columns)) ** 2.2
    there = density[np.clip(center_y.astype(int), 0, shape[0] - 1),
                    np.clip(center_x.astype(int), 0, shape[1] - 1)] > dice.random((rows, columns))
    kind = dice.choice(len(PEBBLES), (rows, columns), p=(0.42, 0.22, 0.22, 0.14))
    height, shadow = np.zeros(shape), np.zeros(shape, bool)
    owner = np.zeros(shape, np.int8)
    reach = int(size.max()) + 2
    dy, dx = np.mgrid[-reach:reach + 1, -reach:reach + 1]
    for row, column in zip(*np.nonzero(there)):
        cy, cx, radius = center_y[row, column], center_x[row, column], size[row, column]
        top, left = int(cy) - reach, int(cx) - reach
        if min(top, left) < 0 or top + len(dy) > shape[0] or left + len(dx) > shape[1]:
            continue
        here = np.s_[top:top + len(dy), left:left + len(dx)]
        from_y, from_x = dy + 0.5 - cy % 1, dx + 0.5 - cx % 1
        bulge = 1 - np.sqrt((from_y * 1.25) ** 2 + from_x ** 2) / radius
        higher = bulge > height[here]
        height[here][higher] = bulge[higher]
        owner[here][higher] = kind[row, column]
        if radius > 1.4:
            shadow[here] |= ((from_y - 1) * 1.25) ** 2 + (from_x - 1) ** 2 < radius ** 2
    stones = height > 0.05
    lit = light(np.sqrt(height) * 2.4) - 0.1
    ground = mix(ground, (74, 58, 56), np.where(shadow & ~stones, 0.34, 0))
    for index, colors in enumerate(PEBBLES):
        here = stones & (owner == index)
        ground[here] = tones(lit[here], colors)
    return mix(ground, (70, 68, 70), np.where(stones & (land < WET), 0.26, 0))


def _wrack(ground: Array, land: Array, inside: Array, seed: str) -> Array:
    """The line of dry seagrass along the last high water: thin here, a thick mat there."""
    shape = land.shape
    line = WRACK_LINE + 18 * (_broad(shape, 60, "wrack", seed) - 0.5)
    mats = np.clip((_broad(shape, 22, "mats", seed) - 0.45) * 5, 0, 1)
    off = land - line
    tufts = 0.6 * noise(shape, 4, "tufts", seed) + 0.4 * noise(shape, 2.2, "strands", seed)
    body = (tufts - 0.44) * 13 * mats - np.abs(off) * (0.7 - 0.36 * mats)
    leaves = speckle(shape, "leaves", seed, stretch=(4, 1)) * 0.5 \
        + speckle(shape, "leaves across", seed, stretch=(1, 4)) * 0.5
    loose = (np.abs(off - 1) < 3 + 8 * mats) & (leaves > 0.60 - 0.16 * mats)    # single leaves
    weed = ((body > 0) | loose) & (inside > 6)
    height = np.where(body > 0, np.sqrt(np.clip(body, 0, 9)) * 0.7 + 1.5 * tufts, 0)
    below = np.zeros(shape, bool)
    below[2:, 1:] = (weed & (body > 0.8))[:-2, :-1]
    ground = mix(ground, (84, 64, 58), np.where(below & ~weed, 0.34, 0))
    return np.where(weed[..., None], tones(light(height) - 0.26, WRACK, leaves, 0.24), ground)


# ── The water ────────────────────────────────────────────────────────────────

def paint_water(sea: Sea, bed: Array, shade: Array, seed: str) -> list[Array]:
    """The water in ``FRAMES`` pictures of packed RGBA pixels, clear where the beach stays dry.

    ``bed`` is the ground of the sea's window and ``shade`` how deep it lies in shadow.
    """
    depth, shape = sea.depth, sea.depth.shape
    rocks, away = _rocks(shape, sea.rocks, seed)
    water = np.flatnonzero(depth > -SWASH - 1)
    still = _still_water(depth, away, bed, seed)
    still = still.reshape(-1, 3)[water]
    still *= 1 - 0.8 * shade.ravel()[water][:, None] * (1 - np.array(SHADOW_TINT))
    looks = np.stack([_packed(still * (1 - share) + np.array(tone) * share) for tone, share in
                      ((TROUGH, 0), (TROUGH, 0.17), (SKY_LIGHT, 0.27), (GLINT, 0.72))])
    phase, strength = (field.ravel()[water] for field in _swell(depth, seed))
    phase = phase.astype(np.intp)

    edge = np.flatnonzero((np.minimum(depth, away) < 34).ravel()[water])
    surf = _Surf(depth, away, water[edge], seed)
    stones = np.flatnonzero((away < 0) & (depth > 0))
    stone_colors = _packed(rocks).ravel()[stones]
    order = np.arange(len(water))
    pictures = []
    for frame in range(FRAMES):
        time = frame / FRAMES
        level = np.roll(_LIGHT, round(time * 256), axis=1)[strength, phase]
        colors = looks[level, order]
        cover, foam = surf.at(time)
        colors[edge] = _foamy(colors[edge], cover, foam)
        picture = np.zeros(shape, np.uint32)
        picture.ravel()[water] = colors
        picture.ravel()[stones] = stone_colors
        pictures.append(picture)
    return pictures


def _packed(color: Array) -> Array:
    """Colors as one number per pixel (r, g, b, 255 in memory), so that they move quickly."""
    pixels = np.full((*color.shape[:-1], 4), 255, np.uint8)
    pixels[..., :3] = color
    return pixels.view(np.uint32)[..., 0]


def _foamy(colors: Array, cover: Array, foam: Array) -> Array:
    """Packed colors with foam on them, and see-through where no water covers them."""
    pixels = colors[:, None].view(np.uint8).astype(float)
    pixels[:, :3] += (np.array(FOAM) - pixels[:, :3]) * foam[:, None]
    pixels[:, 3] = 255 * cover
    return pixels.astype(np.uint8).view(np.uint32)[:, 0]


def _still_water(depth: Array, away: Array, bed: Array, seed: str) -> Array:
    """The colors of the sea without any light on it: sand, seagrass and the blue beyond."""
    shape = depth.shape
    swing = (_broad(shape, (48, 60), "deep", seed) - 0.5) * 1.1 \
        + (noise(shape, 15, "deep edge", seed) - 0.5) * 0.16
    felt = np.clip(depth * (1 + swing), 0, 340)
    steps = 0.5 * (noise(shape, (4, 9), "steps", seed) - 0.5)
    felt = np.round(felt / 13 + steps) * 13                         # in flat tones
    stops = [at for at, _ in WATER]
    color = np.stack([np.interp(felt, stops, [tone[i] for _, tone in WATER]) for i in range(3)],
                     axis=-1)
    meadow = _broad(shape, (44, 58), "seagrass", seed) \
        + 0.14 * (noise(shape, 13, "tongues", seed) - 0.5) \
        + 0.12 * (noise(shape, 4, "tufts", seed) - 0.5)
    grown = np.clip((depth - 40) / 24, 0, 1) * np.clip((330 - depth) / 170, 0, 1)
    thick = np.where(meadow > 0.55, 0.52, np.where(meadow > 0.52, 0.26, 0))
    color = mix(color, SEAGRASS, thick * grown)
    color = mix(color, SEAGRASS, np.where((away > 0) & (away < 5), 0.4,
                                          np.where((away > 0) & (away < 10), 0.2, 0)))
    clear, hides = zip(*CLEARNESS)
    return mix(bed, color, np.interp(depth, clear, hides))


def _swell(depth: Array, seed: str) -> tuple[Array, Array]:
    """Where in the swell every pixel is (0 to 255), and which row of ``_LIGHT`` it follows."""
    shape = depth.shape
    y, _ = grid(shape)
    phase = y / SWELL + 1.15 * noise(shape, (44, 52), "swell", seed) \
        + 0.17 * noise(shape, (9, 17), "ripple", seed)
    gust = noise(shape, (52, 90), "gust", seed)
    broken = 0.62 * noise(shape, (12, 24), "broken", seed) \
        + 0.38 * noise(shape, (4, 8), "bits", seed)
    crest = broken + 0.62 * (gust - 0.5)
    rows = np.select((crest > 0.82, crest > 0.71, crest > 0.61), (3, 2, 1), 0)
    # Over the sand the sun draws a net of light instead
    net = 2.6 * noise(shape, (13, 16), "net", seed) + 0.7 * noise(shape, (6, 7), "net 2", seed)
    woven = np.where(noise(shape, (19, 24), "woven", seed) > 0.36, 4, 0)
    sandy = depth + 26 * (noise(shape, 17, "sandy", seed) - 0.5) < 46
    phase = np.where(sandy, net, phase)
    rows = np.where(sandy, np.where(depth > 5, woven, 0), rows)
    return (phase % 1 * 256).astype(np.uint8), rows.astype(np.uint8)


def _light_table() -> Array:
    """What light falls on the water, by strength of the ripples and place in the swell."""
    table = np.full((5, 256), MID, np.uint8)
    table[1, 0:24] = LIGHT
    table[2, 0:34], table[2, 34:92] = LIGHT, DARK
    table[3, 0:24], table[3, 24:40], table[3, 40:104] = SPARK, LIGHT, DARK
    table[4, 0:34] = LIGHT
    return table


_LIGHT = _light_table()


class _Surf:
    """The moving edge of the water: a thin line of foam, and a last small wave behind it."""

    def __init__(self, depth: Array, away: Array, where: Array, seed: str) -> None:
        shape = depth.shape

        def pick(cell: float, name: str) -> Array:
            return noise(shape, cell, name, seed).ravel()[where]

        depth, away = depth.ravel()[where], away.ravel()[where]
        self._rock = away < depth                       # there it only laps up and down a little
        self._near = np.minimum(depth, away)
        self._late = 1.6 * pick(64, "late")             # the water doesn't come everywhere at once
        self._lace = pick(3.2, "lace")
        self._thick = pick(17, "thick")
        self._wave = 1.8 * pick(80, "wave")
        self._broken = pick(20, "wave broken")

    def at(self, time: float) -> tuple[Array, Array]:
        """How much water covers each pixel of the edge, and how much of it is foam."""
        reach = SWASH * np.sin(2 * np.pi * (time + self._late)) * np.where(self._rock, 0.25, 1)
        behind = self._near - reach                     # px behind the front of the water
        cover = np.where(self._rock | (behind > 0), 1.0, 0.0)
        wide = np.where(self._rock, 1.6 * self._thick, 0.8 + 2.4 * self._thick)
        foam = np.where((behind > 0) & (behind < wide), np.where(self._lace > 0.27, 0.92, 0.3), 0)
        lace = (behind > wide) & (behind < 2.4 * wide + 1.5) & (self._lace > 0.66)
        foam = np.where(lace, 0.5, foam)
        run = (time + self._wave) % 1                   # one small wave runs in and dies
        crest = np.abs(self._near - 27 + 19 * run)
        high = np.sin(np.pi * run) * np.clip((self._broken - 0.42) * 6, 0, 1) * ~self._rock
        foam = np.maximum(foam, np.where(crest < 1.3 * high, 0.5 * high, 0))
        return cover, foam


def _rocks(shape: Shape, rocks: Sequence[Rock], seed: str) -> tuple[Array, Array]:
    """Flat rocks that just look out of the water, and how far every pixel is from them."""
    color, away = np.zeros((*shape, 3)), np.full(shape, FAR)
    for index, (cx, cy, half) in enumerate(rocks):
        name = ("sea rock", index, seed)
        margin = half + ROCK_REACH
        top, left = max(0, int(cy - margin)), max(0, int(cx - margin))
        here = np.s_[top:max(0, int(cy + margin)), left:max(0, int(cx + margin))]
        part = away[here].shape
        if min(part) < 3:
            continue
        body = block(part, cx - left, cy - top, half, half * 0.62, rng(*name))
        body += 1.6 * (noise(part, 5, *name) - 0.5) * (body > 0)
        rock = Picture(part[1], part[0])
        paint_rock(rock, np.minimum(body, 0.62 * body + 2), name)
        dry = body > 2.4
        rock.paint(body < 5, ALGAE, 0.5)                    # weed grows as high as the water gets
        rock.shade(rock.mask & (body < 3.4), 0.34)
        gap = np.where(dry, -1.0, FAR)
        ring = dry
        for step in range(ROCK_REACH):
            wider = grow(ring)
            gap[wider & ~ring] = step + 0.5
            ring = wider
        nearer = gap < away[here]
        color[here] = np.where(nearer[..., None], rock.color, color[here])
        away[here] = np.minimum(away[here], gap)
    return color, away
