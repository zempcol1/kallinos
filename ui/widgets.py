"""Reusable drawing helpers for panels, bars, and text boxes."""

from __future__ import annotations

import functools
import math
from collections.abc import Sequence

import numpy as np
import pygame

import settings as s
from systems.sprites import fret_corner, laurel, meander
from systems.sprites.paint import Picture, grid, noise, tones
from systems.sprites.palette import Ramp, tone
from systems.sprites.pixel_art import lerp
from ui.menu import Menu
from ui.pixel_font import PixelFont

PIXEL = 2                # screen size of one painted pixel of the interface
PANEL_SHEEN = 14         # how much lighter the glaze is at the top of a panel
PANEL_SHADOW = (3, 80)   # painted pixels a panel's shadow falls, and its alpha
PANEL_INSET = 4          # ornate panels: painted pixels between frame and inner line
FRET_MIN_SIZE = 160      # ornate panels smaller than this (screen px) get no key corners
PAGE_KEY_Y, PAGE_TOP = 34, 56   # pages: the Greek key and the content, below the title's top
ORNAMENT_DIAMOND = 6
BAR_BORDER = 2           # bars: dark frame around the track
BAR_FRAME = (12, 8, 8)
BAR_BACK = (70, 48, 42)
BAR_TRAIL = (250, 226, 190)
HP_HIGH = (128, 176, 76)
HP_MID = (232, 176, 70)
SELECTION_ALPHA = 150    # clay glow behind the selected row, fading to the right
SELECTION_PADDING = 12   # taller than the text by this much
CURSOR_SWAY_MS = 300
TOAST_PADDING = (40, 22)
VASE_SHINE = Ramp((12, 8, 8), (20, 13, 12), (28, 18, 16), (38, 25, 21), (54, 36, 29))
VASE_MARGIN = 28         # and distance of the key bands from the screen's edge


# Nominal font size → how tall its capitals are, in px (≤ 26 → 14, ≤ 40 → 21, ...)
FONT_CAPS = ((26, 14), (40, 21), (56, 28))
FONT_MAX_CAPS = 35


@functools.cache
def font(size: int) -> PixelFont:
    """The game's pixel font for a nominal size, shared (created once per size)."""
    return PixelFont(next((caps for limit, caps in FONT_CAPS if size <= limit), FONT_MAX_CAPS))


@functools.lru_cache(maxsize=64)
def _panel(size: tuple[int, int], fill: tuple, ornate: bool) -> pygame.Surface:
    """A panel painted at the interface's pixel size, its shadow below and to the right."""
    w, h = size
    drop, shadow_alpha = PANEL_SHADOW
    drop *= PIXEL
    surf = pygame.Surface((w + drop, h + drop), pygame.SRCALPHA)
    body = pygame.Rect(0, 0, w, h)
    pygame.draw.rect(surf, (0, 0, 0, shadow_alpha), body.move(drop, drop))
    # Black glaze with a soft sheen along the top
    *glaze, alpha = fill
    for y in range(0, h, PIXEL):
        sheen = PANEL_SHEEN * max(0.0, 1 - y / max(1, h * 0.6)) ** 2
        color = tuple(min(255, round(c + sheen)) for c in glaze)
        pygame.draw.rect(surf, (*color, alpha), (0, y, w, min(PIXEL, h - y)))

    border = s.COLOR_ACCENT_GOLD
    dark = lerp(border, s.COLOR_GLAZE, 0.62)
    pygame.draw.rect(surf, BAR_FRAME, body, PIXEL)
    line = body.inflate(-2 * PIXEL, -2 * PIXEL)
    pygame.draw.rect(surf, border, line, PIXEL)
    for corner in (body.topleft, (w - PIXEL, 0), (0, h - PIXEL), (w - PIXEL, h - PIXEL)):
        surf.fill((0, 0, 0, 0), (*corner, PIXEL, PIXEL))        # softly clipped corners
    if ornate:
        gap = (PANEL_INSET + 1) * PIXEL
        inner = line.inflate(-2 * gap + PIXEL * 2, -2 * gap + PIXEL * 2)
        pygame.draw.rect(surf, dark, inner, PIXEL)
        if min(size) >= FRET_MIN_SIZE:
            for flip_x in (False, True):
                for flip_y in (False, True):
                    key = fret_corner(flip_x, flip_y, border)
                    spot = key.get_rect(topleft=inner.topleft)
                    if flip_x:
                        spot.right = inner.right
                    if flip_y:
                        spot.bottom = inner.bottom
                    surf.fill(fill, spot)
                    surf.blit(key, spot)
    return surf


