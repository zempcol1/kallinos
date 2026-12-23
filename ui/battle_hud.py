"""Combat panels: name plates, bars, status icons, menus, messages, level-up card."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pygame

import settings as s
from systems import content
from systems.sprites import laurel, medallion
from systems.sprites.status_icons import status_icon
from ui.portraits import draw_portrait
from ui.widgets import (
    draw_bar, draw_meander, draw_panel, draw_selection, draw_shadowed_text, font, hp_color,
    wrap_text,
)

if TYPE_CHECKING:
    from entities.enemy import Enemy
    from entities.player import Player
    from systems.progression import LevelUp
    from ui.battle_stage import Side
    from ui.menu import Menu

ENEMY_PANEL = pygame.Rect(20, 42, 300, 84)      # below the hint line
PLAYER_PANEL = pygame.Rect(20, s.SCREEN_HEIGHT - 134, 388, 114)
ACTION_PANEL = pygame.Rect(s.SCREEN_WIDTH - 246, s.SCREEN_HEIGHT - 232, 226, 212)
LIST_PANEL = pygame.Rect(s.SCREEN_WIDTH - 384, s.SCREEN_HEIGHT - 278, 364, 258)
LEVEL_PANEL = pygame.Rect(s.SCREEN_WIDTH // 2 - 210, 26, 420, 280)
PADDING = 24                    # text to panel edge, clear of the painted lines
MENU_ROW_HEIGHT = 33
MENU_TEXT_X = 72                # option names, right of the laurel
LIST_ROWS = 4
MESSAGE_BOTTOM = PLAYER_PANEL.top - 10
HINT_BOTTOM = ENEMY_PANEL.top - 4
BAR_HEIGHT = 10
PLAYER_BAR_WIDTH = 118
FACE_SIZE = 80                  # of the player's portrait
CURSOR_SWAY_MS = 300
LEVEL_WREATH = 40                # radius of the wreath on the level-up card
STATUS_CHIP = (48, 28)            # a status icon with its turns, on a scrap of glaze

STAT_NAMES = {"max_hp": "Max HP", "max_menos": "Max Menos", "attack": "Attack",
              "defense": "Defense", "speed": "Speed"}


@dataclass(frozen=True)
class Row:
    """A line in the skill or item list."""

    label: str
    note: str = ""              # right-aligned: cost, count
    enabled: bool = True
    description: str = ""


def _hp_bar(surface: pygame.Surface, rect: pygame.Rect, side: Side) -> None:
    shown = side.shown_hp / side.max_hp
    draw_bar(surface, rect, shown, hp_color(shown), trail=side.trail_hp / side.max_hp)


def _statuses(surface: pygame.Surface, side: Side, pos: tuple[int, int]) -> None:
    """A row of status icons, each with the turns it has left."""
    x, y = pos
    for status, turns in side.view.statuses:
        chip = pygame.Rect((x, y), STATUS_CHIP)
        draw_panel(surface, chip)
        icon = status_icon(status)
        surface.blit(icon, icon.get_rect(center=(chip.x + 16, chip.centery)))
        draw_shadowed_text(surface, str(turns), font(20), (chip.right - 14, chip.centery + 2),
                           s.COLOR_TEXT_LIGHT, anchor="center")
        x = chip.right + 6


def draw_enemy_panel(surface: pygame.Surface, foe: Enemy, side: Side) -> None:
    """Name plate with HP, the statuses below it."""
    panel = ENEMY_PANEL
    draw_panel(surface, panel, ornate=True)
    draw_shadowed_text(surface, foe.name, font(30), (panel.x + PADDING, panel.y + 18),
                       s.COLOR_TITLE_GOLD)
    draw_shadowed_text(surface, "HP", font(22), (panel.x + PADDING, panel.y + 49), s.COLOR_SAND)
    _hp_bar(surface, pygame.Rect(panel.x + PADDING + 34, panel.y + 52,
                                 panel.w - 2 * PADDING - 34, BAR_HEIGHT), side)
    _statuses(surface, side, (panel.x, panel.bottom + 10))


def draw_player_panel(surface: pygame.Surface, player: Player, level: int, side: Side) -> None:
    """Portrait, name, level, HP and Menos, the statuses above it."""
    panel = PLAYER_PANEL
    draw_panel(surface, panel, ornate=True)
    frame = pygame.Rect(panel.x + PADDING - 8, 0, FACE_SIZE, FACE_SIZE)
    frame.centery = panel.centery
    draw_portrait(surface, frame, player.look)

    x = frame.right + 16
    draw_shadowed_text(surface, player.name, font(30), (x, panel.y + 18), s.COLOR_TITLE_GOLD)
    draw_shadowed_text(surface, f"Lv {level}", font(22), (panel.right - PADDING, panel.y + 22),
                       s.COLOR_SAND, anchor="topright")
    bar = pygame.Rect(x + 68, panel.y + 54, PLAYER_BAR_WIDTH, BAR_HEIGHT)
    menos = side.view.menos
    for label, value in (("HP", f"{round(side.shown_hp)}/{side.max_hp}"),
                         ("Menos", f"{menos}/{player.max_menos}")):
        draw_shadowed_text(surface, label, font(22), (x, bar.y - 4), s.COLOR_SAND)
        draw_shadowed_text(surface, value, font(22), (bar.right + 10, bar.y - 4),
                           s.COLOR_TEXT_LIGHT)
        if label == "HP":
            _hp_bar(surface, bar, side)
        else:
            draw_bar(surface, bar, menos / player.max_menos, s.COLOR_MP_BLUE)
        bar = bar.move(0, 23)
    _statuses(surface, side, (panel.x, panel.y - STATUS_CHIP[1] - 8))


def _option(surface: pygame.Surface, panel: pygame.Rect, y: int, text: str, color: tuple,
            selected: bool, time: float) -> None:
    """One row of a menu; the selected one glows and has the laurel before it."""
    if selected:
        draw_selection(surface, pygame.Rect(panel.x + PADDING - 4, y - 4,
                                            panel.w - 2 * PADDING + 8, MENU_ROW_HEIGHT - 2))
        cursor = laurel(flip=True)
        sway = round(math.sin(time / CURSOR_SWAY_MS) * 2)
        surface.blit(cursor, cursor.get_rect(midright=(panel.x + MENU_TEXT_X - 6 + sway, y + 11)))
    draw_shadowed_text(surface, text, font(30), (panel.x + MENU_TEXT_X, y), color)


def draw_action_menu(surface: pygame.Surface, menu: Menu, disabled: set[str],
                     time: float) -> None:
    """The main menu: what to do this turn."""
    panel = ACTION_PANEL
    draw_panel(surface, panel, ornate=True)
    for index, option in enumerate(menu.options):
        y = panel.y + PADDING + index * MENU_ROW_HEIGHT
        selected = index == menu.selected
        color = (s.COLOR_TEXT_DISABLED if option in disabled
                 else s.COLOR_TITLE_GOLD if selected else s.COLOR_SAND)
        _option(surface, panel, y, option, color, selected, time)


def draw_list_menu(surface: pygame.Surface, menu: Menu, rows: list[Row], time: float) -> None:
    """Skills or items: name, cost or count, and what the selected one does."""
    panel = LIST_PANEL
    draw_panel(surface, panel, ornate=True)
    text_font = font(24)
    for line, (index, _) in enumerate(menu.window(LIST_ROWS)):
        row = rows[index]
        y = panel.y + PADDING + line * MENU_ROW_HEIGHT
        selected = index == menu.selected
        color = (s.COLOR_TEXT_DISABLED if not row.enabled
                 else s.COLOR_TITLE_GOLD if selected else s.COLOR_SAND)
        _option(surface, panel, y, row.label, color, selected, time)
        draw_shadowed_text(surface, row.note, text_font, (panel.right - PADDING, y + 4), color,
                           anchor="topright")

    rule_y = panel.y + PADDING + LIST_ROWS * MENU_ROW_HEIGHT
    pygame.draw.line(surface, s.COLOR_RULE, (panel.x + PADDING, rule_y),
                     (panel.right - PADDING, rule_y), 2)
    y = rule_y + 10
    for text in wrap_text(rows[menu.selected].description, text_font, panel.w - 2 * PADDING)[:3]:
        draw_shadowed_text(surface, text, text_font, (panel.x + PADDING, y), s.COLOR_TEXT_LIGHT)
        y += text_font.get_linesize()


def draw_message(surface: pygame.Surface, message: str, right_limit: int = s.SCREEN_WIDTH - 10,
                 prompt: bool = False) -> None:
    """One or more centered lines; ``prompt`` adds the "press Enter" hint as the last."""
    text_font = font(24)
    lines = message.split("\n") + (["[Enter] Continue"] if prompt else [])
    line_height = text_font.get_linesize() + 2
    box = pygame.Rect(0, 0, max(text_font.size(line)[0] for line in lines) + 2 * PADDING,
                      len(lines) * line_height + 28)
    box.midbottom = (s.SCREEN_WIDTH // 2, MESSAGE_BOTTOM)
    box.right = min(box.right, right_limit)
    draw_panel(surface, box, ornate=True)
    for i, line in enumerate(lines):
        draw_shadowed_text(surface, line, text_font, (box.centerx, box.y + 17 + i * line_height),
                           s.COLOR_TEXT_DIM if prompt and i == len(lines) - 1
                           else s.COLOR_TITLE_GOLD if i else s.COLOR_TEXT_LIGHT,
                           anchor="midtop")


def draw_hint(surface: pygame.Surface, hint: str) -> None:
    """A tip for the first fight, on a strip along the top."""
    text_font = font(24)
    box = pygame.Rect(0, 0, text_font.size(hint)[0] + 2 * PADDING, 34)
    box.midbottom = (s.SCREEN_WIDTH // 2, HINT_BOTTOM)
    draw_panel(surface, box)
    draw_shadowed_text(surface, hint, text_font, (box.centerx, box.centery + 1),
                       s.COLOR_TITLE_GOLD, anchor="center")


def draw_level_up(surface: pygame.Surface, level_up: LevelUp) -> None:
    """The card shown after a win that brought a new level: the number in a laurel wreath."""
    small = font(24)
    skills = [content.skills()[skill_id] for skill_id in level_up.skills]
    panel = LEVEL_PANEL.copy()
    panel.h = 212 + len(level_up.stats) * 28 + len(skills) * 78
    draw_panel(surface, panel, ornate=True)
    prize = medallion(LEVEL_WREATH)
    crown = prize.get_rect(midtop=(panel.centerx, panel.y + 12))
    surface.blit(prize, crown)
    draw_shadowed_text(surface, str(level_up.level), font(56), crown.center, s.COLOR_TITLE_GOLD,
                       anchor="center")
    draw_shadowed_text(surface, f"You have reached level {level_up.level}", small,
                       (panel.centerx, crown.bottom + 4), s.COLOR_TEXT_LIGHT, anchor="midtop")
    draw_meander(surface, pygame.Rect(panel.x + PADDING, crown.bottom + 30,
                                      panel.w - 2 * PADDING, 20))
    y = crown.bottom + 62
    for stat, (old, new) in level_up.stats.items():
        draw_shadowed_text(surface, STAT_NAMES.get(stat, stat), small, (panel.x + 70, y),
                           s.COLOR_SAND)
        draw_shadowed_text(surface, str(old), small, (panel.right - 146, y),
                           s.COLOR_TEXT_DIM, anchor="topright")
        draw_shadowed_text(surface, str(new), small, (panel.right - 70, y),
                           s.COLOR_TEXT_LIGHT, anchor="topright")
        pygame.draw.polygon(surface, s.COLOR_ACCENT_GOLD,
                            [(panel.right - 134, y + 2), (panel.right - 124, y + 7),
                             (panel.right - 134, y + 12)])
        y += 28
    for skill in skills:
        draw_shadowed_text(surface, f"New skill: {skill['name']}", small,
                           (panel.centerx, y + 6), s.COLOR_TITLE_GOLD, anchor="midtop")
        for i, text in enumerate(wrap_text(skill["description"], small, panel.w - 48)[:2]):
            draw_shadowed_text(surface, text, small, (panel.centerx, y + 30 + i * 22),
                               s.COLOR_TEXT_LIGHT, anchor="midtop")
        y += 78
