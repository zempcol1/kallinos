"""Kallinos in a fight: about 170 px tall, seen half from behind, turned towards the enemy.

He is drawn part by part from the back to the front, every part as a rounded form that
takes the light of the map in a few flat tones. A :class:`_Stance` says where his joints
are; everything else (muscles, folds, hair, the weapon in his fists) hangs on them. Points
are ``(x, up)`` in px from the middle between his feet.

His face is small and in profile, on purpose: it looks at the enemy, not at the player.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
import pygame

from systems.sprites.foliage import Leaves
from systems.sprites.looks import Look
from systems.sprites.modelling import Model, Space, Spot, between
from systems.sprites.paint import (
    Array, Picture, blur, distance, dome, fractal, grid, light, mix, noise, tones,
)
from systems.sprites.palette import BRONZE, Ramp
from systems.sprites.people_tones import cloth_tones, contour, hair_tones, skin_tones
from systems.sprites.pixel_art import Color, cached
from systems.sprites.trees import OLIVE_BARK, OLIVE_LEAF, OLIVE_SILVER

_SPACE = Space(360, 212)        # the soles are in the middle of the lower edge
_at, _form = _SPACE.at, _SPACE.form
READY, STRIKE, STRUCK = "ready", "strike", "struck"


@dataclass(frozen=True)
class _Stance:
    """The joints of a pose. Near is his right side, far his left."""

    pelvis: Spot
    chest: Spot
    shoulders: tuple[Spot, Spot]            # near, far
    head: Spot
    near_leg: tuple[Spot, Spot, Spot]       # knee, ankle, toes
    far_leg: tuple[Spot, Spot, Spot]
    near_arm: tuple[Spot, Spot]             # elbow, fist
    far_arm: tuple[Spot, Spot]
    weapon: tuple[Spot, float]              # where it is held, and its angle in degrees
    flinch: bool = False                    # eyes squeezed shut, teeth clenched
    nod: float = 0.0                        # how far the head is bent forward, degrees
    sway: float = 0.0                       # what hangs loosely is blown back


_STANCES = {
    READY: _Stance(
        pelvis=(-2, 84), chest=(2, 111), shoulders=((14, 119), (-9, 121)), head=(12, 149),
        near_leg=((25, 48), (17, 10), (37, 3)), far_leg=((-22, 47), (-44, 14), (-28, 3)),
        near_arm=((26, 95), (45, 107)), far_arm=((30, 100), (39, 95)),
        weapon=((42, 101), 62), nod=4),
    STRIKE: _Stance(
        pelvis=(12, 78), chest=(26, 103), shoulders=((38, 110), (17, 113)), head=(45, 137),
        near_leg=((48, 47), (43, 10), (64, 3)), far_leg=((-14, 45), (-46, 14), (-33, 3)),
        near_arm=((60, 100), (82, 97)), far_arm=((-6, 106), (-24, 119)),
        weapon=((82, 97), -9), nod=10, sway=1.0),
    STRUCK: _Stance(
        pelvis=(-8, 81), chest=(-19, 107), shoulders=((-10, 114), (-32, 114)), head=(-20, 143),
        near_leg=((20, 52), (28, 11), (47, 6)), far_leg=((-28, 45), (-38, 10), (-20, 3)),
        near_arm=((10, 96), (29, 107)), far_arm=((10, 97), (26, 95)),
        weapon=((27, 101), 80), nod=-16, sway=-0.6, flinch=True),
}


class _Figure(Model):
    """The picture being painted, with the tones of this person."""

    def __init__(self, look: Look) -> None:
        super().__init__(_SPACE)
        self.look = look
        self.skin, self.cloth = skin_tones(look.skin), cloth_tones(look.tunic)
        self.hair = hair_tones(look.hair)


# ── Body ─────────────────────────────────────────────────────────────────────

def _leg(figure: _Figure, stance: _Stance, near: bool) -> None:
    """Thigh, calf and a bare foot."""
    knee, ankle, toes = stance.near_leg if near else stance.far_leg
    hip = stance.pelvis[0] + (6 if near else -5), stance.pelvis[1] - 3
    calf = between(knee, ankle, 0.34)
    calf = calf[0] - 2.4, calf[1]
    thigh = between(hip, knee, 0.45)
    field = _form(((*hip, 12.5), (*thigh, 10.8), (*knee, 7.4)),
                  ((*knee, 7.2), (*calf, 7.6), (*between(knee, ankle, 0.72), 5), (*ankle, 4.3)))
    field = np.maximum(field, 0.8 * _form(((knee[0] + 2, knee[1] + 1, 6.4),
                                           (knee[0] + 2.5, knee[1] - 2, 6))))
    heel = ankle[0] - 3.5, ankle[1] - 4.5
    ball = between(heel, toes, 0.68)
    foot = _form(((*heel, 4.4), (ball[0] - 3, ball[1] + 1.6, 4.2), (*toes, 2.7)),
                 ((*ankle, 4.4), (*between(ankle, toes, 0.5), 3.4)))
    dim = 0.0 if near else 0.15
    figure.lay(np.maximum(blur(field, 1) * (field > 0), foot), figure.skin, dim=dim)
    y, x = grid(foot.shape)
    for toe in range(3):                                    # only hinted at
        tx, ty = _at(toes[0] - 3.4 + 2.2 * toe, toes[1])
        figure.pic.shade((np.abs(x - tx) < 0.6) & (np.abs(y - ty - 1) < 1.6) & (foot > 0), 0.35,
                         figure.skin.deep)


def _arm(figure: _Figure, shoulder: Spot, elbow: Spot, fist: Spot, dim: float) -> None:
    """A thin boy's arm down to the wrist."""
    upper = between(shoulder, elbow, 0.45)
    fore = between(elbow, fist, 0.3)
    field = _form(((*shoulder, 7.6), (*upper, 6), (*elbow, 4.7)),
                  ((*elbow, 4.9), (*fore, 5.2), (*fist, 3.5)))
    figure.lay(field, figure.skin, dim=dim)


