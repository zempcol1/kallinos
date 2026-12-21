"""Things inside (and in front of) buildings: furniture, signs, temple fittings.

Interiors are cut-away rooms: tall pieces that stand against the back wall
(shelf, loom, statue) are placed so that their lower tile is on the floor and
the rest covers the wall face.
"""

from __future__ import annotations

import pygame

import settings as s
from systems.sprites.pixel_art import (
    cached, canvas, from_grid, mirrored, outline, scale, seeded, shade, stamp,
)
from systems.sprites.structures import (
    BRONZE, GOLD, LEAF, MARBLE, MARBLE_DEEP, MARBLE_LIGHT, MARBLE_SHADE, OUTLINE, PAINT_BLUE,
    PAINT_BLUE_DARK, PAINT_RED, STONE, STONE_DARK, STONE_DEEP, STONE_LIGHT, TERRACOTTA,
    TERRACOTTA_DARK, TERRACOTTA_LIGHT, WOOD, WOOD_DARK, WOOD_LIGHT, amphora_jar,
)

T = s.TILE_SIZE

# ── Palette ──────────────────────────────────────────────────────────────────
LINEN = (232, 222, 198)
LINEN_LIGHT = (248, 242, 226)
LINEN_SHADE = (204, 190, 162)
BRONZE_DARK = (140, 100, 46)
BRONZE_LIGHT = (236, 200, 120)
ASH = (74, 64, 62)
EMBER = (222, 92, 40)
CLOTHS = (  # variant → (dye, stripe): blankets, rugs, the cloth on the loom
    ((176, 84, 62), (232, 200, 140)),       # madder red
    ((70, 106, 150), (224, 214, 186)),      # woad blue
    ((122, 136, 76), (232, 214, 160)),      # olive
)

Rects = list[tuple[int, int, int, int]]
Shapes = list[tuple[str, tuple[int, int, int, int]]]


def _cloth(variant: int) -> tuple[tuple, tuple]:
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
    dye, stripe = _cloth(variant)
    pygame.draw.rect(surf, WOOD, (1, 6, pw - 2, ph - 8))
    pygame.draw.rect(surf, LINEN, (3, 8, pw - 6, ph - 14))                   # mattress
    # Headboard
    pygame.draw.rect(surf, WOOD, (1, 2, pw - 2, 6))
    pygame.draw.line(surf, WOOD_LIGHT, (1, 2), (pw - 2, 2))
    pygame.draw.line(surf, WOOD_DARK, (1, 7), (pw - 2, 7))
    # Pillows
    slot = (pw - 6) // w
    for i in range(w):
        pillow = pygame.Rect(3 + i * slot + 1, 8, slot - 2, 5)
        pygame.draw.rect(surf, LINEN_LIGHT, pillow, border_radius=1)
        pygame.draw.line(surf, LINEN_SHADE, (pillow.left, pillow.bottom),
                         (pillow.right - 1, pillow.bottom))
        surf.set_at((pillow.centerx, pillow.centery), LINEN_SHADE)
    # Blanket, folded back at the top, with woven stripes
    blanket = pygame.Rect(2, 16, pw - 4, ph - 21)
    pygame.draw.rect(surf, dye, blanket)
    pygame.draw.rect(surf, LINEN_LIGHT, (blanket.left, blanket.top - 1, blanket.w, 2))
    pygame.draw.line(surf, shade(dye, -0.25), (blanket.left, blanket.top + 1),
                     (blanket.right - 1, blanket.top + 1))
    for y in range(blanket.top + 4, blanket.bottom - 1, 5):
        pygame.draw.line(surf, stripe, (blanket.left, y), (blanket.right - 1, y))
    pygame.draw.line(surf, shade(dye, 0.2), blanket.topleft, (blanket.left, blanket.bottom - 1))
    pygame.draw.line(surf, shade(dye, -0.3), (blanket.right - 1, blanket.top + 1),
                     (blanket.right - 1, blanket.bottom - 1))
    # Footboard
    pygame.draw.rect(surf, WOOD, (1, ph - 6, pw - 2, 4))
    pygame.draw.line(surf, WOOD_LIGHT, (1, ph - 6), (pw - 2, ph - 6))
    pygame.draw.line(surf, WOOD_DARK, (1, ph - 3), (pw - 2, ph - 3))
    for x in (1, pw - 3):
        pygame.draw.rect(surf, WOOD_DARK, (x, ph - 2, 2, 1))
    return scale(outline(surf, OUTLINE))


