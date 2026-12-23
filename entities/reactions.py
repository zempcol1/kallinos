"""What people and things answer when the player uses them, decided by story progress.

Map JSON gives NPCs a ``dialogue`` and objects an ``examine``. The short form
is a list of lines that always applies::

    ["The village feels different today.", ["Kallinos", "It does."]]

The long form is a list of reactions; the first whose ``condition`` holds wins::

    [{"condition": {"flag": "raid_over"}, "lines": ["Everything is gone..."]},
     {"script": "theron_reveals"},
     {"lines": ["Good morning.", ["Kallinos", "Morning."]], "set_flag": "greeted"}]

A line is a text (said by whoever was used), ``[speaker, text]`` or
``[speaker, text, mood]`` with one of the portraits' ``MOODS``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from game.session import GameSession
    from states.exploration import Exploration


Line = tuple[str, str] | tuple[str, str, str]       # speaker, text and perhaps a mood
Lines = list[Line]


def spoken(lines: list, speaker: str = "") -> Lines:
    """Data-file lines as (speaker, text, mood?) tuples; bare texts belong to ``speaker``."""
    return [(speaker, line) if isinstance(line, str) else tuple(line) for line in lines]


class Reactions:
    """The answers of one NPC or object, in order of priority."""

    def __init__(self, data: list | None, speaker: str = "") -> None:
        data = data or []
        short_form = not any(isinstance(entry, dict) for entry in data)
        self.entries: list[dict] = [{"lines": data}] if data and short_form else list(data)
        self._speaker = speaker

    def __bool__(self) -> bool:
        return bool(self.entries)

    def current(self, session: GameSession) -> dict | None:
        """The first reaction whose condition holds, if any."""
        return next((entry for entry in self.entries if session.check(entry.get("condition"))),
                    None)

    def play(self, scene: Exploration) -> None:
        """Show the current reaction: run its script, or say its lines."""
        entry = self.current(scene.game.session)
        if entry is None:
            return
        if "set_flag" in entry:
            scene.game.session.set_flag(entry["set_flag"])
        if "script" in entry:
            scene.run_script(entry["script"])
        else:
            scene.push_dialogue(spoken(entry["lines"], self._speaker))
