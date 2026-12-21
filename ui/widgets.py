"""Reusable drawing helpers for panels, bars, and text boxes."""

from __future__ import annotations

import functools
import math
from collections.abc import Sequence

import pygame

import settings as s
from systems.sprites import laurel
from ui.menu import Menu
from ui.pixel_font import PixelFont

PANEL_INSET = 5   # ornate panels: inner hairline distance from the border
PANEL_STUD = 6    # ornate panels: corner stud size
ORNAMENT_DIAMOND = 6
BAR_BORDER = 2    # bars: dark frame around the track
BAR_FRAME = (30, 24, 36)
BAR_BACK = (64, 58, 70)
BAR_TRAIL = (242, 224, 204)
BAR_SHINE = 50    # how much lighter the fill's top highlight is
CURSOR_SWAY_MS = 300


# Nominal font size → pixel scale of the pixel font (≤ 26 → 2×, ≤ 40 → 3×, ...)
FONT_SCALES = ((26, 2), (40, 3), (56, 4))
FONT_MAX_SCALE = 5


@functools.cache
def font(size: int) -> PixelFont:
    """The game's pixel font for a nominal size, shared (created once per size)."""
    scale = next((sc for limit, sc in FONT_SCALES if size <= limit), FONT_MAX_SCALE)
    return PixelFont(scale)


