"""Shared base for anything humanoid that stands on the map."""

from __future__ import annotations

import math

import pygame

import settings as s
from systems.sprites import WALK_FRAMES, Look, character, character_shadow


class Character:
    """Position, collision box, facing, and walk-cycle rendering.

    ``x``/``y`` is the center of the collision box, which covers only the
    feet so characters can walk close to (and behind) trees and fences. The
    sprite is drawn bottom-aligned on that box; ``depth`` (its bottom edge)
    orders characters against props. ``lift`` raises the sprite off the
    ground (jumps, falls) and ``alpha`` fades it, e.g. in cutscenes.
    Scripts make anyone ``walk`` along tile waypoints.
    """

    DIAGONAL_RATIO = 0.4   # a look/move counts as diagonal when the minor axis is this big

    FOOT_WIDTH = s.TILE // 2
    FOOT_HEIGHT = s.TILE * 5 // 16
    FOOT_INSET = s.TILE // 12   # gap between the feet and the tile's bottom edge
    SHADOW_HEIGHT = 26          # of a grown-up

    def __init__(self, tile_x: float, tile_y: float, look: Look) -> None:
        self.width = self.FOOT_WIDTH
        self.height = self.FOOT_HEIGHT
        self.place(tile_x, tile_y)
        self._look = look
        self.facing = "down"
        self.moving = False
        self.lift = 0.0
        self.alpha = 255
        self.walk_speed: float = s.PLAYER_SPEED     # pixels per second
        self._walk_timer = 0.0

    def tile_position(self, tile_x: float, tile_y: float) -> tuple[float, float]:
        """World position of the feet when standing on a tile, near its bottom edge."""
        return (tile_x * s.TILE + s.TILE // 2,
                (tile_y + 1) * s.TILE - self.FOOT_INSET - self.height // 2)

    def place(self, tile_x: float, tile_y: float) -> None:
        """Stand on a tile (and forget about any path)."""
        self._path: list[tuple[float, float]] = []
        self.x, self.y = self.tile_position(tile_x, tile_y)

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            round(self.x - self.width / 2),
            round(self.y - self.height / 2),
            self.width,
            self.height,
        )

    @property
    def depth(self) -> int:
        return self.rect.bottom

    @property
    def look(self) -> Look:
        return self._look

    @property
    def stature(self) -> float:
        """How tall the person is, as a share of a grown-up."""
        return self.look.stature

    @property
    def sprite(self) -> pygame.Surface:
        return character(self.look, self.facing, self.frame, self.stature)

    @property
    def sprite_rect(self) -> pygame.Rect:
        """Where the sprite is drawn, in world pixels."""
        r = self.rect
        return self.sprite.get_rect(midbottom=(r.centerx, r.bottom))

    @classmethod
    def facing_for(cls, dx: float, dy: float) -> str | None:
        """One of the 8 facings ("down", "up_left"...) for a direction, None if still."""
        if abs(dx) < abs(dy) * cls.DIAGONAL_RATIO:
            dx = 0
        if abs(dy) < abs(dx) * cls.DIAGONAL_RATIO:
            dy = 0
        vertical = "down" if dy > 0 else "up" if dy < 0 else ""
        horizontal = "right" if dx > 0 else "left" if dx < 0 else ""
        return "_".join(part for part in (vertical, horizontal) if part) or None

    def face_towards(self, other_x: float, other_y: float) -> None:
        """Turn to look at a point (e.g. the player who started talking)."""
        self.facing = self.facing_for(other_x - self.x, other_y - self.y) or self.facing

    @property
    def walking(self) -> bool:
        """Still on the way along a scripted path."""
        return bool(self._path)

    def walk(self, path: list[list[float]]) -> None:
        """Walk through tile waypoints (cutscenes), ignoring collisions."""
        self._path = [self.tile_position(tx, ty) for tx, ty in path]

    def follow_path(self, dt: float) -> None:
        """One frame of ``walk`` (or of standing still)."""
        self.moving = self.walking
        if self._path:
            x, y = self._path[0]
            dx, dy = x - self.x, y - self.y
            distance = math.hypot(dx, dy)
            step = self.walk_speed * dt / 1000
            if distance <= step:
                self.x, self.y = self._path.pop(0)
            else:
                self.face_towards(x, y)
                self.x += dx / distance * step
                self.y += dy / distance * step
        self.update_animation(dt)

    def update_animation(self, dt: float) -> None:
        if self.moving:
            self._walk_timer += dt
        else:
            self._walk_timer = 0.0

    @property
    def frame(self) -> int:
        """The frame of the sprite: 0 standing, from 1 on the walk."""
        if not self.moving:
            return 0
        return 1 + int(self._walk_timer // s.WALK_FRAME_MS) % WALK_FRAMES

    def render(self, surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        if self.alpha <= 0:
            return
        r = self.rect.move(-cam_x, -cam_y)
        spr = self.sprite
        if self.alpha < 255:
            spr = spr.copy()
            spr.set_alpha(self.alpha)
        else:
            shadow = character_shadow(round(self.SHADOW_HEIGHT * self.stature))
            surface.blit(shadow, shadow.get_rect(center=(r.centerx, r.bottom - 2)))
        surface.blit(spr, spr.get_rect(midbottom=(r.centerx, r.bottom - round(self.lift))))
