"""Painting at canvas size: height fields lit by one sun, noise textures, soft outlines.

The tools for everything drawn on the single pixel grid (see ``settings.TILE``). A sprite
is a :class:`Picture`: numpy arrays of color and coverage in canvas pixels. A shape is
painted by saying where it is (a mask), how it bulges (a height field) and what it is
made of (a :class:`~systems.sprites.palette.Ramp`); the light is the same for everyone::

    pic = Picture(48, 40)
    stone = dome(pic.shape, 24, 26, 20, 13, 9) + 2 * noise(pic.shape, 6, "stone")
    pic.paint(stone > 0.5, tones(light(stone), STONE, grain=speckle(pic.shape, "stone")))
    pic.outline()
    sprite = pic.surface()

Arrays are indexed ``[y, x]``; ``shape`` is always ``(height, width)``.
"""

from __future__ import annotations

import functools
import zlib
from collections.abc import Iterator, Sequence

import numpy as np
import pygame

from systems.sprites.palette import Ramp

Shape = tuple[int, int]
Array = np.ndarray

SUN = (-0.55, -0.62, 0.56)      # towards the light: from the top left, a little in front
SHADOW_REACH = (0.68, -0.36)    # where a px of height throws its shadow: right, behind
AMBIENT = 0.34                  # brightness of a face turned away from the sun
SHADOW_TINT = (0.56, 0.57, 0.68) # what is left of the light in a cast shadow (r, g, b)
TONE_STEPS = 9                  # brightness levels a ramp is painted in
SMALL = 40_000                  # px: pictures up to this size share their coordinates
BAND = 24_000                   # px that are worked on at once, so that they stay in the cache


def rng(*parts: object) -> np.random.Generator:
    """A deterministic generator, so a sprite looks the same every run."""
    return np.random.default_rng(zlib.crc32("|".join(map(str, parts)).encode()))


# ── Fields ───────────────────────────────────────────────────────────────────

def grid(shape: Shape) -> tuple[Array, Array]:
    """The (y, x) coordinates of every pixel's center. Shared, so read-only."""
    return _small_grid(tuple(shape)) if shape[0] * shape[1] <= SMALL else _grid(shape)


def _grid(shape: Shape) -> tuple[Array, Array]:
    return _part((slice(0, shape[0]), slice(0, shape[1])))


def _lines(shape: Shape) -> tuple[Array, Array]:
    """The y of every row and the x of every column: :func:`grid` for sums that broadcast."""
    return np.arange(shape[0])[:, None] + 0.5, np.arange(shape[1])[None, :] + 0.5


_small_grid = functools.lru_cache(maxsize=256)(_grid)       # sprites ask for the same few sizes


def noise(shape: Shape, cell: float | tuple[float, float], *seed: object) -> Array:
    """Smooth random hills between 0 and 1; ``cell`` is their size in px, or (tall, wide)."""
    field = np.empty(shape)
    for band, hills in _hills(shape, cell, *seed):
        field[band] = hills
    return field


