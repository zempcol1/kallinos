"""Paints maps, fights and people in the background, so that nothing makes the player wait.

Whoever knows what may come next says so with ``want``: the title screen (the newest save,
the first map) and each map (where its doors and scripts lead, whom they let you fight, who
is there). A map that is entered while it is still being painted is waited for, never painted
twice; see ``map_system``, which keeps the pictures.
"""

from __future__ import annotations

import functools
import threading
from collections.abc import Callable, Iterable

from systems.map_system import PICTURES_KEPT, TileMap
from systems.sprites import DIRECTIONS, WALK_FRAMES, Look, character, portrait

Check = Callable[[dict | None], bool]
Destination = tuple[str, Check]         # map name, and the conditions its things depend on


def paint_walk(look: Look, stature: float) -> None:
    """A person standing and walking, to all sides: each picture takes as long as a frame."""
    for direction in DIRECTIONS:
        for frame in range(WALK_FRAMES + 1):
            character(look, direction, frame, stature)


def paint_face(look: Look) -> None:
    """A person's portrait while they talk and blink (moods are rare: they are painted late)."""
    for mouth in range(3):
        for lids in range(3):
            portrait(look, mouth, lids, None)


class Preloader:
    """One quiet worker thread. Until ``start`` it only takes notes (tests, screenshots)."""

    def __init__(self) -> None:
        self._errands: list[Callable[[], object]] = []
        self._wanted: list[Destination] = []
        self._change = threading.Condition()

    def start(self) -> None:
        threading.Thread(target=self._work, daemon=True).start()

    def want(self, maps: Iterable[Destination], errands: Iterable[Callable[[], object]] = ()
             ) -> None:
        """Paint these maps next, the likeliest first; replaces what was wanted before.

        ``errands`` come before the maps: anything else that is worth painting early and
        remembers its result, like the sprites of a fight or :func:`paint_walk`.
        """
        with self._change:
            self._errands = list(errands)
            self._wanted = list(maps)[:PICTURES_KEPT - 1]
            self._change.notify()

    def _work(self) -> None:
        while True:
            with self._change:
                while not (self._errands or self._wanted):
                    self._change.wait()
                if self._errands:
                    work = self._errands.pop(0)
                else:
                    work = functools.partial(TileMap.load, *self._wanted.pop(0))
            work()
