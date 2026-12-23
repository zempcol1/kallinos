"""Item pickup entity on the exploration map."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

import settings as s
from systems.sprites import character_shadow, item

if TYPE_CHECKING:
    from entities.player import Player
    from states.exploration import Exploration


class ItemPickup:
    """A world object that the player can pick up."""

    def __init__(self, item_id: str, tile_x: int, tile_y: int,
                 color: tuple[int, int, int]) -> None:
        self.item_id = item_id
        self.world_id = f"{item_id}@{tile_x},{tile_y}"
        self.x = tile_x * s.TILE + s.TILE // 2
        self.y = tile_y * s.TILE + s.TILE // 2
        self.color = color  # Fallback when the item has no sprite
        self.collected = False
        self._bob_timer = 0.0

    @property
    def rect(self) -> pygame.Rect:
        size = int(s.TILE * 0.5)
        return pygame.Rect(
            self.x - size // 2,
            self.y - size // 2,
            size, size,
        )

    @property
    def depth(self) -> int:
        return self.rect.bottom

    def interaction_rect(self) -> pygame.Rect:
        return self.rect.inflate(s.TILE // 2, s.TILE // 2)

    # ── Interactable ─────────────────────────────────────────────────────────

    def in_reach(self, player: Player) -> bool:
        """Pickups are taken by standing on them."""
        return not self.collected and self.interaction_rect().colliderect(player.rect)

    @property
    def prompt_anchor(self) -> tuple[int, int]:
        return self.rect.midtop

    def interact(self, scene: Exploration) -> None:
        item_data = scene.give_item(self.item_id)
        if item_data:
            self.collected = True
            scene.mark_taken(self)
            scene.show_find(self.item_id, self.rect.center)
            scene.show_toast(f"Picked up {item_data['name']}", "pickup")

    def update(self, dt: float) -> None:
        self._bob_timer += dt

    def render(self, surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        if self.collected:
            return
        bob = round(1.5 * math.sin(self._bob_timer / 400.0))        # whole pixels only
        r = self.rect.move(-cam_x, -cam_y)
        spr = item(self.item_id)
        if spr is None:
            pygame.draw.rect(surface, self.color, r.move(0, bob))
            pygame.draw.rect(surface, s.COLOR_WHITE, r.move(0, bob), 1)
            return

        # Shadow stays on the ground while the item bobs above it
        shadow = character_shadow(6)
        surface.blit(shadow, shadow.get_rect(center=(r.centerx, r.bottom + 5)))
        surface.blit(spr, spr.get_rect(center=(r.centerx, r.centery - 3 + bob)))
