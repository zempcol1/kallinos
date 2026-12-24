"""Vátrachos: a marsh frog the size of a calf. A very big frog, not a monster.

He sits half turned towards Kallinos, who stands in front of him to the left. The far
limbs come first, then the body, the folded hind leg, and last the head, which is all
that moves while he waits: his throat breathes, now and then he blinks. To leap he
squats and stretches, on a short hop his legs stay half bent. His tongue is painted over
the finished frog, on a wider canvas.
"""

from __future__ import annotations

import functools
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import pygame

from systems.sprites.modelling import Model, Space, Spot, between
from systems.sprites.paint import (
    Array, Picture, blur, distance, dome, fractal, grid, light, noise, rng,
)
from systems.sprites.palette import Ramp
from systems.sprites.people_tones import contour
from systems.sprites.pixel_art import cached

_SPACE = Space(300, 136)            # wide enough for a leap
_LASH = Space(560, 136)             # and for his tongue
_at, _form = _SPACE.at, _SPACE.form
_JOINT = (-8, 50)                   # where the head is hinged: the corner of the mouth

_BACK = Ramp((38, 38, 36), (62, 64, 42), (98, 102, 54), (142, 142, 72), (192, 184, 106))
_BELLY = Ramp((110, 96, 74), (154, 138, 98), (196, 180, 130), (224, 212, 164), (242, 234, 198))
_AMBER = Ramp((104, 48, 26), (164, 84, 26), (222, 146, 40), (246, 194, 78), (255, 234, 160))
_GULLET = Ramp((62, 20, 32), (92, 30, 42), (128, 46, 54), (160, 70, 70), (190, 100, 92))
_TONGUE = Ramp((128, 46, 58), (170, 68, 74), (208, 102, 100), (232, 142, 130), (248, 190, 170))
_BLOTCH = (58, 46, 36)
_WET = (232, 240, 208)
_FALLEN = (34, 30, 38)
_DARK = (26, 20, 22)


@dataclass(frozen=True)
class Frog:
    """How he holds himself."""

    puff: float = 0.0               # 0-1, how full the throat is
    swell: float = 0.0              # 0-1, how far the whole body is blown up
    sink: float = 0.0               # px the body is pressed down to the ground
    head: Spot = (0.0, 0.0)         # the head is moved by this
    tilt: float = 0.0               # degrees the snout is lifted
    reach: float = 0.0              # the body leans forward by this many px
    eyes: str = "open"              # open, shut, squeezed
    mouth: str = "closed"           # closed, gaping, wide, grimace
    tongue: Spot | None = None      # where the tip of the tongue is
    leaping: bool = False           # stretched out in the air
    gathered: bool = False          # ...with his legs half drawn in: a short hop


@functools.cache
def _pattern(name: str, cell: tuple[int, int], tall: int = 0) -> Array:
    """A texture of his skin; every pose uses the same one."""
    height, width = _SPACE.shape
    return fractal((height + tall, width), cell, name, octaves=2)


@functools.cache
def _bumps(spots: int, box: tuple[float, float, float, float], name: str) -> Array:
    """Small round warts in a box (left, low, right, high)."""
    dice, bumps = rng(name), np.zeros(_SPACE.shape)
    left, low, right, high = box
    for _ in range(spots):
        size = dice.uniform(1.6, 3.4)
        x, y = _at(dice.uniform(left, right), dice.uniform(low, high))
        column, row = int(x) - 4, int(y) - 4
        near = bumps[row:row + 9, column:column + 9]
        np.maximum(near, dome(near.shape, x - column, y - row, size, size * 0.85, size * 0.62),
                   out=near)
    return bumps


def _moved(field: Array, by: Spot) -> Array:
    """A texture or bumps, carried along with a part of him that has moved."""
    right, up = round(by[0]), round(by[1])
    return np.roll(field, (-up, right), (0, 1)) if right or up else field


def _hide(model: Model, field: Array, name: str, *, dim: float = 0.0, warts: Array | float = 0.0,
          belly: Array | None = None, shadow: float = 0.34, blotches: float = 0.62,
          moved: Spot = (0, 0)) -> Array:
    """Paint one part in wet, blotched skin, pale where ``belly`` says.

    ``moved`` is how far the part is from where it sits at rest: its blotches go with it.
    """
    skin = 0.10 * (_moved(_pattern(f"skin {name}", (5, 4)), moved) - 0.5)
    form = field + warts * (field > 2)
    inside = model.lay(form, _BACK, dim=dim, texture=skin, relief=0.85, shadow=shadow)
    if belly is not None:
        model.lay(form, _BELLY, where=inside & belly, dim=dim, texture=skin * 0.6, shadow=0, rim=0)
    dark = inside & (_moved(_slanted(f"blotches {name}"), moved) > blotches)
    if belly is not None:
        dark &= ~belly
    model.pic.paint(dark, _BLOTCH, 0.5)
    return inside


