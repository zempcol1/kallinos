"""Story scripts: the JSON commands, their checks, triggers and choices.

Played on a tiny made-up room, so these tests don't depend on the real story.
"""

from __future__ import annotations

import random

import pygame
import pytest

from story import Story
from systems import content
from systems.script_commands import Names
from systems.script_runner import ScriptError, compile_script
from systems.sprites.tiles import PLANK_ID      # quick to draw, unlike open ground

NAMES = Names(npcs={"niko"}, props={"tree"}, zones={"zone"}, scripts={"intro"})


@pytest.fixture
def world(monkeypatch) -> dict:
    """The room's map (``world["map"]``) and script file (``world["story"]``), to fill in."""
    room = {"name": "room", "script": "room", "width": 40, "height": 20, "player_start": [2, 2],
            "ground": [[PLANK_ID] * 40 for _ in range(20)],
            "spawns": {"corner": {"x": 9, "y": 8, "facing": "left"}},
            "objects": [{"type": "boulder", "id": "rock", "x": 8, "y": 1, "w": 2, "h": 2}],
            "npcs": [{"id": "niko", "name": "Niko", "x": 5, "y": 5, "color": [200, 120, 80]}]}
    data = {"map": room, "story": {}}
    monkeypatch.setattr(content, "load_map", lambda name: data["map"])
    monkeypatch.setattr(content, "load_script", lambda script_id: data["story"])
    return data


def enter(play) -> None:
    play.game.state_machine.change("exploration", {"map": "room"})
    play.step(60)       # faded in


def run(play, *commands) -> list[bool]:
    """Start an inline script; the returned list fills when it has ended."""
    done: list[bool] = []
    play.scene.run_script(list(commands), lambda: done.append(True))
    return done


# ── Checks at load time ──────────────────────────────────────────────────────

@pytest.mark.parametrize("commands, problem", [
    ([{"syy": []}], r"test\[0\]: unknown command 'syy', did you mean 'say'"),
    ([{"toast": "hi"}, {"wait": 5, "for": 3}], r"test\[1\] \(wait\): unknown key \['for'\]"),
    ([{"move": "niko"}], r"\(move\): missing \['path'\]"),
    ([{"move": "nobody", "path": [[1, 1]]}], "unknown person 'nobody'"),
    ([{"say": ["Niko", "Hi"]}], "expected lines"),
    ([{"say": [["Niko", "Hi"], ["Niko", "Hi", "hungry"]]}], "unknown mood 'hungry'"),
    ([{"choice": [["Yes"], ["No"]], "ask": ["Niko", "Well?", "hungry"]}], "unknown mood 'hungry'"),
    ([{"goto": "nowhere"}], "there is no label 'nowhere'"),
    ([{"label": "a"}, {"label": "a"}], "used twice"),
    ([{"give_item": "excalibur"}], "unknown item 'excalibur'"),
    ([{"give_item": "figs", "count": 0}], "a whole number above 0, not 0"),
    ([{"flash": 0}], "ms above 0, not 0"),
    ([{"start_combat": "hydra"}], "unknown enemy 'hydra'"),
    ([{"shimmer": "rock", "ms": 100}], "unknown map object id 'rock'"),
    ([{"if": {"flagg": "x"}, "then": []}], "exactly one of"),
    ([{"if": {"has_item": "excalibur"}, "then": []}], "unknown item"),
    ([{"if": {"flag": "x"}, "then": [{"wait": "long"}]}], r"\[0\] \(if\).then\[0\] \(wait\)"),
    ([{"choice": [["Only one"]], "ask": ["", "?"]}], "at least two options"),
    ([{"warp": "atlantis"}], "atlantis.json"),
    ([{"warp": "village", "spawn": "moon"}], "has no spawn 'moon'"),
    ([{"fade_out": 500}], "takes no arguments"),
    ([42], "a command is an object or a word"),
])
def test_mistakes_are_reported_with_their_place(commands, problem):
    with pytest.raises(ScriptError, match=problem):
        compile_script(commands, "test", NAMES)


def test_story_checks_everything_that_starts_a_script(world):
    room, broken = world["map"], {"script": "missing"}
    for key, entry in (("triggers", {"id": "zone", "x": 0, "y": 0, "w": 1, "h": 1, **broken}),
                       ("npcs", {"id": "sage", "dialogue": [broken]}),
                       ("objects", {"type": "well", "examine": [broken]})):
        with pytest.raises(ScriptError, match="there is no script 'missing'"):
            Story({**room, key: [entry]})
    world["story"] = {"on_enter": [broken]}
    with pytest.raises(ScriptError, match="there is no script 'missing'"):
        Story(room)