def _hills(shape: Shape, cell: float | tuple[float, float],
           *seed: object) -> Iterator[tuple[slice, Array]]:
    """:func:`noise` as (rows, values), band by band: a whole map takes half as long that way."""
    tall, wide = cell if isinstance(cell, tuple) else (cell, cell)
    rows, columns = int(shape[0] / tall) + 2, int(shape[1] / wide) + 2
    knots = rng("noise", *seed).random((rows, columns)).astype(np.float32)
    y = np.arange(shape[0], dtype=np.float32) / tall
    x = np.arange(shape[1], dtype=np.float32) / wide
    iy, ix = y.astype(int), x.astype(int)
    fy, fx = y - iy, x - ix
    fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None, :]
    across = knots[:, ix] * (1 - fx) + knots[:, ix + 1] * fx
    step = max(1, BAND // max(1, shape[1]))
    for top in range(0, shape[0], step):
        band = slice(top, top + step)
        above, share = iy[band], fy[band]
        yield band, across[above] * (1 - share) + across[above + 1] * share


def fractal(shape: Shape, cell: float | tuple[float, float], *seed: object,
            octaves: int = 3) -> Array:
    """Noise with finer and finer detail on top, still between 0 and 1."""
    tall, wide = cell if isinstance(cell, tuple) else (cell, cell)
    total, weight, strength = np.zeros(shape), 0.0, 1.0
    for octave in range(octaves):
        size = (max(1.0, tall / 2 ** octave), max(1.0, wide / 2 ** octave))
        for band, hills in _hills(shape, size, octave, *seed):
            total[band] += strength * hills
        weight += strength
        strength *= 0.5
    total /= weight
    return total


def speckle(shape: Shape, *seed: object, stretch: Shape = (1, 1)) -> Array:
    """Fine grain around 0 (-1 to 1): dabs of ``stretch`` (tall, wide) px, e.g. blades, fibres."""
    tall, wide = stretch
    source = rng("speckle", *seed).random((shape[0] + tall, shape[1] + wide))
    smeared = np.zeros(shape)
    for dy in range(tall):
        for dx in range(wide):
            np.maximum(smeared, source[dy:dy + shape[0], dx:dx + shape[1]]
                       * (1 - 0.18 * (dy + dx)), out=smeared)
    low, high = smeared.min(), smeared.max()
    smeared -= low
    smeared /= (high - low) or 1
    smeared *= 2
    smeared -= 1
    return smeared


def enlarge(field: Array, times: int, shape: Shape) -> Array:
    """A smooth field measured every ``times`` px, with the values in between filled in."""
    rows, columns = np.arange(shape[0]) / times, np.arange(shape[1]) / times
    iy, ix = rows.astype(int), columns.astype(int)
    fy, fx = (rows - iy)[:, None], (columns - ix)[None, :]
    across = field[:, ix] * (1 - fx) + field[:, ix + 1] * fx
    return across[iy] * (1 - fy) + across[iy + 1] * fy


def blur(field: Array, radius: int) -> Array:
    """A soft box blur, twice; edges count as more of the same."""
    result = field.astype(float)
    for axis in (0, 1, 0, 1):
        padding = [(0, 0), (0, 0)]
        padding[axis] = (radius + 1, radius)
        summed = np.cumsum(np.pad(result, padding, mode="edge"), axis=axis)
        size = 2 * radius + 1
        result = summed[size:] - summed[:-size] if axis == 0 else \
            summed[:, size:] - summed[:, :-size]
        result /= size
    return result


# ── Shapes ───────────────────────────────────────────────────────────────────

def polygon(shape: Shape, points: Sequence[tuple[float, float]]) -> Array:
    """The pixels inside a polygon of (x, y) points."""
    y, x = _lines(shape)
    inside = np.zeros(shape, bool)
    for (x0, y0), (x1, y1) in zip(points, [*points[1:], points[0]]):
        rows = _between(y0, y1, shape[0])
        if y0 != y1:
            crosses = (y0 > y[rows]) != (y1 > y[rows])
            inside[rows] ^= crosses & (x < (x1 - x0) * (y[rows] - y0) / (y1 - y0) + x0)
    return inside


def _between(a: float, b: float, size: int, margin: float = 1) -> slice:
    """The rows (or columns) from one coordinate to another, inside a picture."""
    low, high = min(a, b) - margin, max(a, b) + margin + 1
    return slice(int(min(max(low, 0), size)), int(min(max(high, 0), size)))


def _part(here: tuple[slice, slice]) -> tuple[Array, Array]:
    """:func:`grid` for a part of a picture. One row and one column, repeated without copies."""
    y, x = (np.arange(side.start, side.stop) + 0.5 for side in here)
    shape = len(y), len(x)
    return np.broadcast_to(y[:, None], shape), np.broadcast_to(x, shape)


def box(shape: Shape, x: float, y: float, w: float, h: float) -> Array:
    """The pixels of an upright rectangle."""
    py, px = grid(shape)
    return (px > x) & (px < x + w) & (py > y) & (py < y + h)


def ellipse(shape: Shape, cx: float, cy: float, rx: float, ry: float) -> Array:
    """The pixels of a flat ellipse."""
    y, x = grid(shape)
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1


def dome(shape: Shape, cx: float, cy: float, rx: float, ry: float, height: float = 1.0) -> Array:
    """A height field bulging like half a ball (0 outside its ellipse)."""
    field = np.zeros(shape)
    here, (y, x) = np.s_[:, :], grid(shape)
    if not any(np.ndim(size) for size in (cx, cy, rx, ry)):     # they may differ per column
        here = _between(cy - ry, cy + ry, shape[0]), _between(cx - rx, cx + rx, shape[1])
        y, x = y[here], x[here]
    field[here] = height * np.sqrt(np.clip(1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2, 0, 1))
    return field


def limb(shape: Shape, points: Sequence[tuple[float, float, float]]) -> Array:
    """A tapering round branch or arm through (x, y, radius) points, as a height field."""
    return limbs(shape, [points])


def limbs(shape: Shape, paths: Sequence[Sequence[tuple[float, float, float]]]) -> Array:
    """Several limbs grown together, as one height field."""
    field = np.zeros(shape)
    for (x0, y0, r0), (x1, y1, r1) in (part for path in paths for part in zip(path, path[1:])):
        dx, dy, reach = x1 - x0, y1 - y0, max(r0, r1) + 1
        here = _between(y0, y1, shape[0], reach), _between(x0, x1, shape[1], reach)
        y, x = _part(here)
        along = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy or 1), 0, 1)
        radius = r0 + (r1 - r0) * along
        away = np.hypot(x - x0 - along * dx, y - y0 - along * dy)
        field[here] = np.maximum(field[here], np.sqrt(np.clip(radius ** 2 - away ** 2, 0, None)))
    return field


