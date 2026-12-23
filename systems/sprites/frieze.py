"""The prologue's painted frieze, in the manner of a black-figure vase.

Black glaze silhouettes stand on orange clay. As on the pots, inner lines are scratched
through the glaze down to the clay, women's skin and linen are white, and hair, cloth and
cushions have touches of dark red. Four pictures follow each other on one band, each as wide
as the screen.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

import pygame

import settings as s
from systems.sprites.looks import PLAYER_LOOK, Look
from systems.sprites.paint import Picture, noise, tones
from systems.sprites.palette import Ramp, smooth
from systems.sprites.pixel_art import Color, cached, from_grid
from systems.sprites.portrait_profiles import face_of

CLAY = (201, 112, 64)
CLAY_LIGHT = (222, 142, 88)
CLAY_TONES = Ramp((188, 101, 58), (195, 107, 61), CLAY, (206, 118, 68), (212, 126, 74))
GLAZE = (32, 23, 24)
WHITE = (238, 224, 198)
RED = (132, 44, 42)

UNIT = 3                            # px of one unit in the drawings' coordinates
SCENE_WIDTH = s.SCREEN_WIDTH
PICTURE_HEIGHT = 86 * UNIT
BORDER = 33                         # height of the ornament above and below the pictures
HEIGHT = PICTURE_HEIGHT + 2 * BORDER
_GROUND = 81                        # the line the figures stand on, in units
_HEAD = 1 / UNIT                    # the profiles of the portraits, in units
_FINE = 3                           # silhouettes are drawn so many times larger, then cut

Points = Sequence[tuple[float, ...]]


def _curve(points: Points, steps: int = 6) -> Points:
    """An open line through ``points`` without corners."""
    if len(points) < 3:
        return points
    closed = smooth([*points, points[-1], points[0]], steps)
    return [*closed[:(len(points) - 1) * steps], points[-1]]


def _turned(points: Points, x: float, y: float, size: float = 1.0, flip: bool = False) -> Points:
    """Points around (0, 0) moved to (x, y), grown and mirrored."""
    return [(x + px * (-size if flip else size), y + py * size) for px, py in points]


def _silhouette(size: tuple[int, int], points: Points) -> pygame.Mask:
    """The pixels at least half covered by a polygon: clean curves without soft edges."""
    big = pygame.Surface((size[0] * _FINE, size[1] * _FINE))
    pygame.draw.polygon(big, (255, 255, 255), [(x * _FINE, y * _FINE) for x, y in points])
    small = pygame.transform.smoothscale(big, size)
    return pygame.mask.from_threshold(small, (255, 255, 255), (128, 128, 128, 255))


class _Brush:
    """Paints one picture. Points are in units from its upper left corner, widths of scratched
    lines in px. Silhouettes are cut clean at the canvas' own pixels."""

    def __init__(self, picture: pygame.Surface) -> None:
        self._picture = picture

    def shape(self, points: Points, color: Color = GLAZE, rounded: bool = True) -> None:
        """A filled silhouette; its corners are rounded off unless told otherwise."""
        outline = [(x * UNIT, BORDER + y * UNIT) for x, y in
                   (smooth(points, 6) if rounded else points)]
        x0, y0 = (math.floor(min(p[i] for p in outline)) - 1 for i in (0, 1))
        size = tuple(math.ceil(max(p[i] for p in outline)) + 2 - o for i, o in ((0, x0), (1, y0)))
        mask = _silhouette(size, [(x - x0, y - y0) for x, y in outline])
        self._picture.blit(mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0)), (x0, y0))

    def limb(self, points: Points, color: Color = GLAZE) -> None:
        """A tapering stroke through (x, y, width) points: an arm, a branch, a mast."""
        path = _curve(points)
        sides: tuple[list, list] = [], []
        for i, (x, y, width) in enumerate(path):
            (ax, ay, _), (bx, by, _) = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
            length = math.dist((ax, ay), (bx, by)) or 1
            nx, ny = (by - ay) / length * width / 2, (ax - bx) / length * width / 2
            sides[0].append((x + nx, y + ny))
            sides[1].append((x - nx, y - ny))
        self.shape([*sides[0], *reversed(sides[1])], color, rounded=False)
        for x, y, width in (path[0], path[-1]):
            self.disc(x, y, width / 2, color)

    def disc(self, x: float, y: float, radius: float, color: Color = GLAZE) -> None:
        self.shape([(x + math.cos(a * math.tau / 12) * radius,
                     y + math.sin(a * math.tau / 12) * radius) for a in range(12)], color)

    def line(self, points: Points, color: Color = CLAY_LIGHT, width: int = 2) -> None:
        """A thin curve, by default scratched through the glaze."""
        pygame.draw.lines(self._picture, color, False,
                          [(x * UNIT, BORDER + y * UNIT) for x, y in _curve(points)], width)

    def lines(self, *curves: Points, color: Color = CLAY_LIGHT, width: int = 1) -> None:
        for points in curves:
            self.line(points, color, width)


# ── Motifs ───────────────────────────────────────────────────────────────────

def _olive_branch(brush: _Brush, points: Points, width: float, leaves: int, seed: str,
                  size: float = 6) -> None:
    """A branch with pairs of pointed leaves along it, one at the tip, and a few olives."""
    last = len(points) - 1
    brush.limb([(x, y, width * (1 - 0.6 * i / last)) for i, (x, y) in enumerate(points)])
    dice = random.Random(f"frieze branch|{seed}")
    path = _curve(points)
    lengths = [math.dist(a, b) for a, b in zip(path, path[1:])]
    for i in range(leaves):
        along = (0.25 + 0.75 * i / max(1, leaves - 1)) * sum(lengths)
        k = 0
        while k < len(lengths) - 1 and along > lengths[k]:
            along -= lengths[k]
            k += 1
        (ax, ay), (bx, by) = path[k], path[k + 1]
        t = along / lengths[k]
        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
        heading = math.atan2(by - ay, bx - ax)
        for side in (-1, 1) if i < leaves - 1 else (0,):
            _leaf(brush, x, y, heading + side * dice.uniform(0.6, 0.95), size)
        if i % 3 == 1:
            brush.disc(x + 1, y + 3, 1.2, RED)


def _leaf(brush: _Brush, x: float, y: float, angle: float, size: float) -> None:
    """A slim leaf with its rib scratched in."""
    c, d = math.cos(angle) * size, math.sin(angle) * size
    outline = ((0, 0), (0.22, 0.13), (0.5, 0.17), (0.78, 0.1), (1, 0),
               (0.78, -0.1), (0.5, -0.17), (0.22, -0.13))
    brush.shape([(x + a * c - b * d, y + a * d + b * c) for a, b in outline], rounded=False)
    brush.lines([(x + 0.25 * c, y + 0.25 * d), (x + 0.72 * c, y + 0.72 * d)], color=CLAY)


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


