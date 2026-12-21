"""The music: tracks as data, and the little ensemble that plays them.

The ensemble is Greek: a lyre with gut strings, the syrinx (pan pipes), the aulos (reed
pipes) and a frame drum with wooden clappers. Tunes use the old modes over open fifths, in
the uneven dance rhythms of the region.

The title theme is the Seikilos epitaph, carved on a tombstone in the 1st or 2nd century
AD: the oldest complete song we have. "As long as you live, shine."

A track: ``bpm`` (quarter notes), ``beats`` per bar, ``chords`` (one per bar, plucked up
and down by the lyre every ``step`` beats) and ``voices``, each an instrument, its volume
and notes as ``note:beats`` tokens ("-" is a rest). Optional are ``drone`` (notes held
underneath) and the eighth-note grids ``drums`` (D = deep, t = rim, k = clappers) and
``bass`` (r = root, o = the octave above).
"""

from __future__ import annotations

from systems.sound.synth import (
    PIPE, REED, RATE, SINE, Samples, fade_edges, freq, loudness, lowpass, mix_into, noise,
    normalize, pluck, room, seamless, sequence, to_bytes, tone,
)

_LEVEL = 0.085              # every track ends up equally loud (RMS)...
_PEAK = 0.8                 # ...unless a peak would get in the way
_DRONE_FADE = 2.0           # seconds of crossfade at the loop seam
_DRONE_VOLUME = 0.05
_LYRE_VOLUME = 0.2          # the accompaniment
_BASS_VOLUME = 0.42
_DRUM_VOLUMES = {"D": 0.5, "t": 0.16, "k": 0.07}

# Hoson zes, phainou... in the notes of the stone, a fourth below the usual transcription
_SEIKILOS = ("E4:0.5 B4:1 B4:1.5 G#4:0.5 A4:0.5 B4:0.5 A4:1.5 "
             "G#4:1 A4:0.5 B4:0.5 A4:0.5 G#4:0.5 F#4:0.5 E4:1 F#4:0.5 D4:1 "
             "E4:0.5 G#4:0.5 B4:0.5 A4:0.5 G#4:0.5 A4:0.5 G#4:0.5 E4:1 F#4:0.5 D4:1 "
             "E4:0.5 G#4:0.5 F#4:0.5 A4:0.5 B4:0.5 G#4:0.5 E4:0.5 E4:1 E4:0.5 C#4:0.5 B3:0.5 ")
_SEIKILOS_CHORDS = ["E3 B3 E4", "A2 E3 A3", "E3 B3 E4", "D3 A3 D4",
                    "E3 B3 E4", "D3 A3 D4", "E3 B3 E4", "A2 E3 A3"]