def distance(shape: Shape, points: Sequence[tuple[float, float]],
             reach: float = np.inf) -> Array:
    """How far every pixel is from a line through (x, y) points.

    Pixels further than ``reach`` just count as that far, which is much quicker on big pictures.
    """
    y, x = _lines(shape)
    nearest = np.full(shape, reach)
    for (x0, y0), (x1, y1) in zip(points, points[1:] or points):
        near = _between(y0, y1, shape[0], reach), _between(x0, x1, shape[1], reach)
        from_x, from_y = x[:, near[1]] - x0, y[near[0]] - y0
        dx, dy = x1 - x0, y1 - y0
        along = np.clip((from_x * dx + from_y * dy) / (dx * dx + dy * dy or 1), 0, 1)
        away = np.hypot(from_x - along * dx, from_y - along * dy)
        nearest[near] = np.minimum(nearest[near], away)
    return nearest


def grow(mask: Array, pixels: int = 1, corners: bool = False) -> Array:
    """The mask with its border moved outwards; ``corners`` keeps right angles square."""
    for _ in range(pixels):
        padded = np.pad(mask, 1)
        if corners:
            padded = padded[:, 1:-1] | padded[:, :-2] | padded[:, 2:]
            mask = padded[1:-1] | padded[:-2] | padded[2:]
            continue
        mask = (padded[1:-1, 1:-1] | padded[:-2, 1:-1] | padded[2:, 1:-1]
                | padded[1:-1, :-2] | padded[1:-1, 2:])
    return mask


# ── Light and color ──────────────────────────────────────────────────────────

def light(height: Array, relief: float = 1.0) -> Array:
    """How bright the sun makes a height field, 0 to 1; flat ground is about 0.7."""
    down, right = np.gradient(height * relief)
    length = np.sqrt(down ** 2 + right ** 2 + 1)
    facing = (-right * SUN[0] - down * SUN[1] + SUN[2]) / length
    return np.clip(AMBIENT + (1 - AMBIENT) * facing, 0, 1)


