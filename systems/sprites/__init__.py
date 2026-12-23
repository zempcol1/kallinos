"""Procedural pixel-art sprites for Kallinos.

Everything is generated in code at canvas size (old art still at 16 px per tile, scaled
by ``settings.SCALE``). Generators are cached, so calling them every frame is cheap.
"""

from systems.sprites.backdrops import SHADOW_BELOW, cast_shadow, combat_backdrop
from systems.sprites.battle_poses import READY, STRIKE, STRUCK, battle_pose
from systems.sprites.characters import DIRECTIONS, WALK_FRAMES, character, character_shadow
from systems.sprites.creatures import ENEMY_IDLE_FRAMES, enemy
from systems.sprites.icons import app_icon, continue_arrow, interact_bubble
from systems.sprites.items import item
from systems.sprites.looks import PLAYER_LOOK, Look
from systems.sprites.objects import GROUND, OBJECT_TYPES, OVERHEAD, SORTED, ObjectType
from systems.sprites.ornaments import fret_corner, laurel, meander, medallion, wreath
from systems.sprites.pixel_art import clear_cache, light_pool, scale, silhouette
from systems.sprites.portrait_profiles import MOODS
from systems.sprites.portraits import PORTRAIT_SIZE, portrait
from systems.sprites.tiles import GROUND_TYPES, GroundType

__all__ = [
    "DIRECTIONS", "ENEMY_IDLE_FRAMES", "GROUND", "GROUND_TYPES", "MOODS", "OBJECT_TYPES",
    "OVERHEAD", "PLAYER_LOOK", "PORTRAIT_SIZE", "READY", "SHADOW_BELOW", "SORTED", "STRIKE",
    "STRUCK", "WALK_FRAMES", "GroundType", "Look", "ObjectType", "app_icon", "battle_pose",
    "cast_shadow", "character", "character_shadow", "clear_cache", "combat_backdrop",
    "continue_arrow", "enemy", "fret_corner", "interact_bubble", "item", "laurel", "light_pool",
    "meander", "medallion", "portrait", "scale", "silhouette", "wreath",
]
