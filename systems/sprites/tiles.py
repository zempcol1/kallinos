"""The ground tile ids used in map JSON, and how each of them behaves.

Nothing is drawn in tiles: outdoors ``systems/terrain.py`` paints the ground of a map as one
picture, indoors ``systems/interior.py`` paints its floors and walls. A map is one or the other.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GroundType:
    """How one ground tile id behaves.

    Attributes:
        name: for people (error messages, tools).
        indoors: a floor or wall of a room.
        solid: blocks movement (walls, later deep water and cliffs).
    """

    name: str
    indoors: bool = False
    solid: bool = False


GRASS_ID, PATH_ID, EARTH_ID, COBBLE_ID = 0, 1, 2, 3
CLAY_ID, PLANK_ID, MARBLE_ID = 4, 5, 6
WALL_TOP_ID, PLASTER_WALL_ID, TEMPLE_WALL_ID = 7, 8, 9

GROUND_TYPES: dict[int, GroundType] = {
    GRASS_ID: GroundType("grass"),
    PATH_ID: GroundType("path"),
    EARTH_ID: GroundType("earth"),
    COBBLE_ID: GroundType("cobble"),
    CLAY_ID: GroundType("clay floor", indoors=True),
    PLANK_ID: GroundType("plank floor", indoors=True),
    MARBLE_ID: GroundType("marble floor", indoors=True),
    WALL_TOP_ID: GroundType("wall top", indoors=True, solid=True),
    PLASTER_WALL_ID: GroundType("plaster wall", indoors=True, solid=True),
    TEMPLE_WALL_ID: GroundType("temple wall", indoors=True, solid=True),
}
