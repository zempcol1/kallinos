"""The temple of Athena from outside: a Doric front in full color.

Greek temples were painted, not bare marble: blue triglyphs, red and gold mouldings,
a colored pediment. Everything draws at logical size for a front of ``w`` × ``h`` tiles.
"""

from __future__ import annotations

import pygame

import settings as s
from systems.sprites import details, roofs
from systems.sprites.palette import (
    BLUE_PAINT, BRONZE, DARKNESS, INK, MARBLE, RED_PAINT, ROOF, cast_shade, ramp,
)
from systems.sprites.pixel_art import cached, canvas, outline, scale, stamp

T = s.TILE_SIZE
GOLD = ramp((222, 172, 74), 0.9)
WICKER = ramp((186, 148, 92))
_MARBLE_KEYS = {"D": MARBLE.deep, "d": MARBLE.dark, "m": MARBLE.mid, "l": MARBLE.light,
                "g": MARBLE.glow, "r": RED_PAINT.mid, "R": RED_PAINT.dark, "b": BLUE_PAINT.mid,
                "B": BLUE_PAINT.dark, "y": GOLD.mid, "Y": GOLD.light, "k": INK}

# The pediment: Athena's owl on a bronze shield between warriors, lions and serpents
_SHIELD = [
    "...YYYYY...",
    ".YYrrrrryY.",
    ".Yrr...rry.",
    "Yrr.....rry",
    "Yr.......ry",
    "Yr.......ry",
    "Yr.......ry",
    "yrr.....rrk",
    ".yrr...rrk.",
    ".yyrrrrrkk.",
    "...yyykk...",
]
_OWL = [
    "l.....l",
    "llllmmm",
    "lkylkym",
    "llymymd",
    ".lldmd.",
    ".lmmdd.",
    "..y.y..",
]
_WARRIOR = [            # facing right, towards the shield
    "...rr..",
    "..rlm..",
    "...ll..",
    ".lllmyy",
    ".l.lmyy",
    "..rrryy",
    "..ll.md",
    ".ll...m",
    "ll...mm",
]
_LION = [
    "..........",
    ".l....yyy.",
    "l.lllyyly.",
    ".lllllyyll",
    ".lmmmmyy..",
    ".l.m..lm..",
    "ll.mm.llm.",
]
_SERPENT = [
    ".......ll.",
    "...ll.lmrl",
    ".llmmlm...",
    "lmm..mm...",
]
_AKROTERION = [         # the great palmette on the roof's peak
    "....Y....",
    "..Y.Y.Y..",
    "Y.rYyYr.Y",
    "rY.ryr.Yr",
    ".rYbYbYr.",
    "..rybyr..",
    "...yBy...",
    "..yyyyy..",
]
_CORNER = [
    "..Y..",
    "Y.y.Y",
    "ryYyr",
    ".rbr.",
    ".yyy.",
]


def _flipped(rows: list[str]) -> list[str]:
    return [row[::-1] for row in rows]


def _ornament(surf: pygame.Surface, rows: list[str], pos: tuple[int, int]) -> None:
    """A gilded ornament with its own dark edge, so it stands out against the tiles."""
    edge = {key: ROOF.deep for key in _MARBLE_KEYS}
    for dx, dy in ((-1, 0), (1, 0), (0, -1)):
        stamp(surf, rows, edge, (pos[0] + dx, pos[1] + dy))
    stamp(surf, rows, _MARBLE_KEYS, pos)


