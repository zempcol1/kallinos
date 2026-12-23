"""GameSession — everything that persists across maps for one playthrough."""

from __future__ import annotations

import copy

import settings as s
from entities.player import Player
from systems import conditions, content, progression
from systems.inventory_system import Inventory

Flag = bool | int | str


def _saved(data: dict, key: str, default):
    """A value from a save file, or the default if it is missing or of the wrong type."""
    value = data.get(key)
    return value if type(value) is type(default) else default


class GameSession:
    """Owns the player and the story flags, plus a retry checkpoint.

    The checkpoint is taken whenever a map is entered: retrying after a
    defeat restarts that map with the player and the story as they were on
    arrival, but rested: arriving almost dead must not be a dead end.
    """

    def __init__(self, start_map: str) -> None:
        self.player = Player(0, 0)
        self.flags: dict[str, Flag] = {}
        self.play_time = 0.0                     # ms spent on the map
        self.trial = False                       # just trying things out: never saved by itself
        self.current_map = start_map
        self.current_spawn: str | None = None    # None: the map's player_start
        self._checkpoint: dict = {}
        self.checkpoint(start_map)

    # ── Story flags ──────────────────────────────────────────────────────────

    def set_flag(self, name: str, value: Flag = True) -> None:
        self.flags[name] = value

    def get_flag(self, name: str, default: Flag = False) -> Flag:
        return self.flags.get(name, default)

    def check(self, condition: dict | None) -> bool:
        """Whether a data-file condition holds (see ``systems/conditions.py``)."""
        return conditions.check(condition, self)

    # ── Save files (written by systems/save.py) ──────────────────────────────

    def to_dict(self, with_position: bool = False) -> dict:
        """Everything a save file needs, as plain JSON data.

        ``with_position`` also keeps where the player stands; otherwise they
        come back at the map's spawn they arrived at (auto-saves).
        """
        player = self.player
        data = {
            "stats": {name: getattr(player, name) for name in Player.SAVED_STATS},
            "inventory": player.inventory.to_dict(),
            "flags": dict(self.flags),
            "play_time": self.play_time,
            "map": self.current_map,
            "spawn": self.current_spawn,
        }
        if with_position:
            data["position"] = [player.x, player.y, player.facing]
        return data

    @classmethod
    def from_dict(cls, data: dict) -> GameSession:
        """Rebuild a playthrough. Missing or odd values fall back to a new game's."""
        map_name = _saved(data, "map", s.HOME_MAP)
        known = content.has_map(map_name)
        session = cls(map_name if known else s.HOME_MAP)
        player = session.player
        stats = _saved(data, "stats", {})
        for name in Player.SAVED_STATS:
            setattr(player, name, _saved(stats, name, getattr(player, name)))
        player.hp = max(1, min(player.hp, player.max_hp))
        player.skills = [skill for skill in player.skills if skill in content.skills()]
        for level in range(1, player.level + 1):        # skills added to the game since
            for skill in progression.skills_at(level):
                player.learn_skill(skill)
        player.inventory = Inventory.from_dict(_saved(data, "inventory", {}))
        session.flags = _saved(data, "flags", {})
        session.play_time = _saved(data, "play_time", 0.0)
        session.checkpoint(session.current_map, data.get("spawn") if known else None)
        return session

    # ── Checkpoint ───────────────────────────────────────────────────────────

    def checkpoint(self, map_name: str, spawn: str | None = None) -> None:
        """Remember where the player arrived, with a snapshot of player and flags."""
        self.current_map = map_name
        self.current_spawn = spawn
        self._checkpoint = {"player": copy.deepcopy(self.player), "flags": dict(self.flags),
                            "map": map_name, "spawn": spawn}

    def restore_checkpoint(self) -> dict:
        """Roll back to the last checkpoint; returns the params to enter its map with."""
        saved = self._checkpoint
        self.player = copy.deepcopy(saved["player"])
        self.player.hp = self.player.max_hp
        self.flags = dict(saved["flags"])
        self.current_map, self.current_spawn = saved["map"], saved["spawn"]
        return {"map": self.current_map, "spawn": self.current_spawn}
