"""How a fight looks: every action has its motion, and its hits land when the motion says so."""

from __future__ import annotations

import itertools
import math

import pygame
import pytest

from entities.enemy import Enemy
from systems import content, progression
from systems.actions import Action, Move
from systems.battle import ENEMY, PLAYER, Battle
from systems.sprites import battle_pose, battle_poses, cast_shadow, creatures, enemy
from systems.sprites.backdrops import in_front
from systems.sprites.battle_poses import CHEER, GUARD, POSES, READY
from systems.sprites.paint import Picture
from ui import battle_effects, battle_stage
from ui.battle_motions import MOTIONS, Key, Motion, motion_for, motion_name

FROG = "vatrachos"
FRAME_MS = 16
OFF_HOME = 1.0          # px that rounding may leave
TOUCH_PX = 8            # a spark may be this far beside the body it flies from


class Dice:
    """Every blow lands, without luck; 0.99 instead of 0.1 lets every blow miss."""

    def __init__(self, chance: float = 0.1) -> None:
        self.chance = chance

    def random(self) -> float:
        return self.chance

    def randint(self, low: int, high: int) -> int:
        return max(low, min(high, 0))


@pytest.fixture
def fight(play, monkeypatch):
    """Start a fight against the frog with ``fight(moves, chance)``; returns the combat state."""
    def start(moves=None, chance: float = 0.1, hp: int = 500,
              weapon: str | None = "olive_branch", level: int = 1, painted: bool = False):
        if not painted:             # a test sees few of the pictures: each when it is needed
            monkeypatch.setattr(battle_stage, "paint_ahead", lambda *fight: None)
        game, player = play.game, play.player
        player.level = level
        if weapon:
            player.inventory.add_item(weapon)
            player.inventory.equip(weapon)
        player.inventory.add_item("figs")
        player.max_hp = player.hp = 500
        waits = [{"text": "It waits."}]
        foe = Enemy({**content.enemies()[FROG], "hp": hp, "moves": moves or waits})
        game.state_machine.change("combat", {"player": player, "enemy": foe})
        combat = game.state_machine.current
        game.step([], combat._stage.INTRO_MS)
        combat._battle._rng = Dice(chance)
        combat._battle.menos = 99
        return combat
    return start


def poses_of(motion: Motion) -> set[str]:
    return {key.pose for key in motion.keys} - {None}


def everything_kallinos_does() -> dict:
    """What he can do in a fight, by name: each starts a round."""
    does = {skill_id: lambda battle, skill=skill: battle.use_skill(skill)
            for skill_id, skill in content.skills().items()}
    return does | {"attack": Battle.attack, "defend": Battle.defend, "flee": Battle.flee,
                   "eat": lambda battle: battle.use_item(content.items()["figs"])}


def body_on_screen(stage, side: str) -> pygame.Rect:
    """Where the painted part of a fighter is now, his weapon left out."""
    pose, turned = stage._pose(side)
    picture = (enemy(FROG, 0, pose) if side == ENEMY
               else battle_pose(stage._look, pose))
    if turned:
        picture = pygame.transform.flip(picture, True, False)
    painted = picture.get_bounding_rect()
    spot = picture.get_rect(midbottom=stage.stands_at(side))
    return painted.move(spot.topleft)


def is_home(stage, side: str) -> bool:
    return math.dist(stage.stands_at(side), stage.sides[side].feet) <= OFF_HOME


def play_round(play, combat, events) -> None:
    """Watch a round to its end."""
    combat._play(events)
    play.wait_until(lambda: combat._phase != combat.PHASE_PLAYBACK, "the end of the round")


# ── The motions themselves ───────────────────────────────────────────────────

@pytest.mark.parametrize("name", MOTIONS)
def test_a_motion_is_well_formed(name):
    motion = MOTIONS[name]
    times = [key.at for key in motion.keys]
    assert times[0] == 0 and times == sorted(set(times))
    assert list(motion.lands) == sorted(motion.lands)
    assert all(0 < ms <= motion.length for ms in motion.lands)
    assert [ms for ms, _ in motion.cues] == sorted(ms for ms, _ in motion.cues)
    end = motion.keys[-1]
    assert motion.stays or (end.near, end.up, end.pose, end.turned) == (0, 0, None, False)
    owners = [set(POSES), *(set(creatures.creature(foe).poses) for foe in creatures.CREATURES)]
    assert any(poses_of(motion) <= poses for poses in owners), "nobody has all of its poses"


