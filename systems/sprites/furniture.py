"""Things inside a house: furniture, the hearth, the loom, rugs, and daylight at the door.

Interiors are cut-away rooms: tall pieces that stand against the back wall
(shelf, loom) are placed so that their lower tile is on the floor and the rest
covers the wall face. The temple's fittings are in sanctuary.py.
"""

from __future__ import annotations

import pygame

import settings as s
from systems.sprites import details
from systems.sprites.palette import (
    BLUE_PAINT, BRONZE, CLAY, DARKNESS, INK, LINEN, MARBLE, RED_PAINT, STONE, WOOD, Ramp,
    ramp, tone,
)
from systems.sprites.pixel_art import cached, canvas, outline, scale, seeded, stamp

T = s.TILE_SIZE

FIGS = Ramp((52, 28, 52), (82, 44, 74), (118, 64, 98), (158, 100, 134), (204, 156, 172))
BREAD = ramp((196, 138, 76))
SAFFRON = (234, 200, 130)
CLOTHS = (  # variant → (dye, pattern): blankets, rugs, the cloth on the loom
    (RED_PAINT, SAFFRON),                   # madder red
    (BLUE_PAINT, LINEN.light),              # woad blue
    (ramp((124, 130, 74)), SAFFRON),        # olive
)

Rects = list[tuple[int, int, int, int]]
Shapes = list[tuple[str, tuple[int, int, int, int]]]


def _cloth(variant: int) -> tuple[Ramp, tuple]:
    return CLOTHS[variant % len(CLOTHS)]


# ── Footprints and shadows shared by most pieces ─────────────────────────────

def base_footprint(w: int, h: int) -> Rects:
    """The lower part of the piece blocks; its top can be walked behind."""
    pw, ph = w * T, h * T
    return [(1, ph - 9, pw - 2, 8)]


def full_footprint(w: int, h: int) -> Rects:
    """Low, wide things seen from above (beds, tables, the hearth)."""
    pw, ph = w * T, h * T
    return [(1, 5, pw - 2, ph - 6)]