def _fist(figure: _Figure, at: Spot, angle: float, dim: float) -> None:
    """Fingers closed around the weapon, which lies at ``angle``."""
    turn = math.radians(angle)
    along, across = (math.cos(turn), math.sin(turn)), (math.sin(turn), -math.cos(turn))
    figure.lay(_form(((at[0] - 2 * along[0], at[1] - 2 * along[1], 5.6),
                      (at[0] + 2.4 * along[0], at[1] + 2.4 * along[1], 5.2))),
               figure.skin, dim=dim)
    for i in range(3):
        step = -3.4 + 3.2 * i
        x, up = at[0] + step * along[0] + 1.2 * across[0], at[1] + step * along[1] + 1.2 * across[1]
        line = distance(figure.pic.shape, [_at(x, up), _at(x + 4.4 * across[0],
                                                           up + 4.4 * across[1])])
        figure.pic.shade((line < 0.7) & figure.pic.mask, 0.42, figure.skin.deep)


def _torso(figure: _Figure, stance: _Stance) -> Array:
    """A narrow back with its shoulder blade and spine, up to the neck."""
    near, far = stance.shoulders
    waist = between(stance.pelvis, stance.chest, 0.46)
    nape = stance.head[0] - 5, stance.head[1] - 14
    field = _form(((*stance.pelvis, 14.5), (*waist, 14), (*stance.chest, 16.5),
                   (*between(near, far, 0.5), 12)),
                  ((near[0] - 1, near[1], 8.5), (*between(near, far, 0.6), 9.5),
                   (far[0] + 2, far[1] - 2, 8)))
    field = blur(field, 2) * (field > 0)
    neck = _form(((*between(near, far, 0.42), 7.5), (*nape, 6.4),
                  (nape[0] + 3, nape[1] + 6, 6.4)))
    figure.lay(neck, figure.skin, dim=0.12)
    blade = dome(field.shape, *_at(near[0] - 9, near[1] - 12), 9, 12, 4)
    inside = figure.lay(field + blur(blade, 1), figure.skin)
    spine = distance(field.shape, [_at(*between(near, far, 0.72)), _at(waist[0] - 6, waist[1])])
    figure.pic.shade(inside & (spine < 1.2), 0.2, figure.skin.shade)
    return field


