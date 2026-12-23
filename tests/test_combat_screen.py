"""The combat screen: menus, playback and the level-up card, through key presses."""

from __future__ import annotations

import json

import pygame
import pytest

from entities.enemy import Enemy
from entities.player import Player
from systems import content
from systems.battle import ENEMY
from systems.sprites.creatures import HURT, IDLE
from ui import battle_hud as hud
from ui.battle_motions import MOTIONS
from ui.widgets import font, wrap_text

DUMMY = {"id": "dummy", "name": "Dummy", "hp": 200, "attack": 3, "defense": 0, "xp_reward": 100,
         "crit_chance": 0, "moves": [{"text": "It waits."}]}


@pytest.fixture
def fight(play):
    """Start a fight with ``fight(**enemy)``; returns the combat state."""
    def start(**enemy):
        play.won = []
        play.game.state_machine.change("exploration", {"map": "village"})
        play.game.state_machine.push("combat", {
            "player": play.player, "enemy": Enemy({**DUMMY, **enemy}),
            "on_victory": lambda: play.won.append(True)})
        play.step(60)
        return play.game.state_machine.current
    return start


def finish_round(play, combat, limit: int = 600) -> None:
    for _ in range(limit):
        if play.state != "Combat" or combat._phase != combat.PHASE_PLAYBACK:
            return
        play.step()
    raise AssertionError("the round never ended")


def test_a_skill_needs_menos(play, fight):
    combat = fight()
    for key in (pygame.K_DOWN, pygame.K_RETURN, pygame.K_RETURN):    # Skills → Wild Swing
        play.press(key)
    assert combat._phase == combat.PHASE_LIST and combat._battle.turn == 0
    play.press(pygame.K_ESCAPE)
    assert combat._phase == combat.PHASE_CHOOSE

    combat._battle.menos = 10
    for key in (pygame.K_RETURN, pygame.K_RETURN):
        play.press(key)
    finish_round(play, combat)
    assert combat._battle.turn == 1 and combat._battle.menos == 6


def test_back_closes_the_list(play, fight):
    combat = fight()
    for key in (pygame.K_DOWN, pygame.K_RETURN, pygame.K_UP, pygame.K_RETURN):
        play.press(key)
    assert combat._phase == combat.PHASE_CHOOSE


def test_confirm_skips_through_a_round(play, fight):
    combat = fight()
    play.press(pygame.K_RETURN)
    for _ in range(6):
        if combat._phase == combat.PHASE_PLAYBACK:
            play.press(pygame.K_SPACE, settle=0)
    assert combat._phase == combat.PHASE_CHOOSE


def test_the_mouse_plays_a_round(play, fight):
    combat = fight()
    actions, rows = combat._actions, combat._list
    play.click(hud.PLAYER_PANEL.center)                 # beside the menu
    assert combat._phase == combat.PHASE_CHOOSE

    play.click(actions.rects[combat.ACTIONS.index(combat.SKILLS)].center)
    assert combat._phase == combat.PHASE_LIST
    play.click(rows.rects[1].center, pygame.BUTTON_RIGHT)
    assert combat._phase == combat.PHASE_CHOOSE

    play.click(actions.rects[combat.ACTIONS.index(combat.ATTACK)].center)
    assert combat._phase == combat.PHASE_PLAYBACK
    for _ in range(6):
        if combat._phase == combat.PHASE_PLAYBACK:
            play.click(hud.PLAYER_PANEL.center)         # skips ahead
    assert combat._phase == combat.PHASE_CHOOSE and combat._battle.turn == 1


def test_a_stunned_player_loses_the_turn_without_choosing(play, fight):
    combat = fight(moves=[{"text": "CROAK!", "inflict": {"stun": 1}, "when": {"until_turn": 1}},
                          {"text": "It waits.", "when": {"from_turn": 2}}])
    play.press(pygame.K_RETURN)
    finish_round(play, combat)
    assert combat._battle.turn == 2 and not combat._battle.player_stunned


def test_victory_shows_a_card_per_level_then_reports_back(play, fight):
    combat = fight(hp=1)
    play.player.learn_skill("quick_jabs")
    combat._battle.menos = 10
    while play.state == "Combat" and combat._phase != combat.PHASE_VICTORY:     # may miss
        play.press(pygame.K_RETURN, settle=80)
    level_ups = combat._reward.level_ups[:]
    assert len(level_ups) == 2 and play.player.level == 3 and combat._level == 1
    for _ in level_ups:
        play.press(pygame.K_RETURN, settle=10)          # shows the rest of the page...
        assert combat._shown.done and not play.won
        play.press(pygame.K_RETURN, settle=10)          # ...and turns it
        assert combat._phase == combat.PHASE_LEVEL_UP
        assert combat._level == 3                       # the plate rose with the bar before
    play.press(pygame.K_RETURN)
    play.press(pygame.K_RETURN)
    assert play.state == "Exploration" and play.won == [True]


def test_saved_stats_survive_json():
    player = Player(0, 0)
    stats = {name: getattr(player, name) for name in Player.SAVED_STATS}
    assert json.loads(json.dumps(stats)) == stats


def test_two_keys_in_one_frame_close_the_fight_only_once(play, fight):
    combat = fight(hp=1, xp_reward=0)
    while combat._phase != combat.PHASE_VICTORY:    # an attack may miss
        play.press(pygame.K_RETURN)
        finish_round(play, combat)
    play.step(300)
    keys = [pygame.event.Event(pygame.KEYDOWN, key=key) for key in (pygame.K_RETURN, pygame.K_e)]
    play.game.step(keys, 16)
    play.step(2)
    assert play.won == [True]
    assert play.state == "Exploration" and play.game.running


def test_the_enemy_shows_what_happens_to_it(play, fight):
    stage = fight()._stage
    assert stage._pose(ENEMY)[0] == IDLE
    stage.act(ENEMY, MOTIONS["lunge"])
    assert stage._pose(ENEMY)[0] == "squat"
    stage.hit(ENEMY, 3)
    assert stage._pose(ENEMY)[0] == HURT                # a blow interrupts its attack
    play.step(60)
    assert stage._pose(ENEMY)[0] == IDLE


def test_names_and_descriptions_fit_the_panels():
    name_width = hud.LIST_PANEL.w - hud.MENU_TEXT_X - hud.PADDING - font(24).size("x99")[0]
    text_width = hud.LIST_PANEL.w - 2 * hud.PADDING
    supplies = [item for item in content.items().values() if item["type"] == "consumable"]
    for entry in [*content.skills().values(), *supplies]:
        assert font(30).size(entry["name"])[0] <= name_width, entry["name"]
        assert len(wrap_text(entry["description"], font(24), text_width)) <= 3, entry["name"]
    for foe in content.enemies().values():
        assert font(30).size(foe["name"])[0] <= hud.ENEMY_PANEL.w - 2 * hud.PADDING, foe["name"]
