"""People on the map: about 44 px tall in 32×48 frames, 8 directions, standing and walking.

A figure is modelled (see ``mannequin``), not drawn view by view: a skeleton takes a pose of
the walk, clothes are hung on it fold by fold and hair is laid on the skull, all colored by
the person's ``Look``. So whoever has a ``Look`` can walk in every direction, and the light
always comes from the top left. Points are ``(left, front, up)`` from between the feet.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import NamedTuple

import numpy as np
import pygame

from systems.sprites.looks import Look
from systems.sprites.mannequin import FACINGS, Half, Mannequin, Mark, Spot
from systems.sprites.paint import Picture, mix
from systems.sprites.palette import BRONZE, FOLIAGE, LINEN, ramp
from systems.sprites.people_tones import cloth_tones, hair_tones, skin_tones
from systems.sprites.pixel_art import Color, cached, lerp

DIRECTIONS = tuple(FACINGS)
SIZE = (32, 48)
WALK_FRAMES = 6         # one step with each leg; frame 0 is standing, 1-6 are the walk

_HEAD = 34.4            # height of the middle of the head
_SHOULDER = 25.0
_WAIST = 18.6
_HIP = 15.6
_STRIDE = 5.2           # how far a foot reaches to the front and back
_EYE = (46, 26, 30)
_LONG, _LONG_REACH = ("peplos", "himation"), 0.74
_FACE_LIFT = 0.13        # faces catch a little more light, so they read from afar
_CONTOUR = (56, 30, 26)
_OLIVE_WOOD = (186, 156, 108)
_STAFF = 25.5            # how tall a walking staff is: below the face
_SHADOW = (26, 20, 40)
_SHADOW_REACH = (0.68, -0.36)       # where a px of height throws its shadow, as in ``terrain``


class _Pose(NamedTuple):
    """Where the joints are in one frame."""

    knees: tuple[Spot, Spot]        # left, right
    ankles: tuple[Spot, Spot]
    elbows: tuple[Spot, Spot]
    hands: tuple[Spot, Spot]
    rise: float                     # the body goes up when the legs pass each other
    sway: float                     # -1 to 1, what hangs loosely follows


def _pose(frame: int, reach: float = 1.0) -> _Pose:
    """Standing (0) or a phase of the walk (1-6): heel down, over the leg, push off.

    ``reach`` below 1 makes the calmer steps of people in long clothes.
    """
    if frame == 0:
        return _Pose(((2.6, 0.6, 9), (-2.7, 0.9, 9)), ((2.8, -0.4, 1.8), (-2.9, 0.2, 1.8)),
                     ((7.4, -0.6, 19.6), (-7.4, -0.6, 19.6)),
                     ((7.3, 1.0, 14.6), (-7.3, 1.2, 14.6)), 0, 0)
    phase = (frame - 1) / WALK_FRAMES
    rise = 1 if (frame - 1) % 3 == 1 else 0
    knees, ankles, elbows, hands = [], [], [], []
    for side, offset in ((1, 0.0), (-1, 0.5)):
        step = (phase + offset) % 1
        if step < 0.5:                                  # on the ground, going back
            front, lift = _STRIDE * reach * (1 - 4 * step), 0.0
        else:                                           # through the air, to the front
            swing = (step - 0.5) * 2
            front = _STRIDE * reach * (2 * swing * swing * (3 - 2 * swing) - 1)
            lift = 3.4 * reach * math.sin(math.pi * swing) + (1.2 if swing < 0.34 else 0)
        ankle = (side * 2.2, front, 1.8 + lift)
        hip = _HIP + rise - 0.6
        # The knee bends forward as far as the leg is long
        half, leg = 7.2, min(14.2, math.hypot(front, hip - ankle[2]))
        bend = math.sqrt(max(0.0, half * half - leg * leg / 4))
        along = math.atan2(front, hip - ankle[2])
        knees.append((side * 2.4, front / 2 + bend * math.cos(along),
                      (hip + ankle[2]) / 2 + bend * math.sin(along)))
        ankles.append(ankle)
        arm = -reach ** 2 * math.cos(2 * math.pi * step)    # against the leg on its side
        elbows.append((side * 7.3, -0.6 + 1.7 * arm, 19.8 + rise))
        hands.append((side * 6.8, 0.8 + 4.4 * arm, 15.2 + rise + 0.9 * abs(arm)))
    sway = math.cos(2 * math.pi * phase)
    return _Pose(tuple(knees), tuple(ankles), tuple(elbows), tuple(hands), rise, sway)


# ── Body ─────────────────────────────────────────────────────────────────────

def _legs(model: Mannequin, look: Look, pose: _Pose) -> None:
    for side, knee, ankle in zip((1, -1), pose.knees, pose.ankles):
        l, f, u = ankle
        model.limb("skin", [(side * 2.2, 0, _HIP + pose.rise, 2.5), (*knee, 1.75),
                            (l, f, u, 1.25)])
        toe = max(0.9, u - 1.0 - (0.9 if u > 2.4 and f < 0 else 0))
        toes = (l + side * 0.5, f + 2.7)
        model.limb("skin", [(l, f - 0.7, u - 0.6, 1.3), (*toes, toe + 0.1, 1.3)])
        if not look.barefoot:
            model.limb("sandal", [(l, f - 0.9, u - 1.3, 1.5), (*toes, toe - 0.7, 1.6)])
            model.bead("sandal", (l + side * 0.2, f + 1.3, (u + toe) / 2 + 0.2), (1.7, 0.7, 1.7))
            model.bead("sandal", (l, f, u + 1.7), (1.7, 1.7, 0.7))


def _arms(model: Mannequin, pose: _Pose, sleeve: str | None, sides: tuple[int, ...]) -> None:
    for index, side in ((0, 1), (1, -1)):
        if side not in sides:
            continue
        elbow, hand = pose.elbows[index], pose.hands[index]
        shoulder = (side * 5.9, -0.2, _SHOULDER - 0.9 + pose.rise, 2.0)
        model.limb("skin", [shoulder, (*elbow, 1.6), (*hand, 1.35)])
        model.bead("skin", (hand[0], hand[1] + 0.3, hand[2] - 0.9), (1.2, 1.4, 1.6))
        if sleeve:
            half = tuple((a + b) / 2 for a, b in zip(shoulder[:3], elbow))
            model.limb(sleeve, [(*shoulder[:3], 2.1), (*half, 2.0)])


def _head(model: Mannequin, look: Look, rise: float) -> None:
    """Skull, jaw, ears and nose; brows, eyes and mouth as single pixels."""
    z = _HEAD + rise
    model.limb("skin", [(0, -0.6, _SHOULDER + rise, 2.6), (0, 0.2, z - 5, 2.4)], lift=-0.12)
    model.bead("skin", (0, 0, z), (6.4, 6.6, 6.9), _FACE_LIFT)
    model.bead("skin", (0, 1.5, z - 3.4), (4.9, 4.9, 3.9), _FACE_LIFT)
    model.bead("skin", (0, 6.9, z - 1.3), (1.0, 1.7, 1.9), _FACE_LIFT + 0.08)
    for side in (1, -1):
        model.bead("skin", (side * 6.4, -0.6, z - 1.2), (1.1, 1.5, 2.0))
        model.marks.append(Mark((side * 2.5, 5.7, z - 0.2), _EYE, (1, 2), 2))
        brow = "wool" if look.bearded else "brow"
        model.marks.append(Mark((side * 2.5, 5.9, z + 2.0), _inks(look)[brow], (1, 1), 2))
    if not look.bearded:
        model.marks.append(Mark((0.5, 6.0, z - 4.2), _inks(look)["mouth"], (1, 1)))


# ── Clothes ──────────────────────────────────────────────────────────────────

def _torso(model: Mannequin, material: str, rise: float, grow: float = 0.0,
           keep: tuple[Half, ...] = ()) -> None:
    model.bead(material, (0, -0.1, _SHOULDER - 2.6 + rise),
               (5.6 + grow, 3.4 + grow, 3.6 + grow), keep=keep)
    model.bead(material, (0, 0, _WAIST + 1.4 + rise), (4.5 + grow, 3.1 + grow, 4.6 + grow),
               keep=keep)


def _skirt(model: Mannequin, material: str, pose: _Pose, top: float, bottom: float,
           flare: float, folds: int = 11, hem: str | None = None) -> None:
    """Cloth from the waist down, fold by fold; it goes with the knees."""
    top += pose.rise
    for i in range(folds):
        angle = 2 * math.pi * (i + 0.5) / folds
        l, f = math.sin(angle), math.cos(angle)
        weight = 0.5 + 0.5 * max(-1, min(1, l * 2.2))
        pushed = pose.knees[0][1] * weight + pose.knees[1][1] * (1 - weight)
        low = 1 - min(1, max(0, (bottom - 2) / 10))         # a long hem follows the feet
        feet = pose.ankles[0][1] * weight + pose.ankles[1][1] * (1 - weight)
        ahead = (pushed * (1 - low) * 0.72 + feet * low * 0.62)
        if ahead * f < 0:                                   # only pushed from inside
            ahead *= 0.35
        wave = 0.5 * math.sin(i * 2.4) + 0.4 * pose.sway * math.sin(angle)
        start = (l * 4.1, f * 2.7, top, 1.5)
        end = (l * (4.1 + flare), f * (2.7 + flare * 0.8) + ahead, bottom + wave, 1.6)
        lift = 0.09 if i % 2 else -0.09
        model.limb(material, [start, end], lift)
        if hem:
            model.bead(hem, (end[0], end[1], end[2] - 0.9), 1.65, lift)
    model.bead(material, (0, 0, top - 2), (4.4, 3.0, 3.4))


def _belt(model: Mannequin, pose: _Pose, material: str) -> None:
    z = _WAIST - 0.2 + pose.rise
    model.bead(material, (0, 0, z), (5.4, 4.0, 4), keep=((0, 0, 1, z - 0.7), (0, 0, -1, -z - 0.6)))


def _pouch(model: Mannequin, material: str, pose: _Pose) -> None:
    """The cloth pulled up over the belt hangs down over it again (the kolpos)."""
    z = _WAIST + 1.2 + pose.rise
    for i in range(12):
        angle = 2 * math.pi * (i + 0.5) / 12
        model.bead(material, (math.sin(angle) * 4.3, math.cos(angle) * 3.0, z), (1.6, 1.6, 1.7),
                   0.06 if i % 2 else -0.05)


def _exomis(model: Mannequin, look: Look, pose: _Pose) -> None:
    """The short tunic of people who work: pinned on the left shoulder only."""
    rise = pose.rise
    _torso(model, "skin", rise)
    slope = (0.6, 0.0, -0.8)
    off = slope[2] * (_SHOULDER - 2.2 + rise) + slope[0] * -0.4
    _torso(model, "cloth", rise, 0.45, ((*slope, off),))
    model.limb("cloth", [(5.0, 0, _SHOULDER + 0.4 + rise, 1.8),
                         (1.5, 2.6, _WAIST + 3 + rise, 1.5)], 0.08)
    _skirt(model, "cloth", pose, _WAIST - 1, 11.6, 1.9, hem="hem")
    model.bead("belt", (0, 0, _WAIST - 0.4 + rise), (5.7, 4.3, 5),
               keep=((0, 0, 1, _WAIST - 1.5 + rise), (0, 0, -1, -_WAIST - 0.5 - rise)))
    model.limb("belt", [(1.4, 4.2, _WAIST - 0.6 + rise, 1.0),       # its end hangs down
                        (1.9, 4.9, _WAIST - 4 + rise, 0.7)])
    _arms(model, pose, None, (1, -1))
    model.marks.append(Mark((4.5, 2.4, _SHOULDER + 0.4 + rise), BRONZE.glow))


def _chiton(model: Mannequin, look: Look, pose: _Pose) -> None:
    """A tunic pinned on both shoulders, belted, down to the knee."""
    _torso(model, "cloth", pose.rise, 0.5)
    for side in (1, -1):
        model.limb("cloth", [(side * 5.2, 0, _SHOULDER - 0.2 + pose.rise, 1.9),
                             (side * 2.2, 2.4, _WAIST + 2.4 + pose.rise, 1.4)], 0.07)
        model.marks.append(Mark((side * 4.5, 2.4, _SHOULDER + pose.rise), BRONZE.glow))
    _skirt(model, "cloth", pose, _WAIST - 1, 10.2, 1.3, hem="hem")
    _belt(model, pose, "belt")
    _pouch(model, "cloth", pose)
    _arms(model, pose, "cloth", (1, -1))


def _with_staff(model: Mannequin, pose: _Pose) -> _Pose:
    """A walking staff in the right hand; it is set down in front with the left foot."""
    ahead = pose.hands[1][1] * 0.6
    hand = (-9.2, 4.6 + ahead, 21.0 + pose.rise)
    top = (-9.0, 4.4 + ahead * 0.8, _STAFF + pose.rise)
    model.limb("staff", [(-10.2, 5.6 + ahead * 1.7, 1.6 + 0.5 * pose.rise, 0.85),
                         (*hand, 0.85), (*top, 1.0)], 0.12)
    model.bead("staff", top, (1.5, 1.7, 1.4), 0.2)
    return pose._replace(elbows=(pose.elbows[0], (-7.8, 0.6 + ahead * 0.4, 19.6 + pose.rise)),
                         hands=(pose.hands[0], hand))


def _peplos(model: Mannequin, look: Look, pose: _Pose) -> None:
    """A woman's heavy dress to the feet; its upper edge is folded over to the hip."""
    _torso(model, "cloth", pose.rise, 0.4)
    _skirt(model, "cloth", pose, _WAIST - 1, 2.6, 2.3, hem="hem")
    still = pose._replace(knees=((0, 0, 0),) * 2, ankles=((0, 0, 0),) * 2)
    _skirt(model, "cloth", still, _WAIST - 1, 13.4, 1.5, 9, hem="hem")
    _belt(model, pose, "belt")
    _pouch(model, "cloth", pose)
    for side in (1, -1):
        model.limb("cloth", [(side * 4.8, 0, _SHOULDER + pose.rise, 1.8),
                             (side * 2.4, 2.6, _WAIST + 3 + pose.rise, 1.5)], 0.06)
        model.marks.append(Mark((side * 4.5, 2.4, _SHOULDER + 0.2 + pose.rise), BRONZE.glow))
    _arms(model, pose, None, (1, -1))


