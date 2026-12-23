"""What a fighter can do on a turn, as data.

The player's attack, every skill, every item and every enemy move is one
``Action`` with the same JSON fields, so ``Battle`` needs a single routine
to carry any of them out.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields

HIT_CHANCE = 0.95


@dataclass(frozen=True)
class Action:
    """One thing to do on a turn. Fields left out of the JSON do nothing.

    Attributes:
        text: the message shown when it is used.
        power: damage as a multiple of the attack stat (0 = no hit at all).
        hits: number of separate hits.
        accuracy: chance of each hit (and of ``inflict`` for a pure status move).
        damage_type: attack type for the advantage chart; None is neutral.
        heal: HP restored to the user.
        guard: divide the next attack taken by this.
        inflict: {status id: chance} on the target.
        gain: {status id: chance} on the user.
        cure: status ids removed from the user.
        cost: Menos it takes (skills).
        first: goes before everything else, whatever the speeds.
        sound: effect played as it starts.
        motion: how it looks, one of ``MOTIONS`` in ``ui/battle_motions.py``; without it, what
            the action does decides.
    """

    text: str = ""
    power: float = 0.0
    hits: int = 1
    accuracy: float = HIT_CHANCE
    damage_type: str | None = None
    heal: int = 0
    guard: int = 0
    inflict: dict[str, float] = field(default_factory=dict)
    gain: dict[str, float] = field(default_factory=dict)
    cure: tuple[str, ...] = ()
    cost: int = 0
    first: bool = False
    sound: str | None = None
    motion: str | None = None

    @classmethod
    def from_data(cls, data: dict, **overrides) -> Action:
        """Build one from a JSON entry; keys that aren't fields (id, name...) are skipped."""
        known = {f.name for f in fields(cls)}
        return cls(**{key: value for key, value in {**data, **overrides}.items() if key in known})


@dataclass(frozen=True)
class Move(Action):
    """An enemy's action, with when and how often it is picked.

    ``when`` can hold ``from_turn``, ``until_turn``, ``hp_below`` and
    ``hp_above`` (shares of max HP); all of them must be true. After use the
    move rests for ``cooldown`` turns.
    """

    weight: float = 1.0
    cooldown: int = 0
    when: dict[str, float] = field(default_factory=dict)

    CONDITIONS = ("from_turn", "until_turn", "hp_below", "hp_above")

    def available(self, turn: int, hp_share: float) -> bool:
        return (turn >= self.when.get("from_turn", 0)
                and turn <= self.when.get("until_turn", turn)
                and hp_share < self.when.get("hp_below", 2)
                and hp_share > self.when.get("hp_above", -1))
