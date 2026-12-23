"""The maps as places to walk in: paths are free, and everything can be reached on foot."""

from __future__ import annotations

import os
from collections import deque

import pygame
import pytest

import settings as s
from entities.npc import NPC
from entities.player import Player
from systems import content
from systems.map_system import TileMap

MAP_NAMES = sorted(name[:-len(".json")]
                   for name in os.listdir(os.path.join(s.DATA_DIR, "maps"))
                   if name.endswith(".json"))
STEP = s.TILE // 4      # the walk is tried on a grid this fine


class Walk:
    """Every spot of a map that the player can walk to from its start."""

    def __init__(self, map_name: str) -> None:
        self.data = content.load_map(map_name)
        self.tile_map = TileMap(self.data)
        self.feet = self._flood(Player(*self.tile_map.player_start).rect)

    def is_free(self, feet: pygame.Rect) -> bool:
        inside = pygame.Rect(0, 0, self.tile_map.pixel_width, self.tile_map.pixel_height)
        return inside.contains(feet) and feet.collidelist(self.tile_map.collisions) == -1

    def _flood(self, start: pygame.Rect) -> list[pygame.Rect]:
        assert self.is_free(start), "the player starts inside something"
        seen, queue = {start.topleft}, deque([start])
        found = []
        while queue:
            feet = queue.popleft()
            found.append(feet)
            for step in ((STEP, 0), (-STEP, 0), (0, STEP), (0, -STEP)):
                there = feet.move(step)
                if there.topleft not in seen and self.is_free(there):
                    seen.add(there.topleft)
                    queue.append(there)
        return found

    def reaches(self, zone: pygame.Rect, reach: int = 0) -> bool:
        """Whether the player can get to a zone, or within reach of it."""
        return zone.inflate(2 * reach, 2 * reach).collidelist(self.feet) != -1


@pytest.fixture(scope="module", params=MAP_NAMES)
def walk(request) -> Walk:
    return Walk(request.param)


def test_everything_can_be_reached(walk):
    tile_map = walk.tile_map
    for warp in tile_map.warps:
        assert walk.reaches(warp.zone), f"no way to {warp.to_map}"
    for trigger_id, zone in tile_map.triggers.items():
        assert walk.reaches(zone), f"no way to {trigger_id}"
    whole = "section" not in walk.data      # else things beyond the wall are only seen
    for prop in tile_map.props:
        if prop.can_harvest or (prop.examine and whole):
            assert walk.reaches(prop.interaction_rect(), Player.REACH), f"no way to {prop.type}"
    for data in walk.data.get("npcs", []):
        assert walk.reaches(NPC.from_data(data).interaction_rect(), Player.REACH), \
            f"no way to {data['id']}"
    for pickup in walk.data.get("item_pickups", []):
        spot = pygame.Rect(pickup["x"] * s.TILE, pickup["y"] * s.TILE, s.TILE, s.TILE)
        assert walk.reaches(spot), f"no way to {pickup['item_id']}"


def test_nobody_stands_in_a_wall(walk):
    for data in walk.data.get("npcs", []):
        assert walk.is_free(NPC.from_data(data).rect), f"{data['id']} is stuck"
    for name, spawn in walk.tile_map.spawns.items():
        assert walk.is_free(Player(spawn.x, spawn.y).rect), f"spawn {name} is blocked"


def _encloses(corners, point) -> bool:
    """Whether the closed shape through ``corners`` has ``point`` in it."""
    sides = zip(corners, corners[1:] + corners[:1])
    return sum((a.y > point.y) != (b.y > point.y)
               and point.x < a.x + (point.y - a.y) * (b.x - a.x) / (b.y - a.y)
               for a, b in sides) % 2 == 1


def test_paths_are_free_and_lead_somewhere(walk):
    """Nobody plants a tree on a walkway, and nobody treads a path to nowhere."""
    data, tile_map = walk.data, walk.tile_map
    if "section" in data:
        pytest.skip("its paths are those of the whole map")
    paths = [[pygame.Vector2(p) for p in path["points"]] for path in data.get("paths", [])]
    yards = [[pygame.Vector2(p) for p in yard["points"]] for yard in data.get("yards", [])]
    places = [prop.interaction_rect() for prop in tile_map.props] + \
        [warp.zone.inflate(s.TILE, s.TILE) for warp in tile_map.warps] + \
        [pygame.Rect(o["x"] * s.TILE, o["y"] * s.TILE, o["w"] * s.TILE, (o["h"] + 1) * s.TILE)
         for o in data["objects"] if o["type"].endswith("_steps")]
    inside = pygame.Rect(0, 0, tile_map.pixel_width, tile_map.pixel_height)

    for points in paths:
        for start, end in zip(points, points[1:]):
            for step in range(9):
                feet = pygame.Rect(0, 0, s.TILE // 2, s.TILE // 3)
                feet.center = start.lerp(end, step / 8) * s.TILE
                assert not inside.contains(feet) or walk.is_free(feet), \
                    f"blocked at {pygame.Vector2(feet.center) / s.TILE}"
        for end in (points[0], points[-1]):
            others = [p for path in paths + yards if path is not points for p in path]
            assert (not (0 < end.x < tile_map.width and 0 < end.y < tile_map.height)
                    or any(end.distance_to(p) < 3 for p in others)
                    or any(_encloses(yard, end) for yard in yards)
                    or pygame.Rect(end * s.TILE, (1, 1)).collidelist(places) != -1), \
                f"path ends nowhere at {end}"


def test_the_garden_is_shut_in_the_evening():
    """The first chapter stays inside the garden wall."""
    garden = pygame.Rect(1, 5, 26, 12)
    inside = pygame.Rect([value * s.TILE for value in garden])
    assert all(inside.contains(feet) for feet in Walk("tutorial").feet)
