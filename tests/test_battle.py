"""Combat rules (systems/battle.py), without the combat screen."""

from __future__ import annotations

import pytest

from entities.enemy import Enemy
from entities.player import Player
from systems import content, progression
from systems.actions import Action, Move
from systems.battle import ENEMY, PLAYER, Battle


class FixedRng:
    """Always rolls the same: ``roll`` for damage spread, ``chance`` for 0–1 rolls.

    The default 0.5 hits, does not crit and picks the middle of the move list.
    """

    def __init__(self, roll: int = 0, chance: float = 0.5) -> None:
        self.roll = roll
        self.chance = chance

    def randint(self, low: int, high: int) -> int:
        return max(low, min(high, self.roll))

    def random(self) -> float:
        return self.chance


def make_battle(roll: int = 0, chance: float = 0.5, can_flee: bool = True, **enemy) -> Battle:
    stats = {"id": "dummy", "name": "Dummy", "hp": 20, "attack": 5, "defense": 1,
             "xp_reward": 7, **enemy}
    return Battle(Player(0, 0), Enemy(stats), can_flee, FixedRng(roll, chance))


def skill(**data) -> dict:
    return {"id": "test", "name": "Test", "cost": 0, **data}


def damage_to(side: str, events) -> list[int]:
    return [event.amount for event in events if event.kind == "hit" and event.side == side]


def kinds(events) -> list[tuple[str, str]]:
    return [(event.kind, event.side) for event in events]


# ── Plain attacks ────────────────────────────────────────────────────────────

def test_a_round_is_both_sides_acting_in_order():
    battle = make_battle()
    events = battle.attack()
    assert kinds(events) == [("act", PLAYER), ("hit", ENEMY), ("act", ENEMY), ("hit", PLAYER)]
    assert damage_to(ENEMY, events) == [battle.player.attack - battle.enemy.defense]
    assert battle.enemy.hp == 20 - 2 and battle.player.hp == 35 - 4


def test_events_carry_the_state_of_their_moment():
    events = make_battle().attack()
    assert [event.views[ENEMY].hp for event in events] == [20, 18, 18, 18]
    assert [event.views[PLAYER].hp for event in events] == [35, 35, 35, 31]


def test_weapon_adds_its_attack_bonus():
    battle = make_battle()
    battle.player.inventory.add_item("olive_branch")
    battle.player.inventory.equip("olive_branch")
    assert damage_to(ENEMY, battle.attack()) == [3 + 2 - 1]


def test_damage_spread_stays_in_range():
    high, low = make_battle(roll=99).attack(), make_battle(roll=-99).attack()
    assert damage_to(ENEMY, high) == [2 + Battle.PLAYER_VARIANCE[1]]
    assert damage_to(ENEMY, low) == [2 + Battle.PLAYER_VARIANCE[0]]
    assert damage_to(PLAYER, high) == [4 + Battle.ENEMY_VARIANCE[1]]


def test_a_hit_always_does_at_least_one_damage():
    events = make_battle(roll=-99, defense=50, attack=0).attack()
    assert damage_to(ENEMY, events) == damage_to(PLAYER, events) == [Battle.MIN_DAMAGE]


def test_hp_never_drops_below_zero_and_the_fallen_do_not_act():
    battle = make_battle(hp=1)
    events = battle.attack()
    assert battle.enemy.hp == 0
    assert battle.won and battle.over and not battle.lost
    assert battle.player.hp == battle.player.max_hp and events[-1].kind == "hit"


def test_critical_hits_and_misses():
    lucky = make_battle(chance=0.0).attack()        # rolls under every chance
    assert [event.crit for event in lucky if event.kind == "hit"] == [True, True]
    assert damage_to(ENEMY, lucky) == [3]           # 2 * 1.5
    unlucky = make_battle(chance=0.99).attack()
    assert [event.kind for event in unlucky] == ["act", "miss", "act", "miss"]


def test_the_faster_side_goes_first():
    assert make_battle(speed=99).attack()[0].side == ENEMY
    assert make_battle(speed=99).defend()[0].side == PLAYER     # bracing always comes first
    slowed = make_battle(speed=9)
    slowed._sides[ENEMY].statuses["slow"] = 3
    assert slowed.attack()[0].side == PLAYER


def test_defending_halves_only_the_next_attack():
    battle = make_battle()          # enemy hits for 5 - 1 = 4
    assert damage_to(PLAYER, battle.defend()) == [2]
    assert damage_to(PLAYER, battle.attack()) == [4]


