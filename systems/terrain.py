"""The outdoor ground of a map, and how the things on it belong to it.

Built once when a map loads, from its JSON:

- **Ground:** grass everywhere, bare where the tile grid says path, earth or cobble, along
  the curved ``"paths"`` and inside the ``"yards"`` (see :func:`wear_fields`).
- **Shadows:** every object on the single pixel grid throws its own silhouette away from the
  sun and darkens the ground it touches.
- **Sea:** a beach and water that moves, where the map has a ``"sea"`` (:func:`sea_of`).
- **Growth:** tufts, flowers, pebbles and leaves, thickest along path edges, under trees and
  around the foot of walls. What grows *in front* of an object is kept apart
  (:meth:`Terrain.foot`) and drawn with it, so it stands in the grass instead of on it.
"""

from __future__ import annotations

import functools
import json
from dataclasses import dataclass

import numpy as np
import pygame

import settings as s
from systems.sprites.ground import paint_ground
from systems.sprites.paint import (
    SHADOW_TINT, Array, Shape, blur, distance, enlarge, fractal, in_shade, noise, polygon, rng,
)
from systems.sprites.palette import smooth
from systems.sprites.scatter import SCATTER, scatter
from systems.sprites.sea import BEACH, SHORE_SWING, WATER, Sea, bend_shore, paint_water
from systems.sprites.tiles import COBBLE_ID, EARTH_ID, GRASS_ID, GROUND_TYPES, PATH_ID

KINDS = ("earth", "slabs")              # what ``paths`` and ``yards`` can be made of

SHADOW_REACH = (0.68, -0.36)            # where a px of height throws its shadow: right, behind
SHADOW_MAX = 300                        # px of height that still count
LEAF_GAPS = 0.2                         # share of the ground under a crown the sun gets to
LEAF_TONES = (0.5, 0.95)                # thin and deep shade of leaves: flat, with ragged edges
LEAF_THIN = 0.24                        # how much of it is thin
BUILDING = 48                           # px: what is taller than this has a roof on top,
ROOF_RISE = 38                          # with a ridge this much higher than its walls
CONTACT = 1.375                         # darkness right where a thing touches the ground
FOOT_MARGIN = 14                        # px a foot may reach beyond its object's sprite
FOOT_LIFT = 12                          # outline higher than this above the base isn't a foot
WEAR_REACH = 60                         # px beside a path that still know it is there
GROWTH_STEP = 13                        # px between spots where something may grow
LOW = 30                                # px: things up to this height lie in leaf shade...
LEAF_SHADE = 0.7                        # ...this deep
LITTER = {"litter": "leaf_litter", "needles": "needles"}   # a tree's foot: what it drops
LITTER_REACH = 2.6                      # tiles around a trunk where leaves lie
COARSE = 4                              # px between the measured spots of a shoreline
GROUND_KEYS = ("name", "width", "height", "ground", "paths", "yards", "sea")   # what it is made of


@dataclass
class Standing:
    """An object as the ground sees it: its sprite's place, where it touches, what falls off.

    ``foot`` is what gathers at its base (see ``ObjectType``); trees drop leaves or needles.
    ``height`` is how tall a boxy thing (house, wall) stands, in px. Without one the object
    counts as upright and flat, like a tree, and throws the shadow of its own outline; 0 is
    a terrace wall, with higher ground behind it. Several heights are one per footprint.
    """

    sprite: pygame.Surface
    rect: pygame.Rect
    footprints: list[pygame.Rect]
    foot: str | None
    height: int | tuple[int, ...] | None = None

    @property
    def base(self) -> int:
        return max((f.bottom for f in self.footprints), default=self.rect.bottom)

    @property
    def heights(self) -> tuple[int, ...]:
        """How tall the thing is above each of its footprints; empty if it is flat."""
        if self.height is None:
            return ()
        return self.height if isinstance(self.height, tuple) else \
            (self.height,) * len(self.footprints)

    @property
    def litter(self) -> str | None:
        """What falls from it, if it is a tree."""
        return LITTER.get(self.foot)


