"""Ground tiles (16×16) and their registry: outdoor ground, floors, interior walls.

``GROUND_TYPES`` maps the tile ids used in map JSON to how a tile looks and
behaves; a new biome's tiles are new entries there. Map objects have their own
modules (see objects.py).

Tiles stay calm under the sprites: soft low-contrast patches and a few small
tufts or pebbles. The variants of a tile share the texture along their borders, so
any two fit next to each other without a visible grid.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterator
from dataclasses import dataclass

import pygame

import settings as s
from systems.sprites.palette import (
    BLUE_PAINT, FOLIAGE, MARBLE, OCHRE, PLASTER, RED_PAINT, STONE, WOOD, Ramp, cast_shade,
    patches, ramp, tone,
)
from systems.sprites.pixel_art import Color, cached, lerp, scale, seeded, stamp
from systems.sprites.temple import GOLD

T = s.TILE_SIZE

# ── Palette ──────────────────────────────────────────────────────────────────
# Late-summer Greece: olive-tinted grass, sun-dried straw, ochre earth
GRASS = Ramp((78, 98, 56), (100, 117, 61), (118, 134, 70), (134, 149, 79), (158, 166, 94))
STRAW = (176, 164, 100)
GRASS_TEXTURE = GRASS._replace(dark=(110, 126, 66), light=(125, 141, 74))
PATH = Ramp((146, 116, 84), (188, 160, 115), (201, 174, 127), (211, 186, 139), (230, 209, 164))
EARTH = Ramp((122, 94, 72), (169, 140, 100), (180, 151, 109), (190, 162, 119), (210, 186, 142))
FLOWERS = ((242, 236, 220), (240, 206, 92), (206, 126, 152), (170, 142, 206))
CLAY_FLOOR = Ramp((140, 104, 82), (179, 142, 106), (190, 153, 115), (200, 164, 125),
                  (218, 188, 146))
PLANKS = ramp((150, 108, 74), 0.7)
WALL_TOP = (92, 76, 70)                 # the cut edge of an interior wall
WALL_TOP_LIGHT = (134, 114, 102)

Edges = tuple[bool, bool, bool, bool]   # (top, right, bottom, left) borders other ground
# The same, followed by the corners (top right, bottom right, bottom left, top left)
Surround = tuple[bool, bool, bool, bool, bool, bool, bool, bool]
NO_EDGES: Surround = (False,) * 8


# ── Building blocks ──────────────────────────────────────────────────────────

_CELLS = (5, 8)         # columns and rows of the random grid behind a ground texture


def _soil(colors: Ramp, name: str, variant: int, cover: float = 0.3) -> pygame.Surface:
    """A tile of trodden ground: the middle tone with soft lighter and darker patches.

    ``cover`` is roughly the part of the tile that isn't the middle tone. The random
    grid wraps around the tile and its border values are the same in every variant.
    """
    columns, rows = _CELLS
    shared, own = seeded("soil", name), seeded("soil", name, variant)
    grid = [[(own if col and row else shared).random() for col in range(columns)]
            for row in range(rows)]

    def height(x: int, y: int) -> float:
        gx, gy = x * columns / T, y * rows / T
        ix, iy = int(gx), int(gy)
        fx, fy = gx - ix, gy - iy
        a, b = grid[iy][ix], grid[iy][(ix + 1) % columns]
        c, d = grid[(iy + 1) % rows][ix], grid[(iy + 1) % rows][(ix + 1) % columns]
        return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy

    levels = {(x, y): height(x, y) for y in range(T) for x in range(T)}
    ordered = sorted(levels.values())
    low = ordered[int(len(ordered) * cover * 0.55)]
    high = ordered[-1 - int(len(ordered) * cover * 0.45)]
    surf = pygame.Surface((T, T))
    surf.fill(colors.mid)
    for pos, level in levels.items():
        if level < low:
            surf.set_at(pos, colors.dark)
        elif level > high:
            surf.set_at(pos, colors.light)
    return surf


def _pebble(surf: pygame.Surface, x: int, y: int, shadow: Color) -> None:
    surf.set_at((x, y), STONE.light)
    surf.set_at((x + 1, y), STONE.mid)
    surf.set_at((x, y + 1), shadow)
    surf.set_at((x + 1, y + 1), shadow)


def _tuft(surf: pygame.Surface, rng: random.Random, x: int, y: int) -> None:
    """A few blades of grass with sunlit tips."""
    rows = rng.choice((["l.l.", "d.dl", ".dd."], [".l.l", "ld.d", ".dd."], ["l..", ".dl", ".d."],
                       ["..l.l", "l.d.d", ".ddd."]))
    dry = rng.random() < 0.18
    stamp(surf, rows, {"l": STRAW if dry else GRASS.light, "d": GRASS.dark}, (x, y))


def _creep(near: Surround, name: str, variant: int,
           reach: float) -> Iterator[tuple[int, int, float]]:
    """How the neighbouring ground creeps over this tile's rim, rounded in the corners.

    Yields (x, y, cover): positive where a pixel is covered (the higher, the further from
    the uneven front), negative beyond it. ``reach`` is how far it comes, in px.
    """
    top, right, bottom, left, *corners = near
    wander = patches((name, variant), 3)
    round_off = 5.0

    def depth(x: int, y: int) -> float:
        """How far a pixel lies from the ground around the tile."""
        across = min(x if left else T, T - 1 - x if right else T)
        down = min(y if top else T, T - 1 - y if bottom else T)
        distance = min(across, down)
        if across < round_off and down < round_off:            # an outer corner
            distance = min(distance, round_off - math.hypot(round_off - across,
                                                            round_off - down))
        for present, cx, cy in zip(corners, (T, T, -1, -1), (-1, T, T, -1)):
            if present:                                       # it only touches diagonally
                distance = min(distance, math.hypot(x - cx, y - cy) - 1.6)
        return distance

    for y in range(T):
        for x in range(T):
            # The front starts and ends alike on every tile, so neighbours line up
            along = x if (top or bottom) and not (left or right) else y
            ends = min(1.0, min(along, T - 1 - along) / 3)
            yield x, y, reach + (wander(x, y) - 0.5) * 2 * reach * ends - depth(x, y)


def _grass_border(surf: pygame.Surface, near: Surround, soil: Ramp, variant: int) -> None:
    """Grass creeping in from every bordering side, casting a small lip of shade."""
    for x, y, cover in _creep(near, "border", variant, 1.6):
        if cover > 0:
            surf.set_at((x, y), GRASS.dark if cover < 1 and (x + y) % 3 else GRASS.mid)
        elif cover > -1:
            surf.set_at((x, y), lerp(soil.dark, soil.deep, 0.45))


# ── Outdoor ground ───────────────────────────────────────────────────────────

_FLOWERS_FROM, _BARE_FROM = 6, 8        # variants 6–7 have flowers, 8 a dry bare spot


@cached
def grass(variant: int = 0) -> pygame.Surface:
    """Olive-tinted grass. Variants: 0–5 plain, 6–7 wildflowers, 8 dry with a bare spot."""
    rng = seeded("grass", variant)
    surf = _soil(GRASS_TEXTURE, "grass", variant, 0.34)
    if variant >= _BARE_FROM:
        for x, y, w in ((4, 6, 7), (3, 7, 10), (3, 8, 9), (5, 9, 6)):
            pygame.draw.line(surf, EARTH.mid if y < 9 else EARTH.light, (x, y), (x + w - 1, y))
        pygame.draw.line(surf, lerp(EARTH.dark, EARTH.deep, 0.4), (4, 6), (9, 6))
        _pebble(surf, 7, 7, EARTH.dark)
    for _ in range((1, 2, 3, 2, 0, 3)[variant % 6]):
        _tuft(surf, rng, rng.randrange(0, T - 5), rng.randrange(0, T - 3))
    if _FLOWERS_FROM <= variant < _BARE_FROM:
        color = rng.choice(FLOWERS)
        for _ in range(3):
            x, y = rng.randrange(2, T - 3), rng.randrange(1, T - 3)
            pygame.draw.line(surf, FOLIAGE.dark, (x, y + 1), (x, y + 2))
            surf.set_at((x + 1, y + 2), GRASS.dark)
            surf.set_at((x, y), color)
            surf.set_at((x + 1, y), lerp(color, GRASS.deep, 0.35))
    return scale(surf)


@cached
def dirt_path(near: Surround = NO_EDGES, variant: int = 0) -> pygame.Surface:
    """Packed, sun-bleached footpath."""
    rng = seeded("dirt", variant)
    surf = _soil(PATH, "path", variant, 0.26)
    if variant % 2:
        _pebble(surf, rng.randrange(3, T - 5), rng.randrange(3, T - 4), PATH.dark)
    _grass_border(surf, near, PATH, variant)
    return scale(surf)


@cached
def earth(near: Surround = NO_EDGES, variant: int = 0) -> pygame.Surface:
    """Dry ochre earth with pebbles and a few stubborn grass tufts."""
    rng = seeded("earth", variant)
    surf = _soil(EARTH, "earth", variant, 0.32)
    for _ in range(variant % 3):
        _pebble(surf, rng.randrange(2, T - 4), rng.randrange(2, T - 4), EARTH.dark)
    if variant % 4 == 3:
        _tuft(surf, rng, rng.randrange(3, T - 7), rng.randrange(3, T - 6))
    _grass_border(surf, near, EARTH, variant)
    return scale(surf)


@cached
def earth_over_path(near: Surround, grassy: Surround = NO_EDGES,
                    variant: int = 0) -> pygame.Surface:
    """Earth trodden over the rim of a path tile, up to the grass on its ``grassy`` sides.

    ``variant`` is the path's own, so its grass is where ``dirt_path`` drew it.
    """
    surf = pygame.Surface((T, T), pygame.SRCALPHA)
    grass_cover = _creep(grassy, "border", variant, 1.6)
    for (x, y, cover), (_, _, grown) in zip(_creep(near, "trodden", variant, 2.6), grass_cover):
        if cover > 0 and (grown <= -1 or not any(grassy)):
            surf.set_at((x, y), EARTH.mid if cover > 1 else EARTH.light)
    return scale(surf)


@cached
def missing_tile() -> pygame.Surface:
    """Loud magenta checkerboard for unknown tile IDs."""
    surf = pygame.Surface((T, T))
    surf.fill((255, 0, 255))
    pygame.draw.rect(surf, (0, 0, 0), (0, 0, T // 2, T // 2))
    pygame.draw.rect(surf, (0, 0, 0), (T // 2, T // 2, T // 2, T // 2))
    return scale(surf)


@cached
def cobble(near: Surround = NO_EDGES, variant: int = 0) -> pygame.Surface:
    """Worn cobblestones (agora, harbor)."""
    surf = pygame.Surface((T, T))
    surf.fill(STONE.dark)
    rng = seeded("cobble", variant)
    for row in range(4):
        x = -(row * 5 + variant * 3) % 7 - 7
        while x < T:
            width = rng.randint(5, 7)
            body = lerp(STONE.mid, rng.choice((STONE.light, STONE.dark, OCHRE.dark)),
                        rng.uniform(0.05, 0.3))
            stone = pygame.Rect(x, row * 4, width - 1, 3)
            pygame.draw.rect(surf, body, stone, border_radius=1)
            pygame.draw.line(surf, tone(body, 0.22), (x + 1, stone.top),
                             (stone.right - 3, stone.top))
            surf.set_at((stone.right - 1, stone.bottom - 1), STONE.dark)
            x += width
    _grass_border(surf, near, STONE, variant)
    return scale(surf)


# ── Interior floors ──────────────────────────────────────────────────────────

def _wall_shade(surf: pygame.Surface, under_wall: bool) -> None:
    """Soft shadow along the top of a floor tile that lies at the foot of a wall."""
    if under_wall:
        for y, strength in enumerate((0.75, 0.55, 0.35, 0.15)):
            cast_shade(surf, (0, y, T, 1), strength)


@cached
def clay_floor(under_wall: bool = False, variant: int = 0) -> pygame.Surface:
    """Packed clay, swept smooth: the floor of an ordinary house."""
    surf = _soil(CLAY_FLOOR, "clay", variant, 0.26)
    rng = seeded("clay", variant)
    if variant % 4 == 1:                                   # a hairline crack
        x, y = rng.randrange(3, 8), rng.randrange(4, 10)
        for dx, dy in ((0, 0), (1, 1), (2, 1), (3, 2), (4, 2), (4, 3)):
            surf.set_at((x + dx, y + dy), lerp(CLAY_FLOOR.deep, CLAY_FLOOR.dark, 0.5))
    elif variant % 4 == 2:                                 # a few bits of straw
        x, y = rng.randrange(2, 10), rng.randrange(3, 12)
        pygame.draw.line(surf, CLAY_FLOOR.glow, (x, y), (x + 2, y + 1))
        surf.set_at((x + 4, y), CLAY_FLOOR.glow)
    _wall_shade(surf, under_wall)
    return scale(surf)


@cached
def plank_floor(under_wall: bool = False, variant: int = 0) -> pygame.Surface:
    """Wooden boards (upper rooms, ships, the inn)."""
    surf = pygame.Surface((T, T))
    rng = seeded("planks", variant)
    for i, y in enumerate(range(0, T, 4)):
        pygame.draw.rect(surf, PLANKS.mid, (0, y, T, 4))
        pygame.draw.line(surf, PLANKS.light, (0, y), (T - 1, y))
        pygame.draw.line(surf, PLANKS.dark, (0, y + 3), (T - 1, y + 3))
        grain = rng.randrange(2, 9)
        pygame.draw.line(surf, PLANKS.dark, (grain, y + 1 + i % 2), (grain + 3, y + 1 + i % 2))
        if (i + variant) % 3 == 0:                         # a joint with its two nails
            joint = rng.randrange(3, T - 3)
            pygame.draw.line(surf, PLANKS.deep, (joint, y), (joint, y + 2))
            for x in (joint - 2, joint + 2):
                surf.set_at((x, y + 1), PLANKS.deep)
    _wall_shade(surf, under_wall)
    return scale(surf)


@cached
def marble_floor(near: Edges = (False,) * 4, variant: int = 0) -> pygame.Surface:
    """Large marble slabs, framed along the walls by an inlaid border of blue and gold."""
    top, right, bottom, left = near
    surf = pygame.Surface((T, T))
    rng = seeded("marble", variant)
    slab = lerp(MARBLE.mid, (MARBLE.light, MARBLE.dark, OCHRE.glow)[variant % 3],
                (0.25, 0.14, 0.18)[variant % 3])
    surf.fill(slab)
    if variant % 5 < 3:                                    # a short wandering vein
        x, y = rng.randrange(4, 11), rng.randrange(2, 5)
        lean = 1 if variant % 2 else -1
        for _ in range(rng.randint(5, 9)):
            surf.set_at((max(1, min(T - 2, x)), y), lerp(slab, MARBLE.dark, 0.6))
            x += rng.choice((0, lean, lean))
            y += 1
    joint, lit = lerp(slab, MARBLE.deep, 0.5), lerp(slab, MARBLE.glow, 0.6)
    pygame.draw.line(surf, lit, (0, 0), (T - 2, 0))
    pygame.draw.line(surf, lit, (0, 0), (0, T - 2))
    pygame.draw.line(surf, joint, (0, T - 1), (T - 1, T - 1))
    pygame.draw.line(surf, joint, (T - 1, 0), (T - 1, T - 1))

    if left and right:                                     # a doorway, not a room
        left = right = False
    for inset, color in ((5, BLUE_PAINT.mid), (6, BLUE_PAINT.dark), (8, GOLD.mid)):
        x0, x1 = inset if left else 0, T - 1 - inset if right else T - 1
        y0, y1 = inset if top else 0, T - 1 - inset if bottom else T - 1
        for present, start, stop in ((top, (x0, y0), (x1, y0)), (bottom, (x0, y1), (x1, y1)),
                                     (left, (x0, y0), (x0, y1)), (right, (x1, y0), (x1, y1))):
            if present:
                pygame.draw.line(surf, color, start, stop)
    _wall_shade(surf, top)
    return scale(surf)


# ── Interior walls ───────────────────────────────────────────────────────────
# Rooms are cut away: the back wall shows its face (two or more tiles high),
# the other walls only their cut edge, drawn by the ``wall_top`` tiles that
# surround the room. Everything beyond is black.

_KEY = (                # a Greek key that repeats twice per tile
    "kkkkkkk.",
    "k.....k.",
    "k.kkk.k.",
    "k...k.k.",
    "kkkkk.kk",
)


def _key_band(surf: pygame.Surface, y: int, color: Color) -> None:
    for x in range(0, T, len(_KEY[0])):
        stamp(surf, _KEY, {"k": color}, (x, y))


@cached
def wall_top(surround: Surround = (False,) * 8) -> pygame.Surface:
    """Solid black, with the wall's cut edge on every side that borders the room."""
    surf = pygame.Surface((T, T))
    surf.fill(s.COLOR_BLACK)
    top, right, bottom, left, top_right, bottom_right, bottom_left, top_left = surround
    edge, near = 4, T - 4
    strips = [(top, (0, 0, T, edge)), (bottom, (0, near, T, edge)),
              (left, (0, 0, edge, T)), (right, (near, 0, edge, T)),
              (top_right, (near, 0, edge, edge)), (bottom_right, (near, near, edge, edge)),
              (bottom_left, (0, near, edge, edge)), (top_left, (0, 0, edge, edge))]
    for present, rect in strips:
        if present:
            surf.fill(WALL_TOP, rect)
    # A lit line where the edge meets the room
    for present, rect in ((top, (0, 0, T, 1)), (bottom, (0, T - 1, T, 1)),
                          (left, (0, 0, 1, T)), (right, (T - 1, 0, 1, T))):
        if present:
            surf.fill(WALL_TOP_LIGHT, rect)
    for present, pos in ((top_right, (T - 1, 0)), (bottom_right, (T - 1, T - 1)),
                         (bottom_left, (0, T - 1)), (top_left, (0, 0))):
        if present:
            surf.set_at(pos, WALL_TOP_LIGHT)
    return scale(surf)


