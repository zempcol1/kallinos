"""Debug menu (F1) — start anywhere in the story, with a hero of any level."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

import settings as s
from game import starts
from game.state_machine import State
from systems import content, controls, progression
from systems.sprites import PORTRAIT_SIZE, Look, character, character_shadow
from ui.effects import draw_veil
from ui.menu import Menu
from ui.portraits import draw_portrait
from ui.widgets import draw_list, draw_meander, draw_panel, draw_shadowed_text, font

if TYPE_CHECKING:
    from entities.player import Player
    from game.game import Game


class DebugMenu(State):
    """Overlay on whatever is on screen: the starting points of ``starts.json``.

    Up / Down choose one, Left / Right (or the arrows beside it) the hero's level: never below
    the one he has at that point of the story, from there on in steps of five, with a stop
    wherever a new stage of his life begins. What is started here is never auto-saved.
    """

    TITLE = "Start anywhere"
    HINTS = ("Up / Down  where     Left / Right  level     Enter  start     F1  close",
             "Nothing is saved by itself: your own journey stays as it is.")
    VEIL_ALPHA = 170
    PANEL = pygame.Rect(110, 18, 740, 504)
    MARGIN = (32, 24)
    TITLE_HEIGHT = 48
    LIST_WIDTH = 400
    ROW_HEIGHT = 38
    HINT_SPACING = 24
    PICTURES_Y = 14                 # portrait and map figure, below the title
    FRAME_GAP = 22
    LEVEL_Y = 146
    LEVEL_STEP = 5
    ARROW, ARROW_REACH = 7, 16      # half its height; how much further the mouse can hit
    ARROW_AT = 74                   # from the middle of the word "Level"
    GROUND = (122, 128, 72)
    FEET = 14                       # above the lower edge of the picture
    GROWN_UP = Look(tunic=(150, 104, 76), hair=(62, 44, 32), age=35, bearded=True)

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self._menu = Menu(game.audio)
        self._level = 1                 # what the player asked for; the story may be further
        self._story_levels: list[int] = []
        self._arrows: dict[int, pygame.Rect] = {}
        self._hero: Player | None = None
        self._time = 0.0

    def enter(self, params: dict | None = None) -> None:
        self._menu.refresh([start["name"] for start in content.starts()])
        self._story_levels = [starts.session_at(i).player.level
                              for i in range(len(self._menu.options))]
        self._time = 0.0
        self._meet_hero()
        self.game.audio.play("menu_select")

    def _meet_hero(self) -> None:
        self._hero = starts.session_at(self._menu.selected, self._level).player

    # ── Input ────────────────────────────────────────────────────────────────

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        for event in events:
            step = self._level_step(event)
            before = self._menu.selected
            if step:
                self._change_level(step)
            elif controls.goes_back(event):
                self.game.state_machine.pop()
                return
            elif self._menu.handle(event):
                self.game.audio.play("menu_select")
                self.game.start_at(self._menu.selected, self._level)
                return
            if self._menu.selected != before:
                self._meet_hero()

    def _level_step(self, event: pygame.event.Event) -> int:
        """-1 or 1 if the event asks for another level, else 0."""
        if controls.clicked(event):
            return next((step for step, rect in self._arrows.items()
                         if rect.collidepoint(event.pos)), 0)
        return controls.pressed(event, controls.RIGHT) - controls.pressed(event, controls.LEFT)

    def _change_level(self, step: int) -> None:
        levels = self._levels()
        at = levels.index(self._hero.level) + step
        if 0 <= at < len(levels):
            self._level = levels[at]
            self._meet_hero()
            self.game.audio.play("menu_move")
        else:
            self.game.audio.play("deny")

    def _levels(self) -> list[int]:
        """The levels one can start with at the selected point."""
        first = self._story_levels[self._menu.selected]
        stops = {first, self._hero.level, *(stage["level"] for stage in progression.stages()),
                 *range(self.LEVEL_STEP, content.combat_rules()["levels"]["max"] + 1,
                        self.LEVEL_STEP)}
        return sorted(level for level in stops if level >= first)

    def update(self, dt: float) -> None:
        self._time += dt

    # ── Rendering ────────────────────────────────────────────────────────────

    def render(self, surface: pygame.Surface) -> None:
        draw_veil(surface, self.VEIL_ALPHA)
        draw_panel(surface, self.PANEL, ornate=True)
        area = self.PANEL.inflate(-2 * self.MARGIN[0], -2 * self.MARGIN[1])
        draw_shadowed_text(surface, self.TITLE, font(30), area.topleft, s.COLOR_TITLE_GOLD)
        draw_meander(surface, pygame.Rect(area.x, area.y + self.TITLE_HEIGHT - 14, area.w, 10),
                     framed=False)
        area.y += self.TITLE_HEIGHT + 8
        area.h -= self.TITLE_HEIGHT + 8
        for hint in reversed(self.HINTS):
            area.h -= self.HINT_SPACING
            draw_shadowed_text(surface, hint, font(22), (area.centerx, area.bottom + 6),
                               s.COLOR_TEXT_DIM, anchor="midtop")
        draw_list(surface, self._menu, pygame.Rect(area.x, area.y, self.LIST_WIDTH, area.h),
                  self.ROW_HEIGHT, self._time)
        self._draw_hero(surface, pygame.Rect(area.x + self.LIST_WIDTH, area.y,
                                             area.w - self.LIST_WIDTH, area.h))

    def _draw_hero(self, surface: pygame.Surface, area: pygame.Rect) -> None:
        """His face and his size beside a grown-up, the level below, what he can do."""
        hero = self._hero
        frame = pygame.Rect(0, area.y + self.PICTURES_Y, PORTRAIT_SIZE, PORTRAIT_SIZE)
        frame.right = area.right - 2
        draw_shadowed_text(surface, f"Level {hero.level}", font(24),
                           (frame.x - self.FRAME_GAP // 2, area.y + self.LEVEL_Y),
                           s.COLOR_TITLE_GOLD, anchor="center")
        self._draw_arrows(surface, (frame.x - self.FRAME_GAP // 2, area.y + self.LEVEL_Y))
        self._draw_figures(surface, frame)
        frame.x -= PORTRAIT_SIZE + self.FRAME_GAP
        draw_portrait(surface, frame, hero.look)

        y = area.y + self.LEVEL_Y + 30
        for label, value in (("HP", hero.max_hp), ("Attack", hero.attack_power),
                             ("Defense", hero.defense_power), ("Skills", len(hero.skills))):
            draw_shadowed_text(surface, label, font(24), (frame.x, y), s.COLOR_SAND)
            draw_shadowed_text(surface, str(value), font(24), (area.right, y), anchor="topright")
            y += 28

    def _draw_figures(self, surface: pygame.Surface, frame: pygame.Rect) -> None:
        surface.fill(self.GROUND, frame)
        people = ((self._hero.look, self._hero.stature), (self.GROWN_UP, self.GROWN_UP.stature))
        for i, (look, stature) in enumerate(people):
            feet = (frame.x + frame.w * (2 * i + 1) // 4, frame.bottom - self.FEET)
            shadow = character_shadow(round(self._hero.SHADOW_HEIGHT * stature))
            surface.blit(shadow, shadow.get_rect(center=(feet[0], feet[1] - 2)))
            figure = character(look, stature=stature)
            surface.blit(figure, figure.get_rect(midbottom=feet))
        pygame.draw.rect(surface, s.COLOR_ACCENT_GOLD, frame.inflate(4, 4), 2)

    def _draw_arrows(self, surface: pygame.Surface, middle: tuple[int, int]) -> None:
        levels = self._levels()
        for step, end in ((-1, levels[0]), (1, levels[-1])):
            x, y, size = middle[0] + step * self.ARROW_AT, middle[1], self.ARROW
            pygame.draw.polygon(surface, s.COLOR_TEXT_DISABLED if self._hero.level == end
                                else s.COLOR_ACCENT_GOLD,
                                [(x, y - size), (x + step * size, y), (x, y + size)])
            self._arrows[step] = pygame.Rect(x, y, 0, 0).inflate(2 * (size + self.ARROW_REACH),
                                                                 2 * (size + self.ARROW_REACH))
