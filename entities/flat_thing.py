"""Something flat on the ground that can be looked at: a puddle, a bed of leeks."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

import settings as s
from entities.reactions import Reactions

if TYPE_CHECKING:
    from entities.player import Player
    from states.exploration import Exploration


class FlatThing:
    """A ground object with an ``examine``. It is painted into the ground (``TileMap``)."""

    PROMPT_LIFT = s.TILE // 2           # prompt bubble height above its middle

    def __init__(self, data: dict, rect: pygame.Rect) -> None:
        self.type: str = data["type"]
        self.rect = rect
        self.examine = Reactions(data["examine"])

    # ── Interactable ─────────────────────────────────────────────────────────

    def interaction_rect(self) -> pygame.Rect:
        return self.rect

    def in_reach(self, player: Player) -> bool:
        return player.reach_rect().colliderect(self.rect)

    @property
    def prompt_anchor(self) -> tuple[int, int]:
        return self.rect.centerx, self.rect.centery - self.PROMPT_LIFT

    def interact(self, scene: Exploration) -> None:
        self.examine.play(scene)
