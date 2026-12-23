"""Registry of map object types: how each is drawn, layered and collided with.

A new object is a painter ``(w, h, variant)`` in the module of its kind, with the size it is
made for as defaults, and an entry here.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

import pygame

from systems.sprites import (
    animals,
    cella,
    crops,
    cult_statue,
    dwellings,
    farm,
    fireside,
    fisher,
    gabled,
    home,
    joinery,
    market,
    masonry,
    plants,
    potter,
    puddles,
    rocks,
    shore,
    shrines,
    stable,
    temple,
    tower,
    trees,
    votives,
    wall_things,
    weaver,
    weaving,
    yard,
)

# Layers, bottom to top
GROUND = "ground"      # baked under characters (steps, rugs, what hangs on a wall)
SORTED = "sorted"      # depth-sorted with characters (trees, houses, furniture)

Rect = tuple[int, int, int, int]


@dataclass(frozen=True)
class ObjectType:
    """How one map object type looks and behaves.

    All geometry is relative to the object's top-left, in canvas pixels.

    Attributes:
        draw: ``(w, h, variant) -> sprite``. Tiled types get ``(links, variant)``.
        layer: ``GROUND`` or ``SORTED``.
        footprint: ``(w, h) -> rects`` that block movement, added to the map's
            collisions automatically. For sorted objects the lowest footprint
            edge is the depth line: characters below it are drawn in front.
        footprints: other footprints for some variants (a shut gate): ``{variant: function}``.
        tiled: drawn tile by tile, each tile linking to same-type neighbours
            as ``links = (north, east, south, west)`` (fences).
        see_through: fades while the player stands behind it (tree crowns).
        harvestable: ``draw`` accepts ``ripe=False`` for the picked look.
        options: extra map JSON keys passed to ``draw`` as keywords (a house's
            ``door`` column).
        frames: animation frames; with more than one, ``draw`` takes ``frame=``.
        frame_ms: how long each frame shows.
        light: ``(radius, color)`` of the light it casts around it (fires).
        foot: what gathers around the base (see ``systems/terrain.py``): ``"grass"``
            (whatever grows there), ``"litter"`` (fallen leaves), ``"needles"`` (of a pine)
            or None (stands on legs).
        height: how tall a boxy thing (house, wall) stands above its footprint, in canvas
            pixels, for its shadow; several values are one per footprint (a tower and its wing).
            None = upright and flat, casts its own outline (trees).
        smoke: where smoke rises from it, from the sprite's top-left corner.
        sill: for buildings with steps to walk up: how far above the sprite's bottom edge the
            door is. People below it are drawn in front.
        walkway: ``(w, h) -> rects`` on which one can walk over water (a jetty).
    """

    draw: Callable[..., pygame.Surface]
    layer: str = GROUND
    footprint: Callable[..., list[Rect]] | None = None
    tiled: bool = False
    see_through: bool = False
    harvestable: bool = False
    options: tuple[str, ...] = ()
    frames: int = 1
    frame_ms: int = 150
    light: tuple[int, tuple[int, int, int]] | None = None
    foot: str | None = "grass"
    height: int | tuple[int, ...] | None = None
    smoke: tuple[int, int] | None = None
    sill: int | None = None
    footprints: Mapping[int, Callable[..., list[Rect]]] = field(default_factory=dict)
    walkway: Callable[..., list[Rect]] | None = None

    def blocked(self, geometry: tuple, variant: int = 0) -> list[Rect]:
        """What of it blocks movement; ``geometry`` is ``(w, h)``, or ``(links,)`` if tiled."""
        footprint = self.footprints.get(variant, self.footprint)
        return footprint(*geometry) if footprint else []

    def options_from(self, data: dict) -> dict:
        """The ``options`` this map object entry sets, as keywords for ``draw``."""
        return {key: data[key] for key in self.options if key in data}


OBJECT_TYPES: dict[str, ObjectType] = {
    # Houses
    "farmhouse": ObjectType(dwellings.farmhouse, SORTED, dwellings.farmhouse_footprint,
                            see_through=True, options=("door",), height=66, smoke=dwellings.SMOKE),
    "potters_house": ObjectType(potter.potters_house, SORTED, potter.potters_footprint,
                                see_through=True, options=("door",), height=(70, 50, 44),
                                smoke=potter.KILN_SMOKE),
    "weavers_house": ObjectType(weaver.weavers_house, SORTED, weaver.weavers_footprint,
                                see_through=True, options=("door",), height=74),
    "tower_house": ObjectType(tower.tower_house, SORTED, tower.tower_footprint, see_through=True,
                              options=("door",), height=(132, 64)),
    "gabled_house": ObjectType(gabled.gabled_house, SORTED, gabled.gabled_footprint,
                               see_through=True, options=("door",), height=70),
    "fishers_house": ObjectType(fisher.fishers_house, SORTED, fisher.fishers_footprint,
                                see_through=True, options=("door",), height=(56, 46, 46)),
    "stable": ObjectType(stable.stable, SORTED, stable.stable_footprint, see_through=True,
                         height=50),

    # The temple, and what stands around it
    "temple": ObjectType(temple.temple, SORTED, temple.temple_footprint, see_through=True,
                         height=160, sill=temple.SILL),
    "temple_steps": ObjectType(temple.temple_steps, GROUND, temple.temple_steps_footprint),
    "ash_altar": ObjectType(votives.ash_altar, SORTED, votives.ash_altar_footprint, height=30,
                            smoke=votives.ASH_ALTAR_SMOKE),
    "bronze_tripod": ObjectType(votives.bronze_tripod, SORTED, votives.votive_footprint),
    "votive_column": ObjectType(votives.votive_column, SORTED, votives.votive_footprint),
    "water_basin": ObjectType(votives.water_basin, SORTED, votives.votive_footprint),
    "kore": ObjectType(votives.kore, SORTED, votives.votive_footprint),

    # Walls, steps and gates
    "terrace_wall": ObjectType(masonry.terrace_wall, GROUND, masonry.terrace_footprint),
    "stone_steps": ObjectType(masonry.stone_steps, GROUND, masonry.steps_footprint),
    "field_wall": ObjectType(masonry.field_wall, SORTED, masonry.field_wall_footprint, tiled=True,
                             height=16),
    "fence": ObjectType(joinery.fence, SORTED, joinery.fence_footprint, tiled=True),
    "wattle_gate": ObjectType(joinery.wattle_gate, SORTED, joinery.gate_footprint,
                              footprints={1: joinery.shut_gate_footprint}),

    # Yards and the square
    "well": ObjectType(yard.well, SORTED, yard.well_footprint, height=24),
    "stone_bench": ObjectType(yard.stone_bench, SORTED, yard.bench_footprint, foot=None, height=16),
    "firewood": ObjectType(yard.firewood, SORTED, yard.low_footprint, height=20),
    "amphorae": ObjectType(yard.amphorae, SORTED, yard.jars_footprint),
    "pithoi": ObjectType(yard.pithoi, SORTED, yard.pithoi_footprint),
    "drying_rack": ObjectType(yard.drying_rack, SORTED, yard.low_footprint, foot=None),
    "baskets": ObjectType(yard.baskets, SORTED, yard.low_footprint, foot=None),
    "notice_board": ObjectType(yard.notice_board, SORTED, yard.board_footprint),
    "market_stall": ObjectType(market.market_stall, SORTED, market.stall_footprint,
                               see_through=True, foot=None),
    "herm": ObjectType(shrines.herm, SORTED, shrines.shrine_footprint),
    "household_altar": ObjectType(shrines.household_altar, SORTED,
                                  shrines.household_altar_footprint, height=20,
                                  smoke=shrines.ALTAR_SMOKE),
    "votive_shrine": ObjectType(shrines.votive_shrine, SORTED, shrines.shrine_footprint),

    # Farm work
    "olive_press": ObjectType(farm.olive_press, SORTED, farm.press_footprint),
    "beehives": ObjectType(farm.beehives, SORTED, yard.low_footprint,
                           frames=farm.HIVE_FRAMES, frame_ms=farm.HIVE_FRAME_MS),
    "grape_arbor": ObjectType(farm.grape_arbor, SORTED, farm.arbor_footprint,
                              see_through=True),
    "cart": ObjectType(farm.cart, SORTED, farm.cart_footprint),
    "trough": ObjectType(farm.trough, SORTED, yard.low_footprint, height=12),
    "threshing_floor": ObjectType(farm.threshing_floor, foot=None),
    "straw_heap": ObjectType(farm.straw_heap, SORTED, farm.heap_footprint, height=20),

    # Animals
    "donkey": ObjectType(animals.donkey, SORTED, animals.donkey_footprint, foot=None,
                         frames=animals.DONKEY_FRAMES, frame_ms=animals.DONKEY_FRAME_MS),
    "goat": ObjectType(animals.goat, SORTED, animals.goat_footprint, frames=animals.GOAT_FRAMES,
                       frame_ms=animals.GOAT_FRAME_MS),
    "hens": ObjectType(animals.hens, SORTED, animals.hens_footprint, foot=None,
                       frames=animals.HEN_FRAMES, frame_ms=animals.HEN_FRAME_MS),
    "dog": ObjectType(animals.dog, SORTED, animals.small_animal_footprint, foot=None,
                      frames=animals.SLEEP_FRAMES, frame_ms=animals.SLEEP_FRAME_MS),
    "cat": ObjectType(animals.cat, SORTED, animals.small_animal_footprint,
                      frames=animals.SLEEP_FRAMES, frame_ms=animals.SLEEP_FRAME_MS),

    # The shore
    "fishing_boat": ObjectType(shore.fishing_boat, SORTED, shore.boat_footprint, foot=None,
                               height=26),
    "jetty": ObjectType(shore.jetty, foot=None, walkway=shore.jetty_walkway),
    "drying_net": ObjectType(shore.drying_net, SORTED, shore.net_footprint, foot=None),
    "anchor_stones": ObjectType(shore.anchor_stones, SORTED, shore.anchors_footprint),

    # Indoors: home
    "rug": ObjectType(weaving.rug, foot=None),
    "bed": ObjectType(home.bed, SORTED, home.bed_footprint, foot=None, height=16),
    "table": ObjectType(home.table, SORTED, home.table_footprint, foot=None, height=14),
    "stool": ObjectType(home.stool, SORTED, home.stool_footprint, foot=None, height=12),
    "hearth": ObjectType(fireside.hearth, SORTED, fireside.hearth_footprint, foot=None, height=10,
                         smoke=fireside.HEARTH_SMOKE, frames=fireside.FIRE_FRAMES,
                         frame_ms=fireside.FIRE_FRAME_MS, light=fireside.HEARTH_LIGHT),
    "shelf": ObjectType(home.shelf, SORTED, home.shelf_footprint, foot=None, height=20),
    "loom": ObjectType(weaving.loom, SORTED, weaving.loom_footprint, foot=None, height=14),
    "wool_basket": ObjectType(weaving.wool_basket, SORTED, weaving.basket_footprint, foot=None,
                              height=16),
    "chest": ObjectType(home.chest, SORTED, home.chest_footprint, foot=None, height=18,
                        harvestable=True),
    "grain_jars": ObjectType(home.grain_jars, SORTED, home.grain_jars_footprint, foot=None,
                             height=34),
    "quern": ObjectType(home.quern, SORTED, home.quern_footprint, foot=None, height=9),
    "toys": ObjectType(home.toys, SORTED, home.toys_footprint, foot=None, height=4),
    "lampstand": ObjectType(fireside.lampstand, SORTED, fireside.lampstand_footprint, foot=None,
                            height=4, frames=fireside.FIRE_FRAMES, frame_ms=fireside.FIRE_FRAME_MS,
                            light=fireside.LAMP_LIGHT),
    "wall_window": ObjectType(wall_things.wall_window, foot=None),
    "wall_niche": ObjectType(wall_things.wall_niche, foot=None),
    "wall_pegs": ObjectType(wall_things.wall_pegs, foot=None),

    # Indoors: temple
    "athena_statue": ObjectType(cult_statue.athena_statue, SORTED, cult_statue.statue_footprint,
                                foot=None, height=44),
    "temple_curtain": ObjectType(cella.temple_curtain, foot=None),
    "column": ObjectType(cella.column, SORTED, cella.column_footprint, see_through=True, foot=None,
                         height=60),
    "offering_table": ObjectType(cella.offering_table, SORTED, cella.table_footprint, foot=None,
                                 height=22),
    "brazier": ObjectType(cella.brazier, SORTED, cella.brazier_footprint, foot=None, height=20,
                          frames=fireside.FIRE_FRAMES, frame_ms=fireside.FIRE_FRAME_MS,
                          light=cella.BRAZIER_LIGHT),
    "wall_gifts": ObjectType(cella.wall_gifts, SORTED, cella.gifts_footprint, foot=None, height=0),
    "peplos_stand": ObjectType(cella.peplos_stand, SORTED, cella.peplos_footprint, foot=None,
                               height=30),
    "small_bronzes": ObjectType(cella.small_bronzes, SORTED, cella.bench_footprint, foot=None,
                                height=14),
    "offering_chest": ObjectType(cella.offering_chest, SORTED, cella.chest_footprint, foot=None,
                                 height=16),

    # Trees and plants
    "olive_tree": ObjectType(trees.olive_tree, SORTED, trees.olive_tree_footprint, see_through=True,
                             foot="litter"),
    "cypress": ObjectType(trees.cypress, SORTED, trees.cypress_footprint, see_through=True),
    "plane_tree": ObjectType(trees.plane_tree, SORTED, trees.plane_tree_footprint, see_through=True,
                             foot="litter"),
    "aleppo_pine": ObjectType(trees.aleppo_pine, SORTED, trees.aleppo_pine_footprint,
                              see_through=True, foot="needles"),
    "fig_tree": ObjectType(trees.fig_tree, SORTED, trees.fig_tree_footprint, see_through=True,
                           harvestable=True),
    "bush": ObjectType(plants.bush, SORTED, plants.bush_footprint),
    "vine": ObjectType(crops.vine, SORTED, crops.vine_footprint, foot=None),
    "vegetables": ObjectType(crops.vegetables, GROUND, crops.bed_footprint, foot=None),

    # Stone and water
    "boulder": ObjectType(rocks.boulder, SORTED, rocks.boulder_footprint),
    "puddle": ObjectType(puddles.puddle, foot=None),
}
