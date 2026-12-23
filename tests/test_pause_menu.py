"""The pause menu, played with real key presses on the village map."""

from __future__ import annotations

import pygame
import pytest

import settings as s
from states.pause_menu import PauseMenu
from states.pause_pages import PAGES, format_time
from systems import content, save
from systems.sprites import laurel
from ui.widgets import font

ESC, ENTER = pygame.K_ESCAPE, pygame.K_RETURN


@pytest.fixture
def village(play, unpainted):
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


def spot(rect: pygame.Rect) -> tuple[int, int]:
    """Somewhere in a row, away from what it might show at its right end."""
    return rect.x + rect.w // 3, rect.centery


def click_page(play, title: str):
    """Open the menu if it isn't, click a page's name and return the page."""
    if play.state != "PauseMenu":
        play.press(ESC)
    shell = play.game.state_machine.current
    play.click(spot(shell._nav.rects[[page.title for page in PAGES].index(title)]))
    play.step()
    return shell._page


@pytest.fixture
def played(village, monkeypatch) -> list[str]:
    """The sounds the game asks for from now on."""
    names: list[str] = []
    monkeypatch.setattr(village.game.audio, "play", lambda name, volume=1.0: names.append(name))
    return names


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
    assert (prefs.music, prefs.text_speed) == (8, "Fast")
    assert type(prefs).load() == prefs


# ── With the mouse alone ─────────────────────────────────────────────────────

def test_mouse_over_the_names_previews_until_one_is_clicked(village):
    village.press(ESC)
    shell = village.game.state_machine.current
    names = shell._nav.rects
    village.move_mouse(spot(names[4]))
    assert shell._page.title == "Save" and not shell._inside
    village.press(pygame.K_DOWN)                        # the mouse lies still: keys win
    village.step(5)
    assert shell._page.title == "Settings"

    village.click(spot(names[0]))
    assert shell._page.title == "Items" and shell._inside
    village.move_mouse(spot(names[4]))                  # just passing by
    assert shell._page.title == "Items"
    village.click((5, 5))                               # beside both panels
    assert shell._inside

    village.click(spot(names[2]))                       # nothing to do in there, only to see
    assert shell._page.title == "Status" and not shell._inside
    village.click(shell.PAGE_PANEL.center)
    assert not shell._inside
    village.click(shell.PAGE_PANEL.center, pygame.BUTTON_RIGHT)
    assert village.state == "Exploration"


def test_mouse_eats_and_dresses(village):
    player = village.player
    page = click_page(village, "Items")
    player.hp = 10
    village.click(spot(page._list.rects[0]))
    assert player.hp == 20 and not player.inventory.has_item("figs")
    village.click(spot(page._tabs.rects[1]))
    village.move_mouse(spot(page._tabs.rects[2]))       # only a click changes the category
    village.click(spot(page._list.rects[1]))
    assert player.inventory.equipped("armor")["id"] == "leather_cuirass"
    village.click((600, 300), pygame.BUTTON_RIGHT)      # out of the page...
    assert village.state == "PauseMenu"
    village.click(spot(page._list.rects[1]))            # ...and back into it: only selects
    assert player.inventory.equipped("armor") and page._list.selected == 1
    village.click(spot(page._list.rects[1]))
    assert player.inventory.equipped("armor") is None


def test_mouse_fills_and_empties_a_slot(village):
    inventory = village.player.inventory
    page = click_page(village, "Equipment")
    weapon, _, accessory = (page._slots.rects[i] for i in range(3))
    village.click(spot(weapon))
    village.click(spot(page._choices.rects[0]))
    assert inventory.weapon["id"] == "olive_branch"
    village.click(spot(weapon))
    village.click(spot(page._choices.rects[1]), pygame.BUTTON_RIGHT)
    assert inventory.weapon and not page._choosing
    village.click(spot(weapon))
    village.click(spot(accessory))                      # nothing to put there
    assert not page._choosing
    village.click(spot(weapon))
    village.click(spot(page._choices.rects[1]))         # "Nothing"
    assert inventory.weapon is None


