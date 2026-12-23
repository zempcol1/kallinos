"""The painted outdoor ground: paths, yards, shadows and what grows in front of things."""

from __future__ import annotations

import pygame

import settings as s
from systems import content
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


COAST = {"points": [[7, -1], [6.6, 3], [7, 9], [14, 9], [14, -1]], "rocks": [[9.5, 3, 0.7]]}


def is_free(tile_map: TileMap, x: float, y: float) -> bool:
    return pygame.Rect(x * T, y * T, 8, 8).collidelist(tile_map.collisions) == -1


def test_the_sea_blocks_the_way_but_not_the_beach():
    tile_map = meadow(sea=[COAST])
    assert all(is_free(tile_map, x, y) for x in (1, 4, 5.5) for y in (0.5, 4, 7))
    assert not any(is_free(tile_map, x, y) for x in (8.4, 10, 11.7) for y in (0.5, 4, 7))
    assert tile_map.is_bare(5.8 * T, 4 * T)             # sand
    assert not tile_map.is_bare(1 * T, 1 * T)           # still grass


def test_the_shore_is_no_straight_line():
    tile_map = meadow(sea=[{"points": [[7, -1], [7, 9], [14, 9], [14, -1]]}])
    edges = {next(x for x in range(4 * T, 12 * T) if not is_free(tile_map, x / T, y / T))
             for y in range(0, 7 * T, 8)}
    assert max(edges) - min(edges) >= 8


def test_the_water_moves(monkeypatch):
    tile_map = meadow(sea=[COAST])
    looks = []
    for now in range(0, 3000, 300):
        monkeypatch.setattr(pygame.time, "get_ticks", lambda now=now: now)
        looks.append(picture(tile_map))
    water, land = pygame.Rect(8 * T, T, 3 * T, 6 * T), pygame.Rect(0, 0, 4 * T, 8 * T)
    assert len({pygame.image.tobytes(look.subsurface(water), "RGB") for look in looks}) > 5
    assert len({pygame.image.tobytes(look.subsurface(land), "RGB") for look in looks}) == 1


def test_a_jetty_leads_over_the_water():
    tile_map = meadow(sea=[COAST], objects=[{"type": "jetty", "x": 6, "y": 5, "w": 5, "h": 2}])
    assert all(is_free(tile_map, x, 5.7) for x in (6.5, 8, 10))
    assert not is_free(tile_map, 11.2, 5.7) and not is_free(tile_map, 9, 4.6)


def test_a_section_knows_only_the_sea_it_reaches(monkeypatch):
    files = {"land": {"name": "land", "width": 40, "height": 12, "sea": [
                 {"points": [[32, -1], [32, 13], [42, 13], [42, -1]], "rocks": [[36, 5, 1]]}]},
             "inland": {"name": "inland", "section": {"of": "land", "area": [0, 0, 12, 8]}},
             "coast": {"name": "coast", "section": {"of": "land", "area": [24, 2, 12, 8]}}}
    monkeypatch.setattr(content, "load_json", lambda *path: files[path[-1][:-len(".json")]])
    assert "sea" not in content.load_map("inland")
    sea = content.load_map("coast")["sea"][0]
    assert sea["points"][0] == [8, -3] and sea["rocks"] == [[12, 3, 1]]
