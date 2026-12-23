"""The game's own lettering, written stroke by stroke with a broad pen.

Every glyph is a few strokes on a small sheet, so the same letter can be written at every
size with the canvas' own fine pixels, instead of being a small picture blown up. The pen is
flat like a reed: strokes that run down are thick, strokes that run across are thin.

**The sheet:** x starts at the left edge of the letter. Row 0 is the top of capitals, digits
and ascenders, row 4 the top of small letters, row 13 the line they stand on, row 17 the end
of descenders. A glyph is ``(width, strokes)``; strokes are separated by ``/`` and are points
``x,y`` to go through, in straight lines. In front of the points can stand:

- ``'``  the pen's thin edge (hairlines and serifs),
- ``~``  a smooth curve through the points,
- ``o``  an oval; its two points are the corners of the box around it.

``PixelFont`` mimics the parts of ``pygame.font.Font`` the game uses (``render``, ``size``,
``get_height``, ``get_linesize``), so it drops in through ``widgets.font``.
"""

from __future__ import annotations

import functools
import math

import pygame

CAPS, CELL, LINE = 14, 18, 22       # rows of capitals, of a line of text, and line to line
BASELINE = CAPS - 1
SHADE = 0.86                        # the foot of a letter is this much darker than its head
STEP = 0.2                          # px between two dabs of the pen
OVAL_STEPS = 96

Point = tuple[float, float]

