"""The player's own settings (volume, text speed, portraits), kept across playthroughs."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields

import settings as s
from systems import save

FILE = "preferences"
VOLUME_STEPS = 10
TEXT_SPEEDS = {"Slow": 0.5, "Normal": 1.0, "Fast": 2.0, "Instant": 1000.0}
PORTRAIT_STYLES = ("Greek vase", "Picture book")        # drawn by ui/portraits.py


@dataclass
class Preferences:
    """Volumes go from 0 to ``VOLUME_STEPS``; full is the mix set in settings.py."""

    music: int = VOLUME_STEPS
    effects: int = VOLUME_STEPS
    text_speed: str = "Normal"
    portraits: str = PORTRAIT_STYLES[0]

    @property
    def text_cps(self) -> float:
        """Dialogue typewriter speed in characters per second."""
        return s.TEXT_SPEED_CPS * TEXT_SPEEDS[self.text_speed]

    @classmethod
    def load(cls) -> Preferences:
        """The stored preferences; anything missing or unreadable is the default."""
        prefs = cls()
        try:
            data = save.read_json(FILE) or {}
        except ValueError:
            return prefs
        for spec in fields(cls):
            value = data.get(spec.name)
            if type(value) is type(spec.default):
                setattr(prefs, spec.name, value)
        prefs.music = max(0, min(VOLUME_STEPS, prefs.music))
        prefs.effects = max(0, min(VOLUME_STEPS, prefs.effects))
        if prefs.text_speed not in TEXT_SPEEDS:
            prefs.text_speed = cls.text_speed
        if prefs.portraits not in PORTRAIT_STYLES:
            prefs.portraits = cls.portraits
        return prefs

    def store(self) -> bool:
        return save.write_json(FILE, asdict(self))
