"""Full-screen backdrops, drawn at low resolution for a chunky pixel look.

The combat backdrop is one Aegean landscape at golden hour, painted back to
front: sky, the wine-dark sea with a temple on its headland, terraced olive
slopes, a dry-stone wall, and the sunlit ground the fighters stand on. Colors
fade towards ``_HAZE`` with distance.
"""

from __future__ import annotations

import math
import random

import pygame

import settings as s
from systems.sprites.nature import cypress_logical, olive_tree_logical
from systems.sprites.palette import FOLIAGE, INK, MARBLE, ROOF, SHADOW, STONE, tone
from systems.sprites.pixel_art import Color, cached, lerp, scale, seeded, stamp

BACKDROP_SCALE = 4

# Rows of the landscape, in backdrop pixels
_SEA_Y = 50                         # where sea and sky meet
_WALL_TOP, _GROUND_Y = 55, 61       # the terrace wall; the ground starts below it

_HAZE = (240, 196, 150)
_SKY = ((66, 94, 140), (92, 122, 162), (132, 148, 172), (186, 168, 168), (228, 182, 150),
        (248, 204, 140), (255, 226, 160))
_CLOUD = ((214, 150, 140), (250, 206, 166), (255, 236, 200))    # underside, body, lit rim
_SUN = (255, 250, 222)
_SUN_POS, _SUN_RADIUS = (32, 42), 6
_SEA = ((104, 78, 118), (76, 62, 108), (58, 54, 100))           # far to near
_SEA_LIGHT = (255, 214, 150)
_MOUNTAINS = ((172, 146, 164), (150, 126, 148))
_CLIFF = (164, 124, 116)
_SLOPE = ((146, 140, 98), (122, 124, 80))                       # sunlit, shaded terraces
_GROUND = ((186, 172, 98), (152, 152, 78), (120, 132, 64), (92, 110, 56), (66, 86, 50))
_EARTH = ((226, 192, 134), (204, 164, 110), (174, 134, 90), (140, 104, 76))
_POPPY = ((214, 62, 48), (244, 110, 76))
_DAISY = (250, 244, 222)

# 4×4 ordered dither thresholds, for soft seams between two tones
_BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))

_TEMPLE = [
    "........w........",
    "......wwbww......",
    "...wwwbbbbbwww...",
    ".wwwwwwwwwwwwwww.",
    ".lbsbsbsbsbsbsbs.",
    ".wwwwwwwwwwwwwww.",
    ".w.ws.ws.ws.ws.w.",
    ".wkwskwskwskwskw.",
    ".wkwskwskwskwskw.",
    ".wkwskwskwskwskw.",
    ".wkwskwskwskwskw.",
    "wwwwwwwwwwwwwwwww",
    "sssssssssssssssss",
]
_HOUSE = ["..rrrr...", ".rRRRRr..", "rRRRRRRr.", ".wwwwwsd.", ".wkwwwsd.", ".wwwkwsd."]
_TUFTS = (  # grass clusters, small (far) to large (near): L lit, m middle, d dark
    ["L.L", "mLm"],
    ["L..L.", ".LmLm", "dmmdd"],
    ["..L...L.", "L.mL.Lm.", ".LmmLm.d", "dmmdmdd."],
)


def _pick(tones: tuple[Color, ...], value: float, x: int, y: int) -> Color:
    """The tone at ``value`` (0–1) of a list, dithered where two tones meet."""
    position = max(0.0, min(0.999, value)) * (len(tones) - 1)
    index = int(position)
    step = position - index
    # Flat inside each band, dithered only in a narrow seam
    blend = max(0.0, min(1.0, (step - 0.3) / 0.4))
    return tones[index + (blend * 16 > _BAYER[y % 4][x % 4] + 0.5)]


class _Noise:
    """Smooth 2-D value noise in 0–1: patches of light, ragged path edges."""

    SIZE = 64

    def __init__(self, seed: str) -> None:
        rng = seeded(seed)
        self._grid = [[rng.random() for _ in range(self.SIZE)] for _ in range(self.SIZE)]

    def at(self, x: float, y: float) -> float:
        x0, y0 = math.floor(x), math.floor(y)
        tx, ty = x - x0, y - y0
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        rows = [self._grid[(y0 + j) % self.SIZE] for j in (0, 1)]
        left, right = x0 % self.SIZE, (x0 + 1) % self.SIZE
        upper, lower = (row[left] + (row[right] - row[left]) * tx for row in rows)
        return upper + (lower - upper) * ty