# ── Menos and skills ─────────────────────────────────────────────────────────

def test_menos_builds_up_and_pays_for_skills():
    battle = make_battle(hp=99)
    assert not battle.can_afford(skill(cost=4))
    with pytest.raises(ValueError):
        battle.use_skill(skill(cost=4))
    battle.attack()
    assert battle.menos == Battle.MENOS_PER_HIT + Battle.MENOS_PER_WOUND
    battle.use_skill(skill(cost=4, power=1))
    assert battle.menos == Battle.MENOS_PER_WOUND       # paid; skills build none themselves
    for _ in range(5):
        battle.player.hp = 35
        battle.attack()
    assert battle.menos == battle.player.max_menos


def test_skill_power_hits_guard_and_heal():
    assert damage_to(ENEMY, make_battle().use_skill(skill(power=2))) == [3 * 2 - 1]
    assert damage_to(ENEMY, make_battle().use_skill(skill(power=1, hits=3))) == [2, 2, 2]
    battle = make_battle()
    battle.player.hp = 10
    events = battle.use_skill(skill(heal=5, guard=4))
    assert battle.player.hp == 10 + 5 - 1 and damage_to(PLAYER, events) == [1]


def test_damage_types_use_the_chart():
    divine = skill(power=3, damage_type="divine")       # 3 * 3 - 1 = 8 before the chart
    assert damage_to(ENEMY, make_battle(type="undead").use_skill(divine)) == [12]
    assert damage_to(ENEMY, make_battle(type="mortal").use_skill(divine)) == [8]


# ── Statuses ─────────────────────────────────────────────────────────────────

def test_poison_ticks_on_its_owners_turns_and_runs_out():
    battle = make_battle(hp=100, defense=0)
    battle.use_skill(skill(inflict={"poison": 1}))
    turns = content.combat_rules()["statuses"]["poison"]["turns"]
    assert battle.enemy.hp == 100 - 6 and battle.views()[ENEMY].statuses == (("poison", turns - 1),)
    for _ in range(turns - 1):
        events = battle.wait()
    assert battle.enemy.hp == 100 - 6 * turns
    assert battle.views()[ENEMY].statuses == () and events[-1].kind == "status_end"


def test_a_status_can_be_the_end():
    battle = make_battle(hp=1)
    battle.use_skill(skill(inflict={"bleed": 1}))
    assert battle.won


def test_stun_costs_a_turn():
    battle = make_battle()
    events = battle.use_skill(skill(inflict={"stun": 1}))
    assert damage_to(PLAYER, events) == [] and battle.player.hp == 35

    battle = make_battle(moves=[{"inflict": {"stun": 1}}])
    battle.attack()
    assert battle.player_stunned
    events = battle.wait()
    assert events[0].kind == "tick" and damage_to(ENEMY, events) == []


def test_blessed_and_cursed_change_the_stats():
    battle = make_battle(defense=0, attack=11)
    battle._sides[PLAYER].statuses["cursed"] = 3
    assert damage_to(ENEMY, battle.use_skill(skill(power=10))) == [21]      # 3 * 0.7 * 10
    battle = make_battle(defense=0, hp=99)
    assert battle.use_skill(skill(gain={"blessed": 1}))[0].kind == "status"
    assert damage_to(ENEMY, battle.use_skill(skill(power=10))) == [39]
    assert dict(battle.views()[PLAYER].statuses)["blessed"] == 2


# ── Items and fleeing ────────────────────────────────────────────────────────

def test_item_heals_up_to_max_hp_and_is_consumed():
    battle = make_battle()
    player = battle.player
    player.inventory.add_item("figs", 2)
    figs = content.items()["figs"]

    player.hp = player.max_hp - 3
    events = battle.use_item(figs)
    assert next(event.amount for event in events if event.kind == "heal") == 3
    assert player.inventory.count("figs") == 1

    player.hp = 5
    battle.use_item(figs)
    assert player.hp == 5 + figs["heal"] - 4
    assert not player.inventory.has_item("figs")


def test_items_can_cure():
    battle = make_battle()
    battle.player.inventory.add_item("figs")
    battle._sides[PLAYER].statuses["poison"] = 3
    battle.use_item({**content.items()["figs"], "cure": ["poison"]})
    assert battle.views()[PLAYER].statuses == ()


