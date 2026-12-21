"""Game Over — shown after losing a fight."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

import settings as s
from game.state_machine import State
from systems import controls
from systems.sprites import laurel
from ui.effects import draw_leaves, draw_veil
from ui.menu import Menu
from ui.widgets import draw_ornament_rules, draw_shadowed_text, draw_vase, font

if TYPE_CHECKING:
    from game.game import Game


class GameOver(State):
    """Offers a retry from the last checkpoint or a return to the title.

    The Fates' thread hangs from above, frayed but not cut.
    """

    RETRY, MAIN_MENU = "Retry", "Main Menu"
    OPTIONS = (RETRY, MAIN_MENU)
    INPUT_DELAY_MS = 800  # Avoid skipping the screen with the key that ended combat
    FADE_MS = 900
    TITLE_Y = 226
    SUBTITLE_Y = 278
    MENU_Y = 372
    MENU_SPACING = 48
    LEAVES = 7            # dry leaves
    LEAF_FALL_MS = 16000
    LEAF_COLORS = ((122, 78, 50), (150, 96, 58), (92, 60, 44))
    THREAD = (190, 46, 40)
    THREAD_END = 176      # where the frayed end hangs
    THREAD_SWAY_MS = 1100

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self._menu = Menu(game.audio, self.OPTIONS)
        self._timer = 0.0

    def enter(self, params: dict | None = None) -> None:
        self.game.audio.stop_music()
        self.game.audio.play_soundscape(None)
        self._menu.reset()
        self._timer = 0.0

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        if self._timer < self.INPUT_DELAY_MS:
            return
        for key in controls.pressed_keys(events):
            if self._menu.handle_key(key):
                self.game.audio.play("menu_select")
                self._select()
                return

    def _select(self) -> None:
        machine = self.game.state_machine
        if self._menu.choice == self.RETRY:
            machine.change("exploration", self.game.session.restore_checkpoint())
        else:
            machine.change("main_menu")

    def update(self, dt: float) -> None:
        self._timer += dt

    def render(self, surface: pygame.Surface) -> None:
        draw_vase(surface)
        draw_leaves(surface, self._timer, count=self.LEAVES, fall_ms=self.LEAF_FALL_MS,
                    colors=self.LEAF_COLORS, pixel=s.SCALE)
        cx = s.SCREEN_WIDTH // 2
        self._draw_thread(surface, cx)
        draw_shadowed_text(surface, "You have fallen", font(64), (cx, self.TITLE_Y),
                           s.COLOR_HP_RED, anchor="center")
        subtitle = draw_shadowed_text(surface, "But the Fates are not done with you yet.",
                                      font(26), (cx, self.SUBTITLE_Y), s.COLOR_SAND,
                                      anchor="center")
        draw_ornament_rules(surface, subtitle)
        draw_veil(surface, 255 * (1 - self._timer / self.FADE_MS))

        if self._timer < self.INPUT_DELAY_MS:
            return
        for i, option in enumerate(self.OPTIONS):
            selected = i == self._menu.selected
            row = draw_shadowed_text(surface, option, font(36),
                                     (cx, self.MENU_Y + i * self.MENU_SPACING),
                                     s.COLOR_TITLE_GOLD if selected else s.COLOR_SAND,
                                     anchor="center")
            if selected:
                left, right = laurel(flip=True), laurel()
                surface.blit(left, left.get_rect(midright=(row.left - 14, row.centery)))
                surface.blit(right, right.get_rect(midleft=(row.right + 14, row.centery)))

    def _draw_thread(self, surface: pygame.Surface, cx: int) -> None:
        """The red thread of life, swaying from the top band down to its frayed end."""
        px = s.SCALE
        for y in range(0, self.THREAD_END, px):
            swing = math.sin(self._timer / self.THREAD_SWAY_MS + y / 90) * 9 * y / self.THREAD_END
            x = cx + round(swing / px) * px
            surface.fill(self.THREAD, (x, y, px, px))
        for dx, dy in ((-1, 0), (1, 1), (-2, 1), (0, 2), (2, 3)):
            surface.fill(self.THREAD, (x + dx * px, self.THREAD_END + dy * px, px, px))
