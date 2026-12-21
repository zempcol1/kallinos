"""Quests start, advance and finish by story conditions."""

from __future__ import annotations

import pytest

from game.session import GameSession
from systems import content
from systems.quests import ADVANCED, COMPLETED, STARTED, QuestLog

GOAT = {"id": "goat", "title": "Lost Goat", "start": {"flag": "asked"},
        "stages": [{"text": "Find the goat.", "done": {"flag": "found"}},
                   {"text": "Bring figs.", "done": {"has_item": "figs"}}]}


@pytest.fixture
def session(monkeypatch) -> GameSession:
    monkeypatch.setattr(content, "quests", lambda: {"goat": GOAT})
    return GameSession("village")


def kinds(log: QuestLog) -> list[str]:
    return [event.kind for event in log.refresh()]


def test_a_quest_from_start_to_finish(session):
    log = QuestLog(session)
    assert kinds(log) == [] and log.active == []

    session.set_flag("asked")
    assert kinds(log) == [STARTED]
    assert kinds(log) == []                     # reported once
    assert log.active == [GOAT] and log.goal(GOAT) == "Find the goat."

    session.set_flag("found")
    assert kinds(log) == [ADVANCED]
    assert log.goal(GOAT) == "Bring figs."
    assert session.check({"flag": "quest:goat", "at_least": 2})

    session.player.inventory.add_item("figs")
    assert kinds(log) == [COMPLETED]
    assert log.active == [] and log.completed == [GOAT]
    session.player.inventory.remove_item("figs")
    assert kinds(log) == []                     # done stays done


def test_stages_already_fulfilled_are_skipped(session):
    session.flags.update(asked=True, found=True)
    log = QuestLog(session)
    assert kinds(log) == [STARTED]
    assert log.goal(GOAT) == "Bring figs."


def test_a_quest_that_got_shorter_since_the_save_completes(session):
    session.flags.update({"asked": True, "quest:goat": 3})
    log = QuestLog(session)
    assert log.goal(GOAT) == "Bring figs."
    assert kinds(log) == [COMPLETED]
