"""Jingles: the few seconds of music that mark something won, found or begun.

Each event has a tune of its own, so the ear learns what it means. They belong to one family
with the music: ``victory`` and ``chapter`` quote the opening of the title song (the Seikilos
epitaph: "As long as you live, shine"), ``quest_done`` is in the key of the village's dance,
and all of them are played by the same lyre, pipes and drum.

A jingle: ``bpm``, ``level`` (how loud its loudest second is), ``voices`` as in :data:`~systems.sound.music.TRACKS`, and
optionally ``strums`` (beat, notes of a chord rolled on the lyre) and ``drums`` (an eighth-note
grid).
"""

from __future__ import annotations

from systems.sound.music import DRUM_VOLUMES, INSTRUMENTS, drums, notes
from systems.sound.synth import (
    PIPE, RATE, Samples, fade_edges, freq, loudness, lowpass, room, sequence, tone,
)

_CEILING = 2600                 # Hz, as for all effects
_ROLL = 0.035                   # seconds between the strings of a rolled chord
_STRUM_VOLUME = 0.34
_RELEASE = 0.5                  # seconds the last echo takes to go
_PEAK = 0.55                    # no drum beat gets louder than this


def _halo(pitch: float, seconds: float) -> Samples:
    """A breath of pipes that swells and goes again: something holy."""
    air = tone(pitch, seconds, PIPE, 0.45 * seconds, 9, vibrato=0.003)
    return fade_edges(air, 0.45 * seconds, 0.5 * seconds)


JINGLES: dict[str, dict] = {
    # A fight is won: the title song, but this time it climbs all the way home
    "victory": {
        "bpm": 112, "level": 0.11, "drums": ".D.t.DttD",
        "strums": [(0.5, "E3 B3 E4"), (2.5, "A2 E3 A3"), (3.5, "B2 F#3 B3"),
                   (4, "E3 B3 E4 G#4 B4")],
        "voices": [("lyre", 0.6, "E4:0.5 B4:1 B4:1 G#4:0.5 A4:0.5 B4:0.5 E5:3"),
                   ("syrinx", 0.26, "-:2.5 E4:0.5 F#4:0.5 G#4:0.5 B4:2.5")],
    },
    # A new level: a run up the strings into the open
    "level_up": {
        "bpm": 112, "level": 0.105, "drums": "D..tD",
        "strums": [(0, "D3 A3"), (1.5, "G2 D3 G3"), (2, "D3 A3 D4 F#4 A4")],
        "voices": [("lyre", 0.55, "D4:0.25 E4:0.25 F#4:0.25 A4:0.25 B4:0.5 A4:0.5 D5:2.5"),
                   ("syrinx", 0.28, "-:1 G4:0.5 E4:0.5 F#4:2.5")],
    },
    # Somebody needs you: the call of a pipe, still open
    "quest_new": {
        "bpm": 96, "level": 0.09, "strums": [(0.5, "G3 D4")],
        "voices": [("syrinx", 0.5, "D4:0.5 G4:0.5 A4:1.5")],
    },
    # A step further: two strings
    "quest_step": {
        "bpm": 96, "level": 0.06, "voices": [("lyre", 0.5, "G4:0.25 B4:1")],
    },
    # It is done: pipe and lyre together, back home
    "quest_done": {
        "bpm": 104, "level": 0.095, "drums": ".D.t.D",
        "strums": [(0.5, "G2 D3 G3"), (1.5, "C3 G3 C4"), (2.5, "G2 D3 G3 B3 D4")],
        "voices": [("syrinx", 0.42, "D4:0.5 G4:0.5 B4:0.5 A4:0.5 B4:0.5 D5:2"),
                   ("lyre", 0.4, "-:0.5 D4:0.5 G4:0.5 E4:0.5 F#4:0.5 G4:2")],
    },
    # Athena is near: light that grows, no melody
    "shimmer": {
        "bpm": 60, "level": 0.07,
        "voices": [("halo", 0.5, "B3:3"), ("halo", 0.42, "-:0.4 E4:2.8"),
                   ("halo", 0.34, "-:0.9 G#4:2.4"), ("halo", 0.24, "-:1.3 D#5:2"),
                   ("lyre", 0.12, "-:1.1 B4:0.35 G#4:0.35 E4:1")],
    },
    # A page is turned: a low chord, and the first two notes of the song
    "chapter": {
        "bpm": 60, "level": 0.08, "drums": "D",
        "strums": [(0, "E2 B2 E3 B3")],
        "voices": [("syrinx", 0.34, "-:0.9 E4:0.6 B4:2")],
    },
}


def render(name: str) -> Samples:
    """A whole jingle with its echo, at the volume it is meant to be heard at."""
    jingle = JINGLES[name]
    beat = 60 / jingle["bpm"]
    parts: list[tuple[Samples, float]] = []

    def play(sound: Samples, volume: float, at: float) -> None:
        parts.append(([v * volume for v in sound], at))

    for instrument, volume, voice in jingle["voices"]:
        at = 0.0
        for note, beats in notes(voice):
            if note != "-":
                make = _halo if instrument == "halo" else INSTRUMENTS[instrument]
                play(make(freq(note), beats * beat), volume, at * beat)
            at += beats
    for at, chord in jingle.get("strums", ()):
        for i, note in enumerate(chord.split()):
            play(INSTRUMENTS["harp"](freq(note), 1.4), _STRUM_VOLUME, at * beat + i * _ROLL)
    kit = drums()
    for i, letter in enumerate(jingle.get("drums", "")):
        if letter in kit:
            play(kit[letter], DRUM_VOLUMES[letter], i / 2 * beat)
    out = lowpass(room(sequence(*parts)), _CEILING)
    loudest = max(loudness(out[at:at + RATE]) for at in range(0, len(out), RATE // 2))
    gain = min(jingle["level"] / loudest, _PEAK / max(map(abs, out)))
    return fade_edges([v * gain for v in out], 0.004, _RELEASE)
