"""Levels: the XP curve, how stats and the hero himself grow, which skills come with a level.

The numbers live in ``combat.json`` ("levels") and ``skills.json`` (each skill's ``level``; skills
without one are taught by the story). ``stages`` of combat.json are the stages of his life, with
the ``level`` each begins at: his ``age`` (the portrait), his ``stature`` as a share of a grown-up
(the figure on the map) and what is ``said`` when he gets there. Few and big, so it is an event.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from systems import content

if TYPE_CHECKING:
    from entities.player import Player

# The stats that can grow, as they are called on the screen
STAT_NAMES = {"max_hp": "Max HP", "max_menos": "Max Menos", "attack": "Attack",
              "defense": "Defense", "speed": "Speed"}


@dataclass(frozen=True)
class LevelUp:
    """One level gained: ``stats`` maps a stat to its (old, new) value.

    ``grown`` is what is said if a new stage of his life begins with it: that one can be seen.
    """

    level: int
    stats: dict[str, tuple[int, int]] = field(default_factory=dict)
    skills: list[str] = field(default_factory=list)
    grown: str = ""


@dataclass(frozen=True)
class XpBar:
    """A stretch of the way through one ``level``: from ``start`` to ``end`` of ``needed`` XP."""

    level: int
    start: int
    end: int
    needed: int

    def share(self, t: float) -> float:
        """How full the bar is (0 to 1) after the part ``t`` of this gain."""
        return min(1.0, (self.start + (self.end - self.start) * t) / self.needed)


def xp_to_next(level: int) -> int:
    """XP needed to get from ``level`` to the next one."""
    levels = content.combat_rules()["levels"]
    return round(levels["xp_first"] * levels["xp_growth"] ** (level - 1))


def skills_at(level: int) -> list[str]:
    """The skill ids a level teaches."""
    return [skill_id for skill_id, skill in content.skills().items()
            if skill.get("level") == level]


def stages() -> list[dict]:
    """The stages of the hero's life, from the boy on."""
    return content.combat_rules()["levels"]["stages"]


def stage(level: int) -> dict:
    """The stage of his life the hero is in at a level."""
    return [entry for entry in stages() if level >= entry["level"]][-1]


def xp_bars(player: Player, amount: int) -> list[XpBar]:
    """How ``amount`` XP will fill the bar: once per level it completes, then the rest."""
    top = content.combat_rules()["levels"]["max"]
    level, start, needed = player.level, player.xp, player.xp_to_next
    bars = []
    while start + amount >= needed and level < top:
        bars.append(XpBar(level, start, needed, needed))
        amount -= needed - start
        level, start, needed = level + 1, 0, xp_to_next(level + 1)
    return [*bars, XpBar(level, start, start + amount, needed)]


def gain_xp(player: Player, amount: int) -> list[LevelUp]:
    """Give XP; returns the levels gained. A level up also restores all HP."""
    *full, last = xp_bars(player, amount)
    gained = [_level_up(player) for _ in full]
    player.xp = last.end
    return gained


def _growth(per_level: float, level: int) -> int:
    """Total gain since level 1; fractions add up (+0.5 is +1 every other level)."""
    return int(per_level * (level - 1) + 0.5)


def _level_up(player: Player) -> LevelUp:
    player.level += 1
    changes = {}
    for stat, per_level in content.combat_rules()["levels"]["stats"].items():
        gain = _growth(per_level, player.level) - _growth(per_level, player.level - 1)
        if gain:
            old = getattr(player, stat)
            setattr(player, stat, old + gain)
            changes[stat] = (old, old + gain)
    player.hp = player.max_hp
    learned = [skill_id for skill_id in skills_at(player.level) if player.learn_skill(skill_id)]
    begins = stage(player.level)
    return LevelUp(player.level, changes, learned,
                   grown=begins["said"] if begins["level"] == player.level else "")