def _himation(model: Mannequin, look: Look, pose: _Pose) -> None:
    """A wide mantle over a long white chiton: over the left shoulder, round the body."""
    rise = pose.rise
    _torso(model, "linen", rise, 0.3)
    _skirt(model, "linen", pose, _WAIST - 1, 2.6, 2.2)
    _skirt(model, "cloth", pose, _WAIST + 0.4, 6.2, 3.0, hem="hem")
    slope = (0.6, 0.0, -0.8)
    off = slope[2] * (_SHOULDER - 1.2 + rise) + slope[0] * -0.6
    _torso(model, "cloth", rise, 1.0, ((*slope, off),))
    for f in (1, -1):               # the roll of cloth across chest and back, and its border
        model.limb("cloth", [(5.4, f * 1.0, _SHOULDER + 0.8 + rise, 2.1),
                             (0.6, f * 3.6, _WAIST + 3.4 + rise, 1.8),
                             (-4.4, f * 2.4, _WAIST - 1.2 + rise, 1.8)], 0.08)
        model.limb("hem", [(3.6, f * 2.2, _SHOULDER + 1.0 + rise, 1.7),
                           (-0.6, f * 4.2, _WAIST + 4.4 + rise, 1.7),
                           (-5.2, f * 2.8, _WAIST - 0.4 + rise, 1.6)])
    if look.staff:
        pose = _with_staff(model, pose)
    _arms(model, pose, "linen", (-1,))
    # The left arm is wrapped; the end of the mantle hangs from it
    elbow, hand = pose.elbows[0], (5.6, 3.6, 18.4 + rise)
    model.limb("cloth", [(5.8, 0, _SHOULDER - 0.6 + rise, 2.6), (elbow[0], 0.4, elbow[2], 2.3),
                         (*hand, 1.9)])
    model.bead("skin", (hand[0] - 0.6, hand[1] + 1.4, hand[2]), 1.4)
    for i in range(3):
        model.limb("cloth", [(6.2 + i * 0.7, 2.6 - i * 1.6, 18 + rise, 1.5),
                             (6.6 + i * 0.7, 2.4 - i * 1.7, 9.0 + i, 1.4)], 0.08 * (i % 2))


