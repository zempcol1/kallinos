"""Dialogue state — text box with speaker portrait, name tab, typewriter text and choices."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pygame

import settings as s
from game.state_machine import State
from systems import controls
from systems.sprites import Look, continue_arrow, laurel, portrait
from ui.menu import Menu
from ui.widgets import draw_panel, draw_shadowed_text, font, wrap_text

if TYPE_CHECKING:
    from game.game import Game


@dataclass
class _Page:
    """What the box shows at once: a line of dialogue, or part of a long one."""

    speaker: str
    rows: list[str]

    @property
    def length(self) -> int:
        """Characters to type, counting the space each row break swallowed."""
        return len(self.text)

    @property
    def text(self) -> str:
        return " ".join(self.rows)


class Dialogue(State):
    """Displays a sequence of dialogue lines in a text box.

    Push with params:
        {
            "lines": [("Speaker", "Line of text"), ...],   # "" speaker = narration
            "on_complete": callable | None,   # called after the box has closed
            "looks": {speaker: Look},         # optional, shows that speaker's portrait
            "options": ["Yes", "No"],         # optional answers to the last line
            "on_choice": callable,            # called with the picked option's index
        }

    Text types out letter by letter; the first key press finishes the line,
    the next one advances. Lines too long for the box go on in the next one.
    """

    BOX_SIZE = (768, 128)
    MARGIN = 16             # between the box and the screen's bottom edge
    PORTRAIT_FRAME = 100
    PORTRAIT_X = 14         # portrait frame offset from the box's left edge
    PORTRAIT_GAP = 18       # between the portrait and the text
    TEXT_MARGIN = 24
    TEXT_SIZE = 24
    MAX_LINES = 4
    TEXT_TOP = 26           # first row, below the box's top edge
    MOUTH_MS = 75           # one step of the mouth while text types
    TALKING = (0, 1, 2, 1, 0, 1, 1, 2, 2, 1)        # the mouth's steps, see portrait()
    BLINK_EVERY_MS = 3200
    BLINK_MS = 45           # one step of a blink
    BLINK = (1, 2, 2, 1)                            # the lids' steps
    ARROW_BOB_MS = 250
    NARRATION_COLOR = s.COLOR_SAND
    NAME_TAB_FILL = (*s.COLOR_GLAZE, 248)
    BLIP_EVERY = 3          # letters per text blip
    VOICES = ("blip", "blip_low", "blip_high")
    NARRATION_VOICE = "blip_soft"
    ADVANCE_VOLUME = 0.6
    OPTION_HEIGHT = 30
    OPTIONS_PADDING = (20, 14)      # around the list of answers
    OPTIONS_GAP = 10                # between the answers and the text box
    CURSOR_WIDTH = 54               # room for the laurel left of the answers
    CURSOR_SWAY_MS = 300

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self._pages: list[_Page] = []
        self._looks: dict[str, Look] = {}
        self._index = 0
        self._on_complete: Callable[[], None] | None = None
        self._on_choice: Callable[[int], None] | None = None
        self._options = Menu(game.audio)
        self._shown = 0.0       # characters revealed of the current page
        self._timer = 0.0

    def enter(self, params: dict | None = None) -> None:
        params = params or {}
        self._looks = params.get("looks", {})
        self._pages = [page for speaker, text in params.get("lines", [])
                       for page in self._paginate(speaker, text)]
        self._index = 0
        self._on_complete = params.get("on_complete")
        self._on_choice = params.get("on_choice")
        self._options.reset(params.get("options", []))
        self._shown = 0.0
        self._timer = 0.0

    # ── Text layout ──────────────────────────────────────────────────────────

    @property
    def _box(self) -> pygame.Rect:
        box = pygame.Rect((0, 0), self.BOX_SIZE)
        box.midbottom = s.SCREEN_WIDTH // 2, s.SCREEN_HEIGHT - self.MARGIN
        return box

    def _text_x(self, speaker: str) -> int:
        """Where the text starts: right of the portrait, if the speaker has one."""
        if speaker in self._looks:
            return self._box.x + self.PORTRAIT_X + self.PORTRAIT_FRAME + self.PORTRAIT_GAP
        return self._box.x + self.TEXT_MARGIN

    def _paginate(self, speaker: str, text: str) -> list[_Page]:
        """Wrap a line of dialogue and split it into boxes of ``MAX_LINES`` rows."""
        width = self._box.right - self.TEXT_MARGIN - self._text_x(speaker)
        rows = wrap_text(text, font(self.TEXT_SIZE), width)
        return [_Page(speaker, rows[i:i + self.MAX_LINES])
                for i in range(0, len(rows), self.MAX_LINES)]

    # ── Input ────────────────────────────────────────────────────────────────

    @property
    def _done(self) -> bool:
        return self._index >= len(self._pages)

    @property
    def _page(self) -> _Page:
        return self._pages[self._index]

    @property
    def _typing(self) -> bool:
        return self._shown < self._page.length

    @property
    def _choosing(self) -> bool:
        """Whether the last line is out and the answers are on the screen."""
        return bool(self._options.options) and not self._typing and \
            self._index == len(self._pages) - 1

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        if self._done:
            self._finish()   # nothing to show
            return
        for key in controls.pressed_keys(events):
            if self._choosing:
                if self._options.handle_key(key):
                    self.game.audio.play("menu_select")
                    self._finish()
                    return
                continue
            if key not in controls.CONFIRM:
                continue
            if self._typing:
                self._shown = self._page.length
                continue
            self.game.audio.play("menu_move", self.ADVANCE_VOLUME)
            self._index += 1
            self._shown = 0.0
            if self._done:
                self._finish()
                return

    def _voice(self) -> str:
        speaker = self._page.speaker
        if not speaker:
            return self.NARRATION_VOICE
        return self.VOICES[sum(map(ord, speaker)) % len(self.VOICES)]

    def _finish(self) -> None:
        """Close the box, then tell whoever opened it."""
        on_complete, on_choice = self._on_complete, self._on_choice
        self.game.state_machine.pop()
        if on_choice:
            on_choice(self._options.selected)
        if on_complete:
            on_complete()

    def update(self, dt: float) -> None:
        self._timer += dt
        if not self._done and self._typing:
            before = int(self._shown)
            typed = dt * self.game.preferences.text_cps / 1000
            self._shown = min(self._page.length, self._shown + typed)
            after = int(self._shown)
            # A blip every few letters, pitched per speaker
            if after // self.BLIP_EVERY > before // self.BLIP_EVERY and \
                    self._page.text[after - 1:after].isalnum():
                self.game.audio.play(self._voice())

    # ── Rendering ────────────────────────────────────────────────────────────

    def render(self, surface: pygame.Surface) -> None:
        # Don't clear — draw on top of the state below
        if self._done:
            return
        speaker = self._page.speaker
        box = self._box
        draw_panel(surface, box, ornate=True)

        text_x = self._text_x(speaker)
        look = self._looks.get(speaker)
        if look is not None:
            self._draw_portrait(surface, box, look)
        if speaker:
            self._draw_name_tab(surface, speaker, (text_x - 10, box.y))

        text_font = font(self.TEXT_SIZE)
        color = s.COLOR_TEXT_LIGHT if speaker else self.NARRATION_COLOR
        remaining = int(self._shown)
        y = box.y + self.TEXT_TOP
        for row in self._page.rows:
            visible = row[:max(0, remaining)]
            remaining -= len(row) + 1   # +1 for the space the wrap swallowed
            if visible:
                draw_shadowed_text(surface, visible, text_font, (text_x, y), color)
            y += text_font.get_linesize()

        if self._choosing:
            self._draw_options(surface, box)
        elif not self._typing:
            arrow = continue_arrow()
            bob = round(math.sin(self._timer / self.ARROW_BOB_MS)) * s.SCALE
            surface.blit(arrow, arrow.get_rect(bottomright=(box.right - 18,
                                                            box.bottom - 12 + bob)))

    def _draw_options(self, surface: pygame.Surface, box: pygame.Rect) -> None:
        """The answers, in a panel over the right end of the text box."""
        text_font = font(self.TEXT_SIZE)
        pad_x, pad_y = self.OPTIONS_PADDING
        options = self._options.options
        panel = pygame.Rect(0, 0,
                            max(text_font.size(option)[0] for option in options)
                            + self.CURSOR_WIDTH + pad_x * 2,
                            len(options) * self.OPTION_HEIGHT + pad_y * 2)
        panel.bottomright = (box.right, box.top - self.OPTIONS_GAP)
        draw_panel(surface, panel, ornate=True)
        cursor = laurel(flip=True)
        for i, option in enumerate(options):
            selected = i == self._options.selected
            row = pygame.Rect(panel.x + pad_x, panel.y + pad_y + i * self.OPTION_HEIGHT,
                              panel.w - pad_x * 2, self.OPTION_HEIGHT)
            draw_shadowed_text(surface, option, text_font, (row.x + self.CURSOR_WIDTH, row.centery),
                               s.COLOR_TITLE_GOLD if selected else s.COLOR_SAND, anchor="midleft")
            if selected:
                sway = round(math.sin(self._timer / self.CURSOR_SWAY_MS) * 2)
                surface.blit(cursor, cursor.get_rect(
                    midright=(row.x + self.CURSOR_WIDTH - 8 + sway, row.centery)))

    def _draw_portrait(self, surface: pygame.Surface, box: pygame.Rect, look: Look) -> None:
        """Framed bust at the left of the box."""
        frame = pygame.Rect(0, 0, self.PORTRAIT_FRAME, self.PORTRAIT_FRAME)
        frame.midleft = (box.x + self.PORTRAIT_X, box.centery)
        pygame.draw.rect(surface, s.COLOR_PORTRAIT_BG, frame)
        mouth = lids = 0
        if self._typing:
            mouth = self.TALKING[int(self._timer // self.MOUTH_MS) % len(self.TALKING)]
        blink_step = int((self._timer + self.BLINK_EVERY_MS / 2) % self.BLINK_EVERY_MS
                         // self.BLINK_MS)
        if blink_step < len(self.BLINK):
            lids = self.BLINK[blink_step]
        bust = portrait(look, mouth, lids)
        surface.blit(bust, bust.get_rect(midbottom=frame.midbottom))
        pygame.draw.rect(surface, s.COLOR_ACCENT_GOLD, frame, 2)

    def _draw_name_tab(self, surface: pygame.Surface, name: str,
                       midleft: tuple[int, int]) -> None:
        name_surf = font(self.TEXT_SIZE).render(name, True, s.COLOR_TITLE_GOLD)
        tab = name_surf.get_rect().inflate(24, 10)
        tab.midleft = midleft
        draw_panel(surface, tab, fill=self.NAME_TAB_FILL)
        below = font(self.TEXT_SIZE).scale + 1          # room for descenders that most names lack
        surface.blit(name_surf, name_surf.get_rect(center=(tab.centerx, tab.centery + below)))