def test_a_motion_moves_from_key_to_key():
    motion = Motion((Key(0, "a"), Key(100, "b", 1.0, hop=10), Key(200)))
    assert motion.at(-5) == motion.at(0) == ("a", 0, 0, False)
    pose, near, up, _ = motion.at(50)
    assert (pose, near, up) == ("a", 0.5, 10)           # in the air, halfway there
    assert motion.at(100)[:3] == ("b", 1.0, 0)
    assert motion.at(900)[:3] == (None, 0, 0)


def test_a_motion_starts_over_for_more_hits_than_it_has():
    strike = MOTIONS["strike"]
    assert strike.repeated(1) is strike
    twice = strike.repeated(2)
    assert twice.lands == (strike.lands[0], strike.lands[0] + strike.length)
    assert twice.length == 2 * strike.length and len(twice.cues) == 2 * len(strike.cues)
    assert len(MOTIONS["jabs"].repeated(3).lands) == 3      # it has three of its own


def test_what_an_action_does_decides_if_it_names_no_motion():
    assert motion_name(Action("", power=1), PLAYER) == "strike"
    assert motion_name(Action("", guard=2), PLAYER) == "guard"
    assert motion_name(Action("", heal=5), PLAYER) == "stir"
    assert motion_name(Move("", power=1), ENEMY) == "lunge"
    assert motion_name(Move(""), ENEMY) == "stir"
    assert motion_name(Action("", power=1, motion="sweep"), PLAYER) == "sweep"


# ── In a fight ───────────────────────────────────────────────────────────────

def landings(play, combat, events) -> tuple[Motion, list[float]]:
    """Play a round's first action: its motion, and the moments of it when a hit was shown."""
    stage, seen = combat._stage, []
    side = events[0].side
    fighter = stage.sides[side]
    show = combat._show

    def watch(event) -> None:
        if event.kind in combat.RESULTS and fighter.motion:
            seen.append(stage.beat - fighter.motion_beat)
        show(event)

    combat._show = watch
    combat._play(events)
    motion = fighter.motion
    play.wait_until(lambda: fighter.motion is not motion, "the end of the motion")
    return motion, seen


@pytest.mark.parametrize("name", ("attack", "wild_swing", "quick_jabs", "grit_teeth", "eat"))
def test_the_hits_land_when_the_motion_says(play, fight, name):
    combat = fight()
    combat._battle.player.hp = 1                        # there is something to heal
    motion, seen = landings(play, combat, everything_kallinos_does()[name](combat._battle))
    assert len(seen) == len(motion.lands)
    assert all(0 <= at - due <= 2 * FRAME_MS for at, due in zip(seen, motion.lands)), seen


@pytest.mark.parametrize("move", [move for move in content.enemies()[FROG]["moves"]
                                  if move.get("power") or move.get("guard")],
                         ids=lambda move: move["motion"])
def test_so_do_those_of_the_frog(play, fight, move):
    combat = fight([{**move, "when": {}}])
    combat._battle.enemy.speed = 99                     # it goes first
    motion, seen = landings(play, combat, combat._battle.wait())
    assert motion is MOTIONS[move["motion"]] and len(seen) == len(motion.lands) == 1
    assert 0 <= seen[0] - motion.lands[0] <= 2 * FRAME_MS


@pytest.mark.parametrize("chance", (0.1, 0.99), ids=("lucky", "unlucky"))
@pytest.mark.parametrize("every", (1, 3, 11))
def test_skipping_never_breaks_a_motion(play, fight, every, chance):
    """Confirm hammered in every rhythm, through everything both can do."""
    moves = [{key: value for key, value in move.items() if key != "when"}
             for move in content.enemies()[FROG]["moves"]]
    combat = fight(moves, chance)
    stage = combat._stage
    for (name, act), move in zip(everything_kallinos_does().items(), itertools.cycle(moves)):
        if name == "flee" and chance < 0.5:
            continue                                    # that would be the end of the fight
        plan = [Move.from_data(move)]                   # then it waits, or he would stay stunned
        combat._battle._choose_move = lambda plan=plan: plan.pop() if plan else Move("")
        combat._battle.menos = 99
        combat._play(act(combat._battle))
        for _ in range(200):
            if combat._phase != combat.PHASE_PLAYBACK:
                break
            play.press(pygame.K_RETURN, settle=every - 1)
        assert combat._phase == combat.PHASE_CHOOSE, name
    play.step(90)
    for side in (PLAYER, ENEMY):
        assert stage.sides[side].motion is None and is_home(stage, side)


