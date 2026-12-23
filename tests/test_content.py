"""The data files: they load, and everything they refer to exists.

These catch typos in JSON (an unknown item id, a map without its script...)
before they turn into a crash halfway through the game.
"""

from __future__ import annotations

import dataclasses
import functools
import os
from collections.abc import Sequence

import pytest

import settings as s
from entities.npc import NPC
from entities.player import Player
from story import load_story
from systems import audio, content, progression
from systems.actions import Action, Move
from systems.battle import ENEMY, PLAYER, Battle
from systems.conditions import validate
from systems.inventory_system import GEAR_STATS, ITEM_TYPES
from systems.map_system import TileMap
from systems.sound.effects import effects
from systems.sound.jingles import JINGLES
from systems.sprites import OBJECT_TYPES
from systems.sprites.backdrops import PLACES
from systems.sprites.battle_poses import POSES, WEAPONS
from systems.sprites.creatures import CREATURES, enemy_poses
from systems.sprites.items import ITEM_GENERATORS
from systems.sprites.status_icons import STATUS_ICONS
from systems.terrain import KINDS
from ui.battle_motions import MOTIONS, motion_name

MAP_NAMES = content.map_names()
sound_effects = functools.cache(lambda: {*effects(), *JINGLES})


def test_start_map_exists():
    assert s.START_MAP in MAP_NAMES


def test_missing_file_gives_a_clear_error():
    with pytest.raises(content.ContentError, match="nowhere.json"):
        content.load_map("nowhere")


def test_items_have_what_the_game_reads():
    for item_id, item in content.items().items():
        assert item["name"] and item["type"] in ITEM_TYPES, item_id
        assert item["description"], item_id
        assert item_id in ITEM_GENERATORS, f"{item_id} has no sprite"
        bonuses = {key.removesuffix("_bonus") for key in item if key.endswith("_bonus")}
        assert bonuses <= set(GEAR_STATS), item_id
        if item["type"] == "weapon":
            assert item_id in WEAPONS, f"{item_id} can't be held"
            check_motion(Action("", power=1, motion=item.get("motion")), PLAYER, POSES)
        elif item["type"] == "consumable":
            check_motion(Action.from_data({"motion": Battle.ITEM_MOTION, **item}), PLAYER, POSES)


def test_enemies_have_stats_sprites_and_known_sounds():
    sounds = sound_effects()
    for enemy_id, enemy in content.enemies().items():
        assert {"name", "hp", "attack", "defense"} <= enemy.keys(), enemy_id
        assert enemy.get("type", "beast") in content.combat_rules()["types"], enemy_id
        assert enemy.get("place") in (None, *PLACES), enemy_id
        assert all(drop["item"] in content.items() for drop in enemy.get("loot", [])), enemy_id
        for stage in (enemy, *enemy.get("phases", [])):
            sprite = stage.get("sprite", enemy_id)
            assert sprite in CREATURES, f"{enemy_id} has no sprite"
            assert stage.get("sound", "hit") in sounds, enemy_id
            for move in stage.get("moves", []):
                check_action(move, Move, extra=set())
                check_motion(Move.from_data(move), ENEMY, enemy_poses(sprite))
                assert move["text"] and move.get("sound", "hit") in sounds, enemy_id
                assert move.get("when", {}).keys() <= set(Move.CONDITIONS), enemy_id
        assert enemy.get("moves", [{}])[0].get("when") is None, f"{enemy_id} may have no move left"


def check_action(data: dict, kind: type[Action], extra: set[str]) -> None:
    """Skills and moves: only known fields, statuses and damage types."""
    rules = content.combat_rules()
    assert data.keys() <= {field.name for field in dataclasses.fields(kind)} | extra, data
    for status in (*data.get("inflict", {}), *data.get("gain", {}), *data.get("cure", ())):
        assert status in rules["statuses"], data
    assert data.get("damage_type") is None or data["damage_type"] in rules["types"], data


def check_motion(action: Action, side: str, poses: Sequence[str]) -> None:
    """Whoever does it can be seen doing it: the motion exists, and all of its poses do."""
    name = motion_name(action, side)
    assert name in MOTIONS, f"{action.text!r} asks for an unknown motion: {name}"
    asked = {key.pose for key in MOTIONS[name].keys} - {None}
    assert asked <= set(poses), f"{action.text!r}: {asked - set(poses)} cannot be painted"


