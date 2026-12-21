"""Humanoid character sprites: 16×24 logical, 8 directions × 4 walk frames.

Every person is a head, a garment, legs and a hair-style overlay, colored by a ``Look``; a
new NPC is just a new ``Look``. The five drawn views are down, down_right, right, up_right
and up; the left-facing views are mirrored. The grids only name the material and whether a
pixel is a little lighter or darker than its surroundings; the light on the whole figure
picks the tone from the material's ramp (``_paint``). Grid legend:

    o outline   h hair   H lighter hair   D darker hair
    s skin      S skin shadow   e eye   m mouth   f freckle   B beard
    t cloth     T cloth shadow  U cloth light   r woven hem   q bronze fibula
    n linen worn underneath     N its shadow    b belt
    l sandal / bare foot        w, W headband   v, V laurel   . transparent (overlay: keep)
"""

from __future__ import annotations

import pygame

import settings as s
from systems.sprites.looks import Look
from systems.sprites.palette import BRONZE, FOLIAGE, INK, LINEN, Ramp, hair_ramp, ramp, skin_ramp
from systems.sprites.pixel_art import Color, cached, lerp, scale

DIRECTIONS = ("down", "down_right", "right", "up_right", "up",
              "up_left", "left", "down_left")
WALK_FRAMES = 4  # stand, step A, stand, step B
HAIR_STYLES = ("short", "tousled", "curly", "elder", "bun")

# Mirrored views: drawn as their right-facing twin, flipped
_MIRRORED = {"left": "right", "down_left": "down_right", "up_left": "up_right"}

# ── Heads (rows 0-12) ────────────────────────────────────────────────────────

_HEAD_DOWN = [
    "................",
    "................",
    ".....oooooo.....",
    "...oossssssoo...",
    "..osssssssssso..",
    "..osssssssssso..",
    "..osssssssssso..",
    ".oSssssssssssSo.",
    ".oSssessssessSo.",
    "..ossessssesSo..",
    "..osBfssSsfBSo..",
    "...oSBBmmBBSo...",
    "....ooSSSSoo....",
]

_HEAD_DOWN_RIGHT = [
    "................",
    "................",
    ".....oooooo.....",
    "...oossssssoo...",
    "..osssssssssso..",
    "..osssssssssso..",
    "..osssssssssso..",
    ".oSssssssssssso.",
    ".oSssssesssesso.",
    "..ossssesssesSo.",
    "..osBBfssSsfSo..",
    "...oSBBBBmmSo...",
    ".....ooSSSSo....",
]

_HEAD_RIGHT = [
    "................",
    "................",
    "......oooooo....",
    "....oossssssoo..",
    "...osssssssssso.",
    "...osssssssssso.",
    "...osssssssssso.",
    "...ossSSsssssso.",
    "...ossSSsssesso.",
    "...oSsssssseSsso",
    "....oSsssBBfsSo.",
    ".....oSsBBBmo...",
    "......oSSSo.....",
]

_HEAD_BACK = [
    "................",
    "................",
    ".....oooooo.....",
    "...oossssssoo...",
    "..osssssssssso..",
    "..osssssssssso..",
    "..osssssssssso..",
    ".oSssssssssssSo.",
    ".oSssssssssssSo.",
    "..osssssssssso..",
    "..oSssssssssSo..",
    "...oSssssssSo...",
    "....ooSSSSoo....",
]

# ── Garments (rows 13-20) ────────────────────────────────────────────────────

