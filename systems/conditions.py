"""Story conditions: small JSON expressions checked against the session.

Used wherever data decides something by story progress (NPC dialogue, map
triggers, warps, script branches)::

    {"flag": "met_theron"}                    the flag is set (truthy)
    {"flag": "frogs_beaten", "at_least": 3}   compare a number
    {"flag": "helped_first", "equals": "niko"}
    {"has_item": "olive_branch"}              carried, optionally "count": n
    {"not": {...}}  {"all": [...]}  {"any": [...]}

No condition (``None`` or ``{}``) is always true.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from game.session import GameSession

_OPTIONS = {"flag": {"equals", "at_least"}, "has_item": {"count"},
            "not": set(), "all": set(), "any": set()}


class ConditionError(ValueError):
    """A condition in a data file is not written correctly."""


def _kind(condition: dict) -> str:
    """The one key that says what is checked; raises on anything unknown."""
    if not isinstance(condition, dict):
        raise ConditionError(f"A condition must be an object, not {condition!r}")
    kinds = condition.keys() & _OPTIONS.keys()
    if len(kinds) != 1:
        raise ConditionError(f"A condition needs exactly one of {sorted(_OPTIONS)}: {condition}")
    kind = kinds.pop()
    unknown = condition.keys() - {kind} - _OPTIONS[kind]
    if unknown:
        raise ConditionError(f"Unknown keys {sorted(unknown)} in condition {condition}")
    return kind


def check(condition: dict | None, session: GameSession) -> bool:
    """Whether the condition holds for this playthrough."""
    if not condition:
        return True
    kind = _kind(condition)
    value = condition[kind]
    if kind == "not":
        return not check(value, session)
    if kind == "all":
        return all(check(part, session) for part in value)
    if kind == "any":
        return any(check(part, session) for part in value)
    if kind == "has_item":
        return session.player.inventory.count(value) >= condition.get("count", 1)
    current = session.get_flag(value)
    if "equals" in condition:
        return current == condition["equals"]
    if "at_least" in condition:
        return current >= condition["at_least"]
    return bool(current)


def validate(condition: dict | None) -> set[str]:
    """Raise ``ConditionError`` if malformed; returns the item ids it mentions."""
    if not condition:
        return set()
    kind = _kind(condition)
    if kind == "not":
        return validate(condition[kind])
    if kind in ("all", "any"):
        return set().union(*(validate(part) for part in condition[kind]))
    return {condition[kind]} if kind == "has_item" else set()
