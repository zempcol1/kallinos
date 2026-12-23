"""What a won fight brings, counted out bit by bit: the gains, then a card per new level.

A reward is felt when it can be followed: experience runs into its bar with a string plucked
higher and higher, coins drop one by one, finds come last. All of it is over in about two
seconds, and confirm shows the rest at once.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

import pygame

import settings as s
from systems import content
from systems.progression import LevelUp
from systems.rewards import Reward
from systems.sprites import coin, item, medallion
from ui.effects import ease_out
from ui.widgets import (
    draw_bar, draw_meander, draw_panel, draw_shadowed_text, font, wrap_text,
)

PADDING = 24                    # text to panel edge, clear of the painted lines
TALLY_STEPS = 8                 # the sounds ``tally_0`` to ``tally_7``
STAT_NAMES = {"max_hp": "Max HP", "max_menos": "Max Menos", "attack": "Attack",
              "defense": "Defense", "speed": "Speed"}

Play = Callable[[str], None]
Part = Callable[[pygame.Surface, pygame.Rect], None]      # draws itself into the rect


class Reveal:
    """Something shown part by part, each at its moment and with its sound."""

    APPEAR_MS = 260             # a part fades in
    RISE = 8                    # ...and comes up by this many px

    def __init__(self, play: Play) -> None:
        self._play = play
        self._cues: list[tuple[float, str]] = []    # ms, sound
        self._time = 0.0
        self._length = 0.0                          # ms until everything is there

    @property
    def done(self) -> bool:
        return self._time >= self._length

    def finish(self) -> None:
        """Show the rest at once, without a sound."""
        self._time = max(self._time, self._length)

    def update(self, dt: float) -> None:
        before, self._time = self._time, self._time + dt
        for at, sound in self._cues:
            if before <= at < self._time:
                self._play(sound)

    def _seen(self, at: float) -> float:
        """How far the part that comes at ``at`` has appeared, 0 to 1."""
        return ease_out((self._time - at) / self.APPEAR_MS)

    def _part(self, surface: pygame.Surface, rect: pygame.Rect, at: float,
              draw: Part) -> None:
        """Draw one part, which rises into its place."""
        seen = self._seen(at)
        if seen <= 0:
            return
        if seen >= 1:
            draw(surface, rect)
            return
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        draw(layer, layer.get_rect())
        layer.set_alpha(round(255 * seen))
        surface.blit(layer, rect.move(0, round((1 - seen) * self.RISE)))


class Spoils(Reveal):
    """The gains of a victory, on a panel beside the player's."""

    BOX = pygame.Rect(424, s.SCREEN_HEIGHT - 20, 516, 0)    # grows upwards from its foot
    START_MS = 900              # first the enemy goes and the jingle opens
    XP_MS = 1200                # the bar arrives together with the jingle's last chord
    PAUSE_MS = 180
    COIN_MS = 110               # between two coins
    COINS = 6                   # heard at most; more of them just count faster
    ITEM_MS = 380
    ROW = 34
    BAR = (246, 10)
    BAR_X = 92
    LINE = 24

    def __init__(self, text: str, reward: Reward, play: Play) -> None:
        super().__init__(play)
        self._lines = wrap_text(text, font(24), self.BOX.w - 2 * PADDING)
        self._reward = reward
        self._items = [content.items()[item_id] for item_id in reward.items]
        at = self.START_MS
        if reward.xp:
            self._tally(at)
            at += self.XP_MS + self.PAUSE_MS
        self._coins_at = at
        self._coins_ms = self.COIN_MS * min(self.COINS, reward.drachma)
        for i in range(min(self.COINS, reward.drachma)):
            self._cues.append((at + i * self.COIN_MS, "coin"))
        at += self._coins_ms + (self.ITEM_MS if reward.drachma else 0)
        self._items_at = [at + i * self.ITEM_MS for i in range(len(self._items))]
        self._cues += [(moment, "pickup") for moment in self._items_at]
        self._length = at + len(self._items) * self.ITEM_MS

    @property
    def level(self) -> int:
        """The level that the bar has reached so far."""
        return self._reward.xp_bars[self._filling()[0]].level

    def _filling(self) -> tuple[int, float]:
        """The bar that is filling right now, and how full it is."""
        return self._bar(max(0.0, min(1.0, (self._time - self.START_MS) / self.XP_MS)))

    def _tally(self, start: float) -> None:
        """A string for every eighth of the bar that fills, higher towards its end."""
        reached = None
        for ms in range(0, self.XP_MS + 1, 10):
            number, share = self._bar(ms / self.XP_MS)
            mark = number, int(share * TALLY_STEPS)
            if reached is not None and mark > reached:
                full = mark[0] > reached[0]
                step = TALLY_STEPS if full else mark[1]
                self._cues.append((start + ms, f"tally_{min(step, TALLY_STEPS) - 1}"))
            reached = mark

    def _bar(self, t: float) -> tuple[int, float]:
        """After the part ``t`` of all XP: which of the bars is filling, and how full it is."""
        bars = self._reward.xp_bars
        left = t * self._reward.xp
        for number, bar in enumerate(bars):
            gain = bar.end - bar.start
            if left < gain or number == len(bars) - 1:
                return number, bar.share(min(1.0, left / gain) if gain else 0.0)
            left -= gain
        return 0, 0.0

    def draw(self, surface: pygame.Surface) -> None:
        reward, box = self._reward, self.BOX.copy()
        finds = bool(reward.drachma or self._items)
        box.h = 40 + self.LINE * (len(self._lines) + 1) + self.ROW * (bool(reward.xp) + finds)
        box.bottom = self.BOX.y
        draw_panel(surface, box, ornate=True)
        y = box.y + 18
        for line in self._lines:
            draw_shadowed_text(surface, line, font(24), (box.centerx, y), anchor="midtop")
            y += self.LINE
        row = pygame.Rect(box.x + PADDING, y + 4, box.w - 2 * PADDING, self.ROW)
        if reward.xp:
            self._part(surface, row, self.START_MS - self.APPEAR_MS, self._draw_xp)
            row = row.move(0, self.ROW)
        if finds:
            self._draw_finds(surface, row)
        if self.done:
            draw_shadowed_text(surface, "[Enter] Continue", font(24),
                               (box.centerx, box.bottom - 20 - self.LINE + 4), s.COLOR_TEXT_DIM,
                               anchor="midtop")

    def _draw_xp(self, surface: pygame.Surface, row: pygame.Rect) -> None:
        t = max(0.0, min(1.0, (self._time - self.START_MS) / self.XP_MS))
        number, share = self._filling()
        risen = number > 0
        y = row.y + 6
        draw_shadowed_text(surface, f"Level {self.level}", font(24), (row.x, y),
                           s.COLOR_TITLE_GOLD if risen else s.COLOR_SAND)
        bar = pygame.Rect((row.x + self.BAR_X, y + 4), self.BAR)
        draw_bar(surface, bar, share, s.COLOR_XP_GOLD)
        if 0 < t < 1:                               # the edge that moves catches the light
            x = bar.x + round(bar.w * share)
            surface.fill(s.COLOR_WHITE, (max(bar.x, x - 2), bar.y, 2, bar.h))
        draw_shadowed_text(surface, f"+{round(self._reward.xp * t)} XP", font(24),
                           (row.right, y), s.COLOR_TITLE_GOLD, anchor="topright")

    def _draw_finds(self, surface: pygame.Surface, row: pygame.Rect) -> None:
        x = row.x
        if self._reward.drachma:
            t = min(1.0, (self._time - self._coins_at) / max(1, self._coins_ms))
            count = max(1, round(self._reward.drachma * t))
            wide = coin().get_width() + 8 + font(24).size(f"{self._reward.drachma} drachma")[0]
            self._part(surface, pygame.Rect(x, row.y, wide, row.h), self._coins_at,
                       lambda on, r: _draw_find(on, r, coin(), f"{count} drachma"))
            x += wide + 24
        for found, at in zip(self._items, self._items_at):
            picture = item(found["id"])
            wide = font(24).size(found["name"])[0] + (picture.get_width() + 8 if picture else 0)
            self._part(surface, pygame.Rect(x, row.y, wide, row.h), at,
                       lambda on, r, p=picture, name=found["name"]: _draw_find(on, r, p, name))
            x += wide + 24


