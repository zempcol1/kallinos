"""Paints maps in the background, so that walking into one doesn't make the player wait.

Whoever knows where the player may go next says so with ``want``: the title screen (the
newest save, the first map) and each map (where its doors and scripts lead). A map that is
entered while it is still being painted is waited for, never painted twice; see
``map_system``, which keeps the pictures.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable

from systems.map_system import PICTURES_KEPT, TileMap

Check = Callable[[dict | None], bool]
Destination = tuple[str, Check]         # map name, and the conditions its things depend on


class Preloader:
    """One quiet worker thread. Until ``start`` it only takes notes (tests, screenshots)."""

    def __init__(self) -> None:
        self._wanted: list[Destination] = []
        self._change = threading.Condition()

    def start(self) -> None:
        threading.Thread(target=self._work, daemon=True).start()

    def want(self, destinations: Iterable[Destination]) -> None:
        """Paint these maps next, the likeliest first; replaces what was wanted before."""
        with self._change:
            self._wanted = list(destinations)[:PICTURES_KEPT - 1]
            self._change.notify()

    def _work(self) -> None:
        while True:
            with self._change:
                while not self._wanted:
                    self._change.wait()
                name, check = self._wanted.pop(0)
            TileMap.load(name, check)
