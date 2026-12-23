"""The combat stage: backdrop, both fighters, their HP bars, hits and numbers.

``states/combat.py`` tells it what happens (``lunge``, ``hit``, ``popup``...);
the stage only animates. What it shows of a fighter comes from the battle's
``View`` snapshots, so it stays in step with the messages.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import pygame

import settings as s
from systems.battle import ENEMY, PLAYER, View
from systems.sprites import (
    ENEMY_IDLE_FRAMES, READY, SHADOW_BELOW, STRIKE, STRUCK, battle_pose, cast_shadow,
    combat_backdrop, enemy, medallion, silhouette,
)
from systems.sprites.creatures import ATTACK, HURT, IDLE
from ui.effects import draw_motes, draw_veil, ease_out
from ui.widgets import draw_shadowed_text, font

if TYPE_CHECKING:
    from entities.player import Player
    from systems.sprites import Look


@dataclass
class Side:
    """One combatant on screen: where it stands, what it shows, how it is animated."""

    feet: tuple[int, int]            # screen position of the feet
    body: tuple[int, int]            # offset from the feet to the body center
    view: View                       # HP and statuses as of the event being shown
    max_hp: int
    shown_hp: float = 0.0            # HP the bar shows; drains toward the view's
    trail_hp: float = 0.0            # the pale "damage" trail, which follows later
    hit_at: float = -math.inf        # stage time of the last hit taken
    lunge_at: float = -math.inf      # stage time of the last own attack
    glow_at: float = -math.inf       # a short tint: healed, guarding, cursed...
    glow_color: tuple = field(default=s.COLOR_WHITE)

    def __post_init__(self) -> None:
        self.shown_hp = self.trail_hp = float(self.view.hp)

    @property
    def center(self) -> tuple[int, int]:
        return self.feet[0] + self.body[0], self.feet[1] + self.body[1]


@dataclass
class _Popup:
    """A floating number or word ("4", "+10", "Miss") that rises and fades."""

    text: str
    color: tuple
    pos: tuple[int, int]
    born: float
    size: int


@dataclass
class _Spark:
    """A burst of rays and flying flecks where a hit lands."""

    pos: tuple[int, int]
    born: float
    reach: int


def paint_ahead(look: Look, weapon: str | None, enemy_id: str, place: str | None = None) -> None:
    """Paint all that a fight shows, so that nothing has to be painted in the middle of it.

    Everything is cached. Called early (the map knows whom its scripts let you fight), the
    fight starts without a pause.
    """
    combat_backdrop(BattleStage.PLAYER_FEET, BattleStage.ENEMY_FEET, place)
    sprites = [battle_pose(look, pose, weapon) for pose in (READY, STRIKE, STRUCK)]
    sprites += [enemy(enemy_id, frame) for frame in range(ENEMY_IDLE_FRAMES.get(enemy_id, 1))]
    sprites += [enemy(enemy_id, 0, pose) for pose in (ATTACK, HURT)]
    for sprite in sprites:
        cast_shadow(sprite)
    medallion(BattleStage.WREATH_RADIUS)


class BattleStage:
    """Draws and animates the fight itself; panels and menus are in ``battle_hud``."""

    # Screen-space feet positions of each combatant
    PLAYER_FEET = (196, 402)
    ENEMY_FEET = (566, 292)
    PLAYER_BODY = (12, -95)
    ENEMY_BODY = (0, -70)

    # Animation (ms and screen pixels), per design.md
    INTRO_MS = 700
    FLASH_MS = 220
    SLIDE_PX = 360
    LUNGE_MS = 240
    LUNGE = {PLAYER: (112, -40), ENEMY: (-70, 26)}   # how far each leaps at the other
    HIT_FLASH_MS = 320
    HIT_FLASH_ALPHA = 190           # the fighter still shows through the white
    SHAKE_PX = 4
    SHAKE_STEP_MS = 50
    BLINK_STEP_MS = 80
    CRIT_FLASH_MS = 160
    CRIT_FLASH_ALPHA = 130
    GLOW_MS = 420
    GLOW_ALPHA = 150
    ENEMY_IDLE_MS = 230
    ENEMY_POSE_MS = 420             # how long an enemy holds its attack or hurt pose
    STRUCK_MS = 420                 # how long Kallinos reels from a blow
    DEFEAT_FADE_MS = 700
    DEFEAT_HOP = (160, 50)          # the beaten enemy hops this far right / this high
    WREATH_POS = (424, 226)         # the victor's laurel wreath, behind the message
    WREATH_MS = 900
    WREATH_DROP = 46
    WREATH_WORD = "ΝΙΚΗ"
    WREATH_RADIUS = 78
    WREATH_MOTES = 12
    POPUP_MS = 900
    POPUP_LIFT = {PLAYER: 112, ENEMY: 66}   # numbers start this far above the body center
    POPUP_RISE = 34
    POPUP_SPREAD = (0, -26, 26, -12, 14)    # x offsets, so numbers of a flurry don't overlap
    NUMBER_SIZE, WORD_SIZE, CRIT_SIZE = 48, 30, 60
    SPARK_MS = 260
    SPARK_SPOT = {PLAYER: (24, -14), ENEMY: (-44, 16)}  # from the body center to where it is hit
    SPARK_EDGE = (74, 40, 34)
    SPARK_RAYS = 9
    SPARK_REACH = 34
    SPARK_FLECKS = 14
    HP_DRAIN_PER_MS = 0.02          # displayed HP catches up at this rate
    HP_LAG_DELAY_MS = 300           # the pale "damage" trail waits before shrinking

    HEAL_COLOR = (130, 220, 120)
    GUARD_COLOR = (150, 196, 240)
    POPUP_SHADOW = (40, 20, 24)

    def __init__(self, player: Player, views: dict[str, View], enemy_max_hp: int,
                 place: str | None = None) -> None:
        paint_ahead(player.look, self._weapon(player), views[ENEMY].sprite, place)
        self._player = player
        self._place = place             # where they fight, a key of ``backdrops.PLACES``
        self.sides = {
            PLAYER: Side(self.PLAYER_FEET, self.PLAYER_BODY, views[PLAYER], player.max_hp),
            ENEMY: Side(self.ENEMY_FEET, self.ENEMY_BODY, views[ENEMY], enemy_max_hp),
        }
        self.time = 0.0
        self._defeated_at: float | None = None
        self._crit_at = -math.inf
        self._popups: list[_Popup] = []
        self._sparks: list[_Spark] = []
        self._popup_count = 0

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
        self.sides[PLAYER].max_hp = self._player.max_hp
        self.show(views)

    def lunge(self, side: str) -> None:
        self.sides[side].lunge_at = self.time

    def hit(self, side: str, amount: int, crit: bool = False) -> None:
        """A blow lands: shake, flash, spark and the number."""
        self.sides[side].hit_at = self.time
        x, y = self.sides[side].center
        aside, down = self.SPARK_SPOT[side]
        self._sparks.append(_Spark((x + aside, y + down), self.time,
                                   self.SPARK_REACH * (2 if crit else 1)))
        if crit:
            self._crit_at = self.time
        self.popup(side, f"-{amount}", s.COLOR_TITLE_GOLD if crit else s.COLOR_WHITE,
                   self.CRIT_SIZE if crit else self.NUMBER_SIZE)

    def popup(self, side: str, text: str, color: tuple, size: int = NUMBER_SIZE) -> None:
        x, y = self.sides[side].center
        if not self._popups:
            self._popup_count = 0
        x += self.POPUP_SPREAD[self._popup_count % len(self.POPUP_SPREAD)]
        self._popup_count += 1
        self._popups.append(_Popup(text, color, (x, y - self.POPUP_LIFT[side]), self.time, size))

    def glow(self, side: str, color: tuple) -> None:
        """A short tint over a fighter: healed, guarding, blessed, cursed..."""
        self.sides[side].glow_at = self.time
        self.sides[side].glow_color = color

    def defeat_enemy(self) -> None:
        self._defeated_at = self.time

    # ── Update ───────────────────────────────────────────────────────────────

    def update(self, dt: float) -> None:
        self.time += dt
        for side in self.sides.values():
            self._update_hp_bar(side, dt)
        self._popups = [p for p in self._popups if self.time - p.born < self.POPUP_MS]
        self._sparks = [sp for sp in self._sparks if self.time - sp.born < self.SPARK_MS]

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
        self._draw_enemy(surface, slide)
        self._draw_player(surface, -slide)
        self._draw_sparks(surface)
        self._draw_popups(surface)

    def render_flash(self, surface: pygame.Surface) -> None:
        """White flashes over everything: the start of the fight and critical hits."""
        if self.time < self.FLASH_MS:
            draw_veil(surface, 255 * (1 - self.time / self.FLASH_MS), s.COLOR_WHITE)
        since_crit = self.time - self._crit_at
        if since_crit < self.CRIT_FLASH_MS:
            draw_veil(surface, self.CRIT_FLASH_ALPHA * (1 - since_crit / self.CRIT_FLASH_MS),
                      s.COLOR_WHITE)

    def _hit_offsets(self, side: str) -> tuple[int, int, bool]:
        """(x offset, y offset, flashing) for a fighter, from its own lunge or the hit it took."""
        fighter = self.sides[side]
        since_hit = self.time - fighter.hit_at
        if since_hit < self.HIT_FLASH_MS:
            shake = self.SHAKE_PX if int(since_hit // self.SHAKE_STEP_MS) % 2 else -self.SHAKE_PX
            return shake, 0, int(since_hit // self.BLINK_STEP_MS) % 2 == 0
        since_lunge = self.time - fighter.lunge_at
        if since_lunge < self.LUNGE_MS:
            far = math.sin(math.pi * since_lunge / self.LUNGE_MS)
            return round(far * self.LUNGE[side][0]), round(far * self.LUNGE[side][1]), False
        return 0, 0, False

    def _draw_body(self, surface: pygame.Surface, side: str, sprite: pygame.Surface,
                   rect: pygame.Rect, flash: bool) -> None:
        """The sprite, blinking white when hit or tinted by a glow."""
        surface.blit(sprite, rect)
        if flash:
            white = silhouette(sprite, s.COLOR_WHITE).copy()
            white.set_alpha(self.HIT_FLASH_ALPHA)
            surface.blit(white, rect)
            return
        fighter = self.sides[side]
        t = (self.time - fighter.glow_at) / self.GLOW_MS
        if t < 1:
            tint = silhouette(sprite, fighter.glow_color)
            tint.set_alpha(int(self.GLOW_ALPHA * math.sin(math.pi * t)))
            surface.blit(tint, rect)

    def _draw_shadow(self, surface: pygame.Surface, sprite: pygame.Surface, feet: tuple[int, int],
                     alpha: int = 255) -> None:
        """What a fighter throws on the ground; it stays down when the fighter hops."""
        shadow = cast_shadow(sprite)
        if alpha < 255:
            shadow = shadow.copy()
            shadow.set_alpha(alpha)
        left = feet[0] - sprite.get_width() // 2
        surface.blit(shadow, shadow.get_rect(bottomleft=(left, feet[1] + SHADOW_BELOW)))

    def _draw_wreath(self, surface: pygame.Surface) -> None:
        """Victory: a wreathed medallion sinks into view with golden motes around it."""
        if self._defeated_at is None:
            return
        since = self.time - self._defeated_at - self.DEFEAT_FADE_MS / 2
        t = ease_out(since / self.WREATH_MS)
        if t <= 0:
            return
        x, y = self.WREATH_POS
        y -= round((1 - t) * self.WREATH_DROP)
        prize = medallion(self.WREATH_RADIUS).copy()
        draw_shadowed_text(prize, self.WREATH_WORD, font(self.NUMBER_SIZE),
                           prize.get_rect().center, s.COLOR_TITLE_GOLD, anchor="center")
        prize.set_alpha(int(255 * t))
        surface.blit(prize, prize.get_rect(center=(x, y)))
        width = prize.get_width()
        draw_motes(surface, (x - width // 2, y + width // 2), (width, width * 1.2), self.time,
                   count=self.WREATH_MOTES, rise_ms=2600, sway=8, alpha=int(220 * t), glints=True)

    def _enemy_pose(self) -> str:
        foe = self.sides[ENEMY]
        if self.time - foe.hit_at < self.ENEMY_POSE_MS or self._defeated_at is not None:
            return HURT
        return ATTACK if self.time - foe.lunge_at < self.ENEMY_POSE_MS else IDLE

    def _draw_enemy(self, surface: pygame.Surface, slide: int) -> None:
        sprite_id = self.sides[ENEMY].view.sprite
        pose = self._enemy_pose()
        frame = (int(self.time // self.ENEMY_IDLE_MS) % ENEMY_IDLE_FRAMES.get(sprite_id, 1)
                 if pose == IDLE else 0)
        sprite = enemy(sprite_id, frame, pose)
        dx, dy, flash = self._hit_offsets(ENEMY)
        x, ground = self.ENEMY_FEET[0] + dx + slide, self.ENEMY_FEET[1] + dy
        if self._defeated_at is None:
            self._draw_shadow(surface, sprite, (x, ground))
            self._draw_body(surface, ENEMY, sprite, sprite.get_rect(midbottom=(x, ground)), flash)
            return
        # Turns round and hops away to the right, fading
        t = min(1.0, (self.time - self._defeated_at) / self.DEFEAT_FADE_MS)
        x += round(t * self.DEFEAT_HOP[0])
        hop = round(abs(math.sin(t * math.pi * 2)) * self.DEFEAT_HOP[1])
        alpha = int(255 * (1 - t))
        self._draw_shadow(surface, sprite, (x, ground), alpha)
        sprite = pygame.transform.flip(sprite, True, False)
        sprite.set_alpha(alpha)
        self._draw_body(surface, ENEMY, sprite, sprite.get_rect(midbottom=(x, ground - hop)), flash)

    @staticmethod
    def _weapon(player: Player) -> str | None:
        weapon = player.inventory.weapon
        return weapon["id"] if weapon else None

    def _player_pose(self) -> str:
        me = self.sides[PLAYER]
        if self.time - me.hit_at < self.STRUCK_MS or me.view.hp <= 0:
            return STRUCK
        return (STRIKE if self.LUNGE_MS / 2 <= self.time - me.lunge_at < self.LUNGE_MS * 2
                else READY)

    def _draw_player(self, surface: pygame.Surface, slide: int) -> None:
        dx, dy, flash = self._hit_offsets(PLAYER)
        body = battle_pose(self._player.look, self._player_pose(), self._weapon(self._player))
        feet = self.PLAYER_FEET[0] + dx + slide, self.PLAYER_FEET[1] + dy
        self._draw_shadow(surface, body, feet)
        self._draw_body(surface, PLAYER, body, body.get_rect(midbottom=feet), flash)

    def _draw_sparks(self, surface: pygame.Surface) -> None:
        """Slim rays that let go of the middle, and flecks thrown further out."""
        for spark in self._sparks:
            t = (self.time - spark.born) / self.SPARK_MS
            x, y = spark.pos
            rays = []
            for i in range(self.SPARK_RAYS):
                a = i * math.tau / self.SPARK_RAYS + 0.3
                far = spark.reach * (0.65 + 0.35 * (i % 2)) * ease_out(t * 1.4)
                near, wide = far * min(0.95, 0.12 + t), 3.6 * (1 - t)
                cos, sin, middle = math.cos(a), math.sin(a), near + (far - near) * 0.35
                rays.append([(round(x + cos * along - sin * aside), round(y + sin * along
                                                                         + cos * aside))
                             for along, aside in ((near, 0), (middle, wide), (far, 0),
                                                  (middle, -wide))])
            for ray in rays:
                pygame.draw.polygon(surface, self.SPARK_EDGE, ray, 3)
            for ray in rays:
                pygame.draw.polygon(surface, s.COLOR_WHITE if t < 0.4 else s.COLOR_TITLE_GOLD, ray)
            for i in range(self.SPARK_FLECKS):
                a, speed = i * 2.4, 0.8 + 0.7 * (i * 0.618 % 1)
                far = spark.reach * speed * ease_out(t)
                size = 2 if i % 3 and t < 0.6 else 1
                surface.fill(s.COLOR_TITLE_GOLD if i % 2 else s.COLOR_WHITE,
                             (round(x + math.cos(a) * far),
                              round(y + math.sin(a) * far + 14 * t * t), size, size))

    def _draw_popups(self, surface: pygame.Surface) -> None:
        for popup in self._popups:
            t = (self.time - popup.born) / self.POPUP_MS
            x, y = popup.pos
            rise = round(ease_out(t * 2) * self.POPUP_RISE)
            alpha = int(255 * min(1.0, (1 - t) * 3))
            text_font = font(popup.size)
            label = text_font.render(popup.text, True, popup.color)
            rect = label.get_rect(center=(x, y - rise))
            shadow = text_font.render(popup.text, True, self.POPUP_SHADOW)
            shadow.set_alpha(alpha)
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)):
                surface.blit(shadow, rect.move(dx, dy))
            label.set_alpha(alpha)
            surface.blit(label, rect)
