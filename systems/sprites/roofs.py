"""Clay-tiled roofs: the tile pattern and the roof shapes houses and temples use.

A roof is one or more faces covered by ``lay_tiles``, ridge tiles along the edges
where they meet and an eave with painted antefixes. All parts draw at logical size.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable

import pygame

from systems.sprites.details import jar
from systems.sprites.palette import (
    BLUE_PAINT, CLAY, LINEN, OCHRE, PLASTER, RED_PAINT, ROOF, WOOD, cast_shade, fill_lit,
    patches, ramp, shape_mask,
)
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


def eave(surf: pygame.Surface, left: int, right: int, y: int) -> None:
    """The front edge of a roof: round tile ends with palmettes, a dark board, rafter ends."""
    for x in range(left, right + 1):
        k = (x - left) % 5
        surf.set_at((x, y), (ROOF.light, ROOF.glow, ROOF.light, ROOF.mid, ROOF.deep)[k])
        surf.set_at((x, y + 1), (ROOF.mid, ROOF.light, ROOF.mid, ROOF.dark, ROOF.deep)[k])
    pygame.draw.line(surf, ROOF.deep, (left, y + 2), (right, y + 2))
    pygame.draw.line(surf, WOOD.deep, (left + 1, y + 3), (right - 1, y + 3))
    for x in range(left + 5, right - 4, 9):
        pygame.draw.line(surf, WOOD.light, (x, y + 3), (x + 1, y + 3))
        pygame.draw.line(surf, WOOD.dark, (x, y + 4), (x + 1, y + 4))
    count = max(2, round((right - left) / 14))
    for i in range(count):
        antefix(surf, round(left + 4 + i * (right - left - 8) / (count - 1)), y, i % 2 == 0)


def eave_shadow(surf: pygame.Surface, left: int, right: int, y: int) -> None:
    """The soft shadow a roof throws on the wall below its eave at ``y``."""
    for i, strength in enumerate((0.9, 0.8, 0.6, 0.3)):
        cast_shade(surf, (left, y + i, right - left, 1), strength)


def smoke_vent(surf: pygame.Surface, x: int, y: int) -> None:
    """An opaion: a big tile propped up over the hole that lets the hearth smoke out."""
    rows = [
        "..DDDDDDDDD..",
        ".DlggglllmmD.",
        "DlgglllllmmdD",
        "DlgllllllmmdD",
        "DdddddddddddD",
        ".DkkkkkkkkkD.",
        ".DkkkkkkkkkD.",
        "..kkkkkkkkkk.",
    ]
    palette = {"l": ROOF.light, "g": ROOF.glow, "m": ROOF.mid, "d": ROOF.dark, "D": ROOF.deep,
               "k": (34, 24, 32)}
    stamp(surf, rows, palette, (x, y))


def hipped_roof(surf: pygame.Surface, box: pygame.Rect, seed: object) -> None:
    """Four slopes: the big front one and a narrow one down each side."""
    l, r, top, bottom = box.left, box.right - 1, box.top + 2, box.bottom - 1
    inset = min(round(box.h * 0.52), box.w // 3)
    back = top + round(box.h * 0.24)
    steep = box.h / inset * 0.85
    lay_tiles(surf, [(l, bottom), (l, back), (l + inset, top), (l + inset, bottom)],
              lambda x, y: (y, (x - l) * steep), 0.9, (seed, "left"))
    lay_tiles(surf, [(r + 1, bottom), (r + 1, back), (r + 1 - inset, top),
                     (r + 1 - inset, bottom)],
              lambda x, y: (y, (r - x) * steep), -0.8, (seed, "right"))
    lay_tiles(surf, [(l, bottom), (l + inset, top), (r + 1 - inset, top), (r + 1, bottom)],
              lambda x, y: (x, bottom - 1 - y), 0.0, (seed, "front"))
    ridge(surf, (l + 1, bottom - 2), (l + inset, top))
    ridge(surf, (r - 1, bottom - 2), (r - inset, top), -1)
    ridge(surf, (l + inset, top), (r - inset, top))
    eave(surf, l, r, bottom - 1)


def gabled_roof(surf: pygame.Surface, box: pygame.Rect, seed: object) -> None:
    """One broad front slope whose old ridge sags a little in the middle."""
    l, r, top, bottom = box.left, box.right - 1, box.top + 2, box.bottom - 1
    middle = (l + r) / 2
    lay_tiles(surf, [(l, bottom), (l + 2, top), (middle, top + 1.5), (r - 1, top),
                     (r + 1, bottom)],
              lambda x, y: (x, bottom - 1 - y), 0.1, seed)
    ridge(surf, (l + 1, bottom - 3), (l + 2, top + 1))     # the tiles that close the gable ends
    ridge(surf, (r - 1, bottom - 3), (r - 2, top + 1), -1)
    ridge(surf, (l + 2, top), (middle, top + 1))
    ridge(surf, (middle, top + 1), (r - 2, top))
    eave(surf, l, r, bottom - 1)


def gable_rise(width: int) -> int:
    """How far the gable of a ``front_gable_roof`` this wide rises above its eaves."""
    return round(width * 0.17)


def front_gable_roof(surf: pygame.Surface, box: pygame.Rect, seed: object) -> None:
    """Two slopes running back from a gable that faces the viewer.

    The triangle of the gable itself stays free: it belongs to the wall below.
    """
    l, r, top, bottom = box.left, box.right - 1, box.top + 1, box.bottom - 1
    cx, rise = (l + r) / 2, gable_rise(box.w)
    apex = bottom - rise
    slope = rise / (cx - l)
    lay_tiles(surf, [(l, bottom), (cx, apex), (cx, top), (l, top + rise)],
              lambda x, y: (y + slope * (x - l), (x - l) * 1.05), 0.7, (seed, "left"))
    lay_tiles(surf, [(r + 1, bottom), (cx, apex), (cx, top), (r + 1, top + rise)],
              lambda x, y: (y + slope * (r - x), (r - x) * 1.05), -0.9, (seed, "right"))
    ridge(surf, (cx, top + 1), (cx, apex - 2))
    for side, light in ((l + 1, 0), (r - 1, -1)):
        ridge(surf, (side, bottom - 1), (cx, apex - 1), light)
    antefix(surf, round(cx), apex - 2, blue=True)
    for side in (l + 3, r - 3):
        antefix(surf, side, bottom - 3, blue=False)


def terrace_roof(surf: pygame.Surface, box: pygame.Rect, seed: object) -> None:
    """A flat roof of packed clay behind a parapet, with beam ends and figs laid out to dry."""
    l, r, top, bottom = box.left + 2, box.right - 2, box.top + 7, box.bottom + 2
    face = 9                                        # how much of the parapet's front shows
    floor = pygame.Rect(l + 4, top + 3, r - l - 8, bottom - face - top - 3)
    rim = pygame.Rect(l, top, r - l, bottom - top)
    pygame.draw.rect(surf, PLASTER.light, rim)
    pygame.draw.line(surf, PLASTER.glow, rim.topleft, (rim.right - 6, rim.top))
    pygame.draw.rect(surf, PLASTER.mid, (rim.right - 4, rim.top, 4, rim.h))
    worn = patches(("terrace", seed), 6)
    fill_lit(surf, pygame.mask.Mask(floor.size, fill=True), OCHRE[1:4],
             lambda x, y: 0.2 + worn(x, y) * 0.7, floor.topleft)
    cast_shade(surf, (floor.left, floor.top, floor.w, 2), 0.7)
    cast_shade(surf, (floor.left, floor.top + 2, 3, floor.h - 2), 0.45)

    mat = pygame.Rect(floor.left + 6, floor.top + 5, 17, 10)
    pygame.draw.rect(surf, LINEN.dark, mat)
    for y in range(mat.top, mat.bottom, 2):
        pygame.draw.line(surf, LINEN.mid, (mat.left, y), (mat.right - 1, y))
    pygame.draw.line(surf, LINEN.deep, (mat.left, mat.bottom), (mat.right - 1, mat.bottom))
    for y in range(mat.top + 1, mat.bottom - 1, 3):
        for x in range(mat.left + 2 + y % 2, mat.right - 2, 3):
            stamp(surf, ["ab", "bc"], {"a": (154, 98, 128), "b": (108, 58, 92),
                                       "c": (72, 40, 70)}, (x, y))
    for x, tall in ((floor.right - 9, True), (floor.right - 18, False)):
        jar(surf, x, floor.bottom - 1 - tall * 2, tall)

    front = pygame.Rect(l, bottom - face, r - l, face - 2)
    worn = patches(("parapet", seed), 7)
    fill_lit(surf, pygame.mask.Mask(front.size, fill=True), PLASTER,
             lambda x, y: 0.8 - x / front.w * 0.2 + (worn(x, y) - 0.5) * 0.3, front.topleft)
    pygame.draw.line(surf, PLASTER.glow, front.topleft, (front.right - 8, front.top))
    band = front.bottom - 3
    pygame.draw.line(surf, RED_PAINT.mid, (front.left, band), (front.right - 1, band))
    for x in range(front.left + 5, front.right - 3, 9):                      # beam ends
        pygame.draw.rect(surf, WOOD.light, (x, bottom - 2, 3, 3))
        pygame.draw.line(surf, WOOD.deep, (x, bottom + 1), (x + 2, bottom + 1))
        surf.set_at((x + 1, bottom - 1), WOOD.dark)
    pygame.draw.line(surf, CLAY.dark, (front.left, bottom - 2), (front.right - 1, bottom - 2))
