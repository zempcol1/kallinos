"""What the player gains by a victory, a finished quest or a head start in the story."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from systems import progression

if TYPE_CHECKING:
    from entities.player import Player
    from systems.progression import LevelUp, XpBar


@dataclass(frozen=True)
class Reward:
    """What was gained, and what the XP has brought about."""

    xp: int = 0
    drachma: int = 0
    items: list[str] = field(default_factory=list)
    level_ups: list[LevelUp] = field(default_factory=list)
    xp_bars: list[XpBar] = field(default_factory=list)      # how the XP fills the bar


def receive(player: Player, gains: dict) -> Reward:
    """Give the player what a data file promises: ``{"xp": 20, "drachma": 5, "items": ["figs"]}``.

    Each key is optional.
    """
    xp, drachma, items = gains.get("xp", 0), gains.get("drachma", 0), gains.get("items", [])
    player.drachma += drachma
    for item_id in items:
        player.inventory.collect(item_id)
    bars = progression.xp_bars(player, xp)
    return Reward(xp, drachma, items, progression.gain_xp(player, xp), bars)
