"""Tile map loader and renderer."""

from __future__ import annotations

import json
import threading
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pygame

import settings as s
from entities.flat_thing import FlatThing
from entities.prop import Prop
from entities.warp import Spawn, Warp
from systems import content
from systems.interior import Interior
from systems.sprites import (
    GROUND_TYPES, OBJECT_TYPES, SORTED, ObjectType,
)
from systems.sprites.backdrops import GARDEN
from systems.sprites.sea import FRAME_MS
from systems.terrain import Standing, Terrain, ground_of, layout_of, sea_of

_SIDES = ((0, -1), (1, 0), (0, 1), (-1, 0))     # neighbours, in the order tiled sprites expect
TILE_LOOKS = 8          # how many looks the tiles of a wall take turns in
PICTURES_KEPT = 6       # painted maps that stay in memory, so going back to one is quick
WATER_CELL = 8          # px: the shoreline blocks the way in steps this fine,
WADE = 9                # and this far into the water one may still go


@dataclass
class _Placed:
    """One object (or one tile of a tiled one) and where it stands, in world pixels."""

    data: dict
    kind: ObjectType | None             # None: unknown type
    dest: pygame.Rect
    geometry: tuple = ()
    footprints: list[pygame.Rect] = field(default_factory=list)
    prop: Prop | None = None            # for sorted objects


@dataclass
class Picture:
    """What takes long to paint of a map: its ground, and how its props belong to it.

    ``feet`` and ``shades`` follow the map's props: what grows in front of each (see
    ``Terrain.foot``) and how deep it lies in the shade of a tree. ``bare`` is where the
    ground is trodden, per pixel (None indoors). ``waves`` are the pictures the sea goes
    through, and ``coast`` is the place they cover.
    """

    ground: pygame.Surface
    bare: np.ndarray | None
    feet: list[tuple[pygame.Surface, tuple[int, int]] | None]
    shades: list[np.ndarray | None]
    waves: list[pygame.Surface] = field(default_factory=list)
    coast: tuple[int, int] = (0, 0)


_pictures: OrderedDict[str, Picture] = OrderedDict()        # by what they depend on
_loading: dict[str, threading.Lock] = {}                    # by the name of the map


def _picture(key: str, paint: Callable[[], Picture]) -> Picture:
    """The picture kept under ``key``, painted if there is none yet."""
    picture = _pictures.pop(key, None) or paint()
    _pictures[key] = picture                                # the last one is the newest
    while len(_pictures) > PICTURES_KEPT:
        _pictures.popitem(last=False)
    return picture