def _hazed(sprite: pygame.Surface, amount: float) -> pygame.Surface:
    """The sprite seen through ``amount`` (0–1) of warm evening air."""
    result = sprite.copy()
    result.fill(tuple(int(255 * (1 - amount)) for _ in range(3)),
                special_flags=pygame.BLEND_RGB_MULT)
    result.fill(tuple(int(c * amount) for c in _HAZE), special_flags=pygame.BLEND_RGB_ADD)
    return result


# ── Far away: sky, sea, mountains ────────────────────────────────────────────

def _paint_sky(surf: pygame.Surface, rng: random.Random) -> None:
    sx, sy = _SUN_POS
    for y in range(_SEA_Y):
        for x in range(surf.get_width()):
            # Warmer and brighter around the low sun
            near = max(0.0, 1 - math.hypot((x - sx) / 80, (y - sy) / 34))
            surf.set_at((x, y), _pick(_SKY, y / _SEA_Y * 0.82 + near * 0.45, x, y))
    for radius, strength in ((_SUN_RADIUS + 5, 0.35), (_SUN_RADIUS + 2, 0.65), (_SUN_RADIUS, 1)):
        for y in range(sy - radius, sy + radius + 1):
            for x in range(sx - radius, sx + radius + 1):
                if (x - sx) ** 2 + (y - sy) ** 2 <= radius * radius:
                    surf.set_at((x, y), lerp(surf.get_at((x, y)), _SUN, strength))
    # The top rows stay clear: the combat hint is written there
    for x, y, length in ((84, 15, 44), (124, 22, 30), (146, 14, 38), (62, 33, 26), (98, 29, 18)):
        _paint_cloud(surf, rng, x, y, length)


