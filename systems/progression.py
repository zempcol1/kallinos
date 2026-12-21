"""Levels: the XP curve, stat growth and which skills come with a level.

The numbers live in ``combat.json`` ("levels") and ``skills.json`` (each
skill's ``level``; skills without one are taught by the story).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from systems import content

if TYPE_CHECKING:
    from entities.player import Player


@dataclass(frozen=True)
class LevelUp:
    """One level gained: ``stats`` maps a stat to its (old, new) value."""

    level: int
    stats: dict[str, tuple[int, int]] = field(default_factory=dict)
    skills: list[str] = field(default_factory=list)


def xp_to_next(level: int) -> int:
    """XP needed to get from ``level`` to the next one."""
    levels = content.combat_rules()["levels"]
    return round(levels["xp_first"] * levels["xp_growth"] ** (level - 1))


def skills_at(level: int) -> list[str]:
    """The skill ids a level teaches."""
    return [skill_id for skill_id, skill in content.skills().items()
            if skill.get("level") == level]


def gain_xp(player: Player, amount: int) -> list[LevelUp]:
    """Give XP; returns the levels gained. A level up also restores all HP."""
    top = content.combat_rules()["levels"]["max"]
    player.xp += amount
    gained = []
    while player.xp >= player.xp_to_next and player.level < top:
        player.xp -= player.xp_to_next
        gained.append(_level_up(player))
    return gained


def _growth(per_level: float, level: int) -> int:
    """Total gain since level 1; fractions add up (+0.5 is +1 every other level)."""
    return int(per_level * (level - 1) + 0.5)


def _level_up(player: Player) -> LevelUp:
    player.level += 1
    player.xp_to_next = xp_to_next(player.level)
    changes = {}
    for stat, per_level in content.combat_rules()["levels"]["stats"].items():
        gain = _growth(per_level, player.level) - _growth(per_level, player.level - 1)
        if gain:
            old = getattr(player, stat)
            setattr(player, stat, old + gain)
            changes[stat] = (old, old + gain)
    player.hp = player.max_hp
    learned = [skill_id for skill_id in skills_at(player.level) if player.learn_skill(skill_id)]
    return LevelUp(player.level, changes, learned)