def test_skills_are_complete():
    for skill_id, skill in content.skills().items():
        check_action(skill, Action, extra={"id", "name", "level", "description"})
        check_motion(Action.from_data(skill), PLAYER, POSES)
        assert skill["name"] and skill["description"] and skill["text"], skill_id
        assert 0 <= skill["cost"] <= Player(0, 0).max_menos, skill_id


def test_combat_tables():
    rules = content.combat_rules()
    for strong_against in rules["types"].values():
        assert strong_against.keys() <= rules["types"].keys()
    for status_id, status in rules["statuses"].items():
        assert status["turns"] > 0 and status["name"], status_id
        assert status_id in STATUS_ICONS, f"{status_id} has no icon"
        if "damage" in status or "skip_turn" in status:
            assert len(status["tick"]) == 2, status_id
        assert all(len(status.get(key, ("", ""))) == 2 for key in ("start", "end")), status_id
    assert all(hasattr(Player(0, 0), stat) for stat in rules["levels"]["stats"])
    assert rules["levels"]["stats"].keys() <= progression.STAT_NAMES.keys()
    stages = rules["levels"]["stages"]
    since, ages, tall = zip(*((stage["level"], stage["age"], stage["stature"])
                              for stage in stages))
    assert since[0] == 1 and since[-1] <= rules["levels"]["max"]
    for rising in (since, ages, tall):          # he never shrinks, and every stage shows
        assert list(rising) == sorted(set(rising))
    assert len(stages) <= 3, "growing up is rare, so that it is an event"
    assert all(stage["said"] for stage in stages[1:])


def test_the_first_level_comes_early():
    """The frog and the Elder's summons are enough to grow for the first time."""
    first_steps = content.enemies()["vatrachos"]["xp_reward"] \
        + content.quests()["elders_summons"]["reward"]["xp"]
    assert first_steps >= progression.xp_to_next(1)


def test_quests_can_start_and_end():
    for quest_id, quest in content.quests().items():
        assert quest["title"] and quest["stages"], quest_id
        needed = validate(quest.get("start"))
        for stage in quest["stages"]:
            assert stage["text"], quest_id
            needed |= validate(stage["done"])
        reward = quest.get("reward", {})
        assert reward.keys() <= {"xp", "drachma", "items"}, quest_id
        needed |= set(reward.get("items", []))
        assert needed <= content.items().keys(), quest_id


@pytest.mark.parametrize("map_name", MAP_NAMES)
def test_map_references(map_name):
    data = content.load_map(map_name)
    tile_map = TileMap(data)

    assert data["name"] == map_name
    assert len(tile_map.ground) == data["height"]
    assert all(len(row) == data["width"] for row in tile_map.ground)
    assert all(way.get("kind", "earth") in KINDS
               for way in data.get("paths", []) + data.get("yards", []))
    assert tile_map.music is None or tile_map.music in audio.TRACK_NAMES
    assert tile_map.soundscape is None or tile_map.soundscape in audio.SOUNDSCAPE_NAMES
    assert tile_map.battle_place in (None, *PLACES)

    for obj in data.get("objects", []):
        assert obj["type"] in OBJECT_TYPES, obj
        assert obj.get("harvest", "figs") in content.items(), obj
    for pickup in data.get("item_pickups", []):
        assert pickup["item_id"] in content.items(), pickup
    npc_keys = NPC.LOOK_KEYS | {"id", "name", "x", "y", "color", "facing", "dialogue", "condition"}
    for npc in data.get("npcs", []):
        assert npc.keys() <= npc_keys, npc["id"]
    npc_ids = [npc["id"] for npc in data.get("npcs", [])]
    assert len(npc_ids) == len(set(npc_ids))


@pytest.mark.parametrize("map_name", MAP_NAMES)
def test_story_scripts_are_valid(map_name):
    """Loading checks every command: names of people, items, enemies, labels, maps..."""
    story = load_story(map_name)
    sounds = sound_effects()
    for name, program in story.programs.items():
        assert set(program.values("play_sfx")) <= sounds, name


def test_every_script_file_belongs_to_a_map():
    used = {content.load_map(map_name).get("script") for map_name in MAP_NAMES}
    files = {name[:-len(".json")] for name in os.listdir(os.path.join(s.DATA_DIR, "scripts"))}
    assert files == used - {None}
