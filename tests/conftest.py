"""Shared fixtures: a headless game and a driver that plays it frame by frame."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import replace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")   # before pygame is imported
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # its many threads only wait for each other

import pygame
import pytest

import settings as s
from game.display import open_window
from game.game import Game
from systems import content, map_system
from systems.map_system import Picture, TileMap

FRAME_MS = 16
DRAW_EVERY = 4          # of the frames a test only lets pass, one in four is drawn


class FakeAudio:
    """Records the effects a test triggers instead of playing them."""

    def __init__(self) -> None:
        self.played: list[str] = []

    def play(self, name: str, volume: float = 1.0) -> None:
        self.played.append(name)


class _HeldKeys:
    """Stands in for ``pygame.key.get_pressed()``."""

    def __init__(self, held: set[int]) -> None:
        self._held = held

    def __getitem__(self, key: int) -> bool:
        return key in self._held


class Driver:
    """Plays the game without a window: steps frames, presses and holds keys.

    Time is simulated (``FRAME_MS`` per frame), so tests run as fast as the
    machine allows and always behave the same. Drawing takes much longer than everything
    else, so most of the frames that just pass are not drawn (see ``_frame``).
    """

    def __init__(self, game: Game, monkeypatch: pytest.MonkeyPatch) -> None:
        self.game = game
        self.held: set[int] = set()
        self.mouse = (0, 0)
        self.ticks = 0
        self._drawn = True                      # whether this frame is to be drawn...
        self._before = None                     # ...and the state it began in
        for state in game.state_machine._states.values():
            self._skip_drawing(state)
        monkeypatch.setattr(pygame.time, "get_ticks", lambda: self.ticks)
        monkeypatch.setattr(pygame.key, "get_pressed", lambda: _HeldKeys(self.held))

    @property
    def state(self) -> str:
        """Class name of the top state, e.g. ``"Exploration"``."""
        return type(self.game.state_machine.current).__name__

    @property
    def scene(self):
        """The exploration state, wherever it is in the stack."""
        return next(state for state in self.game.state_machine.stack
                    if type(state).__name__ == "Exploration")

    @property
    def player(self):
        return self.game.session.player

    def _skip_drawing(self, state) -> None:
        """Let a state draw itself only in the frames that are to be drawn."""
        draw = state.render

        def render(surface: pygame.Surface) -> None:
            if self._drawn or self.game.state_machine.current is not self._before:
                draw(surface)

        state.render = render

    def _frame(self, *events: pygame.event.Event, drawn: bool = True) -> None:
        """One frame. If nobody needs it ``drawn``, it still is when another state has just
        come up, and every now and then."""
        self._drawn = drawn or self.ticks // FRAME_MS % DRAW_EVERY == 0
        self._before = self.game.state_machine.current
        self.game.step(list(events), FRAME_MS)
        self.ticks += FRAME_MS

    def step(self, frames: int = 1) -> None:
        """Let some frames pass; the last one is on the screen then."""
        for left in reversed(range(frames)):
            self._frame(drawn=left == 0)

    def send(self, kind: int, **values) -> None:
        """One frame with one event."""
        self._frame(pygame.event.Event(kind, **values))

    def press(self, key: int, settle: int = 1) -> None:
        """One key press, then ``settle`` quiet frames."""
        self.send(pygame.KEYDOWN, key=key)
        self.step(settle)

    def move_mouse(self, pos: tuple[int, int], held: bool = False) -> None:
        """Move the mouse to a spot of the canvas, with the left button ``held`` or not."""
        rel = (pos[0] - self.mouse[0], pos[1] - self.mouse[1])
        self.mouse = pos
        self.send(pygame.MOUSEMOTION, pos=pos, rel=rel, buttons=(int(held), 0, 0))

    def click(self, pos: tuple[int, int], button: int = pygame.BUTTON_LEFT) -> None:
        self.move_mouse(pos)
        self.send(pygame.MOUSEBUTTONDOWN, pos=pos, button=button)
        self.send(pygame.MOUSEBUTTONUP, pos=pos, button=button)

    def drag(self, start: tuple[int, int], end: tuple[int, int], steps: int = 10) -> None:
        """Press the button at ``start``, pull to ``end`` and let go there."""
        self.move_mouse(start)
        self.send(pygame.MOUSEBUTTONDOWN, pos=start, button=pygame.BUTTON_LEFT)
        for i in range(1, steps + 1):
            self.move_mouse((start[0] + (end[0] - start[0]) * i // steps,
                             start[1] + (end[1] - start[1]) * i // steps), held=True)
        self.send(pygame.MOUSEBUTTONUP, pos=end, button=pygame.BUTTON_LEFT)

    def scroll(self, down: int) -> None:
        """Turn the mouse wheel by some notches; negative is up."""
        self.send(pygame.MOUSEWHEEL, x=0, y=-down)

    def hold(self, keys: tuple[int, ...], frames: int) -> None:
        self.held.update(keys)
        self.step(frames)
        self.held.clear()

    def wait_until(self, happened: Callable[[], object], what: str, limit: int = 1500) -> None:
        """Let frames pass until something has happened."""
        for _ in range(limit):
            if happened():
                return
            self._frame(drawn=False)
        raise AssertionError(f"waited for {what} in vain; stuck in {self.state}")

    def wait_for(self, state: str, limit: int = 1500) -> None:
        """Let frames pass until the top state is ``state``."""
        self.wait_until(lambda: self.state == state, state, limit)

    def wait_for_script(self, limit: int = 1500) -> None:
        """Let frames pass until the running script is over, or waits for a key."""
        self.wait_until(lambda: self.state != "Exploration" or not self.scene.script_running,
                        "the end of the script", limit)

    def advance_dialogue(self, limit: int = 60) -> None:
        """Press through the open dialogue until it closes."""
        for _ in range(limit):
            if self.state != "Dialogue":
                return
            self.press(pygame.K_e, settle=2)
        raise AssertionError("dialogue never ended")

    def start_new_game(self) -> None:
        """Title screen → New Game → prologue (skipped) → the first map."""
        self.press(pygame.K_SPACE)       # skip the title intro
        self.press(pygame.K_RETURN)      # New Game
        self.wait_for("Prologue")
        self.press(pygame.K_ESCAPE)      # skip the prologue
        self.wait_for("Exploration")


@pytest.fixture(scope="session", autouse=True)
def _window():
    """One window for the whole run: every new one takes longer than most tests."""
    pygame.init()
    canvas = open_window()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("game.game.open_window", lambda: canvas)
        yield
    pygame.quit()


@pytest.fixture(autouse=True)
def save_dir(tmp_path, monkeypatch: pytest.MonkeyPatch) -> str:
    """Saves and preferences go to a throwaway folder, never the real one."""
    folder = str(tmp_path / "saves")
    monkeypatch.setattr(s, "SAVE_DIR", folder)
    return folder


@pytest.fixture
def game() -> Game:
    return Game(audio=False)


@pytest.fixture
def play(game: Game, monkeypatch: pytest.MonkeyPatch) -> Driver:
    return Driver(game, monkeypatch)


@pytest.fixture
def audio() -> FakeAudio:
    return FakeAudio()


def _stop_painting(patch: pytest.MonkeyPatch) -> None:
    """From now on maps are put together as always, but nothing of them is painted."""
    blank = pygame.Surface((1, 1), pygame.SRCALPHA)
    kinds = {name: replace(kind, draw=lambda *size, **options: blank)
             for name, kind in map_system.OBJECT_TYPES.items()}
    patch.setattr(map_system, "OBJECT_TYPES", kinds)
    patch.setattr(map_system, "_picture", lambda key, paint: Picture(blank, None, [], []))


@pytest.fixture
def unpainted(monkeypatch: pytest.MonkeyPatch) -> None:
    """For tests that go to a real map but don't look at it: painting takes seconds."""
    _stop_painting(monkeypatch)


@pytest.fixture(scope="session")
def maps() -> dict[str, TileMap]:
    """Every map of the game, unpainted: to see where things stand."""
    with pytest.MonkeyPatch.context() as patch:
        _stop_painting(patch)
        return {name: TileMap.load(name) for name in content.map_names()}