def post_footprint(w: int, h: int) -> Rects:
    """Slim things on one foot (signs, braziers, columns), centered."""
    pw, ph = w * T, h * T
    return [(pw // 2 - 5, ph - 7, 10, 6)]


def floor_shadow(w: int, h: int, variant: int = 0) -> Shapes:
    pw, ph = w * T, h * T
    return [("rect", (3, ph - 1, pw - 2, 2)), ("rect", (pw - 1, ph - 6, 2, 6))]


def post_shadow(w: int, h: int, variant: int = 0) -> Shapes:
    pw, ph = w * T, h * T
    return [("ellipse", (pw // 2 - 5, ph - 4, 14, 5))]


# ── Wood ─────────────────────────────────────────────────────────────────────

def beam(surf: pygame.Surface, rect: tuple[int, int, int, int], colors: Ramp = WOOD) -> None:
    """A squared timber with a lit upper-left edge and a dark lower-right one."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, colors.mid, rect)
    if rect.w >= rect.h:
        pygame.draw.line(surf, colors.light, rect.topleft, (rect.right - 1, rect.top))
        if rect.h > 1:
            pygame.draw.line(surf, colors.dark, (rect.left, rect.bottom - 1),
                             (rect.right - 1, rect.bottom - 1))
    else:
        pygame.draw.line(surf, colors.light, rect.topleft, (rect.left, rect.bottom - 1))
        pygame.draw.line(surf, colors.dark, (rect.right - 1, rect.top),
                         (rect.right - 1, rect.bottom - 1))


# ── Fire ─────────────────────────────────────────────────────────────────────

_FLAMES = [
    ["...o...",
     "...o...",
     "..oyo..",
     "..oyo.o",
     "o.oyyo.",
     ".oyYyo.",
     "royYyor",
     ".ryYyr."],
    ["..o....",
     "..oo...",
     "..oyo..",
     ".oyyo..",
     ".oyyoo.",
     "oyYyyo.",
     "royYyor",
     ".ryYyr."],
    ["....o..",
     "...oo..",
     ".o.yo..",
     "..oyyo.",
     ".oyyyo.",
     ".oyYyyo",
     "royYyor",
     ".ryYyr."],
    ["......o",
     "...o...",
     "...yo..",
     "o.oyo..",
     ".oyyyo.",
     ".oyYyo.",
     "roYYyor",
     ".ryYyr."],
]
_FLAME_PALETTE = {"r": (190, 62, 34), "o": (232, 122, 40), "y": (250, 196, 72),
                  "Y": (255, 244, 190)}
FIRE_FRAMES = len(_FLAMES)
FIRE_FRAME_MS = 140
FIRE_LIGHT = (34, (70, 38, 12))          # radius (logical px) and color of the light cast


def flame(surf: pygame.Surface, cx: int, base_y: int, frame: int) -> None:
    """One frame of a small fire whose foot is centered at (cx, base_y)."""
    rows = _FLAMES[frame % FIRE_FRAMES]
    stamp(surf, rows, _FLAME_PALETTE, (cx - 3, base_y - len(rows) + 1))


# ── Home ─────────────────────────────────────────────────────────────────────

@cached
def bed(w: int = 1, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Wooden bed with its head at the top; two tiles wide sleeps two."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    dye, pattern = _cloth(variant)
    beam(surf, (1, 6, pw - 2, ph - 8))
    pygame.draw.rect(surf, LINEN.mid, (3, 8, pw - 6, ph - 14))                # mattress
    beam(surf, (1, 2, pw - 2, 6))                                            # headboard
    for x in range(4, pw - 4, 6):
        pygame.draw.line(surf, WOOD.dark, (x, 4), (x + 2, 4))
    slot = (pw - 6) // w
    for i in range(w):                                                       # pillows
        pillow = pygame.Rect(3 + i * slot + 1, 8, slot - 2, 6)
        pygame.draw.rect(surf, LINEN.light, pillow, border_radius=2)
        pygame.draw.line(surf, LINEN.glow, (pillow.left + 1, pillow.top),
                         (pillow.right - 4, pillow.top))
        pygame.draw.line(surf, LINEN.dark, (pillow.left + 1, pillow.bottom - 1),
                         (pillow.right - 2, pillow.bottom - 1))
        pygame.draw.line(surf, LINEN.mid, (pillow.centerx - 1, pillow.top + 2),
                         (pillow.centerx + 1, pillow.top + 3))
    # Coverlet: folded back at the top, a woven key across it, soft folds down its length
    cover = pygame.Rect(2, 16, pw - 4, ph - 21)
    pygame.draw.rect(surf, dye.mid, cover)
    pygame.draw.rect(surf, dye.light, (cover.left, cover.top, 3, cover.h))
    pygame.draw.rect(surf, dye.dark, (cover.right - 3, cover.top, 3, cover.h))
    for x in range(cover.left + 6, cover.right - 4, 7):
        pygame.draw.line(surf, dye.light, (x, cover.top + 9), (x, cover.bottom - 1))
        pygame.draw.line(surf, dye.dark, (x + 1, cover.top + 10), (x + 1, cover.bottom - 1))
    pygame.draw.rect(surf, LINEN.light, (cover.left, cover.top - 1, cover.w, 3))
    pygame.draw.line(surf, LINEN.dark, (cover.left, cover.top + 1),
                     (cover.right - 1, cover.top + 1))
    band = cover.top + 3
    pygame.draw.rect(surf, dye.dark, (cover.left, band, cover.w, 5))
    details.meander(surf, cover.left + 1, cover.right - 1, band + 1, pattern)
    beam(surf, (1, ph - 6, pw - 2, 4))                                       # footboard
    for x in (1, pw - 3):
        pygame.draw.rect(surf, WOOD.deep, (x, ph - 2, 2, 1))
    return scale(outline(surf, INK))


@cached
def table(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Plank table. Variant 0 is laid (bread, olives, a jug), 1 is bare."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    top = pygame.Rect(1, 2, pw - 2, ph - 8)
    for x in (3, pw - 6):                                                    # legs
        beam(surf, (x, top.bottom, 3, 5))
    pygame.draw.rect(surf, WOOD.light, top)
    pygame.draw.line(surf, WOOD.glow, top.topleft, (top.right - 1, top.top))
    for y in range(top.top + 3, top.bottom, 3):                              # planks
        pygame.draw.line(surf, WOOD.mid, (top.left, y), (top.right - 1, y))
        surf.set_at((top.left + 5 + y * 3 % 17, y - 1), WOOD.mid)
    pygame.draw.rect(surf, WOOD.mid, (top.left, top.bottom, top.w, 2))
    pygame.draw.line(surf, WOOD.dark, (top.left, top.bottom + 1),
                     (top.right - 1, top.bottom + 1))
    if variant % 2 == 0:
        cloth = pygame.Rect(4, top.top, pw - 8, top.h + 2)                   # runner with a key
        pygame.draw.rect(surf, LINEN.light, cloth)
        pygame.draw.line(surf, LINEN.glow, cloth.topleft, (cloth.right - 1, cloth.top))
        details.meander(surf, cloth.left, cloth.right, cloth.bottom - 3, RED_PAINT.mid)
        cy = top.centery - 1
        stamp(surf, [".gllm..", "glklkm.", "lmlmlmd", ".mdddd."],            # scored loaf
              {"g": BREAD.glow, "l": BREAD.light, "m": BREAD.mid, "d": BREAD.dark,
               "k": BREAD.dark}, (6, cy - 1))
        stamp(surf, [".oxoo.", "klllmk", ".kmmk."],                          # bowl of olives
              {"o": (84, 96, 54), "x": (60, 44, 66), "k": details.GLAZE, "l": CLAY.light,
               "m": CLAY.mid}, (15, cy))
        stamp(surf, [".kk..", ".lk.k", "glmkk", "kkkkk", "lmmd.", ".kk.."],   # wine jug
              {"k": details.GLAZE, "l": CLAY.light, "g": CLAY.glow, "m": CLAY.mid,
               "d": CLAY.dark}, (pw - 10, top.top - 1))
    return scale(outline(surf, INK))


@cached
def stool(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Folding stool with a woven seat."""
    surf = canvas(w, h)
    for x0, x1, color in ((4, 11, WOOD.dark), (11, 4, WOOD.mid)):            # crossed legs
        pygame.draw.line(surf, color, (x0, 9), (x1, 14))
        pygame.draw.line(surf, WOOD.deep, (x0 + 1, 9), (x1 + 1, 14))
    pygame.draw.rect(surf, RED_PAINT.mid, (3, 5, 11, 5), border_radius=1)
    pygame.draw.line(surf, RED_PAINT.light, (3, 5), (12, 5))
    for x in range(4, 13, 3):
        pygame.draw.line(surf, SAFFRON, (x, 6), (x, 8))
    pygame.draw.line(surf, RED_PAINT.dark, (4, 9), (13, 9))
    return scale(outline(surf, INK))


def stool_footprint(w: int, h: int) -> Rects:
    return [(4, 9, 8, 5)]


@cached
def hearth(w: int = 2, h: int = 2, variant: int = 0, frame: int = 0) -> pygame.Surface:
    """Round fieldstone hearth with a fire; variant 0 has a pot hanging over it."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("hearth", w, h, variant)
    ring = pygame.Rect(2, ph - 20, pw - 4, 15)
    pygame.draw.ellipse(surf, STONE.deep, ring.move(0, 4))
    pygame.draw.rect(surf, STONE.deep, (ring.left, ring.centery, ring.w, 4))
    for x in range(ring.left + 1, ring.right - 3, 5):                        # front stones
        bulge = 7 - abs(x + 2 - ring.centerx) // 3
        shift = (x < ring.centerx + 2) - (x > ring.centerx + 7) - (rng.random() < 0.25)
        body, lit = STONE[max(1, 2 + shift)], STONE[max(1, 3 + shift)]
        pygame.draw.rect(surf, body, (x, ring.centery + bulge - 4, 4, 4))
        pygame.draw.line(surf, lit, (x, ring.centery + bulge - 4),
                         (x + 2, ring.centery + bulge - 4))
    pygame.draw.ellipse(surf, STONE.light, ring)
    pygame.draw.arc(surf, STONE.glow, ring, 1.4, 3.4)
    for x in range(ring.left + 3, ring.right - 2, 5):                        # joints
        for y in (ring.top, ring.bottom - 3):
            pygame.draw.line(surf, STONE.dark, (x, y), (x, y + 2))
    pit = ring.inflate(-8, -6)
    pygame.draw.ellipse(surf, STONE.dark, pit.inflate(2, 2))
    pygame.draw.ellipse(surf, DARKNESS.light, pit)
    pygame.draw.arc(surf, DARKNESS.deep, pit, 0, 3.2)
    for i in range(9):                                                       # glowing embers
        x = pit.left + 3 + i * (pit.w - 7) // 8
        glowing = (i + frame) % 3 == 0
        surf.set_at((x, pit.centery + (i * 2 % 3)), (255, 190, 90) if glowing else (222, 92, 40))
    cx = pw // 2
    pygame.draw.line(surf, WOOD.deep, (cx - 6, pit.centery + 2), (cx + 4, pit.centery))
    pygame.draw.line(surf, WOOD.mid, (cx - 4, pit.centery), (cx + 6, pit.centery + 2))
    for dx in (-3, 4):
        flame(surf, cx + dx, pit.centery, frame + (dx > 0))
    if variant % 2 == 0:
        for side in (-1, 1):                                                 # bronze tripod
            pygame.draw.line(surf, BRONZE.dark, (cx, 1), (cx + side * 9, pit.centery + 1))
        pygame.draw.line(surf, BRONZE.mid, (cx, 1), (cx, 5))
        stamp(surf, [".bbbbbbb.", "kKkkkkkkd", "KKkkkkkkd", "kKkkkkkkd", ".kkkkkdd.",
                     "..dddod.."],
              {"b": BRONZE.mid, "K": (134, 108, 98), "k": (84, 66, 66), "d": (52, 40, 48),
               "o": (222, 122, 56)}, (cx - 4, 5))
    return scale(outline(surf, INK))


def hearth_footprint(w: int, h: int) -> Rects:
    pw, ph = w * T, h * T
    return [(3, ph - 17, pw - 6, 15)]


@cached
def shelf(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Storage shelves against a wall: painted jars below, cups and folded cloth above."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    dye, pattern = _cloth(variant)
    pygame.draw.rect(surf, WOOD.deep, (2, 4, pw - 4, ph - 7))
    upper, lower = ph - 21, ph - 5
    for y in (5, upper + 2):                                                 # shade in the bays
        pygame.draw.rect(surf, tone(WOOD.deep, -0.4), (3, y, pw - 6, 2))
    for i, x in enumerate(range(7, pw - 5, 9)):
        details.jar(surf, x, lower - 1, tall=(i + variant) % 2 == 0)
    x = 4
    for i in range((pw - 6) // 8):                                           # upper shelf
        if (i + variant) % 2:
            for row, color in enumerate((dye.light, dye.mid, pattern, dye.dark)):
                pygame.draw.line(surf, color, (x, upper - 4 + row), (x + 6, upper - 4 + row))
        else:
            stamp(surf, ["kkkkkkk", "klllmdk", ".kmmk..", "..kk..."],         # a drinking cup
                  {"k": details.GLAZE, "l": CLAY.light, "m": CLAY.mid, "d": CLAY.dark},
                  (x, upper - 4))
        x += 9
    for y in (upper, lower):
        beam(surf, (2, y, pw - 4, 2))
    beam(surf, (1, 3, pw - 2, 2))
    for x in (1, pw - 3):
        beam(surf, (x, 3, 2, ph - 5))
    return scale(outline(surf, INK))


@cached
def loom(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Warp-weighted loom: cloth growing down from the top beam, clay weights below."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    dye, pattern = _cloth(variant)
    left, right = 5, pw - 5
    cloth = pygame.Rect(left, 5, right - left, (ph - 8) // 2 + 1)
    for x in range(left, right, 2):                                          # warp threads
        pygame.draw.line(surf, LINEN.light if x % 4 == 1 else LINEN.dark, (x, 5), (x, ph - 7))
    for x in range(left, right, 4):
        stamp(surf, ["lm", "md", "md"], {"l": CLAY.light, "m": CLAY.mid, "d": CLAY.dark},
              (x, ph - 7))
    pygame.draw.rect(surf, dye.mid, cloth)
    pygame.draw.line(surf, dye.light, cloth.topleft, (cloth.left, cloth.bottom - 1))
    pygame.draw.rect(surf, dye.dark, (cloth.right - 3, cloth.top, 3, cloth.h))
    pygame.draw.line(surf, pattern, (cloth.left, cloth.top + 1),
                     (cloth.right - 1, cloth.top + 1))
    details.meander(surf, cloth.left, cloth.right, cloth.top + 4, pattern, tall=True)
    pygame.draw.line(surf, pattern, (cloth.left, cloth.top + 10),
                     (cloth.right - 1, cloth.top + 10))
    pygame.draw.line(surf, LINEN.glow, (cloth.left, cloth.bottom),
                     (cloth.right - 1, cloth.bottom))
    beam(surf, (2, cloth.bottom + 3, pw - 4, 2))                             # heddle bar
    for x in (2, pw - 4):                                                    # uprights
        beam(surf, (x, 2, 2, ph - 3))
    beam(surf, (1, 2, pw - 2, 3))
    return scale(outline(surf, INK))


@cached
def rug(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Woven rug: a Greek key along its long sides, diamonds in the field, fringed ends."""
    across = canvas(max(w, h), min(w, h))           # drawn lying, turned if the rug is tall
    pw, ph = across.get_size()
    dye, pattern = _cloth(variant)
    body = pygame.Rect(2, 1, pw - 4, ph - 2)
    for y in range(body.top, body.bottom, 2):
        for x, color in ((0, LINEN.mid), (1, LINEN.dark), (pw - 2, LINEN.mid),
                         (pw - 1, LINEN.dark)):
            across.set_at((x, y), color)
    pygame.draw.rect(across, dye.dark, body)
    pygame.draw.rect(across, dye.mid, body.inflate(-2, -2))
    if ph > T:                                      # wide enough for the key on both sides
        for y in (body.top + 2, body.bottom - 5):
            pygame.draw.line(across, dye.dark, (body.left + 1, y - 1), (body.right - 2, y - 1))
            pygame.draw.line(across, dye.dark, (body.left + 1, y + 3), (body.right - 2, y + 3))
            details.meander(across, body.left + 2, body.right - 2, y, pattern)
    else:
        pygame.draw.rect(across, pattern, body.inflate(-4, -4), 1)
    for x in (body.left + 2, body.right - 3):
        pygame.draw.line(across, pattern, (x, body.top + 2), (x, body.bottom - 3))
    for x in range(body.left + 8, body.right - 8, 9):
        stamp(across, ["..p..", ".pdp.", "pdldp", ".pdp.", "..p.."],
              {"p": pattern, "d": dye.deep, "l": dye.light}, (x - 1, body.centery - 2))
    return scale(across if w >= h else pygame.transform.rotate(across, 90))


@cached
def chest(w: int = 1, h: int = 1, variant: int = 0, ripe: bool = True) -> pygame.Surface:
    """Painted wooden chest with bronze bands; ``ripe=False`` draws it open and empty."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    box = pygame.Rect(1, ph - 9, pw - 2, 8)
    beam(surf, box)
    pygame.draw.line(surf, WOOD.dark, (box.left, box.top + 3), (box.right - 1, box.top + 3))
    details.meander(surf, box.left + 3, box.right - 3, box.top + 4, WOOD.glow)
    if ripe:
        lid = pygame.Rect(1, 3, pw - 2, 5)
        pygame.draw.rect(surf, WOOD.light, lid, border_top_left_radius=2,
                         border_top_right_radius=2)
        pygame.draw.line(surf, WOOD.glow, (lid.left + 2, lid.top), (lid.right - 4, lid.top))
        pygame.draw.line(surf, WOOD.dark, (lid.left, lid.bottom - 1),
                         (lid.right - 1, lid.bottom - 1))
    else:
        lid = pygame.Rect(1, 1, pw - 2, 4)                                   # lid tipped back
        pygame.draw.rect(surf, WOOD.dark, lid)
        pygame.draw.line(surf, WOOD.light, lid.topleft, (lid.right - 1, lid.top))
        pygame.draw.rect(surf, DARKNESS.deep, (box.left + 1, lid.bottom, box.w - 2, 4))
        pygame.draw.line(surf, WOOD.glow, (box.left, box.top + 1), (box.right - 1, box.top + 1))
    for x in (box.left + 1, box.right - 3):                                  # bronze bands
        pygame.draw.line(surf, BRONZE.light, (x, box.top + 1), (x, box.bottom - 1))
        pygame.draw.line(surf, BRONZE.dark, (x + 1, box.top + 1), (x + 1, box.bottom - 1))
        pygame.draw.line(surf, BRONZE.glow if ripe else BRONZE.dark, (x, lid.top + (x < 3)),
                         (x, lid.bottom - 1))
        pygame.draw.line(surf, BRONZE.mid if ripe else BRONZE.deep, (x + 1, lid.top),
                         (x + 1, lid.bottom - 1))
    if ripe:
        pygame.draw.rect(surf, BRONZE.light, (pw // 2 - 1, box.top - 1, 3, 3))
        surf.set_at((pw // 2, box.top + 1), WOOD.deep)
    return scale(outline(surf, INK))


@cached
def doorway(w: int = 1, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Daylight falling in through a door in the (unseen) front wall.

    The bottom tile is the threshold; the light spreads over the floor above
    it. Variant 0 has a wooden sill, 1 a marble one.
    """
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    sill, sill_light = (WOOD.mid, WOOD.glow) if variant % 2 == 0 else (MARBLE.dark, MARBLE.glow)
    for y in range(ph):
        depth = (ph - 1 - y) / ph                    # 0 at the door, 1 far into the room
        inset = round(depth * 3)
        alpha = int(210 * (1 - depth) ** 1.2)
        pygame.draw.line(surf, (255, 240, 200, alpha), (inset, y), (pw - 1 - inset, y))
    pygame.draw.rect(surf, sill, (0, ph - T, pw, 3))
    pygame.draw.line(surf, sill_light, (0, ph - T), (pw - 1, ph - T))
    return scale(surf)
