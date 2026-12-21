"""GameSession: story flags, conditions and the retry checkpoint."""

from __future__ import annotations

import pytest

from game.session import GameSession
from systems.conditions import ConditionError, validate


@pytest.fixture
def session() -> GameSession:
    return GameSession("tutorial")


def test_flags_default_to_false(session):
    assert session.get_flag("met_theron") is False
    session.set_flag("met_theron")
    assert session.get_flag("met_theron") is True
    assert session.get_flag("frogs", 0) == 0


@pytest.mark.parametrize("condition, holds", [
    (None, True),
    ({}, True),
    ({"flag": "met_theron"}, True),
    ({"flag": "raid_over"}, False),
    ({"flag": "frogs", "at_least": 3}, True),
    ({"flag": "frogs", "at_least": 4}, False),
    ({"flag": "crabs", "at_least": 1}, False),          # never counted yet
    ({"flag": "helped_first", "equals": "niko"}, True),
    ({"has_item": "figs"}, True),
    ({"has_item": "figs", "count": 3}, False),
    ({"not": {"has_item": "olive_branch"}}, True),
    ({"all": [{"flag": "met_theron"}, {"flag": "raid_over"}]}, False),
    ({"any": [{"flag": "met_theron"}, {"flag": "raid_over"}]}, True),
])
def test_conditions(session, condition, holds):
    session.flags.update(met_theron=True, frogs=3, helped_first="niko")
    session.player.inventory.add_item("figs", 2)
    assert session.check(condition) is holds


@pytest.mark.parametrize("broken", [
    {"flagg": "met_theron"},
    {"flag": "a", "has_item": "figs"},
    {"flag": "a", "least": 3},
    {"all": [{"flag": "a"}, {"nope": 1}]},
    "met_theron",
])
def test_malformed_conditions_are_rejected(broken):
    with pytest.raises(ConditionError):
        validate(broken)


def test_validate_lists_the_items_a_condition_needs():
    condition = {"all": [{"has_item": "figs"}, {"not": {"has_item": "olive_branch"}}]}
    assert validate(condition) == {"figs", "olive_branch"}


def test_checkpoint_rolls_back_player_and_story(session):
    session.set_flag("before")
    session.checkpoint("village", "temple")
    session.set_flag("after")
    session.player.hp = 1
    session.player.inventory.add_item("figs")

    assert session.restore_checkpoint() == {"map": "village", "spawn": "temple"}
    assert session.flags == {"before": True}
    assert session.player.hp == session.player.max_hp
    assert not session.player.inventory.has_item("figs")