GARMENTS: dict[str, Callable[[Mannequin, Look, _Pose], None]] = {
    "chiton": _chiton, "exomis": _exomis, "peplos": _peplos, "himation": _himation,
}


# ── Hair ─────────────────────────────────────────────────────────────────────
# The hairline runs from the forehead down to the nape

_PART = (0.0, -0.56, 0.83)
_BAND = (0.0, -0.3, 0.954)      # a band is tied less steeply


def _above(front: float, up: float, z: float, slope: Spot = _PART) -> Half:
    """What lies above the hairline through a point of the forehead (from the head's middle)."""
    return (*slope, slope[1] * front + slope[2] * (z + up))


def _below(front: float, up: float, z: float, slope: Spot = _PART) -> Half:
    a, b, c, off = _above(front, up, z, slope)
    return (-a, -b, -c, -off)


def _cap(model: Mannequin, z: float, grow: float, front: float = 6.2, up: float = 3.0) -> None:
    model.bead("hair", (0, -0.7, z + 0.9), (6.6 + grow, 6.6 + grow, 6.7 + grow),
               keep=(_above(front, up, z),))


def _locks(model: Mannequin, z: float, locks: tuple[tuple[float, ...], ...]) -> None:
    """Lumps of hair at (turn, height) in degrees on the skull, with radius and lift."""
    for turn, height, radius, lift, *out in locks:
        distance = 6.2 + (out[0] if out else 0)
        t, h = math.radians(turn), math.radians(height)
        model.bead("hair", (math.sin(t) * math.cos(h) * distance,
                            -0.7 + math.cos(t) * math.cos(h) * distance,
                            z + 0.9 + math.sin(h) * distance), radius, lift)