@cached
def plaster_wall(edges: Edges = (True, False, True, False), variant: int = 0) -> pygame.Surface:
    """Whitewashed back wall of a house: a ceiling beam, a red key and a red band at its foot."""
    top, right, bottom, left = edges
    surf = _soil(PLASTER._replace(dark=PLASTER.mid, mid=PLASTER.light, light=PLASTER.glow),
                 "plaster", variant, 0.3)
    if top:
        pygame.draw.rect(surf, WOOD.mid, (0, 0, T, 3))
        pygame.draw.line(surf, WOOD.light, (0, 0), (T - 1, 0))
        pygame.draw.line(surf, WOOD.deep, (0, 2), (T - 1, 2))
        for i, strength in enumerate((0.7, 0.55, 0.35, 0.18)):
            cast_shade(surf, (0, 3 + i, T, 1), strength)
    if bottom:
        _key_band(surf, T - 12, RED_PAINT.light)
        pygame.draw.rect(surf, RED_PAINT.mid, (0, T - 6, T, 6))
        pygame.draw.line(surf, RED_PAINT.light, (0, T - 6), (T - 1, T - 6))
        pygame.draw.line(surf, RED_PAINT.dark, (0, T - 2), (T - 1, T - 2))
        pygame.draw.line(surf, RED_PAINT.deep, (0, T - 1), (T - 1, T - 1))
    if left:
        cast_shade(surf, (0, 0, 1, T), 0.5)
    if right:
        cast_shade(surf, (T - 3, 0, 3, T), 0.35)
    return scale(surf)


