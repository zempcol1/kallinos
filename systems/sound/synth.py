"""Synthesis: oscillators, filters, instruments and mixing on arrays of floats.

Two rules keep the sound kind to the ears: nothing starts or ends abruptly
(``fade_edges``), and nothing leaves without its sharp top taken off (``lowpass``); the
ear is most sensitive between 2 and 5 kHz, where synthetic sounds easily hurt.
"""

from __future__ import annotations

import functools
import math
import random
from collections.abc import Sequence

import numpy as np

import settings as s

RATE = s.AUDIO_RATE
_MAX = 32000                    # full scale of the 16-bit output, with a little headroom
_NOTE_NAMES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8,
               "A": 9, "A#": 10, "B": 11}
_TABLE_SIZE = 2048

Samples = np.ndarray             # floats, 1.0 = full scale


def freq(note: str) -> float:
    """'A4' → 440.0; sharps as 'C#5'."""
    name, octave = note[:-1], int(note[-1])
    midi = 12 * (octave + 1) + _NOTE_NAMES[name]
    return 440.0 * 2 ** ((midi - 69) / 12)


# ── Sources ──────────────────────────────────────────────────────────────────

SINE = (1.0,)
REED = (1.0, 0.3, 0.42, 0.12, 0.16, 0.05, 0.06)      # aulos: a buzzing double reed
PIPE = (1.0, 0.12, 0.06)                             # syrinx: nearly pure
THROAT = (1.0, 0.7, 0.5, 0.35, 0.2, 0.1)             # a frog


@functools.cache
def _wave_table(partials: tuple[float, ...]) -> Samples:
    """One cycle of a wave made of harmonics with these strengths, peak 1."""
    turn = math.tau * np.arange(_TABLE_SIZE) / _TABLE_SIZE
    cycle = sum(level * np.sin((k + 1) * turn) for k, level in enumerate(partials))
    return cycle / cycle.max()


def _dying(count: int, decay: float) -> Samples:
    """Falls from 1 with the time constant ``decay`` (seconds)."""
    return np.exp(-np.arange(count) / (decay * RATE))


def _dice(seed: str, count: int) -> Samples:
    """Even noise between -1 and 1; the same for the same seed, on every machine."""
    *state, position = random.Random(seed).getstate()[1]
    dice = np.random.RandomState()
    dice.set_state(("MT19937", state, position))
    return dice.random_sample(count) * 2 - 1


def tone(pitch: float, seconds: float, partials: tuple[float, ...] = SINE, attack: float = 0.006,
         decay: float = 0.1, glide: float = 0.0, vibrato: float = 0.0) -> Samples:
    """A note that swells in over ``attack`` s and dies away with time constant ``decay``.

    ``glide`` bends the pitch by that factor over the note, ``vibrato`` wobbles it.
    """
    n = int(seconds * RATE)
    rise = max(1, int(attack * RATE))
    i = np.arange(n)
    pitches = pitch * (1 + glide * i / max(1, n))
    if vibrato:
        pitches = pitches * (1 + vibrato * np.sin(i / RATE * math.tau * 5))
    phase = np.cumsum(pitches / RATE) % 1.0
    gain = np.concatenate((i[:rise] / rise, _dying(max(0, n - rise) + 1, decay)[1:]))
    return _wave_table(partials)[(phase * _TABLE_SIZE).astype(int)] * gain


def noise(seconds: float, cutoff: float, decay: float | None = None,
          seed: str = "noise") -> Samples:
    """Noise without its hiss above ``cutoff`` Hz; dies away if ``decay`` is given."""
    out = lowpass(_dice(seed, int(seconds * RATE)), cutoff)
    return out if decay is None else out * _dying(len(out), decay)


@functools.cache
def _circle(size: int) -> tuple[np.ndarray, Samples]:
    """Where :func:`pluck` looks at a string: points around the unit circle, and the rate at
    which its samples are damped, so that what rings on after ``size`` does not come back."""
    points = np.exp(-1j * math.tau * np.arange(size) / size)
    return points, np.exp(-_ECHO * np.arange(size) / size)


_ECHO = math.log(1e6)           # what comes back is this much weaker


