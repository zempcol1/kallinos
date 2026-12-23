"""The pause menu, played with real key presses on the village map."""

from __future__ import annotations

import os

import pygame
import pytest

import settings as s
from states.pause_menu import PauseMenu
from states.pause_pages import PAGES, format_time
from systems import content, save
from systems.preferences import PORTRAIT_STYLES
from systems.sprites import laurel
from ui.portraits import STYLES
from ui.widgets import font

ESC, ENTER = pygame.K_ESCAPE, pygame.K_RETURN


@pytest.fixture
def village(play):
    """In the village with some belongings, in control."""
    play.game.session.current_map = "village"
    play.game.state_machine.restart("exploration", {"map": "village"})
    play.step(60)
    for item_id in ("figs", "olive_branch", "leather_cuirass"):
        play.player.inventory.add_item(item_id)
    return play


def open_page(play, title: str) -> None:
    """Esc, down to the page's name, and into it."""
    play.press(ESC)
    assert play.state == "PauseMenu"
    for _ in range([page.title for page in PAGES].index(title)):
        play.press(pygame.K_DOWN)
    play.press(ENTER)


def press_all(play, *keys: int) -> None:
    for key in keys:
        play.press(key)


def test_every_page_opens_and_escape_steps_back_out(village):
    village.press(ESC)
    for _ in PAGES:
        village.press(pygame.K_DOWN)
    village.press(ENTER)                        # into the first page
    village.press(ESC)
    assert village.state == "PauseMenu"
    before = village.game.session.play_time
    village.press(pygame.K_BACKSPACE)
    assert village.state == "Exploration"
    assert village.game.session.play_time > before


def test_figs_heal_but_are_not_wasted(village):
    player = village.player
    open_page(village, "Items")
    village.press(ENTER)                        # full health: nothing happens
    assert player.inventory.count("figs") == 1

    player.hp = 10
    village.press(ENTER)
    assert player.hp == 20 and not player.inventory.has_item("figs")
    village.press(ENTER)                        # the list is empty now
    assert player.hp == 20


def test_gear_is_put_on_and_off_from_items(village):
    inventory = village.player.inventory
    open_page(village, "Items")
    press_all(village, pygame.K_RIGHT, pygame.K_DOWN, ENTER)
    assert inventory.equipped("armor")["id"] == "leather_cuirass"
    village.press(ENTER)
    assert inventory.equipped("armor") is None


def test_equipment_page_fills_and_empties_a_slot(village):
    inventory = village.player.inventory
    open_page(village, "Equipment")
    press_all(village, ENTER, ENTER)
    assert inventory.weapon["id"] == "olive_branch"
    press_all(village, ENTER, pygame.K_DOWN, ENTER)     # "Nothing"
    assert inventory.weapon is None


def test_save_then_load_brings_back_place_and_belongings(village):
    player = village.player
    player.place(16, 12)
    player.facing = "left"
    spot = player.x, player.y
    open_page(village, "Save")
    village.press(ENTER)                                # empty slot: saved at once
    assert save.read("slot1").place == "Village of Kyrillos"

    player.inventory.remove_item("figs")
    press_all(village, ENTER, pygame.K_RIGHT, ENTER)    # Load ...
    press_all(village, pygame.K_RIGHT, ENTER)           # ... Yes
    village.wait_for("Exploration")
    assert len(village.game.state_machine.stack) == 1
    assert village.player is not player
    assert (village.player.x, village.player.y) == spot and village.player.facing == "left"
    assert village.player.inventory.has_item("figs")


def test_overwriting_asks_first_and_starts_on_no(village):
    village.game.save_game("slot1")
    first = save.read("slot1").session
    village.player.hp = 5
    open_page(village, "Save")
    press_all(village, ENTER, ENTER, ENTER)             # Save here → No
    assert save.read("slot1").session == first
    press_all(village, ENTER, ENTER, pygame.K_RIGHT, ENTER)
    assert save.read("slot1").session["stats"]["hp"] == 5


def test_no_saving_in_the_middle_of_a_scene(village):
    village.scene.run_script([{"wait": 10_000}])
    open_page(village, "Save")
    village.press(ENTER)
    assert save.read("slot1").status == save.EMPTY


def test_settings_change_and_persist(village):
    open_page(village, "Settings")
    press_all(village, pygame.K_LEFT, pygame.K_LEFT, pygame.K_UP, pygame.K_RIGHT)
    prefs = village.game.preferences
    assert (prefs.music, prefs.text_speed) == (8, "Normal")
    assert prefs.portraits == "Picture book"
    press_all(village, pygame.K_UP, pygame.K_RIGHT)
    assert prefs.text_speed == "Fast"
    assert type(prefs).load() == prefs


def test_every_portrait_style_of_the_settings_can_be_drawn():
    assert tuple(STYLES) == PORTRAIT_STYLES


def test_a_saved_spot_that_is_blocked_now_falls_back_to_the_spawn(village):
    village.game.save_game("slot1")
    saved = save.read("slot1")
    saved.session["position"] = [4 * 48.0, 6 * 48.0, "up"]      # inside a house
    village.game.load_game(saved)
    feet = village.player.rect
    assert feet.collidelist(village.scene.tile_map.collisions) == -1


def test_a_save_on_a_map_that_is_gone_wakes_up_at_home(village):
    village.game.save_game("slot1")
    saved = save.read("slot1")
    saved.session.update(map="gone", position=[1e6, 1e6, "up"])
    village.game.load_game(saved)
    start = village.scene.tile_map.player_start
    assert village.game.session.current_map == s.HOME_MAP
    assert (village.player.x, village.player.y) == village.player.tile_position(*start)


def test_map_names_fit_the_save_page():
    page = PauseMenu.PAGE_PANEL.w - 2 * PauseMenu.PAGE_MARGIN[0] - laurel().get_width()
    for name in os.listdir(os.path.join(s.DATA_DIR, "maps")):
        place = content.load_map(name.removesuffix(".json"))["display_name"]
        assert font(22).size(f"{place}  Lv 40  ·  123:45")[0] <= page, name


def test_play_time_format():
    assert format_time(65 * 60_000) == "1:05"
