"""Plants and rocks: olive, cypress, plane, pine and fig trees, bushes, boulders.

Trees are one sprite each (trunk and crown together) and are drawn
depth-sorted with characters, so the player can walk behind them. Each
generator takes ``(w, h, variant)``: the size in tiles fills the canvas and
``variant`` reseeds the shape, so neighbouring trees don't look identical.
"""

from __future__ import annotations

import math
import random

import pygame

import settings as s
from systems.sprites.palette import FOLIAGE, Ramp, ball_light, fill_lit, shape_mask, smooth
from systems.sprites.pixel_art import (
    Color, cached, canvas, outline, scale, seeded, shade, stamp,
)

T = s.TILE_SIZE
OUTLINE = (45, 34, 28)

# ── Palette ──────────────────────────────────────────────────────────────────
OLIVE_LEAVES = (  # deep shade → silver tips
    (44, 60, 44), (70, 92, 58), (104, 126, 78), (146, 164, 104), (192, 202, 150),
)
OLIVE_FRUIT = (60, 40, 64)
OLIVE_FRUIT_GREEN = (150, 158, 78)
OLIVE_BARK = (160, 132, 96)
OLIVE_BARK_DARK = (106, 84, 60)
OLIVE_BARK_DEEP = (66, 50, 38)
OLIVE_BARK_LIGHT = (206, 180, 134)

CYPRESS = (52, 86, 58)
CYPRESS_DARK = (34, 60, 44)
CYPRESS_LIGHT = (84, 122, 74)

PLANE_LEAVES = ((36, 62, 38), (58, 94, 48), (90, 132, 62), (136, 172, 84), (184, 206, 120))
PLANE_BARK = ((196, 190, 158), (148, 144, 116), (100, 98, 78), (62, 60, 48))
PLANE_PATCHES = ((224, 216, 180), (110, 118, 90), (156, 126, 84), (128, 132, 100))

PINE_NEEDLES = ((38, 62, 40), (62, 96, 50), (104, 138, 64), (150, 178, 88), (198, 212, 130))
PINE_BARK = ((196, 150, 112), (150, 104, 80), (98, 66, 54), (62, 42, 36))

FIG_LEAF_DARK = (62, 104, 50)
FIG_BARK = (150, 146, 136)
FIG_BARK_DARK = (102, 98, 92)
FIG_FRUIT = (104, 54, 92)
FIG_FRUIT_LIGHT = (156, 98, 136)

MOSS = (100, 128, 66)


# ── Shared building blocks ───────────────────────────────────────────────────