_GLYPHS: dict[str, tuple[int, str]] = {
    # ── Capitals ─────────────────────────────────────────────────────────────
    "A": (12, "' 2,13 5,1 / 5,0 9,13 / ' 3,9 9,9 / ' 0,13 4,13 / ' 8,13 11,13"),
    "B": (10, "1,0 1,13 / ' 0,0 6,0 / ' 2,6 6,6 / ' 0,13 6,13 / ~ 5,0 7,2 7,4 5,6"
              " / ~ 5,6 8,8 8,11 5,13"),
    "C": (11, "~ 9,3 7,0 4,0 1,3 0,6.5 1,10 4,13 7,13 9,11 / ' 10,0 10,3"),
    "D": (12, "1,0 1,13 / ' 0,0 6,0 / ' 0,13 6,13 / ~ 5,0 8,1 10,4 10,9 8,12 5,13"),
    "E": (10, "1,0 1,13 / ' 0,0 8,0 8,2 / ' 2,6 6,6 / ' 6,5 6,7 / ' 0,13 9,13 9,11"),
    "F": (9, "1,0 1,13 / ' 0,0 8,0 8,2 / ' 2,6 6,6 / ' 6,5 6,7 / ' 0,13 4,13"),
    "G": (12, "~ 9,3 7,0 4,0 1,3 0,6.5 1,10 4,13 7,13 9,12 / 9,8 9,12 / ' 7,8 11,8"
              " / ' 10,0 10,3"),
    "H": (12, "1,0 1,13 / 9,0 9,13 / ' 2,6 9,6 / ' 0,0 3,0 / ' 8,0 11,0 / ' 0,13 3,13"
              " / ' 8,13 11,13"),
    "I": (4, "1,0 1,13 / ' 0,0 3,0 / ' 0,13 3,13"),
    "J": (7, "4,0 4,10 / ~ 4,9 4,11 2,13 0,12 / ' 3,0 6,0"),
    "K": (12, "1,0 1,13 / ' 9,0 3,7 / 4,6 9,13 / ' 0,0 3,0 / ' 8,0 11,0 / ' 0,13 3,13"
              " / ' 8,13 11,13"),
    "L": (10, "1,0 1,13 / ' 0,0 3,0 / ' 0,13 9,13 9,10"),
    "M": (15, "' 2,0 2,13 / 2,0 6,11 / ' 12,0 7,12 / 11,0 11,13 / ' 0,0 3,0 / ' 11,0 14,0"
              " / ' 0,13 4,13 / ' 10,13 14,13"),
    "N": (13, "' 2,0 2,13 / 2,0 9,13 / ' 10,0 10,13 / ' 0,0 3,0 / ' 8,0 12,0 / ' 0,13 4,13"),
    "O": (12, "o 0,0 10,13"),
    "P": (10, "1,0 1,13 / ' 0,0 6,0 / ' 2,7 6,7 / ~ 5,0 8,2 8,5 5,7 / ' 0,13 4,13"),
    "Q": (12, "o 0,0 10,13 / 5,12 7,15 10,16"),
    "R": (11, "1,0 1,13 / ' 0,0 6,0 / ' 2,6 6,6 / ~ 5,0 8,2 8,4 5,6 / 5,6 8,13 / ' 0,13 3,13"
              " / ' 8,13 10,13"),
    "S": (9, "~ 6,1 4,0 1,1 0,3 1,5 4,6.5 6,8 7,10 6,12 3,13 1,12 / ' 7,0 7,3 / ' 0,10 0,13"),
    "T": (12, "5,0 5,13 / ' 0,2 0,0 11,0 11,2 / ' 4,13 7,13"),
    "U": (12, "1,0 1,9 / ~ 1,8 1,10 3,13 6,13 9,11 / ' 9,0 9,11 / ' 0,0 3,0 / ' 8,0 11,0"),
    "V": (12, "1,0 5,13 / ' 10,0 6,13 / ' 0,0 3,0 / ' 8,0 11,0"),
    "W": (17, "1,0 4,13 / ' 8,1 5,13 / 7,0 10,13 / ' 15,0 11,13 / ' 0,0 3,0 / ' 6,0 9,0"
              " / ' 13,0 16,0"),
    "X": (12, "1,0 9,13 / ' 9,0 2,13 / ' 0,0 3,0 / ' 8,0 11,0 / ' 0,13 4,13 / ' 8,13 11,13"),
    "Y": (12, "1,0 5,7 5,13 / ' 10,0 6,7 / ' 0,0 3,0 / ' 8,0 11,0 / ' 4,13 7,13"),
    "Z": (10, "' 0,2 0,0 9,0 / 7,0 0,13 / ' 0,13 9,13 9,11"),
    # ── Small letters ────────────────────────────────────────────────────────
    "a": (9, "~ 1,5 3,4 5,4 6,6 6,8 / 6,6 6,12 / ' 7,13 8,13 / ' 6,8 3,8 / ~ 3,8 0,9 0,12 2,13"
             " 4,13 6,11"),
    "b": (10, "1,0 1,12 / ' 0,0 1,0 / ' 2,6 4,4 5,4 / ~ 5,4 8,6 8,11 5,13 / ' 1,12 3,13 5,13"),
    "c": (8, "~ 5,5 4,4 3,4 1,5 0,8 1,11 3,13 5,13 6,12 / ' 7,5 7,6"),
    "d": (10, "7,0 7,13 / ' 6,0 7,0 / ' 9,13 8,13 / ' 6,5 4,4 / ~ 4,4 1,5 0,8 1,12 3,13"
              " / ' 3,13 5,13 7,11"),
    "e": (9, "' 1,8 8,8 / ~ 7,8 6,5 4,4 3,4 1,5 0,8 1,11 3,13 5,13 7,12"),
    "f": (7, "2,2 2,13 / ~ 2,3 3,0 5,0 / ' 6,0 6,2 / ' 0,4 5,4 / ' 1,13 5,13"),
    "g": (10, "7,4 7,14 / ' 6,5 4,4 / ~ 4,4 1,5 0,8 1,12 3,13 / ' 3,13 5,13 7,11"
              " / ~ 7,14 6,16 4,17 2,17 1,16 / ' 8,4 9,4"),
    "h": (11, "1,0 1,13 / ' 0,0 1,0 / ' 3,6 5,4 / ~ 5,4 7,4 8,6 8,8 / 8,7 8,13 / ' 0,13 3,13"
              " / ' 7,13 10,13"),
    "i": (4, "1,4 1,13 / 1,0 1,1 / ' 0,4 1,4 / ' 0,13 3,13"),
    "j": (5, "2,4 2,14 / 2,0 2,1 / ~ 2,14 2,16 0,17 / ' 1,4 2,4"),
    "k": (10, "1,0 1,13 / ' 0,0 1,0 / ' 7,4 3,8 / 4,8 7,13 / ' 6,4 9,4 / ' 0,13 3,13"
              " / ' 7,13 9,13"),
    "l": (4, "1,0 1,13 / ' 0,0 1,0 / ' 0,13 3,13"),
    "m": (17, "1,4 1,13 / ' 0,4 1,4 / ' 3,6 5,4 / ~ 5,4 7,5 7,8 / 7,7 7,13 / ' 9,6 11,4"
              " / ~ 11,4 13,5 14,8 / 14,7 14,13 / ' 0,13 3,13 / ' 6,13 9,13 / ' 13,13 16,13"),
    "n": (11, "1,4 1,13 / ' 0,4 1,4 / ' 3,6 5,4 / ~ 5,4 7,4 8,6 8,8 / 8,7 8,13 / ' 0,13 3,13"
              " / ' 7,13 10,13"),
    "o": (9, "o 0,4 7,13"),
    "p": (10, "1,4 1,17 / ' 0,4 1,4 / ' 2,6 4,4 5,4 / ~ 5,4 8,6 8,11 5,13 / ' 2,12 3,13 5,13"
              " / ' 0,17 3,17"),
    "q": (10, "7,4 7,17 / ' 6,5 4,4 / ~ 4,4 1,5 0,8 1,12 3,13 / ' 3,13 5,13 7,11 / ' 6,17 9,17"),
    "r": (8, "1,4 1,13 / ' 0,4 1,4 / ' 3,6 4,5 / ~ 4,4 6,4 / 6,4 6,5 / ' 0,13 4,13"),
    "s": (7, "~ 4,4 2,4 0,5 1,8 4,9 5,11 4,13 1,13 / ' 5,4 5,6 / ' 0,11 0,13"),
    "t": (7, "2,1 2,11 / ~ 2,10 2,12 4,13 5,12 / ' 0,4 5,4"),
    "u": (11, "1,4 1,10 / ~ 1,9 1,11 2,13 4,13 / ' 5,13 7,12 8,10 / 8,4 8,13 / ' 0,4 1,4"
              " / ' 7,4 8,4 / ' 9,13 10,13"),
    "v": (10, "1,4 4,13 / ' 8,4 5,13 / ' 0,4 3,4 / ' 6,4 9,4"),
    "w": (15, "1,4 4,13 / ' 7,5 5,13 / 6,4 9,13 / ' 13,4 10,13 / ' 0,4 3,4 / ' 11,4 14,4"),
    "x": (10, "1,4 7,13 / ' 8,4 1,13 / ' 0,4 3,4 / ' 6,4 9,4 / ' 0,13 3,13 / ' 6,13 9,13"),
    "y": (10, "1,4 4,12 / ' 8,4 4,16 2,17 / 1,17 0,16 / ' 0,4 3,4 / ' 6,4 9,4"),
    "z": (8, "' 0,6 0,4 7,4 / 5,4 0,13 / ' 0,13 7,13 7,11"),
    # ── Digits (all equally wide, so numbers do not jump) ────────────────────
    "0": (9, "o 0,0 7,13"),
    "1": (9, "4,0 4,13 / ' 2,2 4,0 / ' 2,13 7,13"),
    "2": (9, "~ 0,3 1,1 3,0 5,0 7,2 7,4 5,7 0,12 / ' 0,13 8,13 8,11"),
    "3": (9, "~ 0,2 2,0 4,0 6,1 6,4 4,6 / ' 3,6 4,6 / ~ 4,6 7,8 7,11 4,13 2,13 0,11"),
    "4": (9, "5,0 5,13 / ' 5,0 0,9 8,9 / ' 4,13 8,13"),
    "5": (9, "' 1,0 7,0 / ' 1,0 1,6 / ~ 1,6 4,5 7,7 7,10 5,13 2,13 0,11"),
    "6": (9, "~ 6,0 3,1 0,5 0,9 1,12 3,13 5,13 7,11 7,8 5,6 3,6 1,7"),
    "7": (9, "' 0,2 0,0 8,0 / 6,0 2,13"),
    "8": (9, "o 1,0 6,6 / o 0,6 7,13"),
    "9": (9, "~ 1,13 4,12 7,8 7,4 6,1 4,0 2,0 0,2 0,5 2,7 4,7 6,6"),
    # ── Punctuation ──────────────────────────────────────────────────────────
    " ": (4, ""),
    "!": (3, "0,0 0,8 / 0,12 0,13"),
    "?": (8, "~ 0,2 2,0 4,0 6,2 5,5 3,7 3,9 / 3,12 3,13"),
    ".": (3, "0,12 0,13"),
    ",": (3, "0,12 0,14 / ' 0,15 0,16"),
    ":": (3, "0,5 0,6 / 0,12 0,13"),
    ";": (3, "0,5 0,6 / 0,12 0,14 / ' 0,15 0,16"),
    "'": (3, "0,0 0,2 / ' 0,3 0,4"),
    "’": (3, "0,0 0,2 / ' 1,3 0,4"),
    '"': (6, "0,0 0,2 / ' 0,3 0,4 / 4,0 4,2 / ' 4,3 4,4"),
    "“": (7, "' 1,0 0,1 / 0,2 0,3 / ' 5,0 4,1 / 4,2 4,3"),
    "”": (7, "0,0 0,1 / ' 1,2 0,3 / 4,0 4,1 / ' 5,2 4,3"),
    "-": (6, "' 0,8 5,8 / ' 0,8.5 5,8.5 / ' 0,9 5,9"),
    "—": (14, "' 0,8 13,8 / ' 0,8.5 13,8.5 / ' 0,9 13,9"),
    "_": (10, "' 0,14 9,14"),
    "(": (5, "~ 3,0 1,3 0,7 1,11 3,15"),
    ")": (5, "~ 0,0 2,3 3,7 2,11 0,15"),
    "[": (5, "0,0 0,15 / ' 0,0 4,0 / ' 0,15 4,15"),
    "]": (5, "3,0 3,15 / ' 0,0 4,0 / ' 0,15 4,15"),
    "{": (6, "~ 4,0 2,1 2,6 0,7.5 2,9 2,14 4,15"),
    "}": (6, "~ 0,0 2,1 2,6 4,7.5 2,9 2,14 0,15"),
    "/": (8, "' 7,0 0,15"),
    "*": (8, "3,1 3,7 / ' 0,2 7,6 / ' 7,2 0,6"),
    "+": (9, "' 4,4 4,12 / ' 0,8 8,8"),
    "=": (9, "' 0,6 8,6 / ' 0,10 8,10"),
    "<": (8, "' 7,4 0,8 7,12"),
    ">": (8, "' 0,4 7,8 0,12"),
    "`": (4, "' 0,0 2,2"),
    "·": (3, "0,7 0,8"),
    "…": (13, "0,12 0,13 / 5,12 5,13 / 10,12 10,13"),
    "©": (15, "o 0,0 13,13 / ~ 9,5 7,3 4,6 7,10 9,9"),
    # ── Greek capitals with a form of their own ──────────────────────────────
    "Γ": (9, "1,0 1,13 / ' 0,0 8,0 8,2 / ' 0,13 4,13"),
    "Δ": (12, "' 1,13 5,1 / 5,0 9,13 / ' 0,13 11,13"),
    "Θ": (12, "o 0,0 10,13 / ' 4,6 7,6 / ' 4,5 4,7 / ' 7,5 7,7"),
    "Λ": (12, "' 2,13 5,1 / 5,0 9,13 / ' 0,13 4,13 / ' 8,13 11,13"),
    "Ξ": (10, "' 0,2 0,0 9,0 9,2 / ' 2,6 7,6 / ' 2,5 2,7 / ' 7,5 7,7 / ' 0,11 0,13 9,13 9,11"),
    "Π": (12, "1,0 1,13 / 9,0 9,13 / ' 0,0 11,0 / ' 0,13 3,13 / ' 8,13 11,13"),
    "Σ": (10, "' 9,2 9,0 0,0 / 0,0 4,6 / ' 4,6 0,13 / ' 0,13 9,13 9,11"),
    "Φ": (12, "5,0 5,13 / o 0,3 10,10 / ' 4,0 7,0 / ' 4,13 7,13"),
    "Ψ": (13, "5,0 5,13 / ~ 1,0 1,5 3,8 6,8 9,8 11,5 11,0 / ' 4,0 7,0 / ' 4,13 7,13"
              " / ' 0,0 3,0 / ' 10,0 12,0"),
    "Ω": (12, "~ 3,12 0,8 0,4 3,0 7,0 10,4 10,8 7,12 / ' 0,11 0,13 4,13 4,12"
              " / ' 7,12 7,13 11,13 11,11"),
}
# Greek capitals that look like Latin ones
for _greek, _latin in zip("ΑΒΕΖΗΙΚΜΝΟΡΤΥΧ", "ABEZHIKMNOPTYX"):
    _GLYPHS[_greek] = _GLYPHS[_latin]
