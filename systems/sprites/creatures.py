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


class Creature(NamedTuple):
    """How an enemy is painted, how it moves, and its measures.

    Points are ``(px ahead, px up)`` of its feet; ahead is where Kallinos stands.
    """

    draw: Callable[..., pygame.Surface]
    poses: dict[str, tuple]     # one picture each, or several that loop
    reach: dict[str, Spot]      # where a blow in this pose touches
    body: Spot                  # the middle of it
    eyes: Spot
    mouth: Spot                 # where a loud voice comes from
    way: tuple[int, int]        # px on the screen from its place to where its blows touch him
    numbers: int                # px above the feet where numbers start to rise
    air: str = "hop"            # its pose when it is hit in the middle of a leap
    dodge: str = "hop_back"     # its motion when a blow goes past
    beaten: str = "hop_away"    # its motion when it has lost: out of the picture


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
    }, reach={"leap": (80, 40), "lash_out": (250, 18)}, body=(0, 70), eyes=(44, 74),
        mouth=(66, 50), way=(-244, 68), numbers=136),
}


def _blob(size: int) -> pygame.Surface:
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(surf, (150, 40, 60), (size // 2, size // 2), size // 2 - 2)
    return surf


# Stands in for an enemy that nobody has painted yet
_NOT_PAINTED = CREATURES["vatrachos"]._replace(draw=_blob, poses={IDLE: (96,)}, reach={})


def creature(enemy_id: str) -> Creature:
    return CREATURES.get(enemy_id, _NOT_PAINTED)


def _pictures(enemy_id: str, pose: str) -> tuple:
    poses = creature(enemy_id).poses
    return poses.get(pose, poses[IDLE])


def enemy_frames(enemy_id: str, pose: str = IDLE) -> int:
    """How many pictures of a pose loop."""
    return len(_pictures(enemy_id, pose))


@cached
def enemy(enemy_id: str, frame: int = 0, pose: str = IDLE) -> pygame.Surface:
    """A picture of an enemy."""
    pictures = _pictures(enemy_id, pose)
    return creature(enemy_id).draw(pictures[frame % len(pictures)])
