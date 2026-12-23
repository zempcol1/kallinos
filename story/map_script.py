"""Runs a map's story scripts inside Exploration."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame

import settings as s
from story.story_file import Story
from systems.script_runner import ScriptRunner

if TYPE_CHECKING:
    from states.exploration import Exploration
    from systems.camera import Camera


class MapScript:
    """Plays the scripts of one map and starts them: on entering, on trigger zones.

    Exploration makes one per visit and gives it every frame. While a script
    runs the player has no control. A script may ``run`` another one, so the
    running ones form a stack and only the last gets frames.
    """

    STEP_BACK = s.TILE       # ``step_back`` leaves this much room to the zone

    def __init__(self, scene: Exploration) -> None:
        self.scene = scene
        self.camera_focus: tuple[float, float] | None = None    # set by scripts; None: player
        self.camera_offset = (0, 0)                             # shaking
        self._story = Story(scene.tile_map.data)
        self._runners: list[ScriptRunner] = []
        player = scene.player
        self._safe_spots = {zone_id: (player.x, player.y) for zone_id in scene.tile_map.triggers}
        self._inside = self._zones_at_player()      # arriving in a zone is not walking into it

    @property
    def destinations(self) -> set[str]:
        """The maps this map's scripts can lead to."""
        return self._story.destinations

    @property
    def fights(self) -> set[str]:
        """The enemies this map's scripts let the player fight."""
        return self._story.fights

    # ── Running scripts ──────────────────────────────────────────────────────

    @property
    def running(self) -> bool:
        return bool(self._runners)

    def run(self, script: str | list, on_done: Callable[[], None] | None = None,
            once: str | None = None) -> None:
        """Play a script of this map (by name) or a list of commands."""
        runner = ScriptRunner(self._story.program(script), self.scene, self, on_done,
                              once)
        self._runners.append(runner)
        runner.play()

    def finished(self, runner: ScriptRunner) -> None:
        """A runner has played its last command."""
        self._runners.remove(runner)
        if not self._runners:
            self.camera_focus = None
            self.camera_offset = (0, 0)
            self.scene.player.walk([])      # the keys are back in charge
        if runner.on_done:
            runner.on_done()

    def break_off(self) -> None:
        """The player got away from a fight: the script ends here, and whichever ``run`` it."""
        for runner in self._runners:
            runner.break_off()

    def _play_first(self, entries: list[dict]) -> None:
        """Play the first entry that applies now, and tick it off if it is a ``once``."""
        session = self.scene.game.session
        for entry in entries:
            once = self._story.once_flag(entry) if entry.get("once") else None
            if (once and session.get_flag(once)) or not session.check(entry.get("condition")):
                continue
            if once:
                session.set_flag(once)
            self.run(entry["script"], once=once)
            return

    # ── Called by Exploration ────────────────────────────────────────────────

    def on_load(self) -> None:
        """The map is built but still behind the black screen."""
        self._play_first(self._story.on_load)

    def on_start(self) -> None:
        """The map has faded in."""
        self._play_first(self._story.on_enter)

    def update(self, dt: float) -> None:
        if self.scene.game.state_machine.current is not self.scene:
            return      # a dialogue or fight opened earlier in this frame
        if self._runners:
            self._runners[-1].update(dt)
        else:
            self._check_triggers()

    def update_camera(self, camera: Camera) -> None:
        """Point the camera at the player, or wherever a script wants it."""
        player = self.scene.player
        camera.follow(*(self.camera_focus or (player.x, player.y)))
        camera.x += self.camera_offset[0]
        camera.y += self.camera_offset[1]

    def render(self, surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        """Script effects above the world, below the HUD."""
        if self._runners:
            self._runners[-1].render(surface, cam_x, cam_y)

    # ── Trigger zones ────────────────────────────────────────────────────────

    def safe_spot(self, zone_id: str) -> tuple[float, float]:
        """Where the player last stood at a comfortable distance from a zone."""
        return self._safe_spots[zone_id]

    def _zones_at_player(self) -> set[str]:
        feet = self.scene.player.rect
        return {zone_id for zone_id, zone in self.scene.tile_map.triggers.items()
                if feet.colliderect(zone)}

    def _check_triggers(self) -> None:
        player = self.scene.player
        for zone_id, zone in self.scene.tile_map.triggers.items():
            if not player.rect.colliderect(zone.inflate(self.STEP_BACK * 2, self.STEP_BACK * 2)):
                self._safe_spots[zone_id] = (player.x, player.y)
        before, self._inside = self._inside, self._zones_at_player()
        entered = self._inside - before
        self._play_first([zone for zone in self._story.triggers if zone["id"] in entered])
