"""Ground tiles (16×16) and their registry: outdoor ground, floors, interior walls.

``GROUND_TYPES`` maps the tile ids used in map JSON to how a tile looks and
behaves; a new biome's tiles are new entries there. Map objects live in
structures.py, nature.py and furniture.py.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import pygame

import settings as s
from systems.sprites.pixel_art import cached, scale, seeded, shade, speckle

T = s.TILE_SIZE

# ── Palette ──────────────────────────────────────────────────────────────────
# Late-summer Greece: olive-tinted grass, sun-dried straw, ochre earth
GRASS = (118, 134, 70)
GRASS_DARK = (96, 112, 58)
GRASS_LIGHT = (142, 154, 86)
STRAW = (176, 164, 100)
DIRT = (208, 184, 136)
DIRT_DARK = (184, 158, 112)
DIRT_LIGHT = (226, 206, 160)
EARTH = (176, 150, 106)
EARTH_DARK = (150, 124, 86)
EARTH_LIGHT = (196, 172, 126)
PEBBLE = (160, 142, 108)
PEBBLE_LIGHT = (204, 192, 166)
FLOWERS = ((242, 236, 220), (240, 200, 70), (200, 110, 150), (170, 140, 210))

COBBLE = (158, 148, 128)
COBBLE_JOINT = (118, 106, 88)
CLAY = (188, 152, 112)
CLAY_DARK = (168, 132, 96)
CLAY_LIGHT = (204, 170, 130)
PLANK = (150, 108, 74)
PLANK_DARK = (112, 76, 52)
PLANK_LIGHT = (176, 134, 94)
SLAB = (222, 216, 204)
SLAB_VEIN = (202, 194, 184)
SLAB_JOINT = (178, 168, 160)
SLAB_LIGHT = (240, 236, 226)
SLAB_ACCENT = (110, 134, 164)
WALL_TOP = (92, 76, 70)                 # the cut edge of an interior wall
WALL_TOP_LIGHT = (134, 114, 102)
PLASTER = (232, 220, 194)
PLASTER_LIGHT = (246, 238, 218)
PLASTER_SHADE = (206, 190, 160)
DADO = (172, 88, 66)                    # painted band along the foot of a house wall
ASHLAR = (226, 220, 208)
ASHLAR_JOINT = (184, 176, 168)
FRIEZE = (62, 98, 150)
FRIEZE_GOLD = (212, 168, 68)

Edges = tuple[bool, bool, bool, bool]   # (top, right, bottom, left) borders other ground
# The same, followed by the corners (top right, bottom right, bottom left, top left)
Surround = tuple[bool, bool, bool, bool, bool, bool, bool, bool]


# ── Ground tiles (16×16) ─────────────────────────────────────────────────────

@cached
def grass(variant: int = 0) -> pygame.Surface:
    """Olive-tinted grass. Variants: 0–2 plain, 3 wildflowers, 4 dry with a bare spot."""
    surf = pygame.Surface((T, T))
    surf.fill(GRASS)
    rng = seeded("grass", variant)
    if variant == 4:
        spot = pygame.Rect(rng.randrange(2, 7), rng.randrange(3, 8), rng.randint(5, 8), 4)
        pygame.draw.ellipse(surf, EARTH, spot)
        speckle(surf, rng, EARTH_DARK, 4, spot.inflate(-2, -1))
    # Small "v" shaped blades, a few straw-dry ones
    for _ in range(6):
        x, y = rng.randrange(1, T - 1), rng.randrange(1, T - 1)
        color = STRAW if rng.random() < 0.2 else GRASS_DARK
        surf.set_at((x - 1, y), color)
        surf.set_at((x + 1, y), color)
        surf.set_at((x, y + 1), GRASS_DARK)
    speckle(surf, rng, GRASS_LIGHT, 5)
    if variant == 3:
        for color in rng.sample(FLOWERS, 3):
            x, y = rng.randrange(2, T - 2), rng.randrange(2, T - 2)
            surf.set_at((x, y), color)
            surf.set_at((x, y + 1), GRASS_DARK)
    return scale(surf)


def _fringe(surf: pygame.Surface, rng, edges: Edges, shadow: tuple) -> None:
    """Ragged grass along the sides that border grass, with a darker lip."""
    top, right, bottom, left = edges
    for i in range(T):
        depth = 1 + (rng.random() < 0.45) + (rng.random() < 0.15)
        if top:
            pygame.draw.line(surf, GRASS, (i, 0), (i, depth - 1))
            surf.set_at((i, depth), shadow)
        if bottom:
            pygame.draw.line(surf, GRASS, (i, T - depth), (i, T - 1))
        if left:
            pygame.draw.line(surf, GRASS, (0, i), (depth - 1, i))
            surf.set_at((depth, i), shadow)
        if right:
            pygame.draw.line(surf, GRASS, (T - depth, i), (T - 1, i))


@cached
def dirt_path(edges: Edges = (False,) * 4) -> pygame.Surface:
    """Packed, sun-bleached footpath."""
    surf = pygame.Surface((T, T))
    surf.fill(DIRT)
    rng = seeded("dirt", edges)
    speckle(surf, rng, DIRT_DARK, 10)
    speckle(surf, rng, DIRT_LIGHT, 8)
    for _ in range(2):
        x, y = rng.randrange(2, T - 3), rng.randrange(2, T - 3)
        pygame.draw.rect(surf, PEBBLE, (x, y, 2, 1))
        surf.set_at((x, y + 1), DIRT_DARK)
    _fringe(surf, rng, edges, DIRT_DARK)
    return scale(surf)


@cached
def earth(edges: Edges = (False,) * 4, variant: int = 0) -> pygame.Surface:
    """Dry ochre earth with pebbles and a few stubborn grass tufts."""
    surf = pygame.Surface((T, T))
    surf.fill(EARTH)
    rng = seeded("earth", edges, variant)
    speckle(surf, rng, EARTH_DARK, 14)
    speckle(surf, rng, EARTH_LIGHT, 10)
    for _ in range(rng.randint(1, 3)):
        x, y = rng.randrange(1, T - 2), rng.randrange(1, T - 2)
        surf.set_at((x, y), PEBBLE_LIGHT)
        surf.set_at((x + 1, y), PEBBLE)
        surf.set_at((x, y + 1), EARTH_DARK)
    for _ in range(rng.randint(0, 2)):   # sparse tufts
        x, y = rng.randrange(2, T - 2), rng.randrange(2, T - 2)
        surf.set_at((x - 1, y), GRASS)
        surf.set_at((x + 1, y), STRAW)
        surf.set_at((x, y + 1), GRASS_DARK)
    _fringe(surf, rng, edges, EARTH_DARK)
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
def cobble(edges: Edges = (False,) * 4, variant: int = 0) -> pygame.Surface:
    """Worn cobblestones (agora, harbor)."""
    surf = pygame.Surface((T, T))
    surf.fill(COBBLE_JOINT)
    rng = seeded("cobble", edges, variant)
    for row in range(4):
        x = -2 if row % 2 else 0
        while x < T:
            width = rng.randint(4, 6)
            tone = shade(COBBLE, rng.uniform(-0.12, 0.14))
            pygame.draw.rect(surf, tone, (x, row * 4, width - 1, 3), border_radius=1)
            pygame.draw.line(surf, shade(tone, 0.2), (x + 1, row * 4), (x + width - 3, row * 4))
            x += width
    _fringe(surf, rng, edges, COBBLE_JOINT)
    return scale(surf)


# ── Interior floors ──────────────────────────────────────────────────────────

def _wall_shade(surf: pygame.Surface, under_wall: bool) -> None:
    """Soft shadow along the top of a floor tile that lies at the foot of a wall."""
    if under_wall:
        for y, alpha in ((0, 90), (1, 60), (2, 30)):
            line = pygame.Surface((T, 1), pygame.SRCALPHA)
            line.fill((40, 28, 30, alpha))
            surf.blit(line, (0, y))


@cached
def clay_floor(under_wall: bool = False, variant: int = 0) -> pygame.Surface:
    """Packed clay, swept smooth: the floor of an ordinary house."""
    surf = pygame.Surface((T, T))
    surf.fill(CLAY)
    rng = seeded("clay", variant)
    speckle(surf, rng, CLAY_DARK, 7)
    speckle(surf, rng, CLAY_LIGHT, 6)
    if variant == 1:                                       # a hairline crack
        x, y = rng.randrange(3, 8), rng.randrange(3, 10)
        for dx, dy in ((0, 0), (1, 1), (2, 1), (3, 2), (4, 2)):
            surf.set_at((x + dx, y + dy), CLAY_DARK)
    _wall_shade(surf, under_wall)
    return scale(surf)


@cached
def plank_floor(under_wall: bool = False, variant: int = 0) -> pygame.Surface:
    """Wooden boards (upper rooms, ships, the inn)."""
    surf = pygame.Surface((T, T))
    rng = seeded("planks", variant)
    for i, y in enumerate(range(0, T, 4)):
        tone = shade(PLANK, rng.uniform(-0.08, 0.08))
        pygame.draw.rect(surf, tone, (0, y, T, 4))
        pygame.draw.line(surf, PLANK_LIGHT, (0, y), (T - 1, y))
        pygame.draw.line(surf, PLANK_DARK, (0, y + 3), (T - 1, y + 3))
        joint = (i * 7 + variant * 5) % T
        pygame.draw.line(surf, PLANK_DARK, (joint, y), (joint, y + 3))
        surf.set_at(((joint + 2) % T, y + 1), PLANK_DARK)   # nail
    _wall_shade(surf, under_wall)
    return scale(surf)


@cached
def marble_floor(under_wall: bool = False, variant: int = 0) -> pygame.Surface:
    """Large marble slabs, one per tile; variant 3 has an inlaid blue diamond."""
    surf = pygame.Surface((T, T))
    rng = seeded("marble", variant)
    surf.fill(shade(SLAB, rng.uniform(-0.03, 0.03)))
    if variant != 1:                                       # a short wandering vein
        lean = 1 if variant == 0 else -1
        x, y = rng.randrange(4, 11), rng.randrange(2, 5)
        for _ in range(rng.randint(5, 9)):
            surf.set_at((max(1, min(T - 2, x)), y), SLAB_VEIN)
            x += rng.choice((0, lean, lean))
            y += 1
    pygame.draw.line(surf, SLAB_LIGHT, (0, 0), (T - 2, 0))
    pygame.draw.line(surf, SLAB_LIGHT, (0, 0), (0, T - 2))
    pygame.draw.line(surf, SLAB_JOINT, (0, T - 1), (T - 1, T - 1))
    pygame.draw.line(surf, SLAB_JOINT, (T - 1, 0), (T - 1, T - 1))
    if variant == 3:
        pygame.draw.polygon(surf, SLAB_ACCENT, [(7, 4), (10, 7), (7, 10), (4, 7)])
        pygame.draw.line(surf, shade(SLAB_ACCENT, 0.3), (7, 4), (4, 7))
    _wall_shade(surf, under_wall)
    return scale(surf)


# ── Interior walls ───────────────────────────────────────────────────────────
# Rooms are cut away: the back wall shows its face (two or more tiles high),
# the other walls only their cut edge, drawn by the ``wall_top`` tiles that
# surround the room. Everything beyond is black.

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
    """Whitewashed back wall of a house, with a painted red band at its foot."""
    top, right, bottom, left = edges
    surf = pygame.Surface((T, T))
    surf.fill(PLASTER)
    rng = seeded("plaster", variant)
    speckle(surf, rng, PLASTER_LIGHT, 8)
    speckle(surf, rng, PLASTER_SHADE, 5)
    if top:                                                # shade under the ceiling beam
        pygame.draw.rect(surf, PLANK_DARK, (0, 0, T, 2))
        pygame.draw.line(surf, PLANK_LIGHT, (0, 0), (T - 1, 0))
        pygame.draw.line(surf, PLASTER_SHADE, (0, 2), (T - 1, 2))
    if bottom:
        pygame.draw.rect(surf, DADO, (0, T - 6, T, 6))
        pygame.draw.line(surf, PLASTER_LIGHT, (0, T - 8), (T - 1, T - 8))
        pygame.draw.line(surf, shade(DADO, -0.35), (0, T - 7), (T - 1, T - 7))
        pygame.draw.line(surf, shade(DADO, 0.2), (0, T - 6), (T - 1, T - 6))
        pygame.draw.line(surf, shade(DADO, -0.4), (0, T - 1), (T - 1, T - 1))
    if left:
        pygame.draw.line(surf, PLASTER_SHADE, (0, 0), (0, T - 1))
    if right:
        pygame.draw.rect(surf, PLASTER_SHADE, (T - 2, 0, 2, T - 6 if bottom else T))
    return scale(surf)


@cached
def temple_wall(edges: Edges = (True, False, True, False), variant: int = 0) -> pygame.Surface:
    """Dressed marble blocks under a blue and gold frieze, on a dark base course."""
    top, right, bottom, left = edges
    surf = pygame.Surface((T, T))
    surf.fill(ASHLAR)
    rng = seeded("ashlar", variant)
    speckle(surf, rng, SLAB_VEIN, 6)
    for i, y in enumerate((0, 8)):                         # two courses, joints staggered
        pygame.draw.line(surf, SLAB_LIGHT, (0, y), (T - 1, y))
        pygame.draw.line(surf, ASHLAR_JOINT, (0, y + 7), (T - 1, y + 7))
        x = 3 if i else 11
        pygame.draw.line(surf, ASHLAR_JOINT, (x, y), (x, y + 7))
    if top:
        pygame.draw.rect(surf, FRIEZE, (0, 0, T, 7))
        pygame.draw.line(surf, FRIEZE_GOLD, (0, 0), (T - 1, 0))
        pygame.draw.line(surf, FRIEZE_GOLD, (0, 6), (T - 1, 6))
        for x in range(0, T, 8):                           # running meander
            pygame.draw.lines(surf, SLAB_LIGHT, False,
                              [(x, 4), (x, 2), (x + 5, 2), (x + 5, 4), (x + 3, 4)])
        pygame.draw.line(surf, ASHLAR_JOINT, (0, 7), (T - 1, 7))
    if bottom:
        pygame.draw.rect(surf, shade(FRIEZE, -0.35), (0, T - 4, T, 4))
        pygame.draw.line(surf, FRIEZE_GOLD, (0, T - 5), (T - 1, T - 5))
    if left:
        pygame.draw.line(surf, ASHLAR_JOINT, (0, 0), (0, T - 1))
    if right:
        pygame.draw.rect(surf, ASHLAR_JOINT, (T - 2, 7 if top else 0, 2, T))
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
        bare: footsteps sound firm and kick up dust.
        solid: blocks movement (walls, later deep water and cliffs).
    """

    name: str
    draw: Callable[[Surround, int], pygame.Surface]
    edge_ids: frozenset[int] | None = None
    bare: bool = False
    solid: bool = False


