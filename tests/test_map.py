"""TileMap: collisions, triggers, props and the camera, on a tiny hand-made map."""

from __future__ import annotations

import threading

import pygame

import settings as s
from systems import content
from systems.camera import Camera
from systems.map_system import TileMap
from systems.sprites.tiles import CLAY_ID, GRASS_ID, PATH_ID, PLASTER_WALL_ID, WALL_TOP_ID

T = s.TILE


def make_map(**extra) -> TileMap:
    data = {
        "name": "test", "width": 6, "height": 5, "player_start": [1, 1],
        "ground": [[0] * 6, [0, 1, 1, 0, 0, 0], [0] * 6, [0] * 6, [0] * 6],
        **extra,
    }
    return TileMap(data)


def test_size_tiles_and_defaults():
    tile_map = make_map()
    assert (tile_map.pixel_width, tile_map.pixel_height) == (6 * T, 5 * T)
    assert tile_map.display_name == "test"
    assert tile_map.tile_at(T * 1.5, T * 1.5) == PATH_ID
    assert tile_map.tile_at(5, 5) == GRASS_ID
    assert tile_map.tile_at(-5, 5) is None


def test_bare_ground():
    tile_map = make_map()
    assert tile_map.is_bare(T * 1.5, T * 1.5)
    assert not tile_map.is_bare(5, 5)
    assert not tile_map.is_bare(-5, 5)


def test_solid_ground_blocks():
    wall, top, floor = PLASTER_WALL_ID, WALL_TOP_ID, CLAY_ID
    tile_map = make_map(ground=[[top] * 6, [top, wall, wall, wall, wall, top],
                                *[[top, floor, floor, floor, floor, top]] * 2, [top] * 6])
    assert pygame.Rect(T, 2 * T, 4 * T, 2 * T).collidelist(tile_map.collisions) == -1
    for col, row in ((2, 1), (0, 2), (5, 3), (3, 4)):
        assert pygame.Rect(col * T, row * T, T, T).collidelist(tile_map.collisions) != -1


def test_map_edges_are_walls():
    tile_map = make_map()
    inside = pygame.Rect(T, T, T, T)
    assert inside.collidelist(tile_map.collisions) == -1
    width, height = tile_map.pixel_width, tile_map.pixel_height
    for edge in ((-1, T), (width, T), (T, -1), (T, height)):     # one pixel outside
        assert pygame.Rect(edge, (1, 1)).collidelist(tile_map.collisions) != -1


