"""The prologue: verse by verse, by itself, or skipped."""

from __future__ import annotations

import pygame
import pytest

import settings as s
from systems import audio, content
from systems.sprites.frieze import SCENES
from ui.widgets import font

ENOUGH_FRAMES = 1000        # more than one verse takes


@pytest.fixture
def prologue(play, unpainted):
    play.press(pygame.K_SPACE)
    play.press(pygame.K_RETURN)
    play.wait_for("Prologue")
    return play


def test_content_fits_the_frieze_and_the_screen():
    data = content.prologue()
    assert len(data["verses"]) == len(SCENES)
    assert data["music"] in audio.TRACK_NAMES
    assert data["soundscape"] in audio.SOUNDSCAPE_NAMES
    for line in sum(data["verses"], []):
        assert font(28).size(line)[0] < s.SCREEN_WIDTH - 40, line


def test_plays_to_the_end_by_itself(prologue):
    prologue.wait_for("Exploration", limit=ENOUGH_FRAMES * len(SCENES))
    assert prologue.game.session.current_map == s.START_MAP


def test_enter_completes_a_verse_before_moving_on(prologue):
    for _ in range(2 * len(SCENES) - 1):
        prologue.press(pygame.K_RETURN)
        assert prologue.state == "Prologue"
    prologue.press(pygame.K_RETURN)         # past the last verse: fades out
    prologue.press(pygame.K_RETURN)         # a key during the fade changes nothing
    prologue.wait_for("Exploration", limit=100)


def test_escape_skips_it(prologue):
    prologue.press(pygame.K_ESCAPE)
    prologue.wait_for("Exploration", limit=100)
