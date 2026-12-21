"""Built things in the village and the garden: terrace walls, fences, the well, jars.

Walls are baked into the ground layer. Fences are drawn per tile (``fence_piece``) and
connect to neighbouring fence tiles, so corners, ends and junctions get proper posts.
Houses are in house.py, the temple in temple.py.
"""

from __future__ import annotations

import pygame

import settings as s
from systems.sprites import details
from systems.sprites.palette import (
    CLAY, FOLIAGE, INK, STONE, WOOD, Ramp, cast_shade, ramp, tone,
)
from systems.sprites.pixel_art import cached, canvas, lerp, outline, scale, seeded, stamp

T = s.TILE_SIZE
FENCE = ramp((178, 150, 110))
WATER = Ramp((24, 36, 60), (34, 56, 84), (48, 82, 108), (92, 134, 150), (176, 208, 206))
MOSS = (104, 122, 72)
FIELDSTONES = (STONE, ramp((164, 142, 114)), ramp((148, 144, 134)), ramp((170, 154, 126)))

Shapes = list[tuple[str, tuple[int, int, int, int]]]


def building_shadow(w: int, h: int, variant: int = 0) -> Shapes:
    pw, ph = w * T, h * T
    return [("rect", (5, ph, pw - 5, 3)), ("rect", (pw - 4, ph // 2, 6, ph // 2 + 3))]


# ── Terrace stone wall ───────────────────────────────────────────────────────

def _fieldstone(surf: pygame.Surface, rect: pygame.Rect, colors: Ramp, level: int) -> None:
    """One rough stone, lit on its top-left edge; ``level`` shifts it darker or lighter."""
    def at(i: int) -> tuple:
        return colors[max(0, min(4, i + level))]
    pygame.draw.rect(surf, at(2), rect, border_radius=2)
    pygame.draw.line(surf, at(3), (rect.left + 1, rect.top), (rect.right - 3, rect.top))
    pygame.draw.line(surf, at(3), (rect.left, rect.top + 1), (rect.left, rect.bottom - 3))
    pygame.draw.line(surf, at(1), (rect.left + 1, rect.bottom - 1),
                     (rect.right - 2, rect.bottom - 1))
    if rect.w > 6 and rect.h > 4:                    # a chipped face
        surf.set_at((rect.left + 2, rect.top + 1), at(3))
        pygame.draw.line(surf, at(1), (rect.right - 3, rect.top + 2),
                         (rect.right - 2, rect.bottom - 2))


@cached
def stone_wall(w: int, h: int, variant: int = 0) -> pygame.Surface:
    """Dry-stone terrace wall: capstones and a face of rough fieldstones.

    On walls taller than the face, the top stays transparent so the map's
    grass reads as the raised bank behind the wall.
    """
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("stone_wall", w, h, variant)
    face_h = min(ph - 5, 27)
    cap_y = ph - face_h - 5

    # Face: big stones first, then smaller ones into the gaps, mortarless dark joints
    face = pygame.Rect(0, cap_y + 5, pw, face_h)
    pygame.draw.rect(surf, STONE.deep, face)
    taken = pygame.mask.Mask((pw, ph))
    tries = pw * face.h
    for attempt in range(tries):
        big = attempt < tries // 4
        rect = pygame.Rect(rng.randrange(-4, pw - 2), rng.randrange(face.top - 2, ph - 2),
                           rng.randint(8, 13) if big else rng.randint(3, 7),
                           rng.randint(5, 7) if big else rng.randint(3, 5)).clip(face)
        if rect.w < 3 or rect.h < 3:
            continue
        probe = pygame.mask.Mask((rect.w + 1, rect.h + 1), fill=True)
        if taken.overlap(probe, (rect.x - 1, rect.y - 1)):
            continue
        taken.draw(pygame.mask.Mask(rect.size, fill=True), rect.topleft)
        depth = (rect.centery - face.top) / face.h
        _fieldstone(surf, rect, rng.choice(FIELDSTONES), -1 if rng.random() < depth * 0.6 else 0)
        if depth > 0.5 and rng.random() < 0.3:       # moss on damp lower stones
            pygame.draw.line(surf, MOSS, (rect.left + 1, rect.top), (rect.left + 3, rect.top))
            surf.set_at((rect.left + 1, rect.top + 1), lerp(MOSS, STONE.dark, 0.5))
    for _ in range(pw * face.h // 8):                # chinking stones in the larger gaps
        x, y = rng.randrange(1, pw - 2), rng.randrange(face.top + 1, ph - 1)
        if not taken.get_at((x, y)) and not taken.get_at((x + 1, y)):
            pygame.draw.line(surf, STONE.dark, (x, y), (x + 1, y))
    for i, strength in enumerate((0.9, 0.7, 0.4)):
        cast_shade(surf, (0, face.top + i, pw, 1), strength)

    # Capstones: flat slabs seen from above, with weeds poking up behind
    if cap_y > 1:
        for _ in range(w * 2):
            gx, height = rng.randrange(1, pw - 2), rng.randint(1, 3)
            for i in range(height):
                surf.set_at((gx, cap_y - 1 - i), FOLIAGE[1 + min(2, i)])
            surf.set_at((gx + 1, cap_y - 1), FOLIAGE.mid)
    x = -rng.randint(0, 6)
    while x < pw:
        slab = rng.randint(9, 16)
        colors = rng.choice(FIELDSTONES)
        pygame.draw.rect(surf, colors.light, (x, cap_y, slab - 1, 3), border_radius=1)
        pygame.draw.line(surf, colors.glow, (x + 1, cap_y), (x + slab - 5, cap_y))
        pygame.draw.line(surf, colors.dark, (x, cap_y + 3), (x + slab - 2, cap_y + 3))
        pygame.draw.line(surf, STONE.deep, (x + slab - 1, cap_y), (x + slab - 1, cap_y + 3))
        x += slab
    pygame.draw.line(surf, tone(STONE.deep, -0.35), (0, cap_y + 4), (pw, cap_y + 4))

    for _ in range(w // 4):                          # ivy hanging over the edge
        x, reach = rng.randrange(6, pw - 6), rng.randint(2, 4)
        for i in range(reach):
            details.leaf_clump(surf, rng, (x + rng.uniform(-2, 2), cap_y + 2 + i * 3.4),
                               3.8 - i * 0.6, details.IVY)
    if w >= 4:                                       # a flowering caper bush in a joint
        spot = (rng.randrange(8, pw - 8), face.top + rng.randint(6, max(7, face_h - 9)))
        details.leaf_clump(surf, rng, spot, 3.4)
        details.blossoms(surf, rng, spot, 2.5, details.MYRTLE, 3)
    return scale(surf)


def stone_wall_shadow(w: int, h: int, variant: int = 0) -> Shapes:
    pw, ph = w * T, h * T
    return [("rect", (2, ph, pw - 1, 3))]


# ── Fences (connected per tile) ──────────────────────────────────────────────

Links = tuple[bool, bool, bool, bool]   # (north, east, south, west) neighbours


def _post(surf: pygame.Surface, heavy: bool) -> None:
    if heavy:
        # Corner and end posts: stout, with a pointed cap and a rope lashing
        pygame.draw.rect(surf, FENCE.mid, (6, 3, 5, 11))
        pygame.draw.line(surf, FENCE.light, (6, 3), (6, 13))
        pygame.draw.line(surf, FENCE.dark, (9, 3), (9, 13))
        pygame.draw.line(surf, FENCE.deep, (10, 3), (10, 13))
        pygame.draw.line(surf, FENCE.glow, (7, 2), (9, 2))
        surf.set_at((8, 1), FENCE.glow)
        surf.set_at((7, 9), FENCE.dark)
        for y, color in ((6, WOOD.dark), (7, WOOD.glow)):
            pygame.draw.line(surf, color, (6, y), (10, y))
    else:
        pygame.draw.rect(surf, FENCE.mid, (7, 3, 3, 11))
        pygame.draw.line(surf, FENCE.light, (7, 3), (7, 13))
        pygame.draw.line(surf, FENCE.dark, (9, 3), (9, 13))
        pygame.draw.line(surf, FENCE.glow, (7, 3), (9, 3))
    left, right = (6, 10) if heavy else (7, 9)
    pygame.draw.line(surf, FENCE.deep, (left, 13), (right, 13))


@cached
def fence_piece(links: Links, variant: int = 0) -> pygame.Surface:
    """One fence tile: a post with rails toward each linked neighbour."""
    surf = pygame.Surface((T, T), pygame.SRCALPHA)
    north, east, south, west = links
    horizontal, vertical = east or west, north or south

    if vertical:
        y0, y1 = (0 if north else 6), (T if south else 12)
        pygame.draw.rect(surf, FENCE.mid, (7, y0, 3, y1 - y0))
        pygame.draw.line(surf, FENCE.light, (7, y0), (7, y1 - 1))
        pygame.draw.line(surf, FENCE.dark, (9, y0), (9, y1 - 1))
    if horizontal:
        x0, x1 = (0 if west else 8), (T if east else 9)
        for rail_y in (5, 9):
            pygame.draw.line(surf, FENCE.light, (x0, rail_y), (x1 - 1, rail_y))
            pygame.draw.line(surf, FENCE.dark, (x0, rail_y + 1), (x1 - 1, rail_y + 1))
            for x in (3, 12):                        # grain
                if x0 <= x < x1:
                    surf.set_at((x, rail_y), FENCE.mid)
    straight = (horizontal and not vertical and east and west) or \
        (vertical and not horizontal and north and south)
    _post(surf, heavy=not straight)
    return scale(outline(surf, INK))


def fence_footprint(links: Links) -> list[tuple[int, int, int, int]]:
    north, east, south, west = links
    rects = [(6, 9, 5, 5)]
    if east or west:
        x0, x1 = (0 if west else 6), (T if east else 11)
        rects.append((x0, 9, x1 - x0, 5))
    if north or south:
        y0, y1 = (0 if north else 9), (T if south else 14)
        rects.append((6, y0, 5, y1 - y0))
    return rects


def fence_shadow(links: Links, variant: int = 0) -> Shapes:
    north, east, south, west = links
    shapes: Shapes = [("ellipse", (7, 12, 6, 3))]
    if east or west:
        x0, x1 = (1 if west else 9), (T + 1 if east else 10)
        shapes.append(("rect", (x0, 13, x1 - x0, 2)))
    if north or south:
        y0, y1 = (1 if north else 9), (T + 1 if south else 14)
        shapes.append(("rect", (10, y0, 2, y1 - y0)))
    return shapes


# ── The well and jars ────────────────────────────────────────────────────────

@cached
def well(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Round stone well-head with a carved band, under a wooden frame with rope and bucket."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rim = pygame.Rect(3, ph - 22, pw - 6, 11)
    drum = 10                                        # height of the wall below the rim

    def bulge(x: int) -> int:
        """How far the round front hangs below the rim's middle at column x."""
        k = (x + 0.5 - rim.centerx) / (rim.w / 2)
        return round((1 - min(1.0, k * k)) ** 0.5 * rim.h / 2)

    # The drum: lit on the left, coursed blocks, a painted key around its middle
    for x in range(rim.left, rim.right):
        k = (x - rim.left) / rim.w
        body = STONE[3 if k < 0.3 else 2 if k < 0.72 else 1]
        front = rim.centery + bulge(x)
        pygame.draw.line(surf, body, (x, rim.centery), (x, front + drum - 1))
        for y in (2, 8):
            surf.set_at((x, front + y), STONE.dark)
        row = ("kkkk.", "k..k.", "k.kkk")
        for dy in range(3):
            if row[dy][x % 5] == "k" and 2 < x - rim.left < rim.w - 3:
                surf.set_at((x, front + 4 + dy), CLAY.dark if k < 0.7 else CLAY.deep)
        surf.set_at((x, front + drum - 1), STONE.deep)
    # Rim and dark water
    pygame.draw.ellipse(surf, STONE.dark, rim.move(0, 1))
    pygame.draw.ellipse(surf, STONE.light, rim)
    pygame.draw.arc(surf, STONE.glow, rim, 1.5, 3.6)
    hole = rim.inflate(-6, -4)
    pygame.draw.ellipse(surf, STONE.deep, hole)
    pygame.draw.ellipse(surf, WATER.dark, hole.inflate(-2, -2).move(0, 1))
    pygame.draw.line(surf, WATER.mid, (hole.left + 4, hole.centery + 1),
                     (hole.left + 9, hole.centery + 1))
    pygame.draw.line(surf, WATER.glow, (hole.left + 5, hole.centery + 1),
                     (hole.left + 6, hole.centery + 1))
    # Frame, windlass, rope and a bronze-bound bucket
    for x in (rim.left, rim.right - 3):
        pygame.draw.rect(surf, WOOD.mid, (x, 4, 3, rim.centery - 3))
        pygame.draw.line(surf, WOOD.light, (x, 4), (x, rim.centery))
        pygame.draw.line(surf, WOOD.deep, (x + 2, 5), (x + 2, rim.centery))
    pygame.draw.rect(surf, WOOD.mid, (rim.left - 1, 2, rim.w + 2, 3))
    pygame.draw.line(surf, WOOD.glow, (rim.left - 1, 2), (rim.right - 2, 2))
    pygame.draw.line(surf, WOOD.deep, (rim.left, 4), (rim.right, 4))
    cx = pw // 2
    for y in range(5, 12):
        surf.set_at((cx, y), FENCE.light if y % 2 else FENCE.dark)
    stamp(surf, [".www.", "wllmd", "bbbbb", "wlmmd", ".mmd."],
          {"w": WOOD.glow, "l": WOOD.light, "m": WOOD.mid, "d": WOOD.dark, "b": (196, 146, 64)},
          (cx - 2, 11))
    return scale(outline(surf, INK))


def well_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    return [(3, ph - 14, pw - 6, 12)]


@cached
def amphorae(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """A few painted storage jars standing together."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    count = w * 2
    spots = [(round(5 + i * (pw - 10) / (count - 1)), (i + variant) % 2 == 0)
             for i in range(count)]
    for x, tall in sorted(spots, key=lambda spot: not spot[1]):              # tall ones behind
        details.jar(surf, x, ph - 2 - tall, tall)
    return scale(outline(surf, INK))


def amphorae_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    return [(1, ph - 6, pw - 2, 5)]


def small_shadow(w: int, h: int, variant: int = 0) -> Shapes:
    pw, ph = w * T, h * T
    return [("ellipse", (2, ph - 5, pw, 5))]