def ground_of(data: dict) -> list[list[int]]:
    """A map's tile grid; maps without one are open grass, shaped by paths and yards."""
    return data.get("ground") or [[GRASS_ID] * data["width"] for _ in range(data["height"])]


def _tiles_wear(ground: list[list[int]], ids: set[int]) -> Array | None:
    """A wear field from the tile grid: positive on the tiles of these kinds."""
    cells = np.isin(np.array(ground), list(ids))
    if not cells.any():
        return None
    mask = np.kron(cells, np.ones((s.TILE, s.TILE)))
    reach = s.TILE // 3
    near = (blur(mask, reach) - 0.5) * 3 * reach
    around = blur(mask, WEAR_REACH // 2)                # goes on falling where ``near`` is flat
    return near - WEAR_REACH * np.clip(1 - around * 5, 0, 1)


def wear_fields(data: dict) -> dict[str, Array | None]:
    """How far inside each kind of bare ground every pixel lies, from a map's JSON.

    ``"paths": [{"kind"?, "width", "points": [[x, y], ...]}]`` are walked curves and
    ``"yards": [{"kind"?, "points": [[x, y], ...]}]`` closed areas, both in tiles;
    ``kind`` is ``"earth"`` (default) or ``"slabs"``.
    """
    shape = (data["height"] * s.TILE, data["width"] * s.TILE)
    ground = ground_of(data)
    fields = {"earth": _tiles_wear(ground, {PATH_ID, EARTH_ID}),
              "slabs": _tiles_wear(ground, {COBBLE_ID})}

    def add(way: dict, points: list[tuple[float, float]], half: float, closed: bool) -> None:
        """Let a way wear down the part of the map it can reach."""
        reach = half + WEAR_REACH
        xs, ys = zip(*points)
        left, top = max(0, int(min(xs) - reach)), max(0, int(min(ys) - reach))
        right = min(shape[1], int(max(xs) + reach) + 1)
        bottom = min(shape[0], int(max(ys) + reach) + 1)
        if left >= right or top >= bottom:
            return
        points = [(x - left, y - top) for x, y in points]
        here = (bottom - top, right - left)
        if closed:
            field = distance(here, [*points, points[0]], reach)
            field = np.where(polygon(here, points), field, -field)
        else:
            field = half - distance(here, points, reach)
        kind = way.get("kind", "earth")
        if fields[kind] is None:
            fields[kind] = np.full(shape, -float(WEAR_REACH))
        part = fields[kind][top:bottom, left:right]
        np.maximum(part, field, out=part)

    for path in data.get("paths", []):
        points = [(x * s.TILE, y * s.TILE) for x, y in path["points"]]
        add(path, _curve(points), path["width"] * s.TILE / 2, closed=False)
    for yard in data.get("yards", []):
        points = smooth([(x * s.TILE, y * s.TILE) for x, y in yard["points"]], 5)
        add(yard, points, 0, closed=True)
    return fields


def _curve(points: list[tuple[float, float]], steps: int = 6) -> list[tuple[float, float]]:
    """An open line through the points without corners (Catmull-Rom spline)."""
    padded = [points[0], *points, points[-1]]
    line = []
    for p0, p1, p2, p3 in zip(padded, padded[1:], padded[2:], padded[3:]):
        for j in range(steps):
            t = j / steps
            line.append(tuple(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                       + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return [*line, points[-1]]


def layout_of(data: dict) -> str:
    """Everything of a map that shapes its bare ground, as a key."""
    return json.dumps({key: data[key] for key in GROUND_KEYS if key in data})


@functools.lru_cache(maxsize=4)
def sea_of(layout: str) -> Sea | None:
    """The sea of a map: how deep in the water every pixel near it lies, from its JSON.

    ``"sea": [{"points": [[x, y], ...], "rocks"?: [[x, y, half width], ...]}]`` are closed
    areas of water in tiles; the beach around them needs no telling.
    """
    data = json.loads(layout)
    shape = (data["height"] * s.TILE, data["width"] * s.TILE)
    whole = pygame.Rect((0, 0), shape[::-1])
    waters = [smooth([(x * s.TILE, y * s.TILE) for x, y in water["points"]], 5)
              for water in data.get("sea", [])]
    if not waters:
        return None
    xs, ys = zip(*(point for points in waters for point in points))
    beach = int(1.6 * BEACH) + SHORE_SWING
    window = pygame.Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)) \
        .inflate(2 * beach, 2 * beach).clip(whole)
    if not window:
        return None
    # The drawn line is smooth, so it is enough to measure every few px and fill in between
    here, reach = (window.h // COARSE + 2, window.w // COARSE + 2), WATER[-1][0]
    depth = np.full(here, -float(reach))
    for points in waters:
        points = [((x - window.x) / COARSE + 0.5, (y - window.y) / COARSE + 0.5)
                  for x, y in points]
        away = distance(here, [*points, points[0]], reach / COARSE) * COARSE
        depth = np.maximum(depth, np.where(polygon(here, points), away, -away))
    depth = enlarge(depth, COARSE, window.size[::-1])
    rocks = [(x * s.TILE - window.x, y * s.TILE - window.y, half * s.TILE)
             for water in data["sea"] for x, y, half in water.get("rocks", ())]
    return Sea(window.x, window.y, bend_shore(depth, data["name"]), rocks)


def contact(footprint: pygame.Rect) -> tuple[pygame.Rect, Array]:
    """The dark seam around something that touches the ground: where, and how deep (0 to 1)."""
    around = footprint.inflate(18, 14).move(2, 1)
    seam = np.zeros((around.h, around.w))
    seam[6:-6, 8:-8] = 1
    return around, np.clip(blur(seam, 4) * 1.5, 0, 1)


def deepen(shade: Array, place: pygame.Rect, depth: Array | float) -> None:
    """Make a part of a map's shade at least this deep, clipped at the map's edges."""
    here = place.clip(pygame.Rect((0, 0), shade.shape[::-1]))
    if np.ndim(depth):
        depth = depth[here.top - place.top:here.bottom - place.top,
                      here.left - place.left:here.right - place.left]
    part = shade[here.top:here.bottom, here.left:here.right]
    np.maximum(part, depth, out=part)


class Terrain:
    """The outdoor ground of one map: ``stand`` everything on it, then ``finish`` the picture."""

    def __init__(self, data: dict) -> None:
        self._seed = data["name"]
        self.shape: Shape = (data["height"] * s.TILE, data["width"] * s.TILE)
        self._sea = sea_of(layout_of(data))
        fields = wear_fields(data)
        self._ground = paint_ground(self.shape, fields["earth"], fields["slabs"], self._seed,
                                    self._sea)
        self._shade = np.zeros(self.shape)
        self._leafy = np.zeros(self.shape)                  # shade of leaves, drawn crisp
        self._crowns = np.zeros(self.shape)                 # the part of that from above
        self._litter = np.zeros(self.shape, np.uint8)       # 0, or 1 + index into LITTER
        self._taken = np.zeros(self.shape, bool)            # no loose stones here

    @staticmethod
    def needed(data: dict) -> bool:
        """Whether a map lies under the open sky (rooms: ``systems/interior.py``)."""
        return not any(tile in GROUND_TYPES and GROUND_TYPES[tile].indoors
                       for row in ground_of(data) for tile in row)

    @property
    def bare(self) -> Array:
        """Where the ground is trodden earth or stone rather than grass, per pixel."""
        return self._ground.bare

    def is_bare(self, x: float, y: float) -> bool:
        """Whether a world position is bare ground."""
        row, column = int(y), int(x)
        inside = 0 <= row < self.shape[0] and 0 <= column < self.shape[1]
        return inside and bool(self._ground.bare[row, column])

    # ── Shadows ──────────────────────────────────────────────────────────────

    def stand(self, thing: Standing) -> None:
        """Let an object darken the ground: its cast shadow and where it touches."""
        if thing.height is None:
            self._cast_outline(thing)
        else:
            for f, height in zip(thing.footprints, thing.heights, strict=True):
                self._cast_box(f, height)
        for f in thing.footprints:
            if thing.height == 0:                       # the ground behind is level with it
                f = pygame.Rect(f.x, f.bottom - 8, f.w, 8)
            place, seam = contact(f)
            seam *= CONTACT
            deepen(self._shade, place, np.where(seam > 0.05, seam, 0))      # no pale specks
        if thing.litter:
            self._stand_under_crown(thing)
        else:                                               # a stone would look stuck to it
            room = thing.rect.inflate(20, 0).clip(pygame.Rect((0, 0), self.shape[::-1]))
            self._taken[room.top:room.bottom, room.left:room.right] = True

    def _stand_under_crown(self, thing: Standing) -> None:
        """Around a trunk leaves lie, and little sky gets through the crown."""
        center = pygame.Vector2(thing.footprints[0].center if thing.footprints
                                else thing.rect.midbottom)
        reach = thing.rect.w * 0.5
        far = int(max(1.4 * reach, 1.25 * LITTER_REACH * s.TILE)) + 1
        around = pygame.Rect(0, 0, 2 * far, 2 * far)
        around.center = center
        around = around.clip(pygame.Rect((0, 0), self.shape[::-1]))
        area = np.s_[around.top:around.bottom, around.left:around.right]
        y, x = np.ogrid[area]
        away = np.hypot((x - center.x) / 1.25, y - center.y)
        self._litter[area][away < LITTER_REACH * s.TILE] = 1 + list(LITTER).index(thing.foot)
        pool = np.clip(1.4 - np.hypot(x - center.x, (y - center.y - 10) * 1.9) / reach, 0, 1)
        pool = _leaf_tones(pool, self._leaves(area))
        self._leafy[area] = np.maximum(self._leafy[area], pool)
        self._crowns[area] = np.maximum(self._crowns[area], pool)

    @functools.cached_property
    def _clusters(self) -> tuple[Array, Array]:
        """Clusters of leaves over the whole map, and the limits that 1/32 more of it reach."""
        clusters = sum(noise(self.shape, size, f"leaves {size}", self._seed) * share
                       for size, share in ((3, 0.3), (6, 0.34), (14, 0.36)))
        return clusters, np.quantile(clusters[::3, ::3], np.linspace(0, 1, 33))

    def _leaves(self, area: tuple) -> Array:
        """Leaves over a part of the map: 0 where they are thickest, 1 in the gaps.

        Every value is as common as any other, so a limit is also a share of the ground.
        """
        clusters, limits = self._clusters
        return np.interp(clusters[area], limits, np.linspace(0, 1, 33))

    def _cast_outline(self, thing: Standing) -> None:
        """The outline of an upright thing, laid down on the ground row by row."""
        solid = pygame.surfarray.array_alpha(thing.sprite).T > 128
        base = thing.base - thing.rect.y
        for row in range(max(0, base - SHADOW_MAX), min(base, solid.shape[0])):
            x, y = thrown(base - row)
            self._darken(thing.base - 2 + y, thing.rect.x + x, solid[row], bool(thing.litter))

    def _cast_box(self, f: pygame.Rect, height: int) -> None:
        """The shadow of something as deep as its footprint and ``height`` px tall.

        Above the walls of a building the shadow narrows towards the ridge of the roof.
        """
        ridge = ROOF_RISE if height > BUILDING else 0
        for rise in range(0, height + ridge, 2):
            x, y = thrown(rise)
            eave = round(f.h / 2 * max(0, rise - height) / ridge) if ridge else 0
            left, top = max(0, f.x + x), max(0, f.y + y + eave)
            if f.right + x > left and f.bottom + y - eave > top:
                self._shade[top:f.bottom + y - eave, left:f.right + x] = 1.0

    def _darken(self, y: int, x: int, where: Array, leafy: bool) -> None:
        """Let the shadow of one row of a sprite fall on a line of the ground."""
        left, right = max(0, x), min(self.shape[1], x + len(where))
        if not 0 <= y < self.shape[0] or left >= right:
            return
        shade, value = self._shade, where[left - x:right - x].astype(float)
        if leafy:
            shade, value = self._leafy, _leaf_tones(value, self._leaves(np.s_[y, left:right]))
        shade[y, left:right] = np.maximum(shade[y, left:right], value)

    def leaf_shade(self, thing: Standing) -> Array | None:
        """How deep a low thing (bench, wall) lies in the shade of trees, per sprite pixel."""
        spot = thing.rect.clip(pygame.Rect((0, 0), self.shape[::-1]))
        if thing.height is None or max(thing.heights, default=0) > LOW or not spot:
            return None
        shade = np.zeros((thing.rect.h, thing.rect.w))
        inside = spot.move(-thing.rect.x, -thing.rect.y)
        shade[inside.top:inside.bottom, inside.left:inside.right] = \
            self._crowns[spot.top:spot.bottom, spot.left:spot.right]
        return shade * LEAF_SHADE if shade.any() else None

    # ── Growth ───────────────────────────────────────────────────────────────

    def finish(self, lying: pygame.Surface) -> pygame.Surface:
        """Lay the shadows, let things grow, and return the finished ground.

        ``lying`` holds what is flat on it or built into it (terrace walls, beds of vegetables).
        """
        shade = np.round(np.clip(blur(self._shade, 2), 0, 1.4) * 6) / 6      # soft in steps
        shade = np.maximum(shade, self._leafy)
        self._darkness = shade
        pixels = np.clip(self._ground.color, 0, 255).astype(np.uint8)
        dark = shade > 0
        color = self._ground.color[dark] * (1 - shade[dark][:, None] * (1 - np.array(SHADOW_TINT)))
        pixels[dark] = np.clip(color, 0, 255)
        surface = pygame.image.frombytes(pixels.tobytes(), self.shape[::-1], "RGB")
        self._grow(surface, shade)
        surface.blit(lying, (0, 0))
        return surface.convert() if pygame.display.get_surface() else surface

    def waves(self) -> tuple[tuple[int, int], list[pygame.Surface]] | None:
        """The water, to lay over the finished ground at a place: one picture per frame."""
        if self._sea is None:
            return None
        window = self._sea.window
        frames = paint_water(self._sea, self._ground.color[window], self._darkness[window],
                             self._seed)
        return (self._sea.left, self._sea.top), [
            pygame.image.frombytes(frame.tobytes(), frame.shape[1::-1], "RGBA") for frame in frames]

    def _grow(self, surface: pygame.Surface, shade: Array) -> None:
        """Scatter plants, stones and leaves, back to front."""
        dice = rng("growth", self._seed)
        lush = fractal(self.shape, 60, "lush", self._seed)
        bloom = fractal(self.shape, 75, "bloom", self._seed)
        rocky = fractal(self.shape, 90, "rocky", self._seed)
        height, width = self.shape
        rows, columns = range(4, height, GROWTH_STEP - 4), range(4, width, GROWTH_STEP)
        rolls = iter(dice.random((len(rows) * len(columns), 4)).tolist())
        for y in rows:
            for x in columns:
                roll, shift_x, shift_y, pick = next(rolls)
                px = min(width - 1, int(x + (shift_x - 0.5) * GROWTH_STEP * 1.6))
                py = min(height - 1, int(y + (shift_y - 0.5) * GROWTH_STEP * 1.4))
                kind = self._what_grows(max(0, py), max(0, px), roll, lush, bloom, rocky)
                if kind is None or kind == "stone" and self._taken[py, px]:
                    continue
                sprite = scatter(kind, int(pick * SCATTER[kind]))
                if shade[py, px] > 0.5:
                    sprite = _shaded(kind, int(pick * SCATTER[kind]))
                surface.blit(sprite, sprite.get_rect(midbottom=(px, py)))

    def _what_grows(self, y: int, x: int, roll: float, lush: Array, bloom: Array,
                    rocky: Array) -> str | None:
        """What stands on a spot; plants and stones keep to patches, as they do outside."""
        wear = self._ground.edge[y, x]
        if self._ground.shore is not None and wear > 9 and self._ground.shore[y, x] > -2 * BEACH:
            dry = self._ground.shore[y, x] < -30                # above the weed of the last storm
            return "stone" if dry and roll < 0.012 else "dry_tuft" if dry and roll < 0.03 else None
        stony = max(0.0, rocky[y, x] - 0.52)
        if self._litter[y, x] and roll < 0.16:
            return list(LITTER.values())[self._litter[y, x] - 1]
        if self._ground.bare[y, x]:
            chances = (("pebble", 0.01 + 0.25 * stony),) if wear > 7 else \
                (("tuft", 0.14), ("pebble", 0.03 + 0.5 * stony), ("stone", 0.2 * stony))
        elif wear > -12:                                # the verge: nobody treads here
            chances = (("tuft", 0.26), ("dry_tuft", 0.10), ("weed", 0.03), ("flower", 0.03),
                       ("pebble", 0.02 + 0.3 * stony), ("stone", 0.3 * stony))
        else:
            rich = lush[y, x]
            chances = (("tuft", 0.02 + 0.8 * max(0.0, rich - 0.52)),
                       ("dry_tuft", 0.004 + 0.7 * max(0.0, 0.4 - rich)),
                       ("tall_grass", 0.5 * max(0.0, 0.36 - rich)),
                       ("thyme", 1.6 * max(0.0, 0.40 - bloom[y, x]) * min(1.0, 8 * stony)),
                       ("flower", 1.1 * max(0.0, bloom[y, x] - 0.62)),
                       ("weed", 0.002 + 0.12 * max(0.0, rich - 0.56)),
                       ("pebble", 0.12 * stony), ("stone", 0.08 * stony))
        roll = 1 - roll                                 # independent of the litter's share
        for kind, chance in chances:
            if roll < chance:
                return kind
            roll -= chance
        return None

    def foot(self, thing: Standing) -> tuple[pygame.Surface, tuple[int, int]] | None:
        """What grows in front of an object's base, and its offset from the sprite's corner."""
        if thing.foot is None:
            return None
        solid = pygame.surfarray.array_alpha(thing.sprite).T > 128
        base = thing.base - thing.rect.y
        dice = rng("foot", self._seed, *thing.rect.topleft)
        m = FOOT_MARGIN
        overlay = pygame.Surface((solid.shape[1] + 2 * m, solid.shape[0] + 2 * m), pygame.SRCALPHA)
        column = int(dice.integers(0, 6))
        while column < solid.shape[1]:
            rows = np.flatnonzero(solid[:, column])
            if len(rows) and rows[-1] >= base - FOOT_LIFT:
                bare = self.is_bare(thing.rect.x + column, thing.rect.y + rows[-1] + 3)
                roll = dice.random()
                kind = None
                if not bare:
                    kind = "tuft" if roll < 0.55 else "dry_tuft" if roll < 0.66 else \
                        "weed" if roll < 0.73 else None
                elif roll < 0.2:                        # people walk here
                    kind = "pebble" if roll < 0.12 else "tuft"
                if kind:
                    sprite = scatter(kind, int(dice.integers(SCATTER[kind])))
                    overlay.blit(sprite, sprite.get_rect(
                        midbottom=(column + m, int(rows[-1]) + 3 + m)))
            column += int(dice.integers(4, 11))
        grown = overlay.get_bounding_rect()                     # mostly a strip at the bottom
        return (overlay.subsurface(grown).copy(), (grown.x - m, grown.y - m)) if grown else None


def _leaf_tones(cover: Array, leaves: Array) -> Array:
    """The shade under ``cover`` (0 open sky, 1 a full crown): sun spots and two flat tones."""
    dark = np.minimum(cover, 1) * (1 - LEAF_GAPS) - leaves
    thin, deep = LEAF_TONES
    return np.where(dark > LEAF_THIN, deep, np.where(dark > 0, thin, 0))


def thrown(height: int) -> tuple[int, int]:
    """How far from its foot a point this high (px) throws its shadow."""
    return round(height * SHADOW_REACH[0]), round(height * SHADOW_REACH[1])


def _shaded(kind: str, variant: int) -> pygame.Surface:
    """A scattered thing standing in the shade."""
    key = (kind, variant)
    if key not in _SHADED:
        _SHADED[key] = in_shade(scatter(kind, variant))
    return _SHADED[key]


_SHADED: dict[tuple[str, int], pygame.Surface] = {}