def _exomis(figure: _Figure, stance: _Stance, body: Array) -> None:
    """The short undyed tunic, pinned on the far shoulder: the near one is bare."""
    shape = body.shape
    near, far = stance.shoulders
    pin = far[0] + 3, far[1] + 5
    waist = between(stance.pelvis, stance.chest, 0.3)
    armpit = near[0] - 1, near[1] - 21
    y, x = grid(shape)
    (ax, ay), (bx, by) = _at(pin[0] + 5, pin[1] + 2), _at(*armpit)
    below = (bx - ax) * (y - ay) - (by - ay) * (x - ax) > 0
    px, py = _at(*pin)
    angle = np.arctan2(y - py, x - px)
    folds = np.sin(angle * 15 + 2.5 * noise(shape, 24, "drape")) * np.clip(
        np.hypot(x - px, y - py) / 26, 0.25, 1)
    figure.lay(1.03 * body + 1.5 * folds + 1.4, figure.cloth, where=(body > 0.4) & below,
               relief=0.75)
    _skirt(figure, stance, waist)
    belt = _form(((waist[0] - 13.4, waist[1] - 0.6, 2.3), (waist[0], waist[1] - 3.2, 2.5),
                  (waist[0] + 13.6, waist[1] - 1.4, 2.3)))
    figure.lay(belt, _leather(figure.look.belt), relief=0.6, steps=5)
    for i in range(7):                                      # the cloth pulled up falls over it
        aside = -12 + 4.1 * i
        sag = 3.0 + 2.2 * math.sin(i * 2.1) - 0.02 * aside * aside
        figure.lay(_form(((waist[0] + aside * 0.9, waist[1] + 9, 3.2),
                          (waist[0] + aside, waist[1] + 3 - sag * 0.5, 3.6))), figure.cloth,
                   relief=0.7, shadow=0.3 if i % 2 else 0.2, dim=-0.02 + 0.012 * aside / 2)
    figure.lay(_form(((*pin, 2.6), (pin[0] + 0.5, pin[1], 2.6))), BRONZE, shadow=0.2)


def _leather(color: Color) -> tuple[Color, ...]:
    return tuple(tuple(int(c) for c in mix(color, tint, share)) for tint, share in (
        ((30, 14, 20), 0.6), ((30, 14, 20), 0.28), (color, 0), ((240, 190, 130), 0.3),
        ((250, 220, 170), 0.5)))


def _skirt(figure: _Figure, stance: _Stance, waist: Spot) -> None:
    """Cloth below the belt in deep folds, pushed out by the thighs, blown back by a leap."""
    shape = figure.pic.shape
    front, back = stance.near_leg[0], stance.far_leg[0]
    sway = 9 * stance.sway
    hem = waist[1] - 32
    left = min(waist[0] - 15, between(stance.pelvis, back, 0.6)[0] - 10) - max(sway, 0)
    right = max(waist[0] + 15, between(stance.pelvis, front, 0.6)[0] + 9) - min(sway, 0)
    corners = [(waist[0] - 14, waist[1]), (waist[0] + 14, waist[1]), (right - 1, hem + 14),
               (right, hem + 3), (right - 9, hem), (waist[0] + 2 - sway * 0.4, hem + 3),
               (left + 9, hem - 1), (left - 1, hem + 4), (left + 2, hem + 15)]
    inside = _SPACE.outline(corners)
    y, x = grid(shape)
    wx, wy = _at(waist[0], waist[1] + 22)
    turn = (x - wx) / np.maximum(y - wy + 6, 1)             # the same along one fold
    bend = 0.5 * noise(shape, (30, 16), "skirt")
    depth = np.clip((y - _at(*waist)[1]) / 30, 0.15, 1)
    folds = np.sin(turn * 19 + 5 * bend) + 0.5 * np.sin(turn * 37 + 1.3 + 3 * bend)
    round_ = 13 * np.sqrt(np.clip(1 - (turn / 0.95) ** 2, 0, 1))
    ragged = 1.6 * np.sin(turn * 19 + 5 * bend + 1.2)
    inside &= y < _at(0, hem - 1)[1] + 4 + ragged
    figure.lay(round_ + 2.7 * depth * folds, figure.cloth, where=inside, relief=0.8)
    edge = inside & ~np.roll(inside, -3, axis=0)
    figure.pic.shade(edge, 0.22, figure.cloth.deep)


# ── Head ─────────────────────────────────────────────────────────────────────

_PROFILE = ((-15, 3), (-12, 14), (-2, 20), (9, 19), (16, 12), (18, 5), (17.4, 1.5), (18.6, -1.6),
            (21, -4.6), (20.6, -6.4), (17.8, -7.4), (18.2, -9.6), (17.4, -11.4), (17.2, -13.6),
            (14.8, -16.6), (10, -17.6), (3, -15), (-3, -10), (-8, -12), (-13, -6))