def _draw_find(surface: pygame.Surface, area: pygame.Rect, picture: pygame.Surface | None,
               name: str) -> None:
    """A picture with its name."""
    x = area.x
    if picture:
        surface.blit(picture, picture.get_rect(midleft=area.midleft))
        x += picture.get_width() + 8
    draw_shadowed_text(surface, name, font(24), (x, area.centery - 7), s.COLOR_TITLE_GOLD)


class LevelCard(Reveal):
    """A new level: the number in a laurel wreath, then what has grown, line by line."""

    PANEL = pygame.Rect(s.SCREEN_WIDTH - 20 - 420, 26, 420, 212)     # clear of him and his plate
    WREATH = 40                 # radius
    FIRST_MS, STEP_MS = 520, 230
    STAT_ROW, GROWN_ROW, SKILL_ROW = 28, 50, 78

    def __init__(self, level_up: LevelUp, play: Play) -> None:
        super().__init__(play)
        self._level = level_up.level
        # What comes up line by line: (height, how it is drawn)
        self._rows: list[tuple[int, Part]] = [
            (self.STAT_ROW,
             partial(_draw_growth, name=STAT_NAMES.get(stat, stat), old=old, new=new))
            for stat, (old, new) in level_up.stats.items()]
        if level_up.grown:
            self._rows.append((self.GROWN_ROW, partial(_draw_grown, text=level_up.grown)))
        self._rows += [(self.SKILL_ROW, partial(_draw_new_skill, skill=content.skills()[skill_id]))
                       for skill_id in level_up.skills]
        self._moments = [self.FIRST_MS + i * self.STEP_MS for i in range(len(self._rows))]
        self._cues = [(at, f"tally_{min(i + 2, TALLY_STEPS - 1)}")
                      for i, at in enumerate(self._moments)]
        self._length = self.FIRST_MS + len(self._rows) * self.STEP_MS

    def draw(self, surface: pygame.Surface) -> None:
        small = font(24)
        panel = self.PANEL.copy()
        panel.h += sum(height for height, _ in self._rows)
        panel.y -= round((1 - ease_out(self._time / self.APPEAR_MS)) * self.RISE * 2)
        draw_panel(surface, panel, ornate=True)
        prize = medallion(self.WREATH)
        crown = prize.get_rect(midtop=(panel.centerx, panel.y + 12))
        surface.blit(prize, crown)
        draw_shadowed_text(surface, str(self._level), font(56), crown.center, s.COLOR_TITLE_GOLD,
                           anchor="center")
        draw_shadowed_text(surface, f"You have reached level {self._level}", small,
                           (panel.centerx, crown.bottom + 4), s.COLOR_TEXT_LIGHT, anchor="midtop")
        draw_meander(surface, pygame.Rect(panel.x + PADDING, crown.bottom + 30,
                                          panel.w - 2 * PADDING, 20))
        top = crown.bottom + 60
        for moment, (height, draw) in zip(self._moments, self._rows):
            self._part(surface, pygame.Rect(panel.x, top, panel.w, height), moment, draw)
            top += height