def test_story_checks_what_people_and_things_say(world):
    room, line = world["map"], ["Niko", "Hi", "hungry"]
    for key, entry in (("npcs", {"id": "sage", "dialogue": ["Hello.", line]}),
                       ("npcs", {"id": "sage", "dialogue": [{"lines": [line]}]}),
                       ("objects", {"type": "well", "examine": [line]}),
                       ("warps", {"to_map": "room", "locked": [line]})):
        with pytest.raises(ScriptError, match="unknown mood 'hungry'"):
            Story({**room, key: [entry]})
    with pytest.raises(ScriptError, match="needs a script or a list of lines"):
        Story({**room, "npcs": [{"id": "sage", "dialogue": [{"set_flag": "met"}]}]})
    with pytest.raises(ScriptError, match="bare lines can't stand beside reactions"):
        Story({**room, "npcs": [{"id": "sage", "dialogue": ["Hello.", {"lines": ["Hi."]}]}]})


@pytest.mark.parametrize("key, entry", [
    ("npcs", {"id": "sage"}), ("objects", {"type": "well"}), ("collisions", {}),
    ("item_pickups", {}), ("warps", {"to_map": "room"}),
])
def test_story_checks_every_condition_of_the_map(world, key, entry):
    for condition, problem in (({"flags": "met"}, "needs exactly one of"),
                               ({"has_item": "sword"}, "unknown item")):
        with pytest.raises(ScriptError, match=problem):
            Story({**world["map"], key: [{**entry, "condition": condition}]})
        said = {"id": "sage", "dialogue": [{"lines": ["Hi."], "condition": condition}]}
        with pytest.raises(ScriptError, match=problem):
            Story({**world["map"], "npcs": [said]})


# ── Flow ─────────────────────────────────────────────────────────────────────

def test_branches_labels_and_flags(play, world):
    enter(play)
    flags = play.game.session.flags
    done = run(play,
               {"set_flag": "met"},
               {"if": {"flag": "met"}, "then": [{"add_to_flag": "helped"}],
                "else": [{"set_flag": "wrong"}]},
               {"add_to_flag": "helped", "amount": 2},
               {"if": {"flag": "helped", "at_least": 3}, "then": "far"},
               {"set_flag": "wrong"},
               {"label": "far"},
               {"set_flag": "side", "value": "niko"},
               "end",
               {"set_flag": "wrong"})
    assert done and not play.scene.script_running
    assert flags["met"] and flags["helped"] == 3 and flags["side"] == "niko"
    assert "wrong" not in flags


def test_a_script_can_run_another_and_go_on(play, world):
    world["story"] = {"scripts": {
        "outer": [{"run": "inner"}, {"set_flag": "order", "value": "outer"}],
        "inner": [{"wait": 100}, {"set_flag": "order", "value": "inner"}, {"wait": 100}]}}
    enter(play)
    play.scene.run_script("outer")
    play.step(10)
    assert play.game.session.get_flag("order") == "inner" and play.scene.script_running
    play.step(10)
    assert play.game.session.get_flag("order") == "outer" and not play.scene.script_running


def test_the_player_has_no_control_while_a_script_runs(play, world):
    enter(play)
    x = play.player.x
    done = run(play, {"wait": 500})
    play.hold((pygame.K_RIGHT,), 20)
    assert play.player.x == x and not done
    play.step(20)
    play.hold((pygame.K_RIGHT,), 5)
    assert play.player.x > x and done


def test_choice_takes_the_picked_branch(play, world):
    enter(play)
    done = run(play, {"choice": [["Help Niko", [{"set_flag": "helped", "value": "niko"}]],
                                 ["Help Doros", [{"set_flag": "helped", "value": "doros"}]],
                                 ["Say nothing"]],
                      "ask": ["Niko", "Whom do you help first?"]})
    play.press(pygame.K_e)              # finishes the typing, picks nothing yet
    assert play.state == "Dialogue"
    play.press(pygame.K_DOWN)
    play.press(pygame.K_e)
    assert done and play.game.session.get_flag("helped") == "doros"


def test_answers_can_be_clicked(play, world):
    enter(play)
    run(play, {"choice": [["Yes", [{"set_flag": "said", "value": "yes"}]],
                          ["No", [{"set_flag": "said", "value": "no"}]]], "ask": ["Niko", "Well?"]})
    play.step()
    play.click((5, 5))                  # finishes the typing
    play.click((5, 5))                  # beside the answers: still waiting
    assert play.state == "Dialogue"
    play.click(play.game.state_machine.current._options.rects[1].center)
    assert play.state == "Exploration" and play.game.session.get_flag("said") == "no"
    play.click((480, 270))              # nothing on the map answers to the mouse
    assert play.state == "Exploration"


