"""Animals of the village, on the single pixel grid. They breathe: a slow loop of small moves."""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pygame

import settings as s
from systems.sprites.foliage import Leaves
from systems.sprites.paint import (
    Array, Picture, blur, distance, grid, light, limb, noise, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE
Rect = tuple[int, int, int, int]
Path = Sequence[tuple[float, float, float]]     # (x, y, radius) along a limb

COAT = Ramp((58, 46, 50), (94, 78, 70), (136, 117, 100), (174, 154, 130), (206, 188, 160))
PALE = Ramp((104, 90, 86), (150, 134, 118), (192, 176, 152), (218, 204, 178), (238, 228, 206))
DARK = Ramp((34, 26, 34), (52, 42, 46), (76, 62, 60), (104, 88, 80), (134, 116, 102))
ROPE = Ramp((92, 66, 50), (134, 102, 68), (176, 142, 94), (206, 176, 124), (228, 206, 160))
LEAF = Ramp((38, 52, 44), (60, 82, 50), (92, 116, 58), (132, 150, 78), (178, 186, 112))
INK = (30, 22, 30)

DONKEY_FRAMES = 14
DONKEY_FRAME_MS = 230

# Drawn for 64 x 64 px, looking left
_BODY: Path = ((23, 36, 8.5), (30, 37.5, 9.5), (40, 38, 9.8), (49, 35, 9))
_FAR_LEGS: tuple[Path, ...] = (
    ((26, 42, 4), (27, 50, 2.6), (26.5, 57, 2), (26, 61, 2.4)),
    ((49, 40, 5), (53, 48, 3), (51, 54, 2.1), (51, 61, 2.4)),
)
_NEAR_LEGS: tuple[Path, ...] = (
    ((22, 41, 4.6), (21.5, 50, 2.9), (21, 57, 2.1), (20.5, 61.5, 2.6)),
    ((50, 38, 6.2), (56, 47, 3.4), (54.5, 53, 2.3), (54.5, 61.5, 2.6)),
)


@cached
def donkey(w: int = 2, h: int = 2, variant: int = 0, frame: int = 0) -> pygame.Surface:
    """A grey-brown donkey with a rope halter, seen from the side.

    Variant 0 stretches over a wall to pull leaves, 1 stands and dozes; both look left,
    2 and 3 are the same looking right. Given 3 tiles, variant 0 cranes its neck so far
    that it reaches across a field wall; its body then fills the right two tiles.
    """
    pic = Picture(w * T, h * T)
    height, width = pic.shape
    left, down = width - 64, height - 64
    right = variant % 4 > 1

    def at(x: float, y: float) -> tuple[float, float]:
        x += left
        return (width - x if right else x), y + down

    def lay(*paths: Path) -> Array:
        field = np.zeros(pic.shape)
        for path in paths:
            field = np.maximum(field, limb(pic.shape, [(*at(x, y), r) for x, y, r in path]))
        return field

    eating = variant % 2 == 0
    chew = frame % 2 if frame < 8 else 0
    flick = frame in (9, 10, 12)
    tug = 1 if eating and frame in (6, 7) else 0
    sway = 2.4 * math.sin(math.tau * frame / DONKEY_FRAMES)

    if eating:                                  # poll, nose
        poll, nose = (15 + tug, 14.5), (3 + 2 * tug, 11.5 + tug)
        if w > 2:
            poll, nose = (3.5 + tug, 17), (-9.5 + 2 * tug, 14.5 + tug)
        neck: Path = ((25, 33, 8), ((poll[0] + 25) / 2, (poll[1] + 33) / 2, 6.3),
                      (poll[0] + 1.5, poll[1] + 2, 4.7))
    else:
        poll, nose = (12, 20), (4.6, 32)
        neck = ((25, 33, 8), (18.5, 26, 6.2), (poll[0] + 1, poll[1], 4.6))
    along = np.array(nose) - poll
    along = along / np.hypot(*along)
    chin = np.array((-along[1], along[0])) * -1                         # towards the throat
    middle = np.array(poll) + along * 5
    head: Path = ((*poll, 5.0), (*middle, 4.4), (*(np.array(nose) - along * 2.6), 3.0),
                  (*nose, 2.7))
    jaw_drop = chin * (1.6 + 0.9 * chew)
    jaw: Path = ((*(np.array(poll) + along * 2 + chin * 2), 3.2),
                 (*(np.array(nose) - along * 1.5 + jaw_drop), 2.0))

    _fur(pic, lay(*_FAR_LEGS), variant, dim=0.24)
    tail = ((57, 31, 1.6), (60, 38, 1.4), (59.5 + sway * 0.4, 45, 1.3))
    _fur(pic, lay(tail), variant, dim=0.06)
    _brush(pic, [at(59.5 + sway * 0.4, 45), at(59 + sway, 54)], 2.2, variant)
    far_ear = _ear(poll, along, eating, spread=-2.2, back=0.0)
    _fur(pic, lay(far_ear), variant, dim=0.22)

    body = np.maximum(lay(_BODY, neck), lay(*_NEAR_LEGS))
    soft = np.where(body > 0, blur(body, 1), 0)
    belly = _fur(pic, soft, variant)
    y, x = grid(pic.shape)
    under = lay(((27, 45.5, 3.5), (37, 47.5, 4.6), (45, 45.5, 3.5))) > 0
    pic.paint(belly & under & (y < down + 49), tones(0.3 + 0.5 * light(soft), PALE), 0.6)
    # The dark cross: along the spine and down over the shoulder
    spine = distance(pic.shape, [at(26, 27), at(33, 27.5), at(42, 27.6), at(50, 26), at(56, 29)])
    cross = distance(pic.shape, [at(27, 27), at(25.6, 33), at(25.4, 38)])
    pic.paint(belly & ((spine < 1.6) | (cross < 1.1)), tones(light(soft) * 0.8, DARK), 0.7)

    face = np.maximum(lay(head), lay(jaw))
    pic.shade(pic.mask & (np.roll(face, (2, 1), (0, 1)) > 0), 0.28)
    there = _fur(pic, face, variant, lift=0.05)
    muzzle = lay(((*(np.array(nose) - along * 1.4), 3.4), (*nose, 3.2)),
                 ((*(np.array(nose) - along * 1.4 + jaw_drop), 2.4),))
    pic.paint(there & (muzzle > 0), tones(light(face) * 0.94, PALE), 0.9)
    _mane(pic, [at(*spot) for spot in _crest(neck, poll)], variant)
    _fur(pic, lay(_ear(poll, along, eating, spread=1.2, back=0.75 if flick else 0.0)), variant,
         lift=0.06)
    _face_details(pic, at, np.array(poll), np.array(nose), along, chin, asleep=not eating
                  and frame in (3, 4, 5, 6))
    hooves = (y > down + 59.5) & pic.mask
    pic.paint(hooves, tones(light(soft) * 0.6, DARK))
    pic.outline(0.42, 0.14)
    if eating and frame < 8:
        _leaves_in_mouth(pic, at(nose[0] - 0.5, nose[1] + 1.5), right, frame)
    return pic.surface()


def _fur(pic: Picture, field: Array, seed: int, dim: float = 0.0, lift: float = 0.0) -> Array:
    """Short coat over a rounded form; returns where it was painted."""
    where = field > 0.5
    soft = noise(pic.shape, (4, 7), "coat", seed)
    grain = speckle(pic.shape, "fur", seed, stretch=(2, 1))
    bright = 0.46 + (light(field + 0.9 * soft) - 0.62) * 1.15 - dim + lift
    pic.paint(where, tones(bright, COAT, grain, 0.07))
    return where


def _ear(poll: tuple[float, float], along: Array, eating: bool, spread: float,
         back: float) -> Path:
    """One long ear; ``back`` 0 to 1 lays it back along the neck."""
    x, y = poll[0] + 1.5 + spread * 0.6, poll[1] - 2.5
    angle = math.radians((-62 if eating else -74) + 6 * spread + 46 * back)
    dx, dy = math.cos(angle), math.sin(angle)
    return ((x, y, 1.6), (x + 5 * dx, y + 5 * dy, 2.4), (x + 9 * dx, y + 9 * dy, 1.7),
            (x + 12 * dx, y + 12 * dy, 0.7))


def _crest(neck: Path, poll: tuple[float, float]) -> list[tuple[float, float]]:
    """The upper edge of the neck, from the withers to the forelock."""
    (x0, y0, r0), (x1, y1, r1), _ = neck
    return [(x0 + 2.5, y0 - r0 + 1), (x1 + r1 * 0.75, y1 - r1 * 0.55),
            (poll[0] + 4.4, poll[1] - 1.4), (poll[0] + 1, poll[1] - 4)]


def _mane(pic: Picture, crest: Sequence[tuple[float, float]], seed: int) -> None:
    """A short brush of dark bristles standing along the neck."""
    bristles = distance(pic.shape, crest) < 1.7 + 0.7 * speckle(pic.shape, "mane", seed)
    pic.paint(bristles, tones(0.42 + 0.2 * speckle(pic.shape, "mane tone", seed), DARK))


def _brush(pic: Picture, line: Sequence[tuple[float, float]], wide: float, seed: int) -> None:
    """The dark tuft at the end of the tail."""
    hair = distance(pic.shape, line) < wide * (0.75 + 0.4 * noise(pic.shape, 3, "tuft", seed))
    pic.paint(hair, tones(0.4 + 0.2 * speckle(pic.shape, "tail", seed, stretch=(3, 1)), DARK))


def _face_details(pic: Picture, at, poll: Array, nose: Array, along: Array, chin: Array,
                  asleep: bool) -> None:
    """Eye, nostril and the halter: a band over the nose, one behind the cheek, its rope."""
    def dot(spot: Array, color: Sequence[float], opacity: float = 1.0) -> None:
        x, y = (int(part) for part in at(*spot))
        if 0 <= y < pic.shape[0] and 0 <= x < pic.shape[1]:
            pic.color[y, x] = np.array(pic.color[y, x]) * (1 - opacity) + np.array(color) * opacity

    def band(start: Array, end: Array) -> None:
        line = distance(pic.shape, [at(*start), at(*end)])
        pic.shade(pic.mask & (line < 1.5), 0.25)
        pic.paint(pic.mask & (line < 0.75), ROPE.light)

    strap = nose - along * 5.4
    band(strap - chin * 3.4, strap + chin * 4.4)
    band(poll + along * 1.2 - chin * 4, poll + along * 1.8 + chin * 4.6)
    band(poll + along * 1.8 + chin * 3.8, strap + chin * 3.4)
    eye = poll + along * 3.8 - chin * 1.0
    for offset in (np.zeros(2), along * 1.0):
        dot(eye + offset, COAT.dark if asleep else INK)
    dot(eye - chin * 1.0, PALE.mid, 0.7)
    dot(eye + chin * 1.2, PALE.mid if not asleep else INK, 0.55)
    dot(nose + along * 0.6 - chin * 0.6, INK, 0.8)


def _leaves_in_mouth(pic: Picture, mouth: tuple[float, float], right: bool, frame: int) -> None:
    """A torn-off twig that gets shorter while it is chewed."""
    layer = Leaves(pic.shape, "bite", frame // 3)
    n = 3 - frame // 3
    way = 0.0 if right else math.pi
    layer.put("oval", 5.6, np.full(n, mouth[0]), np.full(n, mouth[1]),
              way + np.array((0.9, -0.5, 0.2))[:n] * (1 if not right else -1),
              np.array((0.45, 0.62, 0.75))[:n])
    layer.onto(pic, LEAF)


def donkey_footprint(w: int, h: int) -> list[Rect]:
    """The legs; for wide ones where the body of a donkey looking left stands."""
    return [(w * T - 64 + 16, h * T - 13, 42, 11)]
