"""Framed portraits, in the style the player chose in the settings."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import pygame

import settings as s
from systems.preferences import PORTRAIT_STYLES
from systems.sprites import Look, portrait
from systems.sprites.vase_portraits import GROUND, vase_portrait

BORDER = 2


@dataclass(frozen=True)
class Style:
    """One way to draw faces.

    Attributes:
        draw: ``(look, mouth, lids) -> bust``.
        ground: the color behind the bust.
        face: where the face starts in the bust, for frames too small for the shoulders.
    """

    draw: Callable[[Look, int, int], pygame.Surface]
    ground: tuple[int, int, int]
    face: tuple[int, int]


STYLES = {          # by the names in PORTRAIT_STYLES
    "Greek vase": Style(vase_portrait, GROUND, (6, 6)),
    "Picture book": Style(portrait, s.COLOR_PORTRAIT_BG, (4, 5)),
}

_style = STYLES[PORTRAIT_STYLES[0]]


def use_style(name: str) -> None:
    """Draw every portrait in this style from now on."""
    global _style
    _style = STYLES[name]


def draw_portrait(surface: pygame.Surface, frame: pygame.Rect, look: Look, mouth: int = 0,
                  lids: int = 0) -> None:
    """A bust standing in ``frame``, or only its face if the frame is smaller."""
    bust = _style.draw(look, mouth, lids)
    pygame.draw.rect(surface, _style.ground, frame)
    if frame.w < bust.get_width():
        surface.blit(bust, frame, pygame.Rect(_style.face, frame.size))
    else:
        surface.blit(bust, bust.get_rect(midbottom=frame.midbottom))
    pygame.draw.rect(surface, s.COLOR_ACCENT_GOLD, frame.inflate(2 * BORDER, 2 * BORDER), BORDER)