def _grass_variant(roll: int) -> int:
    """Flowers and dry bare spots are the rarer variants."""
    return 3 if roll % 11 == 0 else 4 if roll % 13 == 0 else roll % 3


GRASS_ID, PATH_ID, EARTH_ID, COBBLE_ID = 0, 1, 2, 3
CLAY_ID, PLANK_ID, MARBLE_ID = 4, 5, 6
WALL_TOP_ID, PLASTER_WALL_ID, TEMPLE_WALL_ID = 7, 8, 9
_BY_GRASS = frozenset({GRASS_ID})
_BY_WALL = frozenset({WALL_TOP_ID, PLASTER_WALL_ID, TEMPLE_WALL_ID})

GROUND_TYPES: dict[int, GroundType] = {
    # Outdoors: paths, earth and cobbles get a grass fringe
    GRASS_ID: GroundType("grass", lambda near, roll: grass(_grass_variant(roll)), _BY_GRASS),
    PATH_ID: GroundType("path", lambda near, roll: dirt_path(near[:4]), _BY_GRASS, bare=True),
    EARTH_ID: GroundType("earth", lambda near, roll: earth(near[:4], roll % 4), _BY_GRASS,
                         bare=True),
    COBBLE_ID: GroundType("cobble", lambda near, roll: cobble(near[:4], roll % 4), _BY_GRASS),
    # Interiors
    CLAY_ID: GroundType("clay floor", lambda near, roll: clay_floor(near[0], roll % 4), _BY_WALL),
    PLANK_ID: GroundType("plank floor", lambda near, roll: plank_floor(near[0], roll % 3),
                         _BY_WALL),
    MARBLE_ID: GroundType("marble floor", lambda near, roll: marble_floor(near[0], roll % 3),
                          _BY_WALL),
    WALL_TOP_ID: GroundType("wall top", lambda near, roll: wall_top(near), solid=True),
    PLASTER_WALL_ID: GroundType("plaster wall",
                                lambda near, roll: plaster_wall(near[:4], roll % 3), solid=True),
    TEMPLE_WALL_ID: GroundType("temple wall",
                               lambda near, roll: temple_wall(near[:4], roll % 3), solid=True),
}