@cached
def temple_wall(edges: Edges = (True, False, True, False), variant: int = 0) -> pygame.Surface:
    """Dressed marble blocks under a blue and gold key frieze, on a painted base course."""
    top, right, bottom, left = edges
    surf = _soil(MARBLE._replace(dark=lerp(MARBLE.mid, MARBLE.dark, 0.3)), "ashlar", variant, 0.3)
    for i, y in enumerate((0, 8)):                         # two courses, joints staggered
        pygame.draw.line(surf, MARBLE.light, (0, y), (T - 1, y))
        pygame.draw.line(surf, lerp(MARBLE.mid, MARBLE.dark, 0.8), (0, y + 7), (T - 1, y + 7))
        x = 3 if i else 11
        pygame.draw.line(surf, lerp(MARBLE.mid, MARBLE.dark, 0.8), (x, y), (x, y + 7))
        pygame.draw.line(surf, MARBLE.light, (x + 1, y + 1), (x + 1, y + 6))
    if top:
        pygame.draw.rect(surf, BLUE_PAINT.dark, (0, 0, T, 9))
        pygame.draw.line(surf, GOLD.light, (0, 0), (T - 1, 0))
        _key_band(surf, 2, GOLD.light)
        pygame.draw.line(surf, GOLD.mid, (0, 8), (T - 1, 8))
        for i, strength in enumerate((0.6, 0.4, 0.2)):
            cast_shade(surf, (0, 9 + i, T, 1), strength)
    if bottom:
        pygame.draw.rect(surf, RED_PAINT.dark, (0, T - 6, T, 6))
        pygame.draw.line(surf, GOLD.mid, (0, T - 7), (T - 1, T - 7))
        pygame.draw.line(surf, RED_PAINT.mid, (0, T - 6), (T - 1, T - 6))
        pygame.draw.line(surf, RED_PAINT.deep, (0, T - 1), (T - 1, T - 1))
    if left:
        cast_shade(surf, (0, 0, 1, T), 0.5)
    if right:
        cast_shade(surf, (T - 3, 0, 3, T), 0.35)
    return scale(surf)