def test_mouse_saves_overwrites_and_loads(village):
    page = click_page(village, "Save")
    answers = village.game.state_machine.current._answer
    village.click(spot(page._list.rects[1]))            # empty: saved at once
    assert save.read("slot2").loadable
    player = village.player
    player.hp = 5
    village.click(spot(page._list.rects[1]))
    village.click(spot(page._actions.rects[0]))         # Save here
    village.click((5, 5))                               # the question stays
    village.click(answers.rects[0].center)              # No
    assert save.read("slot2").session["stats"]["hp"] == player.max_hp
    village.click(spot(page._list.rects[1]))
    village.click(spot(page._list.rects[0]))            # rather that one (empty)
    assert save.read("slot1").session["stats"]["hp"] == 5

    village.click(spot(page._list.rects[1]))
    village.click(spot(page._actions.rects[1]))         # Load
    village.click(answers.rects[1].center)              # Yes
    assert village.state == "Exploration" and village.player.hp == player.max_hp


def test_mouse_pulls_the_volume(village, played, monkeypatch):
    prefs = village.game.preferences
    stored = []
    monkeypatch.setattr(type(prefs), "store", lambda prefs: stored.append(prefs.music))
    page = click_page(village, "Settings")
    bar = page._bars["Music"]
    played.clear()
    village.drag((bar.right, bar.centery), (bar.x - 40, bar.bottom + 30), steps=40)
    assert prefs.music == 0 and stored == [0]           # written once, when let go
    assert played == ["menu_move"] * 10                 # one sound per step
    village.move_mouse((bar.right, bar.centery))        # no longer held
    assert prefs.music == 0

    for x, level in ((bar.right + 8, 10), (bar.x - 8, 0), (bar.x + bar.w // 2, 5)):
        village.click((x, bar.centery))
        assert prefs.music == level
    assert prefs.effects == 10

    village.click((page._bars["Effects"].x, page._bars["Effects"].bottom + 5))
    assert (prefs.music, prefs.effects) == (5, 0)


def test_volume_is_kept_when_the_button_goes_up_unseen(village):
    page = click_page(village, "Settings")
    bar = page._bars["Effects"]
    village.move_mouse(bar.center)
    village.send(pygame.MOUSEBUTTONDOWN, pos=bar.center, button=pygame.BUTTON_LEFT)
    village.move_mouse(bar.midleft)                     # not held any more
    prefs = village.game.preferences
    assert prefs.effects == 5 and type(prefs).load() == prefs


def test_mouse_changes_the_text_speed(village):
    page = click_page(village, "Settings")
    prefs = village.game.preferences
    for step, speed in ((1, "Fast"), (1, "Instant"), (1, "Instant"), (-1, "Fast")):
        village.click(page._arrows[step].center)
        assert prefs.text_speed == speed
    village.click(spot(page._rows.rects[2]))            # the row itself changes nothing
    assert prefs.text_speed == "Fast" and type(prefs).load() == prefs


def test_mouse_quits_to_the_title(village):
    click_page(village, "Quit to Title")
    answers = village.game.state_machine.current._answer
    village.click(answers.rects[1].center, pygame.BUTTON_RIGHT)     # No
    assert village.state == "PauseMenu"
    click_page(village, "Quit to Title")
    village.click(answers.rects[1].center)
    assert village.state == "MainMenu"


def test_a_saved_spot_that_is_gone_now_falls_back_to_the_spawn(village):
    village.game.save_game("slot1")
    saved, tile_map = save.read("slot1"), village.scene.tile_map
    blocked = next(prop for prop in tile_map.props if prop.type == "well").footprints[0].center
    for x, y in (blocked, (tile_map.pixel_width + 300, 300)):       # or beyond the map's edge
        saved.session["position"] = [x, y, "up"]
        village.game.load_game(saved)
        assert (village.player.x, village.player.y) == village.player.tile_position(
            *tile_map.player_start)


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
    for name in content.map_names():
        place = content.load_map(name)["display_name"]
        assert font(22).size(f"{place}  Lv 40  ·  123:45")[0] <= page, name


def test_play_time_format():
    assert format_time(65 * 60_000) == "1:05"
