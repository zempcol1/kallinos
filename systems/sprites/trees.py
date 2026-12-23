"""Trees on the single pixel grid: oriental plane, olive, cypress, Aleppo pine, fig.

A tree is one sprite, trunk and crown together, depth-sorted with the characters so the
player can walk behind it. Every generator takes ``(w, h, variant)``: the size in tiles,
which the design is stretched to, and a variant that changes the shape. Crowns are built
from separate sprays of leaves (see :mod:`~systems.sprites.foliage`), back to front with
the limbs in between, so the wood shows through the gaps.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import NamedTuple

import numpy as np
import pygame

import settings as s
from systems.sprites.foliage import Leaves
from systems.sprites.paint import (
    Array, Picture, Shape, blur, distance, dome, fractal, grid, light, limbs, noise, picture_of,
    rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached, from_grid

T = s.TILE
ROOTS = 64                          # px above the foot where the roots of a big tree begin
Rect = tuple[int, int, int, int]
Tier = tuple[float, float, float, float]        # (x, y, rx, ry) of a pad of leaves
Path = Sequence[tuple[float, float, float]]     # (x, y, radius) along a limb

# ── Palette ──────────────────────────────────────────────────────────────────
PLANE_LEAF = Ramp((32, 38, 46), (52, 68, 50), (84, 104, 58), (126, 140, 76), (176, 180, 108))
PLANE_SUN = Ramp((38, 40, 42), (68, 72, 46), (110, 114, 58), (158, 152, 80), (204, 192, 122))
CYPRESS_LEAF = Ramp((26, 34, 42), (40, 54, 48), (60, 76, 54), (92, 104, 66), (134, 138, 88))
CYPRESS_SUN = Ramp((32, 36, 42), (52, 58, 48), (78, 84, 56), (114, 116, 70), (156, 150, 96))
CYPRESS_BARK = Ramp((48, 36, 42), (80, 62, 58), (116, 94, 80), (152, 130, 106), (186, 166, 136))
OLIVE_LEAF = Ramp((38, 42, 46), (62, 70, 56), (94, 104, 70), (132, 138, 94), (176, 178, 130))
OLIVE_SILVER = Ramp((50, 54, 58), (86, 94, 78), (124, 132, 104), (162, 168, 134), (200, 202, 168))
OLIVE_BARK = Ramp((46, 36, 44), (80, 66, 62), (122, 104, 88), (164, 144, 118), (204, 186, 154))
PINE_LEAF = Ramp((34, 42, 46), (54, 72, 52), (84, 104, 58), (126, 142, 76), (174, 180, 112))
PINE_SUN = Ramp((40, 44, 42), (68, 78, 48), (106, 116, 58), (154, 156, 80), (202, 194, 120))
PINE_BARK = Ramp((58, 40, 46), (96, 66, 58), (142, 100, 76), (182, 138, 104), (216, 178, 138))
FIG_LEAF = Ramp((32, 42, 46), (50, 70, 50), (78, 104, 56), (120, 142, 76), (168, 178, 110))
FIG_SUN = Ramp((38, 44, 42), (66, 78, 46), (104, 118, 58), (150, 156, 80), (198, 194, 122))
FIG_BARK = Ramp((58, 50, 58), (96, 86, 86), (136, 126, 116), (172, 162, 146), (204, 194, 174))
PLANE_BARK = Ramp((48, 40, 48), (80, 68, 64), (122, 106, 88), (160, 144, 114), (196, 182, 146))
PLANE_CREAM = Ramp((78, 66, 68), (122, 108, 94), (170, 156, 126), (206, 194, 158), (234, 224, 190))
PLANE_OLIVE = Ramp((48, 46, 48), (78, 76, 60), (114, 112, 78), (150, 148, 104), (186, 182, 136))


class Design(NamedTuple):
    """Stretches a tree drawn for one size to another, mirrored if wished (never its light)."""

    shape: Shape
    size: tuple[int, int]
    mirrored: bool = False

    def x(self, x: float) -> float:
        return (self.size[0] - x if self.mirrored else x) * self.shape[1] / self.size[0]

    def y(self, y: float) -> float:
        return y * self.shape[0] / self.size[1]

    @property
    def scale(self) -> float:
        """How much thicker or thinner the wood gets."""
        return min(self.shape[1] / self.size[0], self.shape[0] / self.size[1])

    def paths(self, paths: Sequence[Path]) -> list[Path]:
        return [[(self.x(x), self.y(y), r * self.scale) for x, y, r in path] for path in paths]

    def tiers(self, tiers: Sequence[Tier]) -> list[Tier]:
        return [(self.x(x), self.y(y), rx * self.shape[1] / self.size[0],
                 ry * self.shape[0] / self.size[1]) for x, y, rx, ry in tiers]


class Habit(NamedTuple):
    """How a kind of tree carries its leaves."""

    leaf: str                               # shape, see foliage.LEAF_SHAPES
    length: float
    spray: tuple[float, float]              # half width and height of one spray
    density: float = 1.0
    fill: float = 0.72                      # how closed a spray is; the rest is sky
    droop: float = 0.55
    hue: tuple[float, float] = (-0.35, 0.9)  # second ramp: in the shade, and more of it in the sun
    crown: float = 0.77                     # share of the height where the crown ends
    shade: float = 0.45                     # how dark a pad makes what lies behind it


def _tier(layer: Leaves, habit: Habit, tier: Tier, low: float, high: float) -> None:
    """A pad of foliage carried by one bough: sprays from its back row to its front row."""
    x, y, rx, ry = tier
    random = layer.rng
    height, width = layer.shape
    across, tall = habit.spray
    layer.shadow(x + rx * 0.1, y + ry * 0.7, rx * 1.1, ry * 1.3, habit.shade)
    rows = max(2, round(1.5 * ry / tall) + 1)
    for row in range(rows):
        down = -1 + 2 * row / (rows - 1)                    # -1 the far edge, 1 the near one
        reach = math.sqrt(1 - (0.72 * down) ** 2)
        count = max(1, round(reach * rx / across * 1.35))
        for i in range(count):
            aside = ((i + 0.5) / count * 2 - 1) * reach + random.normal(0, 0.14)
            grow = random.uniform(0.7, 1.2) * (1 - 0.18 * abs(aside))
            sx = x + aside * max(2, rx - across * 0.7)
            sy = y + down * max(1, ry - tall * 0.55) + random.normal(0, 0.22 * tall)
            aside_room, room = (0.86 * half * grow + 0.8 * habit.length for half in (across, tall))
            slack = abs(random.normal(0, 0.35))             # no straight edge along the canvas
            sx = min(max(sx, aside_room + slack * across), width - aside_room - slack * across)
            sy = min(max(sy, room + slack * tall), height - room)
            bright = (0.6 - 0.1 * aside - 0.14 * down - 0.24 * (2 * sx / width - 1)
                      - 0.24 * (2 * sy / (habit.crown * height) - 1) + random.normal(0, 0.06))
            bright = low + (high - low) * min(max(bright, 0), 1)
            layer.spray(habit.leaf, sx, sy, across * grow, tall * grow, habit.length,
                        low=0.35 * bright, high=bright + 0.12, density=habit.density,
                        fill=habit.fill, hue=habit.hue[0] + habit.hue[1] * bright,
                        droop=habit.droop, tilt=0.3 * aside * abs(aside), shade=0.72 * habit.shade)


def _root(x0: float, y0: float, r0: float, x1: float, y1: float) -> Path:
    """A root from high on the trunk (radius ``r0``) that dives, then creeps along the ground."""
    steps = np.linspace(0, 1, 7)
    way = steps ** 1.25
    sway = np.sin(steps * 6.5 + x1) * steps * (1 - steps)
    return tuple((float(x0 + (x1 - x0) * a), float(y0 + (y1 - y0) * (1 - (1 - t) ** 2.4) + 4 * b),
                  float(max(1.4, r0 * (1 - t) ** 0.8)))
                 for t, a, b in zip(steps, way, sway))


# ── Oriental plane (platanos) ────────────────────────────────────────────────

# Drawn for 224 x 256 px. Limbs: (x, y, radius) from the trunk outwards
_PLANE_SIZE = (224, 256)
_PLANE_TRUNK: tuple[Path, ...] = (
    ((106, 238, 15), (103, 226, 13), (99, 206, 12), (92, 184, 12)),      # a bundle of old stems
    ((121, 238, 17), (118, 230, 16), (110, 206, 15), (107, 180, 14)),
    ((135, 238, 12), (131, 226, 11), (124, 204, 11), (122, 182, 12)),
    _root(103, 218, 10, 56, 247), _root(104, 230, 11, 76, 252), _root(114, 232, 11, 103, 254),
    _root(124, 234, 10, 127, 254), _root(130, 216, 10, 182, 245), _root(132, 232, 10, 160, 252),
)
_PLANE_LIMBS: tuple[Path, ...] = (
    ((97, 194, 13), (80, 168, 10), (56, 152, 7), (32, 146, 4), (16, 144, 2)),
    ((74, 164, 6), (60, 130, 5), (46, 100, 3)),
    ((106, 192, 14), (108, 160, 10), (101, 128, 7), (92, 92, 5), (90, 60, 3)),
    ((107, 142, 6), (122, 114, 5), (138, 78, 3)),
    ((118, 194, 13), (138, 168, 10), (164, 152, 7), (190, 148, 4), (208, 146, 2)),
    ((148, 160, 6), (162, 130, 5), (176, 98, 3)),
)
# Tiers of the crown, back to front: (x, y, rx, ry). Each is a pad of several sprays
_PLANE_BACK: tuple[Tier, ...] = (
    (110, 58, 58, 26), (54, 92, 38, 16), (172, 94, 40, 18), (108, 104, 60, 20),
)
_PLANE_FRONT: tuple[Tier, ...] = (
    (100, 24, 44, 14), (150, 36, 42, 14), (58, 44, 36, 14), (112, 50, 50, 15),
    (188, 62, 33, 13), (30, 74, 28, 12), (82, 76, 46, 15), (150, 80, 44, 14),
    (200, 96, 23, 11), (52, 102, 40, 13), (112, 104, 44, 13), (172, 114, 38, 12),
    (24, 126, 22, 10), (76, 124, 24, 9), (138, 126, 20, 8), (206, 138, 17, 8),
    (44, 148, 20, 9), (172, 144, 18, 8),
)


_PLANE_HABIT = Habit("plane", 7.5, (18, 11))


@cached
def plane_tree(w: int = 7, h: int = 8, variant: int = 0) -> pygame.Surface:
    """The oriental plane of a village square: a mighty flaking trunk, a vast layered crown."""
    pic = Picture(w * T, h * T)
    design = Design(pic.shape, _PLANE_SIZE, variant % 2 == 1)

    back = Leaves(pic.shape, "plane back", w, h, variant)
    for tier in design.tiers(_PLANE_BACK):
        _tier(back, _PLANE_HABIT._replace(spray=(22, 14)), tier, 0.0, 0.45)
    back.onto(pic, PLANE_LEAF)

    wood = limbs(pic.shape, design.paths((*_PLANE_TRUNK, *_PLANE_LIMBS)))
    _plane_bark(pic, wood, variant)

    front = Leaves(pic.shape, "plane front", w, h, variant)
    for tier in design.tiers(_PLANE_FRONT):
        _tier(front, _PLANE_HABIT, tier, 0.12, 0.88)
    front.onto(pic, PLANE_LEAF, PLANE_SUN, shade=0.5)
    return pic.surface()


def _plane_bark(pic: Picture, wood: Array, variant: int) -> None:
    """Bark that flakes off in plates: grey-brown, under it olive, under that fresh cream."""
    shape = pic.shape
    where = wood > 0.6
    height = np.linspace(1, 0, shape[0])[:, None]                       # 1 at the top
    plates = fractal(shape, (18, 7), "plates", variant)
    deeper = fractal(shape, (12, 7), "deeper", variant)
    ridges = fractal(shape, (26, 5), "ridges", variant)
    fresh = plates - 0.66 + 0.24 * height                               # the old foot stays rough
    bright = light(wood + 2.6 * ridges, 0.9)
    bright = 0.47 + (bright - 0.6) * 1.3 - 0.26 * np.clip((height - 0.2) * 3.4, 0, 1)
    grain = speckle(shape, "plane bark", variant, stretch=(4, 1))
    pic.paint(where, tones(bright, PLANE_BARK, grain, 0.12))
    pic.paint(where & ((deeper > 0.56) | (fresh > -0.045)), tones(bright, PLANE_OLIVE, grain, 0.1))
    pic.paint(where & (fresh > 0), tones(bright, PLANE_CREAM, grain, 0.08))
    lip = np.zeros(shape, bool)                                         # plates have an edge
    lip[1:, 1:] = (fresh[:-1, :-1] > 0) & (fresh[1:, 1:] <= 0)
    pic.shade(where & lip, 0.2)
    pic.shade(where & (wood < 3.2), 0.24)


def plane_tree_footprint(w: int, h: int) -> list[Rect]:
    """The trunk between its roots; you can step onto the outer roots."""
    pw, ph = w * T, h * T
    half = round(pw * 0.15)
    return [(round(pw * 0.53) - half, ph - 20, 2 * half, 16)]


# ── Olive ────────────────────────────────────────────────────────────────────

_OLIVE_SIZE = (128, 128)
_OLIVE_HABIT = Habit("lance", 5.4, (13, 8), density=0.95, fill=0.5, droop=0.4, hue=(0.0, 0.6),
                     crown=0.62, shade=0.52)


class OliveForm(NamedTuple):
    """One old olive, drawn for 128 x 128 px."""

    stems: tuple[Path, ...]                 # twisted out of strands
    limbs: tuple[Path, ...]                 # limbs and roots
    split: Path | None                      # where the heartwood has rotted out, a narrow gap
    back: tuple[Tier, ...]
    front: tuple[Tier, ...]


_OLIVES = (
    OliveForm(                              # broad, rotted open in the middle
        stems=(((65, 117, 13), (62, 106, 12.5), (63, 95, 11), (67, 85, 10)),),
        limbs=(((62, 92, 7), (46, 80, 5), (28, 70, 4), (13, 66, 2)),
               ((67, 88, 7), (71, 66, 5), (64, 42, 3), (62, 26, 2)),
               ((69, 90, 7), (87, 78, 5), (104, 70, 4), (117, 67, 2)),
               _root(60, 98, 9, 28, 121), _root(71, 98, 9, 102, 120), _root(60, 110, 9, 46, 126),
               _root(70, 110, 9, 78, 126)),
        split=((67, 113, 1), (65, 106, 2.6), (62, 99, 2.2), (61, 92, 0.8)),
        back=((62, 38, 48, 20), (32, 62, 24, 12), (96, 62, 25, 12)),
        front=((60, 14, 27, 10), (92, 22, 23, 10), (30, 26, 22, 10), (62, 32, 28, 10),
               (112, 38, 15, 9), (14, 44, 14, 9), (38, 48, 22, 9), (88, 48, 23, 9), (64, 54, 18, 7),
               (113, 58, 15, 8), (20, 64, 17, 8), (98, 70, 17, 8), (40, 70, 14, 7), (72, 66, 12, 6),
               (12, 76, 9, 5)),
    ),
    OliveForm(                              # split in two by its age
        stems=(((52, 118, 9), (48, 104, 8.5), (42, 88, 7), (33, 72, 5)),
               ((77, 118, 10), (79, 104, 9), (84, 88, 7), (95, 72, 5))),
        limbs=(((35, 76, 5), (23, 58, 4), (20, 36, 2)), ((42, 88, 5), (48, 66, 4), (52, 40, 2)),
               ((94, 74, 5), (105, 56, 4), (104, 32, 2)), ((84, 88, 5), (78, 66, 4), (76, 42, 2)),
               _root(49, 102, 8, 24, 122), _root(82, 102, 8, 107, 121), _root(53, 110, 8, 66, 124),
               _root(76, 110, 8, 62, 122), _root(76, 112, 7, 88, 126), _root(51, 112, 7, 42, 126)),
        split=((75, 110, 1), (77, 103, 2), (81, 95, 1.6), (84, 89, 0.7)),
        back=((34, 44, 30, 18), (94, 42, 30, 18)),
        front=((42, 14, 22, 9), (86, 12, 22, 9), (20, 28, 18, 9), (108, 26, 18, 9), (46, 30, 20, 9),
               (84, 30, 20, 9), (14, 46, 14, 9), (36, 48, 19, 9), (114, 44, 13, 9), (92, 48, 19, 9),
               (20, 64, 17, 8), (108, 62, 17, 8), (42, 64, 14, 7), (86, 64, 14, 7), (14, 73, 10, 5),
               (64, 22, 10, 6)),
    ),
    OliveForm(                              # bent by the wind
        stems=(((46, 117, 13), (50, 106, 13), (59, 94, 11), (72, 83, 8)),),
        limbs=(((69, 86, 7), (88, 74, 5), (104, 68, 4), (118, 67, 2)),
               ((56, 97, 8), (51, 76, 5), (43, 54, 4), (44, 32, 2)),
               ((74, 82, 5), (80, 60, 4), (78, 38, 2)),
               _root(47, 107, 8, 12, 121), _root(56, 102, 9, 88, 121), _root(45, 112, 8, 30, 126),
               _root(52, 110, 9, 62, 126)),
        split=None,
        back=((48, 42, 36, 18), (88, 52, 32, 16)),
        front=((40, 16, 25, 10), (72, 18, 25, 10), (22, 32, 19, 9), (54, 34, 25, 10),
               (98, 30, 20, 9), (82, 44, 22, 9), (16, 50, 15, 9), (42, 54, 20, 9), (114, 46, 13, 9),
               (106, 60, 18, 8), (74, 60, 16, 7), (24, 67, 15, 7), (48, 70, 11, 6), (90, 70, 15, 7),
               (117, 72, 9, 5)),
    ),
    OliveForm(                              # a stump that has driven out young stems
        stems=(((45, 119, 8), (49, 104, 7.5), (41, 84, 5.5), (27, 64, 4)),
               ((56, 120, 8), (57, 103, 7), (54, 80, 5), (46, 54, 3.5)),
               ((68, 120, 8), (66, 103, 7), (70, 78, 5), (68, 50, 3.5)),
               ((79, 119, 8), (74, 104, 7.5), (87, 86, 5.5), (98, 66, 4))),
        limbs=(((27, 66, 4), (20, 44, 2)), ((46, 56, 3.5), (42, 34, 2)),
               ((68, 52, 3.5), (74, 28, 2)), ((98, 68, 4), (104, 46, 2)),
               _root(48, 104, 8, 20, 121), _root(76, 104, 8, 107, 121), _root(50, 112, 7, 36, 125),
               _root(74, 112, 7, 88, 126), _root(62, 112, 8, 60, 127)),
        split=None,
        back=((62, 40, 42, 20), (30, 58, 20, 12), (96, 58, 20, 12)),
        front=((74, 13, 24, 10), (42, 20, 22, 10), (100, 26, 18, 9), (22, 34, 17, 9),
               (60, 32, 25, 10), (88, 42, 21, 9), (112, 44, 14, 9), (40, 46, 20, 9),
               (15, 52, 14, 9), (66, 54, 18, 8), (104, 60, 17, 8), (30, 64, 16, 8),
               (84, 62, 13, 7), (50, 66, 11, 6), (14, 68, 10, 6)),
    ),
)


@cached
def olive_tree(w: int = 4, h: int = 4, variant: int = 0) -> pygame.Surface:
    """An olive some centuries old: twisted, furrowed wood under an airy silver crown.

    Variants repeat by form: broad, split in two, bent by the wind, regrown from a stump;
    from 4 on mirrored.
    """
    pic = Picture(w * T, h * T)
    form = _OLIVES[variant % len(_OLIVES)]
    design = Design(pic.shape, _OLIVE_SIZE, variant // len(_OLIVES) % 2 == 1)
    grow = 0.5 + 0.5 * design.scale
    random = rng("olive", w, h, variant)

    def pads(tiers: Sequence[Tier]) -> list[Tier]:          # every tree carries them differently
        return design.tiers([(x + random.normal(0, 3), y + random.normal(0, 2),
                              rx * random.uniform(0.86, 1.14), ry) for x, y, rx, ry in tiers])

    habit = _OLIVE_HABIT._replace(length=5.4 * grow, spray=(13 * grow, 8 * grow))

    back = Leaves(pic.shape, "olive back", w, h, variant)
    for tier in pads(form.back):
        _tier(back, habit, tier, 0.05, 0.4)
    back.onto(pic, OLIVE_LEAF)

    wood = limbs(pic.shape, design.paths(form.limbs))
    grooves = np.zeros(pic.shape, bool)
    for i, stem in enumerate(design.paths(form.stems)):
        strands, valleys = _twisted(pic.shape, stem, ("olive", variant, i))
        grooves = np.where(strands > wood, valleys, grooves)
        wood = np.maximum(wood, strands)
    split = limbs(pic.shape, design.paths([form.split])) if form.split else None
    _old_bark(pic, wood, grooves, split, variant)

    front = Leaves(pic.shape, "olive front", w, h, variant)
    for tier in pads(form.front):
        _tier(front, habit, tier, 0.14, 0.9)
    front.onto(pic, OLIVE_LEAF, OLIVE_SILVER, shade=0.4)
    return pic.surface()


def _twisted(shape: Shape, path: Path, seed: object) -> tuple[Array, Array]:
    """A stem wrung out of strands that wind around each other: a height field, its grooves."""
    random = rng("twist", seed)
    thick = max(r for _, _, r in path)
    strands = 5 if thick > 10 else 3
    start, turn = random.uniform(0, math.tau), random.choice((-1, 1)) * random.uniform(1.8, 2.6)
    steps = np.linspace(0, 1, 14)
    knots = np.linspace(0, 1, len(path))
    x, y, r = (np.interp(steps, knots, [point[i] for point in path]) for i in range(3))
    field = 0.7 * limbs(shape, [path])
    grooves = np.zeros(shape, bool)
    rises = np.clip(0.2 + 3 * steps, 0, 1)                  # flat at the foot, where roots join
    for i in range(strands):
        phase = start + math.tau * i / strands + turn * steps + 0.3 * np.sin(5 * steps + i)
        width = r * random.uniform(0.42, 0.6)
        strand = limbs(shape, [list(zip(x + (r - 0.8 * width) * np.sin(phase), y, width))])
        front = np.interp(np.arange(shape[0]), y[::-1], (r * rises * np.cos(phase))[::-1])
        field = np.maximum(field, np.where(strand > 0, strand + 0.8 * front[:, None], 0))
        between = phase + math.pi / strands
        line = list(zip(x + 0.9 * r * np.sin(between), y))
        for a, b, facing in zip(line, line[1:], np.cos(between)):
            if facing > 0.1:                                # on our side of the stem
                grooves |= distance(shape, [a, b], reach=1) < 0.4 + 0.45 * facing
    return field, grooves


def _old_bark(pic: Picture, wood: Array, grooves: Array, split: Array | None,
              variant: int) -> None:
    """Grey, deeply furrowed olive bark with twisted grooves; ``split`` is a dark narrow gap.

    Round holes and ledges are avoided on purpose: they turn a trunk into a face.
    """
    shape = pic.shape
    where = wood > 0.6
    y, _ = grid(shape)
    furrows = fractal(shape, (17, 4), "furrows", variant)
    bright = light(wood + 3.0 * furrows, 0.95)
    bright = 0.46 + (bright - 0.6) * 1.3
    grain = speckle(shape, "olive bark", variant, stretch=(3, 1))
    pic.paint(where, tones(bright, OLIVE_BARK, grain, 0.13))
    moss = noise(shape, 9, "moss", variant) + 0.5 * y / shape[0] > 1.02
    pic.paint(where & moss, tones(bright, OLIVE_LEAF, grain, 0.1), 0.35)
    pic.shade(where & grooves, 0.42)
    lip = np.zeros(shape, bool)
    lip[:, 1:] = grooves[:, :-1] & ~grooves[:, 1:]          # the far edge catches the light
    pic.paint(where & lip, OLIVE_BARK.light, 0.3)
    if split is not None:
        torn = split + 1.2 * (noise(shape, (6, 2), "split", variant) - 0.5)
        pic.shade(where & (torn > 0.2), 0.45, (38, 26, 34))
        pic.shade(where & (torn > 0.9), 0.72, (38, 26, 34))
    pic.shade(where & (wood < 2.4), 0.24)


def settle_roots(tree: Picture, ground: Array) -> None:
    """Bend the roots of a big tree down until each lies on the ground, however it falls away.

    ``ground`` is the row of the sprite where the ground is, for every column.
    """
    height, width = tree.shape
    wood = tree.mask[height - ROOTS:]
    columns = np.flatnonzero(wood.any(axis=0))
    lowest = height - 1 - np.argmax(wood[::-1, columns], axis=0)
    gaps = np.interp(np.arange(width), columns, np.maximum(ground[columns] - lowest, 0))
    gaps = blur(gaps[None, :], 4)[0]
    y, x = np.mgrid[:height, :width]
    low = np.clip((y - height + ROOTS) / (ROOTS - 16), 0, 1)
    source = np.clip(np.round(y - low * gaps).astype(int), 0, height - 1)
    tree.color, tree.alpha = tree.color[source, x], tree.alpha[source, x]


def olive_tree_footprint(w: int, h: int) -> list[Rect]:
    pw, ph = w * T, h * T
    half = round(pw * 0.19)
    return [(pw // 2 - half, ph - 16, 2 * half, 13)]


# ── Cypress ──────────────────────────────────────────────────────────────────

@cached
def cypress(w: int = 2, h: int = 5, variant: int = 0) -> pygame.Surface:
    """Mediterranean cypress: a slim dark flame of upright plumes."""
    pic = Picture(w * T, h * T)
    height, width = pic.shape
    random = rng("cypress", w, h, variant)
    middle, lean = width / 2, random.uniform(-0.03, 0.03) * width
    half = width * (0.31 if w > 1 else 0.36) * random.uniform(0.92, 1.08)
    foot, top = height - 10, 9
    wood = limbs(pic.shape, [((middle, height - 4, 5), (middle, height - 30, 3.5)),
                             _root(middle, height - 13, 4.5, middle - 9, height - 3),
                              _root(middle, height - 13, 4.5, middle + 9, height - 3)])
    grain = speckle(pic.shape, "cypress bark", variant, stretch=(4, 1))
    pic.paint(wood > 0.6, tones(light(wood) * 0.8, CYPRESS_BARK, grain, 0.14))

    def outline(rise: float) -> float:
        """Half the flame's width at a height: 0 at the foot, 1 at the tip."""
        return half * min(1.0, 0.68 + 2.4 * rise) * max(0.0, 1 - rise ** 1.8) ** 0.75

    layer = Leaves(pic.shape, "cypress", w, h, variant)
    y, x = grid(pic.shape)
    rises = np.clip((foot + 1 - y) / (foot - top), 0, 1)
    reaches = np.array([outline(float(rise)) for rise in rises[:, 0]])[:, None]
    body = np.abs(x - middle - 3 * lean * rises) < reaches * 0.8 - 1
    layer.cover |= body & (y < foot - 7 * noise(pic.shape, (99, 4), "hem", variant))
    layer.value[layer.cover] = 0.1
    rows = round((foot - top) / 8)
    for row in range(rows):                                 # from the tip down, each over the last
        rise = 1 - (row + 1) / rows
        reach = outline(rise)
        plumes = max(1, round(reach / 4.5))
        for i in random.permutation(plumes):
            aside = ((i + 0.5) / plumes * 2 - 1) if plumes > 1 else random.uniform(-0.2, 0.2)
            aside = min(max(aside + random.normal(0, 0.1), -1), 1)
            wide = random.uniform(3.4, 5.4) * (0.65 + 0.35 * min(1, reach / 12))
            tall = random.uniform(16, 28) * (0.6 + 0.4 * min(1, reach / 12))
            px = middle + 3 * lean * rise + aside * max(0.0, reach - wide * 0.5)
            bright = 0.52 - 0.36 * aside + 0.1 * rise + random.normal(0, 0.1)
            _plume(layer, px, foot - rise * (foot - top) + random.uniform(-3, 4), wide, tall,
                   bright, aside)
    layer.onto(pic, CYPRESS_LEAF, CYPRESS_SUN, shade=0.5)
    return pic.surface()


