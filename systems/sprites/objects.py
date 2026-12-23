"""Registry of map object types: how each is drawn, layered and collided with."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

import pygame

import settings as s
from systems.sprites import (
    animals,
    cella,
    crops,
    cult_statue,
    dwellings,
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
    shore,
    shrines,
    stable,
    structures,
    temple,
    tower,
    trees,
    village,
    votives,
    wall_things,
    weaver,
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
        footprints: other footprints for some variants (a shut gate): ``{variant: function}``.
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
            px, for its shadow; several values are one per footprint (a tower and its wing).
            None = upright and flat, casts its own outline (trees).
        smoke: where smoke rises from it, in px from the sprite's top-left corner.
        sill: for buildings with steps to walk up: how far above the sprite's bottom edge the
            door is, in canvas px. People below it are drawn in front.
        walkway: ``(w, h) -> rects`` on which one can walk over water (a jetty), in canvas px.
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
    # Buildings
    "temple": ObjectType(temple.temple, SORTED, temple.temple_footprint, see_through=True,
                         pixel=1, height=160, sill=temple.SILL),
    "temple_steps": ObjectType(temple.temple_steps, GROUND, temple.temple_steps_footprint,
                               pixel=1),
    "ash_altar": ObjectType(votives.ash_altar, SORTED, votives.ash_altar_footprint, pixel=1,
                            height=30, smoke=votives.ASH_ALTAR_SMOKE),
    "bronze_tripod": ObjectType(votives.bronze_tripod, SORTED, votives.votive_footprint, pixel=1),
    "votive_column": ObjectType(votives.votive_column, SORTED, votives.votive_footprint, pixel=1),
    "water_basin": ObjectType(votives.water_basin, SORTED, votives.votive_footprint, pixel=1),
    "kore": ObjectType(votives.kore, SORTED, votives.votive_footprint, pixel=1),
    "stone_wall": ObjectType(structures.stone_wall, shadow=structures.stone_wall_shadow),
    "fence": ObjectType(joinery.fence, SORTED, joinery.fence_footprint, tiled=True, pixel=1),
    "farmhouse": ObjectType(dwellings.farmhouse, SORTED, dwellings.farmhouse_footprint,
                            see_through=True, options=("door",), pixel=1, height=66,
                            smoke=dwellings.SMOKE),
    "potters_house": ObjectType(potter.potters_house, SORTED, potter.potters_footprint,
                                see_through=True, options=("door",), pixel=1, height=(70, 50, 44),
                                smoke=potter.KILN_SMOKE),
    "weavers_house": ObjectType(weaver.weavers_house, SORTED, weaver.weavers_footprint,
                                see_through=True, options=("door",), pixel=1, height=74),
    "tower_house": ObjectType(tower.tower_house, SORTED, tower.tower_footprint,
                              see_through=True, options=("door",), pixel=1, height=(132, 64)),
    "gabled_house": ObjectType(gabled.gabled_house, SORTED, gabled.gabled_footprint,
                               see_through=True, options=("door",), pixel=1, height=70),
    "fishers_house": ObjectType(fisher.fishers_house, SORTED, fisher.fishers_footprint,
                                see_through=True, options=("door",), pixel=1, height=(56, 46, 46)),
    "stable": ObjectType(stable.stable, SORTED, stable.stable_footprint, see_through=True,
                         pixel=1, height=50),
    "terrace_wall": ObjectType(masonry.terrace_wall, GROUND, masonry.terrace_footprint, pixel=1),
    "stone_steps": ObjectType(masonry.stone_steps, GROUND, masonry.steps_footprint, pixel=1),
    "field_wall": ObjectType(masonry.field_wall, SORTED, masonry.field_wall_footprint,
                             tiled=True, pixel=1, height=16),
    "wattle_gate": ObjectType(joinery.wattle_gate, SORTED, joinery.gate_footprint, pixel=1,
                              footprints={1: joinery.shut_gate_footprint}),

    # Village
    "well": ObjectType(yard.well, SORTED, yard.well_footprint, pixel=1, height=24),
    "stone_bench": ObjectType(yard.stone_bench, SORTED, yard.bench_footprint, pixel=1,
                               foot=None, height=16),
    "firewood": ObjectType(yard.firewood, SORTED, yard.stack_footprint, pixel=1, height=20),
    "amphorae": ObjectType(yard.amphorae, SORTED, yard.jars_footprint, pixel=1),
    "notice_board": ObjectType(village.notice_board, SORTED, village.board_footprint, pixel=1),
    "herm": ObjectType(shrines.herm, SORTED, shrines.shrine_footprint, pixel=1),
    "household_altar": ObjectType(shrines.household_altar, SORTED,
                                  shrines.household_altar_footprint, pixel=1, height=20,
                                  smoke=shrines.ALTAR_SMOKE),
    "votive_shrine": ObjectType(shrines.votive_shrine, SORTED, shrines.shrine_footprint,
                                pixel=1),
    "pithoi": ObjectType(yard.pithoi, SORTED, yard.pithoi_footprint, pixel=1),
    "olive_press": ObjectType(village.olive_press, SORTED, village.press_footprint, pixel=1),
    "beehives": ObjectType(village.beehives, SORTED, village.low_footprint, pixel=1,
                           frames=village.HIVE_FRAMES, frame_ms=village.HIVE_FRAME_MS),
    "grape_arbor": ObjectType(village.grape_arbor, SORTED, village.arbor_footprint,
                              see_through=True, pixel=1),
    "cart": ObjectType(village.cart, SORTED, village.cart_footprint, pixel=1),
    "drying_rack": ObjectType(village.drying_rack, SORTED, village.low_footprint, pixel=1,
                              foot=None),
    "trough": ObjectType(village.trough, SORTED, village.low_footprint, pixel=1, height=12),
    "baskets": ObjectType(village.baskets, SORTED, village.low_footprint, pixel=1, foot=None),
    "market_stall": ObjectType(market.market_stall, SORTED, market.stall_footprint,
                               see_through=True, pixel=1, foot=None),
    "donkey": ObjectType(animals.donkey, SORTED, animals.donkey_footprint, pixel=1, foot=None,
                         frames=animals.DONKEY_FRAMES, frame_ms=animals.DONKEY_FRAME_MS),
    "goat": ObjectType(animals.goat, SORTED, animals.goat_footprint, pixel=1,
                       frames=animals.GOAT_FRAMES, frame_ms=animals.GOAT_FRAME_MS),
    "hens": ObjectType(animals.hens, SORTED, animals.hens_footprint, pixel=1, foot=None,
                       frames=animals.HEN_FRAMES, frame_ms=animals.HEN_FRAME_MS),
    "dog": ObjectType(animals.dog, SORTED, animals.small_animal_footprint, pixel=1, foot=None,
                      frames=animals.SLEEP_FRAMES, frame_ms=animals.SLEEP_FRAME_MS),
    "cat": ObjectType(animals.cat, SORTED, animals.small_animal_footprint, pixel=1,
                      frames=animals.SLEEP_FRAMES, frame_ms=animals.SLEEP_FRAME_MS),
    # The shore, and the floor where the grain is threshed
    "fishing_boat": ObjectType(shore.fishing_boat, SORTED, shore.boat_footprint, pixel=1,
                               foot=None, height=26),
    "jetty": ObjectType(shore.jetty, pixel=1, foot=None, walkway=shore.jetty_walkway),
    "drying_net": ObjectType(shore.drying_net, SORTED, shore.net_footprint, pixel=1, foot=None),
    "anchor_stones": ObjectType(shore.anchor_stones, SORTED, shore.anchors_footprint, pixel=1),
    "threshing_floor": ObjectType(shore.threshing_floor, pixel=1, foot=None),
    "straw_heap": ObjectType(shore.straw_heap, SORTED, shore.heap_footprint, pixel=1,
                             height=20),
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
    "athena_statue": ObjectType(cult_statue.athena_statue, SORTED, cult_statue.statue_footprint,
                                pixel=1, foot=None, height=44),
    "temple_curtain": ObjectType(cella.temple_curtain, pixel=1, foot=None),
    "column": ObjectType(cella.column, SORTED, cella.column_footprint, see_through=True, pixel=1,
                         foot=None, height=60),
    "offering_table": ObjectType(cella.offering_table, SORTED, cella.table_footprint, pixel=1,
                                 foot=None, height=22),
    "brazier": ObjectType(cella.brazier, SORTED, cella.brazier_footprint, pixel=1, foot=None,
                          height=20, frames=fireside.FIRE_FRAMES, frame_ms=fireside.FIRE_FRAME_MS,
                          light=cella.BRAZIER_LIGHT),
    "wall_gifts": ObjectType(cella.wall_gifts, SORTED, cella.gifts_footprint, pixel=1, foot=None,
                             height=0),
    "peplos_stand": ObjectType(cella.peplos_stand, SORTED, cella.peplos_footprint, pixel=1,
                               foot=None, height=30),
    "small_bronzes": ObjectType(cella.small_bronzes, SORTED, cella.bench_footprint, pixel=1,
                                foot=None, height=14),
    "offering_chest": ObjectType(cella.offering_chest, SORTED, cella.chest_footprint, pixel=1,
                                 foot=None, height=16),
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
    "puddle": ObjectType(puddles.puddle, pixel=1, foot=None),
    "vegetables": ObjectType(crops.vegetables, GROUND, crops.bed_footprint, pixel=1,
                             foot=None),
    "bush": ObjectType(plants.bush, SORTED, plants.bush_footprint, pixel=1),
    "boulder": ObjectType(plants.boulder, SORTED, plants.boulder_footprint, pixel=1),
}
