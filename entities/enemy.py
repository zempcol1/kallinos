"""Enemy entity for combat."""

from __future__ import annotations

from systems.actions import Move


class Enemy:
    """An enemy combatant, built from one entry of enemies.json.

    ``moves`` is what it can do on its turn (an entry without any just hits).
    Bosses add ``phases``: from the first one on, dropping below a phase's
    ``hp_below`` share of max HP switches to its moves, stats and sprite.
    """

    DEFAULT_SPEED = 4
    CRIT_CHANCE = 0.05
    _PHASE_STATS = ("attack", "defense", "speed", "crit_chance", "type")

    def __init__(self, data: dict) -> None:
        self.id: str = data["id"]
        self.name: str = data["name"]
        self.description: str = data.get("description", "")
        self.type: str = data.get("type", "beast")
        self.max_hp: int = data["hp"]
        self.hp: int = data["hp"]
        self.attack: int = data["attack"]
        self.defense: int = data["defense"]
        self.speed: int = data.get("speed", self.DEFAULT_SPEED)
        self.crit_chance: float = data.get("crit_chance", self.CRIT_CHANCE)
        self.defeat_text: str = data.get("defeat_text", f"{self.name} is defeated!")
        self.sprite: str = data.get("sprite", self.id)
        self.place: str | None = data.get("place")      # where it fights, if not where the map says

        # Rewards
        self.xp_reward: int = data.get("xp_reward", 0)
        self.drachma: tuple[int, int] = tuple(data.get("drachma", (0, 0)))   # lowest, highest
        self.loot: list[dict] = data.get("loot", [])                         # {item, chance}

        self.moves = self._moves_from(data)
        self._phases: list[dict] = sorted(data.get("phases", []), key=lambda p: -p["hp_below"])
        # All it may look like in a fight, to be painted ahead
        self.sprites = [self.sprite, *(p["sprite"] for p in self._phases if "sprite" in p)]

    def _moves_from(self, data: dict) -> list[Move]:
        moves = data.get("moves") or [{"power": 1}]
        return [Move.from_data({"text": f"{self.name} attacks!", **move}) for move in moves]

    @property
    def attack_power(self) -> int:
        return self.attack

    @property
    def defense_power(self) -> int:
        return self.defense

    def next_phase(self) -> dict | None:
        """Enter the next phase if HP has dropped far enough; returns its data."""
        if not self._phases or self.hp <= 0 or self.hp >= self.max_hp * self._phases[0]["hp_below"]:
            return None
        phase = self._phases.pop(0)
        for stat in self._PHASE_STATS:
            if stat in phase:
                setattr(self, stat, phase[stat])
        self.sprite = phase.get("sprite", self.sprite)
        if "moves" in phase:
            self.moves = self._moves_from(phase)
        return phase
