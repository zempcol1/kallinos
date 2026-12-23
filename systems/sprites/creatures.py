"""Enemy sprites. Each enemy id in enemies.json maps to a :class:`Creature` here.

A creature is built like ``frog.py``: a small dataclass says how it holds itself, a
``modelling.Model`` is painted part by part. It draws at canvas size with the feet in the
middle of the lower edge, looking left towards Kallinos. Its poses go by names: ``idle``,
``hurt`` and ``guard``, and those that its motions (``ui/battle_motions.py``) ask for.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

import pygame

from systems.sprites.frog import Frog, frog
from systems.sprites.modelling import Spot
from systems.sprites.pixel_art import cached

IDLE, HURT, GUARD = "idle", "hurt", "guard"

_PLACEHOLDER_SIZE = 96


class Creature(NamedTuple):
    """How an enemy is painted, and its poses: one picture each, or several that loop."""

    draw: Callable[..., pygame.Surface]
    poses: dict[str, tuple]
    reach: dict[str, Spot]      # where a blow in this pose touches: (px ahead, px up) of its feet


_BLOWN_UP = Frog(swell=1.0, puff=1.3, head=(3, -2))

CREATURES: dict[str, Creature] = {
    # The marsh frog breathes and blinks; he leaps, lashes out with his tongue, puffs himself
    # up (and stays so while he is on his guard), croaks
    "vatrachos": Creature(frog, {
        IDLE: (Frog(), Frog(), Frog(puff=0.5), Frog(puff=1.0), Frog(puff=1.0), Frog(puff=0.5),
               Frog(), Frog(eyes="shut")),
        HURT: (Frog(head=(6, -7), eyes="squeezed", mouth="grimace"),),
        GUARD: (_BLOWN_UP, _BLOWN_UP, _BLOWN_UP, Frog(swell=0.92, puff=1.1, head=(3, -2))),
        "squat": (Frog(sink=11, head=(-2, -3), tilt=4),),
        "leap": (Frog(leaping=True, head=(-6, 9), tilt=6),),
        "hop": (Frog(leaping=True, gathered=True, head=(-4, 8), tilt=4),),
        "gape": (Frog(mouth="gaping", tilt=5, reach=4),),
        "lash": (Frog(mouth="gaping", reach=10, head=(0, 2), tongue=(-150, 34)),),
        "lash_out": (Frog(mouth="gaping", reach=12, head=(0, 2), tongue=(-250, 18)),),
        "swell": (Frog(swell=0.5, puff=0.8),),
        "croak": (Frog(mouth="wide", tilt=13, puff=0.8, head=(2, -2), eyes="shut"),),
        "croak_2": (Frog(mouth="wide", tilt=15, puff=1.2, head=(2, -2), eyes="shut"),),
    }, reach={"leap": (80, 40), "lash_out": (250, 18)}),
}


def enemy_poses(enemy_id: str) -> tuple[str, ...]:
    """The names of its poses."""
    return tuple(CREATURES[enemy_id].poses) if enemy_id in CREATURES else (IDLE,)


def enemy_frames(enemy_id: str, pose: str = IDLE) -> int:
    """How many pictures of a pose loop."""
    creature = CREATURES.get(enemy_id)
    return len(creature.poses.get(pose, creature.poses[IDLE])) if creature else 1


def enemy_reach(enemy_id: str, pose: str) -> Spot | None:
    """Where its blow touches the other one in this pose, seen from its feet."""
    return CREATURES[enemy_id].reach.get(pose) if enemy_id in CREATURES else None


@cached
def enemy(enemy_id: str, frame: int = 0, pose: str = IDLE) -> pygame.Surface:
    """A picture of an enemy (one without a creature is a placeholder blob)."""
    creature = CREATURES.get(enemy_id)
    if creature:
        frames = creature.poses.get(pose, creature.poses[IDLE])
        return creature.draw(frames[frame % len(frames)])
    surf = pygame.Surface((_PLACEHOLDER_SIZE, _PLACEHOLDER_SIZE), pygame.SRCALPHA)
    middle = _PLACEHOLDER_SIZE // 2
    pygame.draw.circle(surf, (150, 40, 60), (middle, middle), middle - 2)
    return surf