# Locks of hair: from (x, up) over (x, up) to the tip (x, up), and their thickness. They are
# swept back to the nape, like those of his portrait
_HAIR_BACK = (
    ((-3, 0), (-8, -9), (-8, -20), 5.5, 0.1), ((-6, 2), (-12, -7), (-17, -21), 6, 0.05),
    ((-8, 6), (-19, -2), (-27, -14), 6, 0.0), ((-10, 10), (-23, 4), (-34, -6), 6, 0.04),
)
# The mop grows together out of these; only the tufts are locks of their own, each different
_MOP = (
    ((-6, 9), (-17, 6), (-23, -2), 7), ((-4, 12), (-19, 12), (-28, 6), 8),
    ((-3, 15), (-18, 19), (-28, 15), 8), ((0, 17), (-13, 25), (-23, 23), 8),
    ((4, 18), (-4, 28), (-15, 29), 8), ((8, 18), (6, 28), (-4, 31), 7.5),
    ((9, 17), (17, 24), (21, 22), 6.5), ((9, 15), (18, 18), (22, 15), 5.5),
)
_TUFTS = (
    ((-9, 11), (-21, 10), (-34, 1), 5.5, 0.05), ((-7, 15), (-22, 18), (-37, 10), 6, -0.02),
    ((-4, 20), (-19, 26), (-35, 21), 6, 0.02), ((4, 21), (-9, 32), (-27, 31), 6.5, -0.05),
    ((11, 20), (5, 32), (-10, 36), 6, 0.0), ((9, 20), (19, 27), (28, 16), 5.5, 0.03),
    ((-1, 16), (-12, 18), (-24, 7), 6, 0.03), ((4, 16), (-3, 24), (-16, 22), 6, -0.03),
    ((9, 15), (13, 21), (20, 15), 5, -0.01),
)
_FRINGE = (((-2, 14), (-7, 13), (-11, 2), 4.2, 0.03), ((5, 14), (3, 12), (-1, 2.5), 4.2, -0.02),
           ((10, 14), (16, 13), (15, 3.5), 4, 0.0))

_HAIR_DIM = 0.15            # no brighter than on the map and in the portrait


def _head(figure: _Figure, stance: _Stance) -> None:
    """The profile, small and calm, under a mop of hair pushed up by the headband."""
    shape = figure.pic.shape
    turn = -math.radians(stance.nod)
    cos, sin = math.cos(turn), math.sin(turn)

    def on(x: float, up: float) -> Spot:
        return stance.head[0] + x * cos - up * sin, stance.head[1] + x * sin + up * cos

    def lock(start: Spot, middle: Spot, tip: Spot, thick: float) -> Array:
        loose = 5 * stance.sway
        points = [on(*start), on(*middle), on(tip[0] - loose, tip[1] - abs(loose) * 0.3)]
        curve = []
        for i in range(7):
            t = i / 6
            a, b = between(points[0], points[1], t), between(points[1], points[2], t)
            curve.append((*between(a, b, t), thick * (1 - t ** 2.2) ** 0.8 + 0.4))
        return _form(curve)

    # Strands run from the crown to the tips, and the mop takes the light as one big shape
    y, x = grid(shape)
    cx, cy = _at(*on(0, 14))
    way = np.arctan2(y - cy, x - cx) + 0.5 * (noise(shape, 26, "curl") - 0.5)
    strands = 0.6 * np.sin(way * 23) + 0.4 * np.sin(way * 41 + 1)
    strands = strands * np.clip(np.hypot(x - cx, y - cy) / 22 - 0.2, 0, 1)
    mop = light(dome(shape, *_at(*on(-2, 14)), 36, 31, 25), 0.8) - 0.66
    grain = 0.75 * mop + 0.09 * strands

    def locks(tufts: Sequence) -> None:
        for *points, thick, dim in tufts:
            figure.lay(lock(*points, thick), figure.hair, relief=0.26, shadow=0.24, steps=8,
                       dim=dim + _HAIR_DIM, texture=grain, rim=0.2)

    if figure.look.headband:
        _knot(figure, on, stance.sway)
    locks(_HAIR_BACK)
    face = _SPACE.outline([on(*spot) for spot in _PROFILE])
    ball = dome(shape, *_at(*on(3, 0)), 25, 27, 22)
    figure.lay(ball, figure.skin, where=face, relief=0.72, shadow=0.45, dim=-0.06)
    _features(figure, on, face, stance.flinch)
    whole = np.max([lock(*one) for one in _MOP], axis=0)
    figure.lay(blur(whole, 1) * (whole > 0), figure.hair, relief=0.3, shadow=0.34, steps=8,
               dim=_HAIR_DIM, texture=grain)
    locks(_TUFTS)
    if figure.look.headband:
        band = distance(shape, [_at(*on(*spot)) for spot in
                                ((-19, 2.4), (-9, 6.2), (4, 9), (12, 9.6), (18.4, 8.4))])
        cloth = cloth_tones(figure.look.headband)
        figure.lay(3.4 - band, cloth, where=(band < 3.2), relief=0.9, steps=5)
    locks(_FRINGE)


