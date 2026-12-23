"""Faces in profile for the red-figure portraits, all turned to the right.

A face is one flowing contour from the hairline over nose, lips and chin to the ear, with a
few lines inside it. The hairline and the ear lie at the same spot for everybody, so every
hair style fits every face.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace

from systems.sprites.looks import Look
from systems.sprites.pixel_art import lerp
from systems.sprites.vase_brush import CLAY, CREAM, HONEY, INK, Point, Points, Vase, curve, rim

SKULL = ((41, 48), (30, 42), (28, 28), (36, 17), (50, 12))     # closes a face behind the ear
_EAR = ((41.4, 45), (38, 43.8), (35.6, 46.6), (36.2, 51.4), (38.4, 56), (41.2, 56), (42.8, 51.6),
        (43.2, 47.6), (41.4, 45))

_OPEN = [
    ".....IIIIII..",
    "...IIwIIIIwIi",
    ".iIwwwIIIIwwi",
    "iIiwwwIIIIww.",
    "..IiwwwIIww..",
    "...iIIIIIi...",
]
_DROWSY = [
    ".............",
    "....iIIIII...",
    "..IIIIIIIIIIi",
    "iIiwwwIIIIww.",
    "..IiwwwIIww..",
    "...iIIIIIi...",
]
_SHUT = [
    ".............",
    ".............",
    ".............",
    "iIi.......iI.",
    "..IIi...iII..",
    "....IIIII....",
]
_YOUNG = [
    ".....IIIIII..",
    "...IIwIIIIwIi",
    ".iIwwwIIIIwwi",
    "iIiwwwIIIIww.",
    "..IwwwwIIwww.",
    "...IiwwwwiI..",
    "....iIIIIi...",
]
_DEEP = [
    "...hhhhhhh...",
    "..h.IIIIIIi..",
    "..IIIIIIIIIIi",
    ".IiwwIIIIwwi.",
    "I..iwwIIwwi..",
    ".h..iIIIIi...",
    "..hh.........",
]
JAW_DROP = 1.3                          # pixels the chin sinks per step of the mouth

MOODS = {                               # inner end of the brow, corner of the mouth: pixels down
    "worried": (-2.0, 1.8), "bold": (0.6, 0.0),
}
EYES = {"plain": (_OPEN, _DROWSY, _SHUT), "young": (_YOUNG, _DROWSY, _SHUT),
        "deep": (_DEEP, _DROWSY, _SHUT)}


@dataclass(frozen=True)
class Face:
    """A profile: ``brow`` (forehead and nose) down to the base of the nose, ``lips`` with the
    corner of the mouth in the middle, and ``jaw`` from the chin to the ear."""

    brow: Points
    upper_lip: Points
    lower_lip: Points
    jaw: Points
    eye: tuple[int, int] = (55, 40)             # top left of the eye's grid
    look: str = "plain"                         # which of the EYES
    eyebrow: Points = ((55, 36.6), (59.6, 33.8), (64, 33.6), (67.6, 35.2))
    smile: Points = ((66.6, 58.6), (64.6, 57.6))
    wrinkles: Sequence[Points] = ()
    tilt: float = 0.0                           # radians the head bows
    size: float = 1.0
    build: float = 1.0                          # width of the shoulders
    shift: Point = (0.0, 0.0)

    def place(self, point: Point) -> Point:
        """From the face's own grid to where the head sits on the neck."""
        x, y = (point[0] - 44) * self.size, (point[1] - 66) * self.size
        c, s = math.cos(self.tilt), math.sin(self.tilt)
        return 44 + x * c - y * s + self.shift[0], 66 + x * s + y * c + self.shift[1]


_YOUTH = Face(
    brow=((62, 16), (66.4, 25), (68.7, 33), (69.6, 39.6), (71.6, 44.6), (74.2, 48.8), (74, 50.6),
          (70.6, 52.2)),
    upper_lip=((70.6, 52.2), (70.3, 54.2), (71.8, 56.2), (71.3, 57.6), (69.6, 58.2)),
    lower_lip=((69.6, 58.2), (70.9, 59.4), (70.5, 61), (68.3, 62.8)),
    jaw=((68.3, 62.8), (69, 65), (69.1, 67.6), (67.2, 70.6), (63.4, 71.9), (57.6, 70.8),
         (50.6, 67), (45.4, 61.4), (43, 55)),
    build=0.94, smile=((66.6, 58.6), (64.4, 57.4)),
)
_BOY = Face(
    brow=((61, 16), (66, 24), (68.4, 30), (68.9, 36), (68, 41), (69.8, 45.2), (73, 48.2),
          (73.5, 50.2), (71.8, 51.8), (69, 52.4)),
    upper_lip=((69, 52.4), (69, 54.2), (70.6, 56), (70.1, 57.4), (68.4, 57.8)),
    lower_lip=((68.4, 57.8), (69.6, 59), (69.2, 60.6), (67, 62.2)),
    jaw=((67, 62.2), (67.6, 64.2), (67.7, 66.8), (66, 69.8), (62.2, 71.6), (56, 71),
         (49, 67.6), (44.2, 62), (43, 55)),
    look="young", eye=(54, 40), eyebrow=((53.4, 36), (58, 32.4), (63, 31.8), (66.8, 33.4)),
    smile=((65.6, 58.4), (62.6, 57), (61.2, 54.8)), size=0.94, shift=(-1, 3), build=0.84)
