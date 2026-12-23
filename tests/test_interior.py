"""Painted rooms: floors and walls where the tile grid says so, and the light in them."""

from __future__ import annotations

import pygame
import pytest

import settings as s
from systems import content
from systems.interior import Interior
from systems.map_system import TileMap
from systems.sprites.rooms import FLOORS, WALLS
from systems.sprites.tiles import CLAY_ID, GROUND_TYPES, WALL_TOP_ID
from systems.terrain import Terrain

T = s.TILE


def room(floor: int = CLAY_ID, wall: int = 8, **extra) -> TileMap:
    top = WALL_TOP_ID
    return TileMap({"name": "room", "width": 8, "height": 8, "player_start": [3, 5],
                    "ground": [[top] * 8, *[[top, *[wall] * 6, top]] * 2,
                               *[[top, *[floor] * 6, top]] * 4,
                               [top, top, floor, top, top, top, top, top]], **extra})


def picture(tile_map: TileMap) -> pygame.Surface:
    layer = pygame.Surface((tile_map.pixel_width, tile_map.pixel_height))
    tile_map.render(layer, 0, 0)
    return layer


def brightness(layer: pygame.Surface, x: float, y: float) -> float:
    return sum(pygame.transform.average_color(layer, (x * T - 6, y * T - 6, 12, 12))[:3]) / 3


def test_every_indoor_tile_can_be_painted():
    painted = {*FLOORS, *WALLS, WALL_TOP_ID}
    assert painted == {tile_id for tile_id, kind in GROUND_TYPES.items() if kind.indoors}


@pytest.mark.parametrize("floor", sorted(FLOORS))
def test_the_sun_falls_in_at_the_door_and_corners_are_dark(floor):
    layer = picture(room(floor))
    assert brightness(layer, 2.8, 6.6) > brightness(layer, 5.5, 5.4)
    assert brightness(layer, 5.5, 5.4) > brightness(layer, 5.5, 3.1) > 0
    assert layer.get_at((2, 4 * T))[:3] == (0, 0, 0)            # nothing beyond the walls


def test_a_map_sets_how_dim_it_is_and_how_far_the_sun_gets():
    hall = picture(room(ambience={"daylight": {"reach": 9, "lean": 0, "dim": [0.5, 0.5, 0.6]}}))
    plain = picture(room())
    assert brightness(hall, 5.5, 5.4) < brightness(plain, 5.5, 5.4) * 0.7       # beside the sun
    assert brightness(hall, 2.5, 4.6) > brightness(hall, 5.5, 4.6) * 1.4        # deep in the room


def test_furniture_darkens_the_floor_beside_it():
    bench = {"type": "stone_bench", "x": 3, "y": 4, "w": 2, "h": 1}
    with_bench, without = room(objects=[bench]), room()
    foot = with_bench.props[0].footprints[0]
    spot = (foot.right + 5) / T, (foot.bottom - 5) / T
    assert brightness(picture(with_bench), *spot) < brightness(picture(without), *spot) * 0.95


def test_a_rug_lies_in_the_shade_of_the_table_on_it():
    rug = {"type": "rug", "x": 2, "y": 4, "w": 3, "h": 2}
    table = {"type": "table", "x": 2.5, "y": 4.4, "w": 2, "h": 1}
    under = picture(room(objects=[rug])), picture(room(objects=[rug, table]))
    foot = room(objects=[table]).props[0].footprints[0]
    spot = (foot.right + 5) / T, (foot.bottom - 5) / T
    assert brightness(under[1], *spot) < brightness(under[0], *spot) * 0.95


def test_no_dust_indoors():
    assert not room().is_bare(3 * T, 5 * T)


@pytest.mark.parametrize("name", ["kallinos_house", "temple"])
def test_a_map_is_either_outdoors_or_indoors(name):
    data = content.load_map(name)
    assert not Terrain.needed(data)
    assert Interior(data).shape == (data["height"] * T, data["width"] * T)