def _knot(figure: _Figure, on: Callable[[float, float], Spot], sway: float) -> None:
    """The headband's knot at the back of the head and its two short ends."""
    cloth = cloth_tones(figure.look.headband)
    for tip, drop, dim in ((-35 - 5 * sway, -8 + 9 * sway, 0.12),
                           (-31 - 8 * sway, -17 + 9 * sway, 0)):
        path = [(*on(-18, 2), 2.6), (*on(-26, 1 + drop * 0.3), 3.6), (*on(tip, drop), 1.6)]
        figure.lay(_form(path), cloth, dim=dim, relief=0.6, steps=5)
    figure.lay(_form(((*on(-18.5, 3), 4), (*on(-19, 1.4), 4))), cloth, steps=5)


def _features(figure: _Figure, on: Callable[[float, float], Spot], face: Array,
              flinch: bool) -> None:
    """Ear, brow, one dark eye, a short mouth, a little blood in the cheek."""
    pic, skin = figure.pic, figure.skin
    shape = pic.shape

    def stroke(points: Sequence[Spot], wide: float) -> Array:
        return (distance(shape, [_at(*on(*spot)) for spot in points]) < wide) & face

    cheek = dome(shape, *_at(*on(10, -7.5)), 5, 3.4)
    pic.paint(face & (cheek > 0), (222, 130, 98), 0.3)
    figure.lay(_form(((*on(-3.4, -1), 4.2), (*on(-4, -5), 3.2))), skin, dim=-0.02, shadow=0.3)
    pic.shade(stroke(((-3.4, 0.4), (-2.6, -3), (-4, -5)), 0.9), 0.45, skin.deep)
    dark = (48, 26, 28)
    if flinch:
        pic.paint(stroke(((8.8, 3), (12, 3), (16.6, 0.8)), 1.05), figure.hair.dark)
        pic.paint(stroke(((10.4, 0), (13.4, -1.6), (16, -1.4)), 0.85), dark)
        pic.shade(stroke(((12.6, -11.2), (17.6, -12.6)), 1), 0.75, (110, 30, 32))
    else:
        pic.paint(stroke(((8.6, 4.4), (12, 5.4), (16.4, 4)), 1.05), figure.hair.dark)
        pic.paint(stroke(((13.4, 1.4), (13.3, -2.6)), 1.5), dark)
        pic.paint(stroke(((10.8, 1.6), (15.6, 2)), 0.8), dark)
        x, y = _at(*on(13.9, 0.2))
        pic.color[int(y), int(x)] = (250, 236, 210)
        pic.shade(stroke(((13.8, -11.4), (17.2, -11)), 0.72), 0.62, (120, 34, 34))
    pic.shade(stroke(((17.4, -7.4), (19.4, -7.8)), 0.9), 0.3, skin.deep)


# ── Weapons ──────────────────────────────────────────────────────────────────

def _along(grip: Spot, angle: float) -> Callable[[float, float], Spot]:
    """Points on a weapon: so far from the hand towards its tip, so far to its left."""
    turn = math.radians(angle)
    cos, sin = math.cos(turn), math.sin(turn)
    return lambda far, aside: (grip[0] + far * cos - aside * sin, grip[1] + far * sin + aside * cos)