# Knee-length and pinned at the shoulders, the arms bare: chiton and exomis
_CHITON = {
    "front": [
        "...ooqtSStqoo...",
        "..osUttSSttTSo..",
        "..osUtTttUtTSo..",
        "..osUtTttUtTSo..",
        "..osbbbbbbbbSo..",
        "..osUtTttUtTSo..",
        "...oUtTttUtTo...",
        "...orrrrrrrro...",
    ],
    "back": [
        "...ooqttttqoo...",
        "..osUttttttTSo..",
        "..osUtTttUtTSo..",
        "..osUtTttUtTSo..",
        "..osbbbbbbbbSo..",
        "..osUtTttUtTSo..",
        "...oUtTttUtTo...",
        "...orrrrrrrro...",
    ],
    "right": [
        ".....oUqqtTo....",
        ".....oUssTTo....",
        ".....oUssTTo....",
        ".....oUssTTo....",
        ".....obssbbo....",
        ".....oUsSTTo....",
        ".....oUTtUtTo...",
        ".....orrrrrro...",
    ],
}
# The peplos: long, with an overfold that ends in a woven hem below the belt
_PEPLOS = {
    "front": [
        "...ooqtSStqoo...",
        "..osUttSSttTSo..",
        "..osUttttttTSo..",
        "...oUtTttTtTo...",
        "..osbbbbbbbbSo..",
        "..osrrrrrrrrSo..",
        "...oUtTttTtTo...",
        "...oUtTttTtTo...",
        "..oUttTttTttTo..",
        "..orrrrrrrrrro..",
    ],
    "back": [
        "...ooqttttqoo...",
        "..osUttttttTSo..",
        "..osUttttttTSo..",
        "...oUtTttTtTo...",
        "..osbbbbbbbbSo..",
        "..osrrrrrrrrSo..",
        "...oUtTttTtTo...",
        "...oUtTttTtTo...",
        "..oUttTttTttTo..",
        "..orrrrrrrrrro..",
    ],
    "right": [
        ".....oUqqtTo....",
        ".....oUssTTo....",
        ".....oUssTTo....",
        ".....oUssTTo....",
        ".....obssbbo....",
        ".....orsSrro....",
        ".....oUTtUTo....",
        ".....oUTttUTo...",
        "....oUtTttUTo...",
        "....orrrrrrro...",
    ],
}
# The himation: a heavy mantle over the left shoulder, a linen chiton underneath
_HIMATION = {
    "front": [
        "...ooqnnnrtoo...",
        "..osnNnnrtUtTo..",
        "..osnNnrttUtTo..",
        "..osnnrtUttTTo..",
        "..osnrtUttTtTo..",
        "..oSrtUttTttTo..",
        "...oUttUttTtTo..",
        "...oUtTttUttTo..",
        "...orrrrrrrrro..",
        "...oNnNnNnNnNo..",
    ],
    "back": [
        "...ootrnnnqoo...",
        "..oUttrnnNnSo...",
        "..oUtttrnNnSo...",
        "..oUtUttrnnSo...",
        "..oUttUttrnSo...",
        "..oUtTtUttrSo...",
        "..oUttTttUtTo...",
        "..oUttTttUtTo...",
        "..orrrrrrrrro...",
        "..oNnNnNnNnNo...",
    ],
    "right": [
        ".....oUttrno....",
        ".....oUtUtro....",
        ".....oUttUto....",
        ".....oUtUtTo....",
        ".....oUttUto....",
        ".....oUtTtUo....",
        ".....oUtTttTo...",
        "....oUttTttTo...",
        "....orrrrrrro...",
        "....oNnNnNnNo...",
    ],
}
GARMENTS = {"chiton": _CHITON, "exomis": _CHITON, "peplos": _PEPLOS, "himation": _HIMATION}

# Arm swing by walk frame, for bare arms: (x, y, char) from the sprite's top left
_FRONT_SWING = [
    (),
    ((12, 18, "o"), (13, 18, "."), (3, 19, "S"), (2, 19, "o")),
    (),
    ((3, 18, "o"), (2, 18, "."), (12, 19, "S"), (13, 19, "o")),
]
_SIDE_SWING = [
    (),
    ((7, 15, "t"), (8, 15, "s"), (9, 15, "s"), (7, 16, "t"), (8, 16, "T"), (9, 16, "s"),
     (10, 16, "s"), (7, 17, "b"), (8, 17, "b"), (9, 17, "s"), (10, 17, "s"), (7, 18, "t"),
     (8, 18, "T"), (10, 18, "S")),
    (),
    ((7, 15, "s"), (8, 15, "T"), (6, 16, "s"), (7, 16, "s"), (8, 16, "T"), (5, 17, "s"),
     (6, 17, "s"), (7, 17, "b"), (8, 17, "b"), (4, 17, "o"), (5, 18, "S"), (4, 18, "o"),
     (7, 18, "t"), (8, 18, "T"), (5, 19, "o")),
]

# ── Legs (rows 21-23): stand, step A, step B ─────────────────────────────────

