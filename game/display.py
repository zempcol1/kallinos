"""The window: shows the game's canvas enlarged by a whole number, so pixels stay square."""

from __future__ import annotations

import pygame

import settings as s

# Room a window needs besides the picture: title bar and task bar
WINDOW_CHROME = 90
MIN_WINDOW_SCALE = 2


def open_window() -> pygame.Surface:
    """Open the window and return the canvas to draw on (always ``SCREEN_WIDTH`` wide).

    Full screen on displays where an enlarged window doesn't fit, e.g. full HD.
    """
    width, height = pygame.display.get_desktop_sizes()[0]
    fits = min(width // s.SCREEN_WIDTH, (height - WINDOW_CHROME) // s.SCREEN_HEIGHT)
    fullscreen = fits < MIN_WINDOW_SCALE <= width // s.SCREEN_WIDTH
    flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE)
    return pygame.display.set_mode((s.SCREEN_WIDTH, s.SCREEN_HEIGHT), flags)


def toggle_fullscreen() -> None:
    """Switch between the window and the full screen."""
    pygame.display.toggle_fullscreen()
