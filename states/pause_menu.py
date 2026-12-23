"""Pause menu — the shell around the pages in ``states/pause_pages.py``."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame

import settings as s
from game.state_machine import State
from states.pause_pages import PAGES, Page
from systems import controls
from ui.effects import draw_veil
from ui.menu import Menu
from ui.widgets import draw_list, draw_meander, draw_panel, draw_shadowed_text, font

if TYPE_CHECKING:
    from game.game import Game


class PauseMenu(State):
    """Overlay on the map: page names on the left, the chosen page on the right.

    Push with params ``{"scene": Exploration}``. Moving through the names
    previews each page; confirming steps into it, Esc steps back out. The mouse
    can click a name at any time, or right into the page. A new page (quests,
    map...) is a ``Page`` subclass added to ``PAGES``.
    """

    VEIL_ALPHA = 150
    NAV_PANEL = pygame.Rect(86, 22, 218, 478)
    PAGE_PANEL = pygame.Rect(314, 22, 560, 478)
    PAGE_MARGIN = (28, 22)
    TITLE_HEIGHT = 44              # page title and the Greek key below it
    KEY_HEIGHT = 10
    HINT_Y = s.SCREEN_HEIGHT - 30
    NAV_ROW_HEIGHT = 44
    HINT = "Up / Down  choose     Enter  open     Esc  close"
    ASK_PANEL = pygame.Rect(250, 180, 460, 172)
    NO, YES = "No", "Yes"
    ANSWER_REACH = (72, 28)        # how much larger than the word the mouse can hit

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self.scene = None
        self._pages: list[Page] = [page(self) for page in PAGES]
        self._nav = Menu(game.audio, [page.title for page in self._pages])
        self._inside = False                        # the keys go to the page, not the names
        self._answer = Menu(game.audio, [self.NO, self.YES], horizontal=True)
        self._question = ""
        self._on_yes: Callable[[], None] | None = None
        self.time = 0.0

    def enter(self, params: dict | None = None) -> None:
        self.scene = (params or {}).get("scene")
        self.time = 0.0
        self._inside = False
        self._question = ""
        self._nav.reset()
        self._page.open()
        self.game.audio.play("menu_select")

    @property
    def _page(self) -> Page:
        return self._pages[self._nav.selected]

    # ── For the pages ────────────────────────────────────────────────────────

    def ask(self, question: str, on_yes: Callable[[], None]) -> None:
        """A yes/no box over the menu; starts on No, so Enter twice never overwrites."""
        self._question, self._on_yes = question, on_yes
        self._answer.reset()

    # ── Input ────────────────────────────────────────────────────────────────

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        for event in events:
            if self._question:
                self._handle_answer(event)
            elif self._inside and not self._nav.clicked(event):
                self._handle_page(event)
            elif controls.goes_back(event):
                self.game.state_machine.pop()
            elif controls.clicked(event) and self.PAGE_PANEL.collidepoint(event.pos):
                self._inside = self._page.step_in()
                if self._inside:
                    self._page.handle(event)        # the click already means what is under it
            else:
                self._handle_nav(event)
            if self.game.state_machine.current is not self:
                return      # closed, or a save was loaded: the other keys are not ours

    def _handle_page(self, event: pygame.event.Event) -> None:
        if not controls.goes_back(event):
            self._page.handle(event)
        elif not self._page.step_back():
            self._inside = False
            self.game.audio.play("menu_move")

    def _handle_nav(self, event: pygame.event.Event) -> None:
        before = self._nav.selected
        confirmed = self._nav.handle(event) or controls.pressed(event, controls.RIGHT)
        if self._nav.selected != before or self._inside:
            self._page.open()
        if not confirmed:
            return
        self._inside = self._page.step_in()
        if self._inside or self._question:
            self.game.audio.play("menu_select")
        elif not controls.clicked(event):       # a click has done its work: the page is shown
            self.game.audio.play("deny")

    def _handle_answer(self, event: pygame.event.Event) -> None:
        confirmed = self._answer.handle(event)
        if not confirmed and not controls.goes_back(event):
            return
        self._question = ""
        if confirmed and self._answer.choice == self.YES:
            self._on_yes()

    def update(self, dt: float) -> None:
        self.time += dt
        self._page.update(dt)

    # ── Rendering ────────────────────────────────────────────────────────────

    def render(self, surface: pygame.Surface) -> None:
        draw_veil(surface, self.VEIL_ALPHA)
        nav = self.NAV_PANEL
        draw_panel(surface, nav, ornate=True)
        draw_list(surface, self._nav, pygame.Rect(nav.x + 16, nav.y + 38, nav.w - 32, nav.h),
                  self.NAV_ROW_HEIGHT, self.time, active=not self._inside)

        panel, page = self.PAGE_PANEL, self._page
        draw_panel(surface, panel, ornate=True)
        area = panel.inflate(-2 * self.PAGE_MARGIN[0], -2 * self.PAGE_MARGIN[1])
        draw_shadowed_text(surface, page.title, font(30), area.topleft, s.COLOR_TITLE_GOLD)
        draw_meander(surface, pygame.Rect(area.x, area.y + self.TITLE_HEIGHT - self.KEY_HEIGHT,
                                          area.w, self.KEY_HEIGHT), framed=False)
        area.y += self.TITLE_HEIGHT + 12
        area.h -= self.TITLE_HEIGHT + 12
        page.draw(surface, area, self._inside)

        draw_shadowed_text(surface, page.hint if self._inside else self.HINT, font(22),
                           (s.SCREEN_WIDTH // 2, self.HINT_Y), s.COLOR_TEXT_DIM, anchor="midtop")
        if self._question:
            self._draw_question(surface)

    def _draw_question(self, surface: pygame.Surface) -> None:
        draw_veil(surface, self.VEIL_ALPHA)
        panel = self.ASK_PANEL
        draw_panel(surface, panel, ornate=True)
        y = panel.y + 32
        for line in self._question.split("\n"):
            draw_shadowed_text(surface, line, font(24), (panel.centerx, y), anchor="midtop")
            y += font(24).get_linesize()
        for i, option in enumerate(self._answer.options):
            chosen = i == self._answer.selected
            x = panel.centerx + (i * 2 - 1) * 70
            word = draw_shadowed_text(surface, option, font(30), (x, panel.bottom - 44),
                                      s.COLOR_TITLE_GOLD if chosen else s.COLOR_SAND,
                                      anchor="center")
            self._answer.rects[i] = word.inflate(self.ANSWER_REACH)
            if chosen:
                pygame.draw.line(surface, s.COLOR_TITLE_GOLD, (x - 26, panel.bottom - 26),
                                 (x + 26, panel.bottom - 26), 2)
