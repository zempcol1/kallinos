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

from systems import conditions, content
from systems.script_commands import LINE, Names
from systems.script_runner import Program, ScriptError, compile_script

ENTRY_KEYS = {"script", "once", "condition"}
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
        for key, reactions in (("npcs", "dialogue"), ("objects", "examine")):
            for thing in map_data.get(key, []):
                where = f"{reactions} of {thing.get('id') or thing.get('type')!r}"
                for entry in thing.get(reactions) or []:
                    if not isinstance(entry, dict):
                        self._check_lines([entry], where)
                    elif "script" in entry:
                        self._check_entry(entry, where)
                    else:
                        self._check_lines(entry.get("lines"), where)
        for warp in map_data.get("warps", []):
            self._check_lines(warp.get("locked", []), f"warp to {warp['to_map']!r}")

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
        try:
            conditions.validate(entry.get("condition"))
        except conditions.ConditionError as error:
            raise ScriptError(f"{self._file}: {where}: {error}") from error


def load_story(map_name: str) -> Story:
    """The checked story of a map, e.g. for tests that go through all of them."""
    return Story(content.load_map(map_name))