TRACKS: dict[str, dict] = {
    # The lyre alone, then the pipes repeat the song
    "title": {
        "bpm": 66, "beats": 3, "drone": ("E3", "B3"),
        "chords": [*_SEIKILOS_CHORDS, "E3 B3 E4", "E3 B3 E4",
                   *_SEIKILOS_CHORDS, "E3 B3 E4", "E3 B3 E4"],
        "voices": [("lyre", 0.5, _SEIKILOS + "-:3 -:3 " + "-:24 -:6"),
                   ("syrinx", 0.26, "-:24 -:6 " + _SEIKILOS + "-:6")],
    },
    # Afternoon in the garden: a shepherd's pipe, with room to breathe
    "garden": {
        "bpm": 88, "beats": 3,
        "chords": ["G2 D3 G3 B3", "G2 D3 G3 D4", "C3 G3 C4", "G2 D3 G3 B3",
                   "D3 A3 D4", "C3 G3 C4 E4", "G2 D3 G3 B3", "G2 D3 G3 D4",
                   "E2 B2 E3 G3", "G2 D3 G3 B3", "C3 G3 C4 E4", "D3 A3 D4",
                   "G2 D3 G3 B3", "C3 G3 C4 E4", "G2 D3 G3 B3", "G2 D3 G3 D4"],
        "voices": [("syrinx", 0.3,
                    "B4:1.5 A4:0.5 G4:1 A4:0.5 B4:0.5 D5:2 E5:1 D5:0.5 B4:1.5 D5:3 "
                    "A4:1.5 B4:0.5 A4:1 G4:0.5 A4:0.5 B4:0.5 A4:0.5 G4:0.5 E4:0.5 G4:3 -:3 "
                    "E4:1 G4:1 A4:1 B4:1.5 A4:0.5 B4:1 D5:1 B4:0.5 A4:1 G4:0.5 A4:3 "
                    "B4:0.5 A4:0.5 G4:0.5 A4:1 B4:0.5 C5:1 B4:1 A4:0.5 G4:0.5 G4:3 -:3")],
    },
    # Kyrillos: an easy round dance, long-short-short
    "village": {
        "bpm": 96, "beats": 3.5, "drums": "D..t.k.",
        "chords": ["G2 D3 G3 B3", "C3 G3 C4 E4", "F2 C3 F3 A3", "D3 A3 D4",
                   "G2 D3 G3 B3", "C3 G3 C4 E4", "F2 C3 F3 A3", "G2 D3 G3 B3",
                   "G2 D3 G3 B3", "C3 G3 C4 E4", "F2 C3 F3 A3", "D3 A3 D4",
                   "C3 G3 C4 E4", "F2 C3 F3 A3", "D3 A3 D4", "G2 D3 G3 B3"],
        "voices": [("lyre", 0.5,
                    "G4:1 A4:0.5 B4:1 D5:1 C5:0.5 B4:0.5 A4:0.5 B4:1 G4:1 "
                    "A4:1 B4:0.5 C5:1 B4:1 A4:2.5 -:1 "
                    "G4:1 A4:0.5 B4:1 D5:1 E5:0.5 D5:0.5 C5:0.5 D5:1 B4:1 "
                    "C5:1 B4:0.5 A4:1 F4:1 G4:2.5 -:1 "
                    "D5:1 D5:0.5 C5:1 B4:1 C5:1 A4:0.5 B4:1 G4:1 "
                    "A4:0.5 B4:0.5 C5:0.5 B4:1 A4:1 D4:2.5 -:1 "
                    "E5:1 D5:0.5 C5:1 B4:1 C5:0.5 B4:0.5 A4:0.5 G4:1 F4:1 "
                    "A4:1 B4:0.5 A4:1 F4:1 G4:2.5 -:1")],
    },
    # A hymn: one reed pipe over a held fifth, single strings of the lyre
    "temple": {
        "bpm": 54, "beats": 4, "step": 1, "drone": ("E3", "B3"),
        "chords": ["E2 B2 E3", "C3 G3 C4", "E2 B2 E3", "F2 C3 F3",
                   "A2 E3 A3", "F2 C3 F3", "D3 A3 D4", "E2 B2 E3"],
        "voices": [("aulos", 0.2,
                    "E4:3 F4:1 G4:2 A4:2 B4:3 A4:1 G4:1 F4:1 E4:2 "
                    "A4:2 C5:1 B4:1 A4:2 G4:1 F4:1 G4:1 F4:0.5 G4:0.5 F4:2 E4:3 -:1")],
    },
    # A war dance: reeds and drums in seven
    "battle": {
        "bpm": 126, "beats": 3.5, "drums": "D.tD.tk", "bass": "r.rr.ro",
        "chords": ["E2", "E2", "G2", "E2", "E2", "G2", "F2", "E2",
                   "A2", "G2", "F2", "E2", "F2", "D2", "F2", "E2"],
        "voices": [("aulos", 0.26,
                    "E4:1 F4:0.5 E4:1 B3:1 E4:0.5 F4:0.5 G4:0.5 F4:1 E4:1 "
                    "G4:1 A4:0.5 G4:1 F4:1 E4:2.5 -:1 "
                    "B4:1 C5:0.5 B4:1 A4:1 G4:0.5 A4:0.5 B4:0.5 A4:1 G4:1 "
                    "A4:1 G4:0.5 F4:1 G4:1 E4:2.5 -:1 "
                    "E5:1 D5:0.5 C5:1 B4:1 C5:1 B4:0.5 A4:1 G4:1 "
                    "A4:0.5 B4:0.5 C5:0.5 B4:1 A4:1 B4:2.5 -:1 "
                    "C5:1 B4:0.5 A4:1 G4:1 F4:1 G4:0.5 A4:1 G4:1 "
                    "F4:0.5 G4:0.5 F4:0.5 E4:1 F4:1 E4:2.5 -:1")],
    },
}


def notes(voice: str) -> list[tuple[str, float]]:
    """'D5:2 -:1' → [("D5", 2.0), ("-", 1.0)]."""
    return [(note, float(beats)) for note, beats in (t.split(":") for t in voice.split())]


# ── The ensemble ─────────────────────────────────────────────────────────────

