"""Tile map loader and renderer."""

from __future__ import annotations

from collections.abc import Callable

import pygame

import settings as s
from entities.prop import Prop
from entities.warp import Spawn, Warp
from systems import content
from systems.sprites import GROUND_TYPES, OBJECT_TYPES, OVERHEAD, SORTED, missing_tile, scale
from systems.terrain import Standing, Terrain, ground_of

# Neighbouring tiles in the order sprites expect: the four sides, then the corners
_SIDES = ((0, -1), (1, 0), (0, 1), (-1, 0))
_CORNERS = ((1, -1), (1, 1), (-1, 1), (-1, -1))
TILE_LOOKS = 8          # how many looks a tiled type on the single pixel grid takes turns in


class TileMap:
    """A map built from its JSON data and pre-rendered into layers.

    - Ground layer: the painted terrain (see ``systems/terrain.py``), floor tiles of
      interiors, ground objects (rugs, doorways) and every shadow.
    - Props: sorted objects (trees, bushes, fences), drawn depth-sorted with
      characters by the exploration state.
    - Overhead layer: objects drawn above characters.

    Object footprints (trunks, fence rails...) are added to ``collisions``.

    ``check`` decides about entries with a ``condition`` (the session's
    ``check``): objects, collisions, NPCs and pickups whose condition fails
    are left out, so one map file can hold several story variants. Without
    it, everything is built.
    """

    SHADOW_COLOR = (36, 30, 52, 72)   # cool, translucent: reads as late-afternoon shade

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
        self.battle_place: str | None = data.get("battle_place")    # the backdrop of fights here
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

        # Pixel dimensions at scale
        self.pixel_width = self.width * s.TILE
        self.pixel_height = self.height * s.TILE

        # Invisible walls just outside the map edges
        w, h, t = self.pixel_width, self.pixel_height, s.TILE
        self.collisions += [pygame.Rect(-t, -t, w + 2 * t, t), pygame.Rect(-t, h, w + 2 * t, t),
                            pygame.Rect(-t, 0, t, h), pygame.Rect(w, 0, t, h)]

        self.props: list[Prop] = []
        self._terrain = Terrain(data) if Terrain.needed(data) else None
        self._ground_layer = pygame.Surface((self.pixel_width, self.pixel_height), pygame.SRCALPHA)
        self._overhead_layer: pygame.Surface | None = None
        self._build()

    @classmethod
    def load(cls, name: str, check: Callable[[dict | None], bool] | None = None) -> TileMap:
        """The map stored as ``assets/data/maps/<name>.json``."""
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
        kind = GROUND_TYPES.get(self.tile_at(x, y))
        if kind is None:
            return False
        return kind.bare if kind.draw else self._terrain.is_bare(x, y)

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

    def _draw_ground(self, ground: pygame.Surface, col: int, row: int) -> None:
        """One floor or wall tile, which can depend on its neighbours and its position."""
        spot = (col * s.TILE, row * s.TILE)
        tile_id = self.ground[row][col]
        kind = GROUND_TYPES.get(tile_id)
        if kind is None:
            ground.blit(missing_tile(), spot)
            return
        if kind.draw is None:
            return                              # part of the terrain
        neighbours = [self._tile_id(col + dc, row + dr) for dc, dr in _SIDES + _CORNERS]
        edges = tuple(other in kind.edge_ids if kind.edge_ids is not None
                      else other is not None and other != tile_id for other in neighbours)
        roll = (col * 73856093) ^ (row * 19349663)      # stable variety per position
        ground.blit(kind.draw(edges, roll), spot)

    def _solid_ground(self) -> list[pygame.Rect]:
        """Collision rects for solid ground tiles, one per horizontal run."""
        rects = []
        for row, tiles in enumerate(self.ground):
            start = None
            for col, tile_id in enumerate([*tiles, None]):
                solid = tile_id in GROUND_TYPES and GROUND_TYPES[tile_id].solid
                if solid and start is None:
                    start = col
                elif not solid and start is not None:
                    rects.append(self._tile_rect({"x": start, "y": row, "w": col - start, "h": 1}))
                    start = None
        return rects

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
                        if kind.pixel == 1:             # no two tiles of a wall alike
                            cells[(tx, ty)]["variant"] = (obj.get("variant", 0) * TILE_LOOKS
                                                          + (tx * 5 + ty * 3) % TILE_LOOKS)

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

    def _build(self) -> None:
        placements = [(obj, links, OBJECT_TYPES.get(obj["type"]))
                      for obj, links in self._placements()]
        ground = self._ground_layer
        for row in range(self.height):
            for col in range(self.width):
                self._draw_ground(ground, col, row)
        self.collisions += self._solid_ground()

        # Shadows are drawn at logical size into one mask, so overlapping
        # shadows don't stack up darker and stay on the pixel grid.
        t = s.TILE_SIZE
        shadows = pygame.Surface((self.width * t, self.height * t), pygame.SRCALPHA)
        overhead: list[tuple[pygame.Surface, pygame.Rect]] = []
        standing: list[tuple[Prop, Standing]] = []      # objects that grow into the terrain
        walls: list[Standing] = []                      # the same for ones baked into it

        for obj, links, kind in placements:
            dest = self._tile_rect(obj)
            if kind is None:
                pygame.draw.rect(ground, (255, 0, 255), dest)
                continue
            geometry = (links,) if kind.tiled else (obj["w"], obj["h"])
            variant = obj.get("variant", 0)
            origin = (obj["x"] * t, obj["y"] * t)
            px = kind.pixel

            for shape, (x, y, w, h) in kind.shadow(*geometry, variant) if kind.shadow else ():
                draw = pygame.draw.ellipse if shape == "ellipse" else pygame.draw.rect
                draw(shadows, self.SHADOW_COLOR, (origin[0] + x, origin[1] + y, w, h))

            footprints = [pygame.Rect(dest.x + x * px, dest.y + y * px, w * px, h * px)
                          for x, y, w, h in (kind.footprint(*geometry) if kind.footprint else ())]
            if obj.get("solid", True):
                self.collisions.extend(footprints)

            if kind.layer == SORTED:
                prop = Prop(obj, kind, dest, footprints, geometry)
                self.props.append(prop)
                if self._terrain and px == 1:
                    standing.append((prop, Standing(prop.sprite, prop.rect, footprints,
                                                    kind.foot, kind.height)))
            elif kind.layer == OVERHEAD:
                overhead.append((kind.draw(*geometry, variant, **kind.options_from(obj)), dest))
            else:
                sprite = kind.draw(*geometry, variant, **kind.options_from(obj))
                ground.blit(sprite, dest)
                if self._terrain and px == 1:
                    walls.append(Standing(sprite, dest, footprints, kind.foot, kind.height or 0))

        if self._terrain:
            for thing in [*walls, *(thing for _, thing in standing)]:
                self._terrain.stand(thing)
            for prop, thing in standing:
                prop.foot = self._terrain.foot(thing)
                shade = self._terrain.leaf_shade(thing)
                if shade is not None:
                    prop.set_in_shade(shade)
            painted = self._terrain.finish()
            painted.blit(ground, (0, 0))
            for thing in walls:
                if growth := self._terrain.foot(thing):
                    painted.blit(growth[0], growth[1] + pygame.Vector2(thing.rect.topleft))
            ground = self._ground_layer = painted
        ground.blit(scale(shadows), (0, 0))
        if overhead:
            self._overhead_layer = pygame.Surface((self.pixel_width, self.pixel_height),
                                                  pygame.SRCALPHA)
            for sprite, dest in overhead:
                self._overhead_layer.blit(sprite, dest)

        if pygame.display.get_surface():
            self._ground_layer = ground.convert_alpha()
            if self._overhead_layer:
                self._overhead_layer = self._overhead_layer.convert_alpha()

    # ── Rendering ────────────────────────────────────────────────────────────

    def render(self, surface: pygame.Surface, camera_x: int, camera_y: int) -> None:
        """Draw the ground layer (tiles, ground-level objects and shadows)."""
        surface.blit(self._ground_layer, (-camera_x, -camera_y))

    def render_overhead(self, surface: pygame.Surface, camera_x: int, camera_y: int) -> None:
        """Draw objects that should appear above characters."""
        if self._overhead_layer:
            surface.blit(self._overhead_layer, (-camera_x, -camera_y))