def _olive_branch(pic: Picture, grip: Spot, angle: float) -> None:
    """The branch that fell from Athena's tree, thick and gnarled."""
    on = _along(grip, angle)
    stem = [(*on(far, aside), r) for far, aside, r in (
        (-21, 1, 5), (-10, -0.6, 4), (4, 0.4, 3.8), (22, -1.6, 4.4), (38, 1, 4.8), (54, 3.6, 4.2),
        (70, 1.4, 3.6), (84, -2.2, 2.6), (92, -2.6, 1.6))]
    twigs = [[(*on(40, 1), 3), (*on(52, -7), 2), (*on(66, -12), 1.2)],
             [(*on(56, 3), 2.6), (*on(66, 11), 1.8), (*on(78, 15), 1)],
             [(*on(26, -1), 2.8), (*on(31, 6), 2.2), (*on(33, 9), 1.8)]]
    wood = _form(stem, *twigs)
    y, x = grid(pic.shape)
    (gx, gy), turn = _at(*grip), math.radians(angle)
    far = (x - gx) * math.cos(turn) - (y - gy) * math.sin(turn)
    aside = (x - gx) * math.sin(turn) + (y - gy) * math.cos(turn)
    fibre = fractal((160, 240), (3, 16), "branch")[np.clip(aside + 80, 0, 159).astype(int),
                                                   np.clip(far + 60, 0, 239).astype(int)]
    part = Picture(*pic.shape[::-1])
    bright = 0.5 + (light(wood + 1.7 * fibre, 0.8) - 0.64) * 1.2
    part.paint(wood > 0.6, tones(bright, OLIVE_BARK, steps=8))
    part.outline(0.4, 0.08)
    pic.stamp(part, 0, 0)


def _olive_leaves(pic: Picture, grip: Spot, angle: float) -> None:
    """Silver leaves in pairs along the twigs, and a few ripe olives."""
    on = _along(grip, angle)
    layer = Leaves(pic.shape, "olive branch")
    dice = layer.rng
    for start, end, pairs in (((30, 7), (36, 13), 2), ((50, -6), (69, -14), 5),
                              ((60, 6), (82, 17), 5), ((74, 1), (95, -3), 5)):
        for i in range(2 * pairs + 1):
            x, y = _at(*on(*between(start, end, i / (2 * pairs))))
            lean = 0.0 if i == 2 * pairs else (0.75 if i % 2 else -0.75) + dice.normal(0, 0.16)
            way = math.atan2(end[1] - start[1], end[0] - start[0])
            layer.put("oval", 13.5, np.array([x]), np.array([y]),
                      np.array([lean - way - math.radians(angle)]),
                      np.array([0.66 + 0.2 * (lean < 0) + dice.normal(0, 0.06)]),
                      np.array([0.9 if i % 3 else 0.2]))
    layer.onto(pic, OLIVE_LEAF, OLIVE_SILVER, shade=0.3)
    for spot in ((62, 8), (57, -10), (67, 13)):
        x, y = _at(*on(*spot))
        fruit = dome(pic.shape, x, y, 3, 3.6, 3)
        pic.paint(fruit > 0.4, tones(light(fruit), _OLIVE))


_OLIVE = Ramp((40, 28, 46), (62, 42, 66), (92, 66, 88), (132, 106, 124), (196, 176, 186))


class _Weapon(NamedTuple):
    """How a weapon is painted: what the fists close around, then what is light and loose."""

    body: Callable[[Picture, Spot, float], None]
    trim: Callable[[Picture, Spot, float], None] | None = None


WEAPONS = {"olive_branch": _Weapon(_olive_branch, _olive_leaves)}


@cached
def battle_pose(look: Look, pose: str = READY, weapon: str | None = None) -> pygame.Surface:
    """Kallinos in one of his poses with the weapon (an item id) in his fists.

    His feet stand in the middle of the sprite's lower edge.
    """
    stance = _STANCES[pose]
    figure = _Figure(look)
    (near, far), (held, angle) = stance.shoulders, stance.weapon
    both_hands = math.dist(stance.far_arm[1], held) < 16
    _leg(figure, stance, near=False)
    if not both_hands:
        _arm(figure, far, *stance.far_arm, dim=0.14)
        _fist(figure, stance.far_arm[1], 80, 0.12)
    _leg(figure, stance, near=True)
    if both_hands:
        _arm(figure, (near[0] + 4, near[1] - 8), *stance.far_arm, dim=0.16)
    body = _torso(figure, stance)
    _exomis(figure, stance, body)
    _head(figure, stance)
    armed = WEAPONS.get(weapon)
    if armed:
        armed.body(figure.pic, held, angle)
    if both_hands:
        _fist(figure, stance.far_arm[1], angle, 0.1)
    _arm(figure, near, *stance.near_arm, dim=0.0)
    _fist(figure, stance.near_arm[1], angle, 0.0)
    contour(figure.pic)
    if armed and armed.trim:
        armed.trim(figure.pic, held, angle)
    return figure.pic.surface()
