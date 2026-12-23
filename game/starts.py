"""Starting points: a session as if the story had been played up to some place in it.

For trying things out (``states/debug_menu.py``). ``starts.json`` lists them in the order of the
story, and each one only says what has happened **since the one before**::

    {"name": "Home: the next morning",      # as the menu shows it
     "map": "kallinos_house",
     "spawn": "bed",                        # or "at": [x, y, facing] in tiles, or the map's start
     "flags": ["frog_beaten"],              # what the story has set
     "items": ["olive_branch"],             # what was picked up; gear is put on
     "xp": 10,                              # from fights
     "then": [{"start_combat": "boar"}]}    # script commands to play on arrival

Visited maps, quests and their rewards follow from that, so they are not listed.
"""

from __future__ import annotations

from game.session import GameSession
from systems import content, progression
from systems.quests import COMPLETED, QuestLog


def session_at(index: int, level: int = 1) -> GameSession:
    """What a player has when they come to a starting point.

    ``level`` makes a stronger hero of him than the story has by then (never a weaker one).
    """
    starts = content.starts()[:index + 1]
    session = GameSession(starts[-1]["map"])
    session.trial = True
    for start in starts:
        _live_through(session, start)
        if start is not starts[-1]:
            session.set_flag(f"visited:{start['map']}")
    player = session.player
    while player.level < level:
        progression.gain_xp(player, player.xp_to_next - player.xp)
    player.hp = player.max_hp
    session.checkpoint(session.current_map, starts[-1].get("spawn"))
    return session


def _live_through(session: GameSession, start: dict) -> None:
    """Add what has happened since the starting point before."""
    for flag in start.get("flags", []):
        session.set_flag(flag)
    _receive(session, start)
    for event in QuestLog(session).refresh():
        if event.kind == COMPLETED:
            _receive(session, event.quest.get("reward", {}))


def _receive(session: GameSession, gains: dict) -> None:
    player = session.player
    progression.gain_xp(player, gains.get("xp", 0))
    player.drachma += gains.get("drachma", 0)
    for item_id in gains.get("items", []):
        player.inventory.add_item(item_id)
        if player.inventory.equipped(content.items()[item_id]["type"]) is None:
            player.inventory.equip(item_id)


def arrival(index: int, session: GameSession) -> dict:
    """The params to enter Exploration with at a starting point."""
    start = content.starts()[index]
    params = {"map": start["map"], "spawn": start.get("spawn"), "then": start.get("then", [])}
    if "at" in start:
        x, y, facing = start["at"]
        params["position"] = [*session.player.tile_position(x, y), facing]
    return params