_WOMAN = replace(
    _YOUTH,
    brow=((62, 16), (66.2, 25), (68.1, 33), (69.8, 40), (71.8, 45.6), (73.8, 49.8), (73.2, 51.4),
          (70, 52.6)),
    upper_lip=((70, 52.6), (69.8, 54.4), (71.4, 56.2), (70.8, 57.6), (69, 58.2)),
    lower_lip=((69, 58.2), (70.4, 59.4), (70, 61), (67.7, 62.8)),
    jaw=((67.7, 62.8), (68.2, 64.8), (68, 67.2), (66, 70), (62.2, 71), (56.6, 69.4),
         (50, 65.6), (45, 60.4), (43, 55)),
    look="plain", build=0.94, eyebrow=((54, 36.6), (58.6, 33.8), (63.4, 33.6), (67.2, 35.4)),
    smile=((66.4, 58.8), (64, 58.2), (62.4, 56.8)), tilt=0.06)
_MAN = replace(
    _YOUTH,
    brow=((62, 14), (66.4, 23), (68.6, 31), (70, 37.6), (72.6, 44), (75.4, 49.4), (74.9, 51.2),
          (71, 52.6)),
    upper_lip=((71, 52.6), (70.8, 54.6), (72.2, 56.4), (71.6, 57.8), (69.8, 58.4)),
    lower_lip=((69.8, 58.4), (71.2, 59.6), (70.9, 61.4), (68.8, 63.2)),
    jaw=((68.8, 63.2), (69.8, 65.6), (70.4, 68.6), (68.4, 72), (64.2, 73.6), (57, 72),
         (49.6, 68), (44.4, 62), (43, 55)),
    look="plain", build=1.0, eye=(56, 39), eyebrow=((55, 36), (60, 32.6), (65, 32.4), (68.6, 34.2)),
    smile=((66.8, 58.4), (64.6, 58.8)))
_ELDER = replace(
    _MAN,
    brow=((58, 12.5), (64.4, 19), (67.4, 27), (69.3, 34.4), (69.2, 38.4), (72, 43.6),
          (75.2, 49.4), (75.2, 51.4), (73.4, 53), (70.6, 53.6)),
    upper_lip=((70.6, 53.6), (70.6, 55.4), (71.8, 57), (71.4, 58.2), (69.6, 58.8)),
    lower_lip=((69.6, 58.8), (71, 60), (70.6, 61.6), (68.6, 63.2)),
    look="deep", eye=(55, 40), eyebrow=((52.6, 39), (57, 35.6), (63, 35.2), (68.8, 38)),
    wrinkles=(((59.4, 30), (63, 29.2), (66, 29.8)),),
    tilt=0.09, shift=(1, 1))


def face_of(look: Look) -> Face:
    """The profile that suits a person's age and sex, going by hair and dress."""
    if look.hair_style == "elder":
        return _ELDER
    if look.bearded:
        return _MAN
    if look.outfit == "peplos" or look.hair_style == "bun":
        return _WOMAN
    if look.hair_style == "curly":
        return _BOY
    return _YOUTH


def paint_face(vase: Vase, look: Look, face: Face, mouth: int, lids: int) -> None:
    """The bare head with its eye, brow, nose and lips; ``mouth`` drops the jaw."""
    drop = mouth * JAW_DROP

    def lowered(points: Points) -> list[Point]:
        """The jaw turns on the ear, so the chin sinks most."""
        return [(x - drop * 0.35 * (x - 43) / 26, y + drop * max(0, x - 43) / 26)
                for x, y in points]

    jaw = lowered(face.jaw)
    lower = lowered(face.lower_lip)
    corner = face.upper_lip[-1]
    contour = [*face.brow, *face.upper_lip, *([corner] if mouth else []), *lower, *jaw]
    vase.fill(curve([*contour, *SKULL]), CLAY)
    vase.line(curve(jaw[1:]), (0.6, 1.2, 1.5, 1.5, 1.2), INK)

    # Eye and brow
    frown, sulk = MOODS.get(look.face, (0.0, 0.0))
    eyebrow = [(x, y + frown * (i - 1) / 2) for i, (x, y) in enumerate(face.eyebrow)]
    smile = [(x, y + sulk * i / (len(face.smile) - 1)) for i, (x, y) in enumerate(face.smile)]
    left, top = (round(v) for v in face.place(face.eye))
    vase.grid(EYES[face.look][lids],
              {"I": INK, "i": lerp(INK, CLAY, 0.5), "w": CREAM, "h": HONEY}, left, top)
    white = min(look.hair[:3]) > 150
    if white:
        vase.line(curve(eyebrow), (1.2, 3.4, 3.4, 2), INK)
    vase.line(curve(eyebrow), (0.8, 1.7, 1.7, 1.1), CREAM if white else INK)
    for wrinkle in face.wrinkles:
        vase.hair_line(curve(wrinkle), HONEY)

    # Wing of the nose
    x, y = face.brow[-1]
    vase.line(curve([(x + 1, y - 1.2), (x - 0.8, y - 1.4), (x - 2.2, y - 3), (x - 1.5, y - 5)]),
              (0.8, 1.2, 0.8), INK)
    # Mouth
    if mouth:
        (x, y), (back, middle) = lower[0], smile[0]
        vase.fill([(corner[0] + 1, corner[1] - 0.4), (back, middle - 0.6),
                   (back, middle + drop * 0.3), (x + 1, y + 0.3)], INK)
    vase.hair_line(curve([(corner[0] + 0.6, corner[1] - 0.4), *smile]), INK)


def paint_ear(vase: Vase) -> None:
    ear = vase.area(curve(_EAR))
    vase.rgb[rim(ear >= 0.5)] = INK
    vase.paint(ear, CLAY)
    vase.hair_line(curve([(41.8, 47.8), (38.8, 47.2), (38.4, 50), (40.6, 51.6), (39.6, 54)]), INK)
