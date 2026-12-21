"""The prologue's painted frieze, in the manner of a black-figure vase.

Black glaze silhouettes stand on orange clay. As on the pots, inner lines are scratched
through the glaze down to the clay, women's skin is white, and cloth has touches of dark
red. Four pictures follow each other on one band, each as wide as the screen.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import pygame

import settings as s
from systems.sprites.palette import shape_mask, smooth
from systems.sprites.pixel_art import Color, cached, lerp, scale, seeded, stamp

CLAY = (201, 112, 64)
CLAY_LIGHT = (219, 138, 84)
CLAY_WORN = (184, 97, 57)
GLAZE = (32, 23, 24)
GLAZE_SHEEN = (54, 40, 40)
WHITE = (238, 224, 198)
RED = (132, 44, 42)

SCENE_WIDTH = math.ceil(s.SCREEN_WIDTH / s.SCALE)
PICTURE_HEIGHT = 86
BORDER = 11                         # height of the ornament above and below the pictures
HEIGHT = PICTURE_HEIGHT + 2 * BORDER
_GROUND = PICTURE_HEIGHT - 5        # the line the figures stand on

Points = Sequence[tuple[float, float]]


class _Brush:
    """Paints one picture; coordinates start at ``left`` of the band."""

    def __init__(self, band: pygame.Surface, left: int) -> None:
        self._band = band
        self._left = left
        self._top = BORDER

    def shape(self, points: Points, color: Color = GLAZE, rounded: bool = True) -> None:
        """A filled silhouette; its corners are rounded off unless told otherwise."""
        outline = smooth(points) if rounded else points
        x0, y0 = (math.floor(min(p[i] for p in outline)) - 1 for i in (0, 1))
        size = tuple(math.ceil(max(p[i] for p in outline)) + 2 - o for i, o in ((0, x0), (1, y0)))
        mask = shape_mask(size, [(x - x0, y - y0) for x, y in outline])
        self._band.blit(mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0)),
                        (self._left + x0, self._top + y0))

    def limb(self, points: Points, widths: Sequence[float], color: Color = GLAZE) -> None:
        """A tapering stroke through ``points``: an arm, a branch, a mast."""
        for (a, wa), (b, wb) in zip(zip(points, widths), zip(points[1:], widths[1:])):
            length = math.dist(a, b) or 1
            nx, ny = (b[1] - a[1]) / length / 2, (a[0] - b[0]) / length / 2
            self.shape([(a[0] + nx * wa, a[1] + ny * wa), (b[0] + nx * wb, b[1] + ny * wb),
                        (b[0] - nx * wb, b[1] - ny * wb), (a[0] - nx * wa, a[1] - ny * wa)],
                       color, rounded=False)
            if wb > 2:
                self.disc(b, wb / 2, color)

    def disc(self, center: tuple[float, float], radius: float, color: Color = GLAZE) -> None:
        self.shape([(center[0] + math.cos(a * math.tau / 12) * radius,
                     center[1] + math.sin(a * math.tau / 12) * radius) for a in range(12)], color)

    def line(self, points: Points, color: Color = CLAY_LIGHT) -> None:
        """A thin line, by default scratched through the glaze."""
        pygame.draw.lines(self._band, color, False,
                          [(round(x) + self._left, round(y) + self._top) for x, y in points])

    def dot(self, x: int, y: int, color: Color = CLAY_LIGHT) -> None:
        self._band.set_at((x + self._left, y + self._top), color)

    def stamp(self, rows: Sequence[str], palette: dict[str, Color], x: int, y: int) -> None:
        stamp(self._band, rows, palette, (x + self._left, y + self._top))


# ── Motifs ───────────────────────────────────────────────────────────────────

def _olive_branch(brush: _Brush, points: Points, width: float, leaves: int, seed: str,
                  size: float = 6) -> None:
    """A branch with pairs of pointed leaves along it, one at the tip, and a few olives."""
    brush.limb(points, [width * (1 - 0.6 * i / (len(points) - 1)) for i in range(len(points))])
    rng = seeded("frieze branch", seed)
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    for i in range(leaves):
        along = (0.25 + 0.75 * i / max(1, leaves - 1)) * sum(lengths)
        k = 0
        while k < len(lengths) - 1 and along > lengths[k]:
            along -= lengths[k]
            k += 1
        (ax, ay), (bx, by) = points[k], points[k + 1]
        t = along / lengths[k]
        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
        heading = math.atan2(by - ay, bx - ax)
        for side in (-1, 1) if i < leaves - 1 else (0,):
            _leaf(brush, x, y, heading + side * rng.uniform(0.6, 0.95), size)
        if i % 3 == 1:
            brush.disc((x + 1, y + 3), 1.4, RED)


def _leaf(brush: _Brush, x: float, y: float, angle: float, size: float) -> None:
    dx, dy = math.cos(angle) * size, math.sin(angle) * size
    brush.shape([(x, y), (x + dx * 0.4 - dy * 0.24, y + dy * 0.4 + dx * 0.24), (x + dx, y + dy),
                 (x + dx * 0.4 + dy * 0.24, y + dy * 0.4 - dx * 0.24)], rounded=False)


def _olive_crown(brush: _Brush, x: float, y: float, reach: tuple[float, float], boughs: int,
                 seed: str, size: float) -> None:
    """Boughs fanning out from (x, y) with side twigs, so the crown closes into a dome."""
    for i in range(boughs):
        angle = math.pi * (1.09 + 0.82 * i / (boughs - 1))
        tip = x + math.cos(angle) * reach[0], y + math.sin(angle) * reach[1]
        fork = x + (tip[0] - x) * 0.5, y + (tip[1] - y) * 0.62
        _olive_branch(brush, [(x, y), fork, tip], 3, 5, f"{seed}{i}", size)
        if 0 < i < boughs - 1:
            for side in (-1, 1):
                twig = (fork[0] + (tip[0] - x) * 0.18 + side * reach[0] * 0.17,
                        fork[1] + (tip[1] - y) * 0.2)
                _olive_branch(brush, [fork, twig], 1.8, 3, f"{seed}{i}{side}", size)


_OWL = [            # Athena's owl, wings spread, face to the viewer
    "bb..........bb..........bb",
    "bbbb.......bbbb.......bbbb",
    "bcbbbb....bccccb....bbbbcb",
    "bbcbbbbb.bcWbbWcb.bbbbbcbb",
    ".bbcbbbbbbcbbbbcbbbbbbcbb.",
    ".bcbcbbbbbbcWWcbbbbbbcbcb.",
    "..bbcbcbbbbbccbbbbbcbcbb..",
    "...bbbcbcbcbcbcbcbcbbbb...",
    ".....bbbbbbcbcbbbbbbb.....",
    "........bbcbcbcbb.........",
    ".........bbcbcbb..........",
    ".........bcbcbcb..........",
    "..........bcbcb...........",
    "..........bbbbb...........",
    ".........c.c.c.c..........",
]


def _owl(brush: _Brush, x: int, y: int) -> None:
    brush.stamp(_OWL, {"b": GLAZE, "c": CLAY_LIGHT, "W": WHITE}, x, y)


_LETTERS = {        # the uneven capitals painters wrote next to their figures
    "Α": ["..b..", ".b.b.", ".bbb.", "b...b", "b...b"], "Ι": ["b", "b", "b", "b", "b"],
    "Κ": ["b.b", "b.b", "bb.", "b.b", "b.b"], "Λ": ["..b..", ".b.b.", ".b.b.", "b...b", "b...b"],
    "Μ": ["b...b", "bb.bb", "b.b.b", "b...b", "b...b"], "Ν": ["b..b", "bb.b", "b.bb", "b..b", "b..b"],
    "Ο": [".b.", "b.b", "b.b", "b.b", ".b."], "Σ": ["bbbb", ".b..", "..b.", ".b..", "bbbb"],
    "Υ": ["b.b", "b.b", ".b.", ".b.", ".b."],
}


def _inscription(brush: _Brush, text: str, x: int, y: int, slope: float = 0.0) -> None:
    """A name beside a figure, letter by letter along a slightly rising or falling line."""
    for letter in text:
        rows = _LETTERS[letter]
        brush.stamp(rows, {"b": GLAZE}, x, round(y))
        x += len(rows[0]) + 2
        y += slope


def _dolphin(brush: _Brush, x: float, y: float, size: float, flip: bool = False) -> None:
    k = -size if flip else size
    brush.shape([(x + px * k, y + py * size) for px, py in (
        (-1.0, 0.25), (-0.8, 0.0), (-0.45, -0.3), (0.05, -0.42), (0.5, -0.28), (0.72, -0.05),
        (1.0, 0.08), (0.72, 0.14), (0.4, 0.12), (0.0, -0.02), (-0.45, 0.06), (-0.8, 0.22))])
    brush.shape([(x + px * k, y + py * size) for px, py in (
        (-0.15, -0.35), (-0.25, -0.68), (0.12, -0.38))], rounded=False)
    brush.shape([(x + px * k, y + py * size) for px, py in (
        (-0.85, 0.12), (-1.25, 0.0), (-1.05, 0.2), (-1.15, 0.52), (-0.82, 0.26))], rounded=False)
    brush.dot(round(x + 0.55 * k), round(y - 0.12 * size))


# ── The four pictures ────────────────────────────────────────────────────────

def _muse(brush: _Brush) -> None:
    """The Muse on her stool, playing the lyre."""
    x = 104
    _column(brush, 46)
    # Stool: a red cushion on turned legs
    for foot in (x - 14, x + 13):
        brush.limb([(foot, 59), (foot, 66), (foot, _GROUND)], [3.4, 2, 3.4])
        brush.disc((foot, 67), 2.2)
    brush.shape([(x - 17, 58), (x + 16, 58), (x + 16, 61), (x - 17, 61)], rounded=False)
    brush.shape([(x - 17, 54), (x, 53), (x + 15, 54), (x + 15, 58), (x - 17, 58)], RED)
    # Dress: a slender back, the lap, and folds falling from the knee to the feet
    brush.shape([(x - 5, 30), (x + 3, 29), (x + 7, 35), (x + 6, 43), (x + 10, 46), (x + 26, 45),
                 (x + 34, 48), (x + 36, 55), (x + 35, 64), (x + 40, 78), (x + 25, 79),
                 (x + 23, 60), (x + 6, 58), (x - 9, 57), (x - 13, 53), (x - 9, 46), (x - 8, 37)])
    for i in range(4):
        brush.line([(x + 25 + i * 3, 56 - i), (x + 25 + i * 3, 66), (x + 27 + i * 3.6, 77)])
    brush.line([(x + 25, 77), (x + 39, 76)], RED)
    brush.line([(x - 6, 44), (x + 6, 43)], RED)                        # belt
    for i in range(3):
        brush.line([(x - 4 + i * 3, 34), (x - 5 + i * 4, 42)])
        brush.line([(x - 6 + i * 4, 46), (x - 1 + i * 8, 54)])
    # Foot, neck and face in white, as women's skin is painted
    brush.shape([(x + 28, 78), (x + 37, 77), (x + 45, 79.5), (x + 44, 81), (x + 28, 81)], WHITE)
    brush.shape([(x - 2, 21), (x + 2.6, 21), (x + 4, 30), (x - 4, 31)], WHITE)
    brush.shape([(x - 5, 11), (x + 1, 7), (x + 5.6, 9), (x + 7, 13), (x + 9.4, 17), (x + 7, 18),
                 (x + 7.4, 20), (x + 5, 23), (x, 23), (x - 4, 19)], WHITE)
    brush.line([(x - 2, 28), (x + 3, 27)], RED)                        # necklace
    # Hair: waves held by a ribbon, a knot at the neck, a lock before the ear
    brush.shape([(x + 6.6, 11), (x + 5, 6), (x, 3.6), (x - 6, 5), (x - 10, 10), (x - 9, 17),
                 (x - 6, 21), (x - 2, 20), (x - 1.6, 14), (x + 2, 11)])
    brush.shape([(x - 8, 14), (x - 13, 14), (x - 16, 18), (x - 14, 23), (x - 9, 23), (x - 6, 19)])
    brush.line([(x + 5, 8), (x, 7), (x - 8, 12)], RED)
    brush.line([(x + 1, 5), (x - 6, 8)])
    brush.line([(x - 13, 17), (x - 11, 21)])
    brush.line([(x + 3, 13), (x + 6, 13)], GLAZE)
    brush.dot(x + 4, 15, GLAZE)
    brush.dot(x + 5, 15, GLAZE)
    brush.line([(x + 5, 20), (x + 6, 20)], RED)
    # Lyre: a tortoise shell, two horns, a crossbar and strings
    lx, ly = x + 34, 36
    brush.shape([(lx - 8, ly), (lx - 6, ly - 6), (lx, ly - 7), (lx + 6, ly - 6), (lx + 8, ly),
                 (lx + 5, ly + 7), (lx, ly + 9), (lx - 5, ly + 7)])
    for side in (-1, 1):
        brush.limb([(lx + 6 * side, ly - 4), (lx + 10 * side, ly - 13), (lx + 6 * side, ly - 25)],
                   [2.6, 2.2, 1.6])
    brush.limb([(lx - 11, ly - 21), (lx + 11, ly - 21)], [2, 2])
    for i in range(5):
        top, foot = lx - 4 + i * 2, lx - 3 + round(i * 1.5)
        brush.line([(top, ly - 20), (foot, ly + 3)], GLAZE)
        brush.line([(foot, ly - 5), (foot, ly + 3)])
    # Arms: one behind the strings, one with the plectrum; sleeves pinned along the top
    brush.limb([(x + 4, 33), (x + 15, 40), (x + 25, 34)], [4, 3.4, 2.2], WHITE)
    brush.limb([(x, 34), (x + 9, 45), (x + 26, 42)], [4.6, 3.8, 2.4], WHITE)
    brush.shape([(x - 6, 30), (x + 3, 29), (x + 8, 38), (x + 3, 42), (x - 4, 38)])
    brush.line([(x - 2, 31), (x + 5, 39)])
    _inscription(brush, "ΜΟΥΣΑ", 160, 34, -1.5)
    _laurel(brush, 218)


def _laurel(brush: _Brush, x: int) -> None:
    """A slender young laurel, as painters set beside the gods."""
    brush.limb([(x, _GROUND), (x - 2, 60), (x + 1, 40), (x, 24)], [3.4, 2.6, 2, 1.4])
    for i, (y, reach) in enumerate(((64, 15), (52, 18), (40, 17), (29, 12))):
        for side in (-1, 1):
            _olive_branch(brush, [(x, y), (x + side * reach * 0.6, y - 7),
                                  (x + side * reach, y - 15)], 1.8, 4, f"laurel{i}{side}", 7)
    _olive_branch(brush, [(x, 28), (x, 20), (x, 14)], 1.6, 3, "laurel top", 7)


def _column(brush: _Brush, x: int) -> None:
    brush.shape([(x - 9, 10), (x + 9, 10), (x + 9, 13), (x - 9, 13)], rounded=False)
    brush.shape([(x - 8, 13), (x + 8, 13), (x + 5, 17), (x - 5, 17)], rounded=False)
    brush.shape([(x - 5, 17), (x + 5, 17), (x + 6, 76), (x - 6, 76)], WHITE, rounded=False)
    for i in (-3, 0, 3):
        brush.line([(x + i, 18), (x + i * 1.2, 75)], CLAY)
    brush.shape([(x - 9, 76), (x + 9, 76), (x + 9, 81), (x - 9, 81)], rounded=False)


def _ship(brush: _Brush) -> None:
    """A galley under sail among dolphins."""
    x = 134
    hull = [(x - 62, 40), (x - 57, 50), (x - 48, 58), (x + 40, 58), (x + 58, 54), (x + 70, 58),
            (x + 57, 63), (x + 48, 69), (x - 40, 69), (x - 56, 62), (x - 65, 48)]
    brush.shape(hull)
    # Curled stern, boar-headed ram with an eye, and a rail
    brush.limb([(x - 63, 46), (x - 66, 34), (x - 58, 27), (x - 51, 32)], [5, 4, 3, 2.4])
    brush.limb([(x + 50, 56), (x + 53, 44), (x + 58, 38)], [4, 3, 2])
    brush.disc((x + 52, 60), 2.6, WHITE)
    brush.disc((x + 52, 60), 1.2)
    brush.line([(x - 52, 61), (x + 44, 61)])
    brush.line([(x - 46, 53), (x + 46, 53)], GLAZE)
    for i in range(12):
        brush.line([(x - 46 + i * 8, 53), (x - 46 + i * 8, 58)], GLAZE)
    # Mast, yard and a full sail with scratched seams
    brush.limb([(x, 58), (x, 4)], [3, 2])
    brush.limb([(x - 36, 10), (x + 36, 10)], [2.4, 2.4])
    brush.shape([(x - 34, 11), (x + 34, 11), (x + 37, 24), (x + 32, 40), (x + 14, 44), (x, 41),
                 (x - 14, 44), (x - 32, 40), (x - 37, 24)], WHITE)
    for i in range(-2, 3):
        brush.line([(x + i * 11, 12), (x + i * 12, 27), (x + i * 10.5, 42)], CLAY)
    brush.shape([(x - 35, 22), (x, 24), (x + 35, 22), (x + 35, 28), (x, 30), (x - 35, 28)], RED)
    for end in (-60, 52):
        brush.line([(x, 5), (x + end, 40 if end < 0 else 46)], GLAZE)
    # Rowers and oars
    for i in range(8):
        ox = x - 40 + i * 11
        brush.disc((ox, 49), 2.6)
        brush.shape([(ox - 3, 52), (ox + 3, 52), (ox + 4, 58), (ox - 4, 58)], rounded=False)
        brush.line([(ox + 2, 60), (ox - 7, 76)], GLAZE)
    # The wine-dark sea
    for row, (y, step) in enumerate(((73, 12), (78, 12))):
        for i in range(-1, SCENE_WIDTH // step + 2):
            wx = i * step + row * 6
            brush.shape([(wx - 6, y + 4), (wx - 3, y), (wx + 1, y - 2), (wx + 4, y), (wx + 2, y + 1),
                         (wx + 6, y + 4)], GLAZE if row else RED)
    _dolphin(brush, 36, 58, 17)
    _dolphin(brush, 236, 66, 15, flip=True)
    _dolphin(brush, 246, 26, 12)


def _village(brush: _Brush) -> None:
    """Kyrillos: the temple on its hill among olives, a goat, a house, a jar by the door."""
    brush.shape([(-6, 84), (10, 70), (60, 62), (90, 50), (176, 50), (206, 62), (256, 70),
                 (276, 84)])
    _temple(brush, 133, 50)
    for tx, ty, seed in ((42, 67, "left"), (224, 67, "right")):
        brush.limb([(tx, ty + 2), (tx - 3, ty - 9), (tx + 1, ty - 20)], [9, 5.5, 5])
        _olive_crown(brush, tx, ty - 18, (27, 26), 6, seed, 6)
    _goat(brush, 82, 50)
    for i in range(9):
        brush.line([(14 + i * 30, 76 - (i % 3)), (20 + i * 30, 74 - (i % 3))])


def _temple(brush: _Brush, x: int, base: int) -> None:
    for i in range(3):
        brush.shape([(x - 34 - i * 2, base - 6 + i * 2), (x + 34 + i * 2, base - 6 + i * 2),
                     (x + 34 + i * 2, base - 4 + i * 2), (x - 34 - i * 2, base - 4 + i * 2)],
                    WHITE if i % 2 else CLAY_LIGHT, rounded=False)
    brush.shape([(x - 30, base - 28), (x + 30, base - 28), (x + 30, base - 6), (x - 30, base - 6)],
                rounded=False)
    for i in range(6):
        cx = x - 29 + i * 11.6
        brush.shape([(cx - 2, base - 28), (cx + 2, base - 28), (cx + 2.5, base - 6),
                     (cx - 2.5, base - 6)], WHITE, rounded=False)
    brush.shape([(x - 34, base - 34), (x + 34, base - 34), (x + 34, base - 28), (x - 34, base - 28)],
                rounded=False)
    for i in range(12):
        brush.line([(x - 31 + i * 5.7, base - 33), (x - 31 + i * 5.7, base - 30)], WHITE)
    brush.shape([(x - 37, base - 34), (x, base - 47), (x + 37, base - 34)], rounded=False)
    brush.shape([(x - 25, base - 36), (x, base - 44), (x + 25, base - 36)], RED, rounded=False)
    brush.disc((x, base - 38.5), 2.2, WHITE)
    for px, py in ((x, base - 48), (x - 36, base - 36), (x + 36, base - 36)):
        brush.disc((px, py), 1.8)


def _goat(brush: _Brush, x: int, base: int) -> None:
    y = base + 4
    brush.shape([(x - 10, y - 14), (x - 2, y - 15), (x + 7, y - 16), (x + 10, y - 12),
                 (x + 7, y - 7), (x - 3, y - 7), (x - 10, y - 8)])
    for dx in (-9, -6, 5, 8):
        brush.limb([(x + dx, y - 9), (x + dx + (1 if dx < 0 else -1), y)], [2.4, 1.4])
    brush.limb([(x + 8, y - 14), (x + 12, y - 20)], [5, 4])
    brush.shape([(x + 9, y - 22), (x + 14, y - 23), (x + 19, y - 18), (x + 17, y - 16),
                 (x + 11, y - 18)])
    brush.limb([(x + 12, y - 22), (x + 8, y - 27), (x + 3, y - 26)], [2, 1.6, 1])
    brush.line([(x + 14, y - 16), (x + 13, y - 13)], GLAZE)
    brush.dot(x + 14, y - 20)


def _boy(brush: _Brush) -> None:
    """A boy with an olive branch raised like a sword, before the sacred tree."""
    x = 100
    # Legs in a wide step, bare feet
    brush.limb([(x - 2, 54), (x + 9, 65), (x + 13, 79)], [9, 6.4, 3.6])
    brush.shape([(x + 11, 77), (x + 16, 77), (x + 21, 80), (x + 20, 81), (x + 11, 81)])
    brush.limb([(x - 4, 54), (x - 9, 67), (x - 19, 78)], [9, 6, 3.4])
    brush.shape([(x - 21, 76), (x - 17, 77), (x - 11, 80), (x - 12, 81), (x - 22, 81)])
    # The arm behind him swings back
    brush.limb([(x - 4, 34), (x - 14, 43), (x - 24, 41)], [5, 4, 2.6])
    # Chest, and a short tunic pinned on one shoulder
    brush.shape([(x - 8, 30), (x + 2, 29), (x + 7, 33), (x + 6, 44), (x + 5, 50), (x - 8, 50),
                 (x - 9, 40)])
    brush.shape([(x - 8, 30), (x - 3, 29), (x + 6, 41), (x + 6, 47), (x + 12, 58), (x + 1, 61),
                 (x - 12, 59), (x - 9, 46), (x - 9, 36)], RED)
    brush.line([(x - 8, 46), (x + 6, 46)])
    for i in range(4):
        brush.line([(x - 7 + i * 4, 48), (x - 9 + i * 5.6, 58)])
    brush.line([(x - 3, 30), (x + 6, 42)])
    # Head in profile, curls, a white headband with loose ends
    brush.limb([(x - 1, 31), (x + 1, 24)], [6, 5.4])
    brush.shape([(x - 5, 12), (x + 2, 9), (x + 7, 12), (x + 8, 16), (x + 11, 20), (x + 8, 21.5),
                 (x + 9, 23.5), (x + 7, 26.5), (x + 1, 27), (x - 4, 23)])
    for cx, cy, r in ((x + 5, 10, 3), (x + 1, 7.5, 3.4), (x - 4, 8.5, 3.6), (x - 8, 12, 3.6),
                      (x - 8, 17, 3.4), (x - 6, 21, 3)):
        brush.disc((cx, cy), r)
    brush.line([(x + 8, 13), (x, 11), (x - 9, 15), (x - 15, 13)], WHITE)
    brush.line([(x - 9, 15), (x - 15, 18)], WHITE)
    brush.line([(x + 4, 17), (x + 7, 17)])
    brush.dot(x + 5, 18)
    brush.line([(x + 6, 24), (x + 8, 24)])
    # The other arm holds the branch up before him
    _olive_branch(brush, [(x + 20, 44), (x + 27, 28), (x + 28, 8)], 2.4, 6, "sword", 7)
    brush.limb([(x + 3, 34), (x + 12, 41), (x + 23, 34)], [5.4, 4.2, 3])
    brush.disc((x + 23.5, 34), 1.9)
    # Athena's tree, old and hollow, with her owl above
    tx = 200
    brush.shape([(tx - 17, 81), (tx - 9, 71), (tx - 9, 56), (tx - 17, 43), (tx - 10, 41),
                 (tx, 49), (tx + 10, 39), (tx + 16, 42), (tx + 9, 56), (tx + 10, 69), (tx + 19, 81)])
    brush.line([(tx - 5, 78), (tx - 4, 62), (tx - 7, 52)])
    brush.line([(tx + 6, 78), (tx + 4, 66), (tx + 7, 54), (tx + 10, 46)])
    brush.shape([(tx - 1, 60), (tx + 2, 62), (tx + 1, 70), (tx - 2, 68)], CLAY)
    _olive_crown(brush, tx, 47, (52, 40), 8, "athena", 8)
    _owl(brush, 38, 18)
    _inscription(brush, "ΚΑΛΛΙΝΟΣ", 34, 50, 0.6)


SCENES: tuple[Callable[[_Brush], None], ...] = (_muse, _ship, _village, _boy)


# ── The band ─────────────────────────────────────────────────────────────────

_KEY = [            # one turn of the Greek key
    "bbbbbbbb.",
    "b......b.",
    "b.bbbb.b.",
    "b.b..b.b.",
    "b.b.bb.b.",
    "b.b....b.",
    "b.bbbbbbb",
]


def _border(band: pygame.Surface, top: int) -> None:
    """A row of Greek keys between two lines."""
    for x in range(0, band.get_width(), len(_KEY[0])):
        stamp(band, _KEY, {"b": GLAZE}, (x, top + 2))
    for y in (top, top + BORDER - 1):
        pygame.draw.line(band, GLAZE, (0, y), (band.get_width(), y))


@cached
def frieze() -> pygame.Surface:
    """All pictures side by side, with ornament above and below, at screen scale."""
    width = SCENE_WIDTH * len(SCENES)
    band = pygame.Surface((width, HEIGHT), pygame.SRCALPHA)
    band.fill(CLAY)
    # Clay is never one flat color: long soft streaks from the wheel
    rng = seeded("frieze clay")
    for _ in range(width * 2):
        x, y, length = rng.randrange(width), rng.randrange(HEIGHT), rng.randint(4, 18)
        color = lerp(CLAY, rng.choice((CLAY_LIGHT, CLAY_WORN)), rng.uniform(0.12, 0.35))
        pygame.draw.line(band, color, (x, y), (x + length, y))
    for i, paint in enumerate(SCENES):
        ground = BORDER + _GROUND
        pygame.draw.line(band, GLAZE, (i * SCENE_WIDTH, ground + 1),
                         ((i + 1) * SCENE_WIDTH, ground + 1), 2)
        paint(_Brush(band, i * SCENE_WIDTH))
    pygame.draw.rect(band, CLAY, (0, 0, width, BORDER))
    pygame.draw.rect(band, CLAY, (0, HEIGHT - BORDER, width, BORDER))
    _border(band, 0)
    _border(band, HEIGHT - BORDER)
    return scale(band)
