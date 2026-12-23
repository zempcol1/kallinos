"""Maps painted ahead of time, and who asks for them."""

from __future__ import annotations

import threading

import pygame

from states import exploration
from systems import content, preload
from systems.preload import Preloader
from systems.sprites import character, portrait


def wanted(play) -> list[str]:
    return [name for name, _ in play.game.preloader._wanted]


def test_the_title_and_every_map_say_where_it_may_go_next(play, unpainted):
    assert wanted(play) == ["tutorial"]
    play.game.state_machine.change("exploration", {"map": "temple"})
    assert wanted(play) == ["village"]


def test_a_fight_is_painted_before_it_starts(play, unpainted, monkeypatch):
    fights = []
    monkeypatch.setattr(exploration, "paint_ahead", lambda *fight: fights.append(fight))
    monkeypatch.setitem(content.enemies()["vatrachos"], "phases",
                        [{"hp_below": 0.5, "sprite": "furious"}])
    play.game.session.set_flag("once:tutorial:intro")
    play.game.state_machine.change("exploration", {"map": "tutorial"})
    play.step(60)
    inventory = play.player.inventory
    inventory.collect("olive_branch")                   # from now on he fights with it...
    play.step()
    for errand in play.game.preloader._errands:
        errand()
    inventory.unequip("weapon")                         # ...or not, says the pause menu
    play.step()
    for errand in play.game.preloader._errands:
        errand()
    looks = ["vatrachos", "furious"]
    assert [fight[1:3] for fight in fights] == [("olive_branch", looks), (None, looks)]


def test_walking_and_talking_wait_for_no_picture(play, monkeypatch):
    monkeypatch.setattr(exploration, "paint_ahead", lambda *fight: None)
    play.game.state_machine.change("exploration", {"map": "kallinos_house"})
    for errand in play.game.preloader._errands:
        errand()
    play.wait_for("Dialogue")
    play.advance_dialogue()
    play.wait_for_script()
    painted = [draw.cache_info().misses for draw in (character, portrait)]
    facings = set()
    for keys in ((pygame.K_w,), (pygame.K_a,), (pygame.K_s, pygame.K_d), (pygame.K_w, pygame.K_d)):
        play.hold(keys, 40)
        facings.add(play.player.facing)
    assert len(facings) == 4 and play.state == "Exploration"
    play.scene.push_dialogue([["Mother", "Nobody has to wait for my face, or for your feet."]])
    play.step(300)
    assert [draw.cache_info().misses for draw in (character, portrait)] == painted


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
