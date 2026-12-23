"""The clay tiles of the old temple roof; all parts draw at logical size.

Buildings on the single pixel grid use ``roofing``.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable

import pygame

from systems.sprites.palette import BLUE_PAINT, LINEN, RED_PAINT, ROOF, patches, ramp, shape_mask
from systems.sprites.pixel_art import seeded, stamp

Point = tuple[float, float]

TILE_W, COURSE = 6, 5
# One curved tile seen from the front, as steps up or down the ramp: a lit left
# flank, a rounded lip, and the shadow it throws on the course below
_TILE = (
    (-1, 0, 0, 0, 0, -1),
    (0, 1, 0, 0, 0, -1),
    (0, 1, 0, 0, 0, -1),
    (-1, 0, 0, 0, -1, -2),
    (-2, -1, -1, -1, -1, -2),
)
_MOSSY = ramp((146, 122, 78))
_BLEACHED = ramp((204, 134, 94))
_PALMETTE = [
    "..l..",
    "l.l.l",
    "mlclm",
    ".mcm.",
]


def lay_tiles(surf: pygame.Surface, points: list[Point],
              place: Callable[[int, int], Point], light: float, seed: object) -> None:
    """Cover the polygon ``points`` with staggered courses of curved clay tiles.

    ``place(x, y)`` says where a pixel lies on the roof face: how far along the eave
    and how far up the slope. ``light`` moves the whole face up or down the ramp; tiles
    higher up catch a little more sun.
    """
    salt = seeded("tiles", seed).randrange(1 << 16)
    weather = patches(("weather", seed), 13)
    mask = shape_mask(surf.get_size(), points)
    odds: dict[tuple[int, int], float] = {}
    for box in mask.get_bounding_rects():
        for y in range(box.top, box.bottom):
            for x in range(box.left, box.right):
                if not mask.get_at((x, y)):
                    continue
                along, up = place(x, y)
                course = int(up // COURSE)
                along += (course % 2) * TILE_W / 2
                tile = (course, int(along // TILE_W))
                if tile not in odds:
                    odds[tile] = random.Random(salt + course * 971 + tile[1] * 31).random()
                odd = odds[tile]
                colors = _MOSSY if odd < 0.035 else _BLEACHED if odd > 0.93 else ROOF
                step = _TILE[COURSE - 1 - int(up % COURSE)][int(along % TILE_W)]
                level = 1.55 + light + up * 0.018 + (weather(x, y * 1.4) - 0.5) * 1.9 \
                    + (odd - 0.5) * 0.5
                surf.set_at((x, y), colors[max(0, min(4, round(level) + step))])


def ridge(surf: pygame.Surface, start: Point, stop: Point, light: int = 0) -> None:
    """A row of rounded ridge tiles from ``start`` to ``stop``."""
    rows = [".lll.", "lgllm", "llmmd", ".ddD."]
    palette = {name: ROOF[max(0, min(4, i + light))] for i, name in enumerate("Ddmlg")}
    count = max(1, round(math.dist(start, stop) / 4))
    for i in range(count + 1):
        k = i / count
        x = start[0] + (stop[0] - start[0]) * k
        y = start[1] + (stop[1] - start[1]) * k
        stamp(surf, rows, palette, (round(x) - 2, round(y) - 2))


def antefix(surf: pygame.Surface, cx: int, bottom: int, blue: bool) -> None:
    """A painted palmette standing on the eave, its foot centered at (cx, bottom)."""
    stamp(surf, _PALMETTE, {"l": LINEN.light, "m": LINEN.dark,
                            "c": BLUE_PAINT.mid if blue else RED_PAINT.dark},
          (cx - 2, bottom - len(_PALMETTE) + 1))
