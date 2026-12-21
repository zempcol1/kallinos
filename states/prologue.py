"""The prologue: an invocation to the Muse over a painted frieze, before a new game."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

import settings as s
from game.state_machine import State
from systems import content, controls
from systems.sprites.frieze import SCENE_WIDTH, frieze
from ui.effects import ScreenFade, draw_motes, ease_out
from ui.widgets import font

if TYPE_CHECKING:
    from game.game import Game


class Prologue(State):
    """Glides along the frieze, one verse per picture, then continues to another state.

    Enter shows the rest of a verse at once, then moves on; verses also move on by
    themselves. Escape skips the whole prologue. Change to it with params
    ``{"next_state": str, "next_params": dict | None}``.
    """

    BAND_Y = 78
    TEXT_Y = 446
    LINE_SPACING = 36
    HINT_Y = s.SCREEN_HEIGHT - 34
    BACKGROUND = (22, 16, 18)
    INK = (240, 226, 200)

    GLIDE_MS = 2200             # from one picture to the next
    DRIFT = 0.004               # pixels per ms the view keeps creeping on
    LINE_DELAY_MS = 900         # a line starts to appear this long after the one before
    LINE_FADE_MS = 900
    STAY_MS = 7000              # until the next verse comes by itself
    HINT_DELAY_MS = 2500

    MOTE_BOX = (330, 200, 260)  # around the boy's olive branch: left, width, height
    MOTES = 18
    MOTE_RISE_MS = 5200
    MOTE_SWAY = 10

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self._params: dict = {}
        self._verses: list[list[str]] = []
        self._verse = 0
        self._timer = 0.0           # since the current verse began
        self._from_x = 0.0          # where the view glides from
        self._shown = False         # the player asked to see the whole verse at once
        self._fade = ScreenFade()

    def enter(self, params: dict | None = None) -> None:
        self._params = params or {}
        prologue = content.prologue()
        self._verses = prologue["verses"]
        self._verse = 0
        self._timer = 0.0
        self._from_x = 0.0
        self._shown = False
        self.game.audio.play_music(prologue["music"])
        self.game.audio.play_soundscape(prologue["soundscape"])
        self._fade.fade_in()

    # ── Input and flow ───────────────────────────────────────────────────────

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        for key in controls.pressed_keys(events):
            if self._leaving:
                return
            if key in controls.CANCEL:
                self._leave()
            elif key in controls.CONFIRM:
                if self._complete:
                    self._next()
                else:
                    self._shown = True

    @property
    def _leaving(self) -> bool:
        return self._verse >= len(self._verses)

    @property
    def _complete(self) -> bool:
        """Whether every line of the verse is fully there."""
        lines = len(self._verses[self._verse])
        return self._shown or self._timer >= lines * self.LINE_DELAY_MS + self.LINE_FADE_MS

    def _next(self) -> None:
        if self._verse == len(self._verses) - 1:
            self._leave()
            return
        self._from_x = self._view_x()
        self._verse += 1
        self._timer = 0.0
        self._shown = False

    def _leave(self) -> None:
        self._from_x = self._view_x()
        self._verse = len(self._verses)
        self._fade.fade_out(lambda: self.game.state_machine.change(
            self._params["next_state"], self._params.get("next_params")))

    def update(self, dt: float) -> None:
        self._timer += dt
        self._fade.update(dt)
        if not self._leaving and self._timer >= self.STAY_MS:
            self._next()

    # ── Drawing ──────────────────────────────────────────────────────────────

    def _view_x(self) -> float:
        """The left edge of the view on the frieze, in screen pixels."""
        if self._leaving:
            return self._from_x
        goal = self._verse * SCENE_WIDTH * s.SCALE
        glide = ease_out(self._timer / self.GLIDE_MS)
        x = self._from_x + (goal - self._from_x) * glide + self._timer * self.DRIFT
        return min(x, frieze().get_width() - s.SCREEN_WIDTH)

    def render(self, surface: pygame.Surface) -> None:
        surface.fill(self.BACKGROUND)
        band = frieze()
        view = pygame.Rect(round(self._view_x()), 0, s.SCREEN_WIDTH, band.get_height())
        surface.blit(band, (0, self.BAND_Y), view)
        if not self._leaving:
            if self._verse == len(self._verses) - 1:
                self._draw_blessing(surface)
            self._draw_verse(surface)
            if self._timer >= self.HINT_DELAY_MS:
                hint = font(20).render("Enter: go on    Esc: skip", True, s.COLOR_TEXT_DIM)
                surface.blit(hint, hint.get_rect(center=(s.SCREEN_WIDTH // 2, self.HINT_Y)))
        self._fade.render(surface)

    def _draw_verse(self, surface: pygame.Surface) -> None:
        for i, line in enumerate(self._verses[self._verse]):
            shown = 1.0 if self._shown else (
                (self._timer - (i + 1) * self.LINE_DELAY_MS) / self.LINE_FADE_MS)
            if shown > 0:
                text = font(28).render(line, True, self.INK)
                text.set_alpha(int(255 * min(1.0, shown)))
                surface.blit(text, text.get_rect(
                    center=(s.SCREEN_WIDTH // 2, self.TEXT_Y + i * self.LINE_SPACING)))

    def _draw_blessing(self, surface: pygame.Surface) -> None:
        """Golden motes rise around the branch: somebody has noticed the boy already."""
        left, width, height = self.MOTE_BOX
        bottom = self.BAND_Y + height
        draw_motes(surface, (left, bottom), (width, height), self._timer, count=self.MOTES,
                   rise_ms=self.MOTE_RISE_MS, sway=self.MOTE_SWAY, glints=True, snap=True)