_FRONT_LEGS = [
    ["....ossoosSo....",
     "....olloollo....",
     "....oooooooo...."],
    ["....ossoollo....",
     "....olloooo.....",
     "....oooo........"],
    ["....olloosSo....",
     ".....oooollo....",
     "........oooo...."],
]
_DIAGONAL_LEGS = [
    [".....ossoosSo...",
     ".....ollooollo..",
     ".....ooooooooo.."],
    [".....ossoolllo..",
     "....olloooooo...",
     "....oooo........"],
    ["....olllosSo....",
     "....oooooollo...",
     "........ooooo..."],
]
_SIDE_LEGS = [
    ["......ossSo.....",
     "......ollllo....",
     "......oooooo...."],
    [".....oSo.osso...",
     "....ollo..ollo..",
     "....oooo..oooo.."],
    [".....oso.oSSo...",
     "....ollo..ollo..",
     "....oooo..oooo.."],
]
# Under a long garment only the feet show (row 23)
_FRONT_FEET = ["....olloollo....", "....ollooooo....", "....ooooollo...."]
_SIDE_FEET = ["......ollllo....", "....olloolllo...", "....olllollo...."]

# Frame index -> leg pose index (stand, step A, stand, step B)
_WALK_POSES = (0, 1, 0, 2)
_GARMENT_ROW, _LEGS_ROW = 13, 21

# ── Hair overlays (rows 0-12) ────────────────────────────────────────────────

