"""What using an item does outside combat.

Items share their effect keys (``heal``...) with skills: in a fight,
``Battle.use_item`` plays the item as an ``Action``, which also covers what
only matters there (``cure``, ``gain``, ``inflict``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from entities.player import Player


def would_help(item: dict, player: Player) -> bool:
    """Whether using the item now does anything (no figs wasted at full health)."""
    return item["type"] == "consumable" and item.get("heal", 0) > 0 and player.hp < player.max_hp


def use_item(item: dict, player: Player) -> int:
    """Consume one of ``item`` from the player's inventory; returns the HP healed."""
    if not player.inventory.remove_item(item["id"]):
        return 0
    healed = min(item.get("heal", 0), player.max_hp - player.hp)
    player.hp += healed
    return healed
