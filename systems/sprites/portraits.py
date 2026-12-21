"""Dialogue portraits: a 64×64 head-and-shoulders bust, turned a little to the right.

Busts are drawn at a finer pixel size than the map (2× instead of 3×) so faces can carry
expression. A bust is built in layers: the body (``portrait_dress``), the head, the
features of the ``Look.face`` and the hair (``portrait_hair``). Head shapes are smooth
outlines shaded by one light from the top-left; eyes, nose and mouth are drawn by hand as
small grids. ``mouth`` and ``lids`` open the mouth and close the eyes in three steps.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import pygame

from systems.sprites import portrait_dress
from systems.sprites.brushes import Canvas, Point, curve, spot, together
from systems.sprites.looks import Look
from systems.sprites.palette import (
    BRONZE, FOLIAGE, INK, Ramp, ball_light, hair_ramp, ramp, skin_ramp,
)
from systems.sprites.pixel_art import Color, cached, lerp, outline, scale, stamp
from systems.sprites.portrait_hair import HAIR, HairStyle, beard, knot_tails, mustache

PORTRAIT_SIZE = 64
PORTRAIT_SCALE = 2
MOUTHS = 3          # closed, half open, open
LIDS = 3            # open, half closed, closed

EYE_WHITE = (250, 244, 232)
EYE_SHADE = (208, 188, 180)
PUPIL = (36, 22, 26)
LIPS = (156, 60, 58)
MOUTH = (84, 28, 36)
TEETH = (250, 242, 228)
TONGUE = (190, 88, 80)


@dataclass(frozen=True)
class _Face:
    """One character's face. Grids are drawn at the positions below; their legend:

    e lash · W eye white · w white in the lid's shade · i iris · j lit iris · p pupil ·
    G glint · l lower lid · n nostril · L lit skin · s, S light and full skin shade ·
    m lip line · q lit lip · M open mouth · T teeth · R tongue
    """

    contour: tuple[Point, ...]
    near_eye: tuple[list[str], ...]         # one grid per lid step
    far_eye: tuple[list[str], ...]
    near_brow: tuple[Point, ...]
    far_brow: tuple[Point, ...]
    nose: list[str]
    mouths: tuple[list[str], ...]           # one grid per mouth step
    iris: Color
    build: float = 1.0                      # shoulder width
    brow_width: int = 2
    lines: tuple[tuple[Point, ...], ...] = ()       # wrinkles, laugh lines


_NEAR_EYE = (22, 29)
_FAR_EYE = (37, 29)
_NOSE = (33, 28)
_MOUTH = (29, 43)
_EAR = ((14.5, 31), (18, 31), (19.5, 35), (18, 40.5), (15.8, 41), (13.6, 36))

_NEAR_SHUT = ["........", "........", "........", "........", "e......e", ".eeeeee.", "..llll.."]
_FAR_SHUT = ["......", "......", "......", "......", "e....e", ".eeee.", "..ll.."]
_NOSE_STRAIGHT = [  # the Greek nose: one line from the brow to the tip
    "..s..",
    ".Ls..",
    ".Ls..",
    ".LLs.",
    ".LLs.",
    ".LLs.",
    ".LLLs",
    ".LLLs",
    "s.LLS",
    ".SnnS",
]

FACES: dict[str, _Face] = {
    # Kallinos: thin young face, big lively eyes, one brow up, a crooked smile
    "cheeky": _Face(
        contour=((22, 13), (33, 10), (42, 14), (45.5, 22), (44.8, 29), (44.4, 32), (45, 36),
                 (43.6, 41), (40, 46), (36.5, 49), (33, 48.8), (26.5, 45.5), (21, 40.5), (17, 34),
                 (13, 26), (15, 18)),
        near_eye=(["..eeeee.", ".eeeeeee", "eewGGpwW", ".eWGpphW", "..WjppjW", "..wijjiw",
                   "...llll."],
                  ["........", "........", "..eeeee.", "eeeeeeee", "..jppj..", "..wijjw.",
                   "...llll."],
                  _NEAR_SHUT),
        far_eye=([".eeee.", "eeeeee", "wGGpwW", "WGpphW", "WjppjW", "wijjiw", ".llll."],
                 ["......", "......", ".eeee.", "eeeeee", ".jppj.", ".ijjw.", ".lll.."],
                 _FAR_SHUT),
        near_brow=((20.5, 27), (24, 24), (28, 24), (31, 26)),
        far_brow=((37, 25.6), (40, 25), (44, 26.6)),
        nose=_NOSE_STRAIGHT,
        mouths=(["........m", "m.....mm.", ".mmmmm...", "...qq....", "...SS...."],
                ["........m", "mmmmmmmm.", ".MTTTTM..", "..qqqq...", "...SSS..."],
                ["........m", "mmmmmmmm.", ".MTTTTM..", ".MRRRRM..", "..qqqq...", "...SS...."]),
        iris=(116, 82, 36), build=0.93),
    # Doros: long soft face, wide anxious eyes, brows up in the middle
    "worried": _Face(
        contour=((22, 13), (33, 10), (42, 14), (45, 22), (44.4, 29), (43.8, 32), (44.4, 36),
                 (43.2, 42), (40, 47.5), (36.5, 50.5), (32.5, 50.5), (26, 47), (21, 41.5),
                 (17, 34), (13, 26), (15, 18)),
        near_eye=(["..eeeee.", ".ewwwwee", "eWWwwwWe", ".WWGpiWW", ".WWppiWW", "..WijiW.",
                   "...llll."],
                  ["........", "........", ".eeeeee.", "eewwwwee", "..WppiW.", "..Wijiw.",
                   "...llll."],
                  _NEAR_SHUT),
        far_eye=([".eeee.", "eewwwe", "WwwwWW", "WGpiWW", "WppiWW", ".ijiW.", ".llll."],
                 ["......", "......", ".eeee.", "ewwwwe", "WppiW.", ".ijiw.", ".lll.."],
                 _FAR_SHUT),
        near_brow=((20.5, 27.6), (24, 26), (28, 24), (31, 23)),
        far_brow=((37, 23), (40, 24.6), (44, 27)),
        nose=_NOSE_STRAIGHT,
        mouths=([".........", "..mmmmm..", "mm.....m.", ".........", "...SSS..."],
                [".........", "..mmmmm..", ".mMMMMm..", "..qqqq...", "...SSS..."],
                ["..mmmm...", ".mMMMMm..", ".MMRRMM..", "..MRRM...", "...qq....", "...SS...."]),
        iris=(82, 54, 34), build=0.96, brow_width=1),
    # Niko: broad jaw, thick low brows, a grin that shows teeth
    "bold": _Face(
        contour=((22, 13), (33, 10), (42, 14), (46, 22), (45.4, 29), (45, 32), (45.8, 36),
                 (45, 42), (41.5, 47), (37.5, 49.6), (32, 49.4), (24.5, 46), (19.8, 40.5),
                 (17, 34), (13, 26), (15, 18)),
        near_eye=(["........", ".eeeeeee", "eeeeeeee", ".eWGpphW", "..WjppjW", "...lllll"],
                  ["........", "........", "..eeeee.", "eeeeeeee", "..jppj..", "..llll.."],
                  _NEAR_SHUT),
        far_eye=(["......", "eeeeee", "eeeeee", "WGpphW", "WjppjW", ".llll."],
                 ["......", "......", ".eeee.", "eeeeee", ".jppj.", ".lll.."],
                 _FAR_SHUT),
        near_brow=((20, 25), (24, 24.4), (28, 25.4), (31.5, 27.6)),
        far_brow=((36.6, 27.4), (40, 25), (45, 25)),
        nose=_NOSE_STRAIGHT,
        mouths=(["m........m", "mmmmmmmmmm", ".MTTTTTTM.", "..mTTTTm..", "...qqqq...",
                 "...SSSS..."],
                ["m........m", "mmmmmmmmmm", ".MTTTTTTM.", "..MTTTTM..", "..MMRRM...",
                 "...qqq....", "...SS....."],
                ["m........m", "mmmmmmmmmm", ".MTTTTTTM.", ".MMTTTTMM.", "..MRRRRM..",
                 "...MRRM...", "....qq...."]),
        iris=(74, 98, 58), build=1.06),
    # Mother: soft oval, almond eyes with heavy lids that have seen it all, full lips
    "warm": _Face(
        contour=((22, 13), (33, 10), (41.5, 14), (45, 22), (44.2, 29), (43.6, 32), (44.2, 36),
                 (42.8, 41.5), (39, 46.5), (36, 48.8), (33, 48.6), (27, 45.5), (21.5, 40.5),
                 (17, 34), (13, 26), (15, 18)),
        near_eye=(["...ssss.", "..eeeee.", "eeeeeeee", ".eWGpphW", "..WjppjW", "...wijw.",
                   "...llll."],
                  ["........", "...SSSS.", "..eeeee.", "eeeeeeee", "..jppj..", "...ijj..",
                   "...llll."],
                  ["........", "........", "..SSSS..", "........", "e......e", "eeeeeee.",
                   "e.llll.."]),
        far_eye=(["..sss.", ".eeee.", "eeeeee", "WGpphe", "WjppjW", ".wijw.", ".lll.."],
                 ["......", ".SSS..", ".eeee.", "eeeeee", ".jppj.", ".ijj..", ".lll.."],
                 _FAR_SHUT),
        near_brow=((21, 27), (24, 24.6), (28, 24.4), (31.5, 26)),
        far_brow=((37, 26), (40, 24.4), (43.6, 26)),
        nose=_NOSE_STRAIGHT,
        mouths=(["........m", "m..qq.qm.", ".mmmmmm..", "..qqqq...", ".........", "...SS...."],
                ["........m", "m..qq.qm.", ".mMMMMm..", "..qqqq...", "...qq....", "...SS...."],
                ["m..qq.qqm", ".mmmmmmm.", ".MTTTTM..", "..MRRM...", "..qqqq...", "...SS...."]),
        iris=(116, 82, 36), build=0.9, brow_width=1,
        lines=(((27.5, 41), (26.5, 43.5)),)),
    # Theron: long hollow face, deep-set kind eyes with crow's feet, bushy brows
    "wise": _Face(
        contour=((20, 12), (31, 8), (41, 11), (46, 20), (45.2, 29), (44.4, 32), (45, 36),
                 (42.8, 42), (40, 48), (36, 51), (32, 50.6), (26, 47), (20.5, 41), (17, 34),
                 (12.6, 26), (13.6, 17)),
        near_eye=(["........", "..eeeee.", "eeeeeeee", "..wGpphw", "...jppj.", "...llll."],
                  ["........", "........", "..eeeee.", "eeeeeeee", "...pp...", "...llll."],
                  _NEAR_SHUT),
        far_eye=(["......", ".eeee.", "eeeeee", "wGpphw", ".jppj.", ".lll.."],
                 ["......", "......", ".eeee.", "eeeeee", "..pp..", ".lll.."],
                 _FAR_SHUT),
        near_brow=((19.5, 28), (23.5, 25.4), (28, 25.4), (31.5, 27.4)),
        far_brow=((36.6, 27), (40, 25.4), (45, 27)),
        nose=_NOSE_STRAIGHT,
        mouths=(["..mmmmm.."], ["..mMMMm..", "...qqq..."], ["..mMMMm..", "..MRRRM..", "...qqq..."]),
        iris=(86, 104, 112), build=1.08, brow_width=3,
        lines=(((25, 23.6), (32, 22.6), (39, 23.6)), ((20, 32), (21, 32.4)),
               ((20, 35.4), (21.4, 34.4)), ((23, 37.6), (27, 38.4)), ((30.6, 39), (28, 41.6)))),
}
# Anyone without a story of their own: level brows, a calm mouth
FACES["plain"] = replace(
    FACES["cheeky"], iris=(82, 54, 34), build=1.0,
    near_brow=((20.5, 26.4), (24, 25), (28, 25), (31, 26)),
    far_brow=((37, 26), (40, 25), (44, 26.4)),
    mouths=([".........", ".mmmmmmm.", "..qqqq...", ".........", "...SS...."],
            [".........", ".mmmmmmm.", "..MMMM...", "..qqqq...", "...SS...."],
            ["..mmmmm..", ".mMMMMMm.", "..MRRM...", "...qq....", "...SS...."]))


def _head(canvas: Canvas, face: _Face, skin: Ramp) -> None:
    """Ear, then the head, modelled by the light: brow, cheekbones, chin."""
    contour = canvas.shape(face.contour)
    canvas.paint(contour, skin, together(
        ball_light((28, 31), (20, 25), 0.53, 0.26),
        spot((26, 38), (4.6, 3), 0.12), spot((41, 38.5), (2.2, 2.4), 0.1),         # cheeks
        spot((26, 30), (5, 2.6), -0.08), spot((40.5, 30), (4, 2.6), -0.05),       # eye sockets
        spot((34, 47), (2.6, 1.4), 0.12), spot((45, 43), (2.6, 7), -0.2)))        # chin, far jaw
    canvas.paint(canvas.shape(_EAR), skin, ball_light((16, 34), (4, 6), 0.46, 0.4))
    canvas.stroke(skin.dark, [(16, 34), (17.6, 34.4), (17.4, 37), (16.2, 38.6)])
    for line in face.lines:
        canvas.stroke(skin.dark, line)


def _features(canvas: Canvas, look: Look, face: _Face, mouth: int, lids: int) -> None:
    """Eyes, brows, nose and mouth, on a head that is already painted."""
    skin, hair = skin_ramp(look.skin), hair_ramp(look.hair)
    inks = {"e": INK, "W": EYE_WHITE, "w": EYE_SHADE, "G": (255, 255, 252), "p": PUPIL,
            "i": face.iris, "j": lerp(face.iris, (255, 216, 130), 0.4),
            "h": lerp(face.iris, PUPIL, 0.5), "l": skin.deep, "n": skin.deep, "L": skin.light,
            "s": lerp(skin.mid, skin.dark, 0.6), "S": skin.dark,
            "m": lerp(skin.deep, LIPS, 0.3), "q": lerp(skin.mid, LIPS, 0.45),
            "M": MOUTH, "T": TEETH, "R": TONGUE}
    stamp(canvas.surf, face.nose, inks, _NOSE)
    for brow in (face.near_brow, face.far_brow):
        for row in range(face.brow_width):
            color = hair.deep if row == face.brow_width - 1 else hair.dark
            if look.bearded:
                color = hair.dark if row == face.brow_width - 1 else hair.glow
            canvas.stroke(color, [(x, y + row) for x, y in brow])
    stamp(canvas.surf, face.near_eye[lids], inks, _NEAR_EYE)
    stamp(canvas.surf, face.far_eye[lids], inks, _FAR_EYE)
    if look.freckles:
        for spot_at in ((23, 38), (26, 39), (28, 37), (31, 39), (39, 38), (41, 37), (42, 39)):
            canvas.surf.set_at(spot_at, lerp(skin.mid, skin.dark, 0.75))
    if look.bearded:
        beard(canvas, hair)
        mustache(canvas, hair)
    x, y = _MOUTH
    stamp(canvas.surf, face.mouths[mouth], inks, (x, y + 3 if look.bearded else y))


def _headband(canvas: Canvas, look: Look, style: HairStyle) -> None:
    """A cloth band, or a wreath of laurel for those who may wear one."""
    if look.wreath:
        line = curve(style.band, 3)
        canvas.stroke(FOLIAGE.deep, style.band)
        for i, (x, y) in enumerate(line):       # leaf pairs that point to the forehead
            ahead = 1 if i < len(line) * 0.6 else -1
            for up, base in ((-1, 0.3), (1, 0.56)):
                canvas.lock(FOLIAGE, ((x, y), (x + 2.5 * ahead, y - 1.8 * up),
                                     (x + 4.5 * ahead, y - 2.6 * up)), 2.4, base=base)
    elif look.headband:
        cloth = ramp(look.headband)
        if style.knot:
            knot_tails(canvas, cloth, style.knot)
        canvas.ribbon(cloth, style.band, style.band_width)


def _earring(canvas: Canvas) -> None:
    """A gold drop under the near ear."""
    stamp(canvas.surf, ["l.", "gd", "lm", ".d"], dict(zip("dmlg", BRONZE[1:])), (15, 41))


def _charm(canvas: Canvas) -> None:
    """A little owl carved from olive wood, on a cord."""
    cord = (74, 48, 38)
    canvas.stroke(cord, [(22, 52), (25, 56), (30, 59)])
    canvas.stroke(cord, [(37, 52), (35, 56), (32, 59)])
    stamp(canvas.surf, ["o...o", "ogogo", "omgmo", ".omo."],
          {"o": BRONZE.deep, "g": BRONZE.glow, "m": BRONZE.mid}, (29, 59))


def paint_hair_behind(canvas: Canvas, look: Look) -> None:
    """The hair that falls behind the head and the neck."""
    style = _hair_style(look)
    if style.back:
        style.back(canvas, hair_ramp(look.hair))


def paint_head(canvas: Canvas, look: Look, shadow: tuple[int, int]) -> pygame.Surface:
    """Paint the head without its features; returns its hair, to lay over them.

    The hair already casts its shadow on the head, ``shadow`` pixels away.
    """
    skin = skin_ramp(look.skin)
    _head(canvas, _face(look), skin)
    hair = Canvas(pygame.Surface(canvas.surf.get_size(), pygame.SRCALPHA), canvas.zoom,
                  canvas.origin)
    _hair(hair, look)
    canvas.cast_shadow(pygame.mask.from_surface(hair.surf), skin, shadow)
    return hair.surf


def _hair(canvas: Canvas, look: Look) -> None:
    """The hair on top of the head and whatever is tied around it."""
    style, hair = _hair_style(look), hair_ramp(look.hair)
    style.front(canvas, hair)
    _headband(canvas, look, style)
    if style.loose and canvas.zoom >= 1:    # on a small head they would hide the face
        style.loose(canvas, hair)


def _face(look: Look) -> _Face:
    return FACES.get(look.face, FACES["plain"])


def _hair_style(look: Look) -> HairStyle:
    return HAIR.get(look.hair_style, HAIR["short"])


@cached
def _layers(look: Look) -> tuple[pygame.Surface, pygame.Surface]:
    """What lies under the features of a bust and what lies over them."""
    face, skin = _face(look), skin_ramp(look.skin)
    under = Canvas(pygame.Surface((PORTRAIT_SIZE, PORTRAIT_SIZE), pygame.SRCALPHA))
    paint_hair_behind(under, look)
    portrait_dress.body(under, look, skin, face.build)
    if look.charm:
        _charm(under)
    under.cast_shadow(under.shape(face.contour), skin, (1, 5))
    over = paint_head(under, look, (1, 2))
    if look.outfit == "peplos":
        _earring(under)
    return under.surf, over


@cached
def portrait(look: Look, mouth: int = 0, lids: int = 0,
             factor: int = PORTRAIT_SCALE) -> pygame.Surface:
    """Bust of a character, scaled by ``factor``.

    ``mouth`` goes from closed (0) to open (2), ``lids`` from open (0) to closed (2).
    """
    under, over = _layers(look)
    surf = under.copy()
    _features(Canvas(surf), look, _face(look), mouth, lids)
    surf.blit(over, (0, 0))
    return scale(outline(surf, INK), factor)
