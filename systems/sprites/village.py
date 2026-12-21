"""What stands about in a Greek village: signs, herms, shrines, storage jars, an olive
press, beehives, a vine arbor and market stalls.
"""

from __future__ import annotations

import random

import pygame

import settings as s
from systems.sprites import details
from systems.sprites.furniture import BREAD, CLOTHS, FIGS, Rects, Shapes, beam
from systems.sprites.palette import (
    BRONZE, CLAY, INK, LINEN, MARBLE, OCHRE, RED_PAINT, ROOF, STONE, WOOD, ball_light, cast_shade,
    fill_lit, ramp, shape_mask, smooth,
)
from systems.sprites.pixel_art import cached, canvas, outline, scale, seeded, stamp
from systems.sprites.temple import GOLD, WICKER

T = s.TILE_SIZE
CURLS = ramp((186, 156, 122), 0.8)      # the faded paint on a statue's hair
GARLAND = {"g": details.IVY.light, "G": details.IVY.mid, "d": details.IVY.dark,
           "r": RED_PAINT.mid}


# ── Signs ────────────────────────────────────────────────────────────────────

@cached
def sign(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """Wooden sign on a post; variant 1 points right, 2 points left."""
    surf = canvas(w, h)
    beam(surf, (7, 9, 3, 6))
    points = {
        1: [(1, 2), (11, 2), (14, 5), (11, 9), (1, 9)],
        2: [(14, 2), (4, 2), (1, 5), (4, 9), (14, 9)],
    }.get(variant % 3, [(1, 2), (14, 2), (14, 9), (1, 9)])
    pygame.draw.polygon(surf, WOOD.light, points)
    left, right = min(x for x, _ in points), max(x for x, _ in points)
    pygame.draw.line(surf, WOOD.glow, points[0], points[1])
    pygame.draw.line(surf, WOOD.mid, (left + 2, 6), (right - 2, 6))
    pygame.draw.line(surf, WOOD.dark, (left + 3, 9), (right - 3, 9))
    for y, (x0, x1) in ((4, (4, 6)), (4, (8, 10)), (7, (4, 5)), (7, (7, 11))):   # letters
        pygame.draw.line(surf, WOOD.deep, (x0, y), (x1, y))
    return scale(outline(surf, INK))


@cached
def notice_board(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Public notice board under a little tiled roof, with pinned papyri."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("notices", w, h, variant)
    for x in (3, pw - 6):
        beam(surf, (x, 6, 3, ph - 8))
    board = pygame.Rect(3, 9, pw - 6, ph - 19)
    beam(surf, board)
    pygame.draw.rect(surf, WOOD.dark, board.inflate(-2, -2))
    x = board.left + 2
    while x < board.right - 6:
        note = pygame.Rect(x, board.top + rng.randint(1, 3), rng.randint(5, 7), rng.randint(6, 8))
        pygame.draw.rect(surf, LINEN.light, note)
        pygame.draw.line(surf, LINEN.glow, note.topleft, (note.right - 2, note.top))
        pygame.draw.line(surf, LINEN.dark, (note.right - 1, note.top + 1),
                         (note.right - 1, note.bottom - 1))
        for y in range(note.top + 2, note.bottom - 1, 2):
            pygame.draw.line(surf, LINEN.deep, (note.left + 1, y),
                             (note.right - 3 - rng.randint(0, 1), y))
        surf.set_at((note.centerx, note.top), RED_PAINT.mid)
        x += note.w + 1
    cast_shade(surf, (board.left, board.top, board.w, 2), 0.7)
    for y in range(1, 8):                            # two courses of tiles, widening downwards
        inset = max(0, 5 - y)
        for x in range(1 + inset, pw - 1 - inset):
            k = (x + (y // 4) * 2) % 5
            tones = (1, 3, 3, 2, 1) if y % 4 else (0, 2, 2, 1, 0)
            surf.set_at((x, y), ROOF[4 if y == 1 and 0 < k < 4 else tones[k]])
    pygame.draw.line(surf, ROOF.deep, (1, 8), (pw - 2, 8))
    return scale(outline(surf, INK))


# ── Gods at the roadside ─────────────────────────────────────────────────────

_HERM_HEAD = [          # bearded Hermes with a fillet around curled hair
    "..hHhhe..",
    ".hHhhhhe.",
    ".rrrrrrR.",
    "hHglllmhe",
    "hhkglkmee",
    "hhlgllmhe",
    ".hhhlmhe.",
    ".hHhnhhe.",
    ".hhHhhee.",
    "..hhhee..",
    "...hee...",
]


@cached
def herm(w: int = 1, h: int = 2, variant: int = 0) -> pygame.Surface:
    """A herm: the square marble pillar with Hermes' head that guards roads and doors."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    cx, shoulder = pw // 2, 13
    shaft = pygame.Rect(cx - 4, shoulder, 8, ph - shoulder - 4)
    pygame.draw.rect(surf, MARBLE.light, shaft)
    pygame.draw.line(surf, MARBLE.glow, shaft.topleft, (shaft.left, shaft.bottom - 1))
    pygame.draw.rect(surf, MARBLE.mid, (shaft.right - 3, shaft.top, 1, shaft.h))
    pygame.draw.rect(surf, MARBLE.dark, (shaft.right - 2, shaft.top, 2, shaft.h))
    pygame.draw.rect(surf, MARBLE.light, (cx - 6, shoulder + 1, 12, 3))       # arm stubs
    pygame.draw.line(surf, MARBLE.dark, (cx - 6, shoulder + 3), (cx + 5, shoulder + 3))
    for y in (shoulder + 10, shoulder + 12):                                 # an inscription
        for x in range(cx - 2, cx + 1 + (y % 2)):
            surf.set_at((x, y), MARBLE.deep)
    stamp(surf, _HERM_HEAD, {"g": MARBLE.glow, "l": MARBLE.light, "m": MARBLE.mid,
                             "k": INK,
                             "r": RED_PAINT.mid, "R": RED_PAINT.dark, "n": RED_PAINT.light,
                             "h": CURLS.mid, "H": CURLS.light, "e": CURLS.dark}, (cx - 5, 2))
    stamp(surf, ["Gg....gG", ".GgdgGg.", "...gG..."], GARLAND, (cx - 4, shoulder + 3))
    pygame.draw.rect(surf, STONE.light, (cx - 6, ph - 5, 12, 4))
    pygame.draw.line(surf, STONE.glow, (cx - 6, ph - 5), (cx + 3, ph - 5))
    pygame.draw.line(surf, STONE.dark, (cx - 6, ph - 2), (cx + 5, ph - 2))
    return scale(outline(surf, INK))


@cached
def votive_shrine(w: int = 1, h: int = 2, variant: int = 0) -> pygame.Surface:
    """A little painted shrine on a pillar: a goddess in her niche, ribbons, an offering."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    cx = pw // 2
    pygame.draw.rect(surf, STONE.mid, (cx - 3, 17, 6, ph - 21))
    pygame.draw.line(surf, STONE.light, (cx - 3, 17), (cx - 3, ph - 5))
    pygame.draw.line(surf, STONE.dark, (cx + 2, 17), (cx + 2, ph - 5))
    pygame.draw.rect(surf, MARBLE.light, (1, 14, 14, 3))                      # shelf
    pygame.draw.line(surf, MARBLE.glow, (1, 14), (12, 14))
    pygame.draw.line(surf, MARBLE.dark, (1, 16), (14, 16))
    pygame.draw.rect(surf, MARBLE.light, (2, 5, 12, 9))
    pygame.draw.rect(surf, (52, 60, 100), (4, 6, 8, 8))
    pygame.draw.line(surf, MARBLE.dark, (13, 5), (13, 13))
    for y in range(5):                                                       # gable
        pygame.draw.line(surf, MARBLE.light if y else GOLD.light, (cx - 2 - y * 3 // 2, y + 1),
                         (cx + 1 + y * 3 // 2, y + 1))
    pygame.draw.line(surf, RED_PAINT.mid, (3, 5), (12, 5))
    surf.set_at((cx - 1, 3), RED_PAINT.mid)
    surf.set_at((cx, 3), RED_PAINT.mid)
    stamp(surf, [".gg.", ".gl.", "glly", ".ll.", ".lm.", ".lm.", "llmm"],     # clay figurine
          {"g": GOLD.light, "l": CLAY.glow, "m": CLAY.mid, "y": GOLD.mid}, (cx - 2, 7))
    for x, color, length in ((2, RED_PAINT.mid, 8), (4, LINEN.light, 6), (11, OCHRE.mid, 7),
                             (13, RED_PAINT.light, 9)):                      # ribbons
        for i in range(length):
            surf.set_at((x + (i // 3) % 2, 17 + i), color)
    pygame.draw.rect(surf, STONE.light, (cx - 6, ph - 5, 12, 4))
    pygame.draw.line(surf, STONE.dark, (cx - 6, ph - 2), (cx + 5, ph - 2))
    stamp(surf, [".oxo.", "kllmk", ".kkk."],                                 # a bowl at its foot
          {"o": FIGS.light, "x": FIGS.mid, "k": details.GLAZE, "l": CLAY.light, "m": CLAY.mid},
          (cx - 2, ph - 7))
    return scale(outline(surf, INK))


@cached
def bronze_tripod(w: int = 1, h: int = 2, variant: int = 0) -> pygame.Surface:
    """A victor's bronze tripod cauldron, dedicated on a stone base."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    cx, base = pw // 2, ph - 7
    for x in (cx - 5, cx + 1):                                               # ring handles
        stamp(surf, [".gl.", "g..m", "l..m", ".md."],
              {"g": BRONZE.glow, "l": BRONZE.light, "m": BRONZE.mid, "d": BRONZE.dark}, (x, 2))
    stamp(surf, ["gggglllllmmd", "lkgklkmkmkmd", ".gllllmmmdd.", ".lglllmmmdd.",
                 "..llmmmddd..", "...mmmdd...."],
          {"g": BRONZE.glow, "l": BRONZE.light, "m": BRONZE.mid, "d": BRONZE.dark,
           "k": BRONZE.deep}, (cx - 6, 6))
    pygame.draw.rect(surf, STONE.light, (1, base, 14, 6))
    pygame.draw.line(surf, STONE.glow, (1, base), (12, base))
    pygame.draw.rect(surf, STONE.mid, (2, base + 2, 12, 4))
    details.meander(surf, 3, 13, base + 2, STONE.dark)
    surf = outline(surf, INK)
    # The slender legs go on afterwards: outlined, they would close into a box
    for y in range(11, base):
        spread = 4 + (y - 11) * 2 // (base - 11)
        for x, color in ((cx - 1 - spread, BRONZE.deep), (cx - spread, BRONZE.light),
                         (cx - 1 + spread, BRONZE.mid), (cx + spread, BRONZE.deep)):
            surf.set_at((x, y), color)
        if y > 12:
            surf.set_at((cx - 1, y), BRONZE.light)
            surf.set_at((cx, y), BRONZE.dark)
    pygame.draw.line(surf, BRONZE.mid, (cx - 4, base - 5), (cx + 3, base - 5))
    return scale(surf)


# ── Work and storage ─────────────────────────────────────────────────────────

_PITHOS_SHAPE = [(4, 3), (4, 3), (5, 6), (1.5, 11), (3, 18), (5.5, 22.5), (5.5, 22.5),
                 (10.5, 22.5), (10.5, 22.5), (13, 18), (14.5, 11), (11, 6), (12, 3), (12, 3)]


@cached
def pithoi(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Man-high storage jars for oil and grain, one per tile; one has a wooden lid."""
    surf = canvas(w, h)
    ph = surf.get_height()
    for i in range(w):
        lift = (i + variant) % 2 * 2
        x, y = i * T, ph - 24 - lift
        jar = shape_mask((T, 24), smooth(_PITHOS_SHAPE))
        fill_lit(surf, jar, CLAY, ball_light((8, 11), (8, 14), 0.5, 0.52), (x, y))
        for band, height in ((9, 1), (14, 1)):                               # raised rope bands
            for bx in range(T):
                if jar.get_at((bx, band)):
                    surf.set_at((x + bx, y + band), CLAY.glow if bx < 6 else CLAY.light
                                if bx % 2 else CLAY.dark)
                    surf.set_at((x + bx, y + band + height), CLAY.dark)
        for bx in range(2, 14, 2):                                           # a painted wave
            if jar.get_at((bx, 11)):
                surf.set_at((x + bx, y + 11 + bx // 2 % 2), details.GLAZE)
                surf.set_at((x + bx + 1, y + 12 - bx // 2 % 2), details.GLAZE)
        if (i + variant) % 2:
            beam(surf, (x + 3, y + 1, 10, 2))
            beam(surf, (x + 6, y - 1, 4, 2))
        else:
            pygame.draw.rect(surf, CLAY.light, (x + 3, y + 2, 10, 2))
            pygame.draw.line(surf, CLAY.glow, (x + 3, y + 2), (x + 9, y + 2))
            pygame.draw.line(surf, INK, (x + 5, y + 2), (x + 11, y + 2))
    return scale(outline(surf, INK))


@cached
def olive_press(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Olive mill: two round stones on a beam, rolling in a stone basin."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    cx = pw // 2
    basin = pygame.Rect(2, ph - 18, pw - 4, 11)
    body = shape_mask((pw, ph), smooth([(2, ph - 12), (cx, ph - 16), (pw - 2, ph - 12),
                                        (pw - 5, ph - 4), (cx, ph - 1), (5, ph - 4)]))
    fill_lit(surf, body, STONE, lambda x, y: 0.74 - x / pw * 0.5 - (y - ph + 12) * 0.012)
    pygame.draw.ellipse(surf, STONE.light, basin)
    pygame.draw.arc(surf, STONE.glow, basin, 1.4, 3.5)
    trough = basin.inflate(-5, -4)
    pygame.draw.ellipse(surf, STONE.deep, trough)
    pygame.draw.ellipse(surf, (92, 88, 52), trough.inflate(-2, -2).move(0, 1))
    for i, x in enumerate(range(trough.left + 4, trough.right - 3, 3)):       # olives in it
        surf.set_at((x, trough.centery + 2 + i % 2), (128, 130, 70) if i % 3 else (70, 50, 74))
    beam(surf, (cx - 2, ph - 27, 4, 15))                                     # the axle post
    for x, far in ((cx - 12, False), (cx + 3, True)):                        # the millstones
        stone = shape_mask((9, 13), smooth([(4.5, 0), (9, 3), (9, 10), (4.5, 13), (0, 10),
                                            (0, 3)]))
        fill_lit(surf, stone, STONE, ball_light((4, 5), (6, 8), 0.42 if far else 0.56, 0.5),
                 (x, ph - 25))
    beam(surf, (0, ph - 20, pw, 3))                                          # the push beam
    for x in (cx - 8, cx + 7):
        pygame.draw.rect(surf, BRONZE.mid, (x - 1, ph - 20, 2, 3))
    return scale(outline(surf, INK))


_HIVE = [               # the round end of a clay tube hive: rim, sealed lid, flight hole
    "..kkkkkk..",
    ".kgllmmmk.",
    "kglDDDDmdk",
    "klDyyoODdk",
    "kDyyyooDdk",
    "kDyyoooDdk",
    "kmDokkODdk",
    "kmdDDDDddk",
    ".kmmddddk.",
    "..kkkkkk..",
]


@cached
def beehives(w: int = 2, h: int = 2, variant: int = 0) -> pygame.Surface:
    """Clay tube hives stacked on a stone bench, their round ends to the sun."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("beehives", w, h, variant)
    bench = pygame.Rect(1, ph - 7, pw - 2, 6)
    pygame.draw.rect(surf, STONE.mid, bench)
    pygame.draw.rect(surf, STONE.light, (bench.left, bench.top, bench.w, 2))
    pygame.draw.line(surf, STONE.glow, bench.topleft, (bench.right - 5, bench.top))
    for x in range(bench.left + 6, bench.right - 2, 8):
        pygame.draw.line(surf, STONE.dark, (x, bench.top + 2), (x, bench.bottom - 1))
    pygame.draw.line(surf, STONE.dark, (bench.left, bench.bottom - 1),
                     (bench.right - 1, bench.bottom - 1))
    count = (pw - 4) // 9
    left = (pw - count * 9) // 2
    for row in range(2):
        for i in range(count - row):
            clay = CLAY if (i + row) % 3 else WICKER
            palette = {"k": INK, "D": clay.deep, "d": clay.dark, "m": clay.mid, "l": clay.light,
                       "g": clay.glow, "y": OCHRE.light, "o": OCHRE.mid, "O": OCHRE.dark}
            stamp(surf, _HIVE, palette, (left + i * 9 + row * 4, bench.top - 9 - row * 8))
    surf = outline(surf, INK)
    for _ in range(3 + w):                                                   # bees
        x, y = rng.randrange(1, pw - 3), rng.randrange(1, ph - 14)
        if not surf.get_at((x, y)).a:
            surf.set_at((x, y), (236, 184, 64))
            surf.set_at((x + 1, y), INK)
    return scale(surf)


@cached
def grape_arbor(w: int = 3, h: int = 3, variant: int = 0) -> pygame.Surface:
    """A vine trained over poles; there is room to walk and rest in its shade."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("arbor", w, h, variant)
    back, front = 13, 19
    for x in (11, pw - 13):                                                  # rear posts
        beam(surf, (x, back, 2, ph - 8 - back))
    for x in (2, pw - 5):
        beam(surf, (x, front, 3, ph - 1 - front))
    for x in range(4, pw - 4, 7):                                            # cross poles
        pygame.draw.line(surf, WOOD.dark, (x, back - 3), (x, front))
    beam(surf, (0, front, pw, 2))
    details.stem(surf, pw - 7, front, ph - 1, variant)
    details.vine_canopy(surf, rng, 5, pw - 5, front - 1, depth=4)
    return scale(outline(surf, INK))


def arbor_footprint(w: int, h: int) -> Rects:
    """Only the front posts block."""
    pw, ph = w * T, h * T
    return [(1, ph - 5, 5, 4), (pw - 6, ph - 5, 5, 4)]


def arbor_shadow(w: int, h: int, variant: int = 0) -> Shapes:
    pw, ph = w * T, h * T
    return [("rect", (4, ph - 16, pw - 4, 16))]


_FISH = [".bb..b", "bBbbbb", ".ll..b"]


@cached
def market_stall(w: int = 3, h: int = 3, variant: int = 0) -> pygame.Surface:
    """A trestle table under a striped awning; ``variant`` picks the goods and the dye."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("stall", w, h, variant)
    dye = CLOTHS[variant % len(CLOTHS)][0]
    counter = pygame.Rect(3, ph - 19, pw - 6, 7)
    for x in (3, pw - 6):                                                    # poles
        beam(surf, (x, 10, 3, ph - 11))
    pygame.draw.rect(surf, LINEN.mid, (counter.left, counter.bottom, counter.w, 9))   # skirt
    for x in range(counter.left + 3, counter.right, 6):
        pygame.draw.line(surf, LINEN.dark, (x, counter.bottom + 2), (x, ph - 4))
        pygame.draw.line(surf, LINEN.light, (x + 1, counter.bottom + 1), (x + 1, ph - 4))
    pygame.draw.line(surf, LINEN.deep, (counter.left, counter.bottom),
                     (counter.right - 1, counter.bottom))
    details.meander(surf, counter.left + 1, counter.right - 1, ph - 7, dye.mid)
    beam(surf, counter)
    pygame.draw.rect(surf, WOOD.light, counter.inflate(-2, -3))
    _goods(surf, rng, counter, variant)

    # Awning: a sloping striped cloth with a scalloped, tasselled edge
    top, bottom = 4, 17
    for y in range(top, bottom):
        spread = (y - top) * 3 // (bottom - top)
        for x in range(4 - spread, pw - 4 + spread):
            stripe = LINEN if (x + 200 - (x - pw // 2) * (y - top) // 60) // 5 % 2 else dye
            level = 3 if y < top + 5 else 2
            surf.set_at((x, y), stripe[level - (x > pw * 3 // 4)])
    pygame.draw.line(surf, LINEN.glow, (4, top), (pw * 2 // 3, top))
    for x in range(1, pw - 1):
        stripe = LINEN if (x - 1) // 5 % 2 else dye
        for dy in range(3 if (x - 1) % 5 in (1, 2, 3) else 2):
            surf.set_at((x, bottom + dy), stripe[1 if dy else 2])
    cast_shade(surf, (counter.left + 1, bottom + 3, counter.w - 2, 4), 0.35)
    return scale(outline(surf, INK))


def _goods(surf: pygame.Surface, rng: random.Random, counter: pygame.Rect,
           variant: int) -> None:
    """Baskets and wares on a market table."""
    y = counter.top - 2
    if variant % 2 == 0:                             # fruit, loaves and fish
        for x, fruit in ((counter.left + 2, FIGS), (counter.left + 13, ramp((132, 140, 72)))):
            for i in range(9):
                color = fruit[rng.randint(1, 3)]
                surf.set_at((x + i, y - 1 - (2 < i < 7)), color)
                surf.set_at((x + i, y), fruit[1])
            stamp(surf, ["wWwWwWwWd", ".wWwWwWd."], {"w": WICKER.light, "W": WICKER.dark,
                                                     "d": WICKER.deep}, (x, y + 1))
        for x in (counter.left + 24, counter.left + 29):
            stamp(surf, [".glm.", "glkmd", ".mmd."],
                  {"g": BREAD.glow, "l": BREAD.light, "m": BREAD.mid, "d": BREAD.dark,
                   "k": BREAD.dark}, (x, y + (x % 2)))
        stamp(surf, _FISH, {"b": (126, 148, 166), "B": (60, 70, 92), "l": (206, 216, 214)},
              (counter.right - 8, y + 1))
    else:                                            # the potter's table
        for i, x in enumerate(range(counter.left + 6, counter.right - 4, 10)):
            details.jar(surf, x, counter.top + 3, tall=i % 2 == 0)


def stall_footprint(w: int, h: int) -> Rects:
    pw, ph = w * T, h * T
    return [(2, ph - 14, pw - 4, 13)]


def stall_shadow(w: int, h: int, variant: int = 0) -> Shapes:
    pw, ph = w * T, h * T
    return [("rect", (4, ph - 1, pw - 4, 3)), ("rect", (pw - 2, ph - 14, 4, 15))]