def _head(brush: _Brush, look: Look, x: float, y: float, skin: Color, ink: Color) -> None:
    """Face and neck in profile, the nape of the neck at (x, y): the portraits' own faces."""
    face = face_of(look)

    def at(points: Points) -> Points:
        return [(x + (px - 46) * _HEAD, y + (py - 66) * _HEAD) for px, py in points]

    contour = [*face.forehead, *face.nose, *face.upper_lip, *face.lower_lip[1:], *face.jaw[1:]]
    brush.shape(at([(45, 58), (57, 62), (55.4, 70), (59, 86), (40, 86), (46, 70)]), skin)
    brush.shape([*at(contour), *at([(43, 40), (48, 22)])], skin, rounded=False)
    left, top = face.eye
    lens = [(left, top + 3.4), (left + 3.5, top + 0.8), (left + 8, top + 0.4),
            (left + 12, top + 2.6), (left + 8, top + 4.8), (left + 3.5, top + 5)]
    if skin == GLAZE:                                   # scratched: almond and iris
        brush.lines(at([*lens, lens[0]]), at([(left + 7, top + 1), (left + 7, top + 4.4)]),
                    color=ink)
    else:
        brush.shape(at(lens), ink)
        brush.shape(at([(left + 1.8, top + 3.2), (left + 4.4, top + 1.9), (left + 5, top + 3.8)]),
                    skin, rounded=False)
    brush.lines(at(face.eyebrow), color=ink, width=2)
    brush.lines(at([(px + 0.6, py + 0.4) for px, py in (face.upper_lip[-1], *face.smile)]),
                at([(68.4, 46.4), (67.2, 48), (68.6, 49.4)]), color=ink)
    brush.lines(at([(px, py + 0.6) for px, py in face.jaw[4:]]), color=CLAY)


_WING = ((2, -1), (6, -5), (11, -8), (17, -9.4), (16.4, -5.6), (15.4, -3), (13.8, -0.4),
         (11.6, 1.6),
         (9, 3), (6, 4), (2.6, 4.4))


def _owl(brush: _Brush, x: float, y: float) -> None:
    """Athena's owl coming in with spread wings, her face to the viewer."""
    brush.shape(_turned(((-2.6, 7), (2.6, 7), (3.8, 14), (0, 15), (-3.8, 14)), x, y))
    brush.lines(*(_turned(((k * 0.7, 9), (k * 1.15, 14)), x, y) for k in (-2, -1, 0, 1, 2)))
    for flip in (False, True):
        brush.shape(_turned(_WING, x, y, flip=flip))
        brush.lines(_turned(((3.4, 1), (7, -2.6), (11.6, -5.2), (15.6, -6.4)), x, y, flip=flip))
        feathers = (((5, 0.2), (5.4, 3.4)), ((7.2, -1.8), (8.4, 2.6)), ((9.4, -3.4), (11, 1)),
                    ((11.6, -4.6), (13.2, -1.2)), ((13.6, -5.4), (15, -3.4)))
        brush.lines(*(_turned(feather, x, y, flip=flip) for feather in feathers))
        for px, py in ((5, -2.2), (8, -4.4), (11, -6.2), (14, -7.4)):
            brush.disc(*_turned(((px, py),), x, y, flip=flip)[0], 0.42, WHITE)
    brush.shape(_turned(((-4, -2), (4, -2), (4.8, 3), (3, 8.4), (0, 9.8), (-3, 8.4), (-4.8, 3)), x,
                        y))
    for row in range(4):
        for k in range(-row % 2 - 1, 3):
            brush.disc(x + (k - 0.5 * (row % 2) + 0.2) * 1.9, y + 2.2 + row * 1.7, 0.36, CLAY_LIGHT)
    brush.shape(_turned(((-4.4, -3.4), (-3.2, -7), (0, -7.6), (3.2, -7), (4.4, -3.4), (2.6, -0.4),
                         (0, 0.4), (-2.6, -0.4)), x, y))
    for side in (-1, 1):
        brush.disc(x + 1.9 * side, y - 3.8, 1.75, WHITE)
        brush.disc(x + 1.8 * side, y - 3.8, 0.85)
        brush.lines([(x + 1.2 * side, y + 9.4), (x + 1.4 * side, y + 11.6)], color=WHITE, width=2)
    brush.shape(_turned(((-0.7, -2.8), (0.7, -2.8), (0, -0.8)), x, y), WHITE, rounded=False)


_LETTERS: dict[str, tuple[float, tuple[Points, ...]]] = {   # width, strokes; 5 units tall
    "Α": (4, (((0, 5), (2, 0)), ((2, 0), (4, 5)), ((0.8, 3.3), (3.2, 3.1)))),
    "Ι": (0.4, (((0.2, 0), (0.2, 5)),)),
    "Κ": (3, (((0.2, 0), (0.2, 5)), ((3, 0.2), (0.4, 2.7)), ((0.4, 2.7), (3, 5)))),
    "Λ": (4, (((0, 5), (2, 0)), ((2, 0), (4, 5)))),
    "Μ": (4.4, (((0, 5), (0.6, 0)), ((0.6, 0), (2.2, 3.2)), ((2.2, 3.2), (3.8, 0)),
                ((3.8, 0), (4.4, 5)))),
    "Ν": (3.2, (((0, 5), (0.2, 0)), ((0.2, 0), (3, 5)), ((3, 5), (3.2, 0)))),
    "Ο": (3.8, (((1.9, 0.3), (3.6, 1.6), (3.4, 3.8), (1.9, 4.8), (0.3, 3.7), (0.3, 1.5),
                 (1.9, 0.3)),)),
    "Σ": (3, (((3, 0.2), (0.1, 0.8)), ((0.1, 0.8), (2.2, 2.4)), ((2.2, 2.4), (0.1, 4.2)),
              ((0.1, 4.2), (3, 5)))),
    "Υ": (3.6, (((0, 0), (1.8, 2.6)), ((3.6, 0), (1.8, 2.6)), ((1.8, 2.6), (1.8, 5)))),
}


def _inscription(brush: _Brush, text: str, x: float, y: float, slope: float = 0.0) -> None:
    """A name beside a figure, letter by letter along a slightly rising or falling line."""
    for letter in text:
        width, strokes = _LETTERS[letter]
        for stroke in strokes:
            brush.limb([(x + px, y + py, 0.85) for px, py in stroke])
        x += width + 2.4
        y += slope


