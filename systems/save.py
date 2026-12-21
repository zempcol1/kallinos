"""Save files: three slots plus an auto-save, as JSON in the user's own folder.

A file is an envelope around ``GameSession.to_dict()``::

    {"version": 1, "saved_at": <unix time>, "place": "Village of Kyrillos",
     "session": {...}}

Files are written to a temporary name and then moved into place, so a crash
can't leave half a save. Damaged files, and files from a newer game, are
reported by ``SaveSlot.status`` instead of raising. When the format changes
in a way ``GameSession.from_dict`` can't absorb, raise ``VERSION`` and
upgrade older files in ``read``.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field

import settings as s
from systems.sprites import DIRECTIONS

VERSION = 1
AUTO = "auto"
MANUAL_SLOTS = ("slot1", "slot2", "slot3")
ALL_SLOTS = (AUTO, *MANUAL_SLOTS)

EMPTY, OK, DAMAGED, NEWER = "empty", "ok", "damaged", "newer"


@dataclass(frozen=True)
class SaveSlot:
    """One slot as found on disk; ``session`` is only filled when ``status`` is OK."""

    slot: str
    status: str = EMPTY
    saved_at: float = 0.0
    place: str = ""
    session: dict = field(default_factory=dict)

    @property
    def loadable(self) -> bool:
        return self.status == OK


# ── User files ───────────────────────────────────────────────────────────────

def read_json(name: str) -> dict | None:
    """A JSON object from the user's folder; None if it isn't there.

    Raises:
        ValueError: the file can't be read as a JSON object.
    """
    try:
        with open(os.path.join(s.SAVE_DIR, f"{name}.json"), encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return None
    except OSError as error:
        raise ValueError(f"Can't read {name}: {error}") from error
    if not isinstance(data, dict):
        raise ValueError(f"{name} is not a JSON object")
    return data


def write_json(name: str, data: dict) -> bool:
    """Write a JSON file to the user's folder in one step; False if the disk refuses."""
    path = os.path.join(s.SAVE_DIR, f"{name}.json")
    try:
        os.makedirs(s.SAVE_DIR, exist_ok=True)
        with open(f"{path}.tmp", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(f"{path}.tmp", path)
    except OSError:
        return False
    return True


# ── Slots ────────────────────────────────────────────────────────────────────

def write(slot: str, session: dict, place: str) -> bool:
    """Save a ``GameSession.to_dict()``; False if it could not be written."""
    return write_json(slot, {"version": VERSION, "saved_at": time.time(), "place": place,
                             "session": session})


def _check(saved_at: float, session: object) -> None:
    """Raise if a save can't be right: what is there must have the right shape.

    Keys that are missing are fine (older saves); ``GameSession.from_dict``
    fills them in.
    """
    def expect(data: object, shape: dict[str, type | tuple]) -> None:
        if not isinstance(data, dict):
            raise ValueError(f"expected an object, not {data!r}")
        for key, kind in shape.items():
            if key in data and not isinstance(data[key], kind):
                raise ValueError(f"{key} can't be {data[key]!r}")

    number = (int, float)
    expect(session, {"stats": dict, "inventory": dict, "flags": dict, "play_time": number,
                     "map": str, "spawn": (str, type(None)), "position": list})
    expect(session.get("inventory", {}), {"items": dict, "equipped": dict})
    if "position" in session:
        x, y, facing = session["position"]
        if not (isinstance(x, number) and isinstance(y, number) and facing in DIRECTIONS):
            raise ValueError(f"nobody can stand at {session['position']}")
    time.localtime(saved_at)        # raises for impossible dates


def read(slot: str) -> SaveSlot:
    try:
        data = read_json(slot)
        if data is None:
            return SaveSlot(slot)
        if int(data["version"]) > VERSION:
            return SaveSlot(slot, NEWER)
        saved_at, session = float(data["saved_at"]), data["session"]
        _check(saved_at, session)
        return SaveSlot(slot, OK, saved_at, str(data.get("place", "")), session)
    except (KeyError, TypeError, ValueError, OverflowError, OSError):
        return SaveSlot(slot, DAMAGED)


def newest() -> SaveSlot | None:
    """The most recent save that can be loaded, for "Continue"."""
    saves = [save for save in map(read, ALL_SLOTS) if save.loadable]
    return max(saves, key=lambda save: save.saved_at, default=None)
