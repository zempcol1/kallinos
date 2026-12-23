"""Sound without listening to it: nothing clicks or shrieks, and every tune fits its bars."""

from __future__ import annotations

import math
import operator
import threading

import numpy as np
import pytest

from systems.audio import Audio
from systems.sound import jingles, music, soundscapes, synth
from systems.sound.effects import effects

BRIGHTEST = 1700        # Hz, where the energy of a sound may sit on average
LONGEST_JINGLE = 6      # seconds, with its echo
LOUDEST = 0.6


def brightness(samples: list[float]) -> float:
    """The frequency of a sine wave that changes as fast as this sound does."""
    steps = [b - a for a, b in zip(samples, samples[1:])]
    ratio = synth.loudness(steps) / synth.loudness(samples)
    return synth.RATE / math.pi * math.asin(min(1.0, ratio / 2))


def assert_kind(name: str, samples: list[float]) -> None:
    peak = max(map(abs, samples))
    assert peak <= LOUDEST, name
    assert brightness(samples) < BRIGHTEST, name
    assert max(abs(samples[0]), abs(samples[-1])) < 0.02 * peak, f"{name} clicks"


def test_effects_are_kind_to_the_ears():
    for name, samples in effects().items():
        assert_kind(name, samples)


@pytest.mark.parametrize("name", jingles.JINGLES)
def test_jingles_are_short_and_kind_to_the_ears(name):
    samples = jingles.render(name)
    assert_kind(name, samples)
    assert len(samples) < LONGEST_JINGLE * synth.RATE
    assert all(200 < synth.freq(note) < 700 for _, _, voice in jingles.JINGLES[name]["voices"]
               for note, _ in music.notes(voice) if note != "-")


def test_no_two_events_sound_the_same():
    tunes = [str(jingle["voices"]) for jingle in jingles.JINGLES.values()]
    assert len(set(tunes)) == len(tunes) and not effects().keys() & jingles.JINGLES.keys()


@pytest.mark.parametrize("name", music.TRACKS)
def test_every_voice_fits_the_bars_and_plays_known_notes(name):
    track = music.TRACKS[name]
    beats = len(track["chords"]) * track["beats"]
    for instrument, volume, voice in track["voices"]:
        played = music.notes(voice)
        assert sum(length for _, length in played) == pytest.approx(beats), instrument
        assert instrument in music.INSTRUMENTS and 0 < volume < 1
        assert all(200 < synth.freq(note) < 700 for note, _ in played if note != "-")
    for grid in ("drums", "bass"):
        assert len(track.get(grid, "")) in (0, track["beats"] * 2), grid


def test_a_loop_closes_without_a_jump():
    steady = synth.seamless(synth.noise(1.0, 400), 0.25)
    steps = [abs(b - a) for a, b in zip(steady, steady[1:])]
    assert abs(steady[0] - steady[-1]) <= max(steps)


@pytest.mark.parametrize("module, name", [(music, name) for name in music.TRACKS]
                         + [(soundscapes, name) for name in soundscapes.SOUNDSCAPES])
def test_everything_that_loops_goes_round_without_a_click(module, name):
    samples = np.frombuffer(module.render(name), np.int16).astype(int)
    steps = np.abs(np.diff(samples))
    assert abs(samples[0] - samples[-1]) <= np.quantile(steps, 0.99)
    assert 0 < np.abs(samples).max() <= synth._MAX


def test_soundscapes_stay_in_the_background():
    for name, (_, volume) in soundscapes.SOUNDSCAPES.items():
        assert volume <= 0.25, name


def measured_period(samples: list[float], expected: float) -> float:
    """Samples per cycle: the shift near ``expected`` at which a sound matches itself best."""
    window = samples[synth.RATE // 5:]
    count = 4000
    lags = range(int(expected * 0.94), int(expected * 1.06) + 2)
    match = [sum(map(operator.mul, window[:count], window[lag:lag + count])) for lag in lags]
    i = max(range(1, len(match) - 1), key=match.__getitem__)
    before, best, after = match[i - 1:i + 2]
    return lags[i] + 0.5 * (before - after) / (before - 2 * best + after)


@pytest.mark.parametrize("note", ["E2", "E3", "A4", "D5"])
def test_plucked_strings_are_in_tune(note):
    """The delay line only holds whole samples; the filter has to make up the difference."""
    pitch = synth.freq(note)
    period = measured_period(synth.pluck(pitch, 1.0), synth.RATE / pitch)
    assert abs(1200 * math.log2(synth.RATE / period / pitch)) < 10      # cents


def test_music_is_rendered_after_the_first_picture(monkeypatch):
    """Painting the title needs the processor first, or the window stays black for long."""
    begun = threading.Event()
    monkeypatch.setattr(Audio, "_render_long_sounds", lambda self: begun.set())
    audio = Audio()
    assert audio.enabled and not begun.is_set()
    audio.update()
    assert begun.wait(5)