def _dolphin(brush: _Brush, x: float, y: float, size: float, flip: bool = False) -> None:
    def at(points: Points) -> Points:
        return _turned(points, x, y, size, flip)

    brush.shape(at(((-1.0, 0.25), (-0.8, 0.0), (-0.45, -0.3), (0.05, -0.42), (0.5, -0.28),
                    (0.72, -0.05), (1.0, 0.08), (0.72, 0.14), (0.4, 0.12), (0.0, -0.02),
                    (-0.45, 0.06), (-0.8, 0.22))))
    brush.shape(at(((-0.15, -0.35), (-0.3, -0.7), (0.14, -0.38))), rounded=False)
    brush.shape(at(((0.2, -0.05), (0.02, 0.26), (0.36, 0.05))), rounded=False)
    brush.shape(at(((-0.85, 0.12), (-1.25, 0.0), (-1.05, 0.2), (-1.15, 0.52), (-0.82, 0.26))),
                rounded=False)
    brush.shape(at(((0.6, 0.06), (0.3, 0.02), (0, -0.1), (-0.4, 0.0), (-0.7, 0.14), (-0.4, 0.05),
                    (0, -0.03), (0.35, 0.1))), WHITE)
    brush.lines(at(((0.98, 0.09), (0.76, 0.05), (0.62, 0.02))),
                at(((0.44, -0.24), (0.38, -0.1), (0.42, 0.04))))
    brush.disc(*at(((0.57, -0.1),))[0], 0.62, WHITE)


# ── The four pictures ────────────────────────────────────────────────────────

def _muse(brush: _Brush) -> None:
    """The Muse on her stool, playing the lyre."""
    x = 128
    _column(brush, 58)
    # Stool: a red cushion on turned legs
    for foot in (x - 14, x + 13):
        brush.limb([(foot, 60, 3.8), (foot, 66, 2.2), (foot, 70, 2.4), (foot, 80, 3.8)])
        for y in (65, 68):
            brush.disc(foot, y, 2.3)
        brush.lines([(foot - 1.4, 62), (foot + 1.4, 62)], [(foot - 2, 66.6), (foot + 2, 66.6)],
                    [(foot - 1.6, 77), (foot + 1.6, 77)])
    brush.shape([(x - 17, 58), (x + 16, 58), (x + 16, 61), (x - 17, 61)], rounded=False)
    brush.lines([(x - 16, 59.6), (x + 15, 59.6)])
    brush.shape([(x - 18, 54), (x, 53), (x + 15, 54), (x + 15.6, 57.6), (x - 17, 58)], WHITE)
    brush.lines(*([(x - 15.4 + i * 2, 54), (x - 16 + i * 2, 57.6)] for i in range(4)), color=RED)
    # The fine dress: a slender back, and folds falling from the knee to the feet
    brush.shape([(x - 5, 32), (x + 3, 31), (x + 7, 36), (x + 6, 43), (x + 9, 47), (x - 8, 50),
                 (x - 8.6, 46), (x - 8, 38)])
    brush.shape([(x + 22, 52), (x + 35, 50), (x + 36, 62), (x + 39, 74), (x + 41, 78),
                 (x + 38, 77.4), (x + 36, 79), (x + 33, 77.8), (x + 30.5, 79.4), (x + 28, 78),
                 (x + 25, 79.4), (x + 23.6, 68)])
    brush.lines(*([(x + 25 + i * 2.6, 60), (x + 25.6 + i * 2.7, 68), (x + 26.6 + i * 3.4, 77)]
                  for i in range(5)))
    brush.lines(*([(x - 5 + i * 2.8, 36), (x - 5.6 + i * 3, 40), (x - 5 + i * 2.7, 43)]
                  for i in range(4)))
    # The heavy mantle, red, over her lap
    brush.shape([(x - 13, 53), (x - 9, 46), (x, 44.6), (x + 9, 46), (x + 26, 45), (x + 34, 48),
                 (x + 36, 55), (x + 35, 66), (x + 31, 68), (x + 27, 63), (x + 22.6, 60),
                 (x + 6, 58), (x - 9, 57)], RED)
    brush.lines([(x - 9, 49), (x + 2, 50), (x + 14, 55), (x + 21, 58.6)],
                [(x - 11, 53), (x - 1, 54), (x + 9, 57)],
                [(x, 46), (x + 12, 49), (x + 25, 55), (x + 29, 63)],
                [(x + 10, 47), (x + 24, 49), (x + 31, 56), (x + 32.4, 66)],
                [(x + 25, 46.4), (x + 32, 50), (x + 34, 57)])
    brush.lines([(x - 8.6, 47.4), (x, 46), (x + 8, 46.8)], width=2)
    # Foot, neck and face in white, as women's skin is painted
    brush.shape([(x + 28, 78.6), (x + 34, 77.6), (x + 39, 79), (x + 45, 79.8), (x + 45, 81),
                 (x + 28, 81)], WHITE)
    brush.lines([(x + 32, 79.6), (x + 43, 80.2)], color=RED)
    _head(brush, Look(RED, outfit="peplos"), x - 2, 28.2, WHITE, GLAZE)
    brush.lines([(x - 2.2, 28.8), (x - 0.4, 30), (x + 1.4, 29.8)], color=RED)
    # Hair: waves held by a ribbon, a knot at the neck, a lock before the ear
    brush.shape([(x + 4.4, 13.8), (x + 3.6, 9.6), (x - 1, 7), (x - 6.4, 7.6), (x - 10, 11.6),
                 (x - 10.4, 17), (x - 8, 21.6), (x - 4, 23.4), (x - 2.4, 21), (x - 2.6, 18),
                 (x - 0.8, 15.4), (x + 2, 14.6)])
    brush.shape([(x - 9, 15), (x - 14, 14.6), (x - 17, 18.4), (x - 15.6, 23), (x - 11, 24),
                 (x - 7.4, 20.6)])
    brush.limb([(x - 3, 20, 1.2), (x - 2.6, 23, 1), (x - 3.4, 26, 0.5)])
    for lift in (0, 1.5):
        brush.line([(x + 3.8, 11.6 - lift), (x - 1.6, 11 - lift), (x - 7, 13.6 - lift),
                    (x - 9.6, 17 - 0.6 * lift)], RED if lift else WHITE)
    brush.lines([(x + 2.4, 8.8), (x - 2, 8.2), (x - 6, 9.6)],
                [(x + 1, 13.4), (x - 3.4, 13.6), (x - 7, 16.6), (x - 8, 19.6)],
                [(x - 1.4, 14.8), (x - 4.6, 16.6), (x - 5.6, 20.6)],
                [(x - 11, 16.4), (x - 14, 17), (x - 15, 20), (x - 13, 22.4)],
                [(x - 10.6, 18.4), (x - 12.6, 19), (x - 12, 21)])
    brush.disc(x - 1.6, 23.6, 0.8, RED)
    _lyre(brush, x + 34, 36)
    # Arms: one behind the strings, one with the plectrum; sleeves pinned along the top
    brush.limb([(x + 4, 35, 4), (x + 14, 41, 3.6), (x + 22, 36.4, 2.4), (x + 25.4, 32, 2)], WHITE)
    for turn, long in ((-1.6, 5), (-1.25, 5.6), (-0.9, 5.4), (-0.5, 4.4)):          # fingers
        tip = x + 26 + math.cos(turn) * long, 31.4 + math.sin(turn) * long
        brush.limb([(x + 26, 31.4, 0.9), (*tip, 0.7)], WHITE)
    brush.limb([(x, 36, 4.6), (x + 9, 46, 4), (x + 21, 43.6, 2.6), (x + 26, 41.6, 2.4)], WHITE)
    brush.limb([(x + 26, 41.6, 2), (x + 29.6, 39.4, 1.2)], WHITE)
    brush.limb([(x + 27, 42.4, 1.2), (x + 30, 42, 0.9)], WHITE)
    brush.limb([(x + 28.6, 41, 1.1), (x + 32.6, 37, 0.8)], RED)
    brush.lines([(x + 18.6, 42.8), (x + 19, 45)], [(x + 19.6, 42.6), (x + 20, 44.8)], color=RED)
    brush.shape([(x - 6, 32), (x + 3, 31), (x + 9, 40), (x + 4.6, 44), (x - 4, 40)])
    brush.lines([(x - 2, 33), (x + 2, 36.6), (x + 6, 42)], [(x - 4, 35), (x, 39), (x + 3, 43)])
    for i in range(3):
        brush.disc(x + 3 + i * 1.9, 34 + i * 2.4, 0.5, WHITE)
    _inscription(brush, "ΜΟΥΣΑ", 182, 33, -1.2)
    _laurel(brush, 252)


