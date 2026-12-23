"""Game content read from ``assets/data``: items, enemies, quests, maps and scripts.

This is the one place that touches the data files. Items and enemies are
loaded once and shared, so treat the returned dicts as read-only.
"""

from __future__ import annotations

import functools
import json
import os

import settings as s


SECTION_MARGIN = 3      # tiles beside a section from where things still reach into it


class ContentError(Exception):
    """A data file is missing or is not valid JSON."""


def load_json(*parts: str) -> dict:
    """Read a JSON file below ``assets/data``, e.g. ``load_json("maps", "village.json")``."""
    path = os.path.join(s.DATA_DIR, *parts)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError as error:
        raise ContentError(f"Missing data file: {path}") from error
    except json.JSONDecodeError as error:
        raise ContentError(f"Invalid JSON in {path}: {error}") from error


@functools.cache
def items() -> dict[str, dict]:
    """Every item from items.json, keyed by id."""
    return {entry["id"]: entry for entry in load_json("items.json")["items"]}


@functools.cache
def enemies() -> dict[str, dict]:
    """Every enemy from enemies.json, keyed by id."""
    return {entry["id"]: entry for entry in load_json("enemies.json")["enemies"]}


@functools.cache
def quests() -> dict[str, dict]:
    """Every quest from quests.json, keyed by id."""
    return {entry["id"]: entry for entry in load_json("quests.json")["quests"]}


@functools.cache
def skills() -> dict[str, dict]:
    """Every combat skill from skills.json, keyed by id."""
    return {entry["id"]: entry for entry in load_json("skills.json")["skills"]}


@functools.cache
def combat_rules() -> dict[str, dict]:
    """The tables of combat.json: ``types``, ``statuses`` and ``levels``."""
    return load_json("combat.json")


@functools.cache
def starts() -> list[dict]:
    """The points of the story one can start from to try things out (see ``game/starts.py``)."""
    return load_json("starts.json")["starts"]


@functools.cache
def prologue() -> dict:
    """The verses before a new game (one per picture of the frieze), its music and soundscape."""
    return load_json("prologue.json")


def load_map(name: str) -> dict:
    """The map ``assets/data/maps/<name>.json``, complete if it is a section of another one.

    ``"section": {"of": <map>, "area": [x, y, w, h], "without": [ids]?}`` takes over the
    ground, paths, sea, objects and collisions of that part of the other map (not its people,
    doors or scripts). Everything the file adds is in its own coordinates, from the
    section's top-left corner.
    """
    data = load_json("maps", f"{name}.json")
    return _complete(data) if "section" in data else data


def _complete(data: dict) -> dict:
    """A section with everything it takes over from the map it is part of."""
    section = data["section"]
    whole = load_map(section["of"])
    left, top, width, height = section["area"]
    left_out = set(section.get("without", ()))

    def inside(thing: dict) -> bool:
        return (left - SECTION_MARGIN < thing["x"] + thing["w"] and thing["x"] < left + width
                and top - SECTION_MARGIN < thing["y"] + thing["h"] and thing["y"] < top + height
                and thing.get("id") not in left_out)

    taken: dict = {"width": width, "height": height}
    if "ground" in whole:
        taken["ground"] = [row[left:left + width] for row in whole["ground"][top:top + height]]
    for key in ("paths", "yards"):
        taken[key] = [{**way, "points": [[x - left, y - top] for x, y in way["points"]]}
                      for way in whole.get(key, [])] + data.get(key, [])
    sea = [_moved(water, left, top) for water in whole.get("sea", [])
           if inside(_bounds(water))] + data.get("sea", [])
    if sea:
        taken["sea"] = sea
    for key in ("objects", "collisions"):
        taken[key] = [{**thing, "x": thing["x"] - left, "y": thing["y"] - top}
                      for thing in whole.get(key, []) if inside(thing)] + data.get(key, [])
    return {**data, **taken}


def _bounds(water: dict) -> dict:
    """The rectangle around a piece of sea."""
    xs, ys = zip(*water["points"])
    return {"x": min(xs), "y": min(ys), "w": max(xs) - min(xs), "h": max(ys) - min(ys)}


def _moved(water: dict, left: float, top: float) -> dict:
    """A piece of sea, seen from the corner of a section."""
    return {**water, "points": [[x - left, y - top] for x, y in water["points"]],
            "rocks": [[x - left, y - top, half] for x, y, half in water.get("rocks", ())]}


def map_names() -> list[str]:
    """Every map there is."""
    files = os.listdir(os.path.join(s.DATA_DIR, "maps"))
    return sorted(name.removesuffix(".json") for name in files if name.endswith(".json"))


def has_map(name: str) -> bool:
    """Whether the map exists (an old save may name one that was renamed)."""
    return os.path.isfile(os.path.join(s.DATA_DIR, "maps", f"{name}.json"))


def load_script(script_id: str) -> dict:
    """The data (text, ids, positions) for a map script."""
    return load_json("scripts", f"{script_id}.json")
