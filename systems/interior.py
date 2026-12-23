"""The inside of a house: its floor, walls and light, and how the furniture stands in it.

The counterpart of :mod:`systems.terrain` for maps whose tile grid holds floors and walls.
A room is shown with its roof and front wall cut away: the back wall shows its face, the
others only their cut edge, and everything beyond is black. Daylight comes in at the door,
from the same sun as outside.
"""

from __future__ import annotations

import numpy as np
import pygame

import settings as s
from systems.sprites.paint import SHADOW_TINT, Array, Shape, blur, grid, grow, mix
from systems.sprites.rooms import CUT_EDGE, FLOORS, WALLS, cut_edge
from systems.sprites.tiles import GROUND_TYPES
from systems.terrain import SHADOW_REACH, Standing

EDGE = 11                       # px of a cut wall that are shown before it gets black
CORNER_SHADE = 0.5              # how dark it is where floor and wall meet,
CORNER_REACH = 13               # and how far that reaches, px
DAYLIGHT = (1.30, 1.20, 1.0)    # what the sun at the door does to the floor (r, g, b),
# How far it gets, in tiles; how many px it moves to the right per px into the room; what is
# left of the light where it doesn't shine. A map can set its own in ``ambience.daylight``.
DAYLIGHT_FALL = {"reach": 5.0, "lean": 0.5, "dim": (1.0, 1.0, 1.0)}
THROWN = 0.5                    # indoors shadows are short,
THROWN_DEPTH = 0.6              # and light from all sides fills them
CONTACT = 1.1                   # darkness right under a thing
STEPS = 7                       # tones a shadow has from dark to light
UNKNOWN = (255, 0, 255)


