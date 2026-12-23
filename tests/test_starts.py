"""Starting points (F1): they load, stand where they should, and never touch the real journey."""

from __future__ import annotations

import pygame
import pytest

import settings as s
from game.starts import session_at
from story import load_story
from systems import content, progression, save

STARTS = content.starts()
NAMES = [start["name"] for start in STARTS]


def open_menu(play):
    play.press(pygame.K_F1)
    assert play.state == "DebugMenu"
    return play.game.state_machine.current


@pytest.mark.parametrize("index", range(len(STARTS)), ids=NAMES)
def test_every_start_can_be_played(play, index):
    start = STARTS[index]
    play.game.start_at(index)
    if "at" in start:                               # else something stands in the way there
        x, y, facing = start["at"]
        assert (play.player.x, play.player.y) == play.player.tile_position(x, y)
        assert play.player.facing == facing
    assert start.get("spawn") in (None, *play.scene.tile_map.spawns)
    play.step(120)
    assert play.game.session.current_map == start["map"]
    fights = load_story(start["map"]).program(start.get("then", [])).values("start_combat")
    assert (play.state == "Combat") == bool(fights)


def test_everything_can_be_started():
    """Whoever adds a map or an enemy adds a way to get there, too."""
    assert {start["map"] for start in STARTS} >= set(content.map_names())
    fought = {command["start_combat"] for start in STARTS for command in start.get("then", [])
              if "start_combat" in command}
    assert fought == content.enemies().keys()
    assert len(set(NAMES)) == len(NAMES)


def test_a_stronger_hero_but_never_a_weaker_one():
    last = len(STARTS) - 1
    story = session_at(last).player.level
    assert story > 1 and session_at(last, 1).player.level == story
    hero = session_at(0, 12).player
    assert hero.level == 12 and hero.xp == 0 and hero.hp == hero.max_hp > 35
    assert hero.skills == [skill for level in range(1, 13)
                           for skill in progression.skills_at(level)]


def test_menu_starts_a_hero_of_any_level(play):
    menu = open_menu(play)
    play.press(pygame.K_LEFT)                       # below what the story gave him: no
    assert menu._hero.level == 1
    play.press(pygame.K_RIGHT)
    assert menu._hero.level == menu.LEVEL_STEP
    play.click(menu._arrows[1].center)
    play.click(menu._arrows[1].center)
    grown = progression.stages()[1]
    assert menu._hero.level == grown["level"] and menu._hero.stature == grown["stature"]
    play.click(menu._menu.rects[NAMES.index("Home: the next morning")].center)
    play.wait_for("Dialogue")
    assert play.game.session.current_map == "kallinos_house"
    assert play.player.level == grown["level"]


def test_the_menu_goes_away_again(play):
    for key in (pygame.K_F1, pygame.K_ESCAPE):
        open_menu(play)
        play.press(key)
        assert play.state == "MainMenu"


def test_a_trial_leaves_the_own_journey_alone(play):
    play.game.start_at(NAMES.index("Home: the next morning"))
    play.wait_for("Dialogue")
    play.advance_dialogue()
    play.scene.change_map("village")
    play.step(120)
    assert play.game.session.current_map == "village" and save.newest() is None
    play.game.session.restore_checkpoint()          # neither after a defeat
    assert play.game.session.trial
    assert play.game.save_game("slot1") and save.newest()       # but on demand it is saved
    play.game.load_game(save.newest())
    assert not play.game.session.trial


def test_players_of_the_exe_do_not_get_it(play, monkeypatch):
    monkeypatch.setattr(s, "DEBUG", False)
    play.press(pygame.K_F1)
    assert play.state == "MainMenu"
