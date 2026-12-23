"""The combat stage: backdrop, both fighters, their HP bars, hits and numbers.

``states/combat.py`` tells it what happens (``act``, ``hit``, ``popup``...); the stage only
animates. How an action is carried out is in ``battle_motions.py``, what flies around in
``battle_effects.py``. What the stage shows of a fighter comes from the battle's ``View``
snapshots, so it stays in step with the messages.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, NamedTuple

import pygame

import settings as s
from systems import content
from systems.battle import ENEMY, PLAYER, View
from systems.sprites import (
    SHADOW_BELOW, battle_pose, battle_poses, cast_shadow, combat_backdrop, creatures, enemy,
    medallion, silhouette,
)
from systems.sprites.backdrops import SHADOW_REACH, in_front
from systems.sprites.pixel_art import cached
from ui import battle_effects
from ui.battle_effects import Effect, Spark, Spot
from ui.battle_motions import MOTIONS, Motion, glide
from ui.effects import draw_motes, draw_veil, ease_out
from ui.widgets import draw_shadowed_text, font

if TYPE_CHECKING:
    from entities.enemy import Enemy
    from entities.player import Player
    from systems.sprites import Look


class Figure(NamedTuple):
    """How a side is drawn: the names of its poses, and which way it goes to the other one."""

    rest: str
    hurt: str
    guard: str
    air: str                         # its pose when it is off the ground by accident
    dodge: str                       # its motion when a blow goes past
    body: Spot                       # its middle: (px towards the other one, px up)
    eyes: Spot
    way: tuple[int, int]             # px to where a blow touches the other side
    exit: tuple[int, int]            # px to outside of the picture
    away: tuple[int, int]            # px a blow pushes it back
    numbers: float                   # px above the feet where numbers start to rise
    mouth: Spot = (0, 0)             # for a loud voice
    closer: Spot = (0, 0)            # px it has to step nearer still to reach the other one


@dataclass
class Side:
    """One combatant on screen: where it stands, what it shows, how it is animated.

    Times ending in ``_at`` are stage time, those in ``_beat`` stand still with the fighters
    while a blow lands.
    """

    feet: tuple[int, int]            # screen position of the feet
    figure: Figure
    view: View                       # HP and statuses as of the event being shown
    max_hp: int
    shown_hp: float = 0.0            # HP the bar shows; drains toward the view's
    trail_hp: float = 0.0            # the pale "damage" trail, which follows later
    hit_at: float = -math.inf        # the last hit taken
    glow_at: float = -math.inf       # a short tint: healed, guarding, cursed...
    glow_color: tuple = field(default=s.COLOR_WHITE)
    motion: Motion | None = None     # what it is doing
    motion_beat: float = 0.0         # since when
    landed: int = 0                  # hits of the motion that have landed
    cued: int = 0                    # cues of the motion that have been given
    voice: str | None = None         # the sound of the action, still to be heard
    pushed_beat: float = -math.inf   # pushed back by a blow...
    pushed: float = 0.0              # ...this hard (1 = a plain hit)
    hurt_until: float = -math.inf    # beat until which it reels
    dodge_beat: float = math.inf     # when it has to hop out of the way of a blow
    drift: tuple[float, float, float] = (0, 0, 0)   # where it was when a motion was broken off
    drift_beat: float = -math.inf

    def __post_init__(self) -> None:
        self.shown_hp = self.trail_hp = float(self.view.hp)


@dataclass
class _Popup:
    """A floating number or word ("4", "+10", "Miss") that rises and fades."""

    text: str
    color: tuple
    pos: tuple[int, int]
    born: float
    size: int


# The poses in which somebody turns his back to the other one
_TURNED = {key.pose for motion in MOTIONS.values() for key in motion.keys if key.turned}


@cached
def _mirrored(sprite: pygame.Surface) -> pygame.Surface:
    return pygame.transform.flip(sprite, True, False)


def _kallinos(look: Look, weapon: str | None, pose: str, breath: bool = False,
              turned: bool = False) -> pygame.Surface:
    sprite = battle_pose(look, pose, weapon, breath)
    return _mirrored(sprite) if turned else sprite


def paint_ahead(look: Look, weapon: str | None, foes: Iterable[str],
                place: str | None = None) -> None:
    """Paint all that a fight shows, so that nothing has to be painted in the middle of it.

    ``foes`` are the sprites of the enemy: a boss may change its looks during the fight.
    Everything is cached. Called early (the map knows whom its scripts let you fight), the
    fight starts without a pause.
    """
    combat_backdrop(BattleStage.PLAYER_FEET, BattleStage.ENEMY_FEET, place)
    in_front(place)
    sprites = [_kallinos(look, weapon, pose) for pose in battle_poses.POSES]
    sprites += [_kallinos(look, weapon, pose, breath=True) for pose in BattleStage.BREATHING]
    sprites += [_kallinos(look, weapon, pose, turned=True) for pose in battle_poses.POSES
                if pose in _TURNED]
    for foe in foes:
        poses = creatures.creature(foe).poses
        sprites += [enemy(foe, frame, pose) for pose in poses
                    for frame in range(creatures.enemy_frames(foe, pose))]
        sprites += [_mirrored(enemy(foe, 0, pose)) for pose in poses if pose in _TURNED]
    for sprite in sprites:
        cast_shadow(sprite)
    battle_effects.paint_ahead(battle_poses.swing(look, weapon))
    medallion(BattleStage.WREATH_RADIUS)


class BattleStage:
    """Draws and animates the fight itself; panels and menus are in ``battle_hud``."""

    # Screen-space feet positions of each combatant
    PLAYER_FEET = (196, 402)
    ENEMY_FEET = (566, 292)

    # The measures of his figure are, like the stances, those before the years are counted in
    PLAYER_FIGURE = Figure(battle_poses.READY, battle_poses.STRUCK, battle_poses.GUARD, "back",
                           "dodge", body=(12, 95), eyes=(24, 144), way=(134, -54),
                           exit=(-416, 147), away=(-12, 4), numbers=207)
    HANDS = (82, 97)                    # where they are when a blow lands
    BARE_STEP = (92, -14)               # with nothing but his fists he has to step closer
    ENEMY_EXIT, ENEMY_AWAY = (580, 24), (14, -5)

    # Animation (ms and screen pixels), per design.md
    INTRO_MS = 700
    FLASH_MS = 220
    SLIDE_PX = 360
    STOP_MS, CRIT_STOP_MS = 70, 110     # both stand still for a moment when a blow lands
    FLURRY_STOP_MS = 45                 # ...a shorter one if more follow
    PUSH_MS = (70, 420)             # pushed back by a blow, and back again by then
    CRIT_PUSH, GUARD_PUSH = 1.8, 0.6    # shares of a plain hit's push
    DODGE_AHEAD_MS = 90             # a dodge begins this long before the blow goes past
    DRIFT_MS = 170                  # to get home after a motion was broken off
    HIT_FLASH_MS = 170
    HIT_FLASH_ALPHA = 120           # the fighter still shows through the white
    CRIT_FLASH_MS = 160
    CRIT_FLASH_ALPHA = 130
    GLOW_MS = 420
    GLOW_ALPHA = 105
    ENEMY_IDLE_MS = 230
    HURT_MS = 420                   # how long a fighter reels from a blow
    FLINCH_MS = 460                 # ...or from dust and noise
    BREATHING = (battle_poses.READY, battle_poses.CHEER)
    BREATH_MS = 1500                # Kallinos breathes in, and out again
    AIR_PX = 5                      # higher than this, nobody stands
    CHEER_AFTER_MS = 900            # the enemy is on its way: the winner straightens up
    WREATH_POS = (606, 276)         # the victor's laurel wreath, where the enemy sat
    WREATH_AFTER_MS, WREATH_MS = 780, 800
    WREATH_DROP = 46
    WREATH_WORD, WREATH_SIZE = "ΝΙΚΗ", 30
    WREATH_RADIUS = 64
    WREATH_MOTES = 12
    POPUP_MS = 900
    POPUP_RISE = 34
    POPUP_SPREAD = (0, -26, 26, -12, 14)    # x offsets, so numbers of a flurry don't overlap
    NUMBER_SIZE, WORD_SIZE, CRIT_SIZE = 48, 30, 60
    HP_DRAIN_PER_MS = 0.02          # displayed HP catches up at this rate
    HP_LAG_DELAY_MS = 300           # the pale "damage" trail waits before shrinking

    HEAL_COLOR = (130, 220, 120)
    HEAL_GLOW = (252, 214, 120)     # like honey; green would look like poison
    GUARD_COLOR = (150, 196, 240)
    POPUP_SHADOW = (40, 20, 24)

    def __init__(self, player: Player, foe: Enemy, views: dict[str, View],
                 place: str | None, play: Callable[[str, float], None]) -> None:
        self._look = player.look        # to the end: a level gained here shows afterwards
        paint_ahead(self._look, player.weapon_id, foe.sprites, place)
        self._player = player
        self._place = place             # where they fight, a key of ``backdrops.PLACES``
        self.sides = {
            PLAYER: Side(self.PLAYER_FEET, self._figure_of_his_age(), views[PLAYER],
                         player.max_hp),
            ENEMY: Side(self.ENEMY_FEET, self.figure_of(foe.sprite), views[ENEMY], foe.max_hp),
        }
        self.play = play                # for the sounds of a motion
        self.time = 0.0
        self.beat = 0.0                 # the fighters' own time: stands still when a blow lands
        self._still = 0.0               # ms it still does
        self._defeated_at: float | None = None
        self._cheering = False
        self._wreathed = True           # the victor's wreath, until a level card takes its place
        self._crit_at = -math.inf
        self._popups: list[_Popup] = []
        self._effects: list[Effect] = []
        self._popup_count = 0

    def _figure_of_his_age(self) -> Figure:
        """A man reaches further than a boy and strikes from higher up: he stops sooner."""
        plain = self.PLAYER_FIGURE
        step = (0, 0) if self.armed(PLAYER) else self.BARE_STEP
        (ahead, up), (_, numbers) = self.grown(self.HANDS), self.grown((0, plain.numbers))
        closer = step[0] + self.HANDS[0] - ahead, step[1] + up - self.HANDS[1]
        return plain._replace(eyes=self.grown(plain.eyes), closer=closer,
                              numbers=max(numbers, plain.numbers))      # clear of his weapon

    @classmethod
    def figure_of(cls, foe: str) -> Figure:
        """An enemy's figure, by the name of its sprite."""
        it = creatures.creature(foe)
        return Figure(creatures.IDLE, creatures.HURT, creatures.GUARD, it.air, it.dodge, it.body,
                      it.eyes, it.way, cls.ENEMY_EXIT, cls.ENEMY_AWAY, it.numbers, it.mouth)

    # ── What happens ─────────────────────────────────────────────────────────

    @property
    def intro_done(self) -> bool:
        return self.time >= self.INTRO_MS

    def show(self, views: dict[str, View]) -> None:
        """Bring both sides to this snapshot (the bars drain toward it)."""
        for name, view in views.items():
            self.sides[name].view = view

    def level_up(self, views: dict[str, View]) -> None:
        """The player's bar grows with the new max HP and fills up."""
        self._wreathed = False
        self.sides[PLAYER].max_hp = self._player.max_hp
        self.show(views)

    def act(self, side: str, motion: Motion, voice: str | None = None) -> None:
        """A side begins an action; ``voice`` is the action's own sound."""
        fighter = self.sides[side]
        self._break_off(fighter)
        fighter.motion, fighter.motion_beat = motion, self.beat
        fighter.landed = fighter.cued = 0
        fighter.voice = voice
        fighter.hurt_until = -math.inf
        fighter.dodge_beat = math.inf
        self._give_cues(side)

    def _break_off(self, fighter: Side) -> None:
        """Whatever it was doing is over; from where it is now, it gets home by itself."""
        fighter.drift, fighter.drift_beat = self._offset(fighter), self.beat
        fighter.pushed_beat = -math.inf
        fighter.motion = fighter.voice = None

    def land(self, side: str) -> None:
        """The next hit of this side's motion takes effect now (early, if it was skipped to)."""
        fighter = self.sides[side]
        motion = fighter.motion
        if motion and fighter.landed < len(motion.lands):
            due = motion.lands[fighter.landed]
            fighter.motion_beat = min(fighter.motion_beat, self.beat - due)
            fighter.landed += 1

    def until_landing(self, side: str) -> float | None:
        """Ms until the next hit of this side's motion lands; None if all of them have."""
        fighter = self.sides[side]
        if not fighter.motion or fighter.landed >= len(fighter.motion.lands):
            return None
        due = fighter.motion_beat + fighter.motion.lands[fighter.landed]
        return self._still + max(0.0, due - self.beat)

    @property
    def busy(self) -> float:
        """Ms until everybody stands at ease again."""
        ends = [fighter.motion_beat + fighter.motion.length
                for fighter in self.sides.values() if fighter.motion]
        return self._still + max(0.0, max(ends, default=0.0) - self.beat)

    def hit(self, side: str, amount: int, crit: bool = False, blow: bool = True) -> None:
        """A blow lands: a stop, a push, a flash, a spark and the number.

        ``blow`` is False for what hurts from within, like poison.
        """
        fighter = self.sides[side]
        fighter.hit_at = self.time
        if blow:
            self._break_off(fighter)
            more = self.until_landing(self.other(side)) is not None
            self._still = (self.CRIT_STOP_MS if crit else self.FLURRY_STOP_MS if more
                           else self.STOP_MS)
            self._push(fighter, self.GUARD_PUSH if fighter.view.guarded
                       else self.CRIT_PUSH if crit else 1.0)
            self.add(Spark(self.time, self._touch(self.other(side)), crit))
        fighter.hurt_until = self.beat + self.HURT_MS
        if crit:
            self._crit_at = self.time
        self.popup(side, f"-{amount}", s.COLOR_TITLE_GOLD if crit else s.COLOR_WHITE,
                   self.CRIT_SIZE if crit else self.NUMBER_SIZE)

    def dodge(self, side: str) -> None:
        """The other one's next blow will go past: be out of the way just in time."""
        due = self.until_landing(self.other(side)) or 0.0
        self.sides[side].dodge_beat = self.beat + due - self._still - self.DODGE_AHEAD_MS

    def miss(self, side: str) -> None:
        """A blow goes past this side (which hops aside now, if it has not done so already)."""
        fighter = self.sides[side]
        if fighter.motion is not MOTIONS[fighter.figure.dodge]:
            self.act(side, MOTIONS[fighter.figure.dodge])

    def flinch(self, side: str) -> None:
        """Dust in the eyes, a noise in the ears: it screws up its face."""
        self.sides[side].hurt_until = self.beat + self.FLINCH_MS

    def _push(self, fighter: Side, strength: float) -> None:
        fighter.pushed, fighter.pushed_beat = strength, self.beat

    def popup(self, side: str, text: str, color: tuple, size: int = NUMBER_SIZE) -> None:
        fighter = self.sides[side]
        x, y = self.middle(side)[0], fighter.feet[1] - round(fighter.figure.numbers)
        if not self._popups:
            self._popup_count = 0
        x += self.POPUP_SPREAD[self._popup_count % len(self.POPUP_SPREAD)]
        self._popup_count += 1
        self._popups.append(_Popup(text, color, (x, y), self.time, size))

    def glow(self, side: str, color: tuple) -> None:
        """A short tint over a fighter: healed, guarding, blessed, cursed..."""
        self.sides[side].glow_at = self.time
        self.sides[side].glow_color = color

    def add(self, effect: Effect) -> None:
        self._effects.append(effect)

    def defeat_enemy(self) -> None:
        self._defeated_at = self.time
        self.act(ENEMY, MOTIONS[creatures.creature(self.sides[ENEMY].view.sprite).beaten])

    # ── Where things are ─────────────────────────────────────────────────────

    @staticmethod
    def other(side: str) -> str:
        return ENEMY if side == PLAYER else PLAYER

    def armed(self, side: str) -> bool:
        return side == PLAYER and self._player.weapon_id in battle_poses.WEAPONS

    def grown(self, spot: Spot) -> Spot:
        """Where a point of a stance is on Kallinos as he is now: (px ahead, px up)."""
        return battle_poses.grown(self._look, spot)

    def swing(self) -> tuple[int, int]:
        """The measures of his widest swing (see ``battle_poses.swing``)."""
        return battle_poses.swing(self._look, self._player.weapon_id)

    def stands_at(self, side: str) -> tuple[int, int]:
        """The ground under a fighter, wherever its motion has taken it."""
        fighter = self.sides[side]
        x, y, _ = self._offset(fighter)
        return round(fighter.feet[0] + x), round(fighter.feet[1] + y)

    def spot(self, side: str, point: tuple[float, float], grounded: bool = False) -> Spot:
        """Where a point of a figure is on the screen: (px towards the other one, px up)."""
        x, y = self.stands_at(side)
        rise = 0 if grounded else self._offset(self.sides[side])[2]
        return x + (point[0] if side == PLAYER else -point[0]), y - point[1] - rise

    def _touch(self, side: str) -> Spot:
        """Where the weapon, the fist or whatever this side hits with is right now."""
        pose = self._pose(side)[0]
        reach = (battle_poses.reach(self._look, pose, self._player.weapon_id) if side == PLAYER
                 else creatures.creature(self.sides[side].view.sprite).reach.get(pose))
        return self.spot(side, reach) if reach else self.middle(self.other(side))

    def middle(self, side: str) -> Spot:
        """The middle of a fighter as it stands in its place."""
        (x, y), (ahead, up) = self.sides[side].feet, self.sides[side].figure.body
        return x + (ahead if side == PLAYER else -ahead), y - up

    def eyes(self, side: str) -> Spot:
        return self.spot(side, self.sides[side].figure.eyes, grounded=True)

    def _offset(self, fighter: Side) -> tuple[float, float, float]:
        """How far a fighter is from its place: (x, y, px off the ground)."""
        x = y = up = 0.0
        if fighter.motion:
            moment = fighter.motion.at(self.beat - fighter.motion_beat)
            figure = fighter.figure
            if fighter.motion.leaves:
                x, y = (moment.near * way for way in figure.exit)
            else:
                x, y = (moment.near * way + max(0.0, moment.near) * step
                        for way, step in zip(figure.way, figure.closer))
            up = moment.up
        left = 1 - ease_out((self.beat - fighter.drift_beat) / self.DRIFT_MS)
        x, y, up = (now + left * then for now, then in zip((x, y, up), fighter.drift))
        since, (out, home) = self.beat - fighter.pushed_beat, self.PUSH_MS
        if since < home:
            far = fighter.pushed * (ease_out(since / out) if since < out
                                    else 1 - glide((since - out) / (home - out)))
            x, y = x + far * fighter.figure.away[0], y + far * fighter.figure.away[1]
        return x, y, up

    # ── Update ───────────────────────────────────────────────────────────────

    def update(self, dt: float) -> None:
        self.time += dt
        self.beat += max(0.0, dt - self._still)
        self._still = max(0.0, self._still - dt)
        for name, side in self.sides.items():
            self._update_hp_bar(side, dt)
            if self.beat >= side.dodge_beat:
                self.act(name, MOTIONS[side.figure.dodge])
            self._give_cues(name)
            if (side.motion and not side.motion.stays
                    and self.beat - side.motion_beat >= side.motion.length):
                side.motion = None
        self._popups = [p for p in self._popups if self.time - p.born < self.POPUP_MS]
        self._effects = [effect for effect in self._effects if not effect.over(self.time)]
        if self._defeated_at is not None and not self._cheering and (
                self.time - self._defeated_at > self.CHEER_AFTER_MS):
            self._cheering = True
            self.act(PLAYER, MOTIONS["cheer"])

    def _give_cues(self, side: str) -> None:
        """What a motion sets off on its way, as soon as it is due."""
        fighter = self.sides[side]
        motion = fighter.motion
        if not motion:
            return
        since = self.beat - fighter.motion_beat
        if fighter.voice and since >= motion.voice:
            self.play(fighter.voice, 1.0)
            fighter.voice = None
        while fighter.cued < len(motion.cues) and since >= motion.cues[fighter.cued][0]:
            fighter.cued += 1
            motion.cues[fighter.cued - 1][1](self, side)

    def _update_hp_bar(self, side: Side, dt: float) -> None:
        """Displayed HP drains toward the real value; a pale trail follows later."""
        actual = side.view.hp
        step = self.HP_DRAIN_PER_MS * dt * max(1.0, abs(side.shown_hp - actual))
        if side.shown_hp > actual:
            side.shown_hp = max(actual, side.shown_hp - step)
        else:
            side.shown_hp = min(actual, side.shown_hp + step)
        if self.time - side.hit_at > self.HP_LAG_DELAY_MS:
            side.trail_hp -= step
        side.trail_hp = max(side.trail_hp, side.shown_hp)

    # ── Rendering ────────────────────────────────────────────────────────────

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(combat_backdrop(self.PLAYER_FEET, self.ENEMY_FEET, self._place), (0, 0))
        slide = round((1 - ease_out(self.time / self.INTRO_MS)) * self.SLIDE_PX)
        self._draw_wreath(surface)
        self._draw_effects(surface, below=True)
        self._draw_enemy(surface, slide)
        self._draw_player(surface, -slide)
        self._draw_effects(surface, below=False)
        self._draw_popups(surface)

    def render_flash(self, surface: pygame.Surface) -> None:
        """White flashes over everything: the start of the fight and critical hits."""
        if self.time < self.FLASH_MS:
            draw_veil(surface, 255 * (1 - self.time / self.FLASH_MS), s.COLOR_WHITE)
        since_crit = self.time - self._crit_at
        if since_crit < self.CRIT_FLASH_MS:
            draw_veil(surface, self.CRIT_FLASH_ALPHA * (1 - since_crit / self.CRIT_FLASH_MS),
                      s.COLOR_WHITE)

    def _draw_effects(self, surface: pygame.Surface, below: bool) -> None:
        for effect in self._effects:
            if effect.below == below:
                effect.draw(surface, self)

    def _pose(self, name: str) -> tuple[str, bool]:
        """The pose a fighter shows now, and whether it has turned its back."""
        pose, turned = self._planned_pose(name)
        fighter = self.sides[name]
        figure = fighter.figure
        if pose in (figure.rest, figure.hurt, figure.guard) and (
                self._offset(fighter)[2] > self.AIR_PX):
            pose = figure.air               # it was hit or skipped in the middle of a leap
        return pose, turned

    def _planned_pose(self, name: str) -> tuple[str, bool]:
        fighter = self.sides[name]
        figure, view = fighter.figure, fighter.view
        statuses = content.combat_rules()["statuses"]
        dazed = view.hp <= 0 or any(statuses[status].get("skip_turn")
                                      for status, _ in view.statuses)
        rest = figure.hurt if dazed else figure.guard if view.guarded else figure.rest
        if self.beat < fighter.hurt_until and not (fighter.motion and fighter.motion.stays):
            return figure.guard if view.guarded else figure.hurt, False
        if fighter.motion:
            moment = fighter.motion.at(self.beat - fighter.motion_beat)
            return moment.pose or rest, moment.turned
        return rest, False

    def _draw_body(self, surface: pygame.Surface, side: str, sprite: pygame.Surface,
                   feet: tuple[int, int], up: float = 0) -> None:
        """Shadow and sprite, whitened for a moment by a hit or tinted by a glow."""
        self._draw_shadow(surface, sprite, feet, up)
        rect = sprite.get_rect(midbottom=(feet[0], feet[1] - round(up)))
        surface.blit(sprite, rect)
        fighter = self.sides[side]
        struck = (self.time - fighter.hit_at) / self.HIT_FLASH_MS
        glow = (self.time - fighter.glow_at) / self.GLOW_MS
        for t, color, alpha in (
                (struck, s.COLOR_WHITE, self.HIT_FLASH_ALPHA * (1 - struck)),
                (glow, fighter.glow_color, self.GLOW_ALPHA * math.sin(math.pi * min(1.0, glow)))):
            if t < 1:
                tint = silhouette(sprite, color)
                tint.set_alpha(int(alpha))
                surface.blit(tint, rect)
                return

    def _draw_shadow(self, surface: pygame.Surface, sprite: pygame.Surface, feet: tuple[int, int],
                     up: float = 0, alpha: int = 255) -> None:
        """What a fighter throws on the ground; it stays down when the fighter leaves it."""
        shadow = cast_shadow(sprite)
        if alpha < 255:
            shadow = shadow.copy()
            shadow.set_alpha(alpha)
        left = feet[0] - sprite.get_width() // 2 + round(up * SHADOW_REACH[0])
        bottom = feet[1] + SHADOW_BELOW + round(up * SHADOW_REACH[1])
        surface.blit(shadow, shadow.get_rect(bottomleft=(left, bottom)))

    def _draw_wreath(self, surface: pygame.Surface) -> None:
        """Victory: a wreathed medallion sinks into view with golden motes around it."""
        if self._defeated_at is None or not self._wreathed:
            return
        since = self.time - self._defeated_at - self.WREATH_AFTER_MS
        t = ease_out(since / self.WREATH_MS)
        if t <= 0:
            return
        x, y = self.WREATH_POS
        y -= round((1 - t) * self.WREATH_DROP)
        prize = medallion(self.WREATH_RADIUS).copy()
        draw_shadowed_text(prize, self.WREATH_WORD, font(self.WREATH_SIZE),
                           prize.get_rect().center, s.COLOR_TITLE_GOLD, anchor="center")
        prize.set_alpha(int(255 * t))
        surface.blit(prize, prize.get_rect(center=(x, y)))
        width = prize.get_width()
        draw_motes(surface, (x - width // 2, y + width // 2), (width, width * 1.2), self.time,
                   count=self.WREATH_MOTES, rise_ms=2600, sway=8, alpha=int(220 * t), glints=True)

    def _draw_enemy(self, surface: pygame.Surface, slide: int) -> None:
        sprite_id = self.sides[ENEMY].view.sprite
        pose, turned = self._pose(ENEMY)
        sprite = enemy(sprite_id, int(self.time // self.ENEMY_IDLE_MS)
                       % creatures.enemy_frames(sprite_id, pose), pose)
        if turned:
            sprite = _mirrored(sprite)
        x, ground = self.stands_at(ENEMY)
        self._draw_body(surface, ENEMY, sprite, (x + slide, ground),
                        self._offset(self.sides[ENEMY])[2])
        nearer = in_front(self._place) if self._defeated_at is not None else None
        if nearer:                              # on its way out it passes behind this
            surface.blit(*nearer)

    def _draw_player(self, surface: pygame.Surface, slide: int) -> None:
        pose, turned = self._pose(PLAYER)
        breath = pose in self.BREATHING and int(self.time // self.BREATH_MS) % 2 == 1
        body = _kallinos(self._look, self._player.weapon_id, pose, breath, turned)
        x, ground = self.stands_at(PLAYER)
        self._draw_body(surface, PLAYER, body, (x + slide, ground),
                        self._offset(self.sides[PLAYER])[2])

    def _draw_popups(self, surface: pygame.Surface) -> None:
        for popup in self._popups:
            t = (self.time - popup.born) / self.POPUP_MS
            x, y = popup.pos
            rise = round(ease_out(t * 2) * self.POPUP_RISE)
            alpha = int(255 * min(1.0, (1 - t) * 3))
            text_font = font(popup.size)
            label = text_font.render(popup.text, popup.color)
            rect = label.get_rect(center=(x, y - rise))
            shadow = text_font.render(popup.text, self.POPUP_SHADOW)
            shadow.set_alpha(alpha)
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)):
                surface.blit(shadow, rect.move(dx, dy))
            label.set_alpha(alpha)
            surface.blit(label, rect)
