"""Keys and mouse buttons in one place, so every screen answers to the same ones.

States ask the functions below what an event means, or compare ``event.key`` against
these groups, instead of naming pygame keys themselves; key rebinding (settings menu)
only has to change this module.
"""

from __future__ import annotations

from collections.abc import Iterable

import pygame

UP = (pygame.K_UP, pygame.K_w)
DOWN = (pygame.K_DOWN, pygame.K_s)
LEFT = (pygame.K_LEFT, pygame.K_a)
RIGHT = (pygame.K_RIGHT, pygame.K_d)
CONFIRM = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e)   # menus, dialogue, cards
INTERACT = (pygame.K_e, pygame.K_RETURN)                  # on the map (Space stays free)
CANCEL = (pygame.K_ESCAPE,)
BACK = (*CANCEL, pygame.K_BACKSPACE)                      # one step back inside menus
MUTE = (pygame.K_m,)
FULLSCREEN = (pygame.K_F11,)
DEBUG = (pygame.K_F1,)                                    # start anywhere (settings.DEBUG)

CLICK = pygame.BUTTON_LEFT              # choose what is under the pointer, or go on
CLICK_BACK = pygame.BUTTON_RIGHT        # what BACK does inside menus


def pressed_keys(events: Iterable[pygame.event.Event]) -> list[int]:
    """The keys that went down in this frame's events, in order."""
    return [event.key for event in events if event.type == pygame.KEYDOWN]


def pressed(event: pygame.event.Event, keys: tuple[int, ...]) -> bool:
    """Whether one of these keys went down."""
    return event.type == pygame.KEYDOWN and event.key in keys


def clicked(event: pygame.event.Event) -> bool:
    """Whether the mouse was clicked, at ``event.pos``."""
    return event.type == pygame.MOUSEBUTTONDOWN and event.button == CLICK


def confirms(event: pygame.event.Event) -> bool:
    """Enter, or a click anywhere: for screens that only wait to go on."""
    return pressed(event, CONFIRM) or clicked(event)


def goes_back(event: pygame.event.Event) -> bool:
    """One step back inside menus."""
    return pressed(event, BACK) or (event.type == pygame.MOUSEBUTTONDOWN
                                    and event.button == CLICK_BACK)


def pointed(event: pygame.event.Event) -> bool:
    """Whether the mouse really moved: the system also reports one that lies still."""
    return event.type == pygame.MOUSEMOTION and any(event.rel)


def dragged(event: pygame.event.Event) -> bool:
    """Whether the mouse moved with its button held down."""
    return event.type == pygame.MOUSEMOTION and bool(event.buttons[CLICK - 1])


def released(event: pygame.event.Event) -> bool:
    """Whether the mouse button is up (again); it may have been let go outside the window."""
    return (event.type == pygame.MOUSEBUTTONUP and event.button == CLICK
            or event.type == pygame.MOUSEMOTION and not dragged(event))


def movement(keys: pygame.key.ScancodeWrapper) -> tuple[int, int]:
    """Held direction as (dx, dy), each -1, 0 or 1; opposite keys cancel out."""
    def held(group: tuple[int, ...]) -> bool:
        return any(keys[key] for key in group)

    return held(RIGHT) - held(LEFT), held(DOWN) - held(UP)
