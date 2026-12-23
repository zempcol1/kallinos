"""Turn-based combat screen — Harry Potter GBC/GBA style.

This state runs the flow: choosing, playing a round back, victory, defeat.
The rules live in ``systems/battle.py``, the fighters and their animations in
``ui/battle_stage.py``, the panels and menus in ``ui/battle_hud.py``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame

import settings as s
from game.state_machine import State
from systems import content, controls
from systems.battle import ENEMY, PLAYER, Battle, Event
from systems.rewards import Reward
from systems.sprites.backdrops import GARDEN
from ui import battle_hud as hud
from ui.battle_hud import Row
from ui.battle_motions import MOTIONS, motion_for
from ui.battle_stage import BattleStage
from ui.menu import Menu
from ui.rewards import LevelCard, Reveal, Spoils

if TYPE_CHECKING:
    from game.game import Game


class Combat(State):
    """Turn-based combat.

    Push with params:
        {
            "enemy": Enemy instance,
            "player": Player reference,
            "place": str (default "garden") — a key of ``backdrops.PLACES``,
            "can_flee": bool (default True),
            "hint": str | None — shown until the first action,
            "on_victory": callable | None — called after a win, once this
                          state has popped,
            "on_flee": callable | None — the same after getting away,
        }

    Defeat goes to the Game Over screen.
    """

    ATTACK, SKILLS, DEFEND, ITEM, FLEE = "Attack", "Skills", "Defend", "Item", "Flee"
    ACTIONS = (ATTACK, SKILLS, DEFEND, ITEM, FLEE)
    BACK = "Back"

    # Phases
    PHASE_INTRO = "intro"
    PHASE_CHOOSE = "choose"         # the action menu
    PHASE_LIST = "list"             # the skill or item list
    PHASE_PLAYBACK = "playback"     # showing what happened in the round
    PHASE_VICTORY = "victory"
    PHASE_LEVEL_UP = "level_up"
    PHASE_DEFEAT = "defeat"

    # How long an event stays before the next one (ms); confirm skips ahead
    MESSAGE_MS = 1200
    RESULT_MS = 780                 # a number or effect without a text of its own
    FLURRY_MS = 320                 # between results that the motion has no moment for
    RESULTS = ("hit", "miss", "heal", "guard")
    MUSIC_STOP_MS = 300

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self._battle: Battle | None = None
        self._stage: BattleStage | None = None
        self._actions = Menu(game.audio, self.ACTIONS)
        self._list = Menu(game.audio)
        self._rows: list[Row] = []                          # what the list menu shows...
        self._row_actions: list[Callable[[], None]] = []    # ...and does
        self._on_victory: Callable[[], None] | None = None
        self._on_flee: Callable[[], None] | None = None
        self._hint: str | None = None
        self._phase = self.PHASE_INTRO
        self._events: list[Event] = []      # still to be shown
        self._hold = 0.0                    # ms until the next event
        self._message = ""
        self._message_timer = 0.0           # ms a note in the menu phase stays up
        self._reward: Reward | None = None
        self._shown: Reveal | None = None   # the spoils or level card on screen
        self._level = 1                     # as shown: it rises with the bar of the spoils

    def enter(self, params: dict | None = None) -> None:
        params = params or {}
        battle = Battle(params["player"], params["enemy"], params.get("can_flee", True))
        self._battle = battle
        self._stage = BattleStage(battle.player, battle.enemy, battle.views(),
                                  params.get("place", GARDEN), self.game.audio.play)
        self._actions.reset()
        self._on_victory = params.get("on_victory")
        self._on_flee = params.get("on_flee")
        self._hint = params.get("hint")
        self._phase = self.PHASE_INTRO
        self._events = []
        self._hold = 0.0
        self._message = ""
        self._message_timer = 0.0
        self._reward = None
        self._shown = None
        self._level = battle.player.level
        self.game.audio.play_music("battle")
        self.game.audio.play("swoosh")

    # ── Input: choosing ──────────────────────────────────────────────────────

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        for event in events:
            if self.game.state_machine.current is not self:
                return      # an earlier key of this frame closed the fight
            if self._phase == self.PHASE_CHOOSE:
                if self._actions.handle(event):
                    self._choose_action(self._actions.choice)
            elif self._phase == self.PHASE_LIST:
                if controls.goes_back(event):
                    self._close_list()
                elif self._list.handle(event):
                    self._row_actions[self._list.selected]()
            elif not controls.confirms(event):
                continue
            elif self._phase == self.PHASE_PLAYBACK:
                self._hold = 0.0
            elif self._phase in (self.PHASE_VICTORY, self.PHASE_LEVEL_UP):
                if self._shown.done:
                    self._next_level_up()
                else:
                    self._shown.finish()
            elif self._phase == self.PHASE_DEFEAT:
                self._finish()

    def _choose_action(self, action: str) -> None:
        if action == self.ATTACK:
            self._play(self._battle.attack())
        elif action == self.DEFEND:
            self._play(self._battle.defend())
        elif action == self.SKILLS:
            self._open_skills()
        elif action == self.ITEM:
            self._open_items()
        elif not self._battle.can_flee:
            self._refuse("Your legs won't move!")
        else:
            self._play(self._battle.flee())

    def _open_skills(self) -> None:
        skills = [content.skills()[skill_id] for skill_id in self._battle.player.skills]
        rows = [Row(skill["name"], str(skill.get("cost", 0)), self._battle.can_afford(skill),
                    skill["description"]) for skill in skills]
        self._open_list(rows, [lambda skill=skill: self._use_skill(skill) for skill in skills],
                        empty="You don't know any skills yet!")

    def _use_skill(self, skill: dict) -> None:
        if self._battle.can_afford(skill):
            self._play(self._battle.use_skill(skill))
        else:
            self._refuse("Not enough Menos!")

    def _open_items(self) -> None:
        stacks = self._battle.player.inventory.stacks("consumable")
        rows = [Row(item["name"], f"x{count}", description=item.get("description", ""))
                for item, count in stacks]
        self._open_list(rows, [lambda item=item: self._play(self._battle.use_item(item))
                               for item, _ in stacks], empty="No items to use!")

    def _open_list(self, rows: list[Row], actions: list[Callable[[], None]], empty: str) -> None:
        """Show a list to pick from; "Back" is always the last row."""
        if not rows:
            self._refuse(empty)
            return
        self._rows = [*rows, Row(self.BACK)]
        self._row_actions = [*actions, self._close_list]
        self._list.reset([row.label for row in self._rows])
        self._message_timer = 0.0
        self._phase = self.PHASE_LIST

    def _close_list(self) -> None:
        self._phase = self.PHASE_CHOOSE

    def _refuse(self, reason: str) -> None:
        """The choice isn't possible: say why and let the player choose again."""
        self._message = reason
        self._message_timer = self.MESSAGE_MS
        self.game.audio.play("deny")

    # ── Playing back a round ─────────────────────────────────────────────────

    def _play(self, events: list[Event]) -> None:
        """Show a round's events one by one, then see how the fight stands."""
        self._events = events
        self._hint = None
        self._phase = self.PHASE_PLAYBACK
        self._next_event()

    def _next_event(self) -> None:
        if not self._events:
            self._stage.show(self._battle.views())
            self._round_over()
            return
        event = self._events.pop(0)
        if event.text:
            self._message = event.text
        self._stage.show(event.views)
        self._show(event)
        following = self._events[0] if self._events else None
        if following and following.kind == "miss":
            self._stage.dodge(following.side)
        self._hold = self._hold_for(event, following)

    def _hold_for(self, event: Event, following: Event | None) -> float:
        """How long an event stays: until the next hit of the motion lands, or long enough
        to read it and for everybody to be back in their place."""
        if following and following.kind in self.RESULTS:
            due = self._stage.until_landing(self._doer(following))
            return self.FLURRY_MS if due is None else due
        shown = self.RESULT_MS if event.kind in self.RESULTS else self.MESSAGE_MS
        return max(shown, self._stage.busy)

    @staticmethod
    def _doer(result: Event) -> str:
        """Whose action a result belongs to: hits come from the other side."""
        if result.kind in ("hit", "miss"):
            return PLAYER if result.side == ENEMY else ENEMY
        return result.side

    def _show(self, event: Event) -> None:
        """The animation and sound of one event."""
        stage, side = self._stage, event.side
        sound = event.sound
        if event.kind in self.RESULTS:
            stage.land(self._doer(event))
        if event.kind == "act":
            stage.act(side, motion_for(event.action, side), sound)
            sound = None                # the motion knows when
        elif event.kind == "hit":
            stage.hit(side, event.amount, event.crit)
            sound = "crit" if event.crit else "hit" if side == ENEMY else "hurt"
        elif event.kind == "miss":
            stage.miss(side)
            stage.popup(side, "Miss", s.COLOR_TEXT_LIGHT, stage.WORD_SIZE)
            sound = "miss"
        elif event.kind == "heal":
            stage.popup(side, f"+{event.amount}", stage.HEAL_COLOR)
            stage.glow(side, stage.HEAL_GLOW)
            sound = "heal"
        elif event.kind == "guard":
            stage.glow(side, stage.GUARD_COLOR)
            sound = "guard"
        elif event.kind == "status":
            stage.glow(side, s.COLOR_SAND)
            sound = "status"
        elif event.kind == "tick" and event.amount:
            stage.hit(side, event.amount, blow=False)
            sound = "hurt"
        elif event.kind == "phase":
            stage.glow(side, s.COLOR_TITLE_GOLD)
            sound = event.sound or "chime"
        elif event.kind == "flee":
            stage.act(side, MOTIONS["flee" if event.amount else "balk"])
        if sound:
            self.game.audio.play(sound)

    def _round_over(self) -> None:
        self._message = ""
        if self._battle.won:
            self._win()
        elif self._battle.lost:
            self._phase = self.PHASE_DEFEAT
            self._message = "You collapse... everything goes dark."
            self.game.audio.stop_music(self.MUSIC_STOP_MS)
            self.game.audio.play("defeat")
        elif self._battle.fled:
            self._finish()
        elif self._battle.player_stunned:
            self._play(self._battle.wait())
        else:
            self._phase = self.PHASE_CHOOSE
            self._actions.reset()

    # ── The end ──────────────────────────────────────────────────────────────

    def _win(self) -> None:
        self._reward = self._battle.claim_reward()
        self._shown = Spoils(self._battle.enemy.defeat_text, self._reward, self.game.audio.play)
        self._phase = self.PHASE_VICTORY
        self._stage.defeat_enemy()
        self.game.audio.stop_music(self.MUSIC_STOP_MS)
        self.game.audio.play("victory")

    def _next_level_up(self) -> None:
        """After the spoils: one card per level gained, then leave."""
        if self._phase == self.PHASE_LEVEL_UP:
            self._reward.level_ups.pop(0)
        if not self._reward.level_ups:
            self._finish()
            return
        self._phase = self.PHASE_LEVEL_UP
        self._stage.level_up(self._battle.views())
        self._shown = LevelCard(self._reward.level_ups[0], self.game.audio.play)
        self.game.audio.play("level_up")

    def _finish(self) -> None:
        """Leave combat: Game Over after a defeat, else back to the state below."""
        machine = self.game.state_machine
        machine.pop()
        if self._battle.lost:
            machine.change("game_over")
            return
        then = self._on_victory if self._battle.won else self._on_flee
        if then:
            then()

    # ── Update & rendering ───────────────────────────────────────────────────

    def update(self, dt: float) -> None:
        self._stage.update(dt)
        if self._shown:
            self._shown.update(dt)
        if self._phase == self.PHASE_VICTORY:
            self._level = self._shown.level         # the name plate follows the bar
        self._message_timer = max(0.0, self._message_timer - dt)
        if self._phase == self.PHASE_INTRO and self._stage.intro_done:
            self._phase = self.PHASE_CHOOSE
        elif self._phase == self.PHASE_PLAYBACK:
            self._hold -= dt
            if self._hold <= 0:
                self._next_event()

    def render(self, surface: pygame.Surface) -> None:
        stage = self._stage
        stage.render(surface)
        if self._phase != self.PHASE_INTRO:
            self._render_hud(surface)
        stage.render_flash(surface)

    def _render_hud(self, surface: pygame.Surface) -> None:
        stage, battle = self._stage, self._battle
        if not self._shown:                             # it is gone when the spoils come
            hud.draw_enemy_panel(surface, battle.enemy, stage.sides[ENEMY])
        hud.draw_player_panel(surface, battle.player, self._level, stage.sides[PLAYER])

        note_up = self._message_timer > 0
        if self._phase == self.PHASE_CHOOSE:
            disabled = set() if battle.can_flee else {self.FLEE}
            hud.draw_action_menu(surface, self._actions, disabled, stage.time)
            if note_up:
                hud.draw_message(surface, self._message, hud.ACTION_PANEL.left - 10)
            if self._hint:
                hud.draw_hint(surface, self._hint)
        elif self._phase == self.PHASE_LIST:
            hud.draw_list_menu(surface, self._list, self._rows, stage.time)
            if note_up:
                hud.draw_message(surface, self._message, hud.LIST_PANEL.left - 10)
        elif self._shown:
            self._shown.draw(surface)
        elif self._message:
            hud.draw_message(surface, self._message, prompt=self._phase == self.PHASE_DEFEAT)
