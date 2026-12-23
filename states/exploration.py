"""Exploration state — the overworld: map, player, NPCs, pickups, map scripts."""

from __future__ import annotations

import functools
import math
from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame

import settings as s
from entities.enemy import Enemy
from entities.find import Find
from entities.interactable import Interactable
from entities.item_pickup import ItemPickup
from entities.npc import NPC
from entities.player import Player
from entities.prop import Prop
from entities.reactions import Line, Lines, spoken
from entities.warp import Warp
from game.state_machine import State
from story import MapScript
from systems import content, controls, progression, rewards, save
from systems.ambience import Ambience
from systems.camera import Camera
from systems.map_system import TileMap
from systems.preload import paint_face, paint_walk
from systems.progression import STAT_NAMES, LevelUp
from systems.quests import ADVANCED, COMPLETED, STARTED, QuestLog
from systems.sprites import Look, interact_bubble
from ui.battle_stage import paint_ahead
from ui.effects import ScreenFade
from ui.toasts import Toast, Toasts
from ui.widgets import draw_fade_strip, draw_shadowed_text, font

if TYPE_CHECKING:
    from game.game import Game


class Exploration(State):
    """Generic map mode. Story logic lives in the map's ``MapScript``.

    Enter with params: ``{"map": "<map name>", "spawn": "<spawn name>"}``
    (default: the session's current map and the map's ``player_start``). The
    player comes from ``game.session`` so stats, inventory and story flags
    persist across maps.
    """

    uses_mouse = False
    PROMPT_BOB_MS = 300   # interaction bubble bob period
    HUD_STRIP = 36        # height of the soft dark bands behind HUD text
    HUD_MARGIN = (14, 8)  # location text offset from the top-left corner
    HUD_DIAMOND = 5       # half-size of the gold diamond before the location
    HUD_SHOW_MS = 9000    # how long HUD text stays after arriving, then the picture is free...
    HUD_STILL_MS = 10000  # ...until the player has stood still for this long
    HUD_FADE_MS = 700
    STEP_FRAMES = (1, 4)  # walk-cycle frames where a foot touches down
    GRASS_STEP_VOLUME = 0.5
    QUEST_NEWS = {STARTED: ("New quest", "quest_new"), ADVANCED: ("Quest", "quest_step"),
                  COMPLETED: ("Quest complete", "quest_done")}      # heading, sound
    CONTROLS_HINT = "WASD / Arrows  move     E / Enter  interact     M  sound     Esc  menu"

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self.tile_map: TileMap | None = None
        self._camera: Camera | None = None
        self._npcs: list[NPC] = []
        self._pickups: list[ItemPickup] = []
        self._script: MapScript | None = None
        self._ambience: Ambience | None = None
        self._target: Interactable | None = None   # what the interact key would use now
        self._shut_warp: Warp | None = None        # locked way the player was just told about
        self._music: str | None = None             # the map's track, or a script's choice
        self._prompt_timer = 0.0
        self._hud = 1.0                 # opacity of the HUD text
        self._hud_left = 0.0            # ms it still shows without a reason
        self._still = 0.0               # ms since the player last moved
        self._step_frame = 0
        self._toasts = Toasts(game.audio.play)
        self._finds: list[Find] = []    # just found, on their way into the bag
        self._then: list = []           # script commands to play on arrival (trying things out)
        self._quests = QuestLog(game.session)
        self._fighter: tuple[Look, str | None] | None = None    # as painted ahead for fights
        self._fade = ScreenFade()

    @property
    def player(self) -> Player:
        return self.game.session.player

    @property
    def _on_top(self) -> bool:
        """Whether nothing (a dialogue, a fight, the pause menu) is open over the map."""
        return self.game.state_machine.current is self

    def enter(self, params: dict | None = None) -> None:
        params = params or {}
        session = self.game.session
        map_name = params.get("map", session.current_map)
        spawn_name = params.get("spawn")

        self.tile_map = TileMap.load(map_name, session.check)
        self._camera = Camera(self.tile_map.pixel_width, self.tile_map.pixel_height)

        spawn = self.tile_map.spawn(spawn_name)
        self.player.place(spawn.x, spawn.y)
        self.player.facing = spawn.facing
        self.player.stop()
        self._stand_at(params.get("position"))
        self._camera.follow(self.player.x, self.player.y)
        traveled = map_name != session.current_map
        session.checkpoint(map_name, spawn_name)
        if traveled and not session.trial:
            self.game.save_game(save.AUTO)

        self._npcs = [NPC.from_data(nd) for nd in self.tile_map.npc_data]
        self._pickups = [ItemPickup(pd["item_id"], pd["x"], pd["y"], pd.get("id"))
                         for pd in self.tile_map.item_pickup_data]
        self._remove_taken()

        self._ambience = Ambience(self.tile_map.ambience, self.tile_map.props, map_name)
        self._target = None
        self._shut_warp = None
        self._hud, self._hud_left, self._still = 1.0, self.HUD_SHOW_MS, 0.0
        self._step_frame = 0
        self._finds = []
        self._then = params.get("then", [])
        self._quests = QuestLog(session)
        self.set_music(self.tile_map.music)
        self.game.audio.play_soundscape(self.tile_map.soundscape)

        self._script = MapScript(self)
        self._script.on_load()
        self._look_ahead()
        self._fade.fade_in(self._on_faded_in)

    def exit(self) -> None:
        """Another state takes over. (Messages do come along through a door, see change_map.)"""
        self._toasts.clear()

    def _look_ahead(self) -> None:
        """Have what may come next painted in the background: steps, faces, fights, maps."""
        people = [functools.partial(paint_walk, self.player.look, self.player.stature),
                  *(functools.partial(paint_face, look) for look in self._speaker_looks().values())]
        self._fighter = self.player.look, self.player.weapon_id
        fights = [functools.partial(paint_ahead, *self._fighter, enemy.sprites,
                                    self._battle_place(enemy))
                  for enemy in map(self._enemy, sorted(self._script.fights))]
        ways = [warp.to_map for warp in self.tile_map.warps] + sorted(self._script.destinations)
        self.game.preloader.want(
            ((name, self.game.session.check) for name in dict.fromkeys(ways)), people + fights)

    def resume(self) -> None:
        """Back from an overlay (combat changes the music): the scene's track again."""
        self.game.audio.play_music(self._music)

    def _stand_at(self, position: list | None) -> None:
        """Back to where a manual save was made, unless nobody can stand there any more."""
        if not position:
            return
        player, tile_map = self.player, self.tile_map
        spawn = player.x, player.y, player.facing
        player.x, player.y, player.facing = position
        inside = pygame.Rect(0, 0, tile_map.pixel_width, tile_map.pixel_height)
        if not inside.contains(player.rect) or player.rect.collidelist(tile_map.collisions) != -1:
            player.x, player.y, player.facing = spawn

    @property
    def can_save(self) -> bool:
        """Not in the middle of a scripted scene, which a save could not pick up again."""
        return not self.script_running

    def set_music(self, track: str | None) -> None:
        """Play a track until the map is left, also after dialogue and fights (None: silence)."""
        self._music = track
        self.game.audio.play_music(track)

    def _on_faded_in(self) -> None:
        session = self.game.session
        visited = f"visited:{self.tile_map.name}"
        if self.tile_map.intro_toast and not session.get_flag(visited):
            self.show_toast(self.tile_map.intro_toast)
        session.set_flag(visited)
        self._script.on_start()
        if self._then:
            self.run_script(self._then)

    # ── Helpers for map scripts and interactables ────────────────────────────

    def change_map(self, map_name: str, spawn: str | None = None) -> None:
        """Fade out and arrive on another map, at one of its named spawns."""
        self.fade_out(lambda: self.enter({"map": map_name, "spawn": spawn}))

    def run_script(self, script: str | list, on_done: Callable[[], None] | None = None) -> None:
        """Play a story script: its name in this map's script file, or a list of commands."""
        self.player.stop()
        self._script.run(script, on_done)

    @property
    def script_running(self) -> bool:
        """Whether the story is in charge: the player can't move or interact."""
        return self._script.running

    def mark_taken(self, thing: ItemPickup | Prop) -> None:
        """Remember that a pickup, fig tree or chest is used up, also after leaving the map."""
        self.game.session.set_flag(self._taken_flag(thing))

    def _taken_flag(self, thing: ItemPickup | Prop) -> str:
        return f"taken:{self.tile_map.name}:{thing.world_id}"

    def _remove_taken(self) -> None:
        """Arriving on a map: what was taken on an earlier visit stays taken."""
        taken = self.game.session.get_flag
        self._pickups = [p for p in self._pickups if not taken(self._taken_flag(p))]
        for prop in self.tile_map.props:
            if prop.can_harvest and taken(self._taken_flag(prop)):
                prop.pick()

    def get_npc(self, npc_id: str) -> NPC | None:
        for npc in self._npcs:
            if npc.id == npc_id:
                return npc
        return None

    def show_toast(self, text: str, sound: str | None = None, heading: str = "",
                   note: str = "") -> None:
        """Show a short message at the top; a second one waits for its turn, with its sound."""
        self._toasts.show(Toast(text, sound, heading, note))

    def give_item(self, item_id: str, count: int = 1, text: str = "Received {name}",
                  sound: str = "pickup", found_at: tuple[int, int] | None = None) -> None:
        """The player gets something, holds it up and is told so.

        ``found_at`` is where it lay on the map; without it, it was handed to him.
        """
        self.player.inventory.collect(item_id, count)
        self._show_item(item_id, text, sound, found_at)

    def _show_item(self, item_id: str, text: str = "Received {name}", sound: str = "pickup",
                   found_at: tuple[int, int] | None = None) -> None:
        self._finds.append(Find(item_id, found_at or self.player.sprite_rect.center, self.player))
        self.show_toast(text.format(name=content.items()[item_id]["name"]), sound)

    def give_xp(self, amount: int) -> None:
        """XP earned outside of a fight; says so if it brings a new level."""
        self._show_growth(progression.gain_xp(self.player, amount))

    def _show_growth(self, level_ups: list[LevelUp]) -> None:
        for level_up in level_ups:
            grown = "   ".join(f"{STAT_NAMES[stat]} +{new - old}"
                               for stat, (old, new) in level_up.stats.items())
            self.show_toast(f"Level {level_up.level}!", "level_up", note=grown,
                            heading=level_up.grown or "You are getting stronger")
            for skill_id in level_up.skills:
                self.show_toast(f"New skill: {content.skills()[skill_id]['name']}")

    def push_dialogue(self, lines: Lines,
                      on_complete: Callable[[], None] | None = None) -> None:
        """Show dialogue; ``on_complete`` is called once the last line is dismissed."""
        self._push("dialogue", {"lines": lines, "on_complete": on_complete,
                                "looks": self._speaker_looks()})

    def push_choice(self, question: Line, options: list[str],
                    on_choice: Callable[[int], None]) -> None:
        """Ask the player something; ``on_choice`` gets the index of their answer."""
        self._push("dialogue", {"lines": [question], "options": options, "on_choice": on_choice,
                                "looks": self._speaker_looks()})

    def _speaker_looks(self) -> dict[str, Look]:
        """Speaker name -> Look, so the dialogue box can show their portraits."""
        looks = {npc.name: npc.look for npc in self._npcs}
        looks[self.player.name] = self.player.look
        return looks

    def start_combat(self, enemy_id: str, can_flee: bool = True, hint: str | None = None,
                     on_victory: Callable[[], None] | None = None,
                     on_flee: Callable[[], None] | None = None) -> None:
        """Fight an enemy from enemies.json; afterwards one of the callbacks is called.

        A defeat leaves for the Game Over screen, so the map never hears of it.
        """
        enemy = self._enemy(enemy_id)
        self._push("combat", {
            "player": self.player,
            "enemy": enemy,
            "place": self._battle_place(enemy),
            "can_flee": can_flee,
            "hint": hint,
            "on_victory": on_victory,
            "on_flee": on_flee,
        })

    @staticmethod
    def _enemy(enemy_id: str) -> Enemy:
        return Enemy(content.enemies()[enemy_id])

    def _battle_place(self, enemy: Enemy) -> str:
        return enemy.place or self.tile_map.battle_place

    def fade_out(self, callback: Callable[[], None]) -> None:
        """Fade to black, then call ``callback``."""
        self._fade.fade_out(callback)

    def fade_in(self, callback: Callable[[], None]) -> None:
        """Bring the map back after a ``fade_out``, then call ``callback``."""
        self._fade.fade_in(callback)

    def _push(self, state_name: str, params: dict) -> None:
        """Push an overlay state (dialogue/combat), freezing the player in place."""
        self.player.stop()
        self.game.state_machine.push(state_name, params)

    # ── Input & update ───────────────────────────────────────────────────────

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        if self._fade.active:
            return  # No input during fades

        for key in controls.pressed_keys(events):
            if not self._on_top:
                return      # an earlier key of this frame has opened something
            if key in controls.CANCEL:
                self._push("pause_menu", {"scene": self})
            elif key in controls.INTERACT and not self.script_running:
                target = self._find_target()
                if target is not None:
                    target.interact(self)

    def _find_target(self) -> Interactable | None:
        """The closest pickup, person or object the player can use from here."""
        candidates: list[Interactable] = [*self._pickups, *self._npcs, *self.tile_map.props,
                                          *self.tile_map.flat_things]
        reach = pygame.Vector2(self.player.reach_rect().center)
        return min((thing for thing in candidates if thing.in_reach(self.player)),
                   key=lambda thing: reach.distance_squared_to(thing.interaction_rect().center),
                   default=None)

    def _check_warps(self) -> None:
        """Walk through doors and map edges, or be told that the way is shut."""
        warp = next((w for w in self.tile_map.warps if w.entered_by(self.player)), None)
        if warp is None:
            if not any(self.player.rect.colliderect(w.zone) for w in self.tile_map.warps):
                self._shut_warp = None
            return
        if self.game.session.check(warp.condition):
            if warp.sound:
                self.game.audio.play(warp.sound)
            self.player.stop()
            self._target = None
            self.change_map(warp.to_map, warp.to_spawn)
        elif warp is not self._shut_warp:
            self._shut_warp = warp      # say it once, not on every frame at the door
            if warp.locked:
                self.push_dialogue(spoken(warp.locked))

    def update(self, dt: float) -> None:
        if self._fade.active:
            self._fade.update(dt)
            return
        self.game.session.play_time += dt

        if self.script_running:
            self.player.follow_path(dt)
            self._target = None
        elif self._on_top:
            self._walk(dt)
            self._target = self._find_target()
            self._check_warps()
        self._prompt_timer += dt
        self._update_hud(dt)

        sprite_rect, feet_y = self.player.sprite_rect, self.player.depth
        for prop in self.tile_map.props:
            prop.update_fade(sprite_rect, feet_y)
        self._script.update_camera(self._camera)
        self._update_footsteps()
        view = pygame.Rect(self._camera.x, self._camera.y, s.SCREEN_WIDTH, s.SCREEN_HEIGHT)
        self._ambience.update(dt, view)
        for pickup in self._pickups:
            pickup.update(dt)
        if self._finds:                 # one after the other
            self._finds[0].update(dt)
            if self._finds[0].done:
                self._finds.pop(0)
        for npc in self._npcs:
            npc.follow_path(dt)
        if not self._fade.active:       # not while leaving through a door
            self._script.update(dt)
        self._update_quests()
        if self._fighter != (self.player.look, self.player.weapon_id):
            self._look_ahead()          # grown up or armed anew, he has to be painted again

    def _walk(self, dt: float) -> None:
        """Let the player walk as the held keys say."""
        # NPCs block, except one already overlapping the player (no getting stuck)
        feet = self.player.rect
        blockers = [npc.rect for npc in self._npcs
                    if npc.visible and not npc.rect.colliderect(feet)]
        self.player.handle_input(pygame.key.get_pressed(), dt, self.tile_map.collisions + blockers)

    def _update_hud(self, dt: float) -> None:
        """Leave the picture to itself while the player is on the move."""
        self._still = 0.0 if self.player.moving else self._still + dt
        self._hud_left -= dt
        wanted = self._hud_left > 0 or self._still > self.HUD_STILL_MS
        self._hud = min(1.0, max(0.0, self._hud + (dt if wanted else -dt) / self.HUD_FADE_MS))

    def _update_quests(self) -> None:
        """Announce quest progress and hand out rewards."""
        for event in self._quests.refresh():
            quest, (heading, sound) = event.quest, self.QUEST_NEWS[event.kind]
            reward = quest.get("reward", {}) if event.kind == COMPLETED else {}
            note = "   ".join(f"+{reward[gain]} {name}" for gain, name in
                              (("xp", "XP"), ("drachma", "drachma")) if reward.get(gain))
            if event.kind == ADVANCED:
                note = self._quests.goal(quest)
            self.show_toast(quest["title"], sound, heading, note)
            gained = rewards.receive(self.player, reward)
            self._show_growth(gained.level_ups)
            for item_id in gained.items:
                self._show_item(item_id)

    def _update_footsteps(self) -> None:
        """Each time a foot lands, kick up dust on bare ground."""
        frame = self.player.frame if self.player.moving else 0
        if frame != self._step_frame and frame in self.STEP_FRAMES:
            feet = self.player.rect
            bare = self.tile_map.is_bare(feet.centerx, feet.bottom)
            if bare:
                self._ambience.dust(feet.centerx, feet.bottom - 2)
            # Steps sound firmer on bare ground than on grass
            self.game.audio.play("step" if frame == self.STEP_FRAMES[0] else "step_alt",
                                 1.0 if bare else self.GRASS_STEP_VOLUME)
        self._step_frame = frame

    # ── Rendering ────────────────────────────────────────────────────────────

    def render(self, surface: pygame.Surface) -> None:
        cam_x, cam_y = self._camera.x, self._camera.y

        # Clear first: maps smaller than the screen don't cover it
        surface.fill(s.COLOR_BLACK)
        self.tile_map.render(surface, cam_x, cam_y)

        # Props and characters back-to-front, so lower ones overlap higher ones
        entities = [*self.tile_map.props, *self._pickups, *self._npcs, self.player]
        for entity in sorted(entities, key=lambda e: e.depth):
            entity.render(surface, cam_x, cam_y)

        surface.set_clip(pygame.Rect(-cam_x, -cam_y,           # no light beside a small map
                                     self.tile_map.pixel_width, self.tile_map.pixel_height))
        self._ambience.render(surface, cam_x, cam_y)
        self._ambience.render_light(surface)
        surface.set_clip(None)
        self._script.render(surface, cam_x, cam_y)
        if self._finds:
            self._finds[0].render(surface, cam_x, cam_y)
        if self._on_top:
            if self._target is not None:
                self._render_prompt(surface, cam_x, cam_y)
            self._render_hud(surface, show_controls=not self.script_running)

        self._toasts.render(surface)
        self._fade.render(surface)

    def _render_prompt(self, surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        """A bobbing speech bubble over whatever the interact key would use."""
        x, y = self._target.prompt_anchor
        bubble = interact_bubble()
        bob = round(math.sin(self._prompt_timer / self.PROMPT_BOB_MS) * 2)
        surface.blit(bubble, bubble.get_rect(midbottom=(x - cam_x, y - cam_y + bob)))

    def _render_hud(self, surface: pygame.Surface, show_controls: bool) -> None:
        """Where we are and what to do (top), the keys (bottom)."""
        if not self._hud:
            return
        size = s.SCREEN_WIDTH, self.HUD_STRIP
        x, y = self.HUD_MARGIN

        band = pygame.Surface(size, pygame.SRCALPHA)
        draw_fade_strip(band, band.get_rect())
        r = self.HUD_DIAMOND
        cy = y + 8
        pygame.draw.polygon(band, s.COLOR_ACCENT_GOLD,
                            [(x, cy - r), (x + r, cy), (x, cy + r), (x - r, cy)])
        draw_shadowed_text(band, self.tile_map.display_name, font(24), (x + 12, y))
        active = self._quests.active
        if active:                                      # the goal of the first running quest
            draw_shadowed_text(band, self._quests.goal(active[0]), font(22),
                               (s.SCREEN_WIDTH - x, y), s.COLOR_SAND, anchor="topright")
        band.set_alpha(round(255 * self._hud))
        surface.blit(band, (0, 0))

        if show_controls:
            band = pygame.Surface(size, pygame.SRCALPHA)
            draw_fade_strip(band, band.get_rect(), fade_down=False)
            draw_shadowed_text(band, self.CONTROLS_HINT, font(22), (x, self.HUD_STRIP - 22),
                               s.COLOR_TEXT_DIM)
            band.set_alpha(round(255 * self._hud))
            surface.blit(band, (0, s.SCREEN_HEIGHT - self.HUD_STRIP))