def _band(model: Mannequin, z: float, pose: _Pose, knot: bool) -> None:
    model.bead("band", (0, -0.5, z + 0.7), (7.3, 7.6, 7.4),
               keep=(_above(6.4, 2.2, z, _BAND), _below(6.4, 4.3, z, _BAND)))
    if knot:
        for side, drop in ((1.6, 2.0), (-1.2, 3.4)):
            model.limb("band", [(side * 0.3, -7.6, z - 0.4, 1.2),
                                (side + 0.7 * pose.sway, -8.8, z - 0.8 - drop, 0.8)], 0.05 * side)


def _strands(model: Mannequin, z: float, strands: tuple[tuple[float, ...], ...]) -> None:
    """Locks that lie on the skull: from (turn, height) to (turn, height), in degrees."""
    for turn, height, end_turn, end_height, radius, lift in strands:
        points = []
        for share, thick, away in ((0, 0.8, 0.2), (0.45, 1, 0.9), (0.8, 0.72, 0.9), (1, 0.4, 1.4)):
            t = math.radians(turn + (end_turn - turn) * share)
            h = math.radians(height + (end_height - height) * share)
            distance = 6.3 + away
            points.append((math.sin(t) * math.cos(h) * distance,
                           -0.7 + math.cos(t) * math.cos(h) * distance,
                           z + 0.9 + math.sin(h) * distance, radius * thick))
        model.limb("hair", points, lift)