class Interior:
    """The painted room of one map; the ground layer is ready once ``finish`` has run."""

    def __init__(self, data: dict) -> None:
        self._seed = data["name"]
        self._sun = DAYLIGHT_FALL | data.get("ambience", {}).get("daylight", {})
        self._tiles = np.array(data["ground"])
        self._ids = self._tiles.repeat(s.TILE, 0).repeat(s.TILE, 1)
        self.shape: Shape = self._ids.shape
        self._floor = np.isin(self._ids, list(FLOORS))
        self._shade = np.zeros(self.shape)
        self._color = self._paint()

    @property
    def bare(self) -> None:
        """No earth to kick up indoors."""
        return None

    # ── The room itself ──────────────────────────────────────────────────────

    def _paint(self) -> Array:
        color = np.zeros((*self.shape, 3))
        for tile_id in np.unique(self._tiles):
            here = self._ids == tile_id
            if tile_id in FLOORS:
                color[here] = FLOORS[tile_id](here, self._seed)[here]
            elif tile_id in WALLS:
                for wall in _blocks(self._tiles == tile_id):
                    x, y, w, h = (value * s.TILE for value in wall)
                    color[y:y + h, x:x + w] = WALLS[tile_id]((h, w), f"{self._seed} {x}")
            elif tile_id not in GROUND_TYPES:
                color[here] = UNKNOWN
        return self._cut_walls(color)

    def _cut_walls(self, color: Array) -> Array:
        """The cut edge of the walls around the room, lit where it drops down to the floor."""
        room = np.isin(self._ids, [*FLOORS, *WALLS])
        near = grow(room, EDGE, corners=True)
        edge = near & ~room
        rim = edge & grow(room)
        color = np.where(edge[..., None], cut_edge(self.shape, self._seed), color)
        color = np.where(rim[..., None], mix(color, CUT_EDGE.glow, 0.55), color)
        outer = edge & grow(~near, 2)
        return np.where(outer[..., None], color * 0.55, color)

    # ── What stands in it ────────────────────────────────────────────────────

    def stand(self, thing: Standing) -> None:
        """Let a piece of furniture darken the floor: a short soft shadow, and where it touches."""
        height = thing.height if thing.height is not None else thing.base - thing.rect.y
        for f in thing.footprints:
            for rise in range(0, round(height * THROWN), 2):
                x, y = round(rise * SHADOW_REACH[0]), round(rise * SHADOW_REACH[1])
                spot = f.move(x, y).clip(pygame.Rect((0, 0), self.shape[::-1]))
                part = self._shade[spot.top:spot.bottom, spot.left:spot.right]
                np.maximum(part, THROWN_DEPTH, out=part)
            around = f.inflate(18, 14).move(2, 1)
            soft = np.zeros((around.h, around.w))
            soft[6:-6, 8:-8] = 1
            soft = np.clip(blur(soft, 4) * 1.5, 0, 1) * CONTACT
            spot = around.clip(pygame.Rect((0, 0), self.shape[::-1]))
            part = self._shade[spot.top:spot.bottom, spot.left:spot.right]
            np.maximum(part, soft[spot.top - around.top:spot.bottom - around.top,
                                  spot.left - around.left:spot.right - around.left], out=part)

    def foot(self, thing: Standing) -> None:
        """Nothing grows around the legs of a table."""

    def leaf_shade(self, thing: Standing) -> None:
        """No trees in here."""

    # ── Light ────────────────────────────────────────────────────────────────

    def finish(self, lying: pygame.Surface) -> pygame.Surface:
        """Light the room and return the finished ground layer.

        ``lying`` holds rugs and what hangs on the walls: it gets the same light and shadows.
        """
        pixels = np.frombuffer(pygame.image.tobytes(lying, "RGBA"), np.uint8)
        pixels = pixels.reshape(*self.shape, 4).astype(float)
        painted = mix(self._color, pixels[..., :3], pixels[..., 3] / 255)
        shade = np.maximum(np.clip(blur(self._shade, 2), 0, 1.3), self._corners())
        shade = np.where(self._floor, np.round(shade * STEPS) / STEPS, 0)
        color = painted * (1 - shade[..., None] * (1 - np.array(SHADOW_TINT)))
        sun = np.where(self._floor, np.round(self._daylight() * STEPS) / STEPS, 0)
        dim = np.array(self._sun["dim"])
        color *= dim + sun[..., None] * (np.array(DAYLIGHT) - dim) * (1 - 0.6 * shade[..., None])
        pixels = np.clip(color, 0, 255).astype(np.uint8)
        surface = pygame.image.frombytes(pixels.tobytes(), self.shape[::-1], "RGB")
        return surface.convert() if pygame.display.get_surface() else surface

    def _corners(self) -> Array:
        """It gets darker towards the walls, most of all under the high back wall."""
        walls = np.isin(self._ids, [tile_id for tile_id, kind in GROUND_TYPES.items()
                                    if kind.solid])
        near = blur(walls.astype(float), CORNER_REACH) * 1.4 * CORNER_SHADE
        faces = np.isin(self._ids, list(WALLS))
        foot = np.zeros(self.shape)
        for step in range(CORNER_REACH):
            foot[step:] = np.maximum(foot[step:], faces[:self.shape[0] - step]
                                     * CORNER_SHADE * (1 - step / CORNER_REACH) * 1.5)
        return np.maximum(near, foot)

    def _daylight(self) -> Array:
        """The patch of sun that falls through every opening in the front wall."""
        y, x = grid(self.shape)
        sun = np.zeros(self.shape)
        openings = np.isin(self._tiles[-1], list(FLOORS))
        for left, _, width, _ in _blocks(openings[None, :]):
            into = self.shape[0] - y
            middle = (left + width / 2) * s.TILE + into * self._sun["lean"]
            half = width * s.TILE / 2 + into * 0.12
            sides = np.clip((half - np.abs(x - middle)) / (2 + into * 0.05), 0, 1)
            fade = np.clip(1.15 - into / (self._sun["reach"] * s.TILE), 0, 1)
            sun = np.maximum(sun, sides * fade)
        return sun


def _blocks(cells: Array) -> list[tuple[int, int, int, int]]:
    """The set cells as (x, y, w, h) rectangles; walls are straight, so there are few."""
    left, blocks = cells.copy(), []
    while left.any():
        y, x = np.argwhere(left)[0]
        w = 1
        while x + w < left.shape[1] and left[y, x + w]:
            w += 1
        h = 1
        while y + h < left.shape[0] and left[y + h, x:x + w].all():
            h += 1
        left[y:y + h, x:x + w] = False
        blocks.append((int(x), int(y), w, h))
    return blocks