# ── Registry ─────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class GroundType:
    """How one ground tile id looks and behaves.

    Attributes:
        name: for people (error messages, tools).
        draw: ``(surround, roll) -> scaled sprite``. ``surround`` says which of
            the 8 neighbours count as an edge (see ``edge_ids``); ``roll`` is a
            stable number per map position, for picking a variant.
        edge_ids: neighbouring tile ids that count as an edge; None means any
            other id. The outside of the map never does.
        spill: ``(spilling, surround, roll) -> scaled overlay`` of the material that comes
            over this tile's rim from the neighbours with one of the ``spill_ids``.
        bare: footsteps sound firm and kick up dust.
        solid: blocks movement (walls, later deep water and cliffs).
    """

    name: str
    draw: Callable[[Surround, int], pygame.Surface]
    edge_ids: frozenset[int] | None = None
    spill: Callable[[Surround, Surround, int], pygame.Surface] | None = None
    spill_ids: frozenset[int] = frozenset()
    bare: bool = False
    solid: bool = False


def _pick(roll: int, count: int) -> int:
    """A variant for a map position; mixing the bits hides the pattern a plain modulo shows."""
    mixed = ((roll ^ roll >> 15) * 0x2C1B3C6D) & 0xFFFFFFFF
    mixed = ((mixed ^ mixed >> 12) * 0x297A2D39) & 0xFFFFFFFF
    return (mixed ^ mixed >> 15) % count


