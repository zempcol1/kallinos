"""Exploring: doors between maps, things that stay taken, people who react to the story.

Uses two tiny made-up rooms, so these tests don't depend on the real maps.
"""

from __future__ import annotations

import pygame
import pytest

from systems import content
from systems.sprites.tiles import PLANK_ID      # quick to draw, unlike open ground

NPC = {"id": "sage", "name": "Sage", "x": 5, "y": 5, "color": [90, 90, 90]}


def room(name: str, **extra) -> dict:
    return {"name": name, "width": 8, "height": 8, "player_start": [2, 2],
            "ground": [[PLANK_ID] * 8 for _ in range(8)], **extra}


@pytest.fixture
def rooms(monkeypatch) -> dict[str, dict]:
    """The maps the game can load; tests add keys to them before entering."""
    maps = {
        "hall": room("hall", spawns={"door": {"x": 3, "y": 6, "facing": "up"}}),
        "yard": room("yard", spawns={"hall": {"x": 3, "y": 1}},
                     warps=[{"x": 3, "y": 0, "w": 1, "h": 0.5, "facing": "up",
                             "to_map": "hall", "to_spawn": "door"}]),
    }
    monkeypatch.setattr(content, "load_map", maps.__getitem__)
    return maps


def enter(play, map_name: str, spawn: str | None = None) -> None:
    machine = play.game.state_machine
    machine.change("exploration", {"map": map_name, "spawn": spawn})
    play.step(60)       # faded in


def test_walking_into_a_door_changes_the_map(play, rooms):
    enter(play, "yard", "hall")
    play.hold((pygame.K_DOWN,), 5)
    assert play.game.session.current_map == "yard"      # walking away from the door
    play.hold((pygame.K_UP,), 60)
    play.step(60)
    assert play.game.session.current_map == "hall"
    assert play.game.session.current_spawn == "door"
    assert play.player.facing == "up"
    assert play.player.rect.collidepoint(play.player.tile_position(3, 6))


def test_a_locked_door_says_why_once(play, rooms):
    rooms["yard"]["warps"][0].update(condition={"flag": "has_key"}, locked=["It is locked."])
    enter(play, "yard", "hall")
    play.hold((pygame.K_UP,), 60)
    assert play.state == "Dialogue"
    play.advance_dialogue()
    play.hold((pygame.K_UP,), 20)
    assert play.state == "Exploration"                  # still at the door: not again

    play.game.session.set_flag("has_key")
    play.hold((pygame.K_UP,), 5)
    play.step(60)
    assert play.game.session.current_map == "hall"


def test_pickups_and_harvests_stay_taken(play, rooms):
    rooms["hall"].update(
        item_pickups=[{"item_id": "figs", "x": 2, "y": 2, "color": [90, 60, 90]}],
        objects=[{"type": "fig_tree", "x": 4, "y": 2, "w": 3, "h": 3, "harvest": "figs"}])
    enter(play, "hall")
    play.press(pygame.K_e)
    tree = play.scene.tile_map.props[0]
    tree.interact(play.scene)
    assert play.player.inventory.count("figs") == 2

    enter(play, "yard")
    enter(play, "hall")
    play.press(pygame.K_e)
    assert play.player.inventory.count("figs") == 2
    assert not play.scene.tile_map.props[0].can_harvest


def test_people_answer_by_story_progress(play, rooms):
    rooms["hall"]["npcs"] = [{**NPC, "x": 2, "y": 3, "dialogue": [
        {"condition": {"flag": "greeted"}, "lines": ["You again.", ["Kallinos", "Me again."]]},
        {"lines": ["Who are you?"], "set_flag": "greeted"},
    ]}]
    enter(play, "hall")
    said = []
    play.scene.push_dialogue = lambda lines, on_complete=None: said.append(lines)
    play.press(pygame.K_e)
    play.press(pygame.K_e)
    del play.scene.push_dialogue
    assert said == [[("Sage", "Who are you?")],
                    [("Sage", "You again."), ("Kallinos", "Me again.")]]


