"""The outdoor ground of a map, and how the things on it belong to it.

Built once when a map loads, from its JSON:

- **Ground:** grass everywhere, bare where the tile grid says path, earth or cobble, along
  the curved ``"paths"`` and inside the ``"yards"`` (see :func:`wear_fields`).
- **Shadows:** every object on the single pixel grid throws its own silhouette away from the
  sun and darkens the ground it touches.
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
from systems.sprites.ground import Ground, paint_ground
from systems.sprites.paint import (
    SHADOW_TINT, Array, Shape, blur, distance, fractal, in_shade, noise, polygon, rng,
)
from systems.sprites.palette import smooth
from systems.sprites.scatter import SCATTER, scatter
from systems.sprites.tiles import COBBLE_ID, EARTH_ID, GRASS_ID, GROUND_TYPES, PATH_ID

KINDS = ("earth", "slabs")              # what ``paths`` and ``yards`` can be made of

SHADOW_REACH = (0.68, -0.36)            # where a px of height throws its shadow: right, behind
SHADOW_MAX = 300                        # px of height that still count
LEAF_GAPS = 0.36                        # share of light that falls through a crown
BUILDING = 48                           # px: what is taller than this has a roof on top,
ROOF_RISE = 38                          # with a ridge this much higher than its walls
UNDER_CROWN = 0.95                      # shade right below a tree, sun or not
CONTACT = 0.55                          # darkness right where a thing touches the ground
FOOT_MARGIN = 14                        # px a foot may reach beyond its object's sprite
FOOT_LIFT = 12                          # outline higher than this above the base isn't a foot
WEAR_REACH = 60                         # px beside a path that still know it is there
GROWTH_STEP = 13                        # px between spots where something may grow
LOW = 30                                # px: things up to this height lie in leaf shade...
LEAF_SHADE = 0.7                        # ...this deep
LITTER = {"litter": "leaf_litter", "needles": "needles"}   # a tree's foot: what it drops
LITTER_REACH = 2.6                      # tiles around a trunk where leaves lie


@dataclass
class Standing:
    """An object as the ground sees it: its sprite's place, where it touches, what falls off.

    ``foot`` is what gathers at its base (see ``ObjectType``); trees drop leaves or needles.
    ``height`` is how tall a boxy thing (house, wall) stands, in px. Without one the object
    counts as upright and flat, like a tree, and throws the shadow of its own outline; 0 is
    a terrace wall, with higher ground behind it.
    """

    sprite: pygame.Surface
    rect: pygame.Rect
    footprints: list[pygame.Rect]
    foot: str | None
    height: int | None = None

    @property
    def base(self) -> int:
        return max((f.bottom for f in self.footprints), default=self.rect.bottom)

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

    def add(kind: str, field: Array) -> None:
        fields[kind] = field if fields[kind] is None else np.maximum(fields[kind], field)

    for path in data.get("paths", []):
        points = [(x * s.TILE, y * s.TILE) for x, y in path["points"]]
        half = path["width"] * s.TILE / 2
        add(path.get("kind", "earth"), half - distance(shape, _curve(points), half + WEAR_REACH))
    for yard in data.get("yards", []):
        points = smooth([(x * s.TILE, y * s.TILE) for x, y in yard["points"]], 5)
        away = distance(shape, [*points, points[0]], WEAR_REACH)
        add(yard.get("kind", "earth"), np.where(polygon(shape, points), away, -away))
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


@functools.lru_cache(maxsize=4)
def _painted(layout: str) -> Ground:
    """The bare ground of a map layout; kept, so going in and out of a house is quick."""
    data = json.loads(layout)
    fields = wear_fields(data)
    return paint_ground((data["height"] * s.TILE, data["width"] * s.TILE),
                        fields["earth"], fields["slabs"], data["name"])


class Terrain:
    """The painted ground of one map; ``surface`` is ready once ``finish`` has run."""

    def __init__(self, data: dict) -> None:
        self._seed = data["name"]
        self.shape: Shape = (data["height"] * s.TILE, data["width"] * s.TILE)
        self._ground = _painted(json.dumps(
            {key: data[key] for key in ("name", "width", "height", "ground", "paths", "yards")
             if key in data}))
        self._shade = np.zeros(self.shape)
        self._crowns = np.zeros(self.shape)                 # the part of it from above
        self._litter = np.zeros(self.shape, np.uint8)       # 0, or 1 + index into LITTER

    @staticmethod
    def needed(data: dict) -> bool:
        """Whether a map has any open ground (interiors are laid out in floor tiles)."""
        return any(tile in GROUND_TYPES and GROUND_TYPES[tile].draw is None
                   for row in ground_of(data) for tile in row)

    def is_bare(self, x: float, y: float) -> bool:
        """Whether a world position is trodden earth or stone rather than grass."""
        row, column = int(y), int(x)
        inside = 0 <= row < self.shape[0] and 0 <= column < self.shape[1]
        return inside and bool(self._ground.bare[row, column])

    # ── Shadows ──────────────────────────────────────────────────────────────

    def stand(self, thing: Standing) -> None:
        """Let an object darken the ground: its cast shadow and where it touches."""
        if thing.height is None:
            self._cast_outline(thing)
        else:
            self._cast_box(thing.footprints, thing.height)
        for f in thing.footprints:
            if thing.height == 0:                       # the ground behind is level with it
                f = pygame.Rect(f.x, f.bottom - 8, f.w, 8)
            around = f.inflate(18, 14).move(2, 1)
            spot = np.zeros((around.h, around.w))
            spot[6:-6, 8:-8] = 1
            spot = np.clip(blur(spot, 4) * 1.5, 0, 1) * CONTACT / 0.4
            for i, line in enumerate(spot):
                self._darken(around.y + i, around.x, line > 0.05, line)
        if thing.litter:
            self._stand_under_crown(thing)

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
        pool = UNDER_CROWN * np.minimum(pool, 1) * self._leaves_let_through[area]
        self._shade[area] = np.maximum(self._shade[area], pool)
        self._crowns[area] = np.maximum(self._crowns[area], pool)

    @functools.cached_property
    def _leaves_let_through(self) -> Array:
        """Spots of light under trees: 1 in full shade, down to 0.3 where the sun gets in."""
        gaps = noise(self.shape, 7, "gaps", self._seed) * 0.6 \
            + noise(self.shape, 15, "holes", self._seed) * 0.4
        return np.where(gaps < np.quantile(gaps, LEAF_GAPS), 0.3, 1.0)

    def _cast_outline(self, thing: Standing) -> None:
        """The outline of an upright thing, laid down on the ground row by row."""
        solid = pygame.surfarray.array_alpha(thing.sprite).T > 128
        through = self._leaves_let_through if thing.litter else None
        base = thing.base - thing.rect.y
        for row in range(max(0, base - SHADOW_MAX), min(base, solid.shape[0])):
            x, y = _thrown(base - row)
            self._darken(thing.base - 2 + y, thing.rect.x + x, solid[row], 1.0, through)

    def _cast_box(self, footprints: list[pygame.Rect], height: int) -> None:
        """The shadow of something as deep as its footprint and ``height`` px tall.

        Above the walls of a building the shadow narrows towards the ridge of the roof.
        """
        ridge = ROOF_RISE if height > BUILDING else 0
        for f in footprints:
            for rise in range(0, height + ridge, 2):
                x, y = _thrown(rise)
                eave = round(f.h / 2 * max(0, rise - height) / ridge) if ridge else 0
                left, top = max(0, f.x + x), max(0, f.y + y + eave)
                if f.right + x > left and f.bottom + y - eave > top:
                    self._shade[top:f.bottom + y - eave, left:f.right + x] = 1.0

    def _darken(self, y: int, x: int, where: Array, amount: Array | float,
                through: Array | None = None) -> None:
        """Deepen the shade on one line of the ground, clipped at the map's edges.

        ``through`` is a picture of how much of it the leaves above let fall.
        """
        left, right = max(0, x), min(self.shape[1], x + len(where))
        if not 0 <= y < self.shape[0] or left >= right:
            return
        part = np.s_[left - x:right - x]
        value = np.where(where[part], amount[part] if np.ndim(amount) else amount, 0)
        if through is not None:
            value = value * through[y, left:right]
        self._shade[y, left:right] = np.maximum(self._shade[y, left:right], value)

    def leaf_shade(self, thing: Standing) -> Array | None:
        """How deep a low thing (bench, wall) lies in the shade of trees, per sprite pixel."""
        spot = thing.rect.clip(pygame.Rect((0, 0), self.shape[::-1]))
        if thing.height is None or thing.height > LOW or not spot:
            return None
        shade = np.zeros((thing.rect.h, thing.rect.w))
        inside = spot.move(-thing.rect.x, -thing.rect.y)
        shade[inside.top:inside.bottom, inside.left:inside.right] = \
            self._crowns[spot.top:spot.bottom, spot.left:spot.right]
        return np.round(blur(shade, 1) * LEAF_SHADE * 6) / 6 if shade.any() else None

    # ── Growth ───────────────────────────────────────────────────────────────

    def finish(self) -> pygame.Surface:
        """Lay the shadows, let things grow, and return the finished ground."""
        shade = np.round(np.clip(blur(self._shade, 2), 0, 1.4) * 6) / 6      # soft in steps
        color = self._ground.color * (1 - shade[..., None] * (1 - np.array(SHADOW_TINT)))
        pixels = np.clip(color, 0, 255).astype(np.uint8)
        surface = pygame.image.frombytes(pixels.tobytes(), self.shape[::-1], "RGB")
        self._grow(surface, shade)
        return surface.convert() if pygame.display.get_surface() else surface

    def _grow(self, surface: pygame.Surface, shade: Array) -> None:
        """Scatter plants, stones and leaves, back to front."""
        dice = rng("growth", self._seed)
        lush = fractal(self.shape, 60, "lush", self._seed)
        bloom = fractal(self.shape, 75, "bloom", self._seed)
        rocky = fractal(self.shape, 90, "rocky", self._seed)
        height, width = self.shape
        for y in range(4, height, GROWTH_STEP - 4):
            for x in range(4, width, GROWTH_STEP):
                roll, shift_x, shift_y, pick = dice.random(4)
                px = min(width - 1, int(x + (shift_x - 0.5) * GROWTH_STEP * 1.6))
                py = min(height - 1, int(y + (shift_y - 0.5) * GROWTH_STEP * 1.4))
                kind = self._what_grows(max(0, py), max(0, px), roll, lush, bloom, rocky)
                if kind is None:
                    continue
                sprite = scatter(kind, int(pick * SCATTER[kind]))
                if shade[py, px] > 0.5:
                    sprite = _shaded(kind, int(pick * SCATTER[kind]))
                surface.blit(sprite, sprite.get_rect(midbottom=(px, py)))

    def _what_grows(self, y: int, x: int, roll: float, lush: Array, bloom: Array,
                    rocky: Array) -> str | None:
        """What stands on a spot; plants and stones keep to patches, as they do outside."""
        wear = self._ground.edge[y, x]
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
                       ("thyme", 0.4 * max(0.0, 0.42 - bloom[y, x])),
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
        return overlay, (-m, -m)


def _thrown(height: int) -> tuple[int, int]:
    """How far from its foot a point this high (px) throws its shadow."""
    return round(height * SHADOW_REACH[0]), round(height * SHADOW_REACH[1])


def _shaded(kind: str, variant: int) -> pygame.Surface:
    """A scattered thing standing in the shade."""
    key = (kind, variant)
    if key not in _SHADED:
        _SHADED[key] = in_shade(scatter(kind, variant))
    return _SHADED[key]


_SHADED: dict[tuple[str, int], pygame.Surface] = {}