def _paint_cloud(surf: pygame.Surface, rng: random.Random, x: int, y: int, length: int) -> None:
    """A long evening cloud: lit rim above, rosy underside."""
    puffs = [(x + rng.randrange(length), rng.randint(2, 4)) for _ in range(length // 5)]
    under, body, rim = _CLOUD
    for px in range(x, x + length):
        edge = min(px - x, x + length - px - 1)
        top = max([round(math.sqrt(max(0, r * r - (px - cx) ** 2))) for cx, r in puffs] + [0])
        top = min(top, edge // 2)
        pygame.draw.line(surf, body, (px, y - top), (px, y))
        surf.set_at((px, y - top), rim)
        if edge > 3:
            surf.set_at((px, y + 1), under)


def _paint_sea(surf: pygame.Surface, rng: random.Random) -> None:
    """The wine-dark sea with the sun's road on it."""
    for y in range(_SEA_Y, _GROUND_Y):
        for x in range(surf.get_width()):
            surf.set_at((x, y), _pick(_SEA, (y - _SEA_Y) / 8, x, y))
    for _ in range(60):
        y = rng.randrange(_SEA_Y, _WALL_TOP)
        spread = 5 + (y - _SEA_Y) * 3
        x = round(rng.gauss(_SUN_POS[0], spread))
        pygame.draw.line(surf, lerp(_SEA_LIGHT, _SEA[0], min(1, abs(x - _SUN_POS[0]) / 40)),
                         (x, y), (x + rng.randint(1, 3), y))
    pygame.draw.line(surf, lerp(_SEA[0], _HAZE, 0.5), (0, _SEA_Y), (surf.get_width(), _SEA_Y))


def _paint_mountains(surf: pygame.Surface, noise: _Noise) -> None:
    """Two ranges across the bay, pale with distance."""
    width = surf.get_width()
    for layer, (color, start, height) in enumerate(((_MOUNTAINS[0], 96, 15),
                                                    (_MOUNTAINS[1], 122, 11))):
        for x in range(start, width):
            rise = min(1.0, (x - start) / 26)
            ridge = noise.at(x / 13, layer * 7) * 0.6 + noise.at(x / 5, layer * 7 + 3) * 0.4
            top = _SEA_Y - round(rise * height * (0.45 + 0.75 * ridge))
            pygame.draw.line(surf, color, (x, top), (x, _SEA_Y))
            surf.set_at((x, top), tone(color, 0.3))
    for x in range(52, 72):         # an island on the horizon
        top = _SEA_Y - round(math.sin((x - 52) / 20 * math.pi) * 3 * (0.7 + noise.at(x / 4, 9)))
        pygame.draw.line(surf, _MOUNTAINS[0], (x, top), (x, _SEA_Y))


def _paint_headland(surf: pygame.Surface, noise: _Noise) -> None:
    """A cliff running out into the sea, a temple and two cypresses on top."""
    left, right, top = 78, 126, _SEA_Y - 8
    for x in range(left, right):
        edge = top + max(0, round((left + 9 - x) * 0.9)) + round(noise.at(x / 3, 20))
        for y in range(edge, _WALL_TOP + 1):
            strata = noise.at(x / 3, y / 2 + 30) + (0.25 if x < left + 12 else 0)
            color = tone(_CLIFF, 0.25) if strata > 0.7 else (
                tone(_CLIFF, -0.25) if strata < 0.35 else _CLIFF)
            surf.set_at((x, y), color)
        pygame.draw.line(surf, _SLOPE[0], (x, edge), (x, edge + 1))
    marble = {"w": lerp(MARBLE.light, _HAZE, 0.2), "l": MARBLE.glow, "b": (112, 118, 158),
              "s": lerp(MARBLE.dark, _HAZE, 0.2), "k": (96, 76, 96)}
    stamp(surf, _TEMPLE, marble, (90, top - 12))
    for x, height in ((86, 8), (110, 10)):
        _paint_small_cypress(surf, x, top + 1, height)


def _paint_small_cypress(surf: pygame.Surface, x: int, base: int, height: int) -> None:
    for i in range(height):
        half = 1 if 1 < i < height - 1 else 0
        y = base - i
        pygame.draw.line(surf, lerp(FOLIAGE.dark, _HAZE, 0.16), (x - half, y), (x + half, y))
        if half:
            surf.set_at((x - half, y), lerp(FOLIAGE.mid, _HAZE, 0.2))


# ── The slopes and the terrace wall ──────────────────────────────────────────

def _paint_small_olive(surf: pygame.Surface, x: int, base: int, radius: int,
                       haze: float) -> None:
    """A distant olive: a lumpy crown in four tones, short trunk, shadow to the right."""
    tones = [lerp(color, _HAZE, haze) for color in FOLIAGE]
    pygame.draw.line(surf, lerp(_SLOPE[1], FOLIAGE.deep, 0.5), (x - 1, base),
                     (x + radius + 2, base))
    pygame.draw.line(surf, lerp(INK, _HAZE, haze), (x, base), (x, base - 2))
    for dx, dy, r in ((radius - 1, 0, radius - 1), (1 - radius, 0, radius - 1), (0, -1, radius)):
        clump = pygame.Rect(0, 0, r * 2 + 1, r * 2)     # three clumps, the middle one on top
        clump.midbottom = (x + dx, base - 1 + dy)
        pygame.draw.ellipse(surf, tones[0], clump.move(1, 0))
        pygame.draw.ellipse(surf, tones[1], clump)
        pygame.draw.ellipse(surf, tones[2], clump.inflate(-1, -2).move(-1, -1))
        surf.set_at((clump.centerx - 1, clump.top + 1), tones[3])
        surf.set_at((clump.centerx, clump.top + 1), tones[3])


def _paint_slope(surf: pygame.Surface, rng: random.Random, noise: _Noise) -> None:
    """Terraces of olives climbing the hill on the right, with a few houses."""
    width = surf.get_width()
    levels = ((112, 49, 13), (124, 43, 18), (142, 37, 22))      # start x, height, haze %
    for start, level, haze in reversed(levels):
        for x in range(start, width):
            top = level + max(0, 6 - (x - start) // 2) + round(noise.at(x / 9, level) * 2)
            color = _pick((_SLOPE[1], _SLOPE[0]), 0.35 + noise.at(x / 6, level + 5) * 0.7, x, top)
            pygame.draw.line(surf, lerp(color, _HAZE, haze / 100), (x, top), (x, _WALL_TOP))
            if (x + level) % 5:     # the terrace's own little wall, lit from above
                surf.set_at((x, top + 1), lerp(STONE.light, _HAZE, 0.3))
                surf.set_at((x, top + 2), lerp(STONE.dark, _HAZE, 0.2))
        for x in range(start + 8, width, 9):
            top = level + round(noise.at(x / 9, level) * 2)
            _paint_small_olive(surf, x + rng.randint(-2, 2), top + 1, rng.randint(2, 3),
                               haze / 100)
    house = {"r": lerp(ROOF.light, _HAZE, 0.15), "R": lerp(ROOF.mid, _HAZE, 0.15),
             "w": (255, 238, 208), "s": (206, 172, 158), "d": (180, 146, 142), "k": (110, 84, 92)}
    for x, y in ((170, 31), (180, 34), (118, 40)):
        stamp(surf, _HOUSE, house, (x, y))
        _paint_small_cypress(surf, x - 3, y + 6, 8)


def _paint_wall(surf: pygame.Surface, rng: random.Random) -> None:
    """The dry-stone terrace wall behind the fight: two courses under pale cap stones."""
    width = surf.get_width()
    pygame.draw.rect(surf, STONE.deep, (0, _WALL_TOP, width, _GROUND_Y - _WALL_TOP))
    for y, height, light in ((_WALL_TOP, 1, STONE.glow), (_WALL_TOP + 1, 2, STONE.mid),
                             (_WALL_TOP + 4, 2, STONE.dark)):
        x = -rng.randint(0, 4)
        while x < width:
            length = rng.randint(4, 8)
            face = lerp(light, rng.choice((STONE.light, STONE.dark)), 0.3)
            pygame.draw.rect(surf, face, (x, y, length, height))
            if height > 1:
                pygame.draw.line(surf, tone(face, 0.3), (x, y), (x + length - 2, y))
            x += length + 1


# ── The ground ───────────────────────────────────────────────────────────────

def _paint_ground(surf: pygame.Surface, noise: _Noise, player: tuple[int, int],
                  enemy: tuple[int, int]) -> None:
    """Dry grass in patches of low sun, and the beaten path both fighters stand on."""
    width, height = surf.get_size()
    depth = height - _GROUND_Y
    for y in range(_GROUND_Y, height):
        near = (y - _GROUND_Y) / depth          # 0 at the wall, 1 at our feet
        size = 0.35 + near                      # things grow towards the viewer
        along = (y - enemy[1]) / (player[1] - enemy[1])
        center = enemy[0] + (player[0] - enemy[0]) * along
        for x in range(width):
            u, v = (x - width / 2) / size, 40 * math.log1p(near * 3)
            patch = noise.at(u / 17 + 20, v / 5)
            detail = noise.at(u / 4 + 40, v / 1.6 + 9)
            grass = near * 0.86 + (0.52 - patch) * 0.55 + (detail - 0.5) * 0.14
            color = _pick(_GROUND, grass, x, y)

            # Standing places joined by a path that crosses the meadow
            reach = min(math.hypot((x - fx) / rx, (y - fy) / ry)
                        for (fx, fy), rx, ry in ((player, 31, 9), (enemy, 31, 7)))
            path = abs(x - center) / (13 + 26 * size) if 0 <= along <= 1 else 9
            bare = min(reach, path + 0.35) + (detail - 0.5) * 0.45 + (patch - 0.5) * 0.3
            if bare < 1:
                color = _pick(_EARTH, 0.1 + bare * 0.45 + (0.5 - patch) * 0.5 + near * 0.25, x, y)
            elif bare < 1.12:
                color = _GROUND[min(len(_GROUND) - 1, int(near * 3) + 2)]
            surf.set_at((x, y), color)
    # The wall's shadow at its foot
    for x in range(width):
        surf.set_at((x, _GROUND_Y), tone(_GROUND[2], -0.25))
        if x % 3:
            surf.set_at((x, _GROUND_Y + 1), _GROUND[2])


def _paint_tree_shade(surf: pygame.Surface, noise: _Noise, x: int, y: int, length: int,
                      thickness: int) -> None:
    """A long evening shadow on the ground, to the right of a tree."""
    for px in range(length):
        half = thickness * math.sin(min(1.0, (px + 3) / length) * math.pi) ** 0.6
        half *= 0.7 + noise.at((x + px) / 4, y) * 0.6
        for dy in range(-round(half / 2), round(half / 2) + 1):
            pos = (x + px, y + dy + px // 14)
            if surf.get_rect().collidepoint(pos) and pos[1] > _GROUND_Y:
                surf.set_at(pos, tone(surf.get_at(pos), -0.3))


def _paint_flora(surf: pygame.Surface, rng: random.Random) -> None:
    """Grass clusters, poppies and daisies, larger and darker towards the viewer."""
    width, height = surf.get_size()
    grass = [color[:3] for color in _GROUND]
    spots = sorted((_GROUND_Y + 3 + round((height - _GROUND_Y - 4) * rng.random() ** 1.3),
                    rng.randrange(width)) for _ in range(150))
    for y, x in spots:
        near = (y - _GROUND_Y) / (height - _GROUND_Y)
        if surf.get_at((x, y))[:3] not in grass:
            continue                            # nothing grows on the beaten earth
        tuft = _TUFTS[min(2, int(near * 2.6 + rng.random() * 0.5))]
        base = min(len(_GROUND) - 2, int(near * 3.4))
        stamp(surf, tuft, {"L": _GROUND[max(0, base - 1)], "m": _GROUND[base],
                           "d": _GROUND[base + 1]}, (x - len(tuft[0]) // 2, y - len(tuft)))
    for _ in range(16):                         # flowers grow in loose groups
        cx, cy = rng.randrange(width), rng.randrange(_GROUND_Y + 8, height - 4)
        poppy = rng.random() < 0.7
        for _ in range(rng.randint(3, 6)):
            x, y = round(rng.gauss(cx, 5)), round(rng.gauss(cy, 2))
            if not (0 <= x < width and _GROUND_Y + 4 < y < height) \
                    or surf.get_at((x, y))[:3] not in grass:
                continue
            surf.set_at((x, y), _POPPY[0] if poppy else _DAISY)
            if y > _GROUND_Y + 30:
                surf.set_at((x - 1, y - 1), _POPPY[1] if poppy else _DAISY)
                surf.set_at((x - 1, y), _POPPY[0] if poppy else _DAISY)
                surf.set_at((x, y - 1), _POPPY[0] if poppy else _DAISY)
                surf.set_at((x, y + 1), _GROUND[4])


@cached
def ground_shadow(width: int) -> pygame.Surface:
    """The shadow a fighter stands on: ``width`` logical pixels, denser under the body."""
    height = max(4, width // 5)
    surf = pygame.Surface((width + 4, height), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (*SHADOW, 70), surf.get_rect())
    pygame.draw.ellipse(surf, (*SHADOW, 125), surf.get_rect().inflate(-5, -2).move(-1, 0))
    return scale(surf, s.COMBAT_SCALE)


@cached
def combat_backdrop(player_pos: tuple[int, int], enemy_pos: tuple[int, int]) -> pygame.Surface:
    """A terrace above the Aegean at golden hour.

    Positions are the screen-space feet of each combatant.
    """
    size = (s.SCREEN_WIDTH // BACKDROP_SCALE, s.SCREEN_HEIGHT // BACKDROP_SCALE)
    surf = pygame.Surface(size)
    rng, noise = seeded("aegean_backdrop"), _Noise("aegean_noise")
    player, enemy = ((x // BACKDROP_SCALE, y // BACKDROP_SCALE)
                     for x, y in (player_pos, enemy_pos))
    _paint_sky(surf, rng)
    _paint_mountains(surf, noise)
    _paint_sea(surf, rng)
    _paint_headland(surf, noise)
    _paint_slope(surf, rng, noise)
    _paint_wall(surf, rng)
    _paint_ground(surf, noise, player, enemy)
    _paint_tree_shade(surf, noise, 4, _GROUND_Y + 5, 52, 5)
    _paint_flora(surf, rng)
    # Trees frame the view on both sides
    for sprite, (x, base), haze in ((cypress_logical(2, 4, 1), (-7, 66), 0.08),
                                    (cypress_logical(1, 3, 2), (9, 63), 0.16),
                                    (olive_tree_logical(4, 4, 2), (156, 69), 0.08)):
        surf.blit(_hazed(sprite, haze), (x, base - sprite.get_height()))
    return scale(surf, BACKDROP_SCALE)
