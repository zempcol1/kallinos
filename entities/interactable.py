"""What the exploration state needs from anything the player can use with E."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

import pygame

if TYPE_CHECKING:
    from entities.player import Player
    from states.exploration import Exploration


class Interactable(Protocol):
    """A pickup, a person, a prop with something to say or give (signs, chests).

    Exploration shows the prompt bubble over the closest interactable in reach
    and calls ``interact`` when the player presses the interact key.
    """

    def interaction_rect(self) -> pygame.Rect:
        """The area it can be used from; the closest center wins if several are in reach."""

    def in_reach(self, player: Player) -> bool:
        """Whether the player could use this right now."""

    @property
    def prompt_anchor(self) -> tuple[int, int]:
        """World position the prompt bubble's tip points at."""

    def interact(self, scene: Exploration) -> None:
        """Do it: act through the scene's helpers (toasts, items, dialogue)."""