def test_everybody_is_back_before_the_next_choice(play, fight):
    combat = fight([content.enemies()[FROG]["moves"][0]])
    for act in (Battle.attack, everything_kallinos_does()["wild_swing"]):
        combat._battle.menos = 99
        play_round(play, combat, act(combat._battle))
        assert is_home(combat._stage, PLAYER) and is_home(combat._stage, ENEMY)


def test_a_blow_stops_both_for_a_moment_and_pushes_the_other_back(play, fight):
    combat = fight()
    stage, foe = combat._stage, combat._stage.sides[ENEMY]
    stage.act(PLAYER, MOTIONS["strike"])
    stage.land(PLAYER)
    stage.hit(ENEMY, 3)
    before, there = stage.beat, stage.stands_at(PLAYER)
    stage.update(stage.STOP_MS - 1)
    assert stage.beat == before and stage.stands_at(PLAYER) == there
    stage.update(stage.PUSH_MS[0])
    assert stage.stands_at(ENEMY)[0] > foe.feet[0] and stage._pose(ENEMY)[0] == creatures.HURT
    stage.update(stage.PUSH_MS[1])
    assert is_home(stage, ENEMY)


@pytest.mark.parametrize("level", [stage["level"] for stage in progression.stages()])
@pytest.mark.parametrize("side, name, weapon", (
    (PLAYER, "strike", "olive_branch"), (PLAYER, "sweep", "olive_branch"),
    (PLAYER, "jabs", "olive_branch"), (PLAYER, "strike", None), (PLAYER, "sweep", None),
    (PLAYER, "jabs", None), (ENEMY, "lunge", None), (ENEMY, "lash", None)))
def test_a_spark_flies_where_the_blow_touches(play, fight, side, name, weapon, level):
    """At the tip of his weapon, at his fist, at its hands or its tongue: on the other's body."""
    combat = fight(weapon=weapon, level=level)
    stage, other = combat._stage, combat._stage.other(side)
    motion = MOTIONS[name]
    stage.act(side, motion)
    stage.update(motion.lands[0] + 1)
    pose, _ = stage._pose(side)
    ahead, up = (battle_poses.reach(stage._look, pose, weapon) if side == PLAYER
                 else creatures.creature(FROG).reach[pose])
    x, y = stage.stands_at(side)
    stage.land(side)
    stage.hit(other, 1)
    spark = stage._effects[-1]._pos
    lift = motion.at(motion.lands[0]).up
    assert math.dist(spark, (x + (ahead if side == PLAYER else -ahead), y - up - lift)) < 2
    body = body_on_screen(stage, other)
    assert body.inflate(2 * TOUCH_PX, 0).collidepoint(spark), (spark, body)


@pytest.mark.parametrize("name", sorted(
    name for name, motion in MOTIONS.items()
    if poses_of(motion) <= set(creatures.creature(FROG).poses)))