def test_collisions_and_triggers_are_in_pixels():
    tile_map = make_map(collisions=[{"x": 2, "y": 2, "w": 1.5, "h": 1}],
                        triggers=[{"id": "zone", "x": 0.5, "y": 3, "w": 2, "h": 1}])
    assert pygame.Rect(2 * T, 2 * T, T * 3 // 2, T) in tile_map.collisions
    assert tile_map.get_trigger("zone") == pygame.Rect(T // 2, 3 * T, 2 * T, T)
    assert tile_map.get_trigger("elsewhere") is None


def test_sorted_objects_become_props_with_footprints():
    tile_map = make_map(objects=[
        {"type": "boulder", "id": "rock", "x": 1, "y": 2, "w": 2, "h": 2},
        {"type": "bush", "x": 4, "y": 0, "w": 1, "h": 1, "solid": False},
    ])
    rock = tile_map.get_prop("rock")
    assert rock is not None and rock.footprints
    assert all(footprint in tile_map.collisions for footprint in rock.footprints)
    assert rock.depth == max(footprint.bottom for footprint in rock.footprints)

    bush = next(prop for prop in tile_map.props if prop.type == "bush")
    assert all(footprint not in tile_map.collisions for footprint in bush.footprints)


def test_a_shut_gate_blocks_the_way_an_open_one_does_not():
    for variant, free in ((0, True), (1, False)):
        tile_map = make_map(objects=[{"type": "wattle_gate", "x": 2, "y": 2, "w": 2, "h": 1,
                                      "variant": variant}])
        way = pygame.Rect(3 * T, 2 * T, T // 2, T)
        assert (way.collidelist(tile_map.collisions) == -1) == free


def test_fence_runs_split_into_linked_tiles():
    tile_map = make_map(objects=[{"type": "fence", "x": 1, "y": 3, "w": 3, "h": 1},
                                 {"type": "fence", "x": 1, "y": 3, "w": 1, "h": 2}])
    fences = [prop for prop in tile_map.props if prop.type == "fence"]
    assert len(fences) == 4     # 3 + 2 tiles, the shared corner only once


def test_fig_tree_is_harvested_once():
    tile_map = make_map(objects=[{"type": "fig_tree", "x": 1, "y": 1, "w": 3, "h": 3,
                                  "harvest": "figs"}])
    tree = tile_map.props[0]
    ripe = tree.sprite
    assert tree.can_harvest
    assert tree.pick() == "figs"
    assert not tree.can_harvest and tree.pick() is None
    assert tree.sprite is not ripe


def test_a_map_is_painted_once_per_look(monkeypatch):
    painted = []
    paint = TileMap._paint
    monkeypatch.setattr(TileMap, "_paint",
                        lambda self, placed: painted.append(self) or paint(self, placed))
    rock = {"type": "boulder", "x": 1, "y": 2, "w": 2, "h": 2, "condition": {"flag": "quake"}}
    data = {**make_map().data, "name": "painted_once", "objects": [rock]}
    calm = [TileMap(data, lambda condition: condition is None) for _ in range(2)]
    assert len(painted) == 1 and calm[0].props == []
    shaken = TileMap(data, lambda condition: True)
    assert len(painted) == 2 and shaken.props[0].foot


def test_only_the_map_being_painted_is_waited_for(monkeypatch):
    """Not another one; and nobody paints the same map side by side with the background."""
    data, paint = make_map().data, TileMap._paint
    painted, started, go_on = [], threading.Event(), threading.Event()

    def slow_paint(self, placed):
        painted.append(self.name)
        if self.name == "large":
            started.set()
            go_on.wait(5)
        return paint(self, placed)

    monkeypatch.setattr(TileMap, "_paint", slow_paint)
    monkeypatch.setattr(content, "load_map", lambda name: {**data, "name": name})
    ahead, entering = (threading.Thread(target=TileMap.load, args=("large",)) for _ in range(2))
    ahead.start()
    assert started.wait(5)
    entering.start()
    TileMap.load("small")
    assert ahead.is_alive() and entering.is_alive()
    go_on.set()
    ahead.join(5)
    entering.join(5)
    assert painted == ["large", "small"]


def test_a_map_can_be_a_section_of_another(monkeypatch):
    files = {
        "land": {"name": "land", "width": 40, "height": 30, "paths": [
                     {"width": 1, "points": [[0, 12], [40, 12]]}],
                 "objects": [{"type": "bush", "x": 12, "y": 13, "w": 1, "h": 1},
                             {"type": "bush", "x": 1, "y": 1, "w": 1, "h": 1},
                             {"type": "well", "id": "well", "x": 15, "y": 14, "w": 2, "h": 2}],
                 "npcs": [{"id": "someone"}]},
        "yard": {"name": "yard", "section": {"of": "land", "area": [10, 10, 8, 6],
                                             "without": ["well"]},
                 "objects": [{"type": "boulder", "x": 5, "y": 4, "w": 2, "h": 2}]},
    }
    monkeypatch.setattr(content, "load_json", lambda *path: files[path[-1][:-len(".json")]])
    yard = content.load_map("yard")
    assert (yard["name"], yard["width"], yard["height"]) == ("yard", 8, 6)
    assert [(o["type"], o["x"], o["y"]) for o in yard["objects"]] == \
        [("bush", 2, 3), ("boulder", 5, 4)]
    assert yard["paths"][0]["points"] == [[-10, 2], [30, 2]]
    assert "npcs" not in yard


def test_fires_flicker_with_the_clock(monkeypatch):
    fire = make_map(objects=[{"type": "hearth", "x": 1, "y": 1, "w": 2, "h": 2}]).props[0]
    painted = fire.kind.draw.cache_info().misses
    frames = set()
    for ticks in range(0, 1000, 100):
        monkeypatch.setattr(pygame.time, "get_ticks", lambda now=ticks: now)
        frames.add(fire.sprite)
        fire.render(pygame.Surface((6 * T, 5 * T)), 0, 0)
    assert len(frames) > 1
    assert fire.kind.draw.cache_info().misses == painted        # all of them with the map


def test_camera_follows_and_clamps():
    camera = Camera(s.SCREEN_WIDTH * 2, s.SCREEN_HEIGHT * 2)
    camera.follow(0, 0)
    assert (camera.x, camera.y) == (0, 0)
    camera.follow(s.SCREEN_WIDTH, s.SCREEN_HEIGHT)
    assert (camera.x, camera.y) == (s.SCREEN_WIDTH // 2, s.SCREEN_HEIGHT // 2)
    camera.follow(10 ** 6, 10 ** 6)
    assert (camera.x, camera.y) == (s.SCREEN_WIDTH, s.SCREEN_HEIGHT)


def test_camera_centers_small_maps():
    camera = Camera(s.SCREEN_WIDTH - 100, s.SCREEN_HEIGHT - 60)
    camera.follow(0, 0)
    assert (camera.x, camera.y) == (-50, -30)


def test_trees_fade_only_when_leaves_hide_the_player():
    tree = make_map(objects=[{"type": "plane_tree", "x": 0, "y": 0, "w": 6, "h": 5}]).props[0]
    person = pygame.Rect(0, 0, T, T * 3 // 2)

    person.midbottom = (3 * T, 2 * T)           # in the middle of the crown
    tree.update_fade(person, person.bottom)
    assert tree.faded
    person.bottomleft = (0, 0)                  # beside it, only the empty corner overlaps
    tree.update_fade(person.move(0, T // 2), T // 2)
    assert not tree.faded
    person.midbottom = (3 * T, 5 * T + 8)       # in front of the trunk
    tree.update_fade(person, person.bottom)
    assert not tree.faded
