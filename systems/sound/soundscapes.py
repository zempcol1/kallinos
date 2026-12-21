"""What a place sounds like when nobody speaks: quiet loops under the music.

A map names one with its ``soundscape`` key. They are meant to be felt more than heard:
the breeze in the olives, cicadas far off, a dove, the sea below the village, a fire.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable

from systems.sound.synth import (
    PIPE, RATE, SINE, Samples, fade_edges, lowpass, mix_into, noise, normalize, seamless,
    sequence, to_bytes, tone,
)

_SECONDS = 20
_SEAM = 1.5                 # seconds of crossfade where a loop closes


def _swelling(cutoff: float, waves: int, depth: float, seed: str) -> Samples:
    """Noise that rises and falls ``waves`` times per loop: wind, or surf."""
    steady = normalize(seamless(noise(_SECONDS + _SEAM, cutoff, seed=seed), _SEAM))
    n = len(steady)
    return [v * (1 - depth * (0.5 + 0.5 * math.cos(math.tau * (waves * i / n)
                                                   + math.sin(math.tau * i / n))))
            for i, v in enumerate(steady)]


def _cicadas() -> Samples:
    """A far-off chorus: a soft shimmer that comes and goes, kept well below the ear's pain."""
    chorus = _swelling(2400, 3, 0.95, "cicadas")
    low = lowpass(chorus, 1500)
    return [(v - u) * (0.55 + 0.45 * math.sin(math.tau * 14 * i / RATE))
            for i, (v, u) in enumerate(zip(chorus, low))]


def _dove() -> Samples:
    """Hoo-HOO-hoo."""
    return lowpass(sequence(*[
        (fade_edges(tone(pitch, length, PIPE, 0.08, 0.5, glide=-0.06), 0.06, 0.12), at)
        for pitch, length, at in ((440, 0.28, 0), (520, 0.5, 0.36), (430, 0.4, 1.0))]), 900)


def _goat_bell(pitch: float) -> Samples:
    """A small bronze bell, a hillside away."""
    return lowpass(sequence((tone(pitch, 0.5, SINE, 0.004, 0.12), 0),
                            (normalize(tone(pitch * 2.4, 0.3, SINE, 0.004, 0.05), 0.3), 0)), 1400)


def _grove() -> Samples:
    out = _swelling(420, 2, 0.6, "breeze")
    mix_into(out, _cicadas(), 0, 0.35)
    for at, volume in ((4.0, 0.16), (6.4, 0.12), (15.0, 0.1)):
        mix_into(out, _dove(), int(at * RATE), volume, wrap=True)
    return out


def _village() -> Samples:
    out = _swelling(380, 3, 0.75, "surf below the village")
    mix_into(out, _cicadas(), 0, 0.3)
    mix_into(out, _dove(), 9 * RATE, 0.12, wrap=True)
    for at, pitch in ((2.0, 610), (2.35, 660), (2.9, 610), (13.2, 660), (13.8, 610)):
        mix_into(out, _goat_bell(pitch), int(at * RATE), 0.07, wrap=True)
    return out


def _sea() -> Samples:
    out = _swelling(520, 3, 0.9, "surf")
    mix_into(out, _swelling(170, 2, 0.5, "deep water"), 0, 0.8)
    return out


def _hearth() -> Samples:
    out = [v * 0.35 for v in _swelling(240, 5, 0.5, "flames")]
    rng = random.Random("crackle")
    for i in range(70):
        spark = noise(0.03, rng.uniform(700, 1700), rng.uniform(0.003, 0.009), f"spark{i}")
        mix_into(out, normalize(fade_edges(spark, 0.001, 0.01)), rng.randrange(len(out)),
                 rng.uniform(0.05, 0.4) ** 1.5, wrap=True)
    return out


# name → (generator, peak volume)
SOUNDSCAPES: dict[str, tuple[Callable[[], Samples], float]] = {
    "grove": (_grove, 0.16),
    "village": (_village, 0.17),
    "sea": (_sea, 0.2),
    "hearth": (_hearth, 0.18),
}


def render(name: str) -> bytes:
    """Compute a loop; takes a moment, so do it in the background."""
    generate, volume = SOUNDSCAPES[name]
    return to_bytes(normalize(generate(), volume))
