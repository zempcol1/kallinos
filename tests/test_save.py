"""Save files, preferences, and a session's trip to disk and back."""

from __future__ import annotations

import json
import os

import pytest

import settings as s
from game.session import GameSession
from systems import save
from systems.preferences import Preferences


def make_session() -> GameSession:
    session = GameSession("village")
    session.player.hp, session.player.xp = 12, 25
    session.player.inventory.add_item("figs", 3)
    session.player.inventory.add_item("olive_branch")
    session.player.inventory.equip("olive_branch")
    session.set_flag("met_theron")
    session.set_flag("frogs_beaten", 2)
    session.play_time = 90_000.0
    session.checkpoint("village", "temple_door")
    return session


def through_json(data: dict) -> dict:
    return json.loads(json.dumps(data))


def test_session_round_trip():
    session = make_session()
    loaded = GameSession.from_dict(through_json(session.to_dict()))

    assert loaded.to_dict() == session.to_dict()
    assert loaded.player.hp == 12 and loaded.player.inventory.weapon["id"] == "olive_branch"
    assert loaded.get_flag("frogs_beaten") == 2
    assert loaded.current_spawn == "temple_door"
    assert "position" not in session.to_dict()
    assert session.to_dict(with_position=True)["position"][2] == session.player.facing


def test_retry_after_loading_returns_to_the_loaded_state():
    loaded = GameSession.from_dict(make_session().to_dict())
    loaded.player.hp = 1
    loaded.set_flag("met_theron", False)
    assert loaded.restore_checkpoint() == {"map": "village", "spawn": "temple_door"}
    assert loaded.player.hp == loaded.player.max_hp     # rested, so no retry is hopeless
    assert loaded.get_flag("met_theron")


def test_old_or_odd_session_data_falls_back_to_defaults():
    fresh = GameSession(s.HOME_MAP)
    assert GameSession.from_dict({}).to_dict() == fresh.to_dict()

    data = make_session().to_dict()
    data["map"] = "a_map_that_was_renamed"
    data["stats"]["attack"] = "strong"
    data["stats"]["hp"] = 9999
    data["inventory"]["items"]["excalibur"] = 1
    data["inventory"]["equipped"]["armor"] = "excalibur"
    loaded = GameSession.from_dict(data)
    assert (loaded.current_map, loaded.current_spawn) == (s.HOME_MAP, None)
    assert loaded.player.attack == fresh.player.attack
    assert loaded.player.hp == loaded.player.max_hp
    assert not loaded.player.inventory.has_item("excalibur")
    assert loaded.player.inventory.count("figs") == 3


def test_slots_and_the_newest_save(monkeypatch):
    assert save.read("slot1").status == save.EMPTY
    assert save.newest() is None

    clock = iter((100.0, 300.0, 200.0))
    monkeypatch.setattr(save.time, "time", lambda: next(clock))
    for slot, place in (("slot1", "Garden"), ("slot3", "Harbor"), (save.AUTO, "Agora")):
        assert save.write(slot, {"map": "village"}, place)
    assert save.newest().slot == "slot3" and save.newest().place == "Harbor"
    assert save.read("slot1").session == {"map": "village"}
    assert not [name for name in os.listdir(s.SAVE_DIR) if name.endswith(".tmp")]


@pytest.mark.parametrize("text, status", [
    ("{oops", save.DAMAGED),
    ("[]", save.DAMAGED),
    ('{"version": 1, "saved_at": 5}', save.DAMAGED),
    ('{"version": 99, "whatever": true}', save.NEWER),
])
def test_unreadable_saves_are_reported_not_raised(text, status):
    os.makedirs(s.SAVE_DIR)
    with open(os.path.join(s.SAVE_DIR, "slot1.json"), "w", encoding="utf-8") as f:
        f.write(text)
    assert save.read("slot1").status == status
    assert save.newest() is None


def test_write_reports_a_disk_that_refuses(tmp_path, monkeypatch):
    blocker = tmp_path / "file"
    blocker.write_text("not a folder")
    monkeypatch.setattr(s, "SAVE_DIR", str(blocker))
    assert not save.write("slot1", {}, "Garden")


def test_preferences_are_kept_and_cleaned_up():
    prefs = Preferences.load()
    assert prefs == Preferences() and prefs.text_cps == s.TEXT_SPEED_CPS
    prefs.music, prefs.text_speed = 3, "Fast"
    assert prefs.store()
    assert Preferences.load() == prefs

    save.write_json("preferences", {"music": 400, "effects": "loud", "text_speed": "Warp",
                                    "portraits": "Greek vase"})     # a setting of older versions
    assert Preferences.load() == Preferences()


@pytest.mark.parametrize("damage", [
    {"inventory": {"items": []}},
    {"inventory": {"equipped": None}},
    {"position": [1, 2]},
    {"position": [1, 2, "north"]},
    {"spawn": ["door"]},
    {"stats": []},
    {"play_time": "5"},
])
def test_saves_with_impossible_values_count_as_damaged(damage):
    assert save.write("slot1", make_session().to_dict(), "Village")
    assert save.read("slot1").loadable
    save.write("slot1", {**make_session().to_dict(), **damage}, "Village")
    assert save.read("slot1").status == save.DAMAGED


def test_an_impossible_date_counts_as_damaged(monkeypatch):
    monkeypatch.setattr(save.time, "time", lambda: 1e300)
    save.write("slot1", make_session().to_dict(), "Village")
    assert save.read("slot1").status == save.DAMAGED


def test_skills_added_to_the_game_reach_old_saves():
    data = make_session().to_dict()
    data["stats"].update(level=2, skills=["wild_swing", "a_skill_that_was_removed"])
    assert GameSession.from_dict(data).player.skills == ["wild_swing", "grit_teeth", "quick_jabs"]