def test_a_line_can_change_the_face_of_its_speaker(play, world, monkeypatch):
    moods = []
    monkeypatch.setattr("states.dialogue.draw_portrait",
                        lambda surface, frame, look, mouth, lids, mood: moods.append(mood))
    enter(play)
    run(play, {"say": [["Niko", "Ha!", "laughing"], ["Niko", "Hm."]]})
    play.step()
    assert set(moods) == {"laughing"}
    play.press(pygame.K_SPACE)      # shows the whole line
    play.press(pygame.K_SPACE)
    assert moods[-1] is None


def test_long_lines_go_on_in_the_next_box(play, world):
    enter(play)
    story = " ".join(["A very long story about a frog."] * 20)
    run(play, {"say": [["Niko", story, "bold"]]})
    pages = play.game.state_machine.current._pages
    assert len(pages) > 1 and all(len(page.rows) <= 4 for page in pages)
    assert {page.mood for page in pages} == {"bold"}
    assert " ".join(page.text for page in pages) == story
    play.advance_dialogue()
    assert not play.scene.script_running


# ── People, items, screen ────────────────────────────────────────────────────

def test_people_walk_turn_vanish_and_drop(play, world):
    enter(play)
    niko, player = play.scene.get_npc("niko"), play.player
    done = run(play,
               {"move": "niko", "path": [[6, 5]]},
               {"face": "niko", "to": "player"},
               {"move": "player", "path": [[2, 4], [3, 4]]},
               {"face": "player", "to": "up"},
               {"hide": "niko", "ms": 100},
               {"place": "niko", "at": [4, 7], "facing": "right"},
               {"show": "niko"},
               {"drop": "niko", "tiles": 1})
    play.step(400)
    assert done
    assert (player.x, player.y) == player.tile_position(3, 4) and player.facing == "up"
    assert not player.moving
    assert (niko.x, niko.y) == niko.tile_position(4, 7) and niko.facing == "right"
    assert niko.visible and niko.alpha == 255 and niko.lift == 0


def test_items_xp_and_healing(play, world):
    enter(play)
    player = play.player
    player.hp = 1
    run(play, {"give_item": "figs", "count": 3}, {"take_item": "figs"}, {"give_xp": 4},
        {"heal": 5})
    assert player.inventory.count("figs") == 2 and player.xp == 4 and player.hp == 6
    run(play, {"heal": "full"})
    assert player.hp == player.max_hp
    run(play, {"give_xp": player.xp_to_next})
    news = [toast.text for toast in play.scene._toasts._waiting]
    assert player.level == 2 and "Level 2!" in news
    assert len(news) > news.index("Level 2!") + 1           # the skill that comes with it


def test_screen_effects_play_out_and_leave_no_trace(play, world):
    enter(play)
    camera, rock = play.scene._camera, play.scene.tile_map.get_prop("rock")
    before = (camera.x, camera.y)
    done = run(play, {"camera_pan": [30, 8], "ms": 200}, {"shake": 200}, {"flash": 100},
               {"shimmer": "rock", "ms": 300}, "fade_out", {"wait": 50}, "fade_in",
               {"play_music": "garden"})
    play.step(12)
    assert camera.x > before[0]
    play.step(200)
    assert done and rock.glow == 0
    assert (camera.x, camera.y) == before


# ── Fights ───────────────────────────────────────────────────────────────────

FIGHT = ({"start_combat": "vatrachos", "on_flee": [{"set_flag": "result", "value": "fled"}, "end"]},
         {"set_flag": "result", "value": "won"})


def test_winning_a_fight_goes_on(play, world, monkeypatch):
    monkeypatch.setattr(random, "random", lambda: 0.0)      # nobody misses
    enter(play)
    run(play, *FIGHT)
    assert play.state == "Combat"
    play.step(60)
    play.game.state_machine.current._battle.enemy.hp = 1
    play.press(pygame.K_RETURN, settle=300)             # the blow, then the spoils
    play.press(pygame.K_RETURN, settle=5)
    assert play.state == "Exploration"
    assert play.game.session.get_flag("result") == "won"


@pytest.mark.parametrize("commands, result", [(FIGHT, "fled"),
                                              (({"start_combat": "vatrachos"}, FIGHT[1]), False)])
def test_fleeing_takes_its_branch_or_ends_the_script(play, world, monkeypatch, commands, result):
    monkeypatch.setattr(random, "random", lambda: 0.0)      # the lucky end of every roll
    enter(play)
    done = run(play, *commands)
    play.step(60)
    play.press(pygame.K_UP)             # wraps around to Flee
    play.press(pygame.K_RETURN)
    play.wait_for("Exploration")
    play.step(5)
    assert done
    assert play.game.session.get_flag("result") == result