@functools.cache
def _slanted(name: str) -> Array:
    """A pattern pushed over to one side: blotches without straight edges."""
    height, width = _SPACE.shape
    y, x = grid(_SPACE.shape)
    return _pattern(name, (9, 9), tall=width // 2)[(y + x / 2).astype(int), x.astype(int)]


def _glints(model: Model, field: Array, inside: Array, amount: float = 0.9) -> None:
    """The wet shine: crisp, small, only where the light falls straight on it."""
    lit = light(field, 0.95)
    shine = inside & (lit > 0.965) & (_wet(field.shape) > 0.56)
    model.pic.paint(shine, _WET, amount * 0.6)


@functools.cache
def _wet(shape: tuple[int, int]) -> Array:
    return noise(shape, (5, 2), "wet")


# ── Limbs ────────────────────────────────────────────────────────────────────

def _toes(model: Model, wrist: Spot, tips: Sequence[Spot], thick: float, dim: float,
          web: bool = False) -> None:
    """Long toes on the ground, with a skin between them if it is a hind foot."""
    if web:
        skin = _SPACE.outline([wrist, *[between(wrist, tip, 0.74) for tip in tips],
                               (wrist[0] + 3, wrist[1] - 4)], 4)
        model.lay(skin * 2.0, _BACK, where=skin, dim=dim + 0.12, relief=0.3, shadow=0.3, steps=5)
    for number, tip in enumerate(tips):
        middle = between(wrist, tip, 0.5)
        toe = _form(((*wrist, thick), (middle[0], middle[1] + 1.2, thick * 0.66),
                     (*tip, thick * 0.6)), ((*tip, thick * 0.78),))
        model.lay(toe, _BACK, dim=dim + 0.03 * (number % 2), relief=0.8, shadow=0.3, steps=6)


def _hind_leg(model: Model, frog: Frog) -> None:
    """Thigh and shank folded together, the long foot flat in front of them."""
    low = 0.6 * frog.sink
    hip, knee, heel = (50, 30 - low), (13 + frog.reach * 0.4, 33 - low), (52, 11)
    _toes(model, (34, 6), ((-3, 2.5), (3, 0.5), (12, -0.6), (22, -1)), 3.6, 0.04, web=True)
    foot = _form(((*heel, 6), (34, 6.5, 4.6)))
    model.lay(foot, _BACK, dim=0.05)
    shank = _form(((knee[0] + 1, knee[1] - 8, 7), (32, 18 - low * 0.4, 7.6), (*heel, 5.4)))
    _hide(model, shank, "shank", dim=0.07)
    thigh = _form(((*hip, 17), (*between(hip, knee, 0.5), 15.5), (*knee, 10)))
    thigh = blur(thigh, 2) * (thigh > 0)
    warts = _moved(_bumps(26, (8, 22, 62, 48), "thigh warts"), (0, -low))
    inside = _hide(model, thigh, "thigh", shadow=0.1, blotches=0.58, warts=warts, moved=(0, -low))
    _glints(model, thigh, inside)


def _leg_in_the_air(model: Model, near: bool, gathered: bool) -> None:
    """A hind leg that has kicked off: one long line, or half bent, feeling for the ground."""
    aside, up, dim = (0, 0, 0.0) if near else (-13, 7, 0.16)
    hip, knee, heel, ball = ((x + aside, y + up)
                             for x, y in (((42, 38), (57, 18), (81, 27), (86, 12)) if gathered else
                                          ((45, 38), (75, 25), (100, 33), (115, 20))))
    tips = [(ball[0] + x, ball[1] + y) for x, y in (
        ((-4, -10), (3, -12), (10, -11), (15, -7)) if gathered else
        ((9, -15), (15, -12), (20, -7), (21, -1)))]
    _toes(model, ball, tips, 3.2, dim + 0.04, web=True)
    model.lay(_form(((*heel, 5), (*ball, 4))), _BACK, dim=dim + 0.05)
    _hide(model, _form(((*knee, 7.6), (*between(knee, heel, 0.4), 7.4), (*heel, 4.8))), "shank",
          dim=dim + 0.05)
    thigh = _form(((*hip, 16), (*between(hip, knee, 0.5), 13), (*knee, 8.4)))
    inside = _hide(model, blur(thigh, 1) * (thigh > 0), "thigh", dim=dim, shadow=0.1, blotches=0.58)
    if near:
        _glints(model, thigh, inside)


def _fore_leg(model: Model, frog: Frog, near: bool) -> None:
    """A short arm, elbow out, fingers turned in; stretched ahead of him in a leap."""
    reach, lift = frog.reach, 0.35 * frog.reach
    high = 8 * frog.swell - 0.7 * frog.sink
    if frog.leaping:
        shoulder, elbow, wrist = (-24, 48), (-38, 34), (-58, 33)
        tips, dim = ((-73, 38), (-76, 32), (-74, 26), (-67, 22)), 0.0
        if frog.gathered:
            shoulder, elbow, wrist = (-22, 48), (-26, 31), (-42, 20)
            tips = (-56, 14), (-52, 8), (-45, 5), (-36, 7)
        if not near:
            shoulder, elbow, wrist, *tips = ((x - 12, up + 8)
                                             for x, up in (shoulder, elbow, wrist, *tips))
            dim = 0.14
    elif near:
        shoulder, elbow, wrist = (-20, 34 - lift + high), (-9, 19 + high * 0.5), (-22, 7)
        tips, dim = ((-41, 2), (-34, -0.6), (-25, -1.4), (-14, 0)), 0.0
    else:
        shoulder, elbow, wrist = (-47, 32 - lift + high), (-56, 19 + high * 0.5), (-55, 8)
        tips, dim = ((-72, 5), (-67, 2.4), (-59, 1.4)), 0.14
    shoulder, elbow, wrist, *tips = ((x - reach, up + lift)
                                     for x, up in (shoulder, elbow, wrist, *tips))
    _toes(model, wrist, tips, 3.4 if near else 3, dim)
    arm = _form(((*shoulder, 10 if near else 8), (*elbow, 7), (*wrist, 4.6)))
    inside = _hide(model, arm, "arm" if near else "far arm", dim=dim,
                   warts=_bumps(7, (-26, 14, -6, 38), "arm warts") if near else 0.0)
    if near:
        _glints(model, arm, inside)


# ── Body and head ────────────────────────────────────────────────────────────

def _body(model: Model, frog: Frog) -> None:
    """The heavy back, humped where the hips are, and the pale belly."""
    shape, reach = model.pic.shape, frog.reach
    full, high = 11 * frog.swell, 8 * frog.swell + 1.2 * frog.puff - frog.sink
    chest = -26 - reach * 0.8, 43 + high
    if frog.leaping:
        body = _form(((54, 38, 14), (32, 47, 19), (4, 55, 23), (-26, 59, 22)),
                     ((46, 32, 13), (6, 43, 20), (-28, 49, 18)))
    else:
        body = _form(((56, 27 + high * 0.3, 18 + full * 0.6), (30, 42 + high * 0.8, 24 + full),
                      (2, 45 + high, 27 + full), (*chest, 25 + full * 0.6)),
                     ((44, 24, 20), (0, 28 + high * 0.5, 24 + full * 0.8), (chest[0], 30, 20)))
    body = blur(body, 3) * (body > 0)
    y, x = grid(shape)
    low = _at(0, 22)[1] - 0.16 * (x - _at(-20, 0)[0]) + 5 * noise(shape, 12, "belly line")
    rise = 13 if frog.leaping else high + full
    ridge = distance(shape, [_at(x, up + rise * share) for x, up, share in (
        (-8 - reach, 66, 1), (20, 63, 0.8), (44, 50, 0.7), (62, 34, 0.4))])
    fold = np.clip(2.6 - ridge, 0, None) * 0.9
    lifted = 0, rise * 0.8
    warts = np.maximum(_moved(_bumps(60, (-20, 30, 66, 74), "back warts"), lifted), fold)
    inside = _hide(model, body, "back", warts=warts, blotches=0.55, moved=lifted,
                   belly=(y > low - rise * 0.5) & (x < _at(34, 0)[0] - 1.4 * frog.leaping
                                                   * (y - _at(0, 40)[1])))
    model.pic.paint(inside & (ridge < 1.3), _BACK.glow, 0.35)
    _glints(model, body, inside)


def _eye(model: Model, at: Spot, size: float, state: str, dim: float) -> None:
    """A high round eye under its lid: amber, with a lying pupil."""
    pic = model.pic
    shape = pic.shape
    bulge = _form(((at[0] + 2, at[1] - 3, size + 2.4), (*at, size + 1.4)))
    _hide(model, bulge, "lid", dim=dim, blotches=0.7)
    cx, cy = _at(at[0] - 1.6, at[1] - 0.4)
    y, x = grid(shape)
    ball = np.hypot((x - cx) / size, (y - cy) / (size * 0.86))
    if state != "open":
        slit = [_at(at[0] - size - 0.5, at[1] - 2), _at(at[0] - 1, at[1] - 4.5),
                _at(at[0] + size - 2, at[1] - 1)]
        pic.paint(distance(shape, slit) < 0.9, _BACK.deep)
        if state == "squeezed":
            for up in (2.6, -8.4):
                line = [_at(at[0] - size * 0.7, at[1] + up * 0.7), _at(at[0] + 1, at[1] - 3)]
                pic.paint(distance(shape, line) < 0.7, _BACK.dark)
        return
    pic.paint(ball < 1.12, _BACK.deep)
    glow = np.clip(0.78 + 0.55 * (y - cy) / size - 0.35 * ball, 0, 1)
    index = np.clip((glow * 5).astype(int), 0, 4)
    pic.paint(ball < 0.95, np.array(_AMBER, float)[index])
    pupil = np.hypot((x - cx + 0.6) / (size * 0.62), (y - cy) / (size * 0.3)) < 1
    pic.paint(pupil, _DARK)
    pic.paint((ball < 1.0) & (y < cy - size * 0.52), _BACK.dark)       # the lid's shadow
    gx, gy = int(cx - size * 0.36), int(cy - size * 0.34)
    pic.paint((np.abs(x - gx - 0.5) < 1.1) & (np.abs(y - gy) < 0.6), (255, 250, 226))


def _head(model: Model, frog: Frog) -> tuple[Array, Spot]:
    """A broad flat wedge with a mouth from ear to ear, over the throat.

    Returns where the upper jaw covers what is behind it, and the root of the tongue.
    """
    pic, shape = model.pic, model.pic.shape
    dx = frog.head[0] - frog.reach
    dy = frog.head[1] + 5 * frog.swell - 0.8 * frog.sink
    turn = math.radians(frog.tilt)
    cos, sin = math.cos(turn), math.sin(turn)

    def on(x: float, up: float) -> Spot:
        """A point of the head, which turns around the corner of the mouth."""
        x, up = x - _JOINT[0], up - _JOINT[1]
        return _JOINT[0] + x * cos + up * sin + dx, _JOINT[1] - x * sin + up * cos + dy

    moved = on(-36, 64)[0] + 36, on(-36, 64)[1] - 64
    _eye(model, on(-59, 80), 7, frog.eyes, 0.1)
    puff = frog.puff
    y, x = grid(shape)
    if frog.mouth in ("gaping", "wide"):
        _open_mouth(model, on, frog)
    else:
        sac = _form(((*on(-52, 47), 10 + 1.5 * puff),
                     (*on(-42 - 3 * puff, 41 - 4 * puff), 14 + 6 * puff),
                     (*on(-24, 45), 11 + 2 * puff)))
        folds = np.sin(1.15 * y + 0.03 * x) * (1 - puff)
        model.lay(blur(sac, 1) * (sac > 0) + 0.35 * folds, _BELLY, relief=0.75,
                  dim=0.03 - 0.05 * puff)
    skull = _form(((*on(-66, 60), 8), (*on(-50, 65), 14), (*on(-26, 66), 17), (*on(-6, 58), 14)),
                  ((*on(-60, 58), 8), (*on(-20, 56), 12)))
    skull = blur(skull, 2) * (skull > 0)
    lip = [on(-77, 55), on(-68, 53), on(-46, 53.5), on(-26, 51.5), on(-10, 48), on(-3, 50)]
    if frog.mouth == "grimace":
        lip = [on(-77, 52), on(-68, 54), on(-46, 57), on(-26, 55), on(-10, 49), on(-3, 46)]
    xs, ys = zip(*(_at(*spot) for spot in lip))
    above = y < np.interp(x, xs, ys)
    field = np.where(above, skull, 0)
    warts = _moved(_bumps(24, (-46, 58, 6, 78), "head warts"), moved)
    inside = _hide(model, field, "head", warts=warts, blotches=0.66, shadow=0.45, moved=moved)
    line = distance(shape, [_at(*spot) for spot in lip])
    pic.paint((line < 1.0) & pic.mask, _BACK.deep)
    pic.paint((np.abs(line - 2.6) < 1.0) & inside, _BACK.light, 0.55)          # the pale lip
    # Ear drum and nostril
    ex, ey = _at(*on(-11, 61))
    drum = np.hypot(x - ex, (y - ey) * 1.1)
    pic.paint(inside & (drum < 6), _BACK.dark, 0.55)
    pic.paint(inside & (drum < 4), (128, 104, 62), 0.6)
    nx, ny = _at(*on(-68, 63))
    pic.paint(inside & (np.hypot((x - nx) / 1.7, y - ny) < 1), _BACK.deep)
    _glints(model, field, inside)
    _eye(model, on(-36, 81), 9.4, frog.eyes, 0.0)
    return inside, on(-34, 45)


def _open_mouth(model: Model, on: Callable[[float, float], Spot], frog: Frog) -> None:
    """The lower jaw hangs open, over the throat that gives the croak its voice."""
    drop = 15 if frog.mouth == "wide" else 0
    if frog.puff:
        x, up = on(-38, 34)
        sac = _form(((x - 6, up - drop, 11 + 5 * frog.puff), (x + 12, up - drop * 0.6, 12)))
        model.lay(blur(sac, 1) * (sac > 0), _BELLY, relief=0.75, dim=0.04)
    jaw = _form(((*on(-64, 38 - drop), 7), (*on(-42, 35 - drop * 0.9), 12), (*on(-16, 44), 13)))
    model.lay(blur(jaw, 1) * (jaw > 0), _BELLY, relief=0.75)
    throat = _SPACE.outline([on(-72, 56), on(-70, 42 - drop), on(-56, 39 - drop),
                             on(-34, 40 - drop * 0.7), on(-12, 48), on(-10, 56)])
    x = grid(throat.shape)[1]
    deeper = np.clip((x - _at(*on(-70, 0))[0]) / 50, 0, 1)
    model.lay(throat * 1.0, _GULLET, where=throat, relief=0.4, dim=0.05, texture=-0.45 * deeper,
              shadow=0, rim=0.5)
    if not frog.tongue:                                     # it lies at the bottom of the mouth
        bed = _form(((*on(-26, 45 - drop * 0.4), 5), (*on(-46, 42.5 - drop * 0.9), 5),
                     (*on(-59, 42 - drop), 4.4)))
        model.lay(bed, _TONGUE, where=(bed > 0.6) & throat, relief=0.8, dim=0.12, shadow=0.3)


def _with_tongue(frog: Picture, head: Array, root: Spot, tip: Spot) -> Picture:
    """The tongue shoots out from under the upper jaw: thin, with a thick sticky end."""
    model = Model(_LASH)
    left = (_LASH.width - _SPACE.width) // 2
    model.pic.stamp(frog, left, 0)
    lip = root[0] - 30, root[1] + 1
    long = math.dist(lip, tip)
    path = [(*root, 7), (*lip, 6)]
    for step in range(1, 9):                                # it hangs a little, then whips up
        share = step / 8
        x, up = between(lip, tip, share)
        path.append((x, up - 0.045 * long * math.sin(math.pi * share),
                     3.6 + 2.2 * (1 - share) + 4.4 * share ** 6))
    field = model.form(path)
    over = np.zeros(_LASH.shape, bool)
    over[:, left:left + _SPACE.width] = head
    part = Model(_LASH)
    inside = part.lay(np.where(over, 0, field), _TONGUE, relief=0.85, shadow=0)
    _glints(part, field, inside, 1.2)
    contour(part.pic)
    part.pic.alpha *= ~over
    model.pic.stamp(part.pic, 0, 0)
    return model.pic


@cached
def frog(pose: Frog) -> pygame.Surface:
    """The frog in one pose, standing in the middle of the sprite's lower edge."""
    model = Model(_SPACE)
    model.fallen = _FALLEN
    if pose.leaping:
        _leg_in_the_air(model, False, pose.gathered)
    _fore_leg(model, pose, near=False)
    _body(model, pose)
    if pose.leaping:
        _leg_in_the_air(model, True, pose.gathered)
    else:
        _hind_leg(model, pose)
    skull, root = _head(model, pose)
    _fore_leg(model, pose, near=True)
    contour(model.pic)
    pic = _with_tongue(model.pic, skull, root, pose.tongue) if pose.tongue else model.pic
    return pic.surface()