def _draw_growth(surface: pygame.Surface, row: pygame.Rect, name: str, old: int,
                 new: int) -> None:
    """A stat, what it was and what it is now."""
    y, small = row.y + 2, font(24)
    draw_shadowed_text(surface, name, small, (row.x + 70, y), s.COLOR_SAND)
    draw_shadowed_text(surface, str(old), small, (row.right - 146, y), s.COLOR_TEXT_DIM,
                       anchor="topright")
    draw_shadowed_text(surface, str(new), small, (row.right - 70, y), s.COLOR_TEXT_LIGHT,
                       anchor="topright")
    pygame.draw.polygon(surface, s.COLOR_ACCENT_GOLD,
                        [(row.right - 134, y + 2), (row.right - 124, y + 7),
                         (row.right - 134, y + 12)])


def _draw_grown(surface: pygame.Surface, row: pygame.Rect, text: str) -> None:
    """A new stage of his life has begun, and it will show on the map."""
    draw_shadowed_text(surface, text, font(24),
                       (row.centerx, row.centery - 6), s.COLOR_TITLE_GOLD, anchor="midtop")


def _draw_new_skill(surface: pygame.Surface, row: pygame.Rect, skill: dict) -> None:
    small = font(24)
    draw_shadowed_text(surface, f"New skill: {skill['name']}", small, (row.centerx, row.y + 8),
                       s.COLOR_TITLE_GOLD, anchor="midtop")
    for i, text in enumerate(wrap_text(skill["description"], small, row.w - 48)[:2]):
        draw_shadowed_text(surface, text, small, (row.centerx, row.y + 32 + i * 22),
                           s.COLOR_TEXT_LIGHT, anchor="midtop")
