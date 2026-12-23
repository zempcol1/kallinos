"""End-to-end: the game played headlessly through real key presses.

The fight needs no seeded dice: Kallinos (35 HP, 3–6 damage a hit with the
branch) outlasts the Vátrachos (18 HP, about 4 a hit), and at 1 HP he always
falls to its first move, a lunge that never misses.
"""

from __future__ import annotations

import pygame

from game.starts import session_at
from systems import content

ROUND_FRAMES = 160      # both combatants' messages have played out


def reach_free_roam(play) -> None:
    """New game, through the intro, until Niko has vanished and the player may walk."""
    play.start_new_game()
    play.wait_for("Dialogue")
    play.advance_dialogue()
    play.wait_for_script()


def pick_up_branch(play) -> None:
    branch = next(pickup for pickup in play.scene._pickups if pickup.item_id == "olive_branch")
    stand_below(play, branch.interaction_rect())
    play.press(pygame.K_e, settle=2)


def stand_below(play, thing: pygame.Rect, gap: int = -4) -> None:
    """Right in front of something, looking at it (a negative gap: just inside its reach)."""
    feet = play.player.rect
    play.player.x += thing.centerx - feet.centerx
    play.player.y += thing.bottom + gap - feet.top
    play.player.facing = "up"
    play.step(2)


def walk_into_boulder_zone(play) -> None:
    zone = play.scene.tile_map.get_trigger("boulder_zone")
    play.player.x, play.player.y = zone.left + 10, zone.bottom - 14
    play.step(2)


def leave_for(play, to_map: str) -> None:
    """Walk through the door to a map, until that map has faded in."""
    door = next(warp for warp in play.scene.tile_map.warps if warp.to_map == to_map)
    down = door.facing == "down"
    stand_below(play, door.zone, gap=6)
    if down:
        play.player.y += door.zone.top - 6 - play.player.rect.bottom
    play.hold((pygame.K_DOWN if down else pygame.K_UP,), 60)
    play.step(60)


def assert_start_is_true(play, name: str) -> None:
    """The starting point of the F1 menu gives what a player really has on arriving there."""
    real = play.game.session
    start = session_at([entry["name"] for entry in content.starts()].index(name))
    assert start.current_map == real.current_map and start.current_spawn == real.current_spawn
    assert (start.player.level, start.player.xp) == (real.player.level, real.player.xp)
    assert start.player.inventory.to_dict() == real.player.inventory.to_dict()
    side_paths = {flag for flag in real.flags if "fig_tree" in flag}
    here = {flag for flag in real.flags if flag.split(":")[1:2] == [real.current_map]
            and flag not in start.flags}                # set since they arrived
    assert start.flags == {flag: value for flag, value in real.flags.items()
                           if flag not in side_paths | here}


def talk_to(play, npc_id: str) -> None:
    """Walk up to somebody and hear them out."""
    stand_below(play, play.scene.get_npc(npc_id).interaction_rect())
    play.press(pygame.K_e, settle=2)
    assert play.state == "Dialogue"
    play.advance_dialogue()
    play.step(2)


def fight_until_over(play, key: int = pygame.K_RETURN, limit: int = 40) -> None:
    """Attack every round (and confirm the result screen) until combat closes."""
    for _ in range(limit):
        if play.state != "Combat":
            return
        play.press(key, settle=ROUND_FRAMES)
    raise AssertionError("combat never ended")


def test_title_menu(play):
    assert play.state == "MainMenu"
    play.press(pygame.K_SPACE)                  # skips the intro, selects nothing
    play.press(pygame.K_DOWN)
    play.press(pygame.K_RETURN)                 # Continue: nothing to load yet
    assert play.state == "MainMenu"
    play.press(pygame.K_DOWN)
    play.press(pygame.K_RETURN)                 # Quit
    assert not play.game.running


def test_the_mouse_starts_a_new_game(play):
    menu = play.game.state_machine.current._menu
    play.click((480, 270))                      # skips the intro, selects nothing
    play.step()
    play.click(menu.rects[1].center)            # Continue: nothing to load yet
    assert play.state == "MainMenu" and menu.choice == "Continue"
    play.click((5, 5))
    assert play.state == "MainMenu"
    play.click(menu.rects[0].center)
    play.wait_for("Prologue")
    play.click((480, 270))
    play.click((480, 270), pygame.BUTTON_RIGHT)         # only Esc skips it all
    assert play.state == "Prologue" and play.game.running