def draw_panel(surface: pygame.Surface, rect: pygame.Rect,
               fill: tuple = s.COLOR_DIALOGUE_BG,
               border: tuple | None = s.COLOR_ACCENT_GOLD, border_width: int = 2,
               ornate: bool = False) -> None:
    """Semi-transparent panel with an optional border.

    ``ornate`` adds an inner hairline with gold corner studs (dialogue, menus).
    """
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    panel.fill(fill)
    surface.blit(panel, rect)
    if not border:
        return
    pygame.draw.rect(surface, border, rect, border_width)
    if ornate:
        inner = rect.inflate(-PANEL_INSET * 2, -PANEL_INSET * 2)
        pygame.draw.rect(surface, tuple(c * 55 // 100 for c in border[:3]), inner, 1)
        for corner in (inner.topleft, inner.topright, inner.bottomleft, inner.bottomright):
            stud = pygame.Rect(0, 0, PANEL_STUD, PANEL_STUD)
            stud.center = corner
            pygame.draw.rect(surface, border, stud)


def draw_bar(surface: pygame.Surface, rect: pygame.Rect, ratio: float, color: tuple,
             trail: float | None = None) -> None:
    """Framed fill bar (HP, later Menos or XP); ``ratio`` is 0–1.

    ``trail`` is an optional second ratio drawn pale behind the fill: the
    part that was just lost and is still draining away.
    """
    pygame.draw.rect(surface, BAR_FRAME, rect.inflate(BAR_BORDER * 2, BAR_BORDER * 2))
    pygame.draw.rect(surface, BAR_BACK, rect)
    if trail is not None:
        pygame.draw.rect(surface, BAR_TRAIL, (rect.x, rect.y, round(rect.w * trail), rect.h))
    fill = pygame.Rect(rect.x, rect.y, round(rect.w * ratio), rect.h)
    if fill.w:
        pygame.draw.rect(surface, color, fill)
        shine = tuple(min(255, c + BAR_SHINE) for c in color)
        pygame.draw.line(surface, shine, fill.topleft, (fill.right - 1, fill.top))


@functools.cache
def _fade_strip(width: int, height: int, alpha: int, fade_down: bool) -> pygame.Surface:
    strip = pygame.Surface((width, height), pygame.SRCALPHA)
    for y in range(height):
        t = y / max(1, height - 1)
        a = alpha * (1 - t if fade_down else t)
        pygame.draw.line(strip, (0, 0, 0, int(a)), (0, y), (width, y))
    return strip


def draw_fade_strip(surface: pygame.Surface, rect: pygame.Rect, alpha: int = 150,
                    fade_down: bool = True) -> None:
    """A black band that fades out downward (or upward): soft HUD backing."""
    surface.blit(_fade_strip(rect.w, rect.h, alpha, fade_down), rect)


def draw_shadowed_text(surface: pygame.Surface, text: str, text_font: PixelFont,
                       pos: tuple[int, int], color: tuple = s.COLOR_WHITE,
                       anchor: str = "topleft") -> pygame.Rect:
    """Text with a drop shadow one font pixel down-right; returns the text rect.

    ``anchor`` names the rect point that sits at ``pos`` ("center", "midtop",
    "topright"...), so callers don't have to measure the text first.
    """
    label = text_font.render(text, True, color)
    rect = label.get_rect(**{anchor: pos})
    offset = text_font.scale
    surface.blit(text_font.render(text, True, s.COLOR_BLACK), rect.move(offset, offset))
    return surface.blit(label, rect)


def draw_wrapped_text(surface: pygame.Surface, text: str, text_font: PixelFont,
                      pos: tuple[int, int], max_width: int,
                      color: tuple = s.COLOR_WHITE) -> int:
    """Shadowed text wrapped to ``max_width``; returns the y below the last line."""
    x, y = pos
    for line in wrap_text(text, text_font, max_width):
        draw_shadowed_text(surface, line, text_font, (x, y), color)
        y += text_font.get_linesize()
    return y


def draw_list(surface: pygame.Surface, menu: Menu, area: pygame.Rect, row_height: int,
              time: float, active: bool = True, notes: Sequence[str] = ()) -> None:
    """A menu's rows with the laurel cursor, scrolled to fit ``area``.

    Args:
        time: animation clock in ms (the cursor sways).
        active: whether the keys go to this list; otherwise the selection is
            only tinted, without the cursor.
        notes: optional text per option, right-aligned (counts, prices).
    """
    cursor = laurel(flip=True)
    text_x = area.x + cursor.get_width()
    for row, (index, option) in enumerate(menu.window(area.h // row_height)):
        selected = index == menu.selected
        y = area.y + row * row_height
        color = s.COLOR_SAND
        if selected:
            color = s.COLOR_TITLE_GOLD if active else s.COLOR_ACCENT_GOLD
        rect = draw_shadowed_text(surface, option, font(24), (text_x, y + 4), color)
        if index < len(notes):
            draw_shadowed_text(surface, notes[index], font(24), (area.right, y + 4), color,
                               anchor="topright")
        if selected and active:
            sway = round(math.sin(time / CURSOR_SWAY_MS) * 2)
            surface.blit(cursor, cursor.get_rect(midright=(text_x - 6 + sway, rect.centery)))


def draw_ornament_rules(surface: pygame.Surface, around: pygame.Rect, length: int = 70,
                        gap: int = 14, color: tuple = s.COLOR_ACCENT_GOLD) -> None:
    """Gold rules ending in diamonds on both sides of ``around`` (titles, subtitles)."""
    y = around.centery
    for side in (-1, 1):
        inner = around.left - gap if side < 0 else around.right + gap
        outer = inner + side * length
        pygame.draw.line(surface, color, (inner, y), (outer, y), 2)
        x = outer + side * ORNAMENT_DIAMOND
        r = ORNAMENT_DIAMOND - 1
        pygame.draw.polygon(surface, color, [(x, y - r), (x + r, y), (x, y + r), (x - r, y)])


def draw_text_box(surface: pygame.Surface, text: str, text_font: PixelFont,
                  center: tuple[int, int], fill: tuple = (0, 0, 0, 180),
                  color: tuple = s.COLOR_WHITE, padding: tuple[int, int] = (20, 10)) -> None:
    """A single line of text on a tight translucent background (toasts, messages)."""
    text_surf = text_font.render(text, True, color)
    text_rect = text_surf.get_rect(center=center)
    draw_panel(surface, text_rect.inflate(*padding), fill=fill, border=None)
    surface.blit(text_surf, text_rect)


def wrap_text(text: str, text_font: PixelFont, max_width: int) -> list[str]:
    """Greedy word wrap into lines that fit ``max_width`` pixels."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}" if current else word
        if current and text_font.size(candidate)[0] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines
