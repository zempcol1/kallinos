"""Main Menu state — the animated title screen."""

from __future__ import annotations

import functools
import math
from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame

import settings as s
from game.session import GameSession
from game.state_machine import State
from systems import controls, save
from systems.preload import paint_walk
from systems.sprites import laurel, title
from systems.sprites.frieze import frieze
from systems.sprites.lettering import gilded, letter_faces
from systems.sprites.pixel_art import lerp
from systems.sprites.skies import FOOT
from ui.effects import draw_leaves, draw_motes, draw_veil, ease_out
from ui.menu import Menu
from ui.widgets import (
    draw_fade_strip, draw_meander, draw_ornament_rules, draw_shadowed_text, font,
)

if TYPE_CHECKING:
    from game.game import Game


class MainMenu(State):
    """Aegean sunset with a gilded logo and New Game / Continue / Quit.

    The scene (``sprites/title.py``) is mostly still; a few things in it move
    slowly: clouds, a ship, waves that glint, gulls, the ends of the boy's
    headband, leaves and golden motes from Athena's olive. The intro
    fades in, the logo drops into place and the menu appears; any key skips
    the intro. New Game and Continue (the newest save) fade to black before
    the game starts; with a save around, the cursor starts on Continue.
    """

    NEW_GAME, CONTINUE, QUIT = "New Game", "Continue", "Quit"
    MENU_OPTIONS = (NEW_GAME, CONTINUE, QUIT)
    NEVER = -1e9                       # "long ago", for timers that have not started
    DISABLED_NOTICE = "No saved journey yet. Begin a new one!"

    FADE_IN_MS = 700
    LOGO_DELAY_MS = 250
    LOGO_DROP_MS = 900
    MENU_DELAY_MS = 1100
    MENU_FADE_MS = 500
    FADE_OUT_MS = 700
    SHINE_EVERY_MS = 9000
    SHINE_MS = 1000
    NOTICE_MS = 2200
    SHAKE_MS = 300

    LOGO_Y = 82                        # logo center, screen pixels
    MENU_Y = 362
    MENU_SPACING = 38
    FOOTER_Y = s.SCREEN_HEIGHT - 26
    FOOTER_MARGIN = 16
    SUBTITLE = "R I S E   O F   A   M O R T A L"
    GREEK_NAME = "Κ  Α  Λ  Λ  Ι  Ν  Ο  Σ"

    # Slow drifts and the occasional visitor. Distances in px, speeds in px per ms
    LOGO = "KALLINOS"
    CLOUDS = [(226, 0.0011, 560), (250, 0.0016, 400), (190, 0.0008, 150), (266, 0.0013, 690),
              (118, 0.0006, 800)]      # (y of the flat foot, speed, x at the start)
    SHIP_WAY = (-40, 640)              # from behind the rock to behind the cape
    SHIP_START, SHIP_SPEED, SHIP_Y = 470, 0.0014, title.HORIZON + 5
    GULL_EVERY_MS = 60000              # a pair of gulls glides across now and then
    GULL_SPEED = 0.03
    GULL_PAIR = [(0, 186), (27, 175)]  # (x offset, y) of each gull
    GULL_BEAT_MS = 170
    STARLIGHT = (255, 240, 222)
    STAR_TWINKLE_MS = 2600
    MOTES = 6                          # rising from Athena's olive: a hint of what is to come
    MOTE_RISE_MS, MOTE_SWAY = 9000, 7
    MOTE_BOX = pygame.Rect(30, 120, 200, 210)      # the olive's crown
    LEAVES = 8                         # from Athena's olive, on the evening wind
    LEAF_FALL_MS = 15000
    LEAF_COLORS = ((98, 88, 92), (214, 152, 102), (128, 112, 92))
    BAND_MS = 230                      # one of the pictures of the headband in the wind
    SPARKLE_MS = 2200                  # a glint on the water slowly brightens and dims
    KEY_BAND = pygame.Rect(0, s.SCREEN_HEIGHT - 56, s.SCREEN_WIDTH, 18)

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self._menu = Menu(game.audio, self.MENU_OPTIONS)
        self._time = 0.0
        self._leaving_at: float | None = None
        self._leave_to: Callable[[], None] = game.new_game
        self._saved: save.SaveSlot | None = None       # what Continue would load
        self._notice_at = self.NEVER
        self._still = pygame.Surface((s.SCREEN_WIDTH, s.SCREEN_HEIGHT))    # see _compose
        self._still_at: tuple[int, ...] = ()

    def enter(self, params: dict | None = None) -> None:
        self.game.audio.play_music("title")
        self.game.audio.play_soundscape("sea")
        self._saved = save.newest()
        self._menu.reset()
        if self._saved:
            self._menu.selected = self.MENU_OPTIONS.index(self.CONTINUE)
        self._time = 0.0
        self._leaving_at = None
        self._notice_at = self.NEVER
        self._let_drift()           # paints the scene before the maps get the processor
        self._prepare_journey()

    def _prepare_journey(self) -> None:
        """Have what is behind "Continue" and "New Game" painted while the title shows."""
        sessions = [GameSession(s.START_MAP)]
        if self._saved:
            sessions.insert(0, GameSession.from_dict(self._saved.session))
        walks = [functools.partial(paint_walk, session.player.look, session.player.stature)
                 for session in sessions]
        self.game.preloader.want(((session.current_map, session.check) for session in sessions),
                                 errands=(functools.partial(letter_faces, self.LOGO), frieze,
                                          *walks))

    # ── Input ────────────────────────────────────────────────────────────────

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        if self._leaving_at is not None:
            return
        intro_ms = self.MENU_DELAY_MS + self.MENU_FADE_MS
        for event in events:
            if self._time < intro_ms:
                if event.type == pygame.KEYDOWN or controls.clicked(event):
                    self._time = intro_ms   # any key skips the intro
            elif self._menu.handle(event):
                self._select(self._menu.choice)

    def _select(self, choice: str) -> None:
        if not self._enabled(choice):
            self._notice_at = self._time
            self.game.audio.play("deny")
        elif choice == self.NEW_GAME:
            self._leave(self.game.new_game)
        elif choice == self.CONTINUE:
            self._leave(lambda: self.game.load_game(self._saved))
        elif choice == self.QUIT:
            self.game.quit()

    def _enabled(self, choice: str) -> bool:
        return choice != self.CONTINUE or self._saved is not None

    def _leave(self, then: Callable[[], None]) -> None:
        """Fade to black, then start the game."""
        self._leave_to = then
        self._leaving_at = self._time
        self.game.audio.play("menu_select")
        self.game.audio.stop_music(self.FADE_OUT_MS)

    def update(self, dt: float) -> None:
        self._time += dt
        if self._leaving_at is not None and self._time - self._leaving_at >= self.FADE_OUT_MS:
            self._leaving_at = None
            self._leave_to()

    # ── Scene ────────────────────────────────────────────────────────────────

    def _let_drift(self) -> None:
        """Move ship and clouds; what stands still is only put together again if they moved."""
        t = self._time
        left, right = self.SHIP_WAY
        drifted = [round(left + (self.SHIP_START - left + t * self.SHIP_SPEED) % (right - left))]
        for i, (_, speed, start) in enumerate(self.CLOUDS):
            length = title.drifting_cloud(i).get_width()
            drifted.append(round((start + t * speed) % (s.SCREEN_WIDTH + length)) - length)
        if self._still_at != tuple(drifted):
            self._still_at = tuple(drifted)
            self._compose(*drifted)

    def _paint_scene(self, surface: pygame.Surface) -> None:
        t = self._time
        self._let_drift()
        surface.blit(self._still, (0, 0))
        for i, (x, y, phase) in enumerate(title.stars()):
            if i % 5 == 0:
                glow = 0.5 + 0.4 * math.sin(t / self.STAR_TWINKLE_MS + phase)
                surface.set_at((x, y), lerp(surface.get_at((x, y)), self.STARLIGHT, glow))
        for glint in title.glints():
            glow = math.sin(t / self.SPARKLE_MS + glint.phase)
            if glow > 0.35:
                surface.fill(lerp(title.FIRE.mid, title.FIRE.glow, glow),
                             (glint.left, glint.y, glint.width, 1))
        self._paint_gulls(surface, t)
        surface.blit(title.boy(int(t / self.BAND_MS) % title.BOY_FRAMES), title.BOY)
        draw_motes(surface, self.MOTE_BOX.bottomleft, self.MOTE_BOX.size, t, count=self.MOTES,
                   rise_ms=self.MOTE_RISE_MS, sway=self.MOTE_SWAY)
        draw_leaves(surface, t, count=self.LEAVES, fall_ms=self.LEAF_FALL_MS,
                    colors=self.LEAF_COLORS)

    def _compose(self, ship_x: int, *cloud_x: int) -> None:
        """Lay the layers over each other."""
        still = self._still
        still.blit(title.sky(), (0, 0))
        for x, y, phase in title.stars():
            still.set_at((x, y), lerp(still.get_at((x, y)), self.STARLIGHT,
                                      0.3 + 0.2 * math.sin(phase)))
        for i, x in enumerate(cloud_x):
            picture = title.drifting_cloud(i)
            foot = self.CLOUDS[i][0] + FOOT
            still.blit(picture, picture.get_rect(bottomleft=(x, foot)))
        shore = title.far_shore()
        still.blit(shore, shore.get_rect(bottomleft=(0, title.HORIZON + 1)))
        still.blit(title.sea(), (0, title.HORIZON))
        still.blit(title.ship(), title.ship().get_rect(midbottom=(ship_x, self.SHIP_Y)))
        for layer, place in (title.headland(), title.foreground()):
            still.blit(layer, place)
        draw_fade_strip(still, pygame.Rect(0, 0, s.SCREEN_WIDTH, 200), alpha=70)
        draw_fade_strip(still, pygame.Rect(0, 330, s.SCREEN_WIDTH, s.SCREEN_HEIGHT - 330),
                        alpha=105, fade_down=False)

    def _paint_gulls(self, surface: pygame.Surface, t: float) -> None:
        """They pass behind the olive, so that part of it is drawn again over them."""
        near, (near_x, near_y) = title.foreground()
        flight = t % self.GULL_EVERY_MS * self.GULL_SPEED - 20
        for i, (dx, y) in enumerate(self.GULL_PAIR):
            beat = int(t // self.GULL_BEAT_MS + i * 5) % 18         # long glides, a few wingbeats
            bird = title.gull((0, 1, 2, 1)[beat % 4] if beat < 8 else 1)
            x = round(flight - dx)
            if -bird.get_width() < x < s.SCREEN_WIDTH:
                place = surface.blit(bird, (x, y + round(3 * math.sin(t / 1700 + i * 2))))
                surface.blit(near, place, place.move(-near_x, -near_y))

    # ── Rendering ────────────────────────────────────────────────────────────

    def render(self, surface: pygame.Surface) -> None:
        self._paint_scene(surface)
        self._render_logo(surface)
        menu_alpha = ease_out((self._time - self.MENU_DELAY_MS) / self.MENU_FADE_MS)
        if menu_alpha >= 1:
            self._render_menu(surface)
            self._render_footer(surface)
        elif menu_alpha > 0:
            layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            self._render_menu(layer)
            self._render_footer(layer)
            layer.set_alpha(int(255 * menu_alpha))
            surface.blit(layer, (0, 0))

        fade = 0.0
        if self._time < self.FADE_IN_MS:
            fade = 1 - self._time / self.FADE_IN_MS
        if self._leaving_at is not None:
            fade = (self._time - self._leaving_at) / self.FADE_OUT_MS
        draw_veil(surface, 255 * min(1.0, fade))

    def _render_logo(self, surface: pygame.Surface) -> None:
        progress = ease_out((self._time - self.LOGO_DELAY_MS) / self.LOGO_DROP_MS)
        if progress <= 0:
            return
        cx = s.SCREEN_WIDTH // 2
        logo = gilded(self.LOGO)
        rect = logo.get_rect(center=(cx, self.LOGO_Y - round((1 - progress) * 24)))
        if progress < 1:
            logo = logo.copy()
            logo.set_alpha(int(255 * progress))
        surface.blit(logo, rect)

        # A shine sweeps across the gilded letters now and then
        since = (self._time - self.LOGO_DELAY_MS - self.LOGO_DROP_MS) % self.SHINE_EVERY_MS
        if progress >= 1 and since < self.SHINE_MS:
            band_x = -60 + (rect.w + 120) * since / self.SHINE_MS
            band = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.polygon(band, (255, 255, 255, 150),
                                [(band_x, 0), (band_x + 26, 0),
                                 (band_x - 14, rect.h), (band_x - 40, rect.h)])
            band.blit(letter_faces(self.LOGO), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            surface.blit(band, rect)

        # Greek name above, subtitle with ornaments below
        greek = font(22).render(self.GREEK_NAME, True, s.COLOR_ACCENT_GOLD)
        greek.set_alpha(int(200 * progress))
        surface.blit(greek, greek.get_rect(center=(cx, rect.top - 12)))
        sub_font = font(26)
        sub = sub_font.render(self.SUBTITLE, True, s.COLOR_SAND)
        sub_rect = sub.get_rect(center=(cx, rect.bottom + 22))
        sub_shadow = sub_font.render(self.SUBTITLE, True, s.COLOR_BLACK)
        for img, offset in ((sub_shadow, 2), (sub, 0)):
            img.set_alpha(int(255 * progress))
            surface.blit(img, sub_rect.move(offset, offset))
        draw_ornament_rules(surface, sub_rect)

    def _render_menu(self, surface: pygame.Surface) -> None:
        cx = s.SCREEN_WIDTH // 2
        menu_font = font(36)
        shake = 0
        since_notice = self._time - self._notice_at
        if since_notice < self.SHAKE_MS:
            shake = round(math.sin(since_notice / 25) * 5)
        for i, option in enumerate(self.MENU_OPTIONS):
            y = self.MENU_Y + i * self.MENU_SPACING
            selected = i == self._menu.selected
            disabled = not self._enabled(option)
            if disabled:
                color = s.COLOR_TEXT_DISABLED
            elif selected:
                pulse = 0.5 + 0.5 * math.sin(self._time / 260)
                color = lerp(s.COLOR_ACCENT_GOLD, s.COLOR_TITLE_GOLD, pulse)
            else:
                color = s.COLOR_SAND
            x = cx + (shake if selected and disabled else 0)
            rect = draw_shadowed_text(surface, option, menu_font, (x, y), color, anchor="center")
            left, right = laurel(flip=True), laurel()
            self._menu.rects[i] = rect.inflate(2 * left.get_width() + 24,
                                               self.MENU_SPACING - rect.h)
            if selected:
                sway = round(math.sin(self._time / 300) * 2)
                surface.blit(left, left.get_rect(midright=(rect.left - 12 - sway, y)))
                surface.blit(right, right.get_rect(midleft=(rect.right + 12 + sway, y)))

        if since_notice < self.NOTICE_MS:
            notice = font(24).render(self.DISABLED_NOTICE, True, s.COLOR_TEXT_LIGHT)
            notice.set_alpha(int(255 * min(1.0, (self.NOTICE_MS - since_notice) / 400)))
            y = self.MENU_Y + len(self.MENU_OPTIONS) * self.MENU_SPACING
            surface.blit(notice, notice.get_rect(center=(cx, y)))

    def _render_footer(self, surface: pygame.Surface) -> None:
        y, margin = self.FOOTER_Y, self.FOOTER_MARGIN
        small = font(20)
        draw_meander(surface, self.KEY_BAND)
        draw_shadowed_text(surface, "Up / Down  choose   ·   Enter  confirm", small,
                           (s.SCREEN_WIDTH // 2, y), s.COLOR_TEXT_DIM, anchor="midtop")
        draw_shadowed_text(surface, s.GAME_VERSION, small, (margin, y), s.COLOR_TEXT_DIM)
        draw_shadowed_text(surface, "© 2026 Kallinos", small, (s.SCREEN_WIDTH - margin, y),
                           s.COLOR_TEXT_DIM, anchor="topright")
