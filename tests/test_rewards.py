"""Rewards: gains count themselves out in step with their sounds, messages take turns."""

from __future__ import annotations

import pygame
import pytest

from entities.find import Find
from entities.player import Player
from systems import content, progression
from systems.progression import LevelUp, XpBar
from systems.rewards import Reward
from ui.rewards import LevelCard, Spoils
from ui.toasts import Toast, Toasts


@pytest.fixture
def canvas() -> pygame.Surface:
    return pygame.display.get_surface()


def play_out(shown, surface: pygame.Surface, limit: int = 10_000) -> int:
    """Let a page come up by itself; returns how long that took."""
    for passed in range(0, limit, 16):
        if shown.done:
            return passed
        shown.update(16)
        shown.draw(surface)
    raise AssertionError("never done")


def test_xp_bars_follow_the_levels():
    player = Player(0, 0)
    player.xp = 10
    first, second = progression.xp_to_next(1), progression.xp_to_next(2)
    bars = progression.xp_bars(player, first - 10 + 5)
    assert bars == [XpBar(1, 10, first, first), XpBar(2, 0, 5, second)]
    assert bars[0].share(1) == 1 and bars[1].share(0) == 0
    gained = progression.gain_xp(player, first - 10 + 5)
    assert [level_up.level for level_up in gained] == [2] and player.xp == 5


def test_he_grows_up_in_stages():
    player = Player(0, 0)
    boy = player.stature, player.look
    for stage in progression.stages()[1:]:
        while player.level < stage["level"] - 1:
            assert not progression.gain_xp(player, player.xp_to_next - player.xp)[0].grown
        assert (player.stature, player.look) == boy
        assert progression.gain_xp(player, player.xp_to_next)[0].grown == stage["said"]
        assert player.stature > boy[0] and player.look != boy[1]
        boy = player.stature, player.look


def test_the_tally_climbs_with_the_bar(audio, canvas):
    reward = Reward(15, xp_bars=[XpBar(1, 0, 15, 30)])
    play_out(Spoils("It hops away.", reward, audio.play), canvas)
    steps = [name for name in audio.played if name.startswith("tally")]
    assert steps == sorted(steps) and len(steps) == 4        # half a bar, eighth by eighth


def test_everything_gained_is_shown_and_heard(audio, canvas):
    items = list(content.items())[:2]
    reward = Reward(40, 3, items, xp_bars=[XpBar(1, 20, 30, 30), XpBar(2, 0, 30, 40)])
    lasted = play_out(Spoils("It hops away.", reward, audio.play), canvas)
    assert audio.played.count("coin") == 3 and audio.played.count("pickup") == 2
    assert "tally_7" in audio.played                         # the first bar was filled
    assert lasted < 4500


def test_the_level_rises_with_the_bar(audio, canvas):
    reward = Reward(40, xp_bars=[XpBar(1, 20, 30, 30), XpBar(2, 0, 30, 40)])
    spoils = Spoils("It hops away.", reward, audio.play)
    levels = [spoils.level]
    while not spoils.done:
        spoils.update(16)
        levels.append(spoils.level)
    assert levels == sorted(levels) and (levels[0], levels[-1]) == (1, 2)


def test_confirm_shows_the_rest_in_silence(audio, canvas):
    spoils = Spoils("Gone.", Reward(5, 2, xp_bars=[XpBar(1, 0, 5, 30)]), audio.play)
    spoils.finish()
    assert spoils.done and not audio.played
    spoils.draw(canvas)


def test_nothing_gained_is_fine(audio, canvas):
    spoils = Spoils("Gone.", Reward(0), audio.play)
    play_out(spoils, canvas)
    spoils.draw(canvas)
    assert not audio.played


def test_a_level_card_names_what_has_grown(audio, canvas):
    skill = next(iter(content.skills()))
    stats = {"attack": (3, 4), "max_hp": (20, 25)}
    card = LevelCard(LevelUp(2, stats, [skill], grown="You are no longer a boy."), audio.play)
    play_out(card, canvas)
    assert len(audio.played) == 4


def test_toasts_wait_for_their_turn_with_their_sound(audio, canvas, monkeypatch):
    now = 0
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: now)
    toasts = Toasts(audio.play)
    toasts.show(Toast("The Elder's Summons", "quest_done", "Quest complete", "+5 XP"))
    toasts.show(Toast("Level 2!", "level_up"))
    toasts.render(canvas)
    assert audio.played == ["quest_done"] and toasts.current.heading
    now = Toasts.BANNER_MS
    toasts.render(canvas)
    assert audio.played == ["quest_done", "level_up"] and toasts.current.text == "Level 2!"
    now += Toasts.TOAST_MS
    assert toasts.current is None


def test_a_find_is_held_up_and_packed_away(canvas):
    find = Find("figs", (100, 100), Player(5, 5))
    for _ in range(200):
        find.render(canvas, 0, 0)
        find.update(16)
    assert find.done