def _tips(model: Mannequin, z: float, tips: tuple[tuple[float, ...], ...]) -> None:
    """Pointed tufts that stand off from the skull at (turn, height), bent by (turn, height)."""
    for turn, height, long, bend_turn, bend_height, lift in tips:
        points = []
        for share, radius in ((0, 2.3), (0.5, 1.6), (1, 0.55)):
            t = math.radians(turn + bend_turn * share)
            h = math.radians(height + bend_height * share)
            distance = 5.8 + (long + 0.8) * share
            points.append((math.sin(t) * math.cos(h) * distance,
                           -0.7 + math.cos(t) * math.cos(h) * distance,
                           z + 0.9 + math.sin(h) * distance, radius))
        model.limb("hair", points, lift)


def _tousled(model: Mannequin, look: Look, pose: _Pose, z: float) -> None:
    """A thick mop pushed up by the headband, its tufts standing out on all sides."""
    _cap(model, z, 0.5)
    _strands(model, z, (
        (170, 70, 176, -14, 2.4, -0.06), (150, 60, 138, -8, 2.4, 0.05),
        (-150, 60, -148, -12, 2.4, 0.07), (110, 60, 112, 0, 2.4, -0.05),
        (-110, 60, -118, -2, 2.4, 0.05), (90, 60, 84, 8, 2.4, 0.06), (-90, 62, -88, 6, 2.4, -0.04),
        (60, 60, 58, 24, 2.4, -0.05), (-50, 62, -62, 22, 2.4, 0.06), (120, 74, 26, 34, 2.4, 0.03),
        (-120, 78, -34, 32, 2.4, -0.03), (150, 80, -6, 36, 2.4, 0.08)))
    _tips(model, z, (
        (82, 14, 3.4, 10, -16, 0.02), (-84, 10, 3.2, -8, -14, 0.06), (118, -4, 3.0, 8, -14, -0.05),
        (-124, -8, 3.2, -6, -12, 0.05), (160, -14, 2.6, 4, -10, 0.0),
        (-164, -16, 2.4, -8, -10, 0.06),
        (76, 40, 3.2, 14, -8, 0.08), (-70, 38, 3.4, -16, -2, 0.1), (176, 22, 3.4, 6, -10, 0.07),
        (140, 36, 3.2, 10, 0, -0.03), (-142, 34, 3.4, -10, 4, 0.08), (30, 62, 3.0, 24, -4, 0.05),
        (-28, 66, 3.4, -40, 6, 0.1), (178, 62, 3.2, 10, -12, 0.05), (4, 46, 2.2, 30, -6, 0.1),
        (60, 80, 3.6, 40, -14, 0.08), (-90, 76, 3.0, 0, -8, 0.03),
        (-24, 40, 2.0, -24, -10, 0.04), (38, 38, 2.0, 20, -10, -0.02)))
    if look.headband:
        _band(model, z, pose, True)
    # One lock got away
    model.limb("hair", [(-0.4, 6.2, z + 6, 1.6), (-1.4, 7.5, z + 4.2, 1.2),
                        (-0.8, 7.7, z + 2.6, 0.7)], 0.16)


