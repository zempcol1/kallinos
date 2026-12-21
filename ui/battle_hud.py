"""Combat panels: name plates, bars, status icons, menus, messages, level-up card."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pygame

import settings as s
from systems import content
from systems.sprites import laurel, portrait
from systems.sprites.status_icons import status_icon
from ui.widgets import draw_bar, draw_panel, draw_shadowed_text, font, wrap_text

if TYPE_CHECKING:
    from entities.enemy import Enemy
    from entities.player import Player
    from systems.progression import LevelUp
    from ui.battle_stage import Side
    from ui.menu import Menu

ENEMY_PANEL = pygame.Rect(36, 40, 280, 74)
PLAYER_PANEL = pygame.Rect(20, s.SCREEN_HEIGHT - 124, 372, 104)
ACTION_PANEL = pygame.Rect(s.SCREEN_WIDTH - 250, s.SCREEN_HEIGHT - 212, 230, 192)
LIST_PANEL = pygame.Rect(s.SCREEN_WIDTH - 384, s.SCREEN_HEIGHT - 250, 364, 230)
LEVEL_PANEL = pygame.Rect(s.SCREEN_WIDTH // 2 - 200, 84, 400, 280)
PANEL_FILL = (22, 26, 48, 230)
MENU_ROW_HEIGHT = 33
LIST_ROWS = 4
MESSAGE_Y = s.SCREEN_HEIGHT - 166
HINT_Y = 14
BAR_HEIGHT = 10
PLAYER_BAR_WIDTH = 126
CURSOR_SWAY_MS = 300
ICON_SPACING = 40

HP_HIGH = (96, 172, 84)
HP_MID = (222, 172, 62)
HP_LOW = s.COLOR_HP_RED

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
    color = HP_HIGH if shown > 0.5 else HP_MID if shown > 0.25 else HP_LOW
    draw_bar(surface, rect, shown, color, trail=side.trail_hp / side.max_hp)


def _statuses(surface: pygame.Surface, side: Side, pos: tuple[int, int]) -> None:
    """A row of status icons, each with the turns it has left."""
    x, y = pos
    for status, turns in side.view.statuses:
        icon = status_icon(status)
        surface.blit(icon, (x, y))
        draw_shadowed_text(surface, str(turns), font(20), (x + icon.get_width() + 4, y + 2),
                           s.COLOR_TEXT_LIGHT)
        x += ICON_SPACING


def draw_enemy_panel(surface: pygame.Surface, foe: Enemy, side: Side) -> None:
    """Name plate with HP, the statuses below it."""
    panel = ENEMY_PANEL
    draw_panel(surface, panel, fill=PANEL_FILL, ornate=True)
    draw_shadowed_text(surface, foe.name, font(30), (panel.x + 18, panel.y + 12),
                       s.COLOR_TITLE_GOLD)
    draw_shadowed_text(surface, "HP", font(22), (panel.x + 20, panel.y + 42), s.COLOR_SAND)
    _hp_bar(surface, pygame.Rect(panel.x + 56, panel.y + 46, panel.w - 80, BAR_HEIGHT), side)
    _statuses(surface, side, (panel.x + 8, panel.bottom + 8))


def draw_player_panel(surface: pygame.Surface, player: Player, level: int, side: Side) -> None:
    """Portrait, name, level, HP and Menos, the statuses above it."""
    panel = PLAYER_PANEL
    draw_panel(surface, panel, fill=PANEL_FILL, ornate=True)
    face = portrait(player.look, factor=1)
    frame = face.get_rect(midleft=(panel.x + 16, panel.centery))
    pygame.draw.rect(surface, s.COLOR_PORTRAIT_BG, frame)
    surface.blit(face, frame)
    pygame.draw.rect(surface, s.COLOR_ACCENT_GOLD, frame.inflate(4, 4), 2)

    x = frame.right + 18
    draw_shadowed_text(surface, player.name, font(30), (x, panel.y + 14), s.COLOR_TITLE_GOLD)
    draw_shadowed_text(surface, f"Lv {level}", font(22), (panel.right - 20, panel.y + 18),
                       s.COLOR_SAND, anchor="topright")
    bar = pygame.Rect(x + 68, panel.y + 50, PLAYER_BAR_WIDTH, BAR_HEIGHT)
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
        bar = bar.move(0, 24)
    _statuses(surface, side, (panel.x + 8, panel.y - 28))


def _cursor(surface: pygame.Surface, midright: tuple[int, int], time: float) -> None:
    sway = round(math.sin(time / CURSOR_SWAY_MS) * 2)
    cursor = laurel(flip=True)
    surface.blit(cursor, cursor.get_rect(midright=(midright[0] + sway, midright[1])))


def draw_action_menu(surface: pygame.Surface, menu: Menu, disabled: set[str],
                     time: float) -> None:
    """The main menu: what to do this turn."""
    panel = ACTION_PANEL
    draw_panel(surface, panel, fill=PANEL_FILL, ornate=True)
    for index, option in enumerate(menu.options):
        y = panel.y + 18 + index * MENU_ROW_HEIGHT
        selected = index == menu.selected
        color = (s.COLOR_TEXT_DISABLED if option in disabled
                 else s.COLOR_TITLE_GOLD if selected else s.COLOR_SAND)
        draw_shadowed_text(surface, option, font(30), (panel.x + 64, y), color)
        if selected:
            _cursor(surface, (panel.x + 56, y + 10), time)


def draw_list_menu(surface: pygame.Surface, menu: Menu, rows: list[Row], time: float) -> None:
    """Skills or items: name, cost or count, and what the selected one does."""
    panel = LIST_PANEL
    draw_panel(surface, panel, fill=PANEL_FILL, ornate=True)
    text_font = font(24)
    for line, (index, _) in enumerate(menu.window(LIST_ROWS)):
        row = rows[index]
        y = panel.y + 20 + line * MENU_ROW_HEIGHT
        selected = index == menu.selected
        color = (s.COLOR_TEXT_DISABLED if not row.enabled
                 else s.COLOR_TITLE_GOLD if selected else s.COLOR_SAND)
        draw_shadowed_text(surface, row.label, font(30), (panel.x + 68, y), color)
        draw_shadowed_text(surface, row.note, text_font, (panel.right - 20, y + 4), color,
                           anchor="topright")
        if selected:
            _cursor(surface, (panel.x + 60, y + 10), time)

    rule_y = panel.y + 22 + LIST_ROWS * MENU_ROW_HEIGHT
    pygame.draw.line(surface, s.COLOR_ACCENT_GOLD, (panel.x + 20, rule_y),
                     (panel.right - 20, rule_y))
    y = rule_y + 8
    for text in wrap_text(rows[menu.selected].description, text_font, panel.w - 40)[:3]:
        draw_shadowed_text(surface, text, text_font, (panel.x + 20, y), s.COLOR_TEXT_LIGHT)
        y += text_font.get_linesize()


def draw_message(surface: pygame.Surface, message: str, right_limit: int = s.SCREEN_WIDTH - 10,
                 prompt: bool = False) -> None:
    """One or more centered lines; ``prompt`` adds the "press Enter" hint as the last."""
    text_font = font(24)
    lines = message.split("\n") + (["[Enter] Continue"] if prompt else [])
    line_height = text_font.get_linesize() + 2
    box = pygame.Rect(0, 0, max(text_font.size(line)[0] for line in lines) + 40,
                      len(lines) * line_height + 20)
    box.midbottom = (s.SCREEN_WIDTH // 2, MESSAGE_Y + 34)
    box.right = min(box.right, right_limit)
    draw_panel(surface, box, fill=PANEL_FILL, ornate=True)
    for i, line in enumerate(lines):
        draw_shadowed_text(surface, line, text_font, (box.centerx, box.y + 12 + i * line_height),
                           s.COLOR_TEXT_DIM if prompt and i == len(lines) - 1
                           else s.COLOR_TITLE_GOLD if i else s.COLOR_WHITE, anchor="midtop")


def draw_level_up(surface: pygame.Surface, level_up: LevelUp) -> None:
    """The card shown after a win that brought a new level."""
    small = font(24)
    skills = [content.skills()[skill_id] for skill_id in level_up.skills]
    panel = LEVEL_PANEL.copy()
    panel.h = 78 + len(level_up.stats) * 28 + len(skills) * 78 + 14
    draw_panel(surface, panel, fill=PANEL_FILL, ornate=True)
    draw_shadowed_text(surface, f"Level {level_up.level}!", font(48),
                       (panel.centerx, panel.y + 22), s.COLOR_TITLE_GOLD, anchor="midtop")
    y = panel.y + 74
    for stat, (old, new) in level_up.stats.items():
        draw_shadowed_text(surface, STAT_NAMES.get(stat, stat), small, (panel.x + 70, y),
                           s.COLOR_SAND)
        draw_shadowed_text(surface, str(old), small, (panel.right - 126, y),
                           s.COLOR_TEXT_DIM, anchor="topright")
        draw_shadowed_text(surface, str(new), small, (panel.right - 70, y),
                           s.COLOR_TEXT_LIGHT, anchor="topright")
        pygame.draw.polygon(surface, s.COLOR_ACCENT_GOLD,
                            [(panel.right - 114, y + 2), (panel.right - 104, y + 7),
                             (panel.right - 114, y + 12)])
        y += 28
    for skill in skills:
        draw_shadowed_text(surface, f"New skill: {skill['name']}", small,
                           (panel.centerx, y + 6), s.COLOR_TITLE_GOLD, anchor="midtop")
        for i, text in enumerate(wrap_text(skill["description"], small, panel.w - 48)[:2]):
            draw_shadowed_text(surface, text, small, (panel.centerx, y + 30 + i * 22),
                               s.COLOR_TEXT_LIGHT, anchor="midtop")
        y += 78