def draw_panel(surface: pygame.Surface, rect: pygame.Rect, fill: tuple = s.COLOR_PANEL,
               ornate: bool = False) -> None:
    """A black-glazed panel with a clay line around it.

    ``ornate`` adds the painter's second line, with Greek keys coiled into the
    corners of large panels.
    """
    surface.blit(_panel(rect.size, fill, ornate), rect)


def draw_page(surface: pygame.Surface, panel: pygame.Rect, title: str,
              margin: tuple[int, int]) -> pygame.Rect:
    """A large panel with a title over a Greek key; returns the area left for what it shows."""
    draw_panel(surface, panel, ornate=True)
    area = panel.inflate(-2 * margin[0], -2 * margin[1])
    draw_shadowed_text(surface, title, font(30), area.topleft, s.COLOR_TITLE_GOLD)
    draw_meander(surface, pygame.Rect(area.x, area.y + PAGE_KEY_Y, area.w, 10), framed=False)
    area.y += PAGE_TOP
    area.h -= PAGE_TOP
    return area


def hp_color(ratio: float) -> tuple[int, int, int]:
    """What a bar of life looks like: green, then gold, then red when it gets dangerous."""
    return HP_HIGH if ratio > 0.5 else HP_MID if ratio > 0.25 else s.COLOR_HP_RED


def draw_bar(surface: pygame.Surface, rect: pygame.Rect, ratio: float, color: tuple,
             trail: float | None = None) -> None:
    """Framed fill bar (HP, Menos, XP, volume); ``ratio`` is 0–1.

    ``trail`` is an optional second ratio drawn pale behind the fill: the
    part that was just lost and is still draining away.
    """
    pygame.draw.rect(surface, BAR_FRAME, rect.inflate(BAR_BORDER * 2, BAR_BORDER * 2))
    pygame.draw.rect(surface, BAR_BACK, rect)
    pygame.draw.rect(surface, lerp(BAR_BACK, BAR_FRAME, 0.55), (*rect.topleft, rect.w, PIXEL))
    if trail is not None:
        pygame.draw.rect(surface, BAR_TRAIL, (rect.x, rect.y, round(rect.w * trail), rect.h))
    fill = pygame.Rect(rect.x, rect.y, round(rect.w * ratio), rect.h)
    if fill.w:
        pygame.draw.rect(surface, color, fill)
        pygame.draw.rect(surface, tone(color, 0.45), (*fill.topleft, fill.w, PIXEL))
        pygame.draw.rect(surface, tone(color, -0.35),
                         (fill.x, fill.bottom - PIXEL, fill.w, PIXEL))


@functools.lru_cache(maxsize=32)
def _selection(size: tuple[int, int]) -> pygame.Surface:
    w, h = size
    surf = pygame.Surface(size, pygame.SRCALPHA)
    color = lerp(s.COLOR_ACCENT_GOLD, s.COLOR_GLAZE, 0.35)
    for x in range(0, w, PIXEL):
        alpha = SELECTION_ALPHA * (1 - x / w) ** 1.5
        surf.fill((*color, round(alpha)), (x, 0, PIXEL, h))
    for y in (0, h - PIXEL):
        surf.fill((0, 0, 0, 0), (0, y, PIXEL, PIXEL))
    return surf


def draw_selection(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """The clay-colored glow behind the selected row of a menu."""
    surface.blit(_selection(tuple(rect.size)), rect)


def draw_meander(surface: pygame.Surface, area: pygame.Rect, framed: bool = True) -> None:
    """A Greek-key band centered in ``area`` (its height is fixed by the pattern).

    ``framed`` draws the painter's lines above and below it.
    """
    band = meander(area.w, s.COLOR_ACCENT_GOLD, framed)
    surface.blit(band, band.get_rect(center=area.center))


@functools.cache
def _fade_strip(width: int, height: int, alpha: int, fade_down: bool) -> pygame.Surface:
    strip = pygame.Surface((width, height), pygame.SRCALPHA)
    for y in range(height):
        t = y / max(1, height - 1)
        t = 1 - t if fade_down else t
        a = alpha * t * t * (3 - 2 * t)
        pygame.draw.line(strip, (0, 0, 0, int(a)), (0, y), (width, y))
    return strip


def draw_fade_strip(surface: pygame.Surface, rect: pygame.Rect, alpha: int = 205,
                    fade_down: bool = True) -> None:
    """A black band that fades out downward (or upward): soft HUD backing."""
    surface.blit(_fade_strip(rect.w, rect.h, alpha, fade_down), rect)


def draw_shadowed_text(surface: pygame.Surface, text: str, text_font: PixelFont,
                       pos: tuple[int, int], color: tuple = s.COLOR_TEXT_LIGHT,
                       anchor: str = "topleft") -> pygame.Rect:
    """Text with a drop shadow one font pixel down-right; returns the text rect.

    ``anchor`` names the rect point that sits at ``pos`` ("center", "midtop",
    "topright"...), so callers don't have to measure the text first.
    """
    label = text_font.render(text, color)
    rect = label.get_rect(**{anchor: pos})
    offset = text_font.shadow
    surface.blit(text_font.render(text, s.COLOR_BLACK), rect.move(offset, offset))
    return surface.blit(label, rect)


def draw_wrapped_text(surface: pygame.Surface, text: str, text_font: PixelFont,
                      pos: tuple[int, int], max_width: int,
                      color: tuple = s.COLOR_TEXT_LIGHT) -> int:
    """Shadowed text wrapped to ``max_width``; returns the y below the last line."""
    x, y = pos
    for line in wrap_text(text, text_font, max_width):
        draw_shadowed_text(surface, line, text_font, (x, y), color)
        y += text_font.get_linesize()
    return y


def draw_list(surface: pygame.Surface, menu: Menu, area: pygame.Rect, row_height: int,
              time: float, active: bool = True, notes: Sequence[str] = ()) -> None:
    """A menu's rows with the laurel cursor, scrolled to fit ``area``, for keys and mouse.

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
        menu.rects[index] = pygame.Rect(area.x, y - 3, area.w, row_height)
        color = s.COLOR_SAND
        if selected:
            color = s.COLOR_TITLE_GOLD if active else s.COLOR_ACCENT_GOLD
            if active:
                draw_selection(surface, pygame.Rect(area.x, y - 3, area.w, font(24).get_height()
                                                    + SELECTION_PADDING))
        rect = draw_shadowed_text(surface, option, font(24), (text_x, y + 4), color)
        if index < len(notes):
            draw_shadowed_text(surface, notes[index], font(24), (area.right, y + 4), color,
                               anchor="topright")
        if selected and active:
            sway = round(math.sin(time / CURSOR_SWAY_MS) * 2)
            surface.blit(cursor, cursor.get_rect(midright=(text_x - 6 + sway, rect.centery)))


@functools.cache
def _vase(size: tuple[int, int]) -> pygame.Surface:
    w, h = size
    pic = Picture(w, h)
    y, x = grid(pic.shape)
    # The glaze shines a little where the light falls on the round body, turned on the wheel
    shine = 1 - np.hypot((x / w - 0.42) * 1.7, (y / h - 0.4) * 1.5)
    brushed = noise(pic.shape, (14, 380), "glaze") + noise(pic.shape, (5, 160), "wheel") - 1
    pic.paint(np.ones(pic.shape, bool), tones(0.9 * shine + 0.05 * brushed, VASE_SHINE, steps=30))
    surf = pic.surface()
    band = meander(w + 6 * PIXEL * 2, s.COLOR_ACCENT_GOLD)
    for y in (VASE_MARGIN, h - VASE_MARGIN - band.get_height()):
        surf.blit(band, band.get_rect(midtop=(w // 2, y)))
    return surf


def draw_vase(surface: pygame.Surface) -> None:
    """Full-screen black glaze between two Greek-key bands: title cards, Game Over."""
    surface.blit(_vase(surface.get_size()), (0, 0))


def draw_ornament_rules(surface: pygame.Surface, around: pygame.Rect, length: int = 70,
                        gap: int = 14) -> None:
    """Gold rules ending in diamonds on both sides of ``around`` (titles, subtitles)."""
    y, color = around.centery, s.COLOR_ACCENT_GOLD
    for side in (-1, 1):
        inner = around.left - gap if side < 0 else around.right + gap
        outer = inner + side * length
        pygame.draw.line(surface, color, (inner, y), (outer, y), 2)
        x = outer + side * ORNAMENT_DIAMOND
        r = ORNAMENT_DIAMOND - 1
        pygame.draw.polygon(surface, color, [(x, y - r), (x + r, y), (x, y + r), (x - r, y)])


def draw_text_box(surface: pygame.Surface, text: str, text_font: PixelFont,
                  center: tuple[int, int]) -> None:
    """A single line of text on a small framed panel (toasts)."""
    box = pygame.Rect((0, 0), text_font.size(text)).inflate(TOAST_PADDING)
    box.center = center
    draw_panel(surface, box, fill=s.COLOR_TOAST)
    # The descender rows make a line look high in its box: nudge it down by one pixel
    draw_shadowed_text(surface, text, text_font, (center[0], center[1] + text_font.shadow),
                       anchor="center")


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
