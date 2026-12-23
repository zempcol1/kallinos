"""NPC entity for the exploration map."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

import settings as s
from entities.character import Character
from entities.reactions import Reactions
from systems.sprites import Look

if TYPE_CHECKING:
    from entities.player import Player
    from states.exploration import Exploration


class NPC(Character):
    """A non-player character that stands on the map and can be talked to."""

    STROLL = 0.8        # walks this much slower than the player
    _LOOK_COLORS = ("hair", "skin", "trim", "headband")   # map JSON keys copied into the Look
    _LOOK_STYLES = ("hair_style", "age", "nose", "bearded", "beard", "face", "freckles", "mark",
                    "outfit", "burly", "wreath", "staff", "carries")

    def __init__(self, npc_id: str, name: str, tile_x: int, tile_y: int,
                 look: Look, dialogue: list | None = None, facing: str = "down") -> None:
        super().__init__(tile_x, tile_y, look)
        self.id = npc_id
        self.name = name
        self.facing = facing
        self.walk_speed *= self.STROLL
        self.visible = True
        self.dialogue = Reactions(dialogue, name)

    @classmethod
    def from_data(cls, data: dict) -> NPC:
        """Build an NPC from a map JSON entry; keys it leaves out use ``Look``'s defaults."""
        colors = {key: tuple(data[key]) for key in cls._LOOK_COLORS if key in data}
        styles = {key: data[key] for key in cls._LOOK_STYLES if key in data}
        look = Look(tunic=tuple(data["color"]), **colors, **styles)
        return cls(data["id"], data["name"], data["x"], data["y"], look,
                   data.get("dialogue"), data.get("facing", "down"))

    def interaction_rect(self) -> pygame.Rect:
        """The feet box grown by half a tile: talk from any side."""
        return self.rect.inflate(s.TILE // 2, s.TILE // 2)

    # ── Interactable (people with something to say) ──────────────────────────

    def in_reach(self, player: Player) -> bool:
        return (self.visible and bool(self.dialogue)
                and player.reach_rect().colliderect(self.interaction_rect()))

    @property
    def prompt_anchor(self) -> tuple[int, int]:
        return self.sprite_rect.midtop

    def interact(self, scene: Exploration) -> None:
        self.face_towards(scene.player.x, scene.player.y)
        self.dialogue.play(scene)

    def render(self, surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        if self.visible:
            super().render(surface, cam_x, cam_y)
