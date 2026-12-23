"""The painted outdoor ground: paths, yards, shadows and what grows in front of things."""

from __future__ import annotations

import pygame

import settings as s
from systems.map_system import TileMap
from systems.sprites.tiles import CLAY_ID
from systems.terrain import Terrain

T = s.TILE


def meadow(**extra) -> TileMap:
    """An open field without a tile grid: grass wherever nothing else is said."""
    return TileMap({"name": "meadow", "width": 12, "height": 8, "player_start": [1, 1], **extra})


def picture(tile_map: TileMap) -> pygame.Surface:
    layer = pygame.Surface((tile_map.pixel_width, tile_map.pixel_height))
    tile_map.render(layer, 0, 0)
    return layer


def test_paths_and_yards_are_bare_ground():
    tile_map = meadow(paths=[{"width": 1.6, "points": [[0, 2], [6, 2.5], [12, 2]]}],
                      yards=[{"kind": "slabs", "points": [[2, 5], [6, 5], [6, 7.5], [2, 7.5]]}])
    for x, y in ((1, 2.1), (6, 2.5), (11, 2.1), (4, 6.2)):
        assert tile_map.is_bare(x * T, y * T), (x, y)
    for x, y in ((6, 0.3), (10, 6), (0.3, 4.2)):
        assert not tile_map.is_bare(x * T, y * T), (x, y)
    assert not tile_map.is_bare(-5, -5)


def test_a_path_has_no_straight_border():
    tile_map = meadow(paths=[{"width": 2, "points": [[0, 4], [12, 4]]}])
    tops = {next(y for y in range(8 * T) if tile_map.is_bare(x, y)) for x in range(20, 360, 4)}
    assert max(tops) - min(tops) >= 5


def test_things_darken_the_ground_and_stand_in_the_grass():
    tree = {"type": "plane_tree", "x": 2, "y": 0, "w": 6, "h": 6}
    with_tree, without = meadow(objects=[tree]), meadow()
    foot = with_tree.props[0].footprints[0]
    beside = pygame.Rect(foot.right, foot.bottom - 8, 24, 10)
    shaded, plain = (sum(pygame.transform.average_color(picture(m), beside)[:3])
                     for m in (with_tree, without))
    assert shaded < plain * 0.9


def test_interiors_have_no_terrain():
    assert not Terrain.needed({"width": 3, "height": 1, "ground": [[CLAY_ID] * 3]})
    assert Terrain.needed({"width": 3, "height": 1})