_HAIR: dict[str, dict[str, list[str]]] = {
    # Kallinos: a mop that has not met a comb, spikes on all sides
    "tousled": {
        "down": [
            ".....oo..oo.....",
            "..oooHhoohHooo..",
            "ohhHhhHhhhHhhho.",
            ".ohhHhhhhhhHhhDo",
            ".ohhhhhhhhhhhDo.",
            ".ohhDhhhhDhhhDo.",
            ".oDh.Dh...h.hDo.",
            ".oD..........Do.",
        ],
        "down_right": [
            "......oo..oo....",
            "..ooooHhoohHoo..",
            "ohhHhhHhhhhHhho.",
            ".ohhHhhhhhhhHhDo",
            ".ohhhhhhhhhhhDo.",
            ".ohhhDhhhhDhhDo.",
            ".oDhhh.Dh..h.Do.",
            ".oDDh.........o.",
            "..oD............",
        ],
        "right": [
            ".....oo..oo.....",
            "...ooHhoohHoo...",
            "..ohHhhHhhhHhoo.",
            "oohhhHhhhhhhhhDo",
            ".ohhhhhhhhhhhDo.",
            "..ohhhhhhhhDhho.",
            "..ohhhhhhDh.oo..",
            "..oDhhhDo.......",
            "..oDhDo.........",
            "...oDo..........",
        ],
        "up_right": [
            "......oo..oo....",
            "..ooooHhoohHoo..",
            "ohhHhhHhhhhHhho.",
            ".ohhHhhhhhhhHhDo",
            ".ohhhhhhhhhhhDo.",
            ".ohhhhhhhhhhhDo.",
            ".ohhhDhhhhDhhDo.",
            "..ohhhhhhhhhDo..",
            "..oDhhhDhhhhDo..",
            "..oDhDhhDhDDo...",
            "...oDoDDoDDo....",
        ],
        "up": [
            ".....oo..oo.....",
            "..oooHhoohHooo..",
            "ohhHhhHhhhHhhho.",
            ".ohhHhhhhhhHhhDo",
            ".ohhhhhhhhhhhDo.",
            ".ohhhhhhhhhhhDo.",
            ".ohhhDhhhhDhhDo.",
            "..ohhhDhhhDhDo..",
            "..oDhhhhhhhhDo..",
            "..oDhDhhDhhDDo..",
            "...oDoDDoDDoo...",
        ],
    },
    # Doros: neat short hair swept to one side, forehead showing
    "short": {
        "down": [
            "................",
            "................",
            ".....oooooo.....",
            "...oohhHHhhoo...",
            "..ohhHHhhhhhho..",
            "..ohHhhhhhhDDo..",
            "..ohhhhhDD..Do..",
            ".oDhhD.......Do.",
        ],
        "down_right": [
            "................",
            "................",
            ".....oooooo.....",
            "...oohhHHhhoo...",
            "..ohhhHHhhhhho..",
            "..ohhHhhhhhhDo..",
            "..ohhhhhhDD..o..",
            ".oDDhhD.........",
        ],
        "right": [
            "................",
            "......oooooo....",
            "....oohhhhhhoo..",
            "...ohhhhhHHhhho.",
            "..ohhhhhhHhhhho.",
            "..ohhhhhhhhhDo..",
            "..ohhhhhhhDo....",
            "..oDhh..........",
            "...oDD..........",
            "....o...........",
        ],
        "up_right": [
            "................",
            "................",
            ".....oooooo.....",
            "...oohhhhhHoo...",
            "..ohhhhhhHHhhho.",
            "..ohhhhhhhhhhho.",
            "..ohhhhhhhhhhho.",
            "..oDhhhhhhhhDo..",
            "..oDhhhhhhhDo...",
            "...oDDhhhhDo....",
            "....oDDDDDo.....",
        ],
        "up": [
            "................",
            "................",
            ".....oooooo.....",
            "...oohhhhHhoo...",
            "..ohhhhhHHhhho..",
            "..ohhhhhhhhhho..",
            "..ohhhhhhhhhho..",
            "..oDhhhhhhhhDo..",
            "..oDhhhhhhhhDo..",
            "...oDDhhhhDDo...",
            "....oDDDDDDo....",
        ],
    },
    # Niko: a big mop of curls, curl texture all over, covering the ears
    "curly": {
        "down": [
            "....oo.oo.oo....",
            "...ohHohHohHo...",
            "..ohhDhhhhDhhDo.",
            ".ohHhhDhHhhDhhDo",
            "ohhDhHhDhhDhHhDo",
            "ohHhDhhhDhHhDhDo",
            "ohhDo.....ohhDo.",
            "oDDo.......oDDo.",
            ".oo.........oo..",
        ],
        "down_right": [
            "....oo.oo.oo....",
            "...ohHohHohHo...",
            "..ohhDhhhhDhhDo.",
            ".ohHhhDhHhhDhhDo",
            "ohhDhHhDhhDhHhDo",
            "ohHhDhhhDhHhDhDo",
            "ohDhDho.....ohDo",
            "oDDhDo.......oo.",
            ".oDDo...........",
        ],
        "right": [
            "....oo.oo.oo....",
            "...ohHohHohHo...",
            "..ohhDhhhhDhhDo.",
            ".ohHhhDhHhhDhho.",
            "ohhDhHhDhhDhHDo.",
            "ohHhDhhhDhHhDo..",
            "ohhDhHhDhDoo....",
            "ohHhDhHhDo......",
            "oDhDDhDo........",
            ".oDDDo..........",
            "..ooo...........",
        ],
        "up_right": [
            "....oo.oo.oo....",
            "...ohHohHohHo...",
            "..ohhDhhhhDhhDo.",
            ".ohHhhDhHhhDhhDo",
            "ohhDhHhDhhDhHhDo",
            "ohHhDhhhDhHhDhDo",
            "ohhDhhDhHhDhhDDo",
            "ohHhDhhhDhHhDo..",
            "oDhhDhhDhhDDo...",
            ".oDDhDDhDDDo....",
            "..oDDooDDoo.....",
        ],
        "up": [
            "....oo.oo.oo....",
            "...ohHohHohHo...",
            "..ohhDhhhhDhhDo.",
            ".ohHhhDhHhhDhhDo",
            "ohhDhHhDhhDhHhDo",
            "ohHhDhhhDhHhDhDo",
            "ohhDhhDhHhDhhDDo",
            "ohHhDhhhDhHhDhDo",
            "oDhhDhhDhhDhhDDo",
            ".oDDhDDhDDhDDDo.",
            "..oDDooDDooDDo..",
        ],
    },
    # Mother: parted in the middle and swept up into a bun
    "bun": {
        "down": [
            "......oooo......",
            ".....ohHhDo.....",
            "...oohDDDDhoo...",
            "..ohhHhhhhHhho..",
            ".ohhHhhhhhhHhDo.",
            ".ohhhhDssDhhhDo.",
            ".ohhhDssssDhhDo.",
            ".ohhs......shDo.",
            ".oDh........DDo.",
            "..oh........Do..",
        ],
        "down_right": [
            "....oooo........",
            "...ohHhDo.......",
            "...ohhDDoooo....",
            "..oohDhhhHhhoo..",
            ".ohhHhhhhhhHhho.",
            ".ohhhhhhDsDhhDo.",
            ".ohhhhhDsssDhDo.",
            ".oDhhhs.....sDo.",
            ".oDDhs.......oo.",
            "..oDh...........",
            "...oo...........",
        ],
        "right": [
            "................",
            "......oooooo....",
            ".ooo.ohhhHhhoo..",
            "ohHhohhhHhhhhho.",
            "ohhhDhhHhhhhhho.",
            "ohhhDhhhhhhhDDo.",
            "oDhhDhhhhhDDs...",
            ".oDDDhhhDDs.....",
            "..oooDhDs.......",
            "....oDDo........",
            ".....oo.........",
        ],
        "up_right": [
            "................",
            "....ooooooo.....",
            "...ohHhhhhhoo...",
            "..ohhoooohhhho..",
            ".ohhohHhhohhhho.",
            ".ohhohhhhohhhDo.",
            ".ohhohhhDohhhDo.",
            ".oDhhoooohhhDo..",
            "..oDhhhhhhhDo...",
            "...oDDhhhDDo....",
            "....ooDDDoo.....",
        ],
        "up": [
            "................",
            ".....oooooo.....",
            "...oohHhhhhoo...",
            "..ohhhoooohhho..",
            ".ohhhohHhhohhho.",
            ".ohhhohhhhohhDo.",
            ".ohhhohhhDohhDo.",
            ".oDhhhoooohhDDo.",
            "..oDhhhhhhhhDo..",
            "...oDDhhhhDDo...",
            "....ooDDDDoo....",
        ],
    },
    # Elder: bald crown with a shine, white hair around the sides and back
    "elder": {
        "down": [
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
            ".oh..........ho.",
            ".ohhHHH..HHHhho.",
            ".ohh........hho.",
            "..oh........ho..",
            "..oh........ho..",
        ],
        "down_right": [
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
            ".ohh............",
            ".ohhh.HHH.HHH...",
            ".ohhh...........",
            "..ohh...........",
            "..ohh...........",
        ],
        "right": [
            "................",
            "................",
            "................",
            "................",
            "................",
            "...oHHh.........",
            "..ohhhh.........",
            "..ohhhh..HHHH...",
            "..ohhhD.........",
            "...ohD..........",
            "....o...........",
        ],
        "up_right": [
            "................",
            "................",
            "................",
            "................",
            "................",
            "..oh.........o..",
            ".ohhhhhhhhhhho..",
            "..ohhhhhhhhhDo..",
            "..ohhhhhhhhDo...",
            "..oDhhhhhhDo....",
            "...oDDDDDDo.....",
        ],
        "up": [
            "................",
            "................",
            "................",
            "................",
            "................",
            "..oh........ho..",
            ".ohhhhhhhhhhhho.",
            "..ohhhhhhhhhho..",
            "..ohhhhhhhhhho..",
            "..oDhhhhhhhhDo..",
            "...oDDDDDDDDo...",
        ],
    },
}