def _plume(layer: Leaves, x: float, y: float, wide: float, tall: float, bright: float,
           aside: float) -> None:
    """An upright tongue of scaly twigs with its foot at (x, y), dark where it is rooted."""
    random = layer.rng
    n = max(8, round(wide * tall / 5))
    up = np.sort(random.uniform(0, 1, n))[::-1]                         # the lower ones in front
    across = random.uniform(-1, 1, n) * (1 - up ** 1.5) ** 0.8
    angle = -math.pi / 2 + 0.3 * across + 0.16 * aside + random.normal(0, 0.08, n)
    value = 0.1 + bright * (0.2 + 0.8 * up ** 0.8) - 0.16 * across + random.normal(0, 0.03, n)
    layer.put("lance", 7.5, x + across * wide, y - up * (tall - 7), angle,
              np.clip(value, 0.04, 1), 0.9 * bright - 0.2, relief=0.05)


def cypress_footprint(w: int, h: int) -> list[Rect]:
    return [(w * T // 2 - 7, h * T - 13, 14, 10)]


# ── Aleppo pine ──────────────────────────────────────────────────────────────

_PINE_SIZE = (128, 160)
_PINE_HABIT = Habit("lance", 5.0, (14, 7), density=1.1, fill=0.66, droop=-1.5, hue=(-0.1, 0.7),
                    crown=0.68)
_PINE_WOOD: tuple[Path, ...] = (
    ((50, 152, 9), (53, 132, 7), (60, 108, 6), (64, 84, 5), (62, 58, 4), (68, 32, 2.5)),
    ((61, 104, 5), (80, 90, 4), (102, 82, 2.5), (114, 80, 1.5)),
    ((63, 88, 4.5), (44, 74, 3.5), (26, 70, 2.5), (14, 71, 1.5)),
    ((62, 62, 4), (82, 50, 3), (98, 46, 2)),
    ((63, 56, 3), (46, 42, 2.5), (36, 38, 1.5)),
    ((58, 116, 4), (44, 106, 2.5), (34, 104, 1.5)),
    _root(49, 144, 7, 28, 156), _root(53, 144, 7, 76, 155), _root(51, 147, 7, 58, 158),
)
_PINE_BACK: tuple[Tier, ...] = ((64, 40, 44, 17), (92, 76, 28, 11), (30, 68, 26, 11))
_PINE_FRONT: tuple[Tier, ...] = (
    (68, 14, 27, 10), (40, 26, 25, 10), (96, 28, 25, 10), (66, 36, 30, 10), (112, 46, 15, 8),
    (18, 46, 17, 9), (44, 52, 24, 9), (88, 52, 24, 9), (22, 66, 20, 9), (110, 68, 18, 8),
    (54, 68, 15, 6), (92, 80, 21, 8), (32, 100, 16, 7), (12, 78, 11, 6), (117, 84, 10, 5),
)


@cached
def aleppo_pine(w: int = 4, h: int = 5, variant: int = 0) -> pygame.Surface:
    """Aleppo pine: a leaning reddish trunk that carries flat clouds of needles."""
    pic = Picture(w * T, h * T)
    design = Design(pic.shape, _PINE_SIZE, variant % 2 == 1)
    back = Leaves(pic.shape, "pine back", w, h, variant)
    for tier in design.tiers(_PINE_BACK):
        _tier(back, _PINE_HABIT, tier, 0.03, 0.42)
    back.onto(pic, PINE_LEAF)

    wood = limbs(pic.shape, design.paths(_PINE_WOOD))
    plates = fractal(pic.shape, (8, 5), "pine plates", variant, octaves=2)
    grain = speckle(pic.shape, "pine bark", variant, stretch=(3, 1))
    bright = 0.48 + (light(wood + 3 * plates) - 0.6) * 1.3
    pic.paint(wood > 0.6, tones(bright, PINE_BARK, grain, 0.12))
    pic.shade((wood > 0.6) & (plates < 0.36), 0.35)
    pic.shade((wood > 0.6) & (wood < 2.0), 0.22)

    front = Leaves(pic.shape, "pine front", w, h, variant)
    for tier in design.tiers(_PINE_FRONT):
        _tier(front, _PINE_HABIT, tier, 0.12, 0.86)
    front.onto(pic, PINE_LEAF, PINE_SUN, shade=0.45)
    return pic.surface()


def aleppo_pine_footprint(w: int, h: int) -> list[Rect]:
    pw, ph = w * T, h * T
    return [(round(pw * 0.41) - 11, ph - 16, round(pw * 0.18) + 22, 12)]


# ── Fig ──────────────────────────────────────────────────────────────────────

_FIG_SIZE = (96, 96)
_FIG_HABIT = Habit("fig", 9.0, (13, 8), density=0.9, fill=0.62, droop=0.7, hue=(-0.2, 0.8),
                   crown=0.86, shade=0.6)
_FIG_WOOD: tuple[Path, ...] = (
    ((46, 89, 5), (42, 76, 4), (31, 60, 3), (19, 48, 2.5), (14, 38, 1.5)),
    ((50, 89, 5), (52, 74, 4), (49, 54, 3), (46, 34, 2)),
    ((54, 89, 5), (63, 74, 4), (75, 60, 3), (83, 46, 1.5)),
    ((52, 70, 3), (62, 52, 2.5), (66, 34, 1.5)), ((37, 66, 3), (32, 48, 2), (32, 34, 1.5)),
    _root(46, 80, 5, 33, 93), _root(54, 80, 5, 67, 92), _root(50, 82, 5, 54, 95),
)
_FIG_BACK: tuple[Tier, ...] = ((48, 38, 34, 17), (24, 54, 18, 9), (72, 54, 19, 9))
_FIG_FRONT: tuple[Tier, ...] = (
    (54, 13, 22, 10), (32, 22, 19, 10), (72, 26, 18, 10), (50, 32, 22, 9), (18, 38, 16, 9),
    (82, 43, 14, 8), (34, 46, 18, 8), (66, 48, 17, 8), (15, 56, 14, 8), (80, 62, 13, 7),
    (28, 66, 11, 6),
)
_FIG_BUSH: tuple[Tier, ...] = (             # the same tree cut back: leaves down to the ground
    (48, 22, 24, 12), (28, 38, 20, 12), (68, 40, 20, 12), (48, 48, 24, 12), (16, 62, 15, 12),
    (80, 64, 14, 12), (36, 66, 22, 12), (62, 70, 22, 12), (26, 82, 18, 10), (68, 84, 17, 9),
    (48, 86, 18, 9),
)
_FIG_FRUIT = [          # a ripe fig on its stalk
    ".s..",
    ".lp.",
    "lppd",
    "lppd",
    ".pd.",
]


@cached
def fig_tree(w: int = 3, h: int = 3, variant: int = 0, ripe: bool = True) -> pygame.Surface:
    """A fig: pale stems from one foot and big lobed leaves; 2 tiles and less make a bush.

    Purple figs hang in it while it is ``ripe``.
    """
    pic = Picture(w * T, h * T)
    design = Design(pic.shape, _FIG_SIZE, variant % 2 == 1)
    bushy = w < 3
    habit = _FIG_HABIT._replace(spray=(10, 7), length=8.0, crown=1.1) if bushy else _FIG_HABIT
    back = Leaves(pic.shape, "fig back", w, h, variant)
    for tier in design.tiers(_FIG_BACK):
        _tier(back, habit, tier, 0.03, 0.4)
    back.onto(pic, FIG_LEAF)

    wood = limbs(pic.shape, design.paths(_FIG_WOOD))
    grain = speckle(pic.shape, "fig bark", variant, stretch=(1, 2))
    bright = 0.46 + (light(wood + 1.5 * fractal(pic.shape, (9, 4), "fig", variant)) - 0.6) * 1.3
    pic.paint(wood > 0.6, tones(bright, FIG_BARK, grain, 0.08))
    pic.shade((wood > 0.6) & (wood < 1.8), 0.22)

    front = Leaves(pic.shape, "fig front", w, h, variant)
    tiers = design.tiers(_FIG_BUSH if bushy else _FIG_FRONT)
    for tier in tiers:
        _tier(front, habit, tier, 0.12, 0.88)
    front.onto(pic, FIG_LEAF, FIG_SUN, shade=0.45)
    if ripe:
        _hang_figs(pic, tiers, ("figs", w, h, variant))
    return pic.surface()


def _hang_figs(pic: Picture, tiers: Sequence[Tier], seed: object) -> None:
    """Ripe figs, in ones and twos, in the lower half of the pads."""
    random = rng(seed)
    fruit = picture_of(from_grid(_FIG_FRUIT, {
        "s": FIG_SUN.light, "l": (158, 104, 142), "p": (108, 58, 96), "d": (64, 32, 62)}))
    hung: list[tuple[int, int]] = []
    for x, y, rx, ry in tiers[1:]:
        for _ in range(1 + (rx * ry > 150)):
            px = round(min(max(x + random.uniform(-0.6, 0.6) * rx, 8), pic.shape[1] - 14))
            py = round(min(y + random.uniform(0.0, 0.7) * ry, pic.shape[0] - 14))
            if any(abs(px - x0) < 13 and abs(py - y0) < 9 for x0, y0 in hung):
                continue
            hung.append((px, py))
            for dx, dy in ((0, 0), (4, 2))[:random.integers(1, 3)]:
                around = dome(pic.shape, px + dx + 2.5, py + dy + 3, 4, 4) > 0
                pic.shade(pic.mask & around, 0.5)
                pic.stamp(fruit, px + dx, py + dy)


def fig_tree_footprint(w: int, h: int) -> list[Rect]:
    pw, ph = w * T, h * T
    half = 22 if w < 3 else 13
    return [(pw // 2 - half, ph - 15, 2 * half, 12)]