# Accented letters: the plain letter under a stroke of the pen
for _accented, _plain in zip("áéíóúý", "aeıouy"):
    _width, _strokes = _GLYPHS["i" if _plain == "ı" else _plain]
    _strokes = _strokes.replace(" / 1,0 1,1", "") if _plain == "ı" else _strokes
    _tip = _width // 2
    _GLYPHS[_accented] = (_width, f"{_strokes} / {_tip - 1},0 {_tip - 1},0"
                                  f" / ' {_tip - 1},1 {_tip - 2},2")


# ── The pen ──────────────────────────────────────────────────────────────────

def _strokes_of(ch: str) -> list[tuple[bool, list[Point]]]:
    """The strokes of a glyph: whether the pen is on its thin edge, and the way it goes."""
    result = []
    for stroke in _GLYPHS.get(ch, _GLYPHS["?"])[1].split("/"):
        words = stroke.split()
        points = [tuple(map(float, word.split(","))) for word in words if "," in word]
        if "~" in words:
            points = _curve(points)
        elif "o" in words:
            points = _oval(*points)
        if points:
            result.append(("'" in words, points))
    return result


def _curve(points: list[Point]) -> list[Point]:
    """A smooth way through all points (Catmull-Rom)."""
    padded = [points[0], *points, points[-1]]
    way = []
    for before, start, end, after in zip(padded, padded[1:], padded[2:], padded[3:]):
        for step in range(12):
            t = step / 12
            way.append(tuple(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                       + (3 * b - a - 3 * c + d) * t ** 3)
                for a, b, c, d in zip(before, start, end, after)))
    return [*way, points[-1]]


