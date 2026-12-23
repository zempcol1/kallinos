"""Something just found: it leaps up over the finder's head, glints there and is packed away."""

from __future__ import annotations

import math

import pygame

from entities.character import Character
from systems.sprites import item
from ui.effects import draw_motes, ease_out


class Find:
    """An item on its way from where it lay into the bag of ``finder``."""

    LEAP_MS = 380
    HOLD_MS = 700
    PACK_MS = 260
    ARC = 16                    # px the leap bends upwards
    LIFT = 14                   # px between the head and the middle of the item
    SINK = 22                   # px it goes down while it is packed away
    MOTES = 7
    MOTE_BOX = (40, 34)

    def __init__(self, item_id: str, start: tuple[int, int], finder: Character) -> None:
        self._sprite = item(item_id)
        self._start = start
        self._finder = finder
        self._age = 0.0

    @property
    def done(self) -> bool:
        return self._sprite is None or self._age >= self.LEAP_MS + self.HOLD_MS + self.PACK_MS

    def update(self, dt: float) -> None:
        self._age += dt

    def render(self, surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        if self.done:
            return
        head = self._finder.sprite_rect
        up = ease_out(self._age / self.LEAP_MS)
        x = self._start[0] + (head.centerx - self._start[0]) * up
        y = self._start[1] + (head.top - self.LIFT - self._start[1]) * up \
            - self.ARC * math.sin(math.pi * up)
        packed = max(0.0, (self._age - self.LEAP_MS - self.HOLD_MS) / self.PACK_MS)
        center = round(x - cam_x), round(y - cam_y + self.SINK * packed ** 2)
        shown = 1 - packed
        wide, tall = self.MOTE_BOX
        if up >= 1:
            draw_motes(surface, (center[0] - wide / 2, center[1] + tall / 2), (wide, tall),
                       self._age, count=self.MOTES, rise_ms=1100, sway=3,
                       alpha=round(230 * shown), glints=True)
        sprite = self._sprite
        if packed:
            sprite = sprite.copy()
            sprite.set_alpha(round(255 * shown))
        surface.blit(sprite, sprite.get_rect(center=center))