def test_tutorial_from_title_to_village(play):
    reach_free_roam(play)
    scene, player = play.scene, play.player
    assert play.state == "Exploration"
    assert play.game.session.current_map == "tutorial"
    assert not scene.get_npc("niko").visible

    # Walking: held keys move the player, walls stop them
    start = (player.x, player.y)
    play.hold((pygame.K_LEFT,), 30)
    assert player.x < start[0] and player.y == start[1] and player.facing == "left"
    play.hold((pygame.K_UP, pygame.K_d), 20)
    assert player.facing == "up_right"

    # The boulder without a weapon: a warning, and a step back out of the zone
    walk_into_boulder_zone(play)
    assert play.state == "Dialogue"
    play.advance_dialogue()
    zone = scene.tile_map.get_trigger("boulder_zone")
    assert not player.rect.colliderect(zone)

    # The branch is picked up and equipped; a fig tree gives figs once
    pick_up_branch(play)
    assert player.inventory.weapon["id"] == "olive_branch"
    fig_tree = next(prop for prop in scene.tile_map.props if prop.type == "fig_tree")
    stand_below(play, fig_tree.interaction_rect())
    play.press(pygame.K_e, settle=2)
    play.press(pygame.K_e, settle=2)
    assert player.inventory.count("figs") == 1

    # Doros has something to say, and stays where he is
    talk_to(play, "doros")

    # Back to the boulder, armed: reveal, then the fight
    walk_into_boulder_zone(play)
    play.advance_dialogue()
    assert play.state == "Combat"
    play.step(60)                                   # battle intro

    for _ in range(4):
        play.press(pygame.K_DOWN)
    play.press(pygame.K_RETURN)                     # Flee: not from the tutorial fight
    assert play.state == "Combat"

    play.press(pygame.K_UP)
    play.press(pygame.K_UP)
    play.press(pygame.K_RETURN, settle=ROUND_FRAMES)    # Defend, then the frog's lunge
    hurt = player.hp
    assert 0 < hurt < player.max_hp

    for _ in range(3):
        play.press(pygame.K_DOWN)
    play.press(pygame.K_RETURN)                     # Item
    play.press(pygame.K_RETURN, settle=ROUND_FRAMES)    # Figs
    assert not player.inventory.has_item("figs")
    assert player.hp > hurt - 5                     # healed, minus one more lunge

    fight_until_over(play)
    assert player.hp > 0 and player.xp == 10

    # Niko drops out of the tree, the olive shimmers, the chapter card appears
    play.wait_for("Dialogue")
    assert scene.get_npc("niko").visible
    play.advance_dialogue()
    play.wait_for("TitleCard")
    play.step(80)
    play.press(pygame.K_RETURN)

    # The next morning at home: everything Kallinos earned came along
    assert play.state == "Exploration"
    session = play.game.session
    assert session.current_map == "kallinos_house"
    assert player.xp == 10 and player.inventory.has_item("olive_branch")
    assert_start_is_true(play, "Home: the next morning")
    play.wait_for("Dialogue")                       # Mother
    play.advance_dialogue()

    # A nap in bed heals
    player.hp = 1
    stand_below(play, play.scene.tile_map.get_prop("kallinos_bed").interaction_rect())
    play.press(pygame.K_e, settle=60)
    play.press(pygame.K_e, settle=2)                # finish typing, if it still is
    play.press(pygame.K_e, settle=200)
    assert play.state == "Exploration" and player.hp == player.max_hp

    # Out of the door, to Elder Theron: a new quest, and he goes inside
    leave_for(play, "village")
    assert_start_is_true(play, "Village: off to the Elder")
    talk_to(play, "elder_theron")
    play.wait_for_script()
    assert play.scene._quests.active and not play.scene.get_npc("elder_theron").visible
    leave_for(play, "temple")
    assert_start_is_true(play, "Temple: the Elder waits")
    talk_to(play, "elder_theron")
    assert not play.scene._quests.active and player.level == 2
    leave_for(play, "village")
    assert_start_is_true(play, "Village: after the temple")
    assert play.scene.get_npc("elder_theron") is None

    play.press(pygame.K_ESCAPE)
    assert play.state == "PauseMenu"
    play.press(pygame.K_UP)                         # Quit to Title is the last page
    play.press(pygame.K_RETURN)
    play.press(pygame.K_RIGHT)
    play.press(pygame.K_RETURN)                     # Yes
    assert play.state == "MainMenu"

    # The village was auto-saved on arrival: Continue picks it up
    play.press(pygame.K_SPACE)
    assert play.game.session.player is player
    play.press(pygame.K_RETURN)
    play.wait_for("Exploration")
    assert play.game.session.current_map == "village"
    assert play.player is not player
    assert play.player.level == 2 and play.player.inventory.weapon["id"] == "olive_branch"


def test_defeat_then_retry_restores_the_checkpoint(play):
    reach_free_roam(play)
    pick_up_branch(play)
    play.player.hp = 1
    walk_into_boulder_zone(play)
    play.advance_dialogue()
    play.step(60)
    fight_until_over(play)
    assert play.state == "GameOver"

    play.step(60)                                   # the screen ignores keys at first
    play.press(pygame.K_e)                          # Retry
    assert play.state == "Exploration"
    assert play.game.session.current_map == "tutorial"
    assert play.player.hp == play.player.max_hp
    assert not play.player.inventory.has_item("olive_branch")


def test_defeat_then_back_to_the_title(play):
    reach_free_roam(play)
    pick_up_branch(play)
    play.player.hp = 1
    walk_into_boulder_zone(play)
    play.advance_dialogue()
    play.step(60)
    fight_until_over(play, key=pygame.K_SPACE)
    play.step(60)
    play.click(play.game.state_machine.current._menu.rects[1].center)       # Main Menu
    assert play.state == "MainMenu"
