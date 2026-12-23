"""The mouse pointer, painted on the canvas so its pixels are as large as all others."""

from __future__ import annotations

from collections.abc import Iterable

import pygame

from systems.sprites import arrowhead


class Pointer:
    """Shows while the mouse is used; rests out of sight otherwise.

    The system's own arrow is hidden as long as the mouse is over the picture.
    """

    REST_MS = 2000          # how long it stays after the mouse was last used
    USES = (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN)

    def __init__(self) -> None:
        self._pos = (0, 0)
        self._left = 0.0            # ms until it hides
        pygame.mouse.set_visible(False)

    def update(self, events: Iterable[pygame.event.Event], dt: float,
               picture: pygame.Rect) -> None:
        """Follow the mouse; a key press or leaving the ``picture`` hides the pointer."""
        self._left -= dt
        for event in events:
            if event.type in self.USES:
                self._pos = event.pos
                over = picture.collidepoint(event.pos)
                pygame.mouse.set_visible(not over)
                self._left = self.REST_MS if over else 0
            elif event.type in (pygame.KEYDOWN, pygame.WINDOWLEAVE):
                self._left = 0

    def render(self, surface: pygame.Surface) -> None:
        if self._left > 0:
            surface.blit(arrowhead(), self._pos)