# ── What starts scripts ──────────────────────────────────────────────────────

def test_on_enter_plays_the_first_match_once(play, world):
    world["story"] = {
        "on_enter": [{"script": "later", "condition": {"flag": "seen"}},
                     {"script": "first", "once": True}],
        "scripts": {"first": [{"add_to_flag": "first"}], "later": [{"add_to_flag": "later"}]}}
    enter(play)
    enter(play)
    flags = play.game.session.flags
    assert flags["first"] == 1 and "later" not in flags
    flags["seen"] = True
    enter(play)
    assert flags["later"] == 1


def test_on_load_sets_the_scene_before_it_is_seen(play, world):
    world["story"] = {"on_load": [{"script": "gone", "condition": {"flag": "vanished"}}],
                      "scripts": {"gone": [{"hide": "niko"}]}}
    play.game.session.set_flag("vanished")
    play.game.state_machine.change("exploration", {"map": "room"})
    assert not play.scene.get_npc("niko").visible and not play.scene.script_running


def test_triggers_fire_when_walked_into(play, world):
    world["map"]["triggers"] = [{"id": "zone", "x": 4, "y": 2, "w": 2, "h": 1, "script": "hey"}]
    world["story"] = {"scripts": {"hey": [{"add_to_flag": "hey"}, {"step_back": "zone"}]}}
    enter(play)
    player, zone = play.player, play.scene.tile_map.get_trigger("zone")
    play.hold((pygame.K_RIGHT,), 60)
    count = play.game.session.get_flag("hey")
    assert count >= 1 and not player.rect.colliderect(zone)
    play.step(30)
    assert play.game.session.get_flag("hey") == count       # standing outside: quiet

    world["map"]["triggers"][0]["once"] = True
    play.game.session.flags.clear()
    enter(play)
    play.hold((pygame.K_RIGHT,), 200)
    assert play.game.session.get_flag("hey") == 1


def test_warp_and_title_card_arrive_at_a_spawn(play, world):
    enter(play)
    run(play, "fade_out", {"warp": "room", "spawn": "corner"})
    play.step(120)
    player = play.player
    assert (player.x, player.y) == player.tile_position(9, 8) and player.facing == "left"

    player.place(2, 2)
    run(play, {"title_card": "The Raid", "to_map": "room", "spawn": "corner"})
    assert play.state == "TitleCard"
    play.step(80)
    play.press(pygame.K_RETURN)
    assert play.game.session.current_spawn == "corner"


# ── Scenes that are left, interrupted or come back ───────────────────────────

@pytest.mark.parametrize("scripts", [
    {"ambush": [{"start_combat": "vatrachos"}, {"set_flag": "won"}]},
    {"ambush": [{"run": "fight"}, {"set_flag": "won"}],
     "fight": [{"start_combat": "vatrachos"}]}])
def test_fleeing_lets_a_once_script_play_again(play, world, monkeypatch, scripts):
    monkeypatch.setattr(random, "random", lambda: 0.0)
    world["story"] = {"on_enter": [{"script": "ambush", "once": True}], "scripts": scripts}
    enter(play)
    play.wait_for("Combat")
    play.step(60)
    play.press(pygame.K_UP)
    play.press(pygame.K_RETURN)
    play.wait_for("Exploration")
    play.step(5)
    assert not play.scene.script_running and not play.game.session.get_flag("won")
    enter(play)
    play.wait_for("Combat", limit=100)


@pytest.mark.parametrize("commands", [["fade_out"], [{"warp": "room"}], [{"run": "talk"}]])
def test_on_load_scripts_may_only_set_the_scene(world, commands):
    world["story"] = {"on_load": [{"script": "setup"}],
                      "scripts": {"setup": commands, "talk": [{"say": [["", "Hello."]]}]}}
    with pytest.raises(ScriptError, match="on_load"):
        Story(world["map"])


def test_music_set_by_a_script_survives_dialogue(play, world, monkeypatch):
    enter(play)
    played = []
    monkeypatch.setattr(play.game.audio, "play_music", played.append)
    run(play, {"play_music": "battle"}, {"say": [["", "Hush."]]}, {"wait": 50})
    play.advance_dialogue()
    assert played == ["battle", "battle"]


def test_a_walk_left_unfinished_ends_with_its_script(play, world):
    enter(play)
    run(play, {"move": "player", "path": [[20, 10]], "wait": False})
    play.step(5)
    spot = play.player.x, play.player.y
    run(play, {"wait": 500})
    play.step(20)
    assert (play.player.x, play.player.y) == spot
