"""Procedural pixel-art sprites for Kallinos.

Everything is generated in code at logical resolution (16px tiles) and
scaled by ``settings.SCALE``. Generators are cached, so calling them every
frame is cheap.
"""

from systems.sprites.backdrops import combat_backdrop, ground_shadow
from systems.sprites.battle_poses import POSE_HANDS, battle_pose
from systems.sprites.characters import DIRECTIONS, WALK_FRAMES, character, character_shadow
from systems.sprites.creatures import ENEMY_IDLE_FRAMES, enemy
from systems.sprites.icons import app_icon, continue_arrow, interact_bubble
from systems.sprites.items import item
from systems.sprites.looks import PLAYER_LOOK, Look
from systems.sprites.objects import GROUND, OBJECT_TYPES, OVERHEAD, SORTED, ObjectType
from systems.sprites.ornaments import fret_corner, laurel, meander, medallion, wreath
from systems.sprites.pixel_art import clear_cache, light_pool, scale, silhouette
from systems.sprites.portraits import PORTRAIT_SIZE, portrait
from systems.sprites.tiles import (
    GROUND_TYPES, GroundType, dirt_path, earth, grass, missing_tile,
)

__all__ = [
    "DIRECTIONS", "ENEMY_IDLE_FRAMES", "GROUND", "GROUND_TYPES", "OBJECT_TYPES", "OVERHEAD",
    "PLAYER_LOOK", "PORTRAIT_SIZE", "POSE_HANDS", "SORTED", "WALK_FRAMES", "GroundType", "Look",
    "ObjectType", "app_icon", "battle_pose", "character", "character_shadow", "clear_cache",
    "combat_backdrop", "continue_arrow", "dirt_path", "earth", "enemy", "fret_corner", "grass",
    "ground_shadow", "interact_bubble", "item", "laurel", "light_pool", "meander",
    "medallion", "missing_tile", "portrait", "scale", "silhouette", "wreath",
]