def _oval(corner: Point, other: Point) -> list[Point]:
    """Round the box between two corners; a little fuller than an ellipse, like a pen's O."""
    cx, cy = (corner[0] + other[0]) / 2, (corner[1] + other[1]) / 2
    rx, ry = (other[0] - corner[0]) / 2, (other[1] - corner[1]) / 2
    way = []
    for step in range(OVAL_STEPS + 1):
        angle = math.tau * step / OVAL_STEPS
        x, y = math.cos(angle), math.sin(angle)
        way.append((cx + rx * math.copysign(abs(x) ** 0.9, x),
                    cy + ry * math.copysign(abs(y) ** 0.9, y)))
    return way


def _round(value: float) -> int:
    return math.floor(value + 0.5)


@functools.cache
def _glyph(ch: str, caps: int) -> pygame.Surface:
    """One glyph in white ink with capitals ``caps`` px tall; text is tinted later."""
    size = caps / CAPS
    nib_down, hair, nib_across = _round(2 * size), _round(size), max(1, int(size))
    columns = _GLYPHS.get(ch, _GLYPHS["?"])[0]
    width = _round(columns * size)
    surf = pygame.Surface((width, _round(CELL * size)), pygame.SRCALPHA)
    down = (caps - nib_across) / BASELINE               # so that feet stand on the line
    for thin, points in _strokes_of(ch):
        nib = hair if thin else nib_down
        across = (width - nib) / max(1, columns - (1 if thin else 2))
        way = [(x * across, y * down) for x, y in points]
        for (x0, y0), (x1, y1) in zip(way, way[1:] or way):
            dabs = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / STEP))
            for i in range(dabs + 1):
                surf.fill((255, 255, 255), (_round(x0 + (x1 - x0) * i / dabs),
                                            _round(y0 + (y1 - y0) * i / dabs),
                                            nib, nib_across))
    return surf


