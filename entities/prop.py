"""Map objects drawn depth-sorted with characters: trees, bushes, fences."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pygame

import settings as s
from entities.reactions import Reactions
from systems.sprites import ObjectType, light_pool, silhouette
from systems.sprites.paint import in_shade

if TYPE_CHECKING:
    from entities.player import Player
    from states.exploration import Exploration


class Prop:
    """One sorted map object, built by ``TileMap`` from the map JSON.

    ``depth`` is the world y of the object's base line: characters whose feet
    are below it are drawn in front of it, others behind. Trees fade while
    the player stands behind them. Harvestable props (``"harvest": item_id``
    in the map JSON) yield that item once, then switch to their picked look:
    fig trees, chests. Props with an ``"examine"`` say something (signs, a well).
    Animated types (fires) pick their frame from the clock, so they also move
    behind a dialogue box.
    """

    SEE_THROUGH_ALPHA = 140
    HIDING_SHARE = 0.2            # covering this much of the player makes a prop fade
    GLOW_ALPHA = 160              # strongest golden glow (scripts set ``glow`` 0–1)
    REACH = (int(s.TILE * 1.4), s.TILE)   # interaction margin (x, y)
    PROMPT_LIFT = s.TILE * 5 // 4                # prompt bubble height above the base
    FRAME_OFFSET_MS = 7           # animation offset per pixel of x, so fires don't sync
    FLICKER = (1.0, 0.9, 0.96, 0.86)                    # firelight strength per frame

    def __init__(self, data: dict, kind: ObjectType, rect: pygame.Rect,
                 footprints: list[pygame.Rect], geometry: tuple) -> None:
        """``geometry`` is what the type's generator takes first: (w, h), or (links,) if tiled."""
        self.id: str | None = data.get("id")
        self.type: str = data["type"]
        self.rect = rect
        self.footprints = footprints
        self.depth = max((f.bottom for f in footprints), default=rect.bottom)
        if kind.sill is not None:               # people walk up its steps, in front of it
            self.depth = rect.bottom - kind.sill
        self.harvest: str | None = data.get("harvest") if kind.harvestable else None
        self.harvest_text: str | None = data.get("harvest_text")
        self.harvested = False
        self.examine = Reactions(data.get("examine"))
        self.world_id = self.id or f"{self.type}@{data['x']},{data['y']}"
        self.faded = False
        self.glow = 0.0
        self.glow_color: tuple = s.COLOR_TITLE_GOLD
        # Grass and stones in front of the base (set by TileMap): (surface, offset)
        self.foot: tuple[pygame.Surface, tuple[int, int]] | None = None

        self.kind = kind
        self._draw_args = (*geometry, data.get("variant", 0))
        self._options = kind.options_from(data)
        # All frames of an animated one at once, so that none is painted in the middle of the game
        self._frames = [kind.draw(*self._draw_args, frame=frame, **self._options)
                        for frame in range(kind.frames)] if kind.frames > 1 else []
        self._sprite = self._frames[0] if self._frames else \
            kind.draw(*self._draw_args, **self._options)
        self._faded_sprite: pygame.Surface | None = None
        self._mask: pygame.Mask | None = None

    @property
    def sprite(self) -> pygame.Surface:
        return self._frames[self._frame] if self._frames else self._sprite

    def set_in_shade(self, depth: np.ndarray) -> None:
        """Lie in the shade of a tree from now on, ``depth`` (0 to 1) deep at each pixel."""
        self._sprite = in_shade(self._sprite, depth)

    @property
    def _frame(self) -> int:
        """Current animation frame; props out of step with each other by position."""
        ticks = pygame.time.get_ticks() + self.rect.x * self.FRAME_OFFSET_MS
        return ticks // self.kind.frame_ms % self.kind.frames

    @property
    def can_harvest(self) -> bool:
        return self.harvest is not None and not self.harvested

    def pick(self) -> str | None:
        """Harvest the prop: returns the item id, or None if nothing is left."""
        if not self.can_harvest:
            return None
        self.harvested = True
        self._sprite = self.kind.draw(*self._draw_args, ripe=False, **self._options)
        self._faded_sprite = self._mask = None
        return self.harvest

    def interaction_rect(self) -> pygame.Rect:
        base = self.footprints[0].unionall(self.footprints[1:]) if self.footprints else self.rect
        return base.inflate(*self.REACH)

    # ── Interactable (props to harvest or examine) ───────────────────────────

    def in_reach(self, player: Player) -> bool:
        return ((self.can_harvest or bool(self.examine))
                and player.reach_rect().colliderect(self.interaction_rect()))

    @property
    def prompt_anchor(self) -> tuple[int, int]:
        return self.interaction_rect().centerx, self.depth - self.PROMPT_LIFT

    def interact(self, scene: Exploration) -> None:
        if not self.can_harvest:
            self.examine.play(scene)
            return
        item_id = self.pick()
        item_data = scene.give_item(item_id)
        if item_data:
            scene.mark_taken(self)
            scene.show_find(item_id, self.prompt_anchor)
            scene.show_toast(self.harvest_text or f"Picked {item_data['name']}", "harvest")

    def update_fade(self, sprite_rect: pygame.Rect, feet_y: int) -> None:
        """Fade if the given character stands behind this prop and is hidden by it."""
        self.faded = (self.kind.see_through and feet_y < self.depth
                      and self.rect.colliderect(sprite_rect) and self._hides(sprite_rect))

    def _hides(self, area: pygame.Rect) -> bool:
        """Whether painted pixels, not just the sprite's empty corners, cover the area."""
        if self._mask is None:
            self._mask = pygame.mask.from_surface(self._sprite)
        covered = self._mask.overlap_area(pygame.Mask(area.size, fill=True),
                                          (area.x - self.rect.x, area.y - self.rect.y))
        return covered > self.HIDING_SHARE * area.w * area.h

    def _render_light(self, surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        """The flickering pool of firelight on the ground around the prop."""
        radius, color = self.kind.light
        pool = light_pool(radius, color, self.FLICKER[self._frame % len(self.FLICKER)])
        x, y = self.interaction_rect().center       # where the fire stands
        surface.blit(pool, pool.get_rect(center=(x - cam_x, y - cam_y)),
                     special_flags=pygame.BLEND_RGB_ADD)

    def render(self, surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        if self.kind.light:
            self._render_light(surface, cam_x, cam_y)
        sprite = self.sprite
        if self.faded:
            if self._faded_sprite is None:
                self._faded_sprite = sprite.copy()
                self._faded_sprite.set_alpha(self.SEE_THROUGH_ALPHA)
            sprite = self._faded_sprite
        pos = (self.rect.x - cam_x, self.rect.y - cam_y)
        surface.blit(sprite, pos)
        if self.foot:
            growth, (dx, dy) = self.foot
            surface.blit(growth, (pos[0] + dx, pos[1] + dy))
        if self.glow > 0:
            # Drawn with the prop, so characters in front of it stay in front
            light = silhouette(self.sprite, self.glow_color)
            alpha = self.GLOW_ALPHA * self.glow
            light.set_alpha(int(alpha * (self.SEE_THROUGH_ALPHA / 255 if self.faded else 1)))
            surface.blit(light, pos)