@cached
def table(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Plank table. Variant 0 is laid (bread, olives, a jug), 1 is bare."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    top = pygame.Rect(1, 1, pw - 2, ph - 7)
    for x in (2, pw - 5):                                                    # legs
        pygame.draw.rect(surf, WOOD_DARK, (x, top.bottom, 3, 5))
        pygame.draw.line(surf, WOOD, (x, top.bottom), (x, top.bottom + 4))
    pygame.draw.rect(surf, WOOD_LIGHT, top)
    for y in range(top.top + 3, top.bottom, 3):                              # planks
        pygame.draw.line(surf, WOOD, (top.left, y), (top.right - 1, y))
    pygame.draw.line(surf, shade(WOOD_LIGHT, 0.25), top.topleft, (top.right - 1, top.top))
    pygame.draw.rect(surf, WOOD, (top.left, top.bottom, top.w, 2))
    pygame.draw.line(surf, WOOD_DARK, (top.left, top.bottom + 1), (top.right - 1, top.bottom + 1))
    if variant % 2 == 0:
        cy = top.centery
        pygame.draw.rect(surf, LINEN, (3, top.top + 1, pw - 6, top.h - 2))   # table cloth
        pygame.draw.line(surf, LINEN_SHADE, (3, top.bottom - 2), (pw - 4, top.bottom - 2))
        pygame.draw.ellipse(surf, (190, 134, 74), (5, cy - 2, 8, 5))         # round loaf
        pygame.draw.line(surf, (226, 180, 116), (7, cy - 2), (10, cy - 2))
        pygame.draw.line(surf, (140, 90, 50), (7, cy), (10, cy))
        bowl = pygame.Rect(pw // 2, cy - 1, 7, 4)
        pygame.draw.ellipse(surf, TERRACOTTA, bowl)
        for dx, color in ((2, LEAF), (3, (66, 52, 74)), (4, LEAF)):
            surf.set_at((bowl.x + dx, bowl.y + 1), color)
        pygame.draw.rect(surf, TERRACOTTA, (pw - 9, cy - 3, 4, 6))           # jug
        pygame.draw.line(surf, TERRACOTTA_LIGHT, (pw - 9, cy - 3), (pw - 9, cy + 2))
        pygame.draw.line(surf, TERRACOTTA_DARK, (pw - 5, cy - 2), (pw - 5, cy))
    return scale(outline(surf, OUTLINE))


@cached
def stool(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Three-legged stool."""
    surf = canvas(w, h)
    for x in (4, 10):
        pygame.draw.rect(surf, WOOD_DARK, (x, 9, 2, 5))
    pygame.draw.rect(surf, WOOD, (7, 10, 2, 5))
    pygame.draw.ellipse(surf, WOOD, (3, 5, 10, 6))
    pygame.draw.ellipse(surf, WOOD_LIGHT, (3, 4, 10, 6))
    pygame.draw.line(surf, WOOD, (6, 6), (9, 6))
    return scale(outline(surf, OUTLINE))


def stool_footprint(w: int, h: int) -> Rects:
    return [(4, 9, 8, 5)]


@cached
def hearth(w: int = 2, h: int = 2, variant: int = 0, frame: int = 0) -> pygame.Surface:
    """Round fieldstone hearth with a fire; variant 0 has a pot hanging over it."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("hearth", w, h, variant)
    ring = pygame.Rect(2, ph - 20, pw - 4, 15)
    pygame.draw.ellipse(surf, STONE_DEEP, ring.move(0, 4))
    pygame.draw.rect(surf, STONE_DEEP, (ring.left, ring.centery, ring.w, 4))
    for x in range(ring.left + 1, ring.right - 3, 5):                        # front stones
        bulge = 7 - abs(x + 2 - ring.centerx) // 3
        tone = shade(STONE, rng.uniform(-0.15, 0.1))
        pygame.draw.rect(surf, tone, (x, ring.centery + bulge - 4, 4, 4))
        pygame.draw.line(surf, shade(tone, 0.25), (x, ring.centery + bulge - 4),
                         (x + 3, ring.centery + bulge - 4))
    pygame.draw.ellipse(surf, STONE_LIGHT, ring)
    for x in range(ring.left + 3, ring.right - 2, 5):                        # joints
        for y in (ring.top, ring.bottom - 3):
            pygame.draw.line(surf, STONE_DARK, (x, y), (x, y + 2))
    pit = ring.inflate(-8, -6)
    pygame.draw.ellipse(surf, STONE_DARK, pit.inflate(2, 2))
    pygame.draw.ellipse(surf, ASH, pit)
    for i in range(7):                                                       # glowing embers
        x = pit.left + 3 + i * (pit.w - 7) // 6
        surf.set_at((x, pit.centery + (i % 3)), EMBER if (i + frame) % 3 else (250, 170, 70))
    cx = pw // 2
    pygame.draw.line(surf, WOOD_DARK, (cx - 5, pit.centery + 2), (cx + 4, pit.centery))
    pygame.draw.line(surf, WOOD, (cx - 4, pit.centery), (cx + 5, pit.centery + 2))
    for dx in (-3, 4):
        flame(surf, cx + dx, pit.centery, frame + (dx > 0))
    if variant % 2 == 0:
        pygame.draw.line(surf, BRONZE_DARK, (cx, 1), (cx - 9, pit.centery + 1))   # tripod
        pygame.draw.line(surf, BRONZE_DARK, (cx, 1), (cx + 9, pit.centery + 1))
        pygame.draw.line(surf, BRONZE, (cx, 1), (cx, 5))
        pygame.draw.rect(surf, (72, 58, 54), (cx - 4, 5, 9, 6), border_radius=2)
        pygame.draw.line(surf, (128, 106, 92), (cx - 4, 5), (cx + 4, 5))
        surf.set_at((cx - 3, 7), (128, 106, 92))
    return scale(outline(surf, OUTLINE))


def hearth_footprint(w: int, h: int) -> Rects:
    pw, ph = w * T, h * T
    return [(3, ph - 17, pw - 6, 15)]


@cached
def shelf(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Storage shelves against a wall: jars below, bowls and folded cloth above."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    pygame.draw.rect(surf, (58, 42, 38), (2, 4, pw - 4, ph - 7))
    boards = (ph - 21, ph - 5)
    for x in range(6, pw - 4, 8):
        amphora_jar(surf, x, boards[1] - 1, tall=((x // 8 + variant) % 2 == 0))
    dye, stripe = _cloth(variant)
    x = 4
    while x < pw - 7:                                                        # upper shelf
        if (x // 7 + variant) % 2:
            pygame.draw.rect(surf, dye, (x, boards[0] - 4, 6, 4))
            pygame.draw.line(surf, stripe, (x, boards[0] - 3), (x + 5, boards[0] - 3))
        else:
            pygame.draw.rect(surf, TERRACOTTA, (x + 1, boards[0] - 2, 4, 2))
            pygame.draw.line(surf, TERRACOTTA_LIGHT, (x, boards[0] - 3), (x + 5, boards[0] - 3))
        x += 7
    for y in boards:
        pygame.draw.rect(surf, WOOD, (2, y, pw - 4, 2))
        pygame.draw.line(surf, WOOD_LIGHT, (2, y), (pw - 3, y))
    pygame.draw.rect(surf, WOOD, (1, 3, pw - 2, 2))
    pygame.draw.line(surf, WOOD_LIGHT, (1, 3), (pw - 2, 3))
    for x in (1, pw - 3):
        pygame.draw.rect(surf, WOOD, (x, 3, 2, ph - 5))
        pygame.draw.line(surf, WOOD_LIGHT, (x, 3), (x, ph - 3))
    return scale(outline(surf, OUTLINE))


@cached
def loom(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Warp-weighted loom: cloth growing down from the top beam, clay weights below."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    dye, stripe = _cloth(variant)
    left, right = 5, pw - 6
    cloth_bottom = 5 + (ph - 10) // 2
    for x in range(left, right + 1, 2):                                      # warp threads
        pygame.draw.line(surf, LINEN_SHADE, (x, 5), (x, ph - 7))
    for x in range(left, right + 1, 4):
        pygame.draw.rect(surf, TERRACOTTA, (x, ph - 7, 2, 3))
        surf.set_at((x, ph - 7), TERRACOTTA_LIGHT)
    pygame.draw.rect(surf, dye, (left, 5, right - left + 1, cloth_bottom - 5))
    for y in (8, cloth_bottom - 3):
        pygame.draw.line(surf, stripe, (left, y), (right, y))
    for i, x in enumerate(range(left + 1, right, 3)):                        # wave pattern
        surf.set_at((x, 11 + i % 2), stripe)
        surf.set_at((x + 1, 12 - i % 2), stripe)
    pygame.draw.line(surf, LINEN_LIGHT, (left, cloth_bottom), (right, cloth_bottom))
    pygame.draw.rect(surf, WOOD, (2, cloth_bottom + 4, pw - 4, 2))           # heddle bar
    pygame.draw.line(surf, WOOD_LIGHT, (2, cloth_bottom + 4), (pw - 3, cloth_bottom + 4))
    for x in (2, pw - 4):                                                    # uprights
        pygame.draw.rect(surf, WOOD, (x, 2, 2, ph - 3))
        pygame.draw.line(surf, WOOD_LIGHT, (x, 2), (x, ph - 2))
    pygame.draw.rect(surf, WOOD, (1, 2, pw - 2, 3))
    pygame.draw.line(surf, WOOD_LIGHT, (1, 2), (pw - 2, 2))
    pygame.draw.line(surf, WOOD_DARK, (1, 4), (pw - 2, 4))
    return scale(outline(surf, OUTLINE))


@cached
def rug(w: int = 2, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Woven rug with a bordered field and fringes on its short ends."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    dye, stripe = _cloth(variant)
    wide = pw >= ph
    body = pygame.Rect(2, 1, pw - 4, ph - 2) if wide else pygame.Rect(1, 2, pw - 2, ph - 4)
    if wide:                                                                 # fringes
        for y in range(body.top, body.bottom, 2):
            surf.set_at((0, y), LINEN)
            surf.set_at((1, y), LINEN_SHADE)
            surf.set_at((pw - 2, y), LINEN)
            surf.set_at((pw - 1, y), LINEN_SHADE)
    else:
        for x in range(body.left, body.right, 2):
            surf.set_at((x, 0), LINEN)
            surf.set_at((x, 1), LINEN_SHADE)
            surf.set_at((x, ph - 2), LINEN)
            surf.set_at((x, ph - 1), LINEN_SHADE)
    pygame.draw.rect(surf, shade(dye, -0.25), body)
    pygame.draw.rect(surf, dye, body.inflate(-2, -2))
    pygame.draw.rect(surf, stripe, body.inflate(-4, -4), 1)
    # A row of diamonds along the middle
    cx, cy = body.center
    length = (body.w if wide else body.h) // 2 - 7
    for step in range(0, length + 1, 6):
        for side in {-1, 1}:
            x, y = (cx + side * step, cy) if wide else (cx, cy + side * step)
            stamp(surf, [".s.", "sds", ".s."], {"s": stripe, "d": shade(dye, -0.35)},
                  (x - 1, y - 1))
    return scale(surf)


@cached
def chest(w: int = 1, h: int = 1, variant: int = 0, ripe: bool = True) -> pygame.Surface:
    """Wooden chest with bronze bands; ``ripe=False`` draws it open and empty."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    box = pygame.Rect(1, ph - 9, pw - 2, 8)
    pygame.draw.rect(surf, WOOD, box)
    pygame.draw.line(surf, WOOD_DARK, (box.left, box.top + 4), (box.right - 1, box.top + 4))
    pygame.draw.line(surf, WOOD_LIGHT, box.topleft, (box.left, box.bottom - 1))
    pygame.draw.rect(surf, WOOD_DARK, (box.left, box.bottom - 1, box.w, 1))
    lid = pygame.Rect(1, 3, pw - 2, 5) if ripe else pygame.Rect(1, 1, pw - 2, 4)
    if ripe:
        pygame.draw.rect(surf, WOOD_LIGHT, lid, border_top_left_radius=2,
                         border_top_right_radius=2)
        pygame.draw.line(surf, shade(WOOD_LIGHT, 0.25), (lid.left + 2, lid.top),
                         (lid.right - 3, lid.top))
        pygame.draw.line(surf, WOOD_DARK, (lid.left, lid.bottom - 1),
                         (lid.right - 1, lid.bottom - 1))
    else:
        pygame.draw.rect(surf, WOOD_DARK, lid)                               # lid tipped back
        pygame.draw.line(surf, WOOD, lid.topleft, (lid.right - 1, lid.top))
        pygame.draw.rect(surf, (34, 24, 26), (box.left + 1, lid.bottom, box.w - 2, 4))
        pygame.draw.line(surf, WOOD_LIGHT, (box.left, box.top + 1), (box.right - 1, box.top + 1))
    for x in (box.left + 2, box.right - 4):                                  # bronze bands
        pygame.draw.rect(surf, BRONZE, (x, box.top + 1, 2, box.h - 2))
        if ripe:
            pygame.draw.rect(surf, BRONZE_LIGHT, (x, lid.top, 2, lid.h - 1))
        else:
            pygame.draw.rect(surf, BRONZE_DARK, (x, lid.top, 2, lid.h))
    if ripe:
        pygame.draw.rect(surf, BRONZE_LIGHT, (pw // 2 - 1, box.top - 1, 2, 3))
        surf.set_at((pw // 2, box.top + 1), WOOD_DARK)
    return scale(outline(surf, OUTLINE))


@cached
def doorway(w: int = 1, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Daylight falling in through a door in the (unseen) front wall.

    The bottom tile is the threshold; the light spreads over the floor above
    it. Variant 0 has a wooden sill, 1 a marble one.
    """
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    sill, sill_light = (WOOD, WOOD_LIGHT) if variant % 2 == 0 else (MARBLE_SHADE, MARBLE_LIGHT)
    for y in range(ph):
        depth = (ph - 1 - y) / ph                    # 0 at the door, 1 far into the room
        inset = round(depth * 3)
        alpha = int(210 * (1 - depth) ** 1.2)
        pygame.draw.line(surf, (255, 240, 200, alpha), (inset, y), (pw - 1 - inset, y))
    pygame.draw.rect(surf, sill, (0, ph - T, pw, 3))
    pygame.draw.line(surf, sill_light, (0, ph - T), (pw - 1, ph - T))
    return scale(surf)


# ── Village signs ────────────────────────────────────────────────────────────

@cached
def sign(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Wooden sign on a post; variant 1 points right, 2 points left."""
    surf = canvas(w, h)
    pygame.draw.rect(surf, WOOD, (7, 9, 2, 6))
    pygame.draw.line(surf, WOOD_LIGHT, (7, 9), (7, 14))
    points = {
        1: [(1, 2), (11, 2), (14, 5), (11, 9), (1, 9)],
        2: [(14, 2), (4, 2), (1, 5), (4, 9), (14, 9)],
    }.get(variant % 3, [(1, 2), (14, 2), (14, 9), (1, 9)])
    pygame.draw.polygon(surf, WOOD_LIGHT, points)
    ys = [y for _, y in points]
    left, right = min(x for x, _ in points), max(x for x, _ in points)
    pygame.draw.line(surf, shade(WOOD_LIGHT, 0.3), points[0], points[1])
    pygame.draw.line(surf, WOOD, (left + 3, max(ys)), (right - 3, max(ys)))
    for y, (x0, x1) in ((4, (4, 7)), (4, (9, 10)), (6, (4, 5)), (6, (7, 11))):   # letters
        pygame.draw.line(surf, WOOD_DARK, (x0, y), (x1, y))
    return scale(outline(surf, OUTLINE))


@cached
def notice_board(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Public notice board under a little tiled roof, with pinned papyri."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    for x in (3, pw - 5):
        pygame.draw.rect(surf, WOOD, (x, 6, 2, ph - 8))
        pygame.draw.line(surf, WOOD_LIGHT, (x, 6), (x, ph - 3))
    board = pygame.Rect(3, 9, pw - 6, ph - 19)
    pygame.draw.rect(surf, WOOD_DARK, board)
    pygame.draw.rect(surf, WOOD, board.inflate(-2, -2))
    rng = seeded("notices", w, h, variant)
    x = board.left + 2
    while x < board.right - 6:
        note = pygame.Rect(x, board.top + rng.randint(1, 3), rng.randint(5, 7), rng.randint(6, 8))
        pygame.draw.rect(surf, LINEN, note)
        pygame.draw.line(surf, LINEN_SHADE, (note.right - 1, note.top), note.bottomright)
        for y in range(note.top + 2, note.bottom - 1, 2):
            pygame.draw.line(surf, (120, 100, 84), (note.left + 1, y),
                             (note.right - 2 - rng.randint(0, 2), y))
        surf.set_at((note.centerx, note.top), PAINT_RED)
        x += note.w + 1
    pygame.draw.polygon(surf, TERRACOTTA, [(1, 8), (5, 2), (pw - 6, 2), (pw - 2, 8)])
    pygame.draw.line(surf, TERRACOTTA_LIGHT, (5, 2), (pw - 6, 2))
    for x in range(4, pw - 3, 4):
        pygame.draw.line(surf, TERRACOTTA_DARK, (x, 4), (x, 7))
    pygame.draw.line(surf, TERRACOTTA_DARK, (1, 8), (pw - 2, 8))
    return scale(outline(surf, OUTLINE))


# ── Temple ───────────────────────────────────────────────────────────────────

@cached
def altar(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Marble altar with a painted band, an olive garland and offerings."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    top = pygame.Rect(1, ph - 22, pw - 2, 8)
    block = pygame.Rect(3, top.bottom, pw - 6, 10)
    pygame.draw.rect(surf, MARBLE, block)
    pygame.draw.line(surf, MARBLE_LIGHT, block.topleft, (block.left, block.bottom - 1))
    pygame.draw.rect(surf, MARBLE_SHADE, (block.right - 3, block.top, 3, block.h))
    pygame.draw.line(surf, MARBLE_DEEP, block.topleft, (block.right - 1, block.top))
    for i, x in enumerate(range(block.left + 3, block.right - 3)):           # garland
        dip = (i % 8 - 4) ** 2 // 4
        surf.set_at((x, block.top + 5 - dip), LEAF if i % 2 else shade(LEAF, 0.25))
    pygame.draw.rect(surf, MARBLE, (1, ph - 5, pw - 2, 4))                    # plinth
    pygame.draw.line(surf, MARBLE_LIGHT, (1, ph - 5), (pw - 2, ph - 5))
    pygame.draw.line(surf, MARBLE_DEEP, (1, ph - 2), (pw - 2, ph - 2))
    pygame.draw.rect(surf, MARBLE_LIGHT, top)                                # table top
    pygame.draw.rect(surf, MARBLE, top.inflate(-4, -4))
    pygame.draw.rect(surf, PAINT_BLUE, (top.left, top.bottom - 2, top.w, 2))
    for x in range(top.left + 1, top.right - 1, 4):
        pygame.draw.line(surf, GOLD, (x, top.bottom - 2), (x + 1, top.bottom - 2))
    cx, cy = top.centerx, top.top + 2
    pygame.draw.ellipse(surf, BRONZE, (cx - 5, cy - 2, 10, 5))               # bowl of figs
    pygame.draw.line(surf, BRONZE_LIGHT, (cx - 3, cy - 2), (cx + 2, cy - 2))
    for dx in (-2, 0, 2):
        surf.set_at((cx + dx, cy - 1), (104, 62, 116))
    for dx, dy in ((-11, 0), (-10, 1), (-9, 0), (-8, 1), (8, 1), (9, 0), (10, 1), (11, 0)):
        if 0 < cx + dx < pw - 1:
            surf.set_at((cx + dx, cy + dy), LEAF if dy else shade(LEAF, 0.3))   # olive sprigs
    return scale(outline(surf, OUTLINE))


def altar_footprint(w: int, h: int) -> Rects:
    pw, ph = w * T, h * T
    return [(1, ph - 14, pw - 2, 13)]


@cached
def brazier(w: int = 1, h: int = 2, variant: int = 0, frame: int = 0) -> pygame.Surface:
    """Bronze fire bowl on a tripod."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    cx, bowl_y = pw // 2, ph - 17
    for dx in (-4, 4):
        pygame.draw.line(surf, BRONZE_DARK, (cx + dx, bowl_y + 4), (cx + dx * 5 // 4, ph - 2))
    pygame.draw.line(surf, BRONZE, (cx, bowl_y + 5), (cx, ph - 2))
    pygame.draw.line(surf, BRONZE_DARK, (cx - 4, ph - 7), (cx + 4, ph - 7))
    flame(surf, cx - 2, bowl_y, frame + 1)
    flame(surf, cx + 2, bowl_y, frame + 3)
    flame(surf, cx, bowl_y, frame)
    pygame.draw.rect(surf, BRONZE, (cx - 6, bowl_y, 12, 3))
    pygame.draw.rect(surf, BRONZE_DARK, (cx - 5, bowl_y + 3, 10, 2))
    pygame.draw.line(surf, BRONZE_LIGHT, (cx - 6, bowl_y), (cx + 5, bowl_y))
    pygame.draw.line(surf, BRONZE_DARK, (cx - 3, bowl_y + 5), (cx + 2, bowl_y + 5))
    return scale(outline(surf, OUTLINE))


@cached
def column(w: int = 1, h: int = 3, variant: int = 0) -> pygame.Surface:
    """Free-standing fluted Doric column with a painted capital."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    shaft = pygame.Rect(pw // 2 - 5, 6, 10, ph - 10)
    pygame.draw.rect(surf, MARBLE, shaft)
    for dx, color in ((0, MARBLE_SHADE), (1, MARBLE_LIGHT), (3, MARBLE_SHADE), (4, MARBLE_LIGHT),
                      (6, MARBLE_SHADE), (8, MARBLE_SHADE), (9, MARBLE_DEEP)):
        pygame.draw.line(surf, color, (shaft.left + dx, shaft.top),
                         (shaft.left + dx, shaft.bottom - 1))
    for y in range(shaft.top + 14, shaft.bottom - 4, 14):                    # drum joints
        pygame.draw.line(surf, MARBLE_SHADE, (shaft.left, y), (shaft.right - 1, y))
    pygame.draw.rect(surf, MARBLE_LIGHT, (pw // 2 - 7, 1, 14, 3))            # abacus
    pygame.draw.line(surf, MARBLE_DEEP, (pw // 2 - 7, 3), (pw // 2 + 6, 3))
    pygame.draw.rect(surf, PAINT_BLUE, (pw // 2 - 6, 4, 12, 2))
    pygame.draw.line(surf, PAINT_RED, (pw // 2 - 5, 6), (pw // 2 + 4, 6))
    pygame.draw.rect(surf, MARBLE, (pw // 2 - 7, ph - 5, 14, 4))             # base
    pygame.draw.line(surf, MARBLE_LIGHT, (pw // 2 - 7, ph - 5), (pw // 2 + 6, ph - 5))
    pygame.draw.line(surf, MARBLE_DEEP, (pw // 2 - 7, ph - 2), (pw // 2 + 6, ph - 2))
    return scale(outline(surf, OUTLINE))


_ATHENA = [  # left half; the crest, helmet, aegis and belt are gilded
    ".........r",
    ".......rrr",
    "......rrRR",
    "......rRgg",
    ".....LgggG",
    ".....gLggg",
    ".....ggGgg",
    ".....gmmmm",
    ".....gmkLm",
    ".....gmmLm",
    ".....gsmmm",
    "......smms",
    ".......sss",
    ".......mmm",
    "....Lmmmmm",
    "..LmmGgGgg",
    ".LmmgGgggG",
    ".Lms.gGggg",
    ".Lms.GggGg",
    ".Lms..GgGg",
    ".Lms.mmmmm",
    ".smm.mLmmm",
    "..mm.ggggg",
    "..sm.mLmsm",
    ".....mLmsm",
    ".....mLmsm",
    "....LmLmsm",
    "....LmLmsm",
    "....LmLmsm",
    "....LmLmsm",
    "...LmmLmsm",
    "...LmmLmsm",
    "...LmmLmsm",
    "...LmmLmsm",
    "...LmmLmsm",
    "...LmsLmsm",
    "...bbbbbbb",
    "...LmsLmsm",
    "...ssssmms",
]
_ATHENA_PALETTE = {"L": MARBLE_LIGHT, "m": MARBLE, "s": MARBLE_SHADE, "k": (96, 90, 96),
                   "g": GOLD, "G": BRONZE_DARK, "r": PAINT_RED, "R": shade(PAINT_RED, -0.25),
                   "b": PAINT_BLUE}
_OWL = [
    "o.o",
    "ooo",
    "kok",
    "oLo",
    "ooo",
    ".y.",
]


@cached
def athena_statue(w: int = 3, h: int = 4, variant: int = 0) -> pygame.Surface:
    """Athena in helmet and aegis with spear and shield, an owl on her hand."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    cx, foot = pw // 2, ph - 14
    figure = from_grid(mirrored(_ATHENA), _ATHENA_PALETTE)
    fw, fh = figure.get_size()
    dim = pygame.Surface((fw // 3, fh), pygame.SRCALPHA)                     # shaded right side
    dim.fill((206, 200, 206, 255))
    figure.blit(dim, (fw - fw // 3, 0), special_flags=pygame.BLEND_RGBA_MULT)
    left, top = cx - fw // 2, foot - fh

    # Round shield leaning at her side, painted with a gorgon-red star
    shield = pygame.Rect(cx + 5, foot - 17, 17, 17)
    pygame.draw.ellipse(surf, BRONZE_DARK, shield)
    pygame.draw.ellipse(surf, GOLD, shield.inflate(-2, -2))
    pygame.draw.ellipse(surf, PAINT_BLUE, shield.inflate(-6, -6))
    pygame.draw.line(surf, BRONZE_LIGHT, (shield.left + 4, shield.top + 2),
                     (shield.left + 8, shield.top + 1))
    stamp(surf, ["g.g", "ggg", ".g."], {"g": GOLD}, (shield.centerx, shield.centery - 1))

    surf.blit(figure, (left, top))
    # Spear in the hand on the left, owl on the raised hand on the right
    spear_x = left
    pygame.draw.line(surf, WOOD, (spear_x, top + 1), (spear_x, foot - 1))
    pygame.draw.rect(surf, BRONZE_LIGHT, (spear_x - 1, top - 1, 3, 4))
    surf.set_at((spear_x, top - 2), BRONZE_LIGHT)
    pygame.draw.rect(surf, MARBLE_LIGHT, (spear_x, top + 20, 3, 3))
    pygame.draw.rect(surf, MARBLE_SHADE, (left + fw - 5, top + 15, 7, 3))
    pygame.draw.line(surf, MARBLE, (left + fw - 5, top + 15), (left + fw + 1, top + 15))
    stamp(surf, _OWL, {"o": GOLD, "k": (60, 44, 36), "L": BRONZE_LIGHT, "y": BRONZE_DARK},
          (left + fw - 2, top + 9))

    # Pedestal: a stepped marble block with a painted meander
    pygame.draw.rect(surf, MARBLE_LIGHT, (5, foot, pw - 10, 3))
    pygame.draw.rect(surf, MARBLE, (7, foot + 3, pw - 14, 8))
    pygame.draw.line(surf, MARBLE_DEEP, (7, foot + 3), (pw - 8, foot + 3))
    pygame.draw.rect(surf, MARBLE_SHADE, (pw - 10, foot + 4, 3, 7))
    for x in range(9, pw - 13, 5):
        stamp(surf, ["bbbb", "b..b", "b.bb"], {"b": PAINT_BLUE_DARK}, (x, foot + 5))
    pygame.draw.rect(surf, MARBLE, (4, ph - 3, pw - 8, 2))
    pygame.draw.line(surf, MARBLE_LIGHT, (4, ph - 3), (pw - 5, ph - 3))
    return scale(outline(surf, OUTLINE))


def statue_footprint(w: int, h: int) -> Rects:
    pw, ph = w * T, h * T
    return [(4, ph - 13, pw - 8, 12)]