class TileMap:
    """A map built from its JSON data and pre-rendered into layers.

    - Ground layer: the painted terrain (``systems/terrain.py``) or room
      (``systems/interior.py``), ground objects (walls, rugs) and every shadow.
    - Props: sorted objects (trees, bushes, fences), drawn depth-sorted with
      characters by the exploration state.

    Object footprints (trunks, fence rails...) are added to ``collisions``.

    ``check`` decides about entries with a ``condition`` (the session's
    ``check``): objects, collisions, NPCs and pickups whose condition fails
    are left out, so one map file can hold several story variants. Without
    it, everything is built.
    """

    def __init__(self, data: dict, check: Callable[[dict | None], bool] | None = None) -> None:
        def present(key: str) -> list[dict]:
            return [entry for entry in data.get(key, [])
                    if check is None or check(entry.get("condition"))]

        self.data = data        # the whole map file, story variants included
        self.name: str = data["name"]
        self.display_name: str = data.get("display_name", self.name)
        self.script: str | None = data.get("script")
        self.intro_toast: str | None = data.get("intro_toast")
        self.music: str | None = data.get("music")
        self.soundscape: str | None = data.get("soundscape")
        self.ambience: dict = data.get("ambience", {})
        self.battle_place: str = data.get("battle_place", GARDEN)   # the backdrop of fights here
        self.width: int = data["width"]
        self.height: int = data["height"]
        self.player_start: tuple[int, int] = tuple(data["player_start"])

        self.ground: list[list[int]] = ground_of(data)
        self.objects: list[dict] = present("objects")
        self.collisions: list[pygame.Rect] = [self._tile_rect(r) for r in present("collisions")]
        self.trigger_data: list[dict] = data.get("triggers", [])
        self.triggers: dict[str, pygame.Rect] = {t["id"]: self._tile_rect(t)
                                                 for t in self.trigger_data}
        self.npc_data: list[dict] = present("npcs")
        self.item_pickup_data: list[dict] = present("item_pickups")
        self.spawns: dict[str, Spawn] = {name: Spawn(**spot)
                                         for name, spot in data.get("spawns", {}).items()}
        self.warps: list[Warp] = [Warp(w, self._tile_rect(w)) for w in data.get("warps", [])]

        self.pixel_width = self.width * s.TILE
        self.pixel_height = self.height * s.TILE

        # Invisible walls just outside the map edges
        w, h, t = self.pixel_width, self.pixel_height, s.TILE
        self.collisions += [pygame.Rect(-t, -t, w + 2 * t, t), pygame.Rect(-t, h, w + 2 * t, t),
                            pygame.Rect(-t, 0, t, h), pygame.Rect(w, 0, t, h)]

        self.props: list[Prop] = []
        self.flat_things: list[FlatThing] = []      # ground objects one can examine
        self._solid_ground()
        layout = self._stand_objects()
        self._block_sea(layout)
        self._picture = _picture(self._looks(), lambda: self._paint(layout))
        for prop, foot, shade in zip(self.props, self._picture.feet, self._picture.shades):
            prop.foot = foot
            if shade is not None:
                prop.set_in_shade(shade)

    @classmethod
    def load(cls, name: str, check: Callable[[dict | None], bool] | None = None) -> TileMap:
        """The map stored as ``assets/data/maps/<name>.json``.

        If it is just being painted ahead of time (``systems/preload.py``) this waits for it.
        """
        with _loading.setdefault(name, threading.Lock()):
            return cls(content.load_map(name), check)

    @staticmethod
    def _tile_rect(r: dict) -> pygame.Rect:
        """Convert a {x, y, w, h} tile-unit dict (fractions allowed) into a pixel rect."""
        return pygame.Rect(
            round(r["x"] * s.TILE), round(r["y"] * s.TILE),
            round(r["w"] * s.TILE), round(r["h"] * s.TILE),
        )

    def spawn(self, name: str | None) -> Spawn:
        """Where to arrive: the named spawn, else ``player_start`` (also for old saves)."""
        return self.spawns.get(name) or Spawn(*self.player_start)

    def get_trigger(self, trigger_id: str) -> pygame.Rect | None:
        """The trigger zone with this id, in world pixels."""
        return self.triggers.get(trigger_id)

    def tile_at(self, x: float, y: float) -> int | None:
        """Ground tile id under a world position (None outside the map)."""
        return self._tile_id(int(x // s.TILE), int(y // s.TILE))

    def is_bare(self, x: float, y: float) -> bool:
        """Whether a world position is on dusty ground (footsteps kick up dust there)."""
        bare = self._picture.bare
        inside = 0 <= x < self.pixel_width and 0 <= y < self.pixel_height
        return bare is not None and inside and bool(bare[int(y), int(x)])

    def get_prop(self, prop_id: str) -> Prop | None:
        """The sorted object with this ``"id"`` in the map JSON, if any."""
        for prop in self.props:
            if prop.id == prop_id:
                return prop
        return None

    # ── Building ─────────────────────────────────────────────────────────────

    def _tile_id(self, col: int, row: int) -> int | None:
        if 0 <= row < self.height and 0 <= col < self.width:
            return self.ground[row][col]
        return None

    def _solid_ground(self) -> None:
        """Collision rects for solid ground tiles, one per horizontal run."""
        for row, tiles in enumerate(self.ground):
            start = None
            for col, tile_id in enumerate([*tiles, None]):
                solid = tile_id in GROUND_TYPES and GROUND_TYPES[tile_id].solid
                if solid and start is None:
                    start = col
                elif not solid and start is not None:
                    self.collisions.append(
                        self._tile_rect({"x": start, "y": row, "w": col - start, "h": 1}))
                    start = None

    def _placements(self) -> list[tuple[dict, tuple[bool, ...] | None]]:
        """Every object to draw, with tiled objects split into linked tiles.

        Returns (object data, links) pairs in map order; ``links`` is only set
        for tiled types and says which neighbours share the type.
        """
        tiled_cells: dict[str, dict[tuple[int, int], dict]] = {}
        for obj in self.objects:
            kind = OBJECT_TYPES.get(obj["type"])
            if kind and kind.tiled:
                cells = tiled_cells.setdefault(obj["type"], {})
                for ty in range(obj["y"], obj["y"] + obj["h"]):
                    for tx in range(obj["x"], obj["x"] + obj["w"]):
                        cells[(tx, ty)] = {**obj, "x": tx, "y": ty, "w": 1, "h": 1}
                        cells[(tx, ty)]["variant"] = (      # no two tiles of a wall alike
                            obj.get("variant", 0) * TILE_LOOKS + (tx * 5 + ty * 3) % TILE_LOOKS)

        placements: list[tuple[dict, tuple[bool, ...] | None]] = []
        for obj in self.objects:
            kind = OBJECT_TYPES.get(obj["type"])
            if not (kind and kind.tiled):
                placements.append((obj, None))
        for cells in tiled_cells.values():
            for (tx, ty), cell in sorted(cells.items(), key=lambda c: (c[0][1], c[0][0])):
                links = tuple((tx + dx, ty + dy) in cells
                              for dx, dy in _SIDES)
                placements.append((cell, links))
        return placements

    def _looks(self) -> str:
        """Everything the picture depends on, as a key."""
        layout = {key: self.data[key] for key in ("paths", "yards", "sea") if key in self.data}
        return json.dumps([self.name, self.width, self.height, self.ground, layout, self.objects,
                           self.ambience.get("daylight")])

    def _stand_objects(self) -> list[_Placed]:
        """Put up the props and their footprints; returns every object for the picture."""
        placed = []
        for obj, links in self._placements():
            kind = OBJECT_TYPES.get(obj["type"])
            dest = self._tile_rect(obj)
            if kind is None:
                placed.append(_Placed(obj, None, dest))
                continue
            geometry = (links,) if kind.tiled else (obj["w"], obj["h"])
            footprints = [pygame.Rect(dest.x + x, dest.y + y, w, h)
                          for x, y, w, h in kind.blocked(geometry, obj.get("variant", 0))]
            if obj.get("solid", True):
                self.collisions.extend(footprints)
            prop = None
            if kind.layer == SORTED:
                prop = Prop(obj, kind, dest, footprints, geometry)
                self.props.append(prop)
            elif "examine" in obj:
                self.flat_things.append(FlatThing(obj, dest))
            placed.append(_Placed(obj, kind, dest, geometry, footprints, prop))
        return placed

    def _block_sea(self, placed: list[_Placed]) -> None:
        """Collision rects for the water, except where a jetty leads over it."""
        sea = sea_of(layout_of(self.data))
        if sea is None:
            return
        cell = WATER_CELL
        wet = sea.depth[cell // 2::cell, cell // 2::cell] > WADE
        for thing in placed:
            for x, y, w, h in thing.kind.walkway(*thing.geometry) \
                    if thing.kind and thing.kind.walkway else ():
                left, top = thing.dest.x + x - sea.left, thing.dest.y + y - sea.top
                wet[max(0, top // cell):(top + h) // cell,
                    max(0, left // cell):(left + w) // cell] = False
        open_runs: dict[tuple[int, int], pygame.Rect] = {}
        for row, line in enumerate(wet):
            edges = np.flatnonzero(np.diff(line, prepend=False, append=False))
            runs = {}
            for start, end in zip(edges[::2], edges[1::2]):
                run = open_runs.get((start, end))           # goes on from the row above
                if run is None:
                    run = pygame.Rect(sea.left + start * cell, sea.top + row * cell,
                                      (end - start) * cell, 0)
                    self.collisions.append(run)
                run.height += cell
                runs[start, end] = run
            open_runs = runs

    def _paint(self, placed: list[_Placed]) -> Picture:
        size = (self.pixel_width, self.pixel_height)
        flat = pygame.Surface(size, pygame.SRCALPHA)        # what lies flat on the ground
        terrain = (Terrain if Terrain.needed(self.data) else Interior)(self.data)
        standing: list[Standing] = []           # the props, in the order of the map's
        walls: list[Standing] = []              # and what is baked into the ground

        for thing in placed:
            obj, kind, dest = thing.data, thing.kind, thing.dest
            if kind is None:
                pygame.draw.rect(flat, (255, 0, 255), dest)
                continue
            if thing.prop:
                standing.append(Standing(thing.prop.sprite, dest, thing.footprints,
                                         kind.foot, kind.height))
                continue
            sprite = kind.draw(*thing.geometry, obj.get("variant", 0), **kind.options_from(obj))
            flat.blit(sprite, dest)
            walls.append(Standing(sprite, dest, thing.footprints, kind.foot, kind.height or 0))

        for thing in [*walls, *standing]:
            terrain.stand(thing)
        feet = [terrain.foot(prop) for prop in standing]
        shades = [terrain.leaf_shade(prop) for prop in standing]
        ground = terrain.finish(flat)
        for wall in walls:
            if growth := terrain.foot(wall):
                ground.blit(growth[0], growth[1] + pygame.Vector2(wall.rect.topleft))
        coast, waves = (0, 0), []
        if isinstance(terrain, Terrain) and (sea := terrain.waves()):
            coast, water = sea
            waves = [self._lay_water(ground, flat, frame, coast) for frame in water]
        return Picture(ground, terrain.bare, feet, shades, waves, coast)

    @staticmethod
    def _lay_water(ground: pygame.Surface, flat: pygame.Surface, water: pygame.Surface,
                   coast: tuple[int, int]) -> pygame.Surface:
        """One picture of the coast: the water over the ground, and what stands flat in it."""
        area = water.get_rect(topleft=coast)
        picture = pygame.Surface(area.size)
        picture.blit(ground, (0, 0), area)
        picture.blit(water, (0, 0))
        picture.blit(flat, (0, 0), area)
        return picture

    # ── Rendering ────────────────────────────────────────────────────────────

    def render(self, surface: pygame.Surface, camera_x: int, camera_y: int) -> None:
        """Draw the ground layer (tiles, ground-level objects and shadows)."""
        surface.blit(self._picture.ground, (-camera_x, -camera_y))
        if waves := self._picture.waves:            # the clock runs them, as with animated props
            wave = waves[pygame.time.get_ticks() // FRAME_MS % len(waves)]
            x, y = self._picture.coast
            surface.blit(wave, (x - camera_x, y - camera_y))
