"""Warps: doors, stairs and map edges that lead to another map."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

import pygame

if TYPE_CHECKING:
    from entities.player import Player


class Spawn(NamedTuple):
    """A named arrival spot on a map, in tiles."""

    x: float
    y: float
    facing: str = "down"


class Warp:
    """A zone that takes the player to a spawn on another map.

    With ``facing`` it only works for a player heading that way, so a thin
    strip in front of a door is entered by walking *into* the door and not by
    passing it. While ``condition`` fails the way is shut, and ``locked``
    lines say why.
    """

    def __init__(self, data: dict, zone: pygame.Rect) -> None:
        self.zone = zone
        self.to_map: str = data["to_map"]
        self.to_spawn: str | None = data.get("to_spawn")
        self.facing: str | None = data.get("facing")
        self.condition: dict | None = data.get("condition")
        self.locked: list = data.get("locked", [])
        self.sound: str | None = data.get("sound", "door")

    def entered_by(self, player: Player) -> bool:
        """Whether the player is walking through it right now."""
        return (player.moving and player.rect.colliderect(self.zone)
                and (self.facing is None or self.facing in player.facing.split("_")))