def tones(brightness: Array | float, colors: Ramp, grain: Array | None = None,
          texture: float = 0.12, steps: int = TONE_STEPS, shape: Shape | None = None) -> Array:
    """Colors of a material at a brightness: 0 is its deep tone, 0.5 the middle, 1 the glow.

    ``grain`` (-1 to 1, see :func:`speckle`) is worked in by ``texture`` before the
    brightness is cut into ``steps`` levels, so texture is made of tones of the ramp.
    """
    value = np.broadcast_to(np.asarray(brightness, float), shape) if shape else \
        np.asarray(brightness, float)
    if grain is not None:
        value = value + grain * texture
    level = np.round(np.clip(value, 0, 1) * (steps - 1)).astype(np.intp)
    return _levels(tuple(colors), steps)[level]             # (a list will do as a ramp, too)


@functools.cache
def _levels(colors: Ramp, steps: int) -> Array:
    """The colors of a ramp at so many levels of brightness, from its deep tone to the glow."""
    stops, levels = np.linspace(0, 1, len(colors)), np.linspace(0, 1, steps)
    return np.stack([np.interp(levels, stops, [color[i] for color in colors])
                     for i in range(3)], axis=-1)


def mix(a: Array | Sequence[float], b: Array | Sequence[float], share: Array | float) -> Array:
    """Blend two pictures or colors; ``share`` 0 is all ``a``, 1 all ``b``."""
    share = np.asarray(share, float)
    if share.ndim == 2:
        share = share[..., None]
    return np.asarray(a, float) * (1 - share) + np.asarray(b, float) * share


def _bounds(where: Array) -> tuple[slice, slice]:
    """The smallest part of a picture that holds everything set in ``where``."""
    rows, columns = np.flatnonzero(where.any(axis=1)), np.flatnonzero(where.any(axis=0))
    if not rows.size:
        return slice(0, 0), slice(0, 0)
    return slice(rows[0], rows[-1] + 1), slice(columns[0], columns[-1] + 1)