def test_the_frog_never_flies_with_folded_legs(play, fight, name):
    combat = fight()
    stage, foe = combat._stage, combat._stage.sides[ENEMY]
    stage.act(ENEMY, MOTIONS[name])
    for _ in range(MOTIONS[name].length // 10 + 20):
        stage.update(10)
        if stage._offset(foe)[2] > stage.AIR_PX:
            assert stage._pose(ENEMY)[0] in ("leap", "hop")


def test_the_beaten_frog_leaves_the_picture(play, fight):
    combat = fight(hp=1)
    stage = combat._stage
    stage.defeat_enemy()
    flights, high = 0, False
    for _ in range(MOTIONS["hop_away"].length // 10 + 5):
        stage.update(10)
        up = stage._offset(stage.sides[ENEMY])[2] > stage.AIR_PX
        flights, high = flights + (up and not high), up
    assert flights == 3 and body_on_screen(stage, ENEMY).left >= 960


@pytest.mark.parametrize("side", (PLAYER, ENEMY))
def test_who_is_missed_has_hopped_out_of_the_way(play, fight, side):
    combat = fight([{"text": "It lunges!", "power": 1}], chance=0.99)
    battle, stage = combat._battle, combat._stage
    battle.enemy.speed = 0 if side == ENEMY else 99
    combat._play(battle.attack())
    play.wait_until(lambda: stage._popups, "the blow")
    assert stage._popups[0].text == "Miss"
    aside = stage.stands_at(side)[0] - stage.sides[side].feet[0]
    assert (aside if side == ENEMY else -aside) > 20


def test_the_frog_stays_puffed_up_until_it_is_hit(play, fight):
    combat = fight([{"text": "It puffs up!", "guard": 2, "motion": "swell"}])
    play_round(play, combat, combat._battle.wait())
    assert combat._stage._pose(ENEMY)[0] == creatures.GUARD
    combat._battle._choose_move = lambda: Move("It waits.")
    play_round(play, combat, combat._battle.attack())
    assert combat._stage._pose(ENEMY)[0] == creatures.IDLE


def test_he_holds_his_guard_until_the_blow_has_come(play, fight):
    combat = fight([{"text": "It lunges!", "power": 1}])
    combat._play(combat._battle.defend())
    shown = set()
    while combat._phase == combat.PHASE_PLAYBACK:
        play.step()
        shown.add(combat._stage._pose(PLAYER)[0])
    assert shown <= {GUARD, READY} and combat._stage._pose(PLAYER)[0] == READY


def test_the_winner_raises_his_weapon(play, fight):
    combat = fight(hp=1)
    play_round(play, combat, combat._battle.attack())
    assert combat._phase == combat.PHASE_VICTORY
    play.step(100)
    assert combat._stage._pose(PLAYER) == (CHEER, False) and is_home(combat._stage, PLAYER)


# ── Pictures ─────────────────────────────────────────────────────────────────

def test_nothing_is_painted_in_the_middle_of_a_fight(play, fight, monkeypatch):
    for paint in (battle_pose, cast_shadow, enemy, battle_stage._mirrored,
                  battle_effects.dust_cloud, battle_effects.dust_clump, battle_effects.kicked_dust,
                  battle_effects.voice_arc, battle_effects.swing_trail, in_front):
        paint.cache_clear()
    combat = fight(painted=True)
    stage, surface = combat._stage, pygame.Surface((960, 540))

    def paint_now(picture: Picture) -> None:
        raise AssertionError("a sprite was not painted ahead")

    monkeypatch.setattr(Picture, "surface", paint_now)
    mirrored = battle_stage._mirrored.cache_info().misses
    for motion in MOTIONS.values():
        for side, poses in ((PLAYER, POSES), (ENEMY, creatures.creature(FROG).poses)):
            if not poses_of(motion) <= set(poses):
                continue
            stage.act(side, motion)
            for _ in range(0, motion.length + 1500, 45):
                stage.update(45)
                stage.render(surface)
            stage.hit(side, 1, crit=True)
            stage.render(surface)
    stage.defeat_enemy()
    for _ in range(60):
        stage.update(60)
        stage.render(surface)
    assert battle_stage._mirrored.cache_info().misses == mirrored


def test_all_that_is_planned_can_be_seen():
    """The poses that are painted ahead are used, and no motion asks for others."""
    figure = battle_stage.BattleStage.PLAYER_FIGURE
    used = set().union(*map(poses_of, MOTIONS.values()))
    assert set(POSES) <= used | {figure.rest, figure.hurt, figure.guard, figure.air}
    for foe in creatures.CREATURES:
        figure = battle_stage.BattleStage.figure_of(foe)
        poses = set(creatures.creature(foe).poses)
        assert {figure.rest, figure.hurt, figure.guard, figure.air} <= poses
        for motion in (figure.dodge, creatures.creature(foe).beaten):
            assert poses_of(MOTIONS[motion]) <= poses, (foe, motion)
    assert len(motion_for(Action("", power=1, hits=4), PLAYER).lands) >= 4