def _grass_variant(roll: int) -> int:
    """Flowers and dry bare spots are the rarer variants."""
    if _pick(roll, 11) == 0:
        return _FLOWERS_FROM + _pick(roll, 7) % 2
    return _BARE_FROM if _pick(roll, 17) == 0 else _pick(roll, _FLOWERS_FROM)


GRASS_ID, PATH_ID, EARTH_ID, COBBLE_ID = 0, 1, 2, 3
CLAY_ID, PLANK_ID, MARBLE_ID = 4, 5, 6
WALL_TOP_ID, PLASTER_WALL_ID, TEMPLE_WALL_ID = 7, 8, 9
_BY_GRASS = frozenset({GRASS_ID})
_BY_WALL = frozenset({WALL_TOP_ID, PLASTER_WALL_ID, TEMPLE_WALL_ID})

GROUND_TYPES: dict[int, GroundType] = {
    # Outdoors: paths, earth and cobbles get a grass fringe
    GRASS_ID: GroundType("grass", lambda near, roll: grass(_grass_variant(roll)), _BY_GRASS),
    PATH_ID: GroundType("path", lambda near, roll: dirt_path(near, _pick(roll, 5)), _BY_GRASS,
                        spill=lambda spilling, near, roll: earth_over_path(
                            spilling, near, _pick(roll, 5)),
                        spill_ids=frozenset({EARTH_ID}), bare=True),
    EARTH_ID: GroundType("earth", lambda near, roll: earth(near, _pick(roll, 7)), _BY_GRASS,
                         bare=True),
    COBBLE_ID: GroundType("cobble", lambda near, roll: cobble(near, _pick(roll, 4)), _BY_GRASS),
    # Interiors
    CLAY_ID: GroundType("clay floor", lambda near, roll: clay_floor(near[0], _pick(roll, 8)),
                        _BY_WALL),
    PLANK_ID: GroundType("plank floor", lambda near, roll: plank_floor(near[0], _pick(roll, 5)),
                         _BY_WALL),
    MARBLE_ID: GroundType("marble floor",
                          lambda near, roll: marble_floor(near[:4], _pick(roll, 10)), _BY_WALL),
    WALL_TOP_ID: GroundType("wall top", lambda near, roll: wall_top(near), solid=True),
    PLASTER_WALL_ID: GroundType("plaster wall",
                                lambda near, roll: plaster_wall(near[:4], _pick(roll, 4)),
                                solid=True),
    TEMPLE_WALL_ID: GroundType("temple wall",
                               lambda near, roll: temple_wall(near[:4], _pick(roll, 4)),
                               solid=True),
}