def _lyre(brush: _Brush, x: float, y: float) -> None:
    """A tortoise shell, two horns, a crossbar and seven strings."""
    for side in (-1, 1):
        brush.limb([(x + 5.4 * side, y - 3, 2.6), (x + 9.6 * side, y - 10, 2.4),
                    (x + 9 * side, y - 17, 2), (x + 6 * side, y - 25, 1.4)])
        brush.lines([(x + 6.6 * side, y - 7), (x + 9.2 * side, y - 12), (x + 8.6 * side, y - 18)])
    brush.limb([(x - 11.4, y - 21.4, 1.8), (x + 11.4, y - 21.4, 1.8)])
    for side in (-1, 1):
        brush.disc(x + 11.6 * side, y - 21.4, 1.5)
    brush.shape([(x - 8, y), (x - 6.4, y - 6), (x, y - 7), (x + 6.4, y - 6), (x + 8, y),
                 (x + 5.4, y + 7), (x, y + 9), (x - 5.4, y + 7)])
    brush.lines([(x - 6.4, y - 1), (x - 5, y + 5), (x, y + 7.4), (x + 5, y + 5), (x + 6.4, y - 1)],
                [(x - 5.6, y + 2), (x - 2.4, y + 4)], [(x + 5.6, y + 2), (x + 2.4, y + 4)],
                [(x - 2.4, y + 4), (x + 2.4, y + 4)], [(x - 2.4, y + 4), (x - 2, y + 7)],
                [(x + 2.4, y + 4), (x + 2, y + 7)])
    for i in range(7):
        top, foot = x - 4.5 + i * 1.5, x - 3 + i
        brush.lines([(top, y - 21), (foot, y - 6)], color=GLAZE)
        brush.lines([(foot, y - 6), (foot, y + 1)])
    brush.line([(x - 3.6, y + 1.4), (x + 3.6, y + 1.4)], WHITE)


def _laurel(brush: _Brush, x: int) -> None:
    """A slender young laurel, as painters set beside the gods."""
    brush.limb([(x, _GROUND, 3.6), (x - 2, 60, 2.6), (x + 1, 40, 2), (x, 24, 1.4)])
    brush.lines([(x - 0.6, 79), (x - 2, 62), (x + 0.4, 46)])
    for i, (y, reach) in enumerate(((64, 15), (52, 18), (40, 17), (29, 12))):
        for side in (-1, 1):
            _olive_branch(brush, [(x, y), (x + side * reach * 0.6, y - 7),
                                  (x + side * reach, y - 15)], 1.8, 4, f"laurel{i}{side}", 7)
    _olive_branch(brush, [(x, 28), (x, 20), (x, 14)], 1.6, 3, "laurel top", 7)


def _column(brush: _Brush, x: int) -> None:
    """A white column of the sanctuary: we are among the gods here."""
    brush.shape([(x - 9, 10), (x + 9, 10), (x + 9, 13), (x - 9, 13)], rounded=False)
    brush.shape([(x - 8.4, 13), (x + 8.4, 13), (x + 7, 15.4), (x + 5, 17), (x - 5, 17),
                 (x - 7, 15.4)], rounded=False)
    brush.shape([(x - 5, 17), (x + 5, 17), (x + 6.2, 76), (x - 6.2, 76)], WHITE, rounded=False)
    for i in (-3.4, -1.7, 0, 1.7, 3.4):
        brush.lines([(x + i, 19), (x + i * 1.24, 75)], color=CLAY)
    brush.lines([(x - 5, 18.2), (x + 5, 18.2)], color=RED, width=2)
    brush.lines([(x - 8, 11.4), (x + 8, 11.4)], [(x - 6.4, 15), (x + 6.4, 15)],
                [(x - 8, 78.4), (x + 8, 78.4)])
    brush.shape([(x - 9, 76), (x + 9, 76), (x + 9, 81), (x - 9, 81)], rounded=False)