def _short(model: Mannequin, look: Look, pose: _Pose, z: float) -> None:
    """Combed to one side."""
    _cap(model, z, 0.5, up=3.2)
    for i, (turn, height) in enumerate(((-30, 34), (-5, 40), (22, 42), (48, 36), (75, 24),
                                        (-60, 28), (-88, 14), (100, 8))):
        _locks(model, z, ((turn, height, 2.5, 0.05 if i % 2 else -0.04, 0.3),))
    _locks(model, z, ((180, -20, 2.6, 0, 0.2), (150, -14, 2.6, 0.05, 0.2),
                      (-150, -14, 2.6, -0.04, 0.2)))
    if look.headband:
        _band(model, z, pose, True)


def _curly(model: Mannequin, look: Look, pose: _Pose, z: float) -> None:
    """Curls all over, wider than the face."""
    _cap(model, z, 0.6)
    for row, (height, count) in enumerate(((-24, 9), (0, 12), (24, 12), (48, 9), (72, 5))):
        for i in range(count):
            turn = 360 * (i + 0.5 * (row % 2)) / count
            front = abs((turn + 180) % 360 - 180)
            if (height < 0 and front < 105) or (height < 20 and front < 62):
                continue
            _locks(model, z, ((turn, height, 2.1, 0.1 if (i + row) % 2 else -0.06, 1.3),))
    if look.headband:
        _band(model, z, pose, True)


