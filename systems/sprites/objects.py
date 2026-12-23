"""Registry of map object types: how each is drawn, layered and collided with."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import pygame

import settings as s
from systems.sprites import (
    animals,
    crops,
    dwellings,
    fireside,
    furniture,
    home,
    house,
    joinery,
    masonry,
    plants,
    sanctuary,
    shrines,
    structures,
    temple,
    trees,
    village,
    wall_things,
    weaving,
    yard,
)

# Layers, bottom to top
GROUND = "ground"      # baked under characters (walls, houses, doors)
SORTED = "sorted"      # depth-sorted with characters (trees, bushes, fences)
OVERHEAD = "overhead"  # baked above characters

Rect = tuple[int, int, int, int]
Shapes = list[tuple[str, Rect]]


@dataclass(frozen=True)
class ObjectType:
    """How one map object type looks and behaves.

    All geometry is relative to the object's top-left, in units of ``pixel`` canvas
    pixels: 1 for art on the single pixel grid, ``settings.SCALE`` for older art.

    Attributes:
        draw: ``(w, h, variant) -> scaled sprite``. Tiled types get ``(links, variant)``.
        layer: ``GROUND``, ``SORTED`` or ``OVERHEAD``.
        footprint: ``(w, h) -> rects`` that block movement, added to the map's
            collisions automatically. For sorted objects the lowest footprint
            edge is the depth line: characters below it are drawn in front.
        shadow: ``(w, h, variant) -> [(kind, rect)]`` ground shadow shapes,
            kind ``"ellipse"`` or ``"rect"``. May reach outside the object.
        tiled: drawn tile by tile, each tile linking to same-type neighbours
            as ``links = (north, east, south, west)`` (fences).
        see_through: fades while the player stands behind it (tree crowns).
        harvestable: ``draw`` accepts ``ripe=False`` for the picked look.
        options: extra map JSON keys passed to ``draw`` as keywords (a house's
            ``door`` column).
        frames: animation frames; with more than one, ``draw`` takes ``frame=``.
        frame_ms: how long each frame shows.
        light: ``(radius, color)`` of the light it casts around it (fires).
        pixel: size of one art pixel. Types at 1 get a cast shadow in their own shape
            (``shadow`` is not needed) and a foot that grows into the ground.
        foot: what gathers around the base (see ``systems/terrain.py``): ``"grass"``
            (whatever grows there), ``"litter"`` (fallen leaves), ``"needles"`` (of a pine)
            or None (stands on legs).
        height: how tall a boxy thing (house, wall) stands above its footprint, in canvas
            px, for its shadow. None = upright and flat, casts its own outline (trees).
        smoke: where smoke rises from it, in px from the sprite's top-left corner.
    """

    draw: Callable[..., pygame.Surface]
    layer: str = GROUND
    footprint: Callable[..., list[Rect]] | None = None
    shadow: Callable[..., Shapes] | None = None
    tiled: bool = False
    see_through: bool = False
    harvestable: bool = False
    options: tuple[str, ...] = ()
    frames: int = 1
    frame_ms: int = 150
    light: tuple[int, tuple[int, int, int]] | None = None
    pixel: int = s.SCALE
    foot: str | None = "grass"
    height: int | None = None
    smoke: tuple[int, int] | None = None

    def options_from(self, data: dict) -> dict:
        """The ``options`` this map object entry sets, as keywords for ``draw``."""
        return {key: data[key] for key in self.options if key in data}


OBJECT_TYPES: dict[str, ObjectType] = {
    # Buildings
    "house": ObjectType(house.house, SORTED, house.house_footprint,
                        structures.building_shadow, see_through=True, options=("door",)),
    "temple": ObjectType(temple.temple, SORTED, temple.temple_footprint,
                         structures.building_shadow, see_through=True),
    "stone_wall": ObjectType(structures.stone_wall, shadow=structures.stone_wall_shadow),
    "fence": ObjectType(structures.fence_piece, SORTED, structures.fence_footprint,
                        structures.fence_shadow, tiled=True),
    "farmhouse": ObjectType(dwellings.farmhouse, SORTED, dwellings.farmhouse_footprint,
                            see_through=True, options=("door",), pixel=1, height=66,
                            smoke=dwellings.SMOKE),
    "terrace_wall": ObjectType(masonry.terrace_wall, GROUND, masonry.terrace_footprint, pixel=1),
    "stone_steps": ObjectType(masonry.stone_steps, GROUND, masonry.steps_footprint, pixel=1),
    "field_wall": ObjectType(masonry.field_wall, SORTED, masonry.field_wall_footprint,
                             tiled=True, pixel=1, height=16),
    "wattle_gate": ObjectType(joinery.wattle_gate, SORTED, joinery.gate_footprint, pixel=1),
    # Village
    "well": ObjectType(yard.well, SORTED, yard.well_footprint, pixel=1, height=24),
    "stone_bench": ObjectType(yard.stone_bench, SORTED, yard.bench_footprint, pixel=1,
                               foot=None, height=16),
    "firewood": ObjectType(yard.firewood, SORTED, yard.stack_footprint, pixel=1, height=20),
    "amphorae": ObjectType(yard.amphorae, SORTED, yard.jars_footprint, pixel=1),
    "sign": ObjectType(village.sign, SORTED, furniture.post_footprint, furniture.post_shadow),
    "notice_board": ObjectType(village.notice_board, SORTED, furniture.base_footprint,
                               structures.small_shadow),
    "herm": ObjectType(shrines.herm, SORTED, shrines.shrine_footprint, pixel=1),
    "household_altar": ObjectType(shrines.household_altar, SORTED,
                                  shrines.household_altar_footprint, pixel=1, height=20,
                                  smoke=shrines.ALTAR_SMOKE),
    "votive_shrine": ObjectType(shrines.votive_shrine, SORTED, shrines.shrine_footprint,
                                pixel=1),
    "bronze_tripod": ObjectType(village.bronze_tripod, SORTED, furniture.post_footprint,
                                furniture.post_shadow),
    "pithoi": ObjectType(yard.pithoi, SORTED, yard.pithoi_footprint, pixel=1),
    "olive_press": ObjectType(village.olive_press, SORTED, furniture.base_footprint,
                              structures.small_shadow),
    "beehives": ObjectType(village.beehives, SORTED, furniture.base_footprint,
                           structures.small_shadow),
    "grape_arbor": ObjectType(village.grape_arbor, SORTED, village.arbor_footprint,
                              village.arbor_shadow, see_through=True),
    "market_stall": ObjectType(village.market_stall, SORTED, village.stall_footprint,
                               village.stall_shadow, see_through=True),
    "donkey": ObjectType(animals.donkey, SORTED, animals.donkey_footprint, pixel=1, foot=None,
                         frames=animals.DONKEY_FRAMES, frame_ms=animals.DONKEY_FRAME_MS),
    # Interiors: home
    "rug": ObjectType(weaving.rug, pixel=1, foot=None),
    "bed": ObjectType(home.bed, SORTED, home.bed_footprint, pixel=1, foot=None,
                      height=16),
    "table": ObjectType(home.table, SORTED, home.table_footprint, pixel=1, foot=None,
                        height=14),
    "stool": ObjectType(home.stool, SORTED, home.stool_footprint, pixel=1, foot=None,
                        height=12),
    "hearth": ObjectType(fireside.hearth, SORTED, fireside.hearth_footprint, pixel=1, foot=None,
                         height=10, smoke=fireside.HEARTH_SMOKE, frames=fireside.FIRE_FRAMES,
                         frame_ms=fireside.FIRE_FRAME_MS, light=fireside.HEARTH_LIGHT),
    "shelf": ObjectType(home.shelf, SORTED, home.shelf_footprint, pixel=1, foot=None,
                        height=20),
    "loom": ObjectType(weaving.loom, SORTED, weaving.loom_footprint, pixel=1, foot=None,
                       height=14),
    "wool_basket": ObjectType(weaving.wool_basket, SORTED, weaving.basket_footprint, pixel=1,
                              foot=None, height=16),
    "chest": ObjectType(home.chest, SORTED, home.chest_footprint, pixel=1, foot=None,
                        height=18, harvestable=True),
    "grain_jars": ObjectType(home.grain_jars, SORTED, home.grain_jars_footprint,
                             pixel=1, foot=None, height=34),
    "quern": ObjectType(home.quern, SORTED, home.quern_footprint, pixel=1, foot=None,
                        height=9),
    "toys": ObjectType(home.toys, SORTED, home.toys_footprint, pixel=1, foot=None,
                       height=4),
    "lampstand": ObjectType(fireside.lampstand, SORTED, fireside.lampstand_footprint, pixel=1,
                            foot=None, height=4, frames=fireside.FIRE_FRAMES,
                            frame_ms=fireside.FIRE_FRAME_MS, light=fireside.LAMP_LIGHT),
    "wall_window": ObjectType(wall_things.wall_window, pixel=1, foot=None),
    "wall_niche": ObjectType(wall_things.wall_niche, pixel=1, foot=None),
    "wall_pegs": ObjectType(wall_things.wall_pegs, pixel=1, foot=None),
    # Interiors: temple
    "altar": ObjectType(sanctuary.altar, SORTED, sanctuary.altar_footprint,
                        furniture.floor_shadow),
    "brazier": ObjectType(sanctuary.brazier, SORTED, furniture.post_footprint,
                          furniture.post_shadow, frames=furniture.FIRE_FRAMES,
                          frame_ms=furniture.FIRE_FRAME_MS, light=furniture.FIRE_LIGHT),
    "column": ObjectType(sanctuary.column, SORTED, furniture.post_footprint,
                         furniture.post_shadow, see_through=True),
    "athena_statue": ObjectType(sanctuary.athena_statue, SORTED, sanctuary.statue_footprint,
                                furniture.floor_shadow),
    # Nature
    "olive_tree": ObjectType(trees.olive_tree, SORTED, trees.olive_tree_footprint,
                             see_through=True, pixel=1, foot="litter"),
    "cypress": ObjectType(trees.cypress, SORTED, trees.cypress_footprint,
                          see_through=True, pixel=1),
    "plane_tree": ObjectType(trees.plane_tree, SORTED, trees.plane_tree_footprint,
                             see_through=True, pixel=1, foot="litter"),
    "aleppo_pine": ObjectType(trees.aleppo_pine, SORTED, trees.aleppo_pine_footprint,
                              see_through=True, pixel=1, foot="needles"),
    "fig_tree": ObjectType(trees.fig_tree, SORTED, trees.fig_tree_footprint,
                           see_through=True, harvestable=True, pixel=1),
    "vine": ObjectType(crops.vine, SORTED, crops.vine_footprint, pixel=1, foot=None),
    "vegetables": ObjectType(crops.vegetables, GROUND, crops.bed_footprint, pixel=1,
                             foot=None),
    "bush": ObjectType(plants.bush, SORTED, plants.bush_footprint, pixel=1),
    "boulder": ObjectType(plants.boulder, SORTED, plants.boulder_footprint, pixel=1),
}
