"""Menu — the cursor logic every list of options shares."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import pygame

from systems import controls

if TYPE_CHECKING:
    from systems.audio import Audio


class Menu:
    """A list with one selected option: keys, mouse, wrap-around, move sound.

    Vertical by default; ``horizontal`` lists (tabs, sliders of choices)
    answer to left/right instead of up/down.

    Only the logic lives here. Drawing stays with the owner, because the
    title, combat and game-over menus each look different; ``window`` helps
    with lists longer than the space they have. Whoever draws an option also
    notes in ``rects`` where it is: that is what the mouse can point at.
    """

    def __init__(self, audio: Audio, options: Sequence[str] = (),
                 horizontal: bool = False) -> None:
        self._audio = audio
        self._previous = controls.LEFT if horizontal else controls.UP
        self._next = controls.RIGHT if horizontal else controls.DOWN
        self.options = list(options)
        self.selected = 0
        self.rects: dict[int, pygame.Rect] = {}     # where the options were drawn, by index
        self._first = 0             # the first row in view...
        self._last_first = 0        # ...and how far down it can go

    def reset(self, options: Sequence[str] | None = None) -> None:
        """Back to the first row, optionally with a new list of options."""
        self.selected = 0
        self._first = 0
        self.refresh(self.options if options is None else options)

    def refresh(self, options: Sequence[str]) -> None:
        """New options (an item was used up), keeping the cursor where it was if possible."""
        self.options = list(options)
        self.selected = max(0, min(self.selected, len(self.options) - 1))
        self.rects.clear()          # nothing to point at until they are drawn

    @property
    def choice(self) -> str:
        """The selected option's text."""
        return self.options[self.selected]

    def handle(self, event: pygame.event.Event) -> bool:
        """Follow the keys and the mouse; True when the selection was confirmed.

        The option under the mouse is selected when the mouse moves and confirmed by a
        click. A click beside the options does nothing.
        """
        if event.type == pygame.KEYDOWN:
            return self.handle_key(event.key)
        if event.type == pygame.MOUSEWHEEL:
            self._scroll(-event.y)
        elif controls.pointed(event) or controls.clicked(event):
            index = self._at(event.pos)
            if index is not None:
                self._select(index)
                return controls.clicked(event)
        return False

    def clicked(self, event: pygame.event.Event) -> bool:
        """Whether the event is a click on one of the options."""
        return controls.clicked(event) and self._at(event.pos) is not None

    def handle_key(self, key: int) -> bool:
        """Move the cursor on its two keys; True when the selection was confirmed."""
        if key in self._previous:
            self._move(-1)
        elif key in self._next:
            self._move(1)
        else:
            return key in controls.CONFIRM
        return False

    def _at(self, pos: tuple[int, int]) -> int | None:
        return next((index for index, rect in self.rects.items() if rect.collidepoint(pos)), None)

    def _select(self, index: int) -> None:
        if index != self.selected:
            self.selected = index
            self._audio.play("menu_move")

    def _scroll(self, rows: int) -> None:
        """Move the rows in view; the selection stays where it is on the screen."""
        first = max(0, min(self._first + rows, self._last_first))
        self._select(max(0, min(self.selected + first - self._first, len(self.options) - 1)))
        self._first = first

    def _move(self, step: int) -> None:
        if not self.options:
            return
        self.selected = (self.selected + step) % len(self.options)
        self._audio.play("menu_move")

    def window(self, rows: int) -> list[tuple[int, str]]:
        """Up to ``rows`` (index, option) pairs, scrolled just enough to show the selection.

        Call it once per drawing: it forgets where the rows were before.
        """
        self.rects.clear()
        self._last_first = max(0, len(self.options) - rows)
        self._first = max(self.selected - rows + 1,
                          min(self._first, self.selected, self._last_first))
        return list(enumerate(self.options))[self._first:self._first + rows]
