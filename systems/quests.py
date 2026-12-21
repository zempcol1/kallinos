"""Quests: goals that follow the story flags.

A quest never needs its own script commands: ``quests.json`` says under which
condition it starts and when each stage is done, scripts and dialogue just set
flags. ``QuestLog.refresh`` compares the two and reports what changed::

    {"id": "elders_summons", "title": "The Elder's Summons",
     "start": {"flag": "theron_invited"},
     "stages": [{"text": "Find Elder Theron in the temple.",
                 "done": {"flag": "theron_told"}}],
     "reward": {"xp": 5, "items": ["figs"]}}

Progress is kept in the session's flags, so it is saved with them and other
conditions can use it: ``quest:<id>`` is the number of the current stage (1 =
first) and ``quest_done:<id>`` is set at the end.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from systems import content

if TYPE_CHECKING:
    from game.session import GameSession

STARTED, ADVANCED, COMPLETED = "started", "advanced", "completed"


@dataclass(frozen=True)
class QuestEvent:
    """Something that just happened to a quest, for toasts and rewards."""

    kind: str       # STARTED, ADVANCED or COMPLETED
    quest: dict


class QuestLog:
    """Reads and advances the quests of one session."""

    def __init__(self, session: GameSession) -> None:
        self._session = session

    def refresh(self) -> list[QuestEvent]:
        """Start and advance quests whose conditions now hold; returns what changed."""
        events = []
        for quest in content.quests().values():
            if self.is_done(quest["id"]):
                continue
            stage = before = self._stage_number(quest["id"])
            if not stage and self._session.check(quest.get("start")):
                stage = 1
            if not stage:
                continue
            stages = quest["stages"]
            while stage <= len(stages) and self._session.check(stages[stage - 1]["done"]):
                stage += 1
            if stage == before and stage <= len(stages):    # past the end: the quest got shorter
                continue
            self._session.set_flag(f"quest:{quest['id']}", stage)
            if stage > len(stages):
                self._session.set_flag(f"quest_done:{quest['id']}")
                events.append(QuestEvent(COMPLETED, quest))
            else:
                events.append(QuestEvent(ADVANCED if before else STARTED, quest))
        return events

    def _stage_number(self, quest_id: str) -> int:
        return self._session.get_flag(f"quest:{quest_id}", 0)

    def is_done(self, quest_id: str) -> bool:
        return bool(self._session.get_flag(f"quest_done:{quest_id}"))

    def goal(self, quest: dict) -> str:
        """What to do next for a running quest."""
        stages = quest["stages"]
        return stages[min(self._stage_number(quest["id"]), len(stages)) - 1]["text"]

    @property
    def active(self) -> list[dict]:
        """Running quests, in the order of quests.json."""
        return [quest for quest_id, quest in content.quests().items()
                if self._stage_number(quest_id) and not self.is_done(quest_id)]

    @property
    def completed(self) -> list[dict]:
        return [quest for quest_id, quest in content.quests().items() if self.is_done(quest_id)]
