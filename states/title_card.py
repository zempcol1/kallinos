"""Title card — a full-screen chapter/milestone card between scenes."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

import settings as s
from game.state_machine import State
from systems import controls
from systems.sprites import wreath
from ui.effects import draw_leaves, draw_motes, ease_out
from ui.widgets import draw_ornament_rules, draw_shadowed_text, draw_vase, font

if TYPE_CHECKING:
    from game.game import Game


class TitleCard(State):
    """A painted vase with a laurel wreath, a title and a subtitle; continues on Enter.

    Change to it with params:
        {
            "title": str,
            "subtitle": str,
            "next_state": str,         # state to change to afterwards
            "next_params": dict | None,
        }
    """

    HINT_DELAY_MS = 1000
    TITLE_FADE_MS = 700
    RISE = 16             # title drifts up this many pixels while fading in
    MOTES = 24
    MOTE_RISE_MS = 5000
    MOTE_SWAY = 12
    MOTE_ALPHA = 140
    LEAVES = 9
    LEAF_FALL_MS = 14000
    LEAF_COLORS = ((128, 142, 84), (170, 178, 112), (94, 110, 66))
    WREATH_Y = -112       # wreath, title, subtitle and hint, from the screen's center
    TITLE_Y = 18
    SUBTITLE_Y = 68
    HINT_Y = 134

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self._params: dict = {}
        self._timer = 0.0

    def enter(self, params: dict | None = None) -> None:
        self.game.audio.stop_music()
        self.game.audio.play("chime")
        self._params = params or {}
        self._timer = 0.0

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        if self._timer < self.HINT_DELAY_MS:
            return
        if any(key in controls.CONFIRM for key in controls.pressed_keys(events)):
            self.game.state_machine.change(self._params["next_state"],
                                           self._params.get("next_params"))

    def update(self, dt: float) -> None:
        self._timer += dt

    def render(self, surface: pygame.Surface) -> None:
        draw_vase(surface)
        cx, cy = s.SCREEN_WIDTH // 2, s.SCREEN_HEIGHT // 2
        # Golden motes drifting up, as from Athena's olive
        draw_motes(surface, (0, s.SCREEN_HEIGHT), (s.SCREEN_WIDTH, s.SCREEN_HEIGHT), self._timer,
                   count=self.MOTES, rise_ms=self.MOTE_RISE_MS, sway=self.MOTE_SWAY,
                   alpha=self.MOTE_ALPHA)

        draw_leaves(surface, self._timer, count=self.LEAVES, fall_ms=self.LEAF_FALL_MS,
                    colors=self.LEAF_COLORS, pixel=s.SCALE)

        fade = min(1.0, self._timer / self.TITLE_FADE_MS)
        rise = round((1 - ease_out(fade)) * self.RISE)
        card = pygame.Surface(surface.get_size(), pygame.SRCALPHA) if fade < 1 else surface
        prize = wreath()
        card.blit(prize, prize.get_rect(center=(cx, cy + self.WREATH_Y + rise)))
        draw_shadowed_text(card, self._params.get("title", ""), font(52),
                           (cx, cy + self.TITLE_Y + rise), s.COLOR_TITLE_GOLD, anchor="center")
        subtitle = draw_shadowed_text(card, self._params.get("subtitle", ""), font(28),
                                      (cx, cy + self.SUBTITLE_Y + rise), s.COLOR_SAND,
                                      anchor="center")
        draw_ornament_rules(card, subtitle)
        if card is not surface:
            card.set_alpha(int(255 * fade))
            surface.blit(card, (0, 0))

        if self._timer >= self.HINT_DELAY_MS:
            pulse = 0.55 + 0.45 * math.sin((self._timer - self.HINT_DELAY_MS) / 400)
            hint = font(24).render("Press Enter to continue", True, s.COLOR_TEXT_DIM)
            hint.set_alpha(int(255 * pulse))
            surface.blit(hint, hint.get_rect(center=(cx, cy + self.HINT_Y)))
