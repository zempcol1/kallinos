"""Enemy sprites. Each enemy id in enemies.json maps to a generator here.

A generator takes ``(frame, pose)``: the idle frames loop while the enemy waits,
the poses in :data:`POSES` show it striking and being struck.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import pygame

from systems.sprites.palette import (
    INK, Ramp, ball_light, fill_lit, shape_mask, smooth,
)
from systems.sprites.pixel_art import cached, outline, scale, stamp

IDLE, ATTACK, HURT = "idle", "attack", "hurt"
POSES = (IDLE, ATTACK, HURT)

Point = tuple[float, float]


# ── Vátrachos: a marsh frog the size of a cat, facing us, eyes on Kallinos ───

_SKIN = Ramp((26, 50, 46), (42, 82, 50), (74, 124, 54), (120, 166, 68), (178, 208, 104))
_BELLY = Ramp((116, 104, 80), (162, 148, 100), (204, 192, 132), (230, 221, 168), (248, 242, 206))
_AMBER = Ramp((110, 50, 30), (176, 92, 30), (230, 154, 40), (250, 204, 84), (255, 240, 176))
_WET = (232, 246, 206)              # the glints of a wet back
_PUPIL = (26, 16, 20)
_GULLET = (92, 26, 40)
_TONGUE = Ramp((122, 40, 58), (170, 62, 74), (212, 98, 100), (236, 142, 132), (250, 192, 172))
_FROG_SIZE = (34, 26)
_FROG_CENTER = 17
_FROG_LIP = 12                      # resting height of the mouth line


@dataclass(frozen=True)
class _FrogPose:
    """How the frog holds itself: ``puff`` 0–1 fills the throat, ``drop`` lowers the head."""

    puff: float = 0.0
    drop: int = 0
    eyes: str = "open"              # open, shut, squeezed
    mouth: str = "closed"           # closed, gaping, grimace


_BLINK = _FrogPose(eyes="shut")
_FROG_IDLE = (_FrogPose(), _FrogPose(), _FrogPose(0.5), _FrogPose(1.0), _FrogPose(1.0),
              _FrogPose(0.5), _FrogPose(), _BLINK)
_FROG_POSES = {ATTACK: _FrogPose(drop=2, mouth="gaping"),
               HURT: _FrogPose(drop=1, eyes="squeezed", mouth="grimace")}

_FROG_EYES = {                       # left eye; the pupil looks down at Kallinos
    "open": [".LLLl.", "LYyyyd", "YppyyD", "yppydD", "dppdD.", ".dDD.."],
    "shut": [".LLLl.", "LllllG", "lllllG", "GkkkkG", "lGGGG.", ".llG.."],
    "squeezed": [".LLll.", "LllllG", "kkkllG", "lllkkG", "kkkGG.", ".lGG.."],
}
_EYE_PALETTE = {"L": _SKIN.glow, "l": _SKIN.light, "G": _SKIN.dark, "k": INK, "p": _PUPIL,
                "Y": _AMBER.glow, "y": _AMBER.mid, "d": _AMBER.dark, "D": _AMBER.deep}
_HIND_FOOT = ["..gg...", ".gLgg..", "gLg.gg.", "Lg.gL.g"]
_FORE_FOOT = [".lLg.", "lLlgG", "L.l.g"]
_WARTS = ((13, 9), (24, 7), (28, 10), (4, 16), (6, 19), (28, 17), (30, 19))


def _blob(surf: pygame.Surface, colors: Sequence, points: Sequence[Point],
          center: Point, radius: Point, ambient: float = 0.5) -> None:
    """A rounded body part, lit from the top-left."""
    fill_lit(surf, shape_mask(surf.get_size(), smooth(points)), colors,
             ball_light(center, radius, ambient, 0.62))


def _mirror(points: Sequence[Point]) -> list[Point]:
    return [(2 * _FROG_CENTER - x, y) for x, y in points]


def _frog_warts(surf: pygame.Surface, drop: int) -> None:
    """Small bumps on head and thighs: lit above, in shadow below."""
    for x, y in _WARTS:
        y += drop if y < _FROG_LIP else 0
        lit = x < _FROG_CENTER
        for dx in (0, 1):
            surf.set_at((x + dx, y), _SKIN.glow if lit else _SKIN.mid)
            surf.set_at((x + dx, y + 1), _SKIN.mid if lit else _SKIN.deep)


def _frog_legs(surf: pygame.Surface) -> None:
    """Folded hind legs bulging out on both sides, long toes in front."""
    thigh = [(3, 12), (8, 11), (10, 17), (8, 23), (3, 23), (1, 18)]
    _blob(surf, _SKIN, thigh, (6, 17), (6, 7))
    _blob(surf, _SKIN, _mirror(thigh), (28, 17), (6, 7), ambient=0.36)
    palette = {"L": _SKIN.light, "g": _SKIN.mid}
    stamp(surf, _HIND_FOOT, palette, (1, 21))
    palette = {"L": _SKIN.mid, "g": _SKIN.dark}
    stamp(surf, [row[::-1] for row in _HIND_FOOT], palette, (26, 21))


def _frog_body(surf: pygame.Surface) -> None:
    """Back, belly and the two forelegs it sits on."""
    cx = _FROG_CENTER
    back = [(cx, 8), (25, 10), (28, 17), (25, 24), (cx, 25), (9, 24), (6, 17), (9, 10)]
    _blob(surf, _SKIN, back, (cx, 16), (12, 11))
    belly = [(cx, 14), (24, 15), (25, 20), (22, 25), (cx, 25), (12, 25), (9, 20), (10, 15)]
    _blob(surf, _BELLY, belly, (cx - 1, 17), (10, 10), ambient=0.42)
    for x, foot in ((9, _FORE_FOOT), (25, [row[::-1] for row in _FORE_FOOT])):
        lit = x < cx
        tones = _SKIN if lit else (_SKIN.deep, _SKIN.deep, _SKIN.dark, _SKIN.mid, _SKIN.light)
        arm = [(x - 2, 15), (x + 2, 15), (x + 2, 20), (x + 1, 24), (x - 1, 24), (x - 2, 20)]
        _blob(surf, tones, arm, (x, 19), (3, 7))
        stamp(surf, foot, {"L": tones[4] if lit else tones[3], "l": tones[3], "g": tones[2],
                           "G": tones[1]}, (x - 2, 23))


def _frog_head(surf: pygame.Surface, pose: _FrogPose) -> None:
    """Skull, throat (swelling as it puffs) or open jaws, mouth line and eyes."""
    cx, top = _FROG_CENTER, _FROG_LIP - 7 + pose.drop
    skull = [(cx, top + 1), (25, top), (31, top + 4), (31, top + 8), (25, top + 11),
             (cx, top + 12), (9, top + 11), (3, top + 8), (3, top + 4), (9, top)]
    _blob(surf, _SKIN, skull, (cx, top + 6), (15, 8))
    _frog_warts(surf, pose.drop)

    lip = top + 7
    if pose.mouth == "gaping":
        jaw = [(cx, lip - 1), (28, lip - 1), (29, lip + 3), (24, lip + 9), (cx, lip + 11),
               (10, lip + 9), (5, lip + 3), (6, lip - 1)]
        _blob(surf, _BELLY, jaw, (cx, lip + 5), (13, 8), ambient=0.4)
        hollow = [(cx, lip), (26, lip), (26, lip + 3), (22, lip + 7), (cx, lip + 8),
                  (12, lip + 7), (8, lip + 3), (8, lip)]
        shape_mask(surf.get_size(), smooth(hollow)).to_surface(
            surf, setcolor=_GULLET, unsetcolor=None)
        tongue = [(cx, lip + 3), (21, lip + 4), (20, lip + 8), (15, lip + 11), (9, lip + 12),
                  (8, lip + 10), (13, lip + 7), (14, lip + 4)]
        _blob(surf, _TONGUE, tongue, (14, lip + 7), (7, 5))
    else:
        swell = pose.puff
        throat = [(cx, lip + 1), (26, lip + 1), (28 + swell, lip + 3 + swell),
                  (24 + swell, lip + 5 + 4 * swell), (cx, lip + 6 + 5 * swell),
                  (10 - swell, lip + 5 + 4 * swell), (6 - swell, lip + 3 + swell), (8, lip + 1)]
        _blob(surf, _BELLY, throat, (cx - 2, lip + 2 + 2 * swell), (12, 5 + 5 * swell),
              ambient=0.52)
        sag = 1 if pose.mouth == "closed" else -1
        for x in range(4, 31):          # a wide, unimpressed mouth line
            bend = round(((x - cx) / 13) ** 2 * 2) * sag
            surf.set_at((x, lip + 1 - bend), _SKIN.deep)
            if 7 < x < 27 and sag > 0:
                surf.set_at((x, lip - bend), _SKIN.light if x < cx + 4 else _SKIN.mid)
    for x in (cx - 2, cx + 1):          # nostrils
        surf.set_at((x, top + 4), _SKIN.deep)
        surf.set_at((x, top + 3), _SKIN.glow)

    for x, shaded in ((6, False), (22, True)):
        socket = pygame.Rect(x - 1, top - 4, 8, 8)
        pygame.draw.ellipse(surf, _SKIN.dark if shaded else _SKIN.mid, socket)
        grid = _FROG_EYES[pose.eyes]
        if shaded and pose.eyes == "squeezed":      # > <
            grid = [row[::-1] for row in grid]
        stamp(surf, grid, _EYE_PALETTE, (x, top - 4))
        if pose.eyes == "open":
            surf.set_at((x + 1, top - 2), _WET)
    for x, y in ((10, top + 2), (11, top + 2), (12, top + 1), (7, top + 5)):
        surf.set_at((x, y), _WET)


@cached
def vatrachos(frame: int = 0, pose: str = IDLE) -> pygame.Surface:
    """Logical-size Vátrachos frame (callers scale for their view)."""
    look = _FROG_POSES.get(pose) or _FROG_IDLE[frame % len(_FROG_IDLE)]
    surf = pygame.Surface(_FROG_SIZE, pygame.SRCALPHA)
    _frog_legs(surf)
    _frog_body(surf)
    _frog_head(surf, look)
    return outline(surf, INK)


ENEMY_GENERATORS: dict[str, Callable[[int, str], pygame.Surface]] = {
    "vatrachos": vatrachos,
}
ENEMY_IDLE_FRAMES: dict[str, int] = {
    "vatrachos": len(_FROG_IDLE),
}


@cached
def enemy(enemy_id: str, frame: int = 0, factor: int = 1, pose: str = IDLE) -> pygame.Surface:
    """An enemy frame scaled by ``factor`` (falls back to a placeholder blob)."""
    gen = ENEMY_GENERATORS.get(enemy_id)
    if gen is None:
        surf = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.circle(surf, (150, 40, 60), (8, 8), 7)
    else:
        surf = gen(frame, pose)
    return scale(surf, factor)
