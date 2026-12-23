"""Small UI sprites drawn on the same pixel grid as the world."""

from __future__ import annotations

import math

import numpy as np
import pygame

from systems.sprites.joinery import REED
from systems.sprites.looks import PLAYER_LOOK
from systems.sprites.ornaments import GLAZE, GOLD_EDGE, GOLD_LEAF
from systems.sprites.paint import Picture, grid, grow, speckle, tones
from systems.sprites.palette import LINEN
from systems.sprites.pixel_art import cached
from systems.sprites.portraits import PORTRAIT_SIZE, portrait
from ui.pixel_font import CAPS, PixelFont

BUBBLE = (27, 33)             # px, with its tail
TAIL = 7


@cached
def interact_bubble(key: str = "E") -> pygame.Surface:
    """A little scroll of papyrus with the interact key, shown over whatever is in reach."""
    pic = Picture(*BUBBLE)
    w, h = BUBBLE[0], BUBBLE[1] - TAIL
    y, x = grid(pic.shape)
    round_corner = np.hypot(np.maximum(np.abs(x - w / 2) - w / 2 + 5, 0),
                            np.maximum(np.abs(y - h / 2) - h / 2 + 5, 0)) < 5
    tail = (y >= h - 1) & (np.abs(x - w / 2) < (pic.shape[0] - y) * 0.9)
    grain = speckle(pic.shape, "papyrus", stretch=(1, 4))
    pic.paint(round_corner | tail, tones(0.84 - 0.008 * y, LINEN, grain, 0.05))
    pic.outline(0.72, 0.5)
    surf = pic.surface()
    letter = PixelFont(CAPS).render(key, color=GLAZE.light)
    ink = letter.get_bounding_rect()
    surf.blit(letter, ((w - ink.w) // 2 - ink.x, (h - ink.h) // 2 - ink.y), None)
    return surf


@cached
def continue_arrow() -> pygame.Surface:
    """Gold down-arrow: the dialogue line is complete, press to continue."""
    pic = Picture(17, 12)
    y, x = grid(pic.shape)
    pic.paint(np.abs(x - 8.5) < 8 - 0.78 * y + 1.6 * np.cos((x - 8.5) / 3) * (y < 2),
              tones(0.78 - 0.045 * (x - 8.5) - 0.03 * y, GOLD_LEAF))
    pic.outline(0.8, 0.45)
    return pic.surface()


@cached
def arrowhead() -> pygame.Surface:
    """The mouse pointer: a barbed arrowhead on a piece of its reed shaft, its tip at (0, 0)."""
    pic = Picture(19, 26)
    y, x = grid(pic.shape)
    x, y = x - 0.8, y - 0.8                         # room for the dark edge around it
    lean, spread = math.radians(66), math.tan(math.radians(24))     # its left side is upright
    along = x * math.cos(lean) + y * math.sin(lean)                 # from the tip down the shaft
    aside = x * math.sin(lean) - y * math.cos(lean)                 # to the right of the middle
    blade = (np.abs(aside) < spread * along) & (along < 13 + 0.8 * np.abs(aside))
    shaft = (np.abs(aside) < 1.5) & (along >= 12) & (along < 25)
    pic.paint(grow(blade | shaft), GOLD_EDGE)
    pic.paint(shaft, tones(0.62 + 0.16 * aside, REED))
    pic.paint(shaft & (along < 18.5), tones(0.6 + 0.2 * aside, GOLD_LEAF))      # the socket
    pic.paint(blade, tones(np.where(aside > 0, 0.86, 0.42) - 0.01 * along, GOLD_LEAF))
    pic.paint(blade & (np.abs(aside) < 0.55) & (along > 3), GOLD_LEAF.glow)     # the ridge
    return pic.surface()


_ICON_FRAME = GOLD_LEAF.mid


@cached
def app_icon(size: int) -> pygame.Surface:
    """Kallinos as a vase painting in a gold frame: the window and .exe icon."""
    n = PORTRAIT_SIZE
    surf = pygame.Surface((n, n), pygame.SRCALPHA)
    surf.blit(portrait(PLAYER_LOOK), (0, 0))
    # Round the corners, then frame in gold
    shape = pygame.Surface((n, n), pygame.SRCALPHA)
    pygame.draw.rect(shape, (255, 255, 255, 255), shape.get_rect(), border_radius=9)
    surf.blit(shape, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pygame.draw.rect(surf, _ICON_FRAME, surf.get_rect(), 2, border_radius=9)
    if size % n == 0:
        return pygame.transform.scale(surf, (size, size))   # crisp pixels
    return pygame.transform.smoothscale(surf, (size, size))