def _bun(model: Mannequin, look: Look, pose: _Pose, z: float) -> None:
    """Parted in the middle, swept up and back into a knot."""
    _cap(model, z, 0.5, up=4.8)
    for side in (1, -1):
        model.limb("hair", [(side * 1.2, 5.6, z + 5.2, 1.5), (side * 4.4, 4.8, z + 3.2, 1.7),
                            (side * 6.4, 2.0, z + 0.4, 1.8), (side * 6.4, -1.6, z - 0.6, 1.9),
                            (side * 4.6, -5.4, z + 1.0, 2.0)], 0.06 * side)
        model.limb("hair", [(side * 5.6, -3.4, z - 2.6, 2.0), (side * 2, -6, z - 2.6, 2.2)])
        model.limb("hair", [(side * 1.4, 3, z + 7, 1.6), (side * 4.2, -1, z + 5.4, 1.8),
                            (side * 3, -5.4, z + 3.6, 1.8)], -0.05 * side)
    model.bead("hair", (0, -7.4, z + 4.2), (3.4, 3.2, 3.2), 0.04)
    model.bead("hair", (0.6, -8.6, z + 5.0), (2.0, 2.0, 1.8), 0.12)
    if look.headband:
        slope = (0.0, 0.5, 0.87)
        off = slope[1] * 1.0 + slope[2] * (z + 7.4)
        model.bead("band", (0, -0.7, z + 0.9), (7.4, 7.4, 7.5),
                   keep=((0, 0.97, 0.24, 0.24 * (z + 7) - 0.6), (0, -0.97, -0.24,
                                                               -0.24 * (z + 7) - 1.0)))


def _elder(model: Mannequin, look: Look, pose: _Pose, z: float) -> None:
    """A bald crown; long white hair at the sides and the back."""
    for side in (1, -1):
        model.limb("hair", [(side * 6.3, 0.2, z + 1.8, 1.4), (side * 6.6, -2.2, z - 1.0, 2.0),
                            (side * 5.4, -4.0, z - 5.0, 1.8)], 0.05 * side - 0.06)
    for i, turn in enumerate((110, 135, 160, 185, 210, 235, 250)):
        t = math.radians(turn)
        model.limb("hair", [(math.sin(t) * 6.4, math.cos(t) * 6.4, z + 1.8, 1.9),
                            (math.sin(t) * 6.6, math.cos(t) * 6.6 - 0.3, z - 2.4, 2.2),
                            (math.sin(t) * 5.0, math.cos(t) * 5.4 - 0.4, z - 6.8, 1.7)],
                   0.07 if i % 2 else -0.05)


HAIR: dict[str, Callable[[Mannequin, Look, _Pose, float], None]] = {
    "short": _short, "tousled": _tousled, "curly": _curly, "elder": _elder, "bun": _bun,
}
HAIR_STYLES = tuple(HAIR)


def _wreath(model: Mannequin, z: float) -> None:
    """Laurel leaves around the head, pointing to the forehead."""
    for i in range(18):
        turn = 2 * math.pi * i / 18
        l, f = math.sin(turn) * 6.9, math.cos(turn) * 7.0
        model.bead("leaf", (l, f, z + 3.2 + 0.18 * f + (0.7 if i % 2 else -0.4)),
                   (1.5, 1.5, 1.0), 0.12 if i % 2 else -0.08)


def _beard(model: Mannequin, z: float) -> None:
    """A long beard over the chest, moustache and all; the cheeks stay bare."""
    for l, f, u, r, lift in ((0, 4.8, -5.2, 3.2, 0.06), (2.8, 3.9, -5.0, 2.5, 0.04),
                             (-2.8, 3.9, -5.0, 2.5, 0.1), (1.3, 5.2, -7.6, 2.7, 0.02),
                             (-1.3, 5.2, -7.8, 2.7, 0.1), (0, 5.6, -10.4, 2.0, 0.04),
                             (0.3, 5.8, -12.4, 1.1, 0.04), (5.0, 1.8, -3.6, 1.7, -0.02),
                             (-5.0, 1.8, -3.6, 1.7, 0.04)):
        model.bead("hair", (l, f, z + u), r, lift)
    for side in (1, -1):
        model.limb("hair", [(side * 0.4, 7.2, z - 3.5, 1.0), (side * 3.0, 6.0, z - 4.9, 0.9)],
                   0.2)


# ── The whole person ─────────────────────────────────────────────────────────