class PixelFont:
    """The game's lettering at one size, with a pygame-Font-like API."""

    def __init__(self, caps: int) -> None:
        self.caps = caps
        self.shadow = max(1, caps // CAPS)              # how far its shadow falls, in px
        self._gap = _round(caps / CAPS)

    def _advance(self, ch: str) -> int:
        return _glyph(ch, self.caps).get_width() + self._gap

    def size(self, text: str) -> tuple[int, int]:
        width = sum(map(self._advance, text)) - (self._gap if text else 0)
        return width, self.get_height()

    def get_height(self) -> int:
        return _round(CELL * self.caps / CAPS)

    def get_linesize(self) -> int:
        return _round(LINE * self.caps / CAPS)

    def render(self, text: str, antialias: bool = False, color: tuple = (255, 255, 255),
               background: tuple | None = None) -> pygame.Surface:
        """Text as a transparent surface (``antialias`` is ignored: pixels stay crisp)."""
        surf = self._written(text, tuple(color[:3])).copy()         # the caller may fade it
        if background is not None:
            backed = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            backed.fill(background)
            backed.blit(surf, (0, 0))
            return backed
        return surf

    @functools.lru_cache(maxsize=256)
    def _written(self, text: str, color: tuple) -> pygame.Surface:
        """A line of text; kept, as most of them stay on the screen for a while."""
        surf = pygame.Surface(self.size(text), pygame.SRCALPHA)
        x = 0
        for ch in text:
            surf.blit(_glyph(ch, self.caps), (x, 0))
            x += self._advance(ch)
        for y in range(surf.get_height()):              # lit from above
            shade = 1 - (1 - SHADE) * min(1.0, y / self.caps) ** 2
            surf.fill((*(round(c * shade) for c in color), 255),
                      (0, y, surf.get_width(), 1), special_flags=pygame.BLEND_RGBA_MULT)
        return surf