def pluck(pitch: float, seconds: float, damping: float = 0.997, cutoff: float = 2400,
          seed: str = "pluck") -> Samples:
    """Karplus-Strong plucked gut string: the lyre. Lower ``cutoff`` = plucked softer.

    A burst of noise runs in a circle, one period long. Each pass averages a sample with its
    successor, which shortens the loop by half a sample, and the delay line only holds whole
    samples; a first-order allpass supplies the fractional rest. Without it, high notes come
    out tens of cents sharp.

    The circle is not walked sample by sample: it is a linear filter, so its whole answer to
    the burst can be written down in the frequency domain at once.
    """
    exact = RATE / pitch + 0.5
    period = int(exact)
    frac = exact - period
    if frac < 0.1:                       # keep the allpass well-behaved
        period -= 1
        frac += 1
    c = (1 - frac) / (1 + frac)
    # The burst is filtered before it goes round, so the string itself starts out mellow;
    # it runs in a circle twice, so there is no step where the loop closes.
    burst = lowpass(np.tile(_dice(f"{seed}{pitch:.1f}", period), 2), cutoff)[period:]
    burst = burst - burst.mean()

    count = int(seconds * RATE)
    size = _fast_size(max(count, period + 1))
    points, damped = _circle(size)
    half = np.arange(size // 2 + 1)
    back = points[half] * damped[1]                             # one sample earlier
    pass_on = (points[half * period % size] * damped[1] ** period       # a period earlier...
               * (c + back) / (1 + c * back) * 0.5 * damping)           # ...averaged and tuned
    first = burst[0] / back
    heard = (np.fft.rfft(burst * damped[:period], size) - pass_on * first) \
        / (1 - pass_on * (1 + 1 / back))
    out = np.fft.irfft(heard, size)[:count] / damped[:count]
    return normalize(fade_edges(out, 0.003, min(0.12, seconds / 3)))


# ── Filters and mixing ───────────────────────────────────────────────────────

def _fast_size(count: int) -> int:
    """The next size at which a Fourier transform is quick."""
    return 1 << max(1, count - 1).bit_length()


@functools.cache
def _mellow(cutoff: float) -> Samples:
    """What :func:`lowpass` makes of a single click, until it is too quiet to matter."""
    k = 1 - math.exp(-math.tau * cutoff / RATE)
    n = np.arange(int(40 / -math.log(1 - k)) + 2)
    return k * k * (n + 1) * (1 - k) ** n


def lowpass(samples: Samples, cutoff: float) -> Samples:
    """Take off the highs above ``cutoff`` Hz (two gentle one-pole filters in a row)."""
    click = _mellow(cutoff)[:len(samples)]
    size = _fast_size(len(samples) + len(click))
    return np.fft.irfft(np.fft.rfft(samples, size) * np.fft.rfft(click, size),
                        size)[:len(samples)]


def fade_edges(samples: Samples, attack: float = 0.004, release: float = 0.03) -> Samples:
    """Ease in and out, so nothing clicks."""
    n = len(samples)
    rise, fall = min(n, max(1, int(attack * RATE))), min(n, max(1, int(release * RATE)))
    out = samples.copy()
    out[:rise] *= np.arange(rise) / rise
    out[n - fall:] *= np.arange(fall)[::-1] / fall
    return out


def normalize(samples: Samples, peak: float = 1.0) -> Samples:
    return samples * (peak / (np.abs(samples).max(initial=0.0) or 1.0))


def mix_into(target: Samples, part: Samples, start: int, volume: float,
             wrap: bool = False) -> None:
    """Add ``part`` into ``target`` at ``start``; with ``wrap`` the tail loops to the front."""
    fits = max(0, len(target) - start)
    target[start:start + len(part)] += part[:fits] * volume
    if wrap and len(part) > fits:
        rest = part[fits:fits + len(target)]
        target[:len(rest)] += rest * volume


def sequence(*parts: tuple[Samples, float]) -> Samples:
    """Lay sounds over each other, each starting at its offset in seconds."""
    out = np.zeros(max(int(offset * RATE) + len(part) for part, offset in parts))
    for part, offset in parts:
        mix_into(out, part, int(offset * RATE), 1.0)
    return out


_ROOM = ((0.061, 0.2), (0.113, 0.17), (0.173, 0.13), (0.251, 0.1), (0.347, 0.07), (0.467, 0.045))


def room(samples: Samples, amount: float = 1.0, wrap: bool = False) -> Samples:
    """A soft echo off stone walls. With ``wrap`` it carries over the seam of a loop."""
    wet = lowpass(samples, 1500)
    out = np.concatenate((samples, np.zeros(0 if wrap else int(_ROOM[-1][0] * RATE))))
    for delay, level in _ROOM:
        mix_into(out, wet, int(delay * RATE), level * amount, wrap=wrap)
    return out


def seamless(samples: Samples, fade: float) -> Samples:
    """Turn a steady sound into a loop: its last ``fade`` seconds melt into its start."""
    f = int(fade * RATE)
    out = samples[:-f].copy()
    t = np.arange(f) / f
    out[:f] = out[:f] * np.sqrt(t) + samples[-f:] * np.sqrt(1 - t)
    return out


def loudness(samples: Samples | Sequence[float]) -> float:
    """Average level (RMS)."""
    return float(np.sqrt(np.mean(np.square(samples)))) if len(samples) else 0.0


def to_bytes(samples: Samples) -> bytes:
    """Pack -1..1 as 16-bit signed mono, the format the mixer runs at."""
    return (np.clip(samples, -1, 1) * _MAX).astype(np.int16).tobytes()
