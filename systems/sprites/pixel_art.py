"""Low-level helpers for sprites: the cache, text grids, silhouettes, pools of light.

A text grid has one character per pixel, mapped through a palette. Bigger things are
painted with ``paint.py``.
"""

from __future__ import annotations

import functools
import random
from collections.abc import Callable, Sequence

import numpy as np
import pygame

Color = tuple[int, int, int] | tuple[int, int, int, int]
Palette = dict[str, Color]

TRANSPARENT = "."

_cached_functions: list[functools._lru_cache_wrapper] = []


def cached(func: Callable) -> Callable:
    """Memoize a sprite generator so each sprite is only drawn once."""
    wrapper = functools.cache(func)
    _cached_functions.append(wrapper)
    return wrapper


def clear_cache() -> None:
    """Drop every cached sprite."""
    for func in _cached_functions:
        func.cache_clear()


def from_grid(rows: Sequence[str], palette: Palette) -> pygame.Surface:
    """Build a surface from text rows; '.' is transparent."""
    width = len(rows[0])
    surf = pygame.Surface((width, len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        if len(row) != width:
            raise ValueError(f"Grid row {y} is {len(row)} wide, expected {width}: {row!r}")
        for x, ch in enumerate(row):
            if ch != TRANSPARENT:
                surf.set_at((x, y), palette[ch])
    return surf


def mirrored(half_rows: Sequence[str]) -> list[str]:
    """Complete a left-right symmetric grid from its left half."""
    return [row + row[::-1] for row in half_rows]



def shade(color: Color, amount: float) -> tuple[int, int, int]:
    """Lighten (amount > 0) or darken (amount < 0) a color by a 0–1 fraction."""
    target = 255 if amount > 0 else 0
    t = abs(amount)
    return tuple(int(c + (target - c) * t) for c in color[:3])


def lerp(a: Color, b: Color, t: float) -> tuple[int, int, int]:
    """Blend two colors; ``t`` = 0 gives ``a``, 1 gives ``b``."""
    return tuple(int(x + (y - x) * t) for x, y in zip(a[:3], b[:3]))


def stamp(surf: pygame.Surface, rows: Sequence[str], palette: Palette,
          pos: tuple[int, int]) -> None:
    """Draw a small text grid (a leaf, a flower...) onto a surface at ``pos``."""
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != TRANSPARENT:
                px, py = pos[0] + x, pos[1] + y
                if 0 <= px < surf.get_width() and 0 <= py < surf.get_height():
                    surf.set_at((px, py), palette[ch])


def silhouette(surf: pygame.Surface, color: Color) -> pygame.Surface:
    """A same-size surface with every opaque pixel filled with one color."""
    mask = pygame.mask.from_surface(surf)
    return mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))


def outline(surf: pygame.Surface, color: Color) -> pygame.Surface:
    """Draw a 1px outline around opaque pixels, inside the surface bounds."""
    sil = silhouette(surf, color)
    result = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        result.blit(sil, (dx, dy))
    result.blit(surf, (0, 0))
    return result


@cached
def light_pool(radius: int, color: tuple[int, int, int], strength: float = 1.0) -> pygame.Surface:
    """A soft, flattened pool of light to add (BLEND_RGB_ADD) around a fire.

    It falls off evenly from one pixel to the next: no rings on the floor.
    """
    width, height = radius * 2, radius * 3 // 2
    y, x = np.mgrid[0:height, 0:width]
    away = np.hypot((x + 0.5) / width * 2 - 1, (y + 0.5) / height * 2 - 1)
    level = strength * np.clip(1 - away, 0, 1) ** 1.3
    pixels = np.round(level[..., None] * np.array(color)).astype(np.uint8)
    surf = pygame.image.frombytes(pixels.tobytes(), (width, height), "RGB")
    return surf.convert() if pygame.display.get_surface() else surf


def seeded(*parts: object) -> random.Random:
    """A deterministic RNG so procedural sprites look the same every run."""
    return random.Random("|".join(str(p) for p in parts))