def _trunk(surf: pygame.Surface, rng: random.Random, base: tuple[int, int], height: int,
           widths: tuple[float, float], lean: float, wobble: float,
           bark: tuple[Color, Color, Color]) -> tuple[int, int]:
    """Draw a tapering, slightly sinuous trunk; returns its top center.

    ``widths`` is (base, top) in px. Bark is (mid, dark, light); the left side
    catches the light and the right side is in shade.
    """
    mid, dark, light = bark
    base_x, base_y = base
    phase = rng.random() * math.tau
    top = (base_x, base_y)
    for i in range(height):
        t = i / max(1, height - 1)
        flare = max(0.0, 1 - t * 6) * 3       # roots spread at the very bottom
        w = widths[0] + (widths[1] - widths[0]) * t + flare
        cx = base_x + lean * t + math.sin(t * math.pi * 1.6 + phase) * wobble
        left, right = round(cx - w / 2), round(cx + w / 2)
        y = base_y - i
        pygame.draw.line(surf, mid, (left, y), (right, y))
        surf.set_at((left, y), light)
        if right - left > 4:
            surf.set_at((left + 1, y), light)
        pygame.draw.line(surf, dark, (right - max(1, (right - left) // 3), y), (right, y))
        top = (round(cx), y)
    return top


def _limb(surf: pygame.Surface, start: tuple[int, int], end: tuple[int, int],
          width: int, color: Color, shadow: Color) -> None:
    """A branch from ``start`` to ``end`` with a shaded underside."""
    pygame.draw.line(surf, shadow, (start[0] + 1, start[1] + 1), (end[0] + 1, end[1] + 1), width)
    pygame.draw.line(surf, color, start, end, width)


def _limb_clumps(rng: random.Random, top: tuple[int, int], crown: pygame.Rect, limbs: int,
                 size: tuple[int, int],
                 filler: int = 0) -> list[tuple[tuple[int, int], pygame.Rect]]:
    """Spread limb ends over the crown and hang 2–3 oval clumps on each.

    ``filler`` adds clumps anywhere inside the crown oval to fill big crowns.
    Returns (limb end, clump rect) pairs; clumps are sorted back to front.
    """
    result = []
    for i in range(limbs):
        t = (i + 0.5) / limbs
        end = (int(crown.left + crown.w * (0.15 + 0.7 * t) + rng.randint(-2, 2)),
               int(crown.top + crown.h * rng.uniform(0.3, 0.55)))
        for _ in range(rng.randint(2, 3)):
            w = rng.randint(*size)
            h = max(4, int(w * rng.uniform(0.6, 0.75)))
            rect = pygame.Rect(0, 0, w, h)
            rect.center = (end[0] + rng.randint(-w // 3, w // 3),
                           end[1] + rng.randint(-h // 2, h // 3))
            rect.clamp_ip(crown)
            result.append((end, rect))
    while filler > 0:
        w = rng.randint(*size)
        rect = pygame.Rect(0, 0, w, int(w * 0.7))
        rect.center = (rng.randint(crown.left, crown.right), rng.randint(crown.top, crown.bottom))
        nx = (rect.centerx - crown.centerx) / (crown.w / 2)
        ny = (rect.centery - crown.centery) / (crown.h / 2)
        if nx * nx + ny * ny <= 0.45:
            rect.clamp_ip(crown)
            result.append((top, rect))
            filler -= 1
    # A crowning clump on top so the silhouette is a dome, not a row
    w = size[1] + 2
    rect = pygame.Rect(0, 0, w, int(w * 0.7))
    rect.midtop = (crown.centerx + rng.randint(-3, 3), crown.top)
    result.append((top, rect))
    result.sort(key=lambda pair: pair[1].centery)
    return result


# ── Twisting trunks and leaf tufts (olive, pine) ─────────────────────────────

Strand = list[tuple[float, float, float]]   # (x, y, width) from the base up


def _strand(surf: pygame.Surface, points: Strand,
            bark: tuple[Color, Color, Color, Color]) -> None:
    """One twisting trunk strand, lit on its left edge and shaded on its right.

    Several overlapping strands drawn back to front read as a braided,
    gnarled olive trunk. Bark is (light, mid, dark, deep).
    """
    light, mid, dark, deep = bark
    for (x0, y0, w0), (x1, y1, w1) in zip(points, points[1:]):
        rows = max(1, round(abs(y1 - y0)))
        for i in range(rows + 1):
            t = i / rows
            x, y, w = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w0 + (w1 - w0) * t
            left, right = round(x - w / 2), round(x + w / 2)
            row = round(y)
            pygame.draw.line(surf, mid, (left, row), (right, row))
            pygame.draw.line(surf, dark, (right - max(1, round(w / 3)), row), (right, row))
            surf.set_at((right, row), deep)
            surf.set_at((left, row), light)
            if w > 4:
                surf.set_at((left + 1, row), light)


def _leafy_clump(surf: pygame.Surface, rng: random.Random, center: tuple[float, float],
                 radii: tuple[float, float], tones: tuple[Color, ...],
                 leaf: list[str] | None = None) -> None:
    """A rounded mass of small leaves: serrated edge, shadow below, lit top-left.

    ``tones`` runs from deep shade to the brightest leaf tips (5 colors).
    ``leaf`` (a small grid, ``l`` leaf / ``v`` vein) stamps whole leaves on the
    lit side, for big-leaved trees like the plane.
    """
    deep, dark, mid, light, tip = tones
    cx, cy = center
    rx, ry = radii
    # Serrated silhouette: leaf points sticking out all around the edge
    steps = int((rx + ry) * 1.6)
    for i in range(steps):
        a = math.tau * i / steps + rng.uniform(-0.1, 0.1)
        ex, ey = cx + math.cos(a) * rx, cy + math.sin(a) * ry
        length = rng.uniform(1, 2.4)
        color = dark if math.sin(a) > 0.2 else (mid if math.sin(a) > -0.6 else light)
        pygame.draw.line(surf, color, (round(ex), round(ey)),
                         (round(ex + math.cos(a) * length), round(ey + math.sin(a) * length)))
    body = pygame.Rect(0, 0, round(rx * 2), round(ry * 2))
    body.center = (round(cx), round(cy))
    pygame.draw.ellipse(surf, dark, body)
    pygame.draw.ellipse(surf, deep, (body.x + 1, body.centery, body.w - 1, body.h // 2 + 1))
    pygame.draw.ellipse(surf, dark, body.inflate(-2, -3).move(0, -1))
    pygame.draw.ellipse(surf, mid, body.inflate(-round(rx * 0.5), -round(ry * 0.6)).move(-1, -2))
    glow = pygame.Rect(0, 0, round(rx * 0.9), round(ry * 0.7))
    glow.center = (round(cx - rx * 0.3), round(cy - ry * 0.4))
    pygame.draw.ellipse(surf, light, glow)
    # Individual leaves: light flecks up top, dark separations below
    for _ in range(int(rx * ry * 0.9)):
        x = cx + rng.uniform(-rx, rx) * 0.9
        y = cy + rng.uniform(-ry, ry) * 0.9
        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 0.8:
            continue
        upper = (x - cx) / rx * 0.4 + (y - cy) / ry < -0.1
        if upper:
            color, dx = (tip if rng.random() < 0.5 else light), 1
        else:
            color, dx = (deep if (y - cy) > ry * 0.3 else dark), -1
        surf.set_at((round(x), round(y)), color)
        surf.set_at((round(x) + dx, round(y) - 1), color)
    if leaf:
        for _ in range(int(rx * ry * 0.06) + 1):
            x = cx + rng.uniform(-rx * 0.7, rx * 0.3)
            y = cy + rng.uniform(-ry * 0.8, 0)
            stamp(surf, leaf, {"l": rng.choice((light, tip)), "v": mid},
                  (round(x) - len(leaf[0]) // 2, round(y) - len(leaf) // 2))


# ── Olive tree ───────────────────────────────────────────────────────────────

@cached
def olive_tree(w: int = 3, h: int = 3, variant: int = 0) -> pygame.Surface:
    """Old olive: a braided, hollow trunk under a silvery crown of leaf clumps."""
    return scale(olive_tree_logical(w, h, variant))


@cached
def olive_tree_logical(w: int = 3, h: int = 3, variant: int = 0) -> pygame.Surface:
    """The olive at logical size, outlined (the title screen reuses it)."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("olive", w, h, variant)
    k = pw / (3 * T)                      # proportions are designed for a 3×3 tree
    bark = (OLIVE_BARK_LIGHT, OLIVE_BARK, OLIVE_BARK_DARK, OLIVE_BARK_DEEP)
    bx, by = pw / 2 + rng.uniform(-2, 2), ph - 3
    lean = rng.choice((-1, 1))
    spread = rng.uniform(0.85, 1.15)

    # Flared roots gripping the ground
    for dx in (-9, -6, 6, 9):
        pygame.draw.line(surf, OLIVE_BARK_DARK, (bx, by - 2), (bx + dx * k, by + 1), 2)
        pygame.draw.line(surf, OLIVE_BARK, (bx, by - 3), (bx + dx * k, by), 1)

    # Two or three strands twist around each other and fork into limbs
    left_end = (bx - 13 * k * spread, by - 25 * k)
    right_end = (bx + 12 * k * spread, by - 27 * k)
    strands = [
        [(bx + 3 * k, by, 8 * k), (bx + 1 * k, by - 7 * k, 6 * k),
         (bx + 4 * k * lean, by - 15 * k, 5 * k), (*right_end, 3)],
        [(bx - 3 * k, by, 8 * k), (bx - 2 * k, by - 8 * k, 6 * k),
         (bx - 6 * k * lean, by - 16 * k, 4 * k), (*left_end, 3)],
    ]
    if variant % 2 == 0:
        strands.insert(1, [(bx, by - 1, 6 * k), (bx - 1 * k * lean, by - 11 * k, 4 * k),
                           (bx + 2 * k, by - 21 * k, 3 * k), (bx + rng.uniform(-3, 3),
                                                             by - 30 * k, 2)])
    for strand in strands:
        _strand(surf, strand, bark)
    # The hollow where the strands part, and spiral fissures
    hollow = pygame.Rect(0, 0, round(4 * k), round(6 * k))
    hollow.center = (round(bx), round(by - 12 * k))
    pygame.draw.ellipse(surf, OLIVE_BARK_DEEP, hollow)
    pygame.draw.line(surf, OLIVE_BARK_DARK, hollow.topright, hollow.bottomright)
    for i in range(3):
        y0 = by - rng.uniform(1, 6) * k
        x0 = bx + (i - 1) * 3 * k
        pygame.draw.line(surf, OLIVE_BARK_DARK, (x0, y0), (x0 - 2 * lean, y0 - 5 * k))

    # Crown: small leaf clumps on branch tips around a loose dome, with gaps
    # where the twisting limbs show through. Anchors are (dx, dy, radius)
    # relative to the trunk base, designed for a 3×3 tree.
    anchors = [(-15, -24, 5.5), (-10, -33, 6), (-1, -38, 6), (9, -34, 6), (15, -25, 5.5),
               (3, -27, 4.5)]
    if w >= 4:
        anchors += [(-21, -29, 4.5), (20, -31, 4.5), (-5, -44, 5)]
    clumps = []
    for dx, dy, r in anchors:
        jx, jy = rng.uniform(-2, 2), rng.uniform(-1.5, 1.5)
        rx, ry = r * k, r * k * 0.8
        x = max(rx + 3, min(pw - rx - 3, bx + (dx + jx) * k * spread))
        y = max(ry + 3, by + (dy + jy) * k)
        clumps.append((x, y, rx, ry))
    fork = (bx, by - 16 * k)
    for x, y, _, _ in clumps:
        limb = left_end if x < bx else right_end
        mid = ((limb[0] + x) / 2, (limb[1] + y) / 2 + 2)
        pygame.draw.lines(surf, OLIVE_BARK_DARK, False, [fork, limb, mid, (x, y + 2)], 2)
        pygame.draw.lines(surf, OLIVE_BARK, False, [limb, mid, (x - 1, y + 1)], 1)
    for x, y, rx, ry in sorted(clumps, key=lambda c: c[1]):
        _leafy_clump(surf, rng, (x, y), (rx, ry), OLIVE_LEAVES)

    # Olives hang on the undersides of the clumps
    for cx, cy, rx, ry in clumps:
        for _ in range(2):
            x = round(cx + rng.uniform(-rx, rx) * 0.6)
            y = round(cy + ry * rng.uniform(0.3, 0.7))
            surf.set_at((x, y), OLIVE_FRUIT if rng.random() < 0.7 else OLIVE_FRUIT_GREEN)
    return outline(surf, OUTLINE)


def olive_tree_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    return [(pw // 2 - 6, ph - 7, 12, 5)]


def tree_shadow(w: int, h: int, variant: int = 0) -> list[tuple[str, tuple[int, int, int, int]]]:
    """Crown shadow on the ground, cast slightly toward the bottom-right."""
    pw, ph = w * T, h * T
    sw = int(pw * 0.8)
    return [("ellipse", (pw // 2 - sw // 2 + 3, ph - 9, sw, 9))]


# ── Cypress ──────────────────────────────────────────────────────────────────

@cached
def cypress(w: int = 2, h: int = 4, variant: int = 0) -> pygame.Surface:
    """Mediterranean cypress: a tall, dark green flame."""
    return scale(cypress_logical(w, h, variant))


@cached
def cypress_logical(w: int = 2, h: int = 4, variant: int = 0) -> pygame.Surface:
    """The cypress at logical size, outlined (the combat backdrop reuses it)."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("cypress", w, h, variant)
    cx = pw // 2
    base_y = ph - 3
    top_y = 1
    max_half = min(pw // 2 - 3, round(ph * 0.14)) + rng.randint(0, 1)

    # Stubby trunk under the foliage
    pygame.draw.rect(surf, OLIVE_BARK_DARK, (cx - 1, base_y - 4, 3, 5))
    surf.set_at((cx - 1, base_y), OLIVE_BARK)

    # Flame silhouette: widest about two thirds of the way down
    height = base_y - 3 - top_y
    for i in range(height):
        t = i / height                      # 0 at the tip, 1 at the base
        profile = math.sin(min(1.0, t / 0.72) * math.pi / 2) ** 0.8
        if t > 0.85:
            profile *= 1 - (t - 0.85) * 1.6
        half = max(1, round(max_half * profile + math.sin(i * 0.9 + variant) * 0.6))
        y = top_y + i
        pygame.draw.line(surf, CYPRESS, (cx - half, y), (cx + half - 1, y))
        surf.set_at((cx - half, y), CYPRESS_LIGHT)
        pygame.draw.line(surf, CYPRESS_DARK, (cx + half // 3, y), (cx + half - 1, y))

    # Scale-leaf tufts: light on the lit left side, dark on the right
    for _ in range(pw * ph // 8):
        x = rng.randrange(1, pw - 1)
        y = rng.randrange(top_y, base_y - 3)
        if not surf.get_at((x, y)).a:
            continue
        lit = x < cx + rng.randint(-2, 1)
        color = CYPRESS_LIGHT if lit else CYPRESS_DARK
        for dx in range(rng.randint(1, 3)):
            if x + dx < pw and surf.get_at((x + dx, y)).a:
                surf.set_at((x + dx, y), color)
        if lit and surf.get_at((x, y + 1)).a:
            surf.set_at((x, y + 1), CYPRESS)
    return outline(surf, OUTLINE)


def cypress_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    return [(pw // 2 - 4, ph - 6, 8, 4)]


def cypress_shadow(w: int, h: int, variant: int = 0) -> list[tuple[str, tuple[int, int, int, int]]]:
    pw, ph = w * T, h * T
    return [("ellipse", (pw // 2 - 5, ph - 7, 14, 6))]


# ── Oriental plane (platanos) ────────────────────────────────────────────────

_PLANE_LEAF = [  # a palmate plane leaf
    "l.l.l",
    "lllll",
    ".lvl.",
    "..v..",
]


@cached
def plane_tree(w: int = 6, h: int = 6, variant: int = 0) -> pygame.Surface:
    """Oriental plane: a massive mottled trunk under a vast, broad crown."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("plane", w, h, variant)
    k = pw / (6 * T)                      # designed for a 6×6 tree
    bx, by = pw / 2 + rng.uniform(-3, 3), ph - 4

    # Buttressed base, then a short massive trunk splitting into great limbs
    for dx in (-18, -12, 12, 18):
        pygame.draw.line(surf, PLANE_BARK[2], (bx, by - 4), (bx + dx * k, by + 1), 3)
    fork_y = by - 30 * k
    limbs = [(-30, -52), (-12, -66), (10, -64), (30, -50)]
    for i, (dx, dy) in enumerate(limbs):
        side = -1 if dx < 0 else 1
        _strand(surf, [(bx + side * 5 * k, by, 12 * k), (bx + side * 4 * k, fork_y, 9 * k),
                       (bx + dx * 0.5 * k, by + dy * 0.75 * k, 6 * k),
                       (bx + dx * k, by + dy * k, 3 * k)], PLANE_BARK)
    _strand(surf, [(bx, by, 18 * k), (bx - 1, by - 14 * k, 14 * k), (bx, fork_y + 2, 11 * k)],
            PLANE_BARK)
    # Plane bark sheds in pale and olive patches: a camouflage mosaic
    mask = pygame.mask.from_surface(surf)
    for _ in range(int(260 * k * k)):
        x = round(bx + rng.uniform(-22, 22) * k)
        y = rng.randrange(int(by - 60 * k), ph)
        if not mask.get_at((x, y)) or surf.get_at((x, y))[:3] == PLANE_BARK[3][:3]:
            continue
        color = rng.choice(PLANE_PATCHES)
        for _ in range(rng.randint(3, 7)):   # an irregular blotch of a few pixels
            px, py = x + rng.randint(-2, 2), y + rng.randint(-1, 1)
            if 0 <= px < pw and 0 <= py < ph and mask.get_at((px, py)):
                surf.set_at((px, py), color)

    # Broad dome of big leaf clumps
    anchors = [(-36, -46, 12), (-24, -62, 14), (-4, -72, 15), (16, -66, 14), (34, -50, 12),
               (-12, -50, 11), (18, -48, 11), (2, -56, 12), (-40, -34, 8), (40, -36, 8)]
    clumps = []
    for dx, dy, r in anchors:
        rx, ry = r * k, r * k * 0.78
        x = max(rx + 3, min(pw - rx - 3, bx + (dx + rng.uniform(-3, 3)) * k))
        y = max(ry + 3, by + (dy + rng.uniform(-2, 2)) * k)
        clumps.append((x, y, rx, ry))
    for x, y, rx, ry in sorted(clumps, key=lambda c: c[1]):
        _leafy_clump(surf, rng, (x, y), (rx, ry), PLANE_LEAVES, _PLANE_LEAF)
    return scale(outline(surf, OUTLINE))


def plane_tree_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    return [(pw // 2 - w * 2 - 2, ph - 10, w * 4 + 4, 8)]


# ── Aleppo pine ──────────────────────────────────────────────────────────────

@cached
def aleppo_pine(w: int = 4, h: int = 5, variant: int = 0) -> pygame.Surface:
    """Aleppo pine: a leaning reddish trunk carrying flat clouds of needles."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("pine", w, h, variant)
    k = pw / (4 * T)                      # designed for a 4×5 tree
    lean = rng.choice((-1, 1)) * rng.uniform(0.6, 1.0)
    bx, by = pw / 2 - lean * 8 * k, ph - 3

    bend = rng.uniform(-4, 4)
    trunk = [(bx, by, 6 * k), (bx + (lean * 3 + bend) * k, by - 20 * k, 5 * k),
             (bx + lean * 12 * k, by - 42 * k, 4 * k), (bx + lean * 16 * k, by - 60 * k, 2)]
    _strand(surf, trunk, PINE_BARK)
    for _ in range(int(24 * k)):   # flaky, plated bark
        i = rng.randrange(len(trunk) - 1)
        (x0, y0, _), (x1, y1, _) = trunk[i], trunk[i + 1]
        t = rng.random()
        x = x0 + (x1 - x0) * t + rng.uniform(-1.5, 1.5)
        surf.set_at((round(x), round(y0 + (y1 - y0) * t)), PINE_BARK[2])

    def trunk_at(y: float) -> tuple[float, float]:
        for (x0, y0, _), (x1, y1, _) in zip(trunk, trunk[1:]):
            if y1 <= y <= y0:
                return x0 + (x1 - x0) * (y0 - y) / (y0 - y1), y
        return trunk[-1][0], trunk[-1][1]

    # An open, irregular crown of needle clouds on upward-angled branches
    top_x = bx + lean * 16 * k
    anchors = [(0, -64, 10), (-14, -56, 9), (13, -54, 9), (-22, -44, 8), (20, -42, 8),
               (-6, -48, 8), (6, -40, 7), (-12, -34, 6)]
    clouds = []
    for dx, dy, r in anchors:
        rx, ry = r * k, r * k * 0.7
        x = max(rx + 3, min(pw - rx - 3, top_x + (dx + rng.uniform(-2, 2)) * k))
        y = max(ry + 3, by + (dy + rng.uniform(-2, 2)) * k)
        clouds.append((x, y, rx, ry))
    for x, y, _, _ in clouds:
        root = trunk_at(min(by - 8 * k, y + 10 * k))
        pygame.draw.line(surf, PINE_BARK[2], root, (x, y + 2), 2)
        pygame.draw.line(surf, PINE_BARK[1], (root[0], root[1] - 1), (x, y + 1), 1)
    for x, y, rx, ry in sorted(clouds, key=lambda c: c[1]):
        _leafy_clump(surf, rng, (x, y), (rx, ry), PINE_NEEDLES)
    return scale(outline(surf, OUTLINE))


def aleppo_pine_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    k = pw / (4 * T)
    return [(round(pw / 2 - 5 * k), ph - 7, round(10 * k), 5)]


def pine_shadow(w: int, h: int, variant: int = 0) -> list[tuple[str, tuple[int, int, int, int]]]:
    """Open crown: a lighter, irregular pair of shadow blobs."""
    pw, ph = w * T, h * T
    return [("ellipse", (pw // 2 - pw // 3, ph - 8, pw // 2, 7)),
            ("ellipse", (pw // 2, ph - 10, pw // 3, 6))]


# ── Fig tree ─────────────────────────────────────────────────────────────────

_FIG_TONES = ((34, 62, 42), (54, 94, 48), (86, 136, 58), (130, 178, 80), (178, 212, 116))
_FIG_LEAVES = [  # a broad, lobed fig leaf
    "ll.ll",
    "llvll",
    ".lvl.",
    "..v..",
]
_FIG = [
    ".g.",
    "pPp",
    "ppp",
    ".p.",
]


@cached
def fig_tree(w: int = 3, h: int = 3, variant: int = 0, ripe: bool = True) -> pygame.Surface:
    """Many-stemmed fig with broad leaves; ``ripe`` hangs purple figs in it.

    At 2×2 tiles or smaller it grows as a low fig bush.
    """
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("fig", w, h, variant)
    bushy = w <= 2
    base = (pw // 2, ph - 3)

    # Smooth grey stems fanning out low from the base
    bark = (FIG_BARK, FIG_BARK_DARK, shade(FIG_BARK, 0.25))
    top = base if bushy else _trunk(surf, rng, base, int(ph * 0.25), (6, 4),
                                     rng.uniform(-1, 1), 0.6, bark)
    if bushy:
        # Low and wide: lobes sit right above short stems
        crown = pygame.Rect(1, 2, pw - 2, ph - 4)
        lobes = [(1, ph - 19, 14, 11), (pw - 15, ph - 19, 14, 11),
                 (pw // 2 - 8, ph - 27, 16, 12), (pw // 2 - 6, ph - 16, 12, 9)]
        clumps = [((x + lw // 2, y + lh // 2), pygame.Rect(x, y, lw, lh).inflate(-3, -2))
                  for x, y, lw, lh in lobes]
        clumps.sort(key=lambda pair: pair[1].centery)
    else:
        crown = pygame.Rect(2, 3, pw - 4, int(ph * 0.66))
        clumps = _limb_clumps(rng, top, crown, 2 + w // 2, (8 + w, 11 + w * 2))
    for end, _ in clumps:
        if end != top:
            _limb(surf, top, end, 2, FIG_BARK, FIG_BARK_DARK)
    for _, rect in clumps:
        _leafy_clump(surf, rng, rect.center, (rect.w / 2, rect.h / 2), _FIG_TONES, _FIG_LEAVES)

    if ripe:
        fig_palette = {"p": FIG_FRUIT, "P": FIG_FRUIT_LIGHT, "g": FIG_LEAF_DARK}
        hanging = sorted((rect for _, rect in clumps), key=lambda r: -r.bottom)
        for i in range(2 + w):
            rect = hanging[i % len(hanging)]
            stamp(surf, _FIG, fig_palette,
                  (rect.x + 2 + (i * 5 + rng.randint(0, 3)) % max(1, rect.w - 5),
                   rect.bottom - 5 + rng.randint(-2, 1)))
    return scale(outline(surf, OUTLINE))


def fig_tree_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    if w <= 2:
        return [(pw // 2 - 6, ph - 7, 12, 5)]
    return [(pw // 2 - 5, ph - 7, 10, 5)]


# ── Bushes ───────────────────────────────────────────────────────────────────

# variant → (leaf tones, flower colors): myrtle, oleander, lavender
_BUSHES = (
    (((34, 60, 44), (50, 86, 50), (74, 118, 58), (112, 154, 76), (160, 190, 110)),
     ((250, 244, 226), (222, 206, 176))),
    (((42, 66, 46), (62, 98, 54), (92, 134, 66), (132, 168, 88), (176, 202, 122)),
     ((224, 104, 140), (250, 168, 186))),
    (((58, 72, 72), (84, 104, 92), (118, 138, 114), (156, 174, 142), (194, 206, 172)),
     ((126, 92, 172), (176, 146, 214))),
)
_BLOSSOM = ["Ll.", "lLl", ".l."]


@cached
def bush(w: int = 1, h: int = 1, variant: int = 0) -> pygame.Surface:
    """A garden shrub. Variants: 0 myrtle, 1 oleander, 2 lavender."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("bush", w, h, variant)
    tones, flowers = _BUSHES[variant % len(_BUSHES)]

    # Leafy lobes: a row at the base, others piled on top of the gaps
    lobes = []
    for i in range(w + 1):
        t = i / w
        lobes.append((5 + t * (pw - 11), ph - 6 + rng.uniform(-0.5, 0.5), 3.8, 3.6))
    for i in range(w):
        lobes.append((pw * (i + 0.5) / w + rng.uniform(-1, 1), ph - 9.5 - rng.uniform(0, 1),
                      4.6, 3.9))
    for x, y, rx, ry in sorted(lobes, key=lambda lobe: lobe[1]):
        _leafy_clump(surf, rng, (x, y), (rx, ry), tones)

    # Flowers in small clusters, never a lone pair (reads as eyes)
    palette = {"l": flowers[0], "L": flowers[1]}
    for i in range(1 + w):
        x, y, rx, ry = lobes[(i * 2 + 1) % len(lobes)]
        stamp(surf, _BLOSSOM, palette, (round(x + rng.uniform(-rx, rx) * 0.5) - 1,
                                        round(y - rng.uniform(0, ry) * 0.6) - 1))
    return scale(outline(surf, OUTLINE))


def bush_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    return [(2, ph - 9, pw - 4, 8)]


def bush_shadow(w: int, h: int, variant: int = 0) -> list[tuple[str, tuple[int, int, int, int]]]:
    pw, ph = w * T, h * T
    return [("ellipse", (2, ph - 5, pw - 1, 5))]


# ── Boulder ──────────────────────────────────────────────────────────────────

_ROCK = Ramp((70, 64, 72), (102, 96, 94), (138, 132, 120), (174, 168, 148), (210, 204, 178))
_FACETS = 9


@cached
def boulder(w: int, h: int, variant: int = 0) -> pygame.Surface:
    """One big weathered boulder filling the object's footprint, mossy at the foot."""
    surf = canvas(w, h)
    pw, ph = surf.get_size()
    rng = seeded("boulder", w, h, variant)

    # An uneven silhouette, broad and flat where it sits in the ground
    center = (pw / 2, ph / 2 + 0.5)
    radius = (pw / 2 - 2, ph / 2 - 2)
    points = []
    for i in range(11):
        a = math.tau * i / 11
        reach = rng.uniform(0.88, 1.04)
        y = min(math.sin(a) * reach, 0.86)
        points.append((center[0] + math.cos(a) * radius[0] * reach, center[1] + y * radius[1]))
    mask = shape_mask(surf.get_size(), smooth(points, 5))

    # Broken faces: every pixel leans towards the light of the facet it belongs to
    ball = ball_light(center, radius, 0.42, 0.62)
    facets = [(rng.uniform(3, pw - 3), rng.uniform(3, ph - 3)) for _ in range(_FACETS * w // 2)]

    def nearest(x: int, y: int) -> tuple[float, float]:
        return min(facets, key=lambda f: (f[0] - x) ** 2 + (f[1] - y) ** 2)

    def light(x: int, y: int) -> float:
        fx, fy = nearest(x, y)
        value = ball(round(fx), round(fy)) * 0.6 + ball(x, y) * 0.4
        crack = nearest(x + 1, y + 1) != (fx, fy) and (x * 7 + y * 3) % 5 != 0
        return value - 0.18 if crack else value

    fill_lit(surf, mask, _ROCK, light)

    # Moss creeps up from the damp foot in uneven tongues
    phase = rng.uniform(0, math.tau)
    for x in range(pw):
        climb = math.sin(x * 0.55 + phase) + math.sin(x * 0.23 + phase * 2) * 1.4
        tall = round(climb * 1.6 + rng.uniform(-0.6, 0.6))
        column = [y for y in range(ph) if mask.get_at((x, y))]
        for i, y in enumerate(reversed(column[-max(0, tall):] if tall > 0 else [])):
            surf.set_at((x, y), FOLIAGE.light if i == tall - 1 and x < center[0]
                        else MOSS if i >= tall // 2 else FOLIAGE.dark)
    return scale(outline(surf, OUTLINE))


def boulder_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    pw, ph = w * T, h * T
    return [(3, ph // 3, pw - 6, ph - ph // 3 - 3)]


def boulder_shadow(w: int, h: int, variant: int = 0) -> list[tuple[str, tuple[int, int, int, int]]]:
    pw, ph = w * T, h * T
    return [("ellipse", (2, ph - 9, pw, 8))]
