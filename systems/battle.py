"""Combat rules, free of pygame: turns, damage, statuses, enemy moves, rewards.

``states/combat.py`` is the screen. It asks a ``Battle`` to play a round
(``attack``, ``use_skill``, ``defend``, ``use_item``, ``flee``...) and gets back
a list of ``Event``s, which it shows one after the other. The rules apply at
once; every event carries a snapshot of both sides at its moment, so the
screen never has to look at (or guess) the live state while playing back.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from systems import content, progression
from systems.actions import Action

if TYPE_CHECKING:
    from entities.enemy import Enemy
    from entities.player import Player
    from systems.actions import Move
    from systems.progression import LevelUp, XpBar

PLAYER = "player"
ENEMY = "enemy"


@dataclass(frozen=True)
class View:
    """What the screen shows of one side."""

    hp: int
    statuses: tuple[tuple[str, int], ...]    # (status id, turns left)
    menos: int
    sprite: str | None                       # enemies: which sprite (phases can change it)
    guarded: bool = False                    # the next attack will do less


@dataclass(frozen=True)
class Event:
    """One thing that happened. ``side`` is whom it happened to (or who acts).

    Kinds: ``act`` (a move starts), ``hit``, ``miss``, ``heal``, ``guard``,
    ``status`` (gained), ``tick`` (a status hurts or stops its owner),
    ``status_end``, ``phase`` (a boss changes), ``flee`` (``amount`` 1: got away).
    """

    kind: str
    side: str
    views: dict[str, View]
    text: str = ""
    amount: int = 0
    crit: bool = False
    status: str | None = None
    action: Action | None = None # act: what is being done
    sound: str | None = None


@dataclass(frozen=True)
class Reward:
    """What winning brings."""

    xp: int
    drachma: int = 0
    items: list[str] = field(default_factory=list)
    level_ups: list[LevelUp] = field(default_factory=list)
    xp_bars: list[XpBar] = field(default_factory=list)      # how the XP fills the bar


class _Fighter:
    """One side during the fight: the player or enemy plus what lasts only until its end."""

    def __init__(self, side: str, body: Player | Enemy) -> None:
        self.side = side
        self.body = body
        self.statuses: dict[str, int] = {}      # status id -> turns left
        self.guard = 0                          # divides the next attack taken

    def _scaled(self, value: float, stat: str) -> float:
        """A stat with the factors of every active status applied."""
        table = content.combat_rules()["statuses"]
        for status in self.statuses:
            value *= table[status].get(stat, 1)
        return value

    @property
    def attack(self) -> float:
        return self._scaled(self.body.attack_power, "attack")

    @property
    def defense(self) -> float:
        return self._scaled(self.body.defense_power, "defense")

    @property
    def speed(self) -> float:
        return self._scaled(self.body.speed, "speed")

    @property
    def stunned(self) -> bool:
        table = content.combat_rules()["statuses"]
        return any(table[status].get("skip_turn") for status in self.statuses)

    @property
    def down(self) -> bool:
        return self.body.hp <= 0


class Battle:
    """One fight between the player and an enemy.

    ``rng`` can be a seeded ``random.Random`` (or a stub with fixed dice) for tests.
    """

    MIN_DAMAGE = 1
    PLAYER_VARIANCE = (-1, 2)   # random spread added to the player's hits
    ENEMY_VARIANCE = (-1, 1)
    CRIT_FACTOR = 1.5
    GUARD_DIVISOR = 2           # defending halves the next attack taken
    FLEE_CHANCE = 0.5
    FLEE_PER_SPEED = 0.05       # each point of speed over the enemy's helps
    FLEE_RANGE = (0.2, 0.95)
    MENOS_PER_HIT = 2           # gained when a plain attack lands
    MENOS_PER_WOUND = 2         # gained when the enemy's attack lands
    ITEM_MOTION = "eat"         # how an item is used that names no motion of its own

    def __init__(self, player: Player, enemy: Enemy, can_flee: bool = True,
                 rng: random.Random | None = None) -> None:
        self.player = player
        self.enemy = enemy
        self.can_flee = can_flee
        self.menos = 0
        self.turn = 0                            # rounds started
        self.fled = False
        self._rng = rng or random
        self._sides = {PLAYER: _Fighter(PLAYER, player), ENEMY: _Fighter(ENEMY, enemy)}
        self._events: list[Event] = []
        self._resting: dict[int, int] = {}       # id of an enemy move -> turn it is back

    # ── State ────────────────────────────────────────────────────────────────

    @property
    def won(self) -> bool:
        return self.enemy.hp <= 0 < self.player.hp

    @property
    def lost(self) -> bool:
        return self.player.hp <= 0

    @property
    def over(self) -> bool:
        return self.won or self.lost or self.fled

    @property
    def player_stunned(self) -> bool:
        """The player can't choose this round: call ``wait`` instead."""
        return self._sides[PLAYER].stunned

    def views(self) -> dict[str, View]:
        """Both sides as they are right now."""
        return {side: View(fighter.body.hp, tuple(fighter.statuses.items()),
                           self.menos if side == PLAYER else 0,
                           self.enemy.sprite if side == ENEMY else None,
                           fighter.guard > 0)
                for side, fighter in self._sides.items()}

    def can_afford(self, skill: dict) -> bool:
        return self.menos >= skill.get("cost", 0)

    # ── The player's choices: each plays one whole round ─────────────────────

    def attack(self) -> list[Event]:
        """Strike with the equipped weapon (or bare fists)."""
        weapon = self.player.inventory.weapon or {}
        means = f"the {weapon['name']}" if weapon else "your bare fists"
        action = Action(text=f"You strike with {means}!", power=1,
                        damage_type=weapon.get("damage_type"), motion=weapon.get("motion"))
        return self._round(action, builds_menos=True)

    def defend(self) -> list[Event]:
        """Brace: the enemy's next attack does half damage."""
        return self._round(Action(text="You brace yourself!", guard=self.GUARD_DIVISOR,
                                  first=True))

    def use_skill(self, skill: dict) -> list[Event]:
        """Use a skill from skills.json, paid for with Menos."""
        if not self.can_afford(skill):
            raise ValueError(f"Not enough Menos for {skill['id']!r}")
        return self._round(Action.from_data(skill))

    def use_item(self, item: dict) -> list[Event]:
        """Consume one of ``item`` from the player's inventory."""
        self.player.inventory.remove_item(item["id"])
        text = item.get("use_text", f"You use the {item['name']}.")
        return self._round(Action.from_data({"motion": self.ITEM_MOTION, **item}, text=text,
                                            first=True))

    def flee(self) -> list[Event]:
        """Try to get away; on a failure the enemy gets its turn."""
        if not self.can_flee:
            raise ValueError("This fight can't be fled")
        return self._round(None)

    def wait(self) -> list[Event]:
        """A round in which the player does nothing (stunned)."""
        return self._round(Action())

    # ── A round ──────────────────────────────────────────────────────────────

    def _round(self, action: Action | None, builds_menos: bool = False) -> list[Event]:
        """Both sides act, the faster one first. ``action`` None is an attempt to flee."""
        self._events = []
        self.turn += 1
        you, foe = self._sides[PLAYER], self._sides[ENEMY]

        def player_turn() -> None:
            if action is None:
                self._try_flee()
            else:
                self._perform(you, foe, action, builds_menos)

        def enemy_turn() -> None:
            self._perform(foe, you, self._choose_move())

        order = [(you, player_turn), (foe, enemy_turn)]
        if not (action and action.first) and foe.speed > you.speed:
            order.reverse()
        for fighter, take_turn in order:
            if self.over:
                break
            self._take_turn(fighter, take_turn)
        return self._events

    def _take_turn(self, fighter: _Fighter, act: Callable[[], None]) -> None:
        """Act (unless stunned), then let the statuses that were active tick."""
        fighter.guard = 0       # an unused guard is dropped when moving again
        active = list(fighter.statuses)
        if not fighter.stunned:
            act()
        for status in active:
            if self.over:
                return
            self._tick(fighter, status)

    def _choose_move(self) -> Move:
        hp_share = self.enemy.hp / self.enemy.max_hp
        moves = self.enemy.moves
        ready = [move for move in moves if self._resting.get(id(move), 0) <= self.turn
                 and move.available(self.turn, hp_share)] or moves[:1]
        roll = self._rng.random() * sum(move.weight for move in ready)
        chosen = ready[-1]
        for move in ready:
            roll -= move.weight
            if roll < 0:
                chosen = move
                break
        self._resting[id(chosen)] = self.turn + chosen.cooldown + 1
        return chosen

    def _try_flee(self) -> None:
        lead = self._sides[PLAYER].speed - self._sides[ENEMY].speed
        low, high = self.FLEE_RANGE
        chance = max(low, min(high, self.FLEE_CHANCE + lead * self.FLEE_PER_SPEED))
        self.fled = self._rng.random() < chance
        self._emit("flee", PLAYER, "You get away!" if self.fled else "Couldn't escape!",
                   amount=int(self.fled))

    # ── Carrying out an action ───────────────────────────────────────────────

    def _perform(self, user: _Fighter, target: _Fighter, action: Action,
                 builds_menos: bool = False) -> None:
        if user.side == PLAYER:
            self.menos -= action.cost       # paid here: a stun before the turn costs nothing
        if action.text:
            self._emit("act", user.side, action.text, action=action, sound=action.sound)
        if action.power:
            self._strike(user, target, action, builds_menos)
            if user.down or target.down:
                return
        elif action.inflict:
            self._inflict(target, action.inflict)
        if action.heal:
            healed = min(action.heal, user.body.max_hp - user.body.hp)
            user.body.hp += healed
            self._emit("heal", user.side, amount=healed)
        if action.guard:
            user.guard = action.guard
            self._emit("guard", user.side)
        for status in action.cure:
            if user.statuses.pop(status, None):
                self._emit_status("status_end", user, status, "end")
        self._inflict(user, action.gain)

    def _strike(self, user: _Fighter, target: _Fighter, action: Action,
                builds_menos: bool) -> None:
        """All hits of an attack, then its statuses if anything landed."""
        landed = False
        for _ in range(action.hits):
            if self._rng.random() >= action.accuracy:
                self._emit("miss", target.side)
                continue
            landed = True
            crit = self._rng.random() < user.body.crit_chance
            damage = self._damage(user, target, action, crit)
            target.body.hp = max(0, target.body.hp - damage)
            if target.side == PLAYER:
                self._gain_menos(self.MENOS_PER_WOUND)
            elif builds_menos:
                self._gain_menos(self.MENOS_PER_HIT)
            self._emit("hit", target.side, amount=damage, crit=crit)
            if target.down:
                return
        target.guard = 0
        self._check_phase()
        if landed:
            self._inflict(target, action.inflict)

    def _damage(self, user: _Fighter, target: _Fighter, action: Action, crit: bool) -> int:
        chart = content.combat_rules()["types"].get(action.damage_type, {})
        raw = (user.attack * action.power - target.defense) * chart.get(target.body.type, 1)
        if crit:
            raw *= self.CRIT_FACTOR
        if target.guard:
            raw //= target.guard
        spread = self.PLAYER_VARIANCE if user.side == PLAYER else self.ENEMY_VARIANCE
        return max(self.MIN_DAMAGE, round(raw) + self._rng.randint(*spread))

    def _gain_menos(self, amount: int) -> None:
        self.menos = min(self.player.max_menos, self.menos + amount)

    def _check_phase(self) -> None:
        """Bosses: move on when HP has dropped below the next phase's mark."""
        while phase := self.enemy.next_phase():
            self._resting.clear()       # its moves are new
            self._emit("phase", ENEMY, phase.get("text", ""), sound=phase.get("sound"))

    # ── Statuses ─────────────────────────────────────────────────────────────

    def _inflict(self, target: _Fighter, chances: dict[str, float]) -> None:
        for status, chance in chances.items():
            if self._rng.random() < chance:
                target.statuses[status] = content.combat_rules()["statuses"][status]["turns"]
                self._emit_status("status", target, status, "start")

    def _tick(self, fighter: _Fighter, status: str) -> None:
        """End of the owner's turn: the status does its harm and runs down."""
        data = content.combat_rules()["statuses"][status]
        if status not in fighter.statuses:
            return      # cured during the turn
        fighter.statuses[status] -= 1
        ended = fighter.statuses[status] <= 0
        if ended:
            del fighter.statuses[status]
        damage = 0
        if "damage" in data:
            damage = min(fighter.body.hp, max(self.MIN_DAMAGE,
                                              round(fighter.body.max_hp * data["damage"])))
            fighter.body.hp -= damage
        if damage or data.get("skip_turn"):
            self._emit_status("tick", fighter, status, "tick", amount=damage)
        if fighter.side == ENEMY:
            self._check_phase()
        if ended and not fighter.down and "end" in data:
            self._emit_status("status_end", fighter, status, "end")

    def _emit_status(self, kind: str, fighter: _Fighter, status: str, key: str,
                     amount: int = 0) -> None:
        """A status event with its [about you, about the enemy] text from combat.json."""
        texts = content.combat_rules()["statuses"][status].get(key, ("", ""))
        text = texts[fighter.side == ENEMY].format(name=self.enemy.name)
        self._emit(kind, fighter.side, text, amount=amount, status=status)

    def _emit(self, kind: str, side: str, text: str = "", **details) -> None:
        self._events.append(Event(kind, side, self.views(), text, **details))

    # ── Afterwards ───────────────────────────────────────────────────────────

    def claim_reward(self) -> Reward:
        """Give the player everything the win brings: XP (and levels), drachma, loot."""
        drachma = self._rng.randint(*self.enemy.drachma) if any(self.enemy.drachma) else 0
        items = [drop["item"] for drop in self.enemy.loot
                 if self._rng.random() < drop.get("chance", 1)]
        self.player.drachma += drachma
        for item_id in items:
            self.player.inventory.add_item(item_id)
        xp = self.enemy.xp_reward
        bars = progression.xp_bars(self.player, xp)
        return Reward(xp, drachma, items, progression.gain_xp(self.player, xp), bars)
