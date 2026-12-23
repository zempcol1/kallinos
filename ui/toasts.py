"""Short messages at the top of the map: what was found, a new quest, a level.

Several at once wait for their turn, and each brings its sound along, so good news is never
talked over by other good news.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import pygame

import settings as s
from ui.effects import ease_out
from ui.widgets import draw_ornament_rules, draw_panel, draw_shadowed_text, draw_text_box, font


@dataclass(frozen=True)
class Toast:
    """One message. With a ``heading`` it becomes a banner: something was begun or achieved."""

    text: str
    sound: str | None = None
    heading: str = ""
    note: str = ""              # a last line: what it brought

    @property
    def lasts(self) -> int:
        """ms on screen."""
        return Toasts.BANNER_MS if self.heading else Toasts.TOAST_MS


class Toasts:
    """The queue of messages, shown one after the other."""

    TOAST_MS = 2500
    BANNER_MS = 4000
    IN_MS, OUT_MS = 260, 220
    DROP = 14                   # px they come down by
    TOP = 44
    PADDING = (34, 18)
    LINES = (24, 28, 24)        # heights of heading, text and note
    RULE = 36                   # length of the gold rules beside a heading

    def __init__(self, play: Callable[[str], None]) -> None:
        self._play = play
        self._waiting: list[Toast] = []
        self._since = 0         # pygame ticks; wall-clock so it also passes under overlays

    def clear(self) -> None:
        self._waiting = []

    def show(self, toast: Toast) -> None:
        self._waiting.append(toast)
        if len(self._waiting) == 1:
            self._begin()

    def _begin(self) -> None:
        self._since = pygame.time.get_ticks()
        if self._waiting[0].sound:
            self._play(self._waiting[0].sound)

    @property
    def current(self) -> Toast | None:
        """The message on screen now."""
        if self._waiting and pygame.time.get_ticks() - self._since >= self._waiting[0].lasts:
            self._waiting.pop(0)
            if self._waiting:
                self._begin()
        return self._waiting[0] if self._waiting else None

    def render(self, surface: pygame.Surface) -> None:
        toast = self.current
        if toast is None:
            return
        age = pygame.time.get_ticks() - self._since
        shown = min(ease_out(age / self.IN_MS), (toast.lasts - age) / self.OUT_MS)
        if shown >= 1:
            self._draw(surface, toast)
            return
        layer = pygame.Surface((s.SCREEN_WIDTH, self.TOP + sum(self.LINES) + 60), pygame.SRCALPHA)
        self._draw(layer, toast)
        layer.set_alpha(round(255 * max(0.0, shown)))
        surface.blit(layer, (0, -round((1 - shown) * self.DROP) if age < self.IN_MS else 0))

    def _draw(self, surface: pygame.Surface, toast: Toast) -> None:
        middle = s.SCREEN_WIDTH // 2
        if not toast.heading:
            draw_text_box(surface, toast.text, font(30), (middle, self.TOP + 16))
            return
        rows = [(toast.heading, font(22), s.COLOR_ACCENT_GOLD),
                (toast.text, font(30), s.COLOR_TITLE_GOLD), (toast.note, font(24), s.COLOR_SAND)]
        rows = [(row, height) for row, height in zip(rows, self.LINES) if row[0]]
        pad_x, pad_y = self.PADDING
        wide = max(text_font.size(text)[0] for (text, text_font, _), _ in rows)
        wide = max(wide, font(22).size(toast.heading)[0] + 2 * (self.RULE + 24))
        box = pygame.Rect(0, self.TOP, wide + 2 * pad_x, sum(h for _, h in rows) + 2 * pad_y)
        box.centerx = middle
        draw_panel(surface, box, ornate=True)
        y = box.y + pad_y
        for index, ((text, text_font, color), height) in enumerate(rows):
            rect = draw_shadowed_text(surface, text, text_font, (middle, y + height // 2), color,
                                      anchor="center")
            if index == 0:
                draw_ornament_rules(surface, rect, length=self.RULE, gap=10)
            y += height
