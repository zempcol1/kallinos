"""Game class — owns the main loop, display, clock, and state machine."""

import sys

import pygame

import settings as s
from game import starts
from game.display import open_window, toggle_fullscreen
from game.session import GameSession
from game.state_machine import StateMachine
from states.main_menu import MainMenu
from states.exploration import Exploration
from states.dialogue import Dialogue
from states.combat import Combat
from states.debug_menu import DebugMenu
from states.game_over import GameOver
from states.pause_menu import PauseMenu
from states.prologue import Prologue
from states.title_card import TitleCard
from systems import content, controls, save
from systems.audio import Audio, open_mixer
from systems.preferences import VOLUME_STEPS, Preferences
from systems.preload import Preloader
from systems.sprites import app_icon
from ui.pointer import Pointer


class Game:
    """Top-level object that initializes Pygame and drives the game loop.

    ``audio=False`` skips sound synthesis entirely (tests, screenshots).
    """

    def __init__(self, audio: bool = True) -> None:
        open_mixer()
        pygame.init()
        pygame.display.set_icon(app_icon(s.ICON_SIZE))
        self.screen = open_window()
        pygame.display.set_caption(s.GAME_TITLE)
        self.clock = pygame.time.Clock()
        self.running = True
        self.session = GameSession(s.START_MAP)
        self.audio = Audio(enabled=audio)
        self.preferences = Preferences.load()
        self.apply_preferences()
        self.preloader = Preloader()
        self.pointer = Pointer()

        # State machine setup
        self.state_machine = StateMachine()
        self.state_machine.register("main_menu", MainMenu(self))
        self.state_machine.register("exploration", Exploration(self))
        self.state_machine.register("dialogue", Dialogue(self))
        self.state_machine.register("combat", Combat(self))
        self.state_machine.register("game_over", GameOver(self))
        self.state_machine.register("title_card", TitleCard(self))
        self.state_machine.register("prologue", Prologue(self))
        self.state_machine.register("pause_menu", PauseMenu(self))
        self.state_machine.register("debug_menu", DebugMenu(self))

        # Start on the main menu
        self.state_machine.push("main_menu")

    def run(self) -> None:
        """Main game loop: one ``step`` per frame, then flip."""
        sys.setswitchinterval(s.THREAD_SWITCH_S)
        self.preloader.start()
        while self.running:
            self.step(pygame.event.get(), min(self.clock.tick(s.FPS), s.LONGEST_FRAME_MS))
            pygame.display.flip()
        pygame.quit()

    def step(self, events: list[pygame.event.Event], dt: float) -> None:
        """One frame: events → update → render (no flip, so it also runs headless)."""
        # Global keys: quit, mute, full screen, start anywhere
        for event in events:
            if event.type == pygame.QUIT:
                self.quit()
                return
            if event.type == pygame.KEYDOWN and event.key in controls.MUTE:
                self.audio.toggle_mute()
            if event.type == pygame.KEYDOWN and event.key in controls.FULLSCREEN:
                toggle_fullscreen()
            if s.DEBUG and controls.pressed(event, controls.DEBUG):
                self._toggle_debug_menu()

        state = self.state_machine.current
        if state is None:
            self.quit()
            return

        self.pointer.update(events, dt, self.screen.get_rect())
        state.handle_events(events)
        state.update(dt)
        self.audio.update()

        # Render the full stack so overlay states (dialogue) draw
        # on top of the state below them.
        stack = self.state_machine.stack
        for layer in stack:
            layer.render(self.screen)
        if stack and stack[-1].uses_mouse:
            self.pointer.render(self.screen)

    def new_game(self) -> None:
        """Start a fresh playthrough: the prologue, then the first map."""
        self.session = GameSession(s.START_MAP)
        self.state_machine.change("prologue", {
            "next_state": "exploration", "next_params": {"map": s.START_MAP}})

    def start_at(self, index: int, level: int = 1) -> None:
        """Begin at a point of the story (see ``game/starts.py``), whatever is on screen now."""
        self.session = starts.session_at(index, level)
        self.state_machine.restart("exploration", starts.arrival(index, self.session))

    def _toggle_debug_menu(self) -> None:
        if isinstance(self.state_machine.current, DebugMenu):
            self.state_machine.pop()
        else:
            self.state_machine.push("debug_menu")

    # ── Saves and preferences ────────────────────────────────────────────────

    def save_game(self, slot: str) -> bool:
        """Write the playthrough to a slot; False if the disk refuses."""
        session = self.session
        place = content.load_map(session.current_map).get("display_name", session.current_map)
        return save.write(slot, session.to_dict(with_position=slot != save.AUTO), place)

    def load_game(self, saved: save.SaveSlot) -> None:
        """Pick a playthrough up from a save, whatever is on screen now."""
        self.session = GameSession.from_dict(saved.session)
        params = {"map": self.session.current_map, "spawn": self.session.current_spawn}
        if saved.session.get("map") == self.session.current_map:    # else the map is gone
            params["position"] = saved.session.get("position")
        self.state_machine.restart("exploration", params)

    def apply_preferences(self) -> None:
        self.audio.set_levels(self.preferences.music / VOLUME_STEPS,
                              self.preferences.effects / VOLUME_STEPS)

    def quit(self) -> None:
        """Signal the main loop to stop."""
        self.running = False
