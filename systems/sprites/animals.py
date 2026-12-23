"""Animals of the village, on the single pixel grid. They breathe: a slow loop of small moves."""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pygame

import settings as s
from systems.sprites import greenery
from systems.sprites.foliage import Leaves
from systems.sprites.paint import (
    Array, Picture, blur, distance, dome, fractal, grid, light, limb, noise, polygon, speckle,
    tones,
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


# ── Goat ─────────────────────────────────────────────────────────────────────

GOAT_FRAMES = 16
GOAT_FRAME_MS = 190
GOAT = Ramp((52, 34, 36), (84, 54, 46), (124, 82, 60), (164, 116, 82), (202, 158, 118))
HORN = Ramp((66, 54, 52), (104, 88, 76), (144, 126, 104), (182, 164, 136), (212, 198, 168))
BELL = Ramp((86, 58, 40), (134, 94, 52), (184, 138, 72), (220, 180, 108), (244, 220, 160))
WARM_STONE = Ramp((80, 66, 60), (122, 104, 88), (164, 146, 120), (198, 180, 148), (226, 212, 178))


@cached
def goat(w: int = 2, h: int = 2, variant: int = 0, frame: int = 0) -> pygame.Surface:
    """A brown goat with its forefeet on a rock, chewing and staring straight at you.

    The end of the rope it has bitten through hangs from its neck. Variant 1 climbs to the right.
    """
    pic = Picture(w * T, h * T)
    shape = pic.shape
    left, down, right = w * T - 64, h * T - 64, variant % 2 == 1
    chew = (0, 1, 0, -1)[frame % 4] if frame < 12 else 0
    flick, wag = frame in (6, 7, 13), frame in (3, 4, 10, 11)
    side = -1 if right else 1

    def at(x: float, y: float) -> tuple[float, float]:
        x += left
        return (shape[1] - x if right else x), y + down

    def lay(*paths: Path) -> Array:
        field = np.zeros(shape)
        for path in paths:
            field = np.maximum(field, limb(shape, [(*at(x, y), r) for x, y, r in path]))
        return field

    def coat(field: Array, dim: float = 0.0, colors: Ramp = GOAT) -> Array:
        where = field > 0.5
        soft = noise(shape, (5, 3), "goat", variant)
        grain = speckle(shape, "goat hair", variant, stretch=(3, 1))
        pic.paint(where, tones(0.46 + (light(field + 1.1 * soft) - 0.62) * 1.2 - dim, colors, grain,
                               0.09))
        return where

    y, x = grid(shape)
    # The rock it had to stand on
    cx, cy = at(22, 55)
    rough = fractal(shape, 6, "goat rock", variant)
    lump = 2.0 * (noise(shape, 7, "goat rock edge", variant) - 0.5)
    rock = np.minimum(dome(shape, cx, cy, 14 + lump, 9.4 + lump, 11), 6.4) + 2.4 * rough
    there = dome(shape, cx, cy, 14 + lump, 9.4 + lump) > 0
    there &= y < down + 61 + 1.4 * np.sin(x * 0.7)

    coat(lay(((27, 34, 3.6), (29.5, 42, 2.2), (29, 48, 1.6)),
             ((45, 38, 4.4), (48, 47, 2.4), (45.6, 53, 1.7), (45.6, 60, 1.8))), 0.22)
    pic.paint(there, tones(light(rock) - 0.10, WARM_STONE, speckle(shape, "goat rock", variant),
                           0.06))
    pic.shade(there & (rough > 0.62), 0.16, (92, 104, 54))
    tail_y = 27 if wag else 30
    coat(lay(((49, 33, 2), (53, tail_y, 1.7), (54.5, tail_y - 2.4, 1))), 0.0)
    trunk = lay(((26, 32.5, 7.2), (34, 35.5, 8.0), (45, 36.5, 7.4)))
    legs = lay(((24, 35, 4.4), (22.4, 42, 2.4), (22, 47.6, 1.7)),
               ((48.4, 37, 5.6), (53, 46, 2.8), (50.6, 52.6, 1.8), (51, 60.6, 1.9)))
    neck = lay(((26, 31, 7), (21.5, 24, 5), (19.5, 18, 4.2)))
    body = coat(np.maximum(np.maximum(trunk, legs), neck))
    under = lay(((28, 40.5, 2.6), (36, 43.4, 3), (43, 42.4, 2.4))) > 0
    pic.paint(body & under & (trunk > 0), tones(0.34 + 0.4 * light(trunk), PALE), 0.55)
    ridge = distance(shape, [at(26, 25.6), at(34, 27.8), at(45, 29.4), at(50, 32)])
    pic.paint(body & (ridge < 1.5 + noise(shape, 3, "ridge", variant)), tones(
        0.40 + 0.2 * speckle(shape, "ridge", variant), DARK), 0.75)
    socks = body & (y > down + 53) | (body & (y > down + 43.6) & (np.abs(x - at(22, 0)[0]) < 3)
                                      & (legs > 0) & (trunk <= 0))
    pic.paint(socks, tones(light(legs) * 0.8, DARK), 0.8)

    hx, hy = at(17.5, 14)                           # the head, seen from the front
    horn_field = np.zeros(shape)
    for s_ in (-1, 1):                              # horns: up, back and out
        horn = limb(shape, [(hx + 2.2 * s_, hy - 4, 1.8), (hx + 3.6 * s_, hy - 8.6, 1.6),
                            (hx + 6.4 * s_, hy - 11.6, 1.2), (hx + 9.2 * s_, hy - 11.4, 0.7)])
        horn_field = np.maximum(horn_field, horn)
        drop = -2.4 if flick and s_ == side else 1.6
        ear = limb(shape, [(hx + 3.4 * s_, hy - 1.6, 1.4), (hx + 7 * s_, hy - 1 + drop * 0.5, 1.7),
                           (hx + 10 * s_, hy + drop, 0.8)])
        coat(ear, 0.02 + 0.10 * (s_ > 0))
        pic.paint((ear > 1.0) & (y > hy - 0.6 + drop * 0.4), (150, 106, 92), 0.55)
    rings = 0.10 * (np.sin(np.hypot(x - hx, y - hy) * 2.4) > 0.2)
    pic.paint(horn_field > 0.5, tones(light(horn_field) - 0.06 - rings, HORN))
    jaw = limb(shape, [(hx + 0.8 * chew, hy + 5.4, 2.4), (hx + 0.8 * chew, hy + 7.6, 2.0)])
    skull = np.maximum(jaw, limb(shape, [(hx, hy - 2.6, 4.3), (hx, hy + 1, 4.0),
                                         (hx, hy + 6, 2.9)]))
    pic.shade((np.roll(skull, (2, 1), (0, 1)) > 0) & pic.mask, 0.34)
    face = coat(skull, -0.06)
    blaze = (np.abs(x - hx) < 1.0 + 0.12 * (y - hy)) & (y > hy - 4) & face
    pic.paint(blaze, tones(light(skull) + 0.02, PALE), 0.85)
    muzzle = (y > hy + 5) & face
    pic.paint(muzzle, tones(light(skull) - 0.06, PALE), 0.7)
    beard = limb(shape, [(hx + 0.8 * chew, hy + 9, 1.7), (hx + 0.6 * chew + 0.4, hy + 14, 0.8)])
    pic.shade((np.roll(beard, (1, 1), (0, 1)) > 0.4) & body, 0.3)
    pic.paint(beard > 0.4, tones(0.44 + 0.2 * speckle(shape, "beard", variant, stretch=(3, 1)),
                                 PALE))
    pic.outline(0.42, 0.14)

    def dot(dx: float, dy: float, color: Sequence[float], opacity: float = 1.0) -> None:
        px, py = int(hx + dx), int(hy + dy)
        pic.color[py, px] = pic.color[py, px] * (1 - opacity) + np.array(color) * opacity

    for dx in (-4, 3):                              # eyes far apart, bars for pupils
        dot(dx, -1, INK)
        dot(dx + (1 if dx < 0 else -1), -1, INK, 0.75)
        dot(dx, 0, (196, 146, 74))
        dot(dx, -2, GOAT.dark)
    for dx, dy in ((-2, 6), (1, 6)):
        dot(dx, dy, INK, 0.7)
    dot(-1 + 0.8 * chew, 8, INK, 0.5)
    dot(0.8 * chew, 8, INK, 0.5)
    # The rope, bitten off, and the bell that gives it away
    collar = distance(shape, [at(15.6, 25), at(20, 27.6), at(25.4, 24.6)])
    pic.shade(body & (collar < 1.8), 0.3)
    pic.paint(body & (collar < 1), tones(0.6 - 0.24 * ((x.astype(int) + y.astype(int)) % 3 < 1),
                                         ROPE))
    end = [at(24, 26), at(26.4, 31), at(25.4, 36.6)]
    pic.shade((distance(shape, [(px + 1, py + 1) for px, py in end]) < 1) & body, 0.4)
    pic.paint(distance(shape, end) < 0.8, tones(0.62 - 0.24 * (y.astype(int) % 3 < 1), ROPE))
    bx, by = at(19.6 + 0.4 * chew, 30)
    ring = ((x - bx) / 2.1) ** 2 + ((y - by) / 2.4) ** 2 < 1
    pic.paint(ring, tones(0.66 - 0.14 * (x - bx) - 0.08 * (y - by), BELL))
    pic.paint((np.abs(x - bx) < 1) & (np.abs(y - by - 2.4) < 0.6), BELL.deep)
    return pic.surface()


def goat_footprint(w: int, h: int) -> list[Rect]:
    """The rock and the hind legs."""
    return [(w * T - 53, h * T - 13, 42, 8)]


# ── Hens ─────────────────────────────────────────────────────────────────────

HEN_FRAMES = 20
HEN_FRAME_MS = 150
RED_HEN = Ramp((58, 34, 34), (98, 56, 42), (144, 88, 56), (186, 128, 82), (220, 174, 124))
BUFF_HEN = Ramp((104, 84, 72), (150, 126, 100), (196, 172, 136), (224, 204, 170), (242, 230, 204))
BLACK_COCK = Ramp((30, 28, 38), (44, 48, 54), (64, 74, 74), (98, 112, 100), (146, 158, 134))
HACKLE = Ramp((98, 54, 36), (148, 86, 46), (194, 128, 62), (224, 172, 94), (244, 210, 144))
CHICK = Ramp((122, 88, 48), (168, 128, 66), (208, 172, 98), (232, 204, 140), (246, 228, 182))
COMB, BEAK = (178, 62, 52), (206, 158, 86)
# Head height per frame, 0 at the ground to 1 looking about
_PECKS = (1, 1, 1, 0.4, 0, 0.25, 0, 0.25, 0, 0.6, 1, 1, 0.9, 1, 1, 0.5, 0, 0.3, 0, 0.7)

_FLOCKS = {                                         # by width: (kind, x, foot, looks right, phase)
    1: (((RED_HEN, 11, 21, False, 0), (BUFF_HEN, 20, 30, True, 7)),
        ((BUFF_HEN, 12, 22, False, 4), (CHICK, 25, 25, False, 0), (CHICK, 17, 30, True, 9),
         (CHICK, 24, 31, False, 14)),
        ((BLACK_COCK, 13, 22, False, 11), (RED_HEN, 21, 30, True, 2))),
    2: (((RED_HEN, 11, 21, True, 0), (BUFF_HEN, 22, 30, False, 7), (BLACK_COCK, 47, 22, False, 12)),
        ((BUFF_HEN, 12, 22, False, 4), (CHICK, 17, 30, True, 0), (CHICK, 24, 31, False, 9),
         (CHICK, 26, 25, True, 14), (RED_HEN, 48, 22, False, 6), (RED_HEN, 53, 30, True, 11)),
        ((RED_HEN, 21, 30, False, 3), (RED_HEN, 46, 21, True, 9), (BUFF_HEN, 52, 30, False, 15))),
}


@cached
def hens(w: int = 1, h: int = 1, variant: int = 0, frame: int = 0) -> pygame.Surface:
    """Hens picking up grain: 0 two of them, 1 one with her chicks, 2 with the cock.

    On two tiles there are more of them.
    """
    pic = Picture(w * T, h * T)
    flocks = _FLOCKS[min(w, 2)]
    for i, (kind, x, foot, right, phase) in enumerate(flocks[variant % len(flocks)]):
        head = _PECKS[(frame + phase) % HEN_FRAMES]
        bird = Picture(40, 40)
        _bird(bird, kind, head, step=(frame + phase) // 10 % 2, seed=i + 10 * variant)
        bird.outline(0.5, 0.2)                      # too small for mirrored light to show
        pic.stamp(bird, round(x - 20), round(h * T - 32 + foot - 36), flip=right)
    return pic.surface()


def _bird(pic: Picture, colors: Ramp, head: float, step: int, seed: int) -> None:
    """One bird looking left, its feet at (20, 36); ``head`` 0 pecks, 1 looks about."""
    shape = pic.shape
    y, x = grid(shape)
    chick, cock = colors is CHICK, colors is BLACK_COCK
    k = 0.52 if chick else 1.12 if cock else 1.0

    def at(dx: float, dy: float, r: float) -> tuple[float, float, float]:
        return 20 + dx * k, 36 + dy * k, r * k

    def mix_head(low: tuple[float, float], up: tuple[float, float]) -> tuple[float, float]:
        return tuple(a + (b - a) * head for a, b in zip(low, up))

    dip = 1 - head
    for dx, back in ((-1.2 + 0.6 * step, 0), (1.6 - 0.6 * step, 1)):        # legs and toes
        a, b = at(dx, -5, 0), at(dx - 0.4, 0, 0)
        near = distance(shape, [a[:2], b[:2]]) < 0.62
        toes = distance(shape, [b[:2], (b[0] - 1.8 * k, b[1])]) < 0.55
        pic.paint(near | toes, (176, 128, 74) if not back else (132, 92, 62))
    tail_up = -11.5 - 1.5 * dip
    if cock:                                        # sickle feathers
        for reach, high in ((10.5, -10), (9.5, -14), (7.5, -16.5)):
            plume = limb(shape, [at(4, -9, 2), at(reach * 0.8, high - 1, 1.5),
                                 at(reach, high + 3, 0.8)])
            pic.paint(plume > 0.4, tones(light(plume) - 0.06, BLACK_COCK))
    else:
        tail = limb(shape, [at(4, -8 - dip, 2.6), at(8.4, tail_up, 1.4)])
        pic.paint(tail > 0.4, tones(light(tail) - 0.10, colors,
                                    speckle(shape, "tail", seed, stretch=(1, 2)), 0.12))
    body = limb(shape, [at(-3, -7.4 + 0.8 * dip, 3.6), at(1, -7.6, 4.3), at(4.4, -8.4 - dip, 3.0)])
    poll, chest = mix_head((-9.0, -3.2), (-5.6, -14.6)), mix_head((-5.0, -6.6), (-4.4, -9.4))
    neck = limb(shape, [at(-2.6, -8, 3.3), at(*chest, 2.5), at(*poll, 1.75)])
    grain = speckle(shape, "feathers", seed, stretch=(1, 2))
    whole = np.maximum(body, neck)
    pic.paint(whole > 0.5, tones(light(whole) - 0.05, colors, grain, 0.10))
    if not chick:
        shoulder = HACKLE if cock else colors
        cape = (neck > 0.5) & (neck > body + (0.7 if cock else -1.4))
        pic.paint(cape, tones(light(neck) + (0.02 if cock else 0.05), shoulder,
                              speckle(shape, "cape", seed, stretch=(3, 1)), 0.12))
        wing = limb(shape, [at(-0.6, -7.4, 2.5), at(5, -7.4 - dip, 1.3)])
        pic.shade((np.roll(wing, 1, 0) > 0.4) & (body > 0.5), 0.32)
        pic.paint((wing > 0.4) & (body > 0.4), tones(light(wing) - 0.02, HACKLE if cock else colors,
                                                     grain, 0.16))
    hx, hy, _ = at(*poll, 1)
    turn = dip * 0.9                                # the beak points down when it pecks
    beak = [(hx - 1.2 * k, hy + 0.6 * turn), (hx - (3.2 - turn) * k, hy + (0.4 + 2.2 * turn) * k)]
    pic.paint(distance(shape, beak) < 0.62, BEAK)
    if not chick:
        up = 1.9 * k
        for dx in ((-1, 0, 1, 2) if cock else (0, 1)):
            greenery.dot(pic, hx + dx - 0.6 - 0.5 * turn, hy - up - (dx == 0), COMB)
        greenery.dot(pic, hx - 1.4 + 0.6 * turn, hy + 1.6, COMB)
        if cock:
            greenery.dot(pic, hx - 1.4, hy + 2.6, (142, 46, 46))
    greenery.dot(pic, hx - 0.8, hy - 0.4, INK)


def hens_footprint(w: int, h: int) -> list[Rect]:
    """Where their feet are; people walk around them."""
    spots = ((8, 17), (16, 26)) if w == 1 else ((8, 17), (17, 26), (43, 17), (49, 26))
    return [(x, h * T - 32 + y, 9, 5) for x, y in spots]


# ── Dog and cat ──────────────────────────────────────────────────────────────

SLEEP_FRAMES = 16
SLEEP_FRAME_MS = 210
HOUND = Ramp((66, 42, 36), (108, 72, 50), (156, 112, 74), (194, 152, 106), (224, 190, 146))
TABBY = Ramp((62, 44, 40), (102, 76, 58), (148, 116, 86), (186, 154, 118), (218, 192, 156))
CREAM = Ramp((132, 108, 90), (178, 152, 124), (214, 192, 160), (234, 218, 190), (246, 236, 216))


@cached
def dog(w: int = 1, h: int = 1, variant: int = 0, frame: int = 0) -> pygame.Surface:
    """A lean hound asleep, rolled up with its nose under its tail; an ear hears everything."""
    pic = Picture(w * T, h * T)
    shape = pic.shape
    cx, base = w * T / 2, h * T - 3
    breath = 0.5 - 0.5 * math.cos(math.tau * frame / 8)
    twitch = frame in (12, 13)

    def lay(*paths: Path) -> Array:
        field = np.zeros(shape)
        for path in paths:
            field = np.maximum(field, limb(shape, [(cx + x, base + y, r) for x, y, r in path]))
        return field

    def coat(field: Array, dim: float = 0.0, colors: Ramp = HOUND) -> Array:
        where = field > 0.5
        grain = speckle(shape, "hound", variant, stretch=(1, 2))
        pic.paint(where, tones(0.46 + (light(field) - 0.62) * 1.15 - dim, colors, grain, 0.06))
        return where

    y, x = grid(shape)
    back = lay(((-8, -8, 5), (-3, -10.4 - 0.9 * breath, 5.6), (4, -10 - 0.9 * breath, 5.8),
                (8.6, -7, 5.2)))
    coat(np.where(back > 0, blur(back, 1), 0))
    ribs = lay(((-1, -8 - 0.8 * breath, 4.4), (5, -7.4 - 0.4 * breath, 4.6)))
    coat(np.where(ribs > 0, blur(ribs, 1), 0), -0.02)
    haunch = lay(((8, -6.4, 4.8), (5, -4.4, 3.6)))
    pic.shade((np.roll(haunch, (0, -1), (0, 1)) > 0) & (haunch <= 0.5) & pic.mask, 0.3)
    coat(haunch, 0.02)
    coat(lay(((5, -2.6, 1.7), (0, -1.7, 1.5), (-3, -1.6, 1.5))), 0.0)       # a hind foot
    tail = lay(((12, -4, 1.7), (9, -1.4, 1.6), (3, -0.9, 1.4), (-2, -1.4, 1.1)))
    pic.shade((np.roll(tail, -1, 0) > 0.4) & pic.mask, 0.34)
    coat(tail, 0.04)
    pic.paint((tail > 0.5) & (x < cx + 1), CREAM.light, 0.7)
    head = lay(((-9.4, -6.6, 4.0), (-5, -4.6, 2.9), (0.4, -3.2, 2.1)))
    pic.shade((lay(((-8.6, -7.4, 5), (-4, -5.2, 3.8), (1.4, -3.8, 2.8))) > 0) & pic.mask, 0.42)
    face = coat(head, -0.08)
    pic.paint(face & (x > cx - 4) & (y > base - 4.6 + 0.12 * (x - cx)),
              tones(light(head) + 0.10, CREAM), 0.85)
    lift = 2.6 if twitch else 0
    ear = lay(((-8.4, -9.4, 1.5), (-8.8, -6.6 - 0.6 * lift, 1.7), (-9.8, -4.4 - lift, 0.9)))
    pic.shade((np.roll(ear, (1, 1), (0, 1)) > 0.4) & face, 0.24)
    coat(ear, 0.15)

    pic.outline(0.45, 0.14)
    for dx, dy in ((1, -4), (2, -4), (2, -3)):                              # nose
        greenery.dot(pic, cx + dx, base + dy, INK)
    for dx, dy in ((-5, -6), (-4, -5.4), (-3, -5.4)):                       # a closed eye
        greenery.dot(pic, cx + dx, base + dy, HOUND.deep)
    return pic.surface()


@cached
def cat(w: int = 1, h: int = 1, variant: int = 0, frame: int = 0) -> pygame.Surface:
    """A tabby with its paws tucked in on a sun-warmed block; only the tip of its tail is awake."""
    pic = Picture(w * T, h * T)
    shape = pic.shape
    cx, base = w * T / 2, h * T - 3
    y, x = grid(shape)
    breath = 0.5 - 0.5 * math.cos(math.tau * frame / 16)
    sway = 1.7 * math.sin(math.tau * frame / 8) if frame >= 8 else 0.0

    # The block: a worn step from some older building
    rough = fractal(shape, 5, "block", variant)
    skew = 1.4 * (noise(shape, (5, 99), "block", variant) - 0.5)
    top, front = base - 12, base - 7
    lid = (np.abs(x - cx) < 13 + skew - 0.24 * (front - y)) & (y > top) & (y <= front)
    face = (np.abs(x - cx) < 13 + skew) & (y > front) & (y < base + 0.6 * np.sin(x))
    grain = speckle(shape, "block", variant, stretch=(1, 2))
    pic.paint(face, tones(light(2 * rough) - 0.24, WARM_STONE, grain, 0.06))
    pic.paint(lid, tones(light(1.4 * rough) + 0.10, WARM_STONE, grain, 0.05))
    pic.shade(face & (distance(shape, [(cx + 6, front), (cx + 4.6, base)]) < 0.6), 0.42)

    def lay(*paths: Path) -> Array:
        field = np.zeros(shape)
        for path in paths:
            field = np.maximum(field, limb(shape, [(cx + px, front + py, r) for px, py, r in path]))
        return field

    def coat(field: Array, dim: float = 0.0) -> Array:
        where = field > 0.5
        stripes = 0.17 * (np.sin(x * 1.75 + 0.5 * np.sin(y * 0.8)) > 0.35)
        grain_ = speckle(shape, "tabby", variant)
        pic.paint(where, tones(0.52 + (light(field) - 0.62) * 1.1 - dim - stripes, TABBY, grain_,
                               0.05))
        return where

    pic.shade((((x - cx - 2) / 12) ** 2 + ((y - front + 0.6) / 3) ** 2 < 1) & pic.mask, 0.42)
    body = lay(((-3, -5.4, 4.6), (3, -5.9 - 0.8 * breath, 5.0), (7, -4.4, 4.2)))
    coat(np.where(body > 0, blur(body, 1), 0))
    pic.shade((body > 0.5) & (y > front - 1.6), 0.25)
    tail = lay(((9.6, -2, 1.5), (11, 1.4, 1.4), (9.6 + 0.5 * sway, 4.6, 1.3),
                (9.4 + sway, 6.6, 1.1)))
    pic.shade((np.roll(tail, (1, 1), (0, 1)) > 0.4) & pic.mask, 0.34)
    coat(tail, 0.04)
    pic.paint((tail > 0.4) & (y > front + 5), DARK.dark)
    hx, hy = cx - 6.4, front - 8.2                  # the head, turned to the sun
    skull = np.maximum(dome(shape, hx, hy, 4.7, 4.0, 4.0), dome(shape, hx, hy + 1.6, 3.6, 2.9, 3.4))
    pic.shade((np.roll(skull, (2, 1), (0, 1)) > 0) & (body > 0.5), 0.34)
    for side in (-1, 1):
        tip = (hx + 3.7 * side, hy - 5.8)
        ear = polygon(shape, [(hx + 0.8 * side, hy - 2.8), tip, (hx + 4.7 * side, hy - 0.8)])
        pic.paint(ear, tones(0.52 - 0.10 * side, TABBY, shape=shape))
        greenery.dot(pic, hx + 3.2 * side, hy - 3.4, (164, 112, 94))
    there = coat(skull, -0.04)
    pic.paint(there & (y > hy + 1) & (np.abs(x - hx) < 2.4), CREAM.light, 0.8)
    pic.paint(lay(((-7.6, -1.2, 1.5), (-4.6, -1.0, 1.5))) > 0.5, tones(0.62, CREAM, shape=shape))
    pic.outline(0.45, 0.16)
    ix, iy = int(hx), int(hy)
    for dx, dy in ((-3, 0), (-2, 1), (1, 1), (2, 0)):       # eyes shut against the light
        greenery.dot(pic, ix + dx, iy + dy, TABBY.deep)
    greenery.dot(pic, ix - 0.5, iy + 2, (176, 104, 94))
    for dx in (-1, 1):                              # the marks on its forehead
        greenery.dot(pic, ix + dx, iy - 3, TABBY.dark)
    return pic.surface()



def small_animal_footprint(w: int, h: int) -> list[Rect]:
    """Something the size of a sleeping dog."""
    return [(4, h * T - 12, w * T - 8, 9)]