class Picture:
    """A sprite being painted: ``color`` (h, w, 3) and ``alpha`` (h, w), 0 to 255 and 0 to 1."""

    def __init__(self, width: int, height: int) -> None:
        self.shape: Shape = (height, width)
        self.color: Array = np.zeros((height, width, 3))
        self.alpha: Array = np.zeros((height, width))

    @property
    def mask(self) -> Array:
        """Where something has been painted."""
        return self.alpha > 0.5

    def paint(self, where: Array, color: Array | Sequence[float], opacity: float = 1.0) -> None:
        """Lay a color (one, or a picture of them) over the masked pixels.

        ``opacity`` below 1 tints what is there already.
        """
        here = _bounds(where)
        where, alpha = where[here].astype(float), self.alpha[here]
        cover = where * opacity
        color = np.broadcast_to(np.asarray(color, float), self.color.shape)[here]
        self.color[here] = mix(self.color[here], color, np.where(alpha > 0, cover, where))
        self.alpha[here] = np.maximum(alpha, cover)

    def mould(self, field: Array, colors: Ramp, bright: Array | float = 0.0,
              grain: Array | None = None, texture: float = 0.05, above: float = 0.4) -> None:
        """Paint a height field in the sun where it is higher than ``above``.

        Works only on the part of the picture it covers, so small things stay quick.
        """
        rows, columns = _bounds(field > above)
        here = (slice(max(0, rows.start - 2), rows.stop + 2),
                slice(max(0, columns.start - 2), columns.stop + 2))
        part = field[here]
        if min(part.shape) < 2:
            return
        value = light(part) + (bright[here] if np.ndim(bright) else bright)
        where = np.zeros(self.shape, bool)
        where[here] = part > above
        color = np.zeros((*self.shape, 3))
        color[here] = tones(value, colors, None if grain is None else grain[here], texture)
        self.paint(where, color)

    def shade(self, where: Array, amount: Array | float,
              tint: Sequence[float] = (46, 34, 62)) -> None:
        """Let a cool shadow fall on what is painted (``amount`` 0 to 1)."""
        here = _bounds(where)
        amount = np.broadcast_to(np.asarray(amount, float), self.shape)[here]
        self.color[here] = mix(self.color[here], tint, amount * where[here])

    def outline(self, strength: float = 0.55, lit: float = 0.3) -> None:
        """Darken the rim in the sprite's own colors: soft towards the light, firm away from it.

        Drawn on the shape itself, so sprites don't grow. No black lines anywhere.
        """
        solid = np.pad(self.mask, 1)
        inside = solid[1:-1, 1:-1]
        away = inside & (~solid[2:, 1:-1] | ~solid[1:-1, 2:])
        towards = inside & ~away & (~solid[:-2, 1:-1] | ~solid[1:-1, :-2])
        self.shade(away, strength, (30, 20, 34))
        self.shade(towards, lit, (30, 20, 34))

    def stamp(self, other: Picture, x: int, y: int, flip: bool = False) -> None:
        """Lay another picture over this one, clipped at the edges."""
        color, alpha = other.color, other.alpha
        if flip:
            color, alpha = color[:, ::-1], alpha[:, ::-1]
        top, left = max(0, y), max(0, x)
        bottom, right = min(self.shape[0], y + alpha.shape[0]), min(self.shape[1],
                                                                    x + alpha.shape[1])
        if top >= bottom or left >= right:
            return
        here = np.s_[top:bottom, left:right]
        there = np.s_[top - y:bottom - y, left - x:right - x]
        cover = alpha[there]
        self.color[here] = mix(self.color[here], color[there], cover)
        self.alpha[here] = np.maximum(self.alpha[here], cover)

    def cut(self, x: float, y: float, w: float, h: float) -> tuple[Picture, int, int]:
        """A copy of a part, to work on a detail without touching the whole picture.

        Returns the part and its (left, top); :meth:`put` lays it back. Clipped at the edges.
        """
        left, top = max(0, int(x)), max(0, int(y))
        right, bottom = min(self.shape[1], int(x + w) + 1), min(self.shape[0], int(y + h) + 1)
        part = Picture(max(0, right - left), max(0, bottom - top))
        part.color = self.color[top:bottom, left:right].copy()
        part.alpha = self.alpha[top:bottom, left:right].copy()
        return part, left, top

    def put(self, part: Picture, left: int, top: int) -> None:
        """Put a part from :meth:`cut` back in its place."""
        here = np.s_[top:top + part.shape[0], left:left + part.shape[1]]
        self.color[here], self.alpha[here] = part.color, part.alpha

    def surface(self) -> pygame.Surface:
        """The finished sprite."""
        height, width = self.shape
        pixels = np.dstack((np.clip(self.color, 0, 255), np.clip(self.alpha, 0, 1) * 255))
        surf = pygame.image.frombytes(np.round(pixels).astype(np.uint8).tobytes(),
                                      (width, height), "RGBA")
        return surf.convert_alpha() if pygame.display.get_surface() else surf


def picture_of(surf: pygame.Surface) -> Picture:
    """A surface as a picture, to paint on it further."""
    width, height = surf.get_size()
    pixels = np.frombuffer(pygame.image.tobytes(surf, "RGBA"), np.uint8)
    pixels = pixels.reshape(height, width, 4).astype(float)
    result = Picture(width, height)
    result.color, result.alpha = pixels[..., :3].copy(), pixels[..., 3] / 255
    return result


def in_shade(sprite: pygame.Surface, depth: Array | float = 1.0) -> pygame.Surface:
    """A sprite as it looks out of the sun, everywhere or ``depth`` deep at each pixel."""
    picture = picture_of(sprite)
    picture.color = mix(picture.color, picture.color * SHADOW_TINT, depth)
    return picture.surface()
