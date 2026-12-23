"""People in a fighting stance, turned to the right, with an arm out for a weapon.

The head is the portrait's, painted at the size of a fighter; the body is drawn with the
same brushes, limb by limb.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

import settings as s
from systems.sprites.brushes import Canvas, Light, Point
from systems.sprites.looks import Look
from systems.sprites.palette import (
    BRONZE, INK, Ramp, ball_light, hair_ramp, ramp, skin_ramp,
)
from systems.sprites.pixel_art import cached, lerp, outline, scale, stamp
from systems.sprites.fighter_hair import beard, mustache
from systems.sprites.fighter_heads import paint_hair_behind, paint_head

SIZE = (32, 34)
_HEAD_ZOOM = 0.27
_LONG_ROBES = ("peplos", "himation")
_ROBE_LENGTH = 3            # how much further down than a tunic they reach
Limb = tuple[Point, ...]


@dataclass(frozen=True)
class _Stance:
    """Where the joints of a pose are, in pixels of the sprite."""

    head: Point                 # top left of the head's canvas
    near_arm: Limb              # shoulder, elbow, hand
    far_arm: Limb
    near_leg: Limb              # hip, knee, ankle
    far_leg: Limb
    torso: Limb                 # outline of chest and belly
    skirt: Limb                 # the cloth below the belt: its two ends, then the hem


_STANCES = {
    "ready": _Stance(
        head=(5.4, 0.6),
        near_arm=((12, 16.6), (12.6, 21), (18.6, 20.6)),
        far_arm=((17.6, 16.4), (21, 19), (22.6, 16.4)),
        near_leg=((16, 25), (19.4, 28), (18.6, 31.6)),
        far_leg=((13, 25), (10.6, 28), (7.4, 31)),
        torso=((11, 16), (14.5, 14.6), (18.6, 15.8), (19, 20), (18, 24), (12, 24), (11, 20)),
        skirt=((11.8, 23), (18.2, 23), (21, 28), (15.5, 29), (9, 28))),
    "strike": _Stance(
        head=(8.4, 1.6),
        near_arm=((15, 17.6), (19.6, 19.4), (24.4, 19.6)),
        far_arm=((19.6, 17), (15, 20.6), (10.4, 19)),
        near_leg=((18, 25.4), (22.8, 27), (23.6, 31.6)),
        far_leg=((14, 25.4), (10.6, 28.6), (6, 31)),
        torso=((13.4, 17), (17, 15.6), (21, 16.8), (21, 21), (19.4, 24.6), (13, 24.6),
               (12.8, 21)),
        skirt=((12.8, 23.6), (19.6, 23.6), (23.4, 27.6), (17, 29.4), (9.4, 28.4))),
}
# Where the weapon's grip goes, in logical pixels of the pose sprite
POSE_HANDS = {"ready": (19, 20), "strike": (24, 19)}


def _folds(center: Point, count: float) -> Light:
    """Cloth that falls in folds from ``center``."""
    def light(x: float, y: float) -> float:
        angle = math.atan2(y + 0.5 - center[1], x + 0.5 - center[0])
        return 0.54 + 0.24 * math.sin(angle * count) - 0.018 * (x - center[0])
    return light


def _limb(canvas: Canvas, colors: Ramp, joints: Limb, width: float, base: float) -> None:
    canvas.lock(colors, joints, width, base=base, shine=0.14, band=0.3, tip=0.72)


def _foot(canvas: Canvas, look: Look, ankle: Point, base: float) -> None:
    """A bare foot, or a sandal with its straps."""
    x, y = ankle
    skin = skin_ramp(look.skin)
    canvas.lock(skin, ((x - 0.8, y + 0.4), (x + 1.4, y + 0.9), (x + 3.6, y + 1.3)), 2.6,
                base=base, shine=0.1, tip=0.6)
    if not look.barefoot:
        sandal = ramp(look.sandal)
        canvas.stroke(sandal.dark, [(x - 1.4, y + 1.7), (x + 3.4, y + 1.7)])
        canvas.stroke(sandal.mid, [(x - 1, y - 1), (x + 1.4, y - 1)])


def _dress(canvas: Canvas, look: Look, stance: _Stance) -> None:
    """Tunic or long robe, belted, with its woven hem; the exomis bares the near side."""
    cloth = ramp(look.tunic)
    hem = ramp(look.trim) if look.trim else ramp(cloth.dark)
    skin = skin_ramp(look.skin)
    left, right, *bottom = stance.skirt
    if look.outfit in _LONG_ROBES:
        bottom = [(x, y + _ROBE_LENGTH) for x, y in bottom]
    torso, skirt = canvas.shape(stance.torso), canvas.shape((left, right, *bottom))
    shoulder, pin = stance.near_arm[0], stance.far_arm[0]
    chest = ball_light((shoulder[0] + 2, shoulder[1] + 1), (7, 8), 0.46, 0.36)
    if look.outfit == "exomis":
        canvas.paint(torso, skin, chest)
        x, y = pin
        belly = stance.torso[-3:]
        strap = canvas.shape(((x - 1.4, y - 1.6), (x + 1.4, y - 1), *stance.torso[3:5], belly[1],
                              (belly[2][0], belly[2][1] + 1.6), (x - 2.4, y + 2.6)))
        canvas.paint(strap, cloth, _folds((x, y - 3), 7))
    else:
        canvas.paint(torso, cloth, _folds((pin[0] - 2, pin[1] - 5), 9))
    canvas.paint(skirt, cloth, _folds(((left[0] + right[0]) / 2, left[1] - 5), 15))
    canvas.stroke(hem.mid, bottom)
    canvas.ribbon(ramp(look.belt), (left, (right[0] - 0.5, right[1])), 1)
    canvas.surf.set_at((int(pin[0]), int(pin[1] - 1)), BRONZE.glow)


_FEATURES = [  # eyes under their brows, nose and mouth, from the head's top left
    "hh..h.",
    "ee..e.",
    "wp..p.",
    "...S..",
    "..mm..",
]
_FEATURES_AT = (6, 7)


def _features(canvas: Canvas, look: Look) -> None:
    """The face, which is only a dozen pixels high here."""
    skin, hair = skin_ramp(look.skin), hair_ramp(look.hair)
    x, y = (round(v) for v in canvas.origin)
    stamp(canvas.surf, _FEATURES,
          {"e": INK, "p": INK, "w": (248, 240, 226), "S": skin.dark, "m": skin.deep,
           "h": hair.light if look.bearded else lerp(skin.dark, hair.dark, 0.5)},
          (x + _FEATURES_AT[0], y + _FEATURES_AT[1]))


@cached
def battle_pose(look: Look, pose: str = "ready", factor: int = s.COMBAT_SCALE) -> pygame.Surface:
    """Kallinos (or anyone) in a fighting stance; ``POSE_HANDS`` is where the weapon goes."""
    stance = _STANCES[pose]
    skin = skin_ramp(look.skin)
    body = Canvas(pygame.Surface(SIZE, pygame.SRCALPHA))
    head = Canvas(body.surf, _HEAD_ZOOM, stance.head)
    paint_hair_behind(head, look)
    _limb(body, skin, stance.far_arm, 3, 0.26)
    _limb(body, skin, stance.far_leg, 3.8, 0.28)
    _foot(body, look, stance.far_leg[-1], 0.28)
    _limb(body, skin, stance.near_leg, 4, 0.48)
    _foot(body, look, stance.near_leg[-1], 0.5)
    _dress(body, look, stance)
    neck = (stance.head[0] + 9, stance.head[1] + 12)
    _limb(body, skin, (neck, (neck[0] - 0.6, neck[1] + 2.4)), 4.4, 0.34)
    hair = paint_head(head, look, (0, 1))
    _features(head, look)
    if look.bearded:
        beard(head, hair_ramp(look.hair))
        mustache(head, hair_ramp(look.hair))
    body.surf.blit(hair, (0, 0))
    _limb(body, skin, stance.near_arm, 3.6, 0.52)
    return scale(outline(body.surf, INK), factor)
