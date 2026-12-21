"""Plays the game's sound: short effects, one music track and the soundscape of the place.

The sounds themselves are computed in ``systems.sound``. Effects are rendered at startup.
Tracks and soundscapes take longer, so a background thread renders them and ``update``
turns them into playable sounds on the main thread; one asked for before it is ready starts
as soon as it is.

If no audio device is available, everything here quietly does nothing.
"""

from __future__ import annotations

import threading

import pygame

import settings as s
from systems.sound import music, soundscapes, synth
from systems.sound.effects import effects

TRACK_NAMES = tuple(music.TRACKS)
SOUNDSCAPE_NAMES = tuple(soundscapes.SOUNDSCAPES)


def open_mixer() -> None:
    """Ask for exactly the format we render (before ``pygame.init``); SDL converts if needed."""
    pygame.mixer.pre_init(s.AUDIO_RATE, -16, 1, s.AUDIO_BUFFER, allowedchanges=0)


class _Loop:
    """A reserved channel with one looping sound at a time, faded when it changes."""

    def __init__(self, channel: int, fade_ms: int) -> None:
        self._channel = pygame.mixer.Channel(channel)
        self._fade_ms = fade_ms
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._wanted: str | None = None
        self._playing: str | None = None

    def add(self, name: str, sound: pygame.mixer.Sound) -> None:
        self._sounds[name] = sound

    def want(self, name: str | None, fade_ms: int | None = None) -> None:
        """Loop ``name`` from now on (None: silence), once it is ready."""
        if name == self._wanted:
            return
        self._wanted = name
        if self._playing:
            self._channel.fadeout(self._fade_ms // 2 if fade_ms is None else fade_ms)
            self._playing = None

    def update(self, volume: float) -> None:
        if self._wanted != self._playing and self._wanted in self._sounds:
            self._channel.play(self._sounds[self._wanted], loops=-1, fade_ms=self._fade_ms)
            self._playing = self._wanted
        self._channel.set_volume(volume)


class Audio:
    """All game sound: ``play`` for effects, ``play_music`` and ``play_soundscape`` for loops."""

    MUSIC_FADE_MS = 1200
    SOUNDSCAPE_FADE_MS = 1600
    MUSIC_CHANNEL, SOUNDSCAPE_CHANNEL = 0, 1

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled and pygame.mixer.get_init() is not None
        self.muted = False
        self._music_level = 1.0     # the player's volume settings, 0–1
        self._effects_level = 1.0
        self._effects: dict[str, pygame.mixer.Sound] = {}
        self._rendered: list[tuple[_Loop, str, bytes]] = []
        if not self.enabled:
            return
        try:
            pygame.mixer.set_reserved(2)
            self._music = _Loop(self.MUSIC_CHANNEL, self.MUSIC_FADE_MS)
            self._soundscape = _Loop(self.SOUNDSCAPE_CHANNEL, self.SOUNDSCAPE_FADE_MS)
            for name, samples in effects().items():
                self._effects[name] = pygame.mixer.Sound(buffer=synth.to_bytes(samples))
        except pygame.error:
            self.enabled = False
            return
        threading.Thread(target=self._render_loops, daemon=True).start()

    def _render_loops(self) -> None:
        """Background thread: compute every loop (raw bytes only, no pygame calls).

        What the title screen needs comes first.
        """
        for name in sorted(TRACK_NAMES, key=lambda name: name != "title"):
            self._rendered.append((self._music, name, music.render(name)))
            if name == "title":
                self._rendered.append((self._soundscape, "sea", soundscapes.render("sea")))
        for name in SOUNDSCAPE_NAMES:
            if name != "sea":
                self._rendered.append((self._soundscape, name, soundscapes.render(name)))

    def update(self) -> None:
        """Main thread, once per frame: adopt rendered loops, start the wanted ones."""
        if not self.enabled:
            return
        if self._rendered:
            loop, name, samples = self._rendered.pop(0)
            loop.add(name, pygame.mixer.Sound(buffer=samples))
        audible = not self.muted
        self._music.update(s.MUSIC_VOLUME * self._music_level * audible)
        self._soundscape.update(s.SOUNDSCAPE_VOLUME * self._effects_level * audible)

    def play(self, name: str, volume: float = 1.0) -> None:
        """Play a sound effect by name."""
        if not self.enabled or self.muted or name not in self._effects:
            return
        sound = self._effects[name]
        sound.set_volume(s.SFX_VOLUME * self._effects_level * volume)
        sound.play()

    def play_music(self, name: str | None) -> None:
        """Switch to a looping track (None stops the music)."""
        if self.enabled:
            self._music.want(name)

    def stop_music(self, fade_ms: int = 600) -> None:
        if self.enabled:
            self._music.want(None, fade_ms)

    def play_soundscape(self, name: str | None) -> None:
        """Switch to the background sounds of a place (None: silence)."""
        if self.enabled:
            self._soundscape.want(name)

    def toggle_mute(self) -> None:
        self.muted = not self.muted

    def set_levels(self, music_level: float, effects_level: float) -> None:
        """The player's volume settings, each 0–1 on top of the game's own mix."""
        self._music_level, self._effects_level = music_level, effects_level