# ── Outfit and accessory rules, per drawn view ───────────────────────────────

# Exomis: the worker's tunic leaves one shoulder bare. (cols, rows) region
# where cloth becomes skin, then the cloth's diagonal edge.
_EXOMIS = {
    "down": ((range(2, 7), range(13, 17)), [(7, 14), (6, 15), (5, 16)]),
    "down_right": ((range(3, 8), range(13, 17)), [(8, 14), (7, 15), (6, 16)]),
    "right": ((range(6, 10), range(13, 16)), [(10, 15)]),
    "up_right": ((range(9, 15), range(13, 17)), [(9, 14), (10, 15), (11, 16)]),
    "up": ((range(9, 14), range(13, 17)), [(8, 14), (9, 15), (10, 16)]),
}
_TO_SKIN = {"t": "s", "U": "s", "T": "S", "q": "s"}

# Charm: a cord ("k") and an olive-wood pendant ("c")
_CHARM = {
    "down": [(6, 13, "k"), (9, 13, "k"), (7, 14, "c"), (8, 14, "c")],
    "down_right": [(7, 13, "k"), (10, 13, "k"), (8, 14, "c"), (9, 14, "c")],
    "right": [(10, 13, "k"), (10, 14, "c")],
}

# Headband: the hair on its row becomes the band; knot tails hang behind
_HEADBAND_ROW = 4
_RIBBON_ROW = 3         # the bun is tied higher up
_HEADBAND_KNOT = {
    "right": [(2, 5, "w"), (2, 6, "W"), (1, 7, "W")],
    "up_right": [(6, 5, "w"), (7, 6, "W"), (6, 7, "W")],
    "up": [(7, 5, "w"), (8, 6, "W"), (7, 7, "W")],
}
# A laurel wreath sits around a bald crown: (row, first column, last column)
_WREATH = {"down": (5, 2, 13), "down_right": (5, 2, 13), "right": (5, 3, 14),
           "up_right": (5, 2, 13), "up": (5, 2, 13)}

