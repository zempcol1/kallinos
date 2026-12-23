"""Shared UI logic: menus, key groups, fades, the state stack."""

from __future__ import annotations

import pygame

from game.state_machine import State, StateMachine
from systems import controls
from ui.effects import ScreenFade, ease_out
from ui.menu import Menu
from ui.pointer import Pointer


def test_menu_moves_wraps_and_confirms(audio):
    menu = Menu(audio, ["Attack", "Defend", "Item"])

    assert not menu.handle_key(pygame.K_DOWN)
    assert not menu.handle_key(pygame.K_s)
    assert menu.choice == "Item"
    assert not menu.handle_key(pygame.K_DOWN)       # wraps to the top
    assert menu.selected == 0
    assert not menu.handle_key(pygame.K_w)          # and back to the bottom
    assert menu.choice == "Item"
    assert audio.played == ["menu_move"] * 4

    for key in controls.CONFIRM:
        assert menu.handle_key(key)
    assert not menu.handle_key(pygame.K_x)
    assert menu.choice == "Item"                    # confirming doesn't move


def test_menu_reset_and_scrolling_window(audio):
    menu = Menu(audio, ["old"])
    menu.reset([f"Item {i}" for i in range(6)])
    assert menu.window(4) == [(0, "Item 0"), (1, "Item 1"), (2, "Item 2"), (3, "Item 3")]

    for _ in range(5):
        menu.handle_key(pygame.K_DOWN)
    assert [index for index, _ in menu.window(4)] == [2, 3, 4, 5]
    assert menu.window(10)[-1] == (5, "Item 5")

    menu.reset()
    assert menu.selected == 0 and len(menu.options) == 6


def moved(pos, rel=(1, 0), held=0) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=rel, buttons=(held, 0, 0))


def clicked(pos, button=controls.CLICK) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button)


def wheel(down: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-down)


def draw(menu: Menu, rows: int) -> list[int]:
    """Stands in for drawing: rows 10 px tall, from the top; returns the options in view."""
    for row, (index, _) in enumerate(menu.window(rows)):
        menu.rects[index] = pygame.Rect(0, row * 10, 100, 10)
    return list(menu.rects)


def test_menu_follows_the_mouse(audio):
    menu = Menu(audio, ["Attack", "Defend", "Item"])
    assert not menu.handle(clicked((5, 5)))         # not drawn yet: nothing is there
    draw(menu, 3)
    assert not menu.handle(moved((5, 25)))
    assert not menu.handle(moved((9, 26)))          # still the same option
    assert menu.choice == "Item" and audio.played == ["menu_move"]

    assert not menu.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP))
    assert not menu.handle(moved((9, 26), rel=(0, 0)))      # a mouse at rest
    assert menu.choice == "Defend"

    assert menu.handle(clicked((5, 5))) and menu.choice == "Attack"
    assert not menu.handle(clicked((5, 15), controls.CLICK_BACK))
    assert not menu.handle(moved((5, 300))) and not menu.handle(clicked((200, 15)))
    assert menu.choice == "Attack"


def test_mouse_hits_what_a_scrolled_list_shows(audio):
    menu = Menu(audio, [f"Item {i}" for i in range(8)])
    menu.handle_key(pygame.K_UP)                    # wraps to the last one
    assert draw(menu, 3) == [5, 6, 7]
    menu.handle(moved((5, 5)))
    assert menu.choice == "Item 5"
    assert draw(menu, 3) == [5, 6, 7]               # nothing jumps away under the mouse
    assert menu.handle(clicked((5, 15))) and menu.choice == "Item 6"

    menu.handle(wheel(-2))                          # the same spot, two rows further up
    assert menu.choice == "Item 4" and draw(menu, 3) == [3, 4, 5]
    menu.handle(wheel(-20))
    assert menu.choice == "Item 1" and draw(menu, 3) == [0, 1, 2]
    played = len(audio.played)
    menu.handle(wheel(-1))                          # already at the top
    assert menu.choice == "Item 1" and len(audio.played) == played
    menu.handle(wheel(20))
    assert draw(menu, 3) == [5, 6, 7]

    menu.refresh(["the last one"])
    assert not menu.handle(clicked((5, 25)))        # its rows are gone
    draw(menu, 3)
    menu.handle(wheel(1))                           # short lists don't scroll
    assert menu.choice == "the last one"


def test_pointer_hides_at_rest_and_from_the_keys():
    pointer, picture = Pointer(), pygame.Rect(0, 0, 200, 100)

    def shows() -> bool:
        surface = pygame.Surface(picture.size)
        pointer.render(surface)
        return surface.get_at((52, 34)) != (0, 0, 0)

    def frame(*events, dt=16) -> bool:
        pointer.update(events, dt, picture)
        return shows()

    assert not frame()
    assert frame(moved((50, 30)))
    assert frame(dt=Pointer.REST_MS - 100) and not frame(dt=200)
    assert frame(clicked((50, 30)))
    assert not frame(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP))
    assert frame(moved((50, 30))) and not pygame.mouse.get_visible()
    assert not frame(moved((50, 130))) and pygame.mouse.get_visible()       # beside the picture


def test_movement_combines_keys_and_cancels_opposites():
    def keys(*held):
        return {key: key in held for group in (controls.UP, controls.DOWN, controls.LEFT,
                                               controls.RIGHT) for key in group}

    assert controls.movement(keys()) == (0, 0)
    assert controls.movement(keys(pygame.K_w, pygame.K_RIGHT)) == (1, -1)
    assert controls.movement(keys(pygame.K_a, pygame.K_d, pygame.K_DOWN)) == (0, 1)


def test_pressed_keys_ignores_other_events():
    events = [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e),
              pygame.event.Event(pygame.KEYUP, key=pygame.K_e),
              pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m)]
    assert controls.pressed_keys(events) == [pygame.K_e, pygame.K_m]


def test_screen_fade_runs_once_then_calls_back():
    fade = ScreenFade(speed=0.5)
    done = []
    assert not fade.active

    fade.fade_out(lambda: done.append("out"))
    frames = 0
    while fade.active:
        fade.update(16)
        frames += 1
    assert done == ["out"]
    assert 500 <= frames * 16 <= 540        # about half a second

    fade.update(16)                          # idle: nothing more happens
    assert done == ["out"]

    fade.fade_in(lambda: done.append("in"))
    while fade.active:
        fade.update(16)
    assert done == ["out", "in"]


def test_ease_out_is_clamped_and_front_loaded():
    assert ease_out(-1) == 0 and ease_out(0) == 0
    assert ease_out(1) == 1 and ease_out(5) == 1
    assert ease_out(0.5) > 0.5


class _Recorder(State):
    def __init__(self, name: str, log: list[str]) -> None:
        super().__init__(game=None)
        self.name, self.log = name, log

    def enter(self, params=None) -> None:
        self.log.append(f"{self.name} enter {params}")

    def exit(self) -> None:
        self.log.append(f"{self.name} exit")

    def resume(self) -> None:
        self.log.append(f"{self.name} resume")


def test_state_stack_push_pop_change():
    log: list[str] = []
    machine = StateMachine()
    for name in ("map", "talk", "menu"):
        machine.register(name, _Recorder(name, log))
    assert machine.current is None

    machine.push("map", {"map": "village"})
    machine.push("talk")
    assert [state.name for state in machine.stack] == ["map", "talk"]
    machine.pop()
    machine.change("menu")
    assert [state.name for state in machine.stack] == ["menu"]
    assert log == ["map enter {'map': 'village'}", "talk enter None", "talk exit",
                   "map resume", "map exit", "menu enter None"]
