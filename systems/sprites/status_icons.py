"""Small status-effect icons shown beside the HP bars in combat, on the single pixel grid.

They speak the language of the time: venom is a snake, a slow fighter a tortoise, a blessing
Athena's owl and a curse the evil eye.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pygame

from systems.sprites.paint import Picture, distance, ellipse, grid, polygon, tones
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

SIZE = 20

VENOM = Ramp((44, 66, 44), (74, 112, 58), (116, 164, 76), (160, 204, 102), (208, 236, 150))
BLOOD = Ramp((88, 24, 32), (138, 36, 42), (190, 54, 52), (222, 98, 82), (250, 178, 158))
GOLD = Ramp((110, 70, 32), (164, 112, 42), (218, 166, 66), (246, 208, 108), (255, 242, 190))
SHELL = Ramp((70, 52, 40), (112, 82, 50), (160, 122, 68), (198, 164, 98), (232, 208, 146))
SKIN = Ramp((62, 66, 46), (92, 98, 60), (128, 134, 80), (166, 170, 108), (204, 204, 146))
CURSE = Ramp((50, 32, 74), (84, 54, 118), (128, 86, 164), (174, 132, 204), (224, 194, 238))
WHITE, BLACK = (250, 240, 220), (30, 22, 30)


def _venom(pic: Picture) -> None:
    """A snake, coiled to strike."""
    y, x = grid(pic.shape)
    body = [(3, 16), (9, 17.4), (16, 15.4), (15, 11.6), (8, 11.8), (5, 9), (7, 5.4), (12, 4.6)]
    away = distance(pic.shape, body)
    pic.paint(away < 2.2, tones(0.66 - 0.16 * (away - 0.6) - 0.02 * (y - 9), VENOM))
    pic.paint((away < 0.7) & ((x + y).astype(int) % 4 < 2), VENOM.dark, 0.7)
    head = ellipse(pic.shape, 13.4, 4.8, 3.2, 2.4)
    pic.paint(head, tones(0.78 - 0.08 * (y - 4), VENOM))
    pic.paint(_dots(pic, (14, 4)), BLACK)
    pic.paint(_dots(pic, (17, 5), (18, 4), (18, 6)), BLOOD.light)


def _bleeding(pic: Picture) -> None:
    """A drop of blood."""
    y, x = grid(pic.shape)
    half = np.where(y < 11, 5.4 * np.clip((y - 1.5) / 9.5, 0, 1) ** 1.25,
                    5.4 * np.sqrt(np.clip(1 - ((y - 11.5) / 6.4) ** 2, 0, 1)))
    drop = np.abs(x - 10) < half
    pic.paint(drop, tones(0.62 - 0.055 * (x - 10) - 0.02 * (y - 10), BLOOD))
    pic.paint(ellipse(pic.shape, 8, 12, 1.3, 2.4), BLOOD.glow, 0.8)


def _dazed(pic: Picture) -> None:
    """Stars before the eyes."""
    for cx, cy, r, turn in ((8.6, 11.4, 7.4, 0.1), (16, 4.4, 3.8, 0.4)):
        y, x = grid(pic.shape)
        angle = np.arange(10) * np.pi / 5 - np.pi / 2 + turn
        reach = np.where(np.arange(10) % 2, 0.46 * r, r)
        star = polygon(pic.shape, list(zip(cx + reach * np.cos(angle),
                                           cy + reach * np.sin(angle))))
        pic.paint(star, tones(0.68 - 0.05 * (x - cx) - 0.04 * (y - cy), GOLD))


def _slowed(pic: Picture) -> None:
    """A tortoise; even Achilles took his time with it."""
    y, x = grid(pic.shape)
    for cx in (4, 12):
        pic.paint(ellipse(pic.shape, cx, 15.6, 2.2, 2.6), tones(0.5, SKIN, shape=pic.shape))
    pic.paint(distance(pic.shape, [(12, 13), (16, 10)]) < 1.8, SKIN.mid)
    pic.paint(ellipse(pic.shape, 16.4, 9, 3, 2.5), tones(0.76 - 0.09 * (y - 8), SKIN))
    pic.paint(_dots(pic, (17, 8)), BLACK)
    dome = ellipse(pic.shape, 8, 14.6, 7.4, 9) & (y < 14.6)
    pic.paint(dome, tones(0.74 - 0.04 * (x - 6) - 0.05 * (y - 9), SHELL))
    for seam in ([(4.4, 15), (5.4, 10), (8, 8.4), (10.6, 10), (11.6, 15)], [(8, 8), (8, 5)],
                 [(1, 12), (5.4, 10)], [(10.6, 10), (15, 12)]):
        pic.paint(dome & (distance(pic.shape, seam) < 0.6), SHELL.deep, 0.8)
    pic.paint((y > 13.4) & (y < 15.4) & (np.abs(x - 8) < 7.8), SHELL.light)


def _blessed(pic: Picture) -> None:
    """Athena's owl."""
    y, x = grid(pic.shape)
    body = ellipse(pic.shape, 10, 11.4, 6.6, 7.2)
    ears = polygon(pic.shape, [(3.6, 2), (8, 5.4), (4, 9)]) \
        | polygon(pic.shape, [(16.4, 2), (12, 5.4), (16, 9)])
    pic.paint(body | ears, tones(0.64 - 0.035 * (x - 10) - 0.02 * (y - 10), GOLD))
    feathers = (y > 12) & ((x + 2 * (y.astype(int) // 2 % 2)).astype(int) % 4 == 0)
    pic.paint(body & feathers & (y.astype(int) % 2 == 0), GOLD.dark, 0.6)
    for cx in (7, 13):
        pic.paint(ellipse(pic.shape, cx, 8.6, 2.9, 2.9), GOLD.glow)
        pic.paint(ellipse(pic.shape, cx, 8.6, 1.5, 1.5), BLACK)
        pic.paint(_dots(pic, (int(cx) - 1, 7)), WHITE)
    pic.paint(polygon(pic.shape, [(9, 9.4), (11, 9.4), (10, 12.6)]), GOLD.deep)


def _cursed(pic: Picture) -> None:
    """The evil eye."""
    y, x = grid(pic.shape)
    lens = np.hypot(x - 10, y - 17.6) < 11.6
    lens &= np.hypot(x - 10, y - 3.4) < 11.6
    pic.paint(lens, CURSE.glow)
    pic.paint(lens & (np.hypot(x - 10, y - 15.8) > 9.6), CURSE.light)
    iris = np.hypot(x - 10, y - 10.4)
    pic.paint(iris < 4.4, tones(0.62 - 0.05 * (y - 10) - 0.05 * (x - 10), CURSE))
    pic.paint(iris < 2.2, BLACK)
    pic.paint(_dots(pic, (8, 8), (9, 8)), WHITE)
    for lash in ([(3.4, 5.4), (5, 7.4)], [(10, 2.6), (10, 5)], [(16.6, 5.4), (15, 7.4)]):
        pic.paint(distance(pic.shape, lash) < 0.8, CURSE.mid)


def _dots(pic: Picture, *spots: tuple[int, int]) -> np.ndarray:
    """Single pixels, as a mask."""
    mask = np.zeros(pic.shape, bool)
    for x, y in spots:
        mask[y, x] = True
    return mask


STATUS_ICONS: dict[str, Callable[[Picture], None]] = {
    "poison": _venom, "bleed": _bleeding, "stun": _dazed, "slow": _slowed,
    "blessed": _blessed, "cursed": _cursed,
}


@cached
def status_icon(status_id: str) -> pygame.Surface:
    """The icon of a status effect (a plain dot for one that has none yet)."""
    pic = Picture(SIZE, SIZE)
    draw = STATUS_ICONS.get(status_id)
    if draw:
        draw(pic)
    else:
        pic.paint(ellipse(pic.shape, 10, 10, 5, 5), (200, 200, 210))
    pic.outline(0.8, 0.5)
    return pic.surface()