def _ship(brush: _Brush) -> None:
    """A galley under sail among dolphins."""
    x = 160
    _waves(brush, 73, RED)
    hull = [(x - 62, 40), (x - 57, 50), (x - 48, 58), (x + 40, 58), (x + 58, 54), (x + 71, 58.6),
            (x + 58, 63), (x + 48, 69), (x - 40, 69), (x - 56, 62), (x - 65, 48)]
    # Mast, yard and a full sail with scratched seams
    brush.limb([(x, 58, 3), (x, 4, 2)])
    brush.limb([(x - 37, 10, 1.6), (x, 9.4, 2.6), (x + 37, 10, 1.6)])
    brush.shape([(x - 34, 11), (x, 11.6), (x + 34, 11), (x + 37.6, 24), (x + 32, 40),
                 (x + 23, 43.4), (x + 13, 44), (x, 41), (x - 13, 44), (x - 23, 43.4), (x - 32, 40),
                 (x - 37.6, 24)], WHITE)
    brush.shape([*_curve([(x - 37.6, 21), (x, 23.4), (x + 37.6, 21)]),
                 *_curve([(x + 37, 27.4), (x, 30), (x - 37, 27.4)])], RED, rounded=False)
    for i in range(-3, 4):
        brush.lines([(x + i * 9.4, 12), (x + i * 10.4, 27), (x + i * 9, 41)], color=CLAY)
    brush.lines([(x - 35, 16), (x, 17.4), (x + 35, 16)], [(x - 35, 35), (x, 36.6), (x + 35, 35)],
                color=CLAY)
    for end, low in ((-65, 41), (54, 44)):
        brush.lines([(x, 5), (x + end, low)], color=GLAZE, width=2)
    for end in (-34, 34):
        brush.lines([(x + end, 10.4), (x + end * 0.7, 52)], color=GLAZE)
    # Rowers in a row, bent to the stroke, and the helmsman above them
    for i in range(8):
        _rower(brush, x - 40 + i * 11)
    _helmsman(brush, x - 55, 47)
    brush.shape(hull)
    # Curled stern, boar-headed ram with an eye, and a rail
    brush.limb([(x - 62, 48, 5), (x - 67, 37, 4), (x - 64, 28, 3.2), (x - 57, 27.4, 2.4),
                (x - 55, 32, 1.4)])
    brush.lines([(x - 62.6, 46), (x - 66.6, 37), (x - 63.4, 29.4), (x - 58, 28.4)])
    brush.limb([(x + 50, 57, 4), (x + 53, 46, 3), (x + 59, 38, 1.8)])
    brush.lines([(x + 51.4, 54), (x + 53.8, 46), (x + 57.6, 41)])
    brush.disc(x + 52, 60, 3, WHITE)
    brush.disc(x + 52.4, 60, 1.4)
    brush.lines([(x + 47, 56.4), (x + 52, 55.4), (x + 57, 57.4)],
                [(x + 69, 59), (x + 63, 60), (x + 59, 59.4)],
                [(x + 46, 57), (x + 44.6, 62), (x + 46, 68)])
    for y, width in ((61, 2), (63.4, 1), (66.4, 1)):
        brush.lines([(x - 54 + (y - 61), y), (x + 43, y)], width=width)
    for i in range(16):
        brush.disc(x - 46 + i * 5.6, 64.9, 0.46, WHITE)
    # The steering oar, the oars, and the wine-dark sea
    brush.limb([(x - 54, 50, 1.2), (x - 62, 66, 1.4), (x - 65, 73, 3), (x - 67, 77, 1.6)])
    for i in range(8):
        ox = x - 38 + i * 11
        brush.limb([(ox, 60, 0.9), (ox - 7, 72, 0.9), (ox - 9.4, 77, 1.9)])
    _waves(brush, 78, GLAZE)
    _dolphin(brush, 48, 57, 18)
    _dolphin(brush, 272, 66, 16, flip=True)
    _dolphin(brush, 270, 27, 13)


