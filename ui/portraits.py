"""Framed portraits, as pictures on a black-glazed vase."""

from __future__ import annotations

import pygame

import settings as s
from systems.sprites import Look, portrait

BORDER = 2
_FACE = (6, 6)          # where the face starts in the bust, for frames too small for the shoulders


def draw_portrait(surface: pygame.Surface, frame: pygame.Rect, look: Look, mouth: int = 0,
                  lids: int = 0, mood: str | None = None) -> None:
    """A bust filling ``frame``, or only its face if the frame is smaller."""
    bust = portrait(look, mouth, lids, mood)
    corner = _FACE if frame.w < bust.get_width() else (0, 0)
    surface.blit(bust, frame, pygame.Rect(corner, frame.size))
    pygame.draw.rect(surface, s.COLOR_ACCENT_GOLD, frame.inflate(2 * BORDER, 2 * BORDER), BORDER)
