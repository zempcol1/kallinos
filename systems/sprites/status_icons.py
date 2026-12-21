"""Small status-effect icons shown beside the HP bars in combat (9×9)."""

from __future__ import annotations

import pygame

from systems.sprites.pixel_art import cached, from_grid, scale

ICON_SCALE = 2

_PALETTE = {
    "o": (28, 22, 34),
    "g": (126, 196, 84), "G": (72, 138, 56),
    "r": (222, 66, 58), "R": (150, 34, 40), "p": (250, 170, 160),
    "y": (248, 208, 72), "Y": (190, 140, 36), "w": (255, 250, 226),
    "b": (120, 170, 226), "B": (70, 108, 172),
    "v": (170, 104, 206), "V": (104, 58, 142),
    "x": (200, 200, 210),
}

STATUS_ICONS: dict[str, list[str]] = {
    "poison": [            # a sickly green skull
        "..ooooo..", ".ogggggo.", "ogggggGGo", "ogoogooGo", "ogoogooGo",
        "ogggoGGGo", ".oogggoo.", "..ogogo..", "..ooooo..",
    ],
    "bleed": [             # a drop of blood
        "....o....", "...oro...", "...oro...", "..orrro..", ".orprrro.",
        ".orprrRo.", ".orrrRRo.", "..oRRRo..", "...ooo...",
    ],
    "stun": [              # a star
        "....o....", "...oyo...", "oooywyooo", "oyywwwyyo", ".oywwwyo.",
        "..oywyo..", ".oyyoyyo.", ".oYo.oYo.", "..o...o..",
    ],
    "slow": [              # an hourglass
        "ooooooooo", "oxxxxxxxo", ".obbbbbo.", "..obbbo..", "...obo...",
        "..o.b.o..", ".o.bbb.o.", "oxxxxxxxo", "ooooooooo",
    ],
    "blessed": [           # a rising sunbeam arrow
        "....o....", "...owo...", "..owywo..", ".owyyywo.", "ooowywooo",
        "..owywo..", "..oyyyo..", "..oYYYo..", "..ooooo..",
    ],
    "cursed": [            # the same arrow, falling
        "..ooooo..", "..ovvvo..", "..ovVvo..", "..ovVvo..", "ooovVvooo",
        ".ovVVVvo.", "..ovVvo..", "...ovo...", "....o....",
    ],
}


@cached
def status_icon(status_id: str) -> pygame.Surface:
    """The icon of a status effect (a plain dot for one that has none yet)."""
    rows = STATUS_ICONS.get(status_id)
    if rows is None:
        dot = pygame.Surface((9, 9), pygame.SRCALPHA)
        pygame.draw.circle(dot, _PALETTE["x"], (4, 4), 3)
        return scale(dot, ICON_SCALE)
    return scale(from_grid(rows, _PALETTE), ICON_SCALE)
