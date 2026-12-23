"""The old terrace stone wall, and the shadows of things that are not on the pixel grid yet."""

from __future__ import annotations

import pygame

import settings as s
from systems.sprites import details
from systems.sprites.palette import FOLIAGE, STONE, Ramp, cast_shade, ramp, tone
from systems.sprites.pixel_art import cached, canvas, lerp, scale, seeded

T = s.TILE_SIZE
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


def small_shadow(w: int, h: int, variant: int = 0) -> Shapes:
    pw, ph = w * T, h * T
    return [("ellipse", (2, ph - 5, pw, 5))]
