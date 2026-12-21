"""Synthesis: oscillators, filters, instruments and mixing on plain lists of floats.

Two rules keep the sound kind to the ears: nothing starts or ends abruptly
(``fade_edges``), and nothing leaves without its sharp top taken off (``lowpass``); the
ear is most sensitive between 2 and 5 kHz, where synthetic sounds easily hurt.
"""

from __future__ import annotations

import functools
import math
import operator
import random
from array import array
from collections.abc import Sequence

import settings as s

RATE = s.AUDIO_RATE
_MAX = 32000                    # full scale of the 16-bit output, with a little headroom
_NOTE_NAMES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8,
               "A": 9, "A#": 10, "B": 11}
_TABLE_SIZE = 2048

Samples = list[float]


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
def _wave_table(partials: tuple[float, ...]) -> list[float]:
    """One cycle of a wave made of harmonics with these strengths, peak 1."""
    cycle = [sum(level * math.sin(math.tau * (k + 1) * i / _TABLE_SIZE)
                 for k, level in enumerate(partials)) for i in range(_TABLE_SIZE)]
    peak = max(cycle)
    return [v / peak for v in cycle]


def tone(pitch: float, seconds: float, partials: tuple[float, ...] = SINE, attack: float = 0.006,
         decay: float = 0.1, glide: float = 0.0, vibrato: float = 0.0) -> Samples:
    """A note that swells in over ``attack`` s and dies away with time constant ``decay``.

    ``glide`` bends the pitch by that factor over the note, ``vibrato`` wobbles it.
    """
    table = _wave_table(partials)
    n = int(seconds * RATE)
    rise = max(1, int(attack * RATE))
    fall = math.exp(-1 / (decay * RATE))
    out, phase, level = [], 0.0, 1.0
    for i in range(n):
        f = pitch * (1 + glide * i / n)
        if vibrato:
            f *= 1 + vibrato * math.sin(i / RATE * math.tau * 5)
        phase = (phase + f / RATE) % 1.0
        if i < rise:
            gain = i / rise
        else:
            level *= fall
            gain = level
        out.append(table[int(phase * _TABLE_SIZE)] * gain)
    return out


def noise(seconds: float, cutoff: float, decay: float | None = None,
          seed: str = "noise") -> Samples:
    """Noise without its hiss above ``cutoff`` Hz; dies away if ``decay`` is given."""
    rng = random.Random(seed)
    out = lowpass([rng.uniform(-1, 1) for _ in range(int(seconds * RATE))], cutoff)
    if decay is None:
        return out
    fall, level = math.exp(-1 / (decay * RATE)), 1.0
    for i, v in enumerate(out):
        out[i] = v * level
        level *= fall
    return out


def pluck(pitch: float, seconds: float, damping: float = 0.997, cutoff: float = 2400,
          seed: str = "pluck") -> Samples:
    """Karplus-Strong plucked gut string: the lyre. Lower ``cutoff`` = plucked softer.

    Each pass averages a sample with its successor, which shortens the loop
    by half a sample, and the delay line only holds whole samples; a
    first-order allpass supplies the fractional rest. Without it, high notes
    come out tens of cents sharp.
    """
    rng = random.Random(f"{seed}{pitch:.1f}")
    exact = RATE / pitch + 0.5
    period = int(exact)
    frac = exact - period
    if frac < 0.1:                       # keep the allpass well-behaved
        period -= 1
        frac += 1
    c = (1 - frac) / (1 + frac)
    # The burst is filtered before it goes round, so the string itself starts out mellow;
    # it runs in a circle twice, so there is no step where the loop closes.
    burst = [rng.uniform(-1, 1) for _ in range(period)]
    buf = lowpass(burst * 2, cutoff)[period:]
    mean = sum(buf) / period
    buf = [v - mean for v in buf]
    out = []
    x1 = y1 = 0.0
    i = 0
    for _ in range(int(seconds * RATE)):
        j = (i + 1) % period
        value = buf[i]
        averaged = (value + buf[j]) * 0.5 * damping
        y = c * averaged + x1 - c * y1
        x1, y1 = averaged, y
        buf[i] = y
        out.append(value)
        i = j
    return normalize(fade_edges(out, 0.003, min(0.12, seconds / 3)))


# ── Filters and mixing ───────────────────────────────────────────────────────

def lowpass(samples: Sequence[float], cutoff: float) -> Samples:
    """Take off the highs above ``cutoff`` Hz (two gentle one-pole filters in a row)."""
    k = 1 - math.exp(-math.tau * cutoff / RATE)
    out, a, b = [], 0.0, 0.0
    for v in samples:
        a += k * (v - a)
        b += k * (a - b)
        out.append(b)
    return out


def fade_edges(samples: Samples, attack: float = 0.004, release: float = 0.03) -> Samples:
    """Ease in and out, so nothing clicks."""
    n = len(samples)
    rise, fall = min(n, max(1, int(attack * RATE))), min(n, max(1, int(release * RATE)))
    out = samples[:]
    for i in range(rise):
        out[i] *= i / rise
    for i in range(fall):
        out[n - 1 - i] *= i / fall
    return out


def normalize(samples: Samples, peak: float = 1.0) -> Samples:
    loudest = max(map(abs, samples), default=0.0) or 1.0
    k = peak / loudest
    return [v * k for v in samples]


def mix_into(target: Samples, part: Sequence[float], start: int, volume: float,
             wrap: bool = False) -> None:
    """Add ``part`` into ``target`` at ``start``; with ``wrap`` the tail loops to the front."""
    n = len(target)
    part = [v * volume for v in part]
    end = min(n, start + len(part))
    target[start:end] = map(operator.add, target[start:end], part[:end - start])
    rest = part[end - start:]
    if wrap and rest:
        k = min(n, len(rest))
        target[:k] = map(operator.add, target[:k], rest[:k])


def sequence(*parts: tuple[Samples, float]) -> Samples:
    """Lay sounds over each other, each starting at its offset in seconds."""
    out = [0.0] * max(int(offset * RATE) + len(part) for part, offset in parts)
    for part, offset in parts:
        mix_into(out, part, int(offset * RATE), 1.0)
    return out


_ROOM = ((0.061, 0.2), (0.113, 0.17), (0.173, 0.13), (0.251, 0.1), (0.347, 0.07), (0.467, 0.045))


def room(samples: Samples, amount: float = 1.0, wrap: bool = False) -> Samples:
    """A soft echo off stone walls. With ``wrap`` it carries over the seam of a loop."""
    wet = lowpass(samples, 1500)
    out = samples[:]
    if not wrap:
        out += [0.0] * int(_ROOM[-1][0] * RATE)
    for delay, level in _ROOM:
        mix_into(out, wet, int(delay * RATE), level * amount, wrap=wrap)
    return out


def seamless(samples: Samples, fade: float) -> Samples:
    """Turn a steady sound into a loop: its last ``fade`` seconds melt into its start."""
    f = int(fade * RATE)
    out = samples[:-f]
    for i, v in enumerate(samples[-f:]):
        t = i / f
        out[i] = out[i] * math.sqrt(t) + v * math.sqrt(1 - t)
    return out


def loudness(samples: Sequence[float]) -> float:
    """Average level (RMS)."""
    return math.sqrt(sum(v * v for v in samples) / max(1, len(samples)))


def to_bytes(samples: Samples) -> bytes:
    """Pack -1..1 as 16-bit signed mono, the format the mixer runs at."""
    return array("h", (int(max(-1.0, min(1.0, v)) * _MAX) for v in samples)).tobytes()