def _waves(brush: _Brush, y: float, color: Color) -> None:
    """A row of running waves, their crests curling over."""
    step = 12
    for i in range(-1, SCENE_WIDTH // UNIT // step + 2):
        x = i * step + (6 if color == GLAZE else 0)
        brush.shape([(x - 7, y + 5), (x - 3, y), (x + 1, y - 2.2), (x + 4.4, y - 0.2),
                     (x + 2, y + 0.8), (x + 3, y + 2.6), (x + 7, y + 5)], color)
        brush.lines([(x - 4, y + 2.6), (x - 0.6, y - 0.4), (x + 2, y - 0.8)])


def _rower(brush: _Brush, x: float) -> None:
    brush.shape([(x - 4.4, 59), (x - 3.4, 53), (x - 1, 50.6), (x + 1.8, 51.4), (x + 2.6, 55),
                 (x + 3, 59)])
    brush.limb([(x + 0.6, 53, 1.9), (x + 3.4, 55.6, 1.5), (x + 6.4, 55, 1.2)])
    brush.shape([(x - 1.4, 46), (x + 1, 44.8), (x + 3, 46), (x + 4, 48), (x + 3, 48.6),
                 (x + 2.4, 50.4), (x, 51), (x - 1.6, 49)])
    brush.shape([(x + 3, 48.6), (x + 3.8, 51.4), (x + 0.6, 50.4), (x + 0.6, 48.4)], RED)
    brush.lines([(x - 1.2, 46.8), (x + 2.8, 46.6)], color=WHITE)
    brush.lines([(x - 2.4, 53), (x - 2.8, 57)], [(x + 0.4, 54.4), (x + 2.6, 56.6)])


def _helmsman(brush: _Brush, x: float, y: float) -> None:
    """He sits on the high stern, his hand on the steering oar."""
    brush.shape([(x - 4, y + 5), (x - 3.4, y - 3), (x - 0.6, y - 5.6), (x + 2, y - 4.6), (x + 3, y),
                 (x + 7, y + 1.4), (x + 7, y + 8), (x + 4, y + 8), (x + 2, y + 4)], RED)
    brush.lines([(x - 2, y - 3), (x - 2.4, y + 1), (x - 1, y + 4)],
                [(x + 0.4, y - 3), (x + 1, y + 1), (x + 5, y + 3), (x + 5.4, y + 7)])
    brush.shape([(x - 2, y - 10), (x + 0.8, y - 11.4), (x + 3, y - 10), (x + 4.2, y - 7.8),
                 (x + 3, y - 7.2), (x + 3.4, y - 3.6), (x + 0.4, y - 5), (x - 1.8, y - 6.4)])
    brush.lines([(x - 1.8, y - 9), (x + 3, y - 9.4)], color=WHITE)
    brush.limb([(x + 0.6, y - 2, 1.8), (x + 3, y + 1, 1.5), (x + 2, y + 4, 1.2)])


def _village(brush: _Brush) -> None:
    """Kyrillos: the temple on its hill among olives, goats, a house, a jar by the door."""
    brush.shape([(-8, 86), (6, 75), (40, 70), (74, 64), (104, 54.6), (124, 53), (190, 53),
                 (208, 54.6), (234, 64), (270, 70), (312, 75), (330, 86)])
    # The way up to the temple, and grass
    brush.lines([(204, 84), (214, 78), (208, 73), (186, 69), (170, 64), (163, 59), (161, 54)],
                [(213, 84), (222, 78), (214, 71.6), (194, 67), (178, 62.4), (171, 58), (168, 54)],
                width=2)
    dice = random.Random("frieze grass")
    for i in range(26):
        gx = 14 + i * 11.6 + dice.uniform(-3, 3)
        gy = 78 + dice.uniform(-3, 2) - 9 * math.exp(-((gx - 150) / 60) ** 2)
        if not 180 < gx < 226:
            brush.lines(*([(gx + k, gy + 2), (gx + 1.4 * k, gy - 1.6)] for k in (-0.9, 0, 0.9)))
    _temple(brush, 157, 53)
    for tx, ty, seed in ((56, 68, "left"), (284, 72, "right")):
        brush.limb([(tx, ty + 3, 9), (tx - 3, ty - 9, 5.4), (tx + 1, ty - 20, 5)])
        brush.lines([(tx - 1.6, ty + 1), (tx - 4, ty - 8), (tx - 0.8, ty - 17)],
                    [(tx + 1.6, ty + 1), (tx - 1.6, ty - 9), (tx + 1.6, ty - 17)])
        _olive_crown(brush, tx, ty - 18, (27, 26), 6, seed, 6)
    _goat(brush, 100, 55)
    _goat(brush, 26, 72.4, flip=True, size=0.8)
    _house(brush, 236, 67)


def _temple(brush: _Brush, x: int, base: int) -> None:
    for i in range(3):
        brush.shape([(x - 34 - i * 2, base - 6 + i * 2), (x + 34 + i * 2, base - 6 + i * 2),
                     (x + 34 + i * 2, base - 4 + i * 2), (x - 34 - i * 2, base - 4 + i * 2)],
                    WHITE if i % 2 else CLAY_LIGHT, rounded=False)
    brush.shape([(x - 30, base - 28), (x + 30, base - 28), (x + 30, base - 6), (x - 30, base - 6)],
                rounded=False)
    brush.shape([(x - 3.6, base - 22), (x + 3.6, base - 22), (x + 4, base - 6), (x - 4, base - 6)],
                CLAY, rounded=False)                                    # a light burns within
    for i in range(6):
        cx = x - 29 + i * 11.6
        brush.shape([(cx - 2, base - 27), (cx + 2, base - 27), (cx + 2.5, base - 6),
                     (cx - 2.5, base - 6)], WHITE, rounded=False)
        brush.shape([(cx - 3.2, base - 28.4), (cx + 3.2, base - 28.4), (cx + 2, base - 26),
                     (cx - 2, base - 26)], WHITE, rounded=False)
        brush.lines(*([(cx + k, base - 25.6), (cx + 1.25 * k, base - 6.6)] for k in (-0.9, 0.3)),
                    color=CLAY)
    brush.shape([(x - 34, base - 34), (x + 34, base - 34), (x + 34, base - 28.6),
                 (x - 34, base - 28.6)], rounded=False)
    for i in range(13):                                 # the frieze: three bars each
        bar = x - 32 + i * 5.33
        brush.lines([(bar - 0.7, base - 33), (bar - 0.7, base - 30)],
                    [(bar, base - 33), (bar, base - 30)],
                    [(bar + 0.7, base - 33), (bar + 0.7, base - 30)], color=WHITE)
    brush.lines([(x - 34, base - 29.4), (x + 34, base - 29.4)], color=RED)
    brush.shape([(x - 37, base - 34), (x, base - 47), (x + 37, base - 34)], rounded=False)
    brush.shape([(x - 27, base - 35.4), (x, base - 44.8), (x + 27, base - 35.4)], RED,
                rounded=False)
    brush.lines([(x - 34, base - 34.8), (x, base - 46.2)],
                [(x, base - 46.2), (x + 34, base - 34.8)], color=WHITE)
    brush.shape([(x - 2.4, base - 43), (x, base - 42.4), (x + 2.4, base - 43), (x + 2.8, base - 40),
                 (x + 2.6, base - 37), (x + 1, base - 35.2), (x - 1, base - 35.2),
                 (x - 2.6, base - 37), (x - 2.8, base - 40)], CLAY_LIGHT)
    for side in (-1, 1):
        brush.disc(x + 1.15 * side, base - 40.7, 0.95, WHITE)
        brush.disc(x + 1.1 * side, base - 40.7, 0.5)
        brush.lines([(x + 1.9 * side, base - 38.6), (x + 1.7 * side, base - 36)], color=GLAZE)
    brush.lines([(x, base - 40), (x, base - 39)], color=GLAZE)
    for side in (-1, 1):
        brush.shape([(x + 5 * side, base - 36), (x + 12 * side, base - 38.6),
                     (x + 19 * side, base - 36)], WHITE)
    for px, py, r in ((x, base - 49, 2.6), (x - 36, base - 36, 2), (x + 36, base - 36, 2)):
        brush.shape([(px - r * 0.4, py + r), (px - r, py - 0.4 * r), (px, py - 1.4 * r),
                     (px + r, py - 0.4 * r), (px + r * 0.4, py + r)])
        brush.lines([(px, py + 0.6 * r), (px, py - r)])


def _goat(brush: _Brush, x: float, base: float, flip: bool = False, size: float = 1.0) -> None:
    def at(*points: tuple[float, float]) -> Points:
        return _turned(points, x, base + 1, size, flip)

    def leg(*points: tuple[float, float, float]) -> None:
        brush.limb([(*at((px, py))[0], width * size) for px, py, width in points])

    for px, py, bend in ((-8.6, -9, -1.2), (-5.6, -8, -1), (5, -9, 0.6), (8, -9, 0.9)):
        leg((px, py, 3), (px + bend, -4.6, 1.5), (px + 0.2, -0.4, 1.3))
    brush.shape(at((-10.6, -13), (-8, -15.4), (-2, -14.8), (6, -16), (10, -13), (8.6, -8),
                   (3, -6.6), (-4, -7), (-9.6, -7.6)))
    leg((-10, -14, 1.8), (-12.6, -15.4, 1.4), (-12.4, -17.6, 0.6))                      # tail
    leg((7.6, -13, 5.6), (11, -18, 4.2), (13, -21, 3.6))                                 # neck
    brush.shape(at((10.4, -21), (13, -23.6), (16, -22), (19.6, -18.4), (19, -16.8), (16.6, -16.8),
                   (12.6, -18.4)))
    leg((13, -23, 1.8), (10.4, -27.6, 1.5), (5.6, -28.4, 1.1), (2.6, -25.6, 0.5))         # horns
    leg((11.6, -21.6, 1.6), (9, -20.4, 0.8))
    leg((16.6, -17, 1.2), (16, -13.4, 0.5))                                              # beard
    brush.lines(at((-8, -12), (-6.4, -9.4), (-6.6, -7.4)), at((7, -14.6), (5.6, -11), (6.4, -8)),
                at((-3, -8.6), (2, -8.4), (4.4, -9)),
                *(at((8 + k, -16.4 - k), (9.6 + k, -14.6 - k)) for k in (0, 1.6, 3.2)),
                at((12, -24), (10, -26.4), (6, -27.4)))
    brush.disc(*at((14.6, -20.6))[0], 0.6 * size, WHITE)


def _house(brush: _Brush, x: float, base: float) -> None:
    """A farmhouse with its door open and a tall jar beside it."""
    brush.shape([(x - 15, base - 17), (x + 15, base - 17), (x + 15, base + 4), (x - 15, base + 3)],
                rounded=False)
    brush.shape([(x - 19, base - 16), (x - 13, base - 25), (x + 13, base - 25),
                 (x + 19, base - 16)], RED, rounded=False)
    for i in range(9):
        brush.lines([(x - 12 + i * 3, base - 24.4), (x - 16.4 + i * 4.1, base - 16.6)])
    brush.lines([(x - 13, base - 24.8), (x + 13, base - 24.8)],
                [(x - 18, base - 16.2), (x + 18, base - 16.2)], width=2)
    brush.shape([(x - 7, base - 12), (x - 0.6, base - 12), (x - 0.4, base + 3),
                 (x - 7.2, base + 3)], CLAY, rounded=False)
    brush.shape([(x + 6, base - 12), (x + 10, base - 12), (x + 10, base - 8), (x + 6, base - 8)],
                CLAY, rounded=False)
    brush.lines([(x + 8, base - 12), (x + 8, base - 8)], color=GLAZE, width=2)
    brush.lines([(x - 14, base - 4), (x - 8, base - 4)], [(x + 1, base - 5), (x + 14, base - 5)],
                [(x + 1, base), (x + 14, base)], [(x + 5, base - 5), (x + 5, base)],
                [(x + 10, base), (x + 10, base + 3.4)], color=CLAY)
    jar = x + 21
    brush.shape([(jar - 1.4, base - 9), (jar + 1.4, base - 9), (jar + 1, base - 6.4),
                 (jar + 3.6, base - 3), (jar + 2.8, base + 1.6), (jar + 1, base + 4.6),
                 (jar - 1, base + 4.6), (jar - 2.8, base + 1.6), (jar - 3.6, base - 3),
                 (jar - 1, base - 6.4)])
    for side in (-1, 1):
        brush.lines([(jar + 1.2 * side, base - 8), (jar + 3.6 * side, base - 7),
                     (jar + 3 * side, base - 4)], color=GLAZE, width=2)
    brush.lines([(jar - 3.2, base - 2), (jar + 3.2, base - 2)], [(jar - 3, base), (jar + 3, base)])


def _boy(brush: _Brush) -> None:
    """A boy with an olive branch raised like a sword, before the sacred tree."""
    x = 116
    # The arm behind him swings back
    brush.limb([(x - 6, 37, 5), (x - 15, 44.6, 4), (x - 24, 41.4, 2.6)])
    brush.shape([(x - 23, 40), (x - 26.6, 38.6), (x - 29, 40), (x - 28.6, 42.6), (x - 25, 43.4)])
    brush.lines([(x - 28.6, 40.8), (x - 25.6, 41)], [(x - 11, 40.4), (x - 14, 43)])
    # Legs in a wide step on bare feet, muscles scratched in
    brush.shape([(x + 3, 58), (x - 3, 69), (x - 9, 73.4), (x - 14.6, 77.4), (x - 11.6, 79.6),
                 (x - 12, 81), (x - 17, 81), (x - 22, 77), (x - 20.6, 74.6), (x - 16.6, 69.6),
                 (x - 11.6, 66), (x - 9, 56)])
    brush.shape([(x + 9, 57), (x + 14, 62), (x + 17, 66), (x + 16, 69), (x + 16.4, 74),
                 (x + 16.2, 77.4), (x + 20, 79), (x + 23, 79.8), (x + 23, 81), (x + 12, 81),
                 (x + 11.4, 78), (x + 10, 72.6), (x + 10, 68.6), (x + 6, 65), (x - 2, 58)])
    brush.lines([(x + 13, 64), (x + 15.6, 66.4), (x + 14, 68.6)],
                [(x + 12, 70), (x + 12, 73), (x + 13.6, 76)], [(x + 13, 78.6), (x + 14.4, 77.6)],
                [(x - 6, 67.4), (x - 7, 69.6), (x - 9.6, 69.4)],
                [(x - 13.6, 70.4), (x - 14, 73), (x - 17, 75.4)], [(x + 6, 62), (x + 11, 64.6)])
    # Chest, and a short white tunic pinned on one shoulder
    brush.shape([(x - 8.6, 34), (x - 2, 32.4), (x + 5, 33.4), (x + 8, 36.6), (x + 6.6, 44),
                 (x + 5, 50), (x - 7, 50), (x - 9, 42)])
    brush.shape([(x - 8, 34), (x - 3, 32), (x + 1, 37), (x + 7, 43.4), (x + 6, 49.6), (x + 9, 55),
                 (x + 12.6, 60), (x + 9, 60.4), (x + 6.6, 62), (x + 3, 61), (x, 62.6),
                 (x - 3.6, 61.4), (x - 7, 62.4), (x - 10, 60.6), (x - 15, 61), (x - 11, 55),
                 (x - 7.6, 49.6), (x - 9, 42)], WHITE)
    brush.lines([(x - 5, 34.6), (x - 1, 39.4), (x + 5.6, 44.6)],
                [(x - 6.6, 36), (x - 4.6, 42), (x + 1, 47)],
                [(x - 7.6, 41), (x - 6, 45), (x - 5.6, 48.6)],
                *([(x - 5.4 + i * 2.7, 51), (x - 7.6 + i * 3.7, 55), (x - 9.4 + i * 4.7, 60)]
                  for i in range(5)), color=CLAY)
    brush.lines([(x - 7.6, 49.8), (x - 1, 50.6), (x + 6, 49.8)], color=RED, width=3)
    brush.lines([(x - 12.6, 58.6), (x - 6, 60), (x + 1, 60), (x + 10.4, 58.2)], color=RED)
    brush.disc(x - 5.6, 34.4, 1.1, RED)
    brush.lines([(x + 1.4, 35), (x + 4, 35.4), (x + 6.6, 37.6)])
    # Head in profile, tousled hair, a red headband with loose ends
    _head(brush, PLAYER_LOOK, x - 1, 29.4, GLAZE, CLAY_LIGHT)
    for ends in (((x - 9, 19.4, 1.3), (x - 14, 20.4, 1.5), (x - 19, 18.4, 1)),
                 ((x - 9, 20.4, 1.3), (x - 13.6, 23.4, 1.5), (x - 18.6, 23.8, 1))):
        brush.limb(ends, RED)
    brush.shape([(x + 3.8, 14.6), (x + 5.8, 11.6), (x + 4.8, 8.6), (x + 1.8, 8), (x - 0.4, 5.8),
                 (x - 3.4, 7), (x - 7, 6.6), (x - 8, 9.2), (x - 11.4, 10.6), (x - 10.8, 13.4),
                 (x - 13.4, 15.4), (x - 11.4, 17.6), (x - 13.2, 20.6), (x - 10.4, 21.8),
                 (x - 11, 25.2), (x - 7.8, 25.4), (x - 7.4, 28.6), (x - 4.4, 29), (x - 1.6, 27),
                 (x - 0.8, 22), (x - 0.2, 17)])
    brush.lines([(x + 3.6, 14.8), (x + 0.8, 15.4), (x - 0.8, 18), (x - 1.4, 22), (x - 2, 26)],
                [(x + 4.4, 9.8), (x + 1.4, 10.2), (x - 1, 12)],
                [(x + 0.6, 7.6), (x - 2.2, 9.2), (x - 3.6, 12)],
                [(x - 3.6, 8), (x - 5.4, 10.2), (x - 6, 13.2)],
                [(x - 7, 8.2), (x - 7.8, 11), (x - 7.4, 14)],
                [(x - 10, 11.4), (x - 9.2, 13.6), (x - 7.8, 15.4)],
                [(x - 12, 15.6), (x - 9.6, 16.6)],
                [(x - 11.8, 19.8), (x - 8.6, 19.6), (x - 5.8, 21)],
                [(x - 9.6, 24), (x - 7, 22.4), (x - 4.6, 23)],
                [(x - 6.4, 27.4), (x - 5, 25), (x - 3.4, 24.8)])
    brush.limb([(x + 4.6, 12.6, 1.4), (x, 13.4, 1.4), (x - 5.4, 16, 1.4), (x - 10, 19.6, 1.4)], RED)
    # The other arm holds the branch up before him
    _olive_branch(brush, [(x + 21, 49), (x + 27, 30), (x + 27, 7)], 2.4, 7, "sword", 7)
    brush.limb([(x + 5.4, 37, 5.4), (x + 14, 43.4, 4.2), (x + 24, 36.4, 2.8)])
    brush.shape([(x + 22.6, 37), (x + 23.6, 33.8), (x + 27.4, 33), (x + 28.8, 35.4), (x + 27, 38),
                 (x + 24.6, 38.6)])
    brush.lines([(x + 25, 34.8), (x + 28, 34.4)], [(x + 25.2, 36), (x + 28.2, 35.8)],
                [(x + 25.4, 37.2), (x + 27.4, 37)],
                [(x + 6.6, 34.8), (x + 8.6, 37.4), (x + 7.4, 40)],
                [(x + 12.6, 40.8), (x + 15, 41.4)])
    # Athena's tree, old and hollow, with her owl above
    tx = 232
    brush.shape([(tx - 18, 81), (tx - 10, 72), (tx - 9, 56), (tx - 17, 43), (tx - 10, 41), (tx, 49),
                 (tx + 10, 39), (tx + 16, 42), (tx + 9, 56), (tx + 10, 69), (tx + 20, 81),
                 (tx + 8, 79), (tx, 81), (tx - 8, 79)])
    brush.lines([(tx - 12, 79), (tx - 6, 70), (tx - 5.4, 60), (tx - 9, 49)],
                [(tx - 4.6, 78), (tx - 3.4, 68), (tx - 4, 57), (tx - 6.6, 50)],
                [(tx + 4, 78.6), (tx + 4.4, 68), (tx + 4, 58), (tx + 8.4, 48)],
                [(tx + 12, 78.6), (tx + 7, 70), (tx + 6.4, 58), (tx + 11.6, 46)])
    brush.shape([(tx - 0.6, 59), (tx + 2, 61.6), (tx + 1.8, 69), (tx + 0.4, 74), (tx - 1.8, 68)],
                CLAY)
    _olive_crown(brush, tx, 47, (52, 40), 8, "athena", 8)
    _owl(brush, 58, 22)
    _inscription(brush, "ΚΑΛΛΙΝΟΣ", 38, 52, 0.7)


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


@cached
def frieze() -> pygame.Surface:
    """All pictures side by side, with ornament above and below."""
    clay = _clay(SCENE_WIDTH * len(SCENES))
    band = clay.copy()
    for i, paint in enumerate(SCENES):
        picture = band.subsurface((i * SCENE_WIDTH, 0, SCENE_WIDTH, HEIGHT))
        picture.fill(GLAZE, (0, BORDER + _GROUND * UNIT, SCENE_WIDTH, UNIT))
        paint(_Brush(picture))
        _frame(picture)
    for top in (0, HEIGHT - BORDER):
        band.blit(clay, (0, top), (0, top, band.get_width(), BORDER))
        _border(band, top)
    return band


def _clay(width: int) -> pygame.Surface:
    """Bare clay is never one flat color: long soft streaks from the wheel, a little wear."""
    pic = Picture(width, HEIGHT)
    streaks = 0.6 * noise(pic.shape, (3, 60), "wheel") + 0.4 * noise(pic.shape, (16, 240), "fire")
    pic.color[:] = tones(streaks, CLAY_TONES, steps=9)
    pic.alpha[:] = 1
    return pic.surface()


def _frame(picture: pygame.Surface) -> None:
    """The dotted bands that close a picture on both sides."""
    height = picture.get_height()
    for x in (0, SCENE_WIDTH - 15):
        picture.fill(CLAY, (x, 0, 15, height))
        for edge in (x, x + 13):
            picture.fill(GLAZE, (edge, 0, 2, height))
        for i, y in enumerate(range(BORDER + 4, height - BORDER, 7)):
            pygame.draw.circle(picture, GLAZE, (x + 5 + 4 * (i % 2), y), 2)


def _border(band: pygame.Surface, top: int) -> None:
    """A row of Greek keys between two lines."""
    key = pygame.transform.scale_by(from_grid(_KEY, {"b": GLAZE}), UNIT)
    for x in range(0, band.get_width(), key.get_width()):
        band.blit(key, (x, top + 6))
    for y in (top, top + BORDER - 2):
        band.fill(GLAZE, (0, y, band.get_width(), 2))
