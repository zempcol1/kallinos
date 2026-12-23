"""The short sounds, by name: menus, voices, steps, fights, fanfares.

They are played on the instruments of the music (muted lyre strings, reed, frame drum), so
a menu click and a melody belong to the same world.
"""

from __future__ import annotations

from systems.sound.synth import (
    PIPE, REED, SINE, THROAT, Samples, fade_edges, freq, lowpass, noise, normalize, pluck, room,
    sequence, tone,
)

_CEILING = 2600          # Hz; effects have their sharp top taken off above this


def _string(note: str, seconds: float = 0.16, cutoff: float = 1100) -> Samples:
    """A lyre string stopped with the hand: short and woody."""
    return fade_edges(pluck(freq(note), seconds, 0.97, cutoff), 0.003, seconds * 0.7)


def _strum(notes: str, gap: float, seconds: float, damping: float = 0.997) -> Samples:
    """Strings of the lyre one after another, left ringing."""
    return sequence(*[(pluck(freq(note), seconds, damping, 1700), i * gap)
                      for i, note in enumerate(notes.split())])


def _drum(pitch: float, seconds: float = 0.2, skin: float = 0.35) -> Samples:
    """A thump on the frame drum; ``skin`` is how much of the slap is heard."""
    return sequence((tone(pitch, seconds, SINE, 0.004, seconds / 3, glide=-0.35), 0),
                    ([v * skin for v in normalize(noise(0.05, 900, 0.015, "skin"))], 0))


def effects() -> dict[str, Samples]:
    """name → samples, already at the volume they are meant to be heard at."""
    croak = sequence(*[(tone(112 - i * 12, 0.14, THROAT, 0.015, 0.08, glide=-0.25, vibrato=0.06),
                        i * 0.17) for i in range(2)])
    bellow = sequence(*[(tone(98 - i * 5, 0.2, THROAT, 0.02, 0.12, glide=-0.2, vibrato=0.08),
                         i * 0.16) for i in range(4)])
    sounds = {
        # Menus and text
        "menu_move": (_string("D4", 0.1), 0.11),
        "menu_select": (sequence((_string("D4", 0.14), 0), (_string("A4", 0.2, 1300), 0.06)), 0.18),
        "deny": (sequence((_string("D3", 0.14, 700), 0), (_string("C#3", 0.18, 700), 0.08)), 0.18),
        "blip": (tone(330, 0.045, PIPE, 0.006, 0.014), 0.12),
        "blip_low": (tone(220, 0.05, PIPE, 0.006, 0.016), 0.16),
        "blip_high": (tone(440, 0.04, PIPE, 0.006, 0.012), 0.09),
        "blip_soft": (tone(280, 0.045, SINE, 0.008, 0.014), 0.1),
        # The world
        "step": (noise(0.07, 620, 0.02, "step"), 0.13),
        "step_alt": (noise(0.07, 520, 0.018, "step_alt"), 0.12),
        "pickup": (_strum("D4 A4 D5", 0.06, 0.5), 0.26),
        "harvest": (sequence((normalize(noise(0.14, 1500, 0.05, "rustle"), 0.5), 0),
                             (_string("G4", 0.25), 0.09)), 0.24),
        "door": (sequence((_drum(120, 0.16), 0), (normalize(noise(0.2, 700, 0.07, "hinge"), 0.4),
                                                  0.03), (_drum(88, 0.2), 0.14)), 0.36),
        "thud": (_drum(78, 0.24, 0.5), 0.42),
        "chime": (room(_strum("A4 C#5 E5 A5", 0.14, 1.8, 0.998)), 0.26),
        "heal": (room(_strum("E4 G4 B4 E5", 0.08, 0.9)), 0.26),
        # Fights
        "swoosh": (fade_edges(noise(0.38, 900, 0.17, "swoosh"), 0.06, 0.15), 0.2),
        "swing": (fade_edges(noise(0.16, 700, 0.07, "swing"), 0.05, 0.07), 0.15),
        "dust": (fade_edges(noise(0.3, 1000, 0.12, "dust"), 0.02, 0.18), 0.15),
        "munch": (sequence(*[(fade_edges(noise(0.07, 640, 0.03, f"munch {i}"), 0.012, 0.03),
                              i * 0.15) for i in range(3)]), 0.15),
        "miss": (fade_edges(noise(0.2, 1100, 0.09, "miss"), 0.03, 0.08), 0.18),
        "hit": (_drum(125, 0.18, 0.8), 0.44),
        "hurt": (_drum(92, 0.22, 0.9), 0.46),
        "crit": (sequence((_drum(135, 0.26, 0.9), 0), (_drum(100, 0.22, 0.6), 0.07),
                          (normalize(_string("E4", 0.3, 1500), 0.5), 0)), 0.52),
        "guard": (sequence((_string("A2", 0.16, 900), 0), (_drum(170, 0.1, 0.6), 0)), 0.32),
        "puff": (fade_edges(tone(84, 0.42, THROAT, 0.08, 0.25, glide=0.8), 0.05, 0.12), 0.26),
        "status": (sequence((tone(330, 0.2, REED, 0.02, 0.09, glide=-0.3), 0),
                            (tone(262, 0.24, REED, 0.02, 0.1, glide=-0.3), 0.12)), 0.2),
        "croak": (croak, 0.34),
        "bellow": (room(bellow), 0.4),
        # Fanfares: a strummed lyre over the frame drum
        "victory": (room(sequence((_strum("D4 F#4 A4 D5", 0.11, 1.0), 0), (_drum(82), 0),
                                  (_strum("D3 A3 D4 F#4 A4", 0.025, 1.8, 0.998), 0.52),
                                  (_drum(82), 0.52))), 0.36),
        "level_up": (room(sequence((_strum("G3 B3 D4 G4 B4", 0.09, 0.9), 0),
                                   (_strum("G3 D4 G4 B4 D5", 0.03, 2.0, 0.998), 0.55),
                                   (_drum(82), 0.55))), 0.36),
        "defeat": (room(_strum("A3 F3 E3", 0.42, 1.6, 0.998)), 0.38),
    }
    return {name: normalize(fade_edges(lowpass(samples, _CEILING)), volume)
            for name, (samples, volume) in sounds.items()}
