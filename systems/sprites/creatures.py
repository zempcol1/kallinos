"""Enemy sprites. Each enemy id in enemies.json maps to a generator here.

A generator takes ``(frame, pose)``: the idle frames loop while the enemy waits,
the poses in :data:`POSES` show it striking and being struck. It draws at canvas size
with the feet in the middle of the lower edge, looking left towards Kallinos, and every
sprite of one enemy has the same size. A creature is built like ``frog.py``: a small
dataclass says how it holds itself, a ``modelling.Model`` is painted part by part.
"""

from __future__ import annotations

from collections.abc import Callable

import pygame

from systems.sprites.frog import Frog, frog
from systems.sprites.pixel_art import cached

IDLE, ATTACK, HURT = "idle", "attack", "hurt"
POSES = (IDLE, ATTACK, HURT)

_PLACEHOLDER_SIZE = 96

_FROG_IDLE = (Frog(), Frog(), Frog(puff=0.5), Frog(puff=1.0), Frog(puff=1.0), Frog(puff=0.5),
              Frog(), Frog(eyes="shut"))
_FROG_POSES = {ATTACK: Frog(reach=12, head=(0, 2), mouth="gaping"),
               HURT: Frog(head=(6, -7), eyes="squeezed", mouth="grimace")}


def vatrachos(frame: int = 0, pose: str = IDLE) -> pygame.Surface:
    """The marsh frog: breathing and blinking, lashing out with his tongue, cowering."""
    return frog(_FROG_POSES.get(pose) or _FROG_IDLE[frame % len(_FROG_IDLE)])


ENEMY_GENERATORS: dict[str, Callable[[int, str], pygame.Surface]] = {
    "vatrachos": vatrachos,
}
ENEMY_IDLE_FRAMES: dict[str, int] = {
    "vatrachos": len(_FROG_IDLE),
}


@cached
def enemy(enemy_id: str, frame: int = 0, pose: str = IDLE) -> pygame.Surface:
    """An enemy frame (falls back to a placeholder blob)."""
    draw = ENEMY_GENERATORS.get(enemy_id)
    if draw:
        return draw(frame, pose)
    surf = pygame.Surface((_PLACEHOLDER_SIZE, _PLACEHOLDER_SIZE), pygame.SRCALPHA)
    middle = _PLACEHOLDER_SIZE // 2
    pygame.draw.circle(surf, (150, 40, 60), (middle, middle), middle - 2)
    return surf
