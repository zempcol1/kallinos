"""Vátrachos: a marsh frog the size of a cat. A very big frog, not a monster.

He sits half turned towards Kallinos, who stands in front of him to the left. The far
limbs come first, then the body, the folded hind leg, and last the head, which is all
that moves while he waits: his throat breathes, now and then he blinks.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import pygame

from systems.sprites.modelling import Model, Space, Spot, between
from systems.sprites.paint import Array, blur, distance, dome, fractal, grid, light, noise, rng
from systems.sprites.palette import Ramp
from systems.sprites.people_tones import contour
from systems.sprites.pixel_art import cached

_SPACE = Space(300, 136)            # wide enough for the tongue
_at, _form = _SPACE.at, _SPACE.form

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
    head: Spot = (0.0, 0.0)         # the head is moved by this
    reach: float = 0.0              # the body leaps forward by this many px
    eyes: str = "open"              # open, shut, squeezed
    mouth: str = "closed"           # closed, gaping, grimace


def _warts(model: Model, spots: int, box: tuple[float, float, float, float], name: str) -> Array:
    """Small round bumps in a box (left, low, right, high), to add to a height field."""
    dice, bumps = rng(name), np.zeros(model.pic.shape)
    left, low, right, high = box
    for _ in range(spots):
        size = dice.uniform(1.6, 3.4)
        x, y = _at(dice.uniform(left, right), dice.uniform(low, high))
        column, row = int(x) - 4, int(y) - 4
        near = bumps[row:row + 9, column:column + 9]
        np.maximum(near, dome(near.shape, x - column, y - row, size, size * 0.85, size * 0.62),
                   out=near)
    return bumps


def _hide(model: Model, field: Array, name: str, *, dim: float = 0.0, warts: Array | float = 0.0,
          belly: Array | None = None, shadow: float = 0.34, blotches: float = 0.62) -> Array:
    """Paint one part in wet, blotched skin, pale where ``belly`` says."""
    shape = model.pic.shape
    skin = 0.10 * (fractal(shape, (5, 4), f"skin {name}", octaves=2) - 0.5)
    form = field + warts * (field > 2)
    inside = model.lay(form, _BACK, dim=dim, texture=skin, relief=0.85, shadow=shadow)
    if belly is not None:
        model.lay(form, _BELLY, where=inside & belly, dim=dim, texture=skin * 0.6, shadow=0, rim=0)
    y, x = grid(shape)
    tall = shape[0] + shape[1] // 2, shape[1]
    spots = fractal(tall, (9, 9), f"blotches {name}", octaves=2)[
        (y + x / 2).astype(int), x.astype(int)]             # slanted: no straight edges
    dark = inside & (spots > blotches)
    if belly is not None:
        dark &= ~belly
    model.pic.paint(dark, _BLOTCH, 0.5)
    return inside


def _glints(model: Model, field: Array, inside: Array, amount: float = 0.9) -> None:
    """The wet shine: crisp, small, only where the light falls straight on it."""
    lit = light(field, 0.95)
    shine = inside & (lit > 0.965) & (noise(field.shape, (5, 2), "wet") > 0.56)
    model.pic.paint(shine, _WET, amount * 0.6)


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


def _hind_leg(model: Model, reach: float) -> None:
    """Thigh and shank folded together, the long foot flat in front of them."""
    hip, knee, heel = (50, 30), (13 + reach * 0.4, 33), (52, 11)
    _toes(model, (34, 6), ((-3, 2.5), (3, 0.5), (12, -0.6), (22, -1)), 3.6, 0.04, web=True)
    foot = _form(((*heel, 6), (34, 6.5, 4.6)))
    model.lay(foot, _BACK, dim=0.05)
    shank = _form(((knee[0] + 1, knee[1] - 8, 7), (32, 18, 7.6), (*heel, 5.4)))
    _hide(model, shank, "shank", dim=0.07)
    thigh = _form(((*hip, 17), (*between(hip, knee, 0.5), 15.5), (*knee, 10)))
    thigh = blur(thigh, 2) * (thigh > 0)
    inside = _hide(model, thigh, "thigh", shadow=0.1, blotches=0.58,
                   warts=_warts(model, 26, (8, 22, 62, 48), "thigh warts"))
    _glints(model, thigh, inside)


def _fore_leg(model: Model, near: bool, reach: float) -> None:
    """A short arm, elbow out, fingers turned in."""
    lift = 0.35 * reach
    if near:
        shoulder, elbow, wrist = (-20, 34 - lift), (-9, 19), (-22, 7)
        tips, dim = ((-41, 2), (-34, -0.6), (-25, -1.4), (-14, 0)), 0.0
    else:
        shoulder, elbow, wrist = (-47, 32 - lift), (-56, 19), (-55, 8)
        tips, dim = ((-72, 5), (-67, 2.4), (-59, 1.4)), 0.14
    shoulder, elbow, wrist, *tips = ((x - reach, up + lift)
                                     for x, up in (shoulder, elbow, wrist, *tips))
    _toes(model, wrist, tips, 3.4 if near else 3, dim)
    arm = _form(((*shoulder, 10 if near else 8), (*elbow, 7), (*wrist, 4.6)))
    inside = _hide(model, arm, "arm" if near else "far arm", dim=dim,
                   warts=_warts(model, 7, (-26, 14, -6, 38), "arm warts") if near else 0.0)
    if near:
        _glints(model, arm, inside)


# ── Body and head ────────────────────────────────────────────────────────────

def _body(model: Model, reach: float, breath: float) -> None:
    """The heavy back, humped where the hips are, and the pale belly."""
    shape = model.pic.shape
    chest = -26 - reach * 0.8, 43 + breath
    body = _form(((56, 27, 18), (30, 42, 24), (2, 45 + breath, 27), (*chest, 25)),
                 ((44, 24, 20), (0, 28, 24), (chest[0], 30, 20)))
    body = blur(body, 3) * (body > 0)
    y, x = grid(shape)
    low = _at(0, 22)[1] - 0.16 * (x - _at(-20, 0)[0]) + 5 * noise(shape, 12, "belly line")
    ridge = distance(shape, [_at(*spot) for spot in ((-8 - reach, 66), (20, 63), (44, 50),
                                                     (62, 34))])
    fold = np.clip(2.6 - ridge, 0, None) * 0.9
    warts = np.maximum(_warts(model, 60, (-20, 30, 66, 74), "back warts"), fold)
    inside = _hide(model, body, "back", warts=warts, blotches=0.55,
                   belly=(y > low) & (x < _at(34, 0)[0]))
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


def _head(model: Model, frog: Frog) -> None:
    """A broad flat wedge with a mouth from ear to ear, over the throat."""
    pic, shape = model.pic, model.pic.shape
    dx, dy = frog.head[0] - frog.reach, frog.head[1]

    def on(x: float, up: float) -> Spot:
        return x + dx, up + dy

    _eye(model, on(-59, 80), 7, frog.eyes, 0.1)
    puff = frog.puff
    y, x = grid(shape)
    if frog.mouth == "gaping":
        _open_mouth(model, on)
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
    warts = _warts(model, 24, (*on(-46, 58), *on(6, 78)), "head warts")
    inside = _hide(model, field, "head", warts=warts, blotches=0.66, shadow=0.45)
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


def _open_mouth(model: Model, on: Callable[[float, float], Spot]) -> None:
    """The lower jaw hangs, the tongue shoots out."""
    jaw = _form(((*on(-64, 38), 8), (*on(-42, 35), 13), (*on(-16, 44), 13)))
    model.lay(blur(jaw, 1) * (jaw > 0), _BELLY, relief=0.75)
    throat = _SPACE.outline([on(-72, 56), on(-70, 42), on(-56, 38), on(-34, 39), on(-12, 48),
                             on(-10, 56)])
    model.lay(throat * 1.0, _GULLET, where=throat, relief=0.4, dim=0.25, shadow=0, rim=0.5)
    tongue = _form(((*on(-34, 44), 7), (*on(-62, 45), 6), (*on(-92, 40), 5), (*on(-116, 42), 6),
                    (*on(-122, 45), 7)))
    inside = model.lay(tongue, _TONGUE, relief=0.85, shadow=0.4)
    _glints(model, tongue, inside, 1.2)


@cached
def frog(pose: Frog) -> pygame.Surface:
    """The frog in one pose, standing in the middle of the sprite's lower edge."""
    model = Model(_SPACE)
    model.fallen = _FALLEN
    _fore_leg(model, near=False, reach=pose.reach)
    _body(model, pose.reach, 1.2 * pose.puff)
    _hind_leg(model, pose.reach)
    _head(model, pose)
    _fore_leg(model, near=True, reach=pose.reach)
    contour(model.pic)
    return model.pic.surface()
