"""Menu — the cursor logic every list of options shares."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from systems import controls

if TYPE_CHECKING:
    from systems.audio import Audio


class Menu:
    """A list with one selected option: keys, wrap-around, move sound.

    Vertical by default; ``horizontal`` lists (tabs, sliders of choices)
    answer to left/right instead of up/down.

    Only the logic lives here. Drawing stays with the owner, because the
    title, combat and game-over menus each look different; ``window`` helps
    with lists longer than the space they have.
    """

    def __init__(self, audio: Audio, options: Sequence[str] = (),
                 horizontal: bool = False) -> None:
        self._audio = audio
        self._previous = controls.LEFT if horizontal else controls.UP
        self._next = controls.RIGHT if horizontal else controls.DOWN
        self.options = list(options)
        self.selected = 0

    def reset(self, options: Sequence[str] | None = None) -> None:
        """Back to the first row, optionally with a new list of options."""
        if options is not None:
            self.options = list(options)
        self.selected = 0

    @property
    def choice(self) -> str:
        """The selected option's text."""
        return self.options[self.selected]

    def handle_key(self, key: int) -> bool:
        """Move the cursor on its two keys; True when the selection was confirmed."""
        if key in self._previous:
            self._move(-1)
        elif key in self._next:
            self._move(1)
        else:
            return key in controls.CONFIRM
        return False

    def refresh(self, options: Sequence[str]) -> None:
        """New options (an item was used up), keeping the cursor where it was if possible."""
        self.options = list(options)
        self.selected = max(0, min(self.selected, len(self.options) - 1))

    def _move(self, step: int) -> None:
        if not self.options:
            return
        self.selected = (self.selected + step) % len(self.options)
        self._audio.play("menu_move")

    def window(self, rows: int) -> list[tuple[int, str]]:
        """Up to ``rows`` (index, option) pairs, scrolled to keep the selection in view."""
        first = max(0, self.selected - rows + 1)
        return list(enumerate(self.options))[first:first + rows]
