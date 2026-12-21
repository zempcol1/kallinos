"""Village houses in 3/4 view, put together from parts.

Built the way Greek houses were: mudbrick on a stone socle, limewashed, with a painted
band along the foot of the wall, small shuttered windows high up, a studded double door
and a tiled roof with painted antefixes. ``_HOUSES`` lists what each variant is made of,
so a new kind of house is a new entry there and, if it needs one, a new part.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from dataclasses import dataclass

import pygame

import settings as s
from systems.sprites import details, roofs
from systems.sprites.palette import (
    BLUE_PAINT, BRONZE, DARKNESS, INK, OCHRE, PLASTER, RED_PAINT, ROSE, STONE, WOOD, Ramp,
    cast_shade, fill_lit, patches, ramp, shape_mask, smooth,
)
from systems.sprites.pixel_art import cached, canvas, outline, scale, seeded

T = s.TILE_SIZE

GREEN_PAINT = ramp((104, 128, 96))
OCHRE_PAINT = ramp((190, 142, 70))
DARK_DADO = ramp((104, 78, 82), 0.7)
MUDBRICK = ramp((188, 146, 102), 0.8)

Span = tuple[int, int]


# ── Walls and openings ───────────────────────────────────────────────────────

def _wall(surf: pygame.Surface, rect: pygame.Rect, wash: Ramp, seed: object,
          gable: int = 0) -> None:
    """Limewashed wall: sunlit on the left, uneven, darker towards the ground.

    The top ``gable`` rows of ``rect`` narrow to a point.
    """
    worn, broad = patches(("worn", seed), 5), patches(("broad", seed), 14)

    def light(x: int, y: int) -> float:
        across, down = x / rect.w, y / rect.h
        edge = max(0, x - (rect.w - 6)) * 0.05
        return 0.86 - across * 0.2 - down * 0.1 - edge + (worn(x, y) - 0.5) * 0.24 \
            + (broad(x, y) - 0.5) * 0.3
    shape = pygame.mask.Mask(rect.size, fill=True)
    if gable:
        shape = shape_mask(rect.size, [(0, gable), (rect.w / 2, 0), (rect.w, gable),
                                       (rect.w, rect.h), (0, rect.h)])
    fill_lit(surf, shape, wash, light, rect.topleft)


def _bare_patch(surf: pygame.Surface, rng: random.Random, center: tuple[float, float],
                size: tuple[int, int], wash: Ramp) -> None:
    """A spot where the plaster fell off and the mudbricks show."""
    w, h = size
    points = [(center[0] + math.cos(a) * w / 2 * rng.uniform(0.75, 1.15),
               center[1] + math.sin(a) * h / 2 * rng.uniform(0.75, 1.15))
              for a in (i * math.tau / 7 for i in range(7))]
    hole = shape_mask(surf.get_size(), smooth(points))
    surf.blit(hole.to_surface(setcolor=wash.glow, unsetcolor=(0, 0, 0, 0)), (1, 1))
    for box in hole.get_bounding_rects():
        for y in range(box.top, box.bottom):
            for x in range(box.left, box.right):
                if not hole.get_at((x, y)):
                    continue
                row = y // 3
                column, along = divmod(x + (row % 2) * 3, 6)
                joint = y % 3 == 2 or along == 5
                shaded = not hole.get_at((x, y - 1)) or not hole.get_at((x - 1, y))
                pick = MUDBRICK.mid if (row * 7 + column * 3) % 4 else MUDBRICK.light
                surf.set_at((x, y), MUDBRICK.deep if shaded else MUDBRICK.dark if joint else pick)


def stone_socle(surf: pygame.Surface, rng: random.Random, rect: pygame.Rect) -> None:
    """The footing under a mudbrick wall: a course of fitted fieldstones."""
    pygame.draw.rect(surf, STONE.deep, rect)
    x = rect.left
    while x < rect.right:
        width = min(rng.randint(5, 9), rect.right - x)
        stone = pygame.Rect(x, rect.top, max(1, width - 1), rect.h)
        far = x > rect.left + rect.w * 0.7
        shift = rng.choice((0, 0, 1)) - far
        body, lit = STONE[2 + shift], STONE[3 + shift]
        pygame.draw.rect(surf, body, stone)
        pygame.draw.line(surf, lit, stone.topleft, (max(stone.left, stone.right - 2), stone.top))
        pygame.draw.line(surf, STONE[1 + max(0, shift)], (stone.left + 1, stone.bottom - 1),
                         (stone.right - 1, stone.bottom - 1))
        if stone.w > 3:
            surf.set_at((stone.right - 1, stone.top), STONE.dark)
            surf.set_at((stone.left, stone.bottom - 1), STONE.deep)
        x += width


def _dado(surf: pygame.Surface, rng: random.Random, rect: pygame.Rect, paint: Ramp) -> None:
    """The painted band along the foot of the wall, rubbed thin here and there."""
    pygame.draw.rect(surf, paint.mid, rect)
    pygame.draw.line(surf, paint.light, rect.topleft, (rect.left + rect.w * 2 // 3, rect.top))
    pygame.draw.line(surf, paint.dark, (rect.left, rect.bottom - 1),
                     (rect.right - 1, rect.bottom - 1))
    pygame.draw.rect(surf, paint.dark, (rect.right - 5, rect.top, 5, rect.h))
    x = rect.left + rng.randint(3, 12)
    while x < rect.right - 6:                                                # worn spots
        width = rng.randint(2, 5)
        pygame.draw.line(surf, paint.light, (x, rect.top + 1), (x + width, rect.top + 1))
        x += width + rng.randint(9, 20)


_WINDOW = (7, 7)           # the opening, without frame and shutters
_BUNDLE_ROOM = 34          # wall needed for a window with herbs drying next to it


def window(surf: pygame.Surface, cx: int, y: int, paint: Ramp) -> None:
    """A small deep-set window with its shutters folded back; ``(cx, y)`` is the top center."""
    w, h = _WINDOW
    x = cx - w // 2
    pygame.draw.rect(surf, DARKNESS.mid, (x, y, w, h))
    pygame.draw.rect(surf, DARKNESS.deep, (x, y, w, 2))                      # the deep reveal
    pygame.draw.line(surf, DARKNESS.deep, (x, y), (x, y + h - 1))
    pygame.draw.line(surf, DARKNESS.glow, (x + w - 1, y + 2), (x + w - 1, y + h - 1))
    for bar in (x + 2, x + 4):                                               # wooden grille
        pygame.draw.line(surf, WOOD.dark, (bar, y + 1), (bar, y + h - 1))
        surf.set_at((bar, y + 3), WOOD.light)
    pygame.draw.rect(surf, WOOD.mid, (x - 2, y - 2, w + 4, 2))                # lintel
    pygame.draw.line(surf, WOOD.light, (x - 2, y - 2), (x + w, y - 2))
    for sx in (x - 5, x + w + 1):
        pygame.draw.rect(surf, paint.mid, (sx, y, 4, h + 1))
        pygame.draw.line(surf, paint.light, (sx, y), (sx, y + h))
        pygame.draw.line(surf, paint.dark, (sx + 2, y), (sx + 2, y + h))
        pygame.draw.line(surf, paint.deep, (sx + 3, y), (sx + 3, y + h))
        for sy in (y + 1, y + h - 1):                                        # battens
            pygame.draw.line(surf, paint.dark, (sx, sy), (sx + 3, sy))
    pygame.draw.line(surf, STONE.glow, (x - 1, y + h), (x + w, y + h))        # sill
    pygame.draw.line(surf, STONE.dark, (x - 1, y + h + 1), (x + w, y + h + 1))


def double_door(surf: pygame.Surface, cx: int, top: int, bottom: int, paint: Ramp,
                frame: Ramp = STONE) -> None:
    """Two studded door leaves in a stone frame, under a heavy lintel."""
    posts = pygame.Rect(cx - 8, top, 16, bottom - top)
    pygame.draw.rect(surf, frame.mid, posts)
    pygame.draw.line(surf, frame.light, posts.topleft, (posts.left, posts.bottom - 1))
    pygame.draw.line(surf, frame.dark, (posts.right - 1, posts.top),
                     (posts.right - 1, posts.bottom - 1))
    for y in range(posts.top + 6, posts.bottom, 5):                          # jamb stones
        for x in (posts.left, posts.right - 2):
            pygame.draw.line(surf, frame.dark, (x, y), (x + 1, y))
    leaves = pygame.Rect(cx - 6, top + 3, 12, bottom - top - 3)
    pygame.draw.rect(surf, paint.mid, leaves)
    for x in (leaves.left, leaves.left + 6):
        pygame.draw.line(surf, paint.light, (x + 1, leaves.top), (x + 1, leaves.bottom - 1))
        pygame.draw.line(surf, paint.dark, (x + 4, leaves.top), (x + 4, leaves.bottom - 1))
        pygame.draw.line(surf, paint.deep, (x + 5, leaves.top), (x + 5, leaves.bottom - 1))
        for y in (leaves.top + 3, leaves.top + 8, leaves.bottom - 3):         # crosspiece, studs
            pygame.draw.line(surf, paint.dark, (x, y + 1), (x + 5, y + 1))
            surf.set_at((x + 1, y), BRONZE.glow)
            surf.set_at((x + 3, y), BRONZE.light)
    ring_y = leaves.centery + 2
    for x in (cx - 2, cx + 2):
        surf.set_at((x, ring_y), BRONZE.light)
        surf.set_at((x, ring_y + 1), BRONZE.mid)
    cast_shade(surf, (leaves.left, leaves.top, leaves.w, 2), 0.8)
    lintel = pygame.Rect(posts.left - 2, top - 1, posts.w + 4, 4)
    pygame.draw.rect(surf, frame.light, lintel)
    pygame.draw.line(surf, frame.glow, lintel.topleft, (lintel.right - 2, lintel.top))
    pygame.draw.line(surf, frame.dark, (lintel.left, lintel.bottom - 1),
                     (lintel.right - 1, lintel.bottom - 1))


def _step(surf: pygame.Surface, cx: int, bottom: int) -> None:
    """The worn slab in front of a door."""
    pygame.draw.rect(surf, STONE.light, (cx - 10, bottom - 4, 20, 2))
    pygame.draw.line(surf, STONE.glow, (cx - 9, bottom - 4), (cx + 4, bottom - 4))
    pygame.draw.rect(surf, STONE.dark, (cx - 10, bottom - 2, 20, 2))
    pygame.draw.line(surf, STONE.mid, (cx - 9, bottom - 2), (cx + 8, bottom - 2))


# ── Things around a house ────────────────────────────────────────────────────

def _pergola(surf: pygame.Surface, rng: random.Random, left: int, right: int, top: int,
             bottom: int) -> None:
    """Posts and a beam with a grapevine, standing in front of the wall."""
    cast_shade(surf, (left + 2, top + 4, right - left, 7), 0.4)
    for x in (left, right - 3):
        pygame.draw.rect(surf, WOOD.mid, (x, top, 3, bottom - top))
        pygame.draw.line(surf, WOOD.light, (x, top), (x, bottom - 1))
        pygame.draw.line(surf, WOOD.deep, (x + 2, top), (x + 2, bottom - 1))
    pygame.draw.rect(surf, WOOD.mid, (left - 2, top, right - left + 4, 3))
    pygame.draw.line(surf, WOOD.glow, (left - 2, top), (right + 1, top))
    pygame.draw.line(surf, WOOD.deep, (left - 2, top + 2), (right + 1, top + 2))
    details.stem(surf, right - 5, top, bottom, left)
    details.vine_canopy(surf, rng, left, right, top)


def _bench(surf: pygame.Surface, left: int, bottom: int) -> None:
    """A plank on two stones, for the evening."""
    for x in (left + 1, left + 11):
        pygame.draw.rect(surf, STONE.dark, (x, bottom - 4, 4, 4))
        pygame.draw.line(surf, STONE.mid, (x, bottom - 4), (x, bottom - 1))
    pygame.draw.rect(surf, WOOD.light, (left, bottom - 6, 16, 2))
    pygame.draw.line(surf, WOOD.glow, (left, bottom - 6), (left + 13, bottom - 6))
    pygame.draw.line(surf, WOOD.deep, (left, bottom - 4), (left + 15, bottom - 4))


# ── The houses ───────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class _House:
    """What one variant is made of.

    ``wing`` adds a second volume on the side away from the door: ``"low"`` for a
    lean-to storeroom, ``"tower"`` for an upper room. ``extras`` are the things
    around the house (see ``house``).
    """

    wash: Ramp
    dado: Ramp
    shutters: Ramp
    door: Ramp
    roof: Callable[[pygame.Surface, pygame.Rect, object], None]
    wing: str = ""
    extras: frozenset[str] = frozenset()


_HOUSES = (
    _House(PLASTER, RED_PAINT, RED_PAINT, WOOD, roofs.hipped_roof,
           extras=frozenset({"ivy", "jars", "vent", "bundles"})),
    _House(OCHRE, DARK_DADO, GREEN_PAINT, WOOD, roofs.gabled_roof,
           extras=frozenset({"pergola", "vent", "bench"})),
    _House(PLASTER, RED_PAINT, BLUE_PAINT, BLUE_PAINT, roofs.terrace_roof,
           extras=frozenset({"oleander", "herbs"})),
    _House(ROSE, DARK_DADO, OCHRE_PAINT, WOOD, roofs.front_gable_roof,
           extras=frozenset({"bare", "oleander", "jars"})),
    _House(PLASTER, RED_PAINT, GREEN_PAINT, RED_PAINT, roofs.hipped_roof, wing="low",
           extras=frozenset({"herbs", "vent"})),
    _House(OCHRE, RED_PAINT, RED_PAINT, GREEN_PAINT, roofs.gabled_roof, wing="tower",
           extras=frozenset({"ivy", "bench", "bare"})),
)


@dataclass(frozen=True)
class _Volume:
    """One box of a house: its wall columns and the roof above them."""

    left: int
    right: int
    roof_top: int
    eave: int                   # the wall shows from here down
    roof: Callable[[pygame.Surface, pygame.Rect, object], None]


def _volumes(kind: _House, pw: int, ph: int, door_x: int) -> tuple[list[_Volume], _Volume]:
    """The house's boxes, back to front, and the one the door is in."""
    eave = round(ph * 0.58)
    if not kind.wing:
        main = _Volume(1, pw - 1, 1, eave, kind.roof)
        return [main], main
    width = round(pw * 0.36)
    on_right = door_x < pw / 2                  # the wing goes where the door isn't
    left, right = (pw - 1 - width, pw - 1) if on_right else (1, 1 + width)
    if kind.wing == "low":
        main = _Volume(1, left + 5, 1, eave, kind.roof) if on_right else \
            _Volume(right - 5, pw - 1, 1, eave, kind.roof)
        return [_Volume(left, right, eave - 17, eave + 4, roofs.gabled_roof), main], main
    main = _Volume(1, left + 4, 14, eave + 2, kind.roof) if on_right else \
        _Volume(right - 4, pw - 1, 14, eave + 2, kind.roof)
    return [main, _Volume(left, right, 1, round(ph * 0.34), roofs.hipped_roof)], main