# A long beard covers the collar
_BEARD = {
    "down": {11: "...oBBBBBBBBo...", 12: "....oBBBBBBo....", 13: ".....oBBBBo.....",
             14: "......oBBo......"},
    "down_right": {11: "....oBBBBBBBo...", 12: ".....oBBBBBBo...", 13: "......oBBBBo....",
                   14: ".......oBBo....."},
    "right": {11: "......oBBBBBo...", 12: ".......oBBBBo...", 13: "........oBBBo...",
              14: ".........oBo...."},
}


def _materials(look: Look) -> dict[str, tuple[Ramp, int]]:
    """Grid character -> (material, tones lighter or darker than the light says)."""
    skin, hair, cloth = skin_ramp(look.skin), hair_ramp(look.hair), ramp(look.tunic)
    hem = ramp(look.trim) if look.trim else ramp(cloth.dark)
    band = ramp(look.headband or look.hair)
    belt = ramp(look.belt)
    foot = skin if look.barefoot else ramp(look.sandal)
    return {
        "h": (hair, 0), "H": (hair, 1), "D": (hair, -1),
        "s": (skin, 0), "S": (skin, -1), "l": (foot, 0),
        "t": (cloth, 0), "U": (cloth, 1), "T": (cloth, -1),
        "r": (hem, 0), "n": (LINEN, 1), "N": (LINEN, 0), "b": (belt, 0), "q": (BRONZE, 2),
        "w": (band, 0), "W": (band, -1), "v": (FOLIAGE, 1), "V": (FOLIAGE, -1),
        "B": (hair, 0) if look.bearded else (skin, 0),
        "f": (skin, 0),
    }


def _inks(look: Look) -> dict[str, Color]:
    """Grid character -> color, for the few things the light does not touch."""
    skin = skin_ramp(look.skin)
    return {"o": INK, "e": (40, 26, 26), "m": lerp(skin.deep, skin.dark, 0.75),
            "k": (74, 48, 38), "c": BRONZE.light,
            **({"f": lerp(skin.mid, skin.dark, 0.6)} if look.freckles else {})}


def _overlay(base: list[str], top: list[str]) -> list[str]:
    """Lay ``top`` over ``base`` row by row; '.' in ``top`` keeps the base."""
    rows = list(base)
    for y, row in enumerate(top):
        rows[y] = "".join(b if t == "." else t for b, t in zip(rows[y], row))
    return rows


def _shift(rows: list[str], dx: int) -> list[str]:
    """Shift rows right by ``dx`` pixels, keeping the width."""
    return [("." * dx + row)[:len(row)] for row in rows]


def _set(rows: list[str], x: int, y: int, ch: str) -> None:
    rows[y] = rows[y][:x] + ch + rows[y][x + 1:]


