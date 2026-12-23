"""Main Menu state — the animated title screen."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame

import settings as s
from game.session import GameSession
from game.state_machine import State
from systems import controls, save
from systems.sprites import laurel, title
from systems.sprites.pixel_art import lerp
from ui.effects import draw_leaves, draw_veil, ease_out
from ui.menu import Menu
from ui.widgets import (
    draw_fade_strip, draw_meander, draw_ornament_rules, draw_shadowed_text, font,
)

if TYPE_CHECKING:
    from game.game import Game


class MainMenu(State):
    """Aegean sunset with a gilded logo and New Game / Continue / Quit.

    The scene is painted at the world's pixel size and animated (stars,
    clouds, gulls, sea glitter, golden motes from Athena's olive). The intro
    fades in, the logo drops into place and the menu appears; any key skips
    the intro. New Game and Continue (the newest save) fade to black before
    the game starts; with a save around, the cursor starts on Continue.
    """

    NEW_GAME, CONTINUE, QUIT = "New Game", "Continue", "Quit"
    MENU_OPTIONS = (NEW_GAME, CONTINUE, QUIT)
    NEVER = -1e9                       # "long ago", for timers that have not started
    DISABLED_NOTICE = "No saved journey yet. Begin a new one!"

    FADE_IN_MS = 1000
    LOGO_DELAY_MS = 400
    LOGO_DROP_MS = 900
    MENU_DELAY_MS = 1300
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

    # The scene is mostly still: slow drifts and the occasional visitor.
    # (y, length, speed px/ms, start x) for drifting clouds, logical pixels
    CLOUDS = [(30, 70, 0.0003, 10), (48, 46, 0.0004, 150), (66, 92, 0.0002, 60),
              (82, 38, 0.0005, 200), (96, 60, 0.0003, 120)]
    GULL_EVERY_MS = 60000              # a pair of gulls glides across now and then
    GULL_SPEED = 0.016                 # logical px per ms
    GULL_PAIR = [(0, 46), (14, 41)]    # (x offset, y) of each gull
    STAR_TWINKLE_MS = 2600
    MOTES = 3
    MOTE_RISE_MS = 9000
    LEAVES = 8                         # from Athena's olive, on the evening wind
    LEAF_FALL_MS = 15000
    LEAF_COLORS = ((98, 78, 92), (214, 142, 96), (128, 96, 96))
    KEY_BAND = pygame.Rect(0, s.SCREEN_HEIGHT - 56, s.SCREEN_WIDTH, 18)
    SPARKLE_MS = 2200                  # a glint on the water slowly brightens and dims

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self._menu = Menu(game.audio, self.MENU_OPTIONS)
        self._time = 0.0
        self._leaving_at: float | None = None
        self._leave_to: Callable[[], None] = game.new_game
        self._saved: save.SaveSlot | None = None       # what Continue would load
        self._notice_at = self.NEVER
        self._canvas = pygame.Surface((title.WIDTH, title.HEIGHT))
        self._scaled = pygame.Surface((title.WIDTH * s.SCALE, title.HEIGHT * s.SCALE))

    def enter(self, params: dict | None = None) -> None:
        self.game.audio.play_music("title")
        self.game.audio.play_soundscape("sea")
        self._saved = save.newest()
        self._prepare_maps()
        self._menu.reset()
        if self._saved:
            self._menu.selected = self.MENU_OPTIONS.index(self.CONTINUE)
        self._time = 0.0
        self._leaving_at = None
        self._notice_at = self.NEVER

    def _prepare_maps(self) -> None:
        """Have the maps behind "Continue" and "New Game" painted while the title shows."""
        sessions = [GameSession(s.START_MAP)]
        if self._saved:
            sessions.insert(0, GameSession.from_dict(self._saved.session))
        self.game.preloader.want((session.current_map, session.check) for session in sessions)

    # ── Input ────────────────────────────────────────────────────────────────

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        if self._leaving_at is not None:
            return
        intro_ms = self.MENU_DELAY_MS + self.MENU_FADE_MS
        for key in controls.pressed_keys(events):
            if self._time < intro_ms:
                self._time = intro_ms   # any key skips the intro
            elif self._menu.handle_key(key):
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

    def _paint_scene(self) -> None:
        t = self._time
        canvas = self._canvas
        canvas.blit(title.sky(), (0, 0))
        for i, (x, y, phase) in enumerate(title.stars()):
            glow = 0.55 + (0.4 * math.sin(t / self.STAR_TWINKLE_MS + phase) if i % 5 == 0 else 0)
            canvas.set_at((x, y), lerp(canvas.get_at((x, y)), (255, 246, 222), glow))
        for i, (y, length, speed, start) in enumerate(self.CLOUDS):
            x = (start + t * speed) % (title.WIDTH + length) - length
            canvas.blit(title.cloud(length, i), (round(x), y))
        canvas.blit(title.islands(), (0, 0))
        canvas.blit(title.sea(), (0, title.HORIZON))
        self._paint_glitter(canvas, t)
        canvas.blit(title.headland(), (0, 0))
        flight = t % self.GULL_EVERY_MS
        for i, (dx, y) in enumerate(self.GULL_PAIR):
            x = flight * self.GULL_SPEED - 20 - dx
            if -6 < x < title.WIDTH:
                bob = round(math.sin(t / 1100 + i * 2))
                flapping = int(t // 260 + i * 3) % 8 < 2   # long glides, a few wingbeats
                canvas.blit(title.gull(0 if flapping else 1), (round(x), y + bob))
        canvas.blit(title.foreground(), (0, 0))
        self._paint_motes(canvas, t)
        draw_leaves(canvas, t, count=self.LEAVES, fall_ms=self.LEAF_FALL_MS,
                    colors=self.LEAF_COLORS)
        pygame.transform.scale(canvas, self._scaled.get_size(), self._scaled)

    def _paint_glitter(self, canvas: pygame.Surface, t: float) -> None:
        """The sun path itself is still (baked into the sea); a few spots glint slowly."""
        for x, y, w, phase in title.sparkles():
            glow = math.sin(t / self.SPARKLE_MS + phase)
            if glow > 0.3:
                color = lerp(title.GLINT, title.SUN_CORE, glow)
                pygame.draw.line(canvas, color, (x - w // 2, y), (x + w // 2, y))

    def _paint_motes(self, canvas: pygame.Surface, t: float) -> None:
        """Golden motes rising from Athena's olive, a hint of what is to come."""
        for i in range(self.MOTES):
            life = (t / self.MOTE_RISE_MS + i / self.MOTES) % 1.0
            x = 14 + (i * 29) % 78 + math.sin(life * math.tau + i) * 3
            y = 112 - life * 70
            brightness = math.sin(life * math.pi)
            if 0 <= x < title.WIDTH and 0 <= y < title.HEIGHT:
                under = canvas.get_at((round(x), round(y)))
                canvas.set_at((round(x), round(y)), lerp(under, s.COLOR_TITLE_GOLD, brightness))

    # ── Rendering ────────────────────────────────────────────────────────────

    def render(self, surface: pygame.Surface) -> None:
        self._paint_scene()
        surface.blit(self._scaled, (0, 0))
        draw_fade_strip(surface, pygame.Rect(0, 0, s.SCREEN_WIDTH, 220), alpha=110)
        draw_fade_strip(surface, pygame.Rect(0, 300, s.SCREEN_WIDTH, s.SCREEN_HEIGHT - 300),
                        alpha=190, fade_down=False)

        self._render_logo(surface)
        menu_alpha = ease_out((self._time - self.MENU_DELAY_MS) / self.MENU_FADE_MS)
        if menu_alpha > 0:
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
        logo = title.logo()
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
            band.blit(title.logo_silhouette(), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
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
            if selected:
                sway = round(math.sin(self._time / 300) * 2)
                left, right = laurel(flip=True), laurel()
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