@cached
def house(w: int = 6, h: int = 4, variant: int = 0, door: int | None = None) -> pygame.Surface:
    """Village house in 3/4 view.

    ``door`` is the door's tile column (default: the middle); ``variant`` picks
    the kind of house from ``_HOUSES``.
    """
    kind = _HOUSES[variant % len(_HOUSES)]
    seed = ("house", w, h, variant)
    rng = seeded(*seed)
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    ground = ph - 1
    door_x = (w // 2 if door is None else max(0, min(w - 1, door))) * T + T // 2
    volumes, main = _volumes(kind, pw, ph, door_x)

    for i, volume in enumerate(volumes):
        neighbour = volumes[1] if i == 0 and len(volumes) > 1 else None
        _draw_volume(surf, rng, volume, neighbour, kind, door_x if volume is main else None,
                     ground, (seed, i))
    free = [(main.left + 3, door_x - 11), (door_x + 11, main.right - 3)]
    wide = max(free, key=lambda span: span[1] - span[0])
    _surroundings(surf, rng, kind, main, free, wide, door_x, ground)
    surf = outline(surf, INK)
    details.grass_tufts(surf, rng, 3, pw - 4, ph, range(door_x - 13, door_x + 10))
    return scale(surf)


def _draw_volume(surf: pygame.Surface, rng: random.Random, volume: _Volume,
                 neighbour: _Volume | None, kind: _House, door_x: int | None, ground: int,
                 seed: object) -> None:
    """One box: wall, socle, dado, openings, then the roof and its shadow.

    A ``neighbour`` is drawn after it and hides where this box's wall runs under it.
    """
    left, right = volume.left + 3, volume.right - 3
    if neighbour:
        left, right = (left, right + 4) if neighbour.left > volume.left else (left - 4, right)
    gable = 0
    if volume.roof is roofs.front_gable_roof:       # the wall reaches up between the slopes
        gable = roofs.gable_rise(volume.right - volume.left)
    wall = pygame.Rect(left, volume.eave - 4 - gable, right - left, 0)
    wall.h = ground - wall.top
    _wall(surf, wall, kind.wash, seed, gable)
    spans: list[Span] = [(left, right)]
    if door_x is not None:
        spans = [(left, door_x - 10), (door_x + 10, right)]
    if "bare" in kind.extras:
        start, stop = max(spans, key=lambda span: span[1] - span[0])
        _bare_patch(surf, rng, (stop - 8, ground - 14),
                    (rng.randint(11, 14), rng.randint(6, 8)), kind.wash)
    stone_socle(surf, rng, pygame.Rect(left, ground - 5, right - left, 5))
    _dado(surf, rng, pygame.Rect(left, ground - 9, right - left, 4), kind.dado)
    for start, stop in spans:
        if stop - start >= 18:
            crowded = "bundles" in kind.extras and stop - start >= _BUNDLE_ROOM
            window(surf, start + 12 if crowded else (start + stop) // 2, volume.eave + 5,
                   kind.shutters)
    if door_x is not None:
        double_door(surf, door_x, volume.eave + 4, ground - 2, kind.door)
    if gable:
        _gable_front(surf, wall, volume.eave)
    else:
        roofs.eave_shadow(surf, left, right, volume.eave)
    if neighbour and neighbour.left < volume.left:  # shade of the taller box on the sunny side
        cast_shade(surf, (neighbour.right - 3, volume.eave, 4, ground - volume.eave), 0.6)
    volume.roof(surf, pygame.Rect(volume.left, volume.roof_top, volume.right - volume.left,
                                  volume.eave - volume.roof_top), seed)


def _gable_front(surf: pygame.Surface, wall: pygame.Rect, eave: int) -> None:
    """A gable's tie beam and air hole, and the shadow under its slopes."""
    cx = wall.centerx
    pygame.draw.rect(surf, WOOD.mid, (wall.left, eave - 1, wall.w, 2))
    pygame.draw.line(surf, WOOD.light, (wall.left, eave - 1), (wall.right - 1, eave - 1))
    cast_shade(surf, (wall.left, eave + 1, wall.w, 1), 0.7)
    vent = pygame.Rect(cx - 3, eave - 8, 6, 5)
    pygame.draw.rect(surf, WOOD.mid, vent.inflate(2, 2))
    pygame.draw.rect(surf, DARKNESS.deep, vent)
    pygame.draw.line(surf, WOOD.dark, (cx, vent.top), (cx, vent.bottom - 1))
    rise = eave - 4 - wall.top
    for x in range(wall.left, wall.right):
        slope = wall.top + round(abs(x + 0.5 - cx) / (wall.w / 2) * rise)
        for i, strength in enumerate((0.9, 0.9, 0.8, 0.6, 0.3)):
            cast_shade(surf, (x, slope + 3 + i, 1, 1), strength)


def _surroundings(surf: pygame.Surface, rng: random.Random, kind: _House, main: _Volume,
                  free: list[Span], wide: Span, door_x: int, ground: int) -> None:
    """The things people keep on, at and in front of their house."""
    if "vent" in kind.extras:
        roofs.smoke_vent(surf, (main.left + main.right) // 2 + 5, main.roof_top + 8)
    if "bundles" in kind.extras and wide[1] - wide[0] >= _BUNDLE_ROOM - 2:
        details.drying_bundles(surf, rng, wide[1] - 14, wide[1] - 1, main.eave + 4)
    if "pergola" in kind.extras:
        _pergola(surf, rng, wide[0] + 2, wide[1] - 2, main.eave + 3, ground)
    if "ivy" in kind.extras:
        details.climber(surf, rng, main.left + 5, main.eave + 1, ground, 15)
    _step(surf, door_x, ground)
    if "bench" in kind.extras:
        left, right = free[0] if free[0] != wide else free[1]
        if right - left >= 18:
            _bench(surf, (left + right) // 2 - 8, ground)
    if "jars" in kind.extras:
        details.jar(surf, door_x + 15, ground - 1, tall=True)
        details.jar(surf, door_x + 24, ground, tall=False)
    if "oleander" in kind.extras:
        details.potted_plant(surf, rng, door_x - 15, ground, details.OLEANDER, 5)
    if "herbs" in kind.extras:
        details.potted_plant(surf, rng, door_x + 14, ground, details.THYME)
        details.potted_plant(surf, rng, door_x + 22, ground)


def house_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    return [(2, 8, pw - 4, ph - 9)]