@cached
def _inks(look: Look) -> dict[str, Color]:
    skin, hair = skin_tones(look.skin), hair_tones(look.hair)
    return {"brow": lerp(hair.dark, skin.shade, 0.35), "wool": hair.tip, "mouth": skin.shade}


@cached
def _ramps(look: Look) -> dict[str, tuple[Color, ...]]:
    """The tones of every material on this person, dark to light."""
    skin, hair = skin_tones(look.skin), hair_tones(look.hair)
    trim = cloth_tones(look.trim) if look.trim else cloth_tones(cloth_tones(look.tunic).dark)
    return {
        "skin": (skin.deep, skin.shade, skin.half, skin.mid, skin.light, skin.glow),
        "hair": (hair.gap, hair.dark, hair.mid, hair.light, hair.shine),
        "cloth": cloth_tones(look.tunic), "hem": trim, "linen": LINEN,
        "belt": ramp(look.belt), "sandal": ramp(look.sandal), "leaf": FOLIAGE[:4],
        "staff": ramp(_OLIVE_WOOD),
        "band": cloth_tones(look.headband or look.hair)[:4],
    }


@cached
def character(look: Look, direction: str = "down", frame: int = 0) -> pygame.Surface:
    """A person facing ``direction``: standing (frame 0) or walking (1 to ``WALK_FRAMES``)."""
    pose = _pose(frame, _LONG_REACH if look.outfit in _LONG else 1.0)
    z = _HEAD + pose.rise
    model = Mannequin()
    _legs(model, look, pose)
    GARMENTS[look.outfit](model, look, pose)
    _head(model, look, pose.rise)
    HAIR[look.hair_style](model, look, pose, z)
    if look.bearded:
        _beard(model, z)
    if look.wreath:
        _wreath(model, z)
    pic = model.render(direction, SIZE, _ramps(look))
    _contour(pic)
    return pic.surface()


def _contour(pic: Picture) -> None:
    """A dark brown line that lifts the figure off the ground, thin where the light comes from.

    On the right and below it runs around the figure; to the left and above the figure's own
    rim is darkened instead, and at the top left the line is almost open.
    """
    solid = np.pad(pic.mask, 1)
    inside = solid[1:-1, 1:-1]
    above, before = solid[:-2, 1:-1], solid[1:-1, :-2]
    for rim, amount in ((inside & ~before, 0.5), (inside & before & ~above, 0.3),
                        (inside & ~before & ~above, 0.0)):
        pic.shade(rim, amount, _CONTOUR)
    beside = np.pad(pic.color, ((1, 0), (1, 0), (0, 0)))
    for around, color in ((~inside & before, beside[1:, :-1]), (~inside & above, beside[:-1, 1:])):
        pic.paint(around, mix(color, _CONTOUR, 0.82))


@cached
def character_shadow(height: int = 26) -> pygame.Surface:
    """What lies on the ground around somebody's feet, which are in the middle of it.

    A firm small spot where they stand, and the soft beginning of the shadow that something
    ``height`` px tall throws to the right and behind, like everything else on the map.
    """
    reach = [round(height * share) for share in _SHADOW_REACH]
    wide, high = 11 + abs(reach[0]) + 4, 4 + abs(reach[1]) + 3
    x, y = np.meshgrid(np.arange(2 * wide) + 0.5 - wide, np.arange(2 * high) + 0.5 - high)
    depth = np.clip(1.5 - np.hypot(x / 7.5, y / 2.9), 0, 1) * 0.6
    for rise in range(1, height):
        share = rise / height
        at = np.hypot((x - rise * _SHADOW_REACH[0]) / (6.5 - 2 * share),
                      (y - rise * _SHADOW_REACH[1]) / 2.6)
        depth = np.maximum(depth, np.clip(1.6 - at, 0, 1) * 0.4 * (1 - share * 0.7))
    depth = np.round(depth * 10) / 10                   # soft in steps, like the ground's
    pixels = np.dstack((*(np.full(x.shape, tone) for tone in _SHADOW), depth * 255))
    return pygame.image.frombytes(pixels.astype(np.uint8).tobytes(), (2 * wide, 2 * high), "RGBA")