def _lyre(pitch: float, seconds: float) -> Samples:
    return pluck(pitch, seconds + 1.2, 0.998, 1900)


def _harp(pitch: float, seconds: float) -> Samples:      # the lyre's other hand: softer
    return pluck(pitch, seconds + 0.7, 0.996, 1000)


def _bass(pitch: float, seconds: float) -> Samples:
    return pluck(pitch, seconds + 0.2, 0.993, 700)


def _syrinx(pitch: float, seconds: float) -> Samples:
    length = seconds + 0.15
    pipe = tone(pitch, length, PIPE, 0.07, seconds + 0.6, vibrato=0.004)
    mix_into(pipe, normalize(noise(length, 700, seed="breath")), 0, 0.05)
    return fade_edges(pipe, 0.05, 0.14)


def _aulos(pitch: float, seconds: float) -> Samples:
    reed = tone(pitch, seconds + 0.1, REED, 0.05, seconds + 0.8, vibrato=0.005)
    return fade_edges(lowpass(reed, 1500), 0.04, 0.12)


INSTRUMENTS = {"lyre": _lyre, "harp": _harp, "bass": _bass, "syrinx": _syrinx, "aulos": _aulos}


def _drums() -> dict[str, Samples]:
    return {
        "D": sequence((tone(80, 0.3, SINE, 0.004, 0.1, glide=-0.3), 0),
                      (normalize(noise(0.05, 700, 0.012, "skin"), 0.2), 0)),
        "t": sequence((tone(210, 0.1, SINE, 0.003, 0.025), 0),
                      (normalize(noise(0.05, 1300, 0.012, "rim"), 0.5), 0)),
        "k": fade_edges(sequence((tone(880, 0.05, SINE, 0.002, 0.01), 0),
                                 (tone(1240, 0.05, SINE, 0.002, 0.007), 0.012))),
    }


class _Player:
    """Plays notes into a looping track; renders each distinct note once."""

    def __init__(self, seconds_per_beat: float, beats: float) -> None:
        self._beat = seconds_per_beat
        self.out: Samples = [0.0] * int(beats * seconds_per_beat * RATE)
        self._notes: dict[tuple[str, str, float], Samples] = {}

    def play(self, instrument: str, note: str, beats: float, at: float, volume: float) -> None:
        key = (instrument, note, beats)
        if key not in self._notes:
            self._notes[key] = INSTRUMENTS[instrument](freq(note), beats * self._beat)
        self.add(self._notes[key], at, volume)

    def add(self, sound: Samples, at: float, volume: float) -> None:
        start = int(at * self._beat * RATE) % len(self.out)
        mix_into(self.out, sound, start, volume, wrap=True)


def render(name: str) -> bytes:
    """Compute a whole track; takes up to a second, so do it in the background."""
    track = TRACKS[name]
    chords, bar_beats = track["chords"], track["beats"]
    player = _Player(60 / track["bpm"], len(chords) * bar_beats)

    step = track.get("step", 0.5)
    drums = _drums()
    for bar, chord in enumerate(chords):
        start = bar * bar_beats
        strings = chord.split()
        if "bass" in track:
            root = strings[0]
            pitches = {"r": root, "o": root[:-1] + str(int(root[-1]) + 1)}
            for i, letter in enumerate(track["bass"]):
                if letter in pitches:
                    player.play("bass", pitches[letter], 0.5, start + i / 2, _BASS_VOLUME)
        else:
            up_and_down = strings + strings[-2:0:-1]
            for i in range(int(bar_beats / step)):
                player.play("harp", up_and_down[i % len(up_and_down)], step, start + i * step,
                            _LYRE_VOLUME)
        for i, letter in enumerate(track.get("drums", "")):
            if letter in drums:
                player.add(drums[letter], start + i / 2, _DRUM_VOLUMES[letter])

    for instrument, volume, voice in track["voices"]:
        at = 0.0
        for note, beats in notes(voice):
            if note != "-":
                player.play(instrument, note, beats, at, volume)
            at += beats

    out = room(player.out, wrap=True)
    for note in track.get("drone", ()):
        held = tone(freq(note), len(out) / RATE + _DRONE_FADE, PIPE, _DRONE_FADE, 1e9)
        mix_into(out, seamless(held, _DRONE_FADE), 0, _DRONE_VOLUME)
    peak = max(map(abs, out))
    gain = min(_LEVEL / loudness(out), _PEAK / peak)
    return to_bytes([v * gain for v in out])