@pytest.mark.parametrize("chance, escaped", [(0.0, True), (0.49, True), (0.5, False)])
def test_flee_is_a_coin_toss_between_equals(chance, escaped):
    battle = make_battle(chance=chance, speed=Player(0, 0).speed)
    events = battle.flee()
    assert battle.fled is escaped
    assert (len(events) == 1) is escaped        # otherwise the enemy gets its turn


def test_cannot_flee_when_the_fight_forbids_it():
    with pytest.raises(ValueError):
        make_battle(chance=0.0, can_flee=False).flee()


# ── Enemy moves and bosses ───────────────────────────────────────────────────

def test_moves_wait_for_their_conditions():
    late = Move.from_data({"when": {"from_turn": 3}})
    assert not late.available(2, 1.0) and late.available(3, 1.0)
    hurt = Move.from_data({"when": {"hp_below": 0.5}})
    assert not hurt.available(1, 0.5) and hurt.available(1, 0.49)


def test_moves_are_weighted_and_cool_down():
    moves = [{"text": "often", "weight": 1}, {"text": "special", "weight": 9, "cooldown": 2}]
    battle = make_battle(moves=moves)
    said = [battle.defend()[2].text for _ in range(5)]
    assert said == ["special", "often", "often", "special", "often"]


def test_boss_changes_phase_when_hurt():
    battle = make_battle(hp=10, phases=[
        {"hp_below": 0.5, "text": "It is furious!", "attack": 9, "sprite": "dummy_angry",
         "moves": [{"text": "Rage!", "power": 1}]}])
    assert battle.attack()[-1].kind == "hit"
    events = battle.use_skill(skill(power=2))           # 10 - 2 - 5: below half
    phase = next(event for event in events if event.kind == "phase")
    assert phase.text == "It is furious!" and phase.views[ENEMY].sprite == "dummy_angry"
    assert events[-2].text == "Rage!" and damage_to(PLAYER, events) == [8]
    battle.attack()
    assert not any(event.kind == "phase" for event in battle._events)       # only once


def test_unknown_keys_are_ignored_by_actions():
    assert Action.from_data({"id": "x", "name": "X", "power": 2}).power == 2


# ── Defeat, rewards and levels ───────────────────────────────────────────────

def test_losing():
    battle = make_battle()
    battle.player.hp = 1
    battle.attack()
    assert battle.lost and not battle.won


def test_rewards():
    battle = make_battle(drachma=[2, 5], loot=[{"item": "figs"},
                                               {"item": "olive_branch", "chance": 0.1}])
    reward = battle.claim_reward()
    assert (reward.xp, reward.drachma, reward.items) == (7, 2, ["figs"])
    player = battle.player
    assert (player.xp, player.drachma, player.inventory.count("figs")) == (7, 2, 1)
    assert not reward.level_ups


def test_won_gear_goes_into_an_empty_slot():
    battle = make_battle(loot=[{"item": "olive_branch"}])
    assert battle.claim_reward().drachma == 0
    assert battle.player.inventory.weapon["id"] == "olive_branch"


def test_level_up_raises_stats_heals_and_teaches():
    player = Player(0, 0)
    player.hp = 1
    first = progression.xp_to_next(1)
    gained = progression.gain_xp(player, first + 3)
    assert [level_up.level for level_up in gained] == [2] == [player.level]
    assert player.xp == 3 and player.xp_to_next == progression.xp_to_next(2) > first
    assert gained[0].stats["attack"] == (3, 4)
    assert gained[0].stats["max_hp"] == (35, 40) and player.hp == player.max_hp == 40
    assert gained[0].skills == ["quick_jabs"] and "quick_jabs" in player.skills


def test_growth_adds_up_over_many_levels():
    player = Player(0, 0)
    gained = progression.gain_xp(player, sum(progression.xp_to_next(n) for n in range(1, 10)))
    assert player.level == 10 and len(gained) == 9 and player.xp == 0
    fresh, growth = Player(0, 0), content.combat_rules()["levels"]["stats"]
    for stat, per_level in growth.items():
        assert abs(getattr(player, stat) - getattr(fresh, stat) - per_level * 9) <= 0.5, stat


def test_skills_are_learned_once():
    player = Player(0, 0)
    assert player.learn_skill("quick_jabs") and not player.learn_skill("quick_jabs")
    with pytest.raises(KeyError):
        player.learn_skill("thunderbolt")


def test_saved_stats_exist():
    player = Player(0, 0)
    assert all(hasattr(player, name) for name in Player.SAVED_STATS)
