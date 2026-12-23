"""A map's script file, checked and ready to run.

A map names its file with ``"script": "<id>"`` (``assets/data/scripts/<id>.json``)::

    {"on_load": [{"script": "niko_is_gone", "condition": {"flag": "niko_vanished"}}],
     "on_enter": [{"script": "intro", "once": true}],
     "scripts": {"intro": [{"say": [["Niko", "Look!"]]}, ...], ...}}

- ``on_enter``: after the map has faded in, the first entry whose ``condition``
  holds is played.
- ``on_load``: the same, but behind the black screen. For setting the scene as
  the story left it (``hide``, ``place``...) when a save is loaded or the player
  comes back.
- Map ``triggers`` with a ``script`` play it when the player walks into them.
- People and objects refer to scripts in their reactions (``entities/reactions.py``).

``once`` entries never play a second time. A ``script`` is the name of one in
the file, or a list of commands written right there.
"""

from __future__ import annotations

from entities.reactions import Reactions
from systems import content
from systems.script_commands import CONDITION, LINE, Names
from systems.script_runner import Program, ScriptError, compile_script

ENTRY_KEYS = {"script", "once", "condition"}
# The lists of a map whose things may be there, or work, only under a condition
CONDITIONAL = ("objects", "npcs", "item_pickups", "collisions", "warps")
# Not in ``on_load``: the map's own fade-in would cut these off
NOT_BEHIND_BLACK = {"fade_out", "fade_in", "warp", "title_card", "start_combat", "say", "choice"}


class Story:
    """The scripts of one map and what sets them off."""

    def __init__(self, map_data: dict) -> None:
        """Load and check everything; raises ``ScriptError`` at the first mistake."""
        self._map = map_data["name"]
        script_id = map_data.get("script")
        data = content.load_script(script_id) if script_id else {}
        self._file = f"{script_id}.json" if script_id else f"map {self._map!r}"
        scripts = data.get("scripts", {})
        self._names = Names(
            npcs={npc["id"] for npc in map_data.get("npcs", [])},
            props={obj["id"] for obj in map_data.get("objects", []) if "id" in obj},
            zones={zone["id"] for zone in map_data.get("triggers", [])},
            scripts=scripts.keys(),
        )
        self.programs = {name: self.program(commands, name)
                         for name, commands in scripts.items()}
        self.on_load: list[dict] = data.get("on_load", [])
        self.on_enter: list[dict] = data.get("on_enter", [])
        self.triggers = [zone for zone in map_data.get("triggers", []) if "script" in zone]
        self._check_entries(map_data)

    def program(self, script: str | list, where: str = "inline script") -> Program:
        """The program for a script's name, or for commands written in place."""
        if isinstance(script, list):
            return compile_script(script, f"{self._file}: {where}", self._names)
        if script not in self._names.scripts:
            raise ScriptError(f"{self._file}: {where}: there is no script {script!r}")
        return self.programs[script]

    @property
    def destinations(self) -> set[str]:
        """The maps its scripts can lead to."""
        return {step.args["to_map"] for program in self.programs.values()
                for step in program.steps if "to_map" in step.args}

    @property
    def fights(self) -> set[str]:
        """The ids of the enemies its scripts let the player fight."""
        return {step.args["enemy"] for program in self.programs.values()
                for step in program.steps if step.name == "start_combat"}

    def once_flag(self, entry: dict) -> str:
        """The session flag that remembers a ``once`` entry has been played."""
        return f"once:{self._map}:{entry.get('id') or entry['script']}"

    def _check_entries(self, map_data: dict) -> None:
        """Everything that starts a script names one that exists, under a valid condition."""
        for hook, entries in (("on_load", self.on_load), ("on_enter", self.on_enter)):
            for i, entry in enumerate(entries):
                where = f"{hook}[{i}]"
                if not isinstance(entry.get("script"), str) or entry.keys() - ENTRY_KEYS:
                    raise ScriptError(f"{self._file}: {where}: needs a script's name and may have "
                                      f"{sorted(ENTRY_KEYS - {'script'})}, not {entry}")
                self._check_entry(entry, where)
        for entry in self.on_load:
            self._check_unseen(entry["script"], set())
        for zone in self.triggers:
            self._check_entry(zone, f"trigger {zone['id']!r}")
        for key, answers in (("npcs", "dialogue"), ("objects", "examine")):
            for thing in map_data.get(key, []):
                where = f"{answers} of {thing.get('id') or thing.get('type')!r}"
                for reaction in Reactions(thing.get(answers)).entries:
                    self._check_reaction(reaction, where)
        for warp in map_data.get("warps", []):
            self._check_lines(warp.get("locked", []), f"warp to {warp['to_map']!r}")
        for key in CONDITIONAL:
            for i, thing in enumerate(map_data.get(key, [])):
                self._check_condition(thing, f"{key}[{i}]")

    def _check_reaction(self, reaction: dict, where: str) -> None:
        if not isinstance(reaction, dict):
            raise ScriptError(f"{self._file}: {where}: bare lines can't stand beside reactions")
        if "script" in reaction:
            self._check_entry(reaction, where)
        else:
            self._check_lines(reaction.get("lines"), where)
            self._check_condition(reaction, where)

    def _check_lines(self, lines: list | None, where: str) -> None:
        """What people and things say; a bare text is said by whoever was used."""
        if not isinstance(lines, list):
            raise ScriptError(f"{self._file}: {where}: needs a script or a list of lines")
        for line in lines:
            problem = None if isinstance(line, str) else LINE(line, self._names, {})
            if problem:
                raise ScriptError(f"{self._file}: {where}: {problem}")

    def _check_unseen(self, name: str, seen: set[str]) -> None:
        """An ``on_load`` script, and those it runs, only set the scene."""
        if name in seen:
            return
        seen.add(name)
        used = {step.name for step in self.programs[name].steps} & NOT_BEHIND_BLACK
        if used:
            raise ScriptError(f"{self._file}: {name}: {sorted(used)} can't be used in on_load")
        for other in self.programs[name].values("run"):
            self._check_unseen(other, seen)

    def _check_entry(self, entry: dict, where: str) -> None:
        self.program(entry["script"], where)
        self._check_condition(entry, where)

    def _check_condition(self, thing: dict, where: str) -> None:
        problem = CONDITION(thing.get("condition"), self._names, {})
        if problem:
            raise ScriptError(f"{self._file}: {where}: {problem}")


def load_story(map_name: str) -> Story:
    """The checked story of a map, e.g. for tests that go through all of them."""
    return Story(content.load_map(map_name))