def fluted_column(surf: pygame.Surface, cx: int, top: int, bottom: int, width: int = 8) -> None:
    """A Doric column: tapering fluted shaft, painted necking, round echinus, square abacus."""
    flutes = (2, 4, 3, 2, 3, 2, 1, 2, 1, 0) if width > 8 else (2, 4, 3, 2, 3, 1, 1, 0)
    height = bottom - top
    for y in range(top, bottom):
        inset = 1 if y - top < height * 0.45 else 0
        half = width // 2
        for i in range(inset, width - inset):
            surf.set_at((cx - half + i, y), MARBLE[flutes[i]])
    for i, y in enumerate(range(top + 11, bottom - 4, 12)):                  # drum joints
        for x in range(cx - width // 2 + 1, cx + width // 2 - 1):
            if (x + i) % 3:
                surf.set_at((x, y), MARBLE.dark)
    half = width // 2
    pygame.draw.line(surf, RED_PAINT.mid, (cx - half + 1, top + 4), (cx + half - 2, top + 4))
    pygame.draw.rect(surf, MARBLE.light, (cx - half, top + 2, width, 2))      # echinus
    pygame.draw.line(surf, MARBLE.dark, (cx - half + 1, top + 3), (cx + half - 1, top + 3))
    surf.set_at((cx + half - 1, top + 2), MARBLE.dark)
    pygame.draw.rect(surf, MARBLE.glow, (cx - half - 1, top, width + 2, 2))   # abacus
    pygame.draw.line(surf, MARBLE.mid, (cx - half - 1, top + 1), (cx + half, top + 1))
    pygame.draw.line(surf, MARBLE.deep, (cx + half, top), (cx + half, top + 1))


def steps(surf: pygame.Surface, left: int, right: int, top: int, count: int = 3) -> None:
    """Broad marble steps: sunlit treads over shaded risers, each wider than the last."""
    for i in range(count):
        y, x0, x1 = top + i * 3, left - i, right + i
        pygame.draw.line(surf, MARBLE.glow, (x0, y), (x1 - 1, y))
        pygame.draw.line(surf, MARBLE.mid, (x0, y + 1), (x1 - 1, y + 1))
        pygame.draw.line(surf, MARBLE.dark, (x0, y + 2), (x1 - 1, y + 2))
        for x in range(x0 + 7 + i * 5, x1 - 2, 17):                           # block joints
            surf.set_at((x, y + 1), MARBLE.dark)
            surf.set_at((x, y + 2), MARBLE.deep)


def _entablature(surf: pygame.Surface, pw: int, top: int) -> None:
    """Cornice, frieze of blue triglyphs and red-figured metopes, architrave with a key."""
    pygame.draw.rect(surf, MARBLE.light, (0, top, pw, 2))
    pygame.draw.line(surf, MARBLE.glow, (0, top), (pw - 1, top))
    pygame.draw.line(surf, RED_PAINT.dark, (1, top + 2), (pw - 2, top + 2))
    frieze = top + 3
    pygame.draw.rect(surf, MARBLE.light, (2, frieze, pw - 4, 5))
    period = 9
    first = (pw % period) // 2 - 2
    for i, x in enumerate(range(first, pw, period)):
        for dx, color in enumerate((BLUE_PAINT.light, BLUE_PAINT.deep, BLUE_PAINT.mid,
                                    BLUE_PAINT.deep, BLUE_PAINT.dark)):
            if 2 <= x + dx < pw - 2:
                pygame.draw.line(surf, color, (x + dx, frieze), (x + dx, frieze + 4))
        rosette = GOLD if i % 2 else RED_PAINT                               # metope reliefs
        if x + 8 < pw - 2:
            stamp(surf, [".l.", "lml", ".d."],
                  {"l": rosette.light, "m": rosette.mid, "d": rosette.dark}, (x + 5, frieze + 1))
    pygame.draw.line(surf, GOLD.mid, (2, frieze + 5), (pw - 3, frieze + 5))
    pygame.draw.rect(surf, MARBLE.mid, (2, frieze + 6, pw - 4, 3))
    pygame.draw.line(surf, MARBLE.light, (2, frieze + 6), (pw - 3, frieze + 6))
    pygame.draw.line(surf, MARBLE.deep, (2, frieze + 8), (pw - 3, frieze + 8))


ENTABLATURE_HEIGHT = 12


def _pediment(surf: pygame.Surface, pw: int, base: int, rise: int) -> None:
    """The gable: painted raking cornice around a blue field with its sculptures."""
    cx, apex = pw / 2, base - rise
    pygame.draw.polygon(surf, MARBLE.light, [(0, base), (cx, apex), (pw - 1, base)])
    pygame.draw.polygon(surf, BLUE_PAINT.dark,
                        [(11, base - 1), (cx, apex + 5), (pw - 12, base - 1)])
    for x in range(pw):                                                      # painted moulding
        y = apex + abs(x + 0.5 - cx) / cx * rise
        lit = x < cx
        surf.set_at((x, round(y)), GOLD.light if lit else GOLD.mid)
        for dy, color in ((1, MARBLE.glow if lit else MARBLE.mid),
                          (2, RED_PAINT.mid if x // 2 % 2 else MARBLE.light)):
            if round(y) + dy < base:
                surf.set_at((x, round(y) + dy), color)
    field = BLUE_PAINT.deep
    for x in range(14, pw - 14):                                             # shade under it
        y = round(apex + abs(x + 0.5 - cx) / cx * rise) + 5
        for dy in range(2):
            if y + dy < base - 1:
                surf.set_at((x, y + dy), field)
    middle = pw // 2
    palette = dict(_MARBLE_KEYS)
    for rows, inner in ((_WARRIOR, 8), (_LION, 17), (_SERPENT, 29)):
        height, width = len(rows), len(rows[0])
        stamp(surf, rows, palette, (middle - inner - width, base - 1 - height))
        stamp(surf, _flipped(rows), palette, (middle + inner, base - 1 - height))
    pygame.draw.circle(surf, BLUE_PAINT.deep, (middle, base - 7), 5)
    stamp(surf, _SHIELD, {**palette, "Y": BRONZE.glow, "y": BRONZE.mid, "k": BRONZE.dark},
          (middle - 6, base - 13))
    stamp(surf, _OWL, {**palette, "l": GOLD.glow, "m": GOLD.light, "d": GOLD.mid, "y": GOLD.dark},
          (middle - 4, base - 11))


def _porch(surf: pygame.Surface, left: int, right: int, top: int, bottom: int) -> None:
    """The shaded porch: a painted back wall and tall bronze doors with light behind them."""
    pygame.draw.rect(surf, DARKNESS.mid, (left, top, right - left, bottom - top))
    pygame.draw.rect(surf, DARKNESS.deep, (left, top, right - left, 6))
    pygame.draw.rect(surf, (74, 40, 52), (left, bottom - 9, right - left, 9))  # red dado
    pygame.draw.line(surf, (112, 62, 60), (left, bottom - 9), (right - 1, bottom - 9))
    cx = (left + right) // 2
    door = pygame.Rect(cx - 8, top + 5, 16, bottom - top - 5)
    pygame.draw.rect(surf, MARBLE.deep, door.inflate(4, 0).move(0, -1))
    pygame.draw.rect(surf, MARBLE.dark, (door.left - 3, door.top - 2, door.w + 6, 2))
    pygame.draw.rect(surf, BRONZE.dark, door)
    for x in (door.left, cx):
        pygame.draw.line(surf, BRONZE.mid, (x + 1, door.top), (x + 1, door.bottom - 1))
        for y in range(door.top + 2, door.bottom - 4, 7):                    # bossed panels
            pygame.draw.rect(surf, BRONZE.deep, (x + 2, y, 5, 5), 1)
            surf.set_at((x + 4, y + 2), BRONZE.light)
    pygame.draw.line(surf, (255, 226, 150), (cx, door.top + 1), (cx, door.bottom - 1))
    pygame.draw.line(surf, BRONZE.light, (cx - 1, door.top + 5), (cx - 1, door.bottom - 1))
    for side in (-1, 1):                                                     # hung shields
        x = cx + side * 19
        pygame.draw.circle(surf, BRONZE.dark, (x, top + 13), 3)
        pygame.draw.circle(surf, BRONZE.mid, (x, top + 13), 2)
        surf.set_at((x - 1, top + 12), BRONZE.glow)


@cached
def temple(w: int = 7, h: int = 6, variant: int = 0) -> pygame.Surface:
    """Doric temple seen from the front and above, its long tiled roof running back."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    floor = ph - 10                                 # top of the steps
    col_top = floor - round(ph * 0.32)
    base = col_top - ENTABLATURE_HEIGHT             # foot of the pediment
    rise = round(pw * 0.165)
    apex, back = base - rise, 8                     # the ridge runs from apex up to back
    cx = pw / 2

    slope = rise / cx
    roofs.lay_tiles(surf, [(1, base), (cx, apex), (cx, back), (1, back + rise)],
                    lambda x, y: (y + slope * x, x * 1.05), 0.7, ("temple", "left"))
    roofs.lay_tiles(surf, [(pw - 1, base), (cx, apex), (cx, back), (pw - 1, back + rise)],
                    lambda x, y: (y + slope * (pw - 1 - x), (pw - 1 - x) * 1.05), -0.9,
                    ("temple", "right"))
    for i, y in enumerate(range(back + rise + 3, base - 2, 7)):               # antefixes
        for x in (2, pw - 3):
            roofs.antefix(surf, x, y + 2, blue=i % 2 == 0)
    roofs.ridge(surf, (cx, back + 1), (cx, apex - 3))
    stamp(surf, _CORNER, _MARBLE_KEYS, (round(cx) - 3, back - 5))

    _porch(surf, 5, pw - 5, col_top, floor)
    _pediment(surf, pw, base, rise)
    _entablature(surf, pw, base)
    _ornament(surf, _AKROTERION, (round(cx) - 5, apex - 7))
    _ornament(surf, _CORNER, (1, base - 5))
    _ornament(surf, _flipped(_CORNER), (pw - 6, base - 5))
    count = max(2, w - 1)
    for i in range(count):
        fluted_column(surf, round(9 + i * (pw - 18) / (count - 1)), col_top, floor)
    for i, strength in enumerate((0.8, 0.6, 0.35)):                          # shade of the eave
        cast_shade(surf, (3, col_top + 2 + i, pw - 6, 1), strength)
    steps(surf, 3, pw - 3, floor)
    _offerings(surf, pw, ph)
    return scale(outline(surf, INK))


def _offerings(surf: pygame.Surface, pw: int, ph: int) -> None:
    """What people left on the steps, clear of the door."""
    bottom = ph - 5
    details.jar(surf, 17, bottom, tall=False)
    details.jar(surf, pw - 18, bottom, tall=True)
    details.jar(surf, pw - 27, bottom, tall=False)
    stamp(surf, ["...a.b...", "..abbab..", ".wabbabw.", "wWwWwWwWd", ".WwWwWwd."],
          {"a": (158, 100, 134), "b": (104, 58, 92), "w": WICKER.light, "W": WICKER.dark,
           "d": WICKER.deep}, (24, bottom - 4))                              # a basket of figs


def temple_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    return [(1, round(ph * 0.35), pw - 2, ph - round(ph * 0.35) - 1)]
