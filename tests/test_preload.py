"""Maps painted ahead of time, and who asks for them."""

from __future__ import annotations

import threading

from states import exploration
from systems import preload
from systems.preload import Preloader


def wanted(play) -> list[str]:
    return [name for name, _ in play.game.preloader._wanted]


def test_the_title_and_every_map_say_where_it_may_go_next(play, unpainted):
    assert wanted(play) == ["tutorial"]
    play.game.state_machine.change("exploration", {"map": "temple"})
    assert wanted(play) == ["village"]


def test_a_fight_is_painted_before_it_starts(play, unpainted, monkeypatch):
    fights = []
    monkeypatch.setattr(exploration, "paint_ahead", lambda *fight: fights.append(fight))
    play.game.state_machine.change("exploration", {"map": "tutorial"})
    play.scene.give_item("olive_branch")                # from now on he fights with it
    for errand in play.game.preloader._errands:
        errand()
    assert [fight[1:3] for fight in fights] == [("olive_branch", "vatrachos")]


def test_the_worker_paints_what_is_wanted_most_first(monkeypatch):
    painted, done = [], threading.Event()

    def load(name, check):
        painted.append((name, check(None)))
        if name == "last":
            done.set()

    monkeypatch.setattr(preload.TileMap, "load", load)
    preloader = Preloader()
    preloader.want([("first", lambda condition: True), ("last", lambda condition: False)])
    preloader.start()
    assert done.wait(5)
    assert painted == [("first", True), ("last", False)]