def test_only_one_dialogue_opens_in_a_frame(play, rooms):
    rooms["yard"]["warps"][0].update(condition={"flag": "has_key"}, locked=["It is locked."])
    rooms["yard"]["npcs"] = [{**NPC, "x": 4, "y": 0, "dialogue": ["Hello."]}]
    enter(play, "yard", "hall")
    play.player.y = play.scene.tile_map.warps[0].zone.bottom + 6    # one step from the door
    play.player.facing = "right"
    play.held.add(pygame.K_UP)
    keys = [pygame.event.Event(pygame.KEYDOWN, key=key)
            for key in (pygame.K_e, pygame.K_RETURN, pygame.K_ESCAPE)]
    play.game.step(keys, 60)
    assert [type(state).__name__ for state in play.game.state_machine.stack] == [
        "Exploration", "Dialogue"]
    assert play.game.state_machine.current._pages[0].text == "Hello."


def test_conditions_decide_who_and_what_is_on_a_map(play, rooms):
    gone = {"not": {"flag": "raid_over"}}
    rooms["hall"].update(npcs=[{**NPC, "condition": gone}],
                         objects=[{"type": "well", "x": 4, "y": 4, "w": 2, "h": 2,
                                   "condition": gone}])
    enter(play, "hall")
    assert play.scene.get_npc("sage") and play.scene.tile_map.props
    play.game.session.set_flag("raid_over")
    enter(play, "hall")
    assert play.scene.get_npc("sage") is None and not play.scene.tile_map.props


def test_objects_can_be_examined(play, rooms):
    rooms["hall"]["objects"] = [{"type": "well", "x": 2, "y": 2, "w": 2, "h": 2,
                                 "examine": ["The water is cold and clear."]}]
    enter(play, "hall")
    play.press(pygame.K_e)
    assert play.state == "Dialogue"


def test_what_lies_flat_on_the_ground_can_be_examined(play, rooms):
    rooms["hall"]["objects"] = [
        {"type": "puddle", "x": 2, "y": 3, "w": 2, "h": 1, "examine": ["It has not rained."]},
        {"type": "puddle", "x": 5, "y": 3, "w": 2, "h": 1}]
    enter(play, "hall")
    play.player.facing = "down"
    play.press(pygame.K_e)
    assert play.state == "Dialogue"
    assert len(play.scene.tile_map.flat_things) == 1    # the other has nothing to say


def test_the_closest_of_several_things_is_used(play, rooms):
    rooms["hall"].update(
        npcs=[{**NPC, "x": 2, "y": 3, "dialogue": ["Hello."]}],
        objects=[{"type": "well", "x": 3, "y": 2, "w": 2, "h": 2, "examine": ["A well."]}])
    enter(play, "hall")
    assert play.scene._find_target() is play.scene.get_npc("sage")
    play.player.facing = "right"
    assert play.scene._find_target() is play.scene.tile_map.props[0]


def test_the_intro_toast_shows_on_the_first_visit_only(play, rooms):
    rooms["hall"]["intro_toast"] = "The next morning..."
    enter(play, "hall")
    assert play.scene._toasts.current.text == "The next morning..."
    enter(play, "hall")
    assert play.scene._toasts.current is None


def test_news_come_along_through_a_door_but_not_into_another_journey(play, rooms):
    enter(play, "yard", "hall")
    play.scene.show_toast("Level 2!", heading="You are getting stronger")
    play.scene.show_toast("New skill: Quick Jabs")
    play.hold((pygame.K_UP,), 60)
    play.step(60)
    assert play.game.session.current_map == "hall"
    assert [toast.text for toast in play.scene._toasts._waiting] == [
        "Level 2!", "New skill: Quick Jabs"]
    enter(play, "hall")
    assert play.scene._toasts.current is None


def test_leaving_through_a_door_starts_no_other_scene(play, rooms):
    zone = {"x": 3, "y": 0, "w": 1, "h": 0.5}
    rooms["yard"]["triggers"] = [{"id": "z", **zone, "once": True,
                                  "script": [{"set_flag": "started"}, {"wait": 500}]}]
    enter(play, "yard", "hall")
    play.player.place(3, 0.1)           # still below the zone, one step away
    play.step(2)
    play.hold((pygame.K_UP,), 60)
    play.step(60)
    assert play.game.session.current_map == "hall"
    assert not play.game.session.get_flag("started")
