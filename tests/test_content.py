"""The data files: they load, and everything they refer to exists.

These catch typos in JSON (an unknown item id, a map without its script...)
before they turn into a crash halfway through the game.
"""

from __future__ import annotations

import dataclasses
import functools
import os

import pygame
import pytest

import settings as s
from entities.player import Player
from story import load_story
from systems import audio, content
from systems.actions import Action, Move
from systems.conditions import validate
from systems.inventory_system import ITEM_TYPES
from systems.map_system import TileMap
from systems.sound.effects import effects
from systems.sprites import OBJECT_TYPES
from systems.sprites.backdrops import PLACES
from systems.sprites.battle_poses import WEAPONS
from systems.sprites.creatures import ENEMY_GENERATORS
from systems.sprites.items import ITEM_GENERATORS
from systems.sprites.status_icons import STATUS_ICONS
from systems.terrain import KINDS

MAP_NAMES = sorted(name[:-len(".json")]
                   for name in os.listdir(os.path.join(s.DATA_DIR, "maps"))
                   if name.endswith(".json"))
sound_effects = functools.cache(effects)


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
        assert item["type"] != "weapon" or item_id in WEAPONS, f"{item_id} can't be held"


def test_enemies_have_stats_sprites_and_known_sounds():
    sounds = sound_effects()
    for enemy_id, enemy in content.enemies().items():
        assert {"name", "hp", "attack", "defense"} <= enemy.keys(), enemy_id
        assert enemy.get("type", "beast") in content.combat_rules()["types"], enemy_id
        assert enemy.get("place") in (None, *PLACES), enemy_id
        assert all(drop["item"] in content.items() for drop in enemy.get("loot", [])), enemy_id
        for stage in (enemy, *enemy.get("phases", [])):
            assert stage.get("sprite", enemy_id) in ENEMY_GENERATORS, f"{enemy_id} has no sprite"
            assert stage.get("sound", "hit") in sounds, enemy_id
            for move in stage.get("moves", []):
                check_action(move, Move, extra=set())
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


def test_skills_are_complete():
    for skill_id, skill in content.skills().items():
        check_action(skill, Action, extra={"id", "name", "level", "description"})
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


def test_quests_can_start_and_end():
    for quest_id, quest in content.quests().items():
        assert quest["title"] and quest["stages"], quest_id
        needed = validate(quest.get("start"))
        for stage in quest["stages"]:
            assert stage["text"], quest_id
            needed |= validate(stage["done"])
        needed |= set(quest.get("reward", {}).get("items", []))
        assert needed <= content.items().keys(), quest_id


@pytest.mark.parametrize("map_name", [name for name in MAP_NAMES if content.load_map(name).get("paths")])
def test_paths_are_free_and_lead_somewhere(map_name):
    """Nobody plants a tree on a walkway, and nobody treads a path to nowhere."""
    data = content.load_map(map_name)
    tile_map = TileMap(data)
    paths = [[pygame.Vector2(p) for p in path["points"]] for path in data["paths"]]
    places = [prop.interaction_rect() for prop in tile_map.props] + \
        [warp.zone for warp in tile_map.warps] + \
        [pygame.Rect(o["x"] * s.TILE, o["y"] * s.TILE, o["w"] * s.TILE, (o["h"] + 1) * s.TILE)
         for o in data["objects"] if o["type"] == "stone_steps"]
    yards = [[pygame.Vector2(p) for p in yard["points"]] for yard in data.get("yards", [])]

    for points in paths:
        for start, end in zip(points, points[1:]):
            for step in range(9):
                spot = start.lerp(end, step / 8) * s.TILE
                feet = pygame.Rect(0, 0, s.TILE // 2, s.TILE // 3)
                feet.center = spot
                inside = pygame.Rect(0, 0, tile_map.pixel_width, tile_map.pixel_height)
                if inside.contains(feet):
                    assert feet.collidelist(tile_map.collisions) == -1, f"blocked at {spot / s.TILE}"
        for end in (points[0], points[-1]):
            others = [p for path in paths + yards if path is not points for p in path]
            assert (not (0 < end.x < tile_map.width and 0 < end.y < tile_map.height)
                    or any(end.distance_to(p) < 3 for p in others)
                    or pygame.Rect(end * s.TILE, (1, 1)).collidelist(places) != -1), \
                f"path ends nowhere at {end}"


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
    npc_ids = [npc["id"] for npc in data.get("npcs", [])]
    assert len(npc_ids) == len(set(npc_ids))


@pytest.mark.parametrize("map_name", MAP_NAMES)
def test_story_scripts_are_valid(map_name):
    """Loading checks every command: names of people, items, enemies, labels, maps..."""
    story = load_story(map_name)
    sounds = sound_effects().keys()
    for name, program in story.programs.items():
        assert set(program.values("play_sfx")) <= sounds, name


def test_every_script_file_belongs_to_a_map():
    used = {content.load_map(map_name).get("script") for map_name in MAP_NAMES}
    files = {name[:-len(".json")] for name in os.listdir(os.path.join(s.DATA_DIR, "scripts"))}
    assert files == used - {None}