def _dress(rows: list[str], look: Look, view: str) -> list[str]:
    """Apply outfit rules: bare shoulder, headband, wreath, charm, beard."""
    rows = list(rows)
    if look.outfit == "exomis":
        (cols, ys), edge = _EXOMIS[view]
        for y in ys:
            for x in cols:
                ch = rows[y][x]
                if ch in _TO_SKIN:
                    _set(rows, x, y, _TO_SKIN[ch])
        for x, y in edge:
            if rows[y][x] in "tU":
                _set(rows, x, y, "T")
    if look.headband:
        y = _RIBBON_ROW if look.hair_style == "bun" else _HEADBAND_ROW
        right_side = len(rows[y]) * 2 // 3
        for x, ch in enumerate(rows[y]):
            if ch in "hHD":
                _set(rows, x, y, "W" if x >= right_side else "w")
        for x, ky, ch in _HEADBAND_KNOT.get(view, ()) if look.hair_style != "bun" else ():
            _set(rows, x, ky, ch)
    if look.wreath:
        y, first, last = _WREATH[view]
        for x in range(first, last + 1):
            _set(rows, x, y, "v" if x % 2 else "V")
            if x % 4 == 1:
                _set(rows, x, y - 1, "v")
    if look.charm:
        for x, y, ch in _CHARM.get(view, ()):
            _set(rows, x, y, ch)
    if look.bearded:
        beard = _BEARD.get(view, {})
        rows = [_overlay([row], [beard[y]])[0] if y in beard else row
                for y, row in enumerate(rows)]
    return rows


def _grid(look: Look, view: str, frame: int) -> list[str]:
    """The rows of one view and walk frame, dressed."""
    frame %= WALK_FRAMES
    pose = _WALK_POSES[frame]
    side, back = view == "right", view.startswith("up")
    garment = GARMENTS[look.outfit]["right" if side else "back" if back else "front"]
    long = len(garment) > _LEGS_ROW - _GARMENT_ROW
    if side:
        head, legs = _HEAD_RIGHT, [_SIDE_FEET[pose]] if long else _SIDE_LEGS[pose]
    else:
        head = _HEAD_BACK if back else _HEAD_DOWN_RIGHT if view == "down_right" else _HEAD_DOWN
        legs = [_FRONT_FEET[pose]] if long else _FRONT_LEGS[pose]
    body = garment + legs
    if view in ("down_right", "up_right"):
        body = _shift(garment, 1) + (_shift(legs, 1) if long else _DIAGONAL_LEGS[pose])
    rows = head + body
    if look.outfit != "himation":       # the mantle keeps the arms still
        dx = 1 if view in ("down_right", "up_right") else 0
        for x, y, ch in (_SIDE_SWING if side else _FRONT_SWING)[frame]:
            _set(rows, x + dx, y, ch)
    hair = _HAIR.get(look.hair_style, _HAIR["short"])[view]
    return _dress(_overlay(rows, hair), look, view)


def _light(x: int, y: int) -> int:
    """Tones up or down for a pixel of a 16×24 figure, lit from the top-left."""
    if y < _GARMENT_ROW:                # the head is a ball
        slope = (x - 6.5) * 0.62 + (y - 4.5) * 0.5
        return 1 if slope < -2 else -1 if slope > 4.4 else 0
    return 1 if x <= 4 else -1 if x >= 11 else 0


def _paint(rows: list[str], look: Look) -> pygame.Surface:
    """Color a grid: each material's tone follows the light on the figure."""
    materials, inks = _materials(look), _inks(look)
    width = len(rows[0])
    surf = pygame.Surface((width, len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        if len(row) != width:
            raise ValueError(f"Figure row {y} is {len(row)} wide, expected {width}: {row!r}")
        for x, ch in enumerate(row):
            if ch in inks:
                surf.set_at((x, y), inks[ch])
            elif ch in materials:
                colors, offset = materials[ch]
                tone = 2 + offset + _light(x, y)
                surf.set_at((x, y), colors[max(0, min(len(colors) - 1, tone))])
    return surf


@cached
def character(look: Look, direction: str = "down", frame: int = 0,
              factor: int = s.SCALE) -> pygame.Surface:
    """A walk-cycle frame for a character facing ``direction``, scaled by ``factor``."""
    view = _MIRRORED.get(direction, direction)
    rows = _grid(look, view, frame)
    if direction in _MIRRORED:          # before painting: the light stays where it is
        rows = [row[::-1] for row in rows]
    return scale(_paint(rows, look), factor)


@cached
def character_shadow() -> pygame.Surface:
    """Soft oval under a character's feet, on the same pixel grid as the sprite."""
    surf = pygame.Surface((12, 4), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (36, 30, 52, 80), surf.get_rect())
    return scale(surf)
