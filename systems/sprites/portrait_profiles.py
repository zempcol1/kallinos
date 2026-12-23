"""The profiles of the portraits: one per age and sex, plus eyes and moods.

A face is one flowing contour from the hairline over nose, lips and chin to the ear. The
hairline and the ear lie at the same spot for everybody, so every hair style fits every face.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace

from systems.sprites.looks import Look
from systems.sprites.portrait_brush import Point, Points

# ── Eyes: I ink, i thin ink, w white, h honey ────────────────────────────────

_OPEN = [
    ".....IIIIII..",
    "...IIwIIIIwIi",
    ".iIwwwIIIIwwi",
    "iIiwwwIIIIww.",
    "..IiwwwIIww..",
    "...iIIIIIi...",
]
_AHEAD = [                              # a child's: the iris well in front
    ".....IIIIII..",
    "...IIwwIIIIIi",
    ".iIwwwwIIIIwi",
    "iIiwwwwIIIIw.",
    "..IiwwwwIIi..",
    "...iIIIIIi...",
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
_LAUGHING = [
    ".............",
    "....iIIIi....",
    "..iIIIIIIIi..",
    ".iIi....iIIi.",
    "iI........iI.",
    "...hhhhh.....",
]
_WIDE = [
    "....iIIIIIi..",
    "..iIIwwwwwIi.",
    ".iIwwwwIIIwIi",
    "iIwwwwwIIIww.",
    ".iIwwwwIIIwi.",
    "..iIwwwwwwi..",
    "....iIIIIi...",
]
_DOWNCAST = [
    ".............",
    ".............",
    "...iIIIIIi...",
    ".iIIIIIIIIIi.",
    "iIiwwwwIIIIi.",
    "...IIwwIIIi..",
    ".....iIIi....",
]
_BLINK = (_DROWSY, _SHUT)
EYES = {"plain": (_OPEN, *_BLINK), "ahead": (_AHEAD, *_BLINK), "deep": (_DEEP, *_BLINK),
        "laughing": (_LAUGHING, _LAUGHING, _SHUT), "wide": (_WIDE, *_BLINK),
        "downcast": (_DOWNCAST, _DOWNCAST, _SHUT)}


# ── Moods ────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Mood:
    """What a feeling does to a face; distances in pixels, down is positive."""

    brow_back: float = 0.0              # the end of the brow at the temple
    brow_front: float = 0.0             # ... and at the nose
    mouth_corner: float = 0.0
    own_smile: float = 1.0              # how much of the person's own smile is left
    parted: int = 0                     # the lips are open at least this far
    eye: str | None = None              # one of the EYES instead of the person's own
    bow: float = 0.0                    # radians the head sinks


MOODS = {
    "worried": Mood(brow_back=1.2, brow_front=-2.4, mouth_corner=1.6, own_smile=0.2),
    "bold": Mood(brow_back=-0.8, brow_front=1.6, mouth_corner=-0.8),
    "laughing": Mood(brow_back=-0.6, brow_front=-1.6, mouth_corner=-2.4, parted=2, eye="laughing",
                     bow=-0.07),
    "afraid": Mood(brow_back=0.4, brow_front=-3, mouth_corner=2, own_smile=0, parted=1,
                   eye="wide", bow=-0.04),
    "grieving": Mood(brow_back=2.4, brow_front=-1.6, mouth_corner=2.6, own_smile=0,
                     eye="downcast", bow=0.17),
}


# ── Profiles ─────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Face:
    """A profile, and how the head sits on the body."""

    brow: Points                                # forehead and nose, down to the upper lip
    upper_lip: Points                           # ends in the corner between the lips
    lower_lip: Points
    jaw: Points                                 # from the chin to the ear
    eye: Point = (55, 40)                       # top left of the eye's grid
    look: str = "plain"                         # which of the EYES
    eyebrow: Points = ((55, 36.6), (59.6, 33.8), (64, 33.6), (67.6, 35.2))
    brow_width: float = 1.7
    smile: Points = ((66.6, 58.6), (64.6, 57.6))
    wrinkles: Sequence[Points] = ()
    tilt: float = 0.0                           # radians the head bows
    size: float = 1.0
    shift: Point = (0.0, 0.0)                   # downwards = a shorter neck
    build: float = 1.0                          # width of the shoulders
    slope: float = 0.0                          # how far they tip towards the front
    hunch: float = 0.0                          # pixels they are drawn up
    neck: float = 0.0                           # how much slimmer the neck is, on each side

    def place(self, point: Point) -> Point:
        """From the face's own grid to where the head sits on the neck."""
        x, y = (point[0] - 44) * self.size, (point[1] - 66) * self.size
        c, s = math.cos(self.tilt), math.sin(self.tilt)
        return 44 + x * c - y * s + self.shift[0], 66 + x * s + y * c + self.shift[1]

    def place_body(self, point: Point) -> Point:
        """Neck and shoulders, as broad, tipped and drawn up as this person carries them."""
        x = (point[0] - 46) * self.build
        return 46 + x, point[1] + x * self.slope - self.hunch


_LAD = Face(                                    # about 14: short nose, round cheek, small chin
    brow=((61, 16), (66.2, 24), (68.6, 31), (68.9, 37.4), (69.8, 42.4), (72.2, 46.2),
          (72.6, 48.2), (71.4, 49.8), (69.2, 50.6)),
    upper_lip=((69.2, 50.6), (69, 52.6), (70.7, 54.8), (70.2, 56.2), (68.6, 56.8)),
    lower_lip=((68.6, 56.8), (69.9, 58), (69.5, 59.6), (67.3, 61.2)),
    jaw=((67.3, 61.2), (67.9, 63), (67.8, 65.2), (66, 67.8), (62, 69.2), (55.6, 69),
         (48.8, 66.2), (44.2, 61.4), (43, 55)),
    look="ahead", eye=(54, 40), eyebrow=((53.6, 36.4), (58, 34.6), (63, 34), (67.4, 35)),
    brow_width=2.3, smile=((65.4, 57.2), (63, 55.8)), tilt=-0.04, shift=(0, 7),
    build=0.88, slope=-0.07, neck=1.4)
_BOY = replace(                                 # about 12
    _LAD,
    brow=((61, 16), (66, 24), (68, 31), (68.6, 37), (69.6, 42), (71.4, 47), (71.6, 49),
          (70.6, 50.6), (68.4, 51.4)),
    upper_lip=((68.4, 51.4), (68.4, 53.4), (70, 55.4), (69.6, 56.8), (68, 57.4)),
    lower_lip=((68, 57.4), (69.2, 58.6), (68.8, 60.2), (66.6, 61.8)),
    jaw=((66.6, 61.8), (67.2, 63.8), (67.2, 66.2), (65.4, 69), (61.6, 70.6), (55.4, 70.2),
         (48.6, 67), (44, 61.6), (43, 55)),
    eyebrow=((53.4, 36), (58, 32.4), (63, 31.8), (66.8, 33.4)), brow_width=1.7,
    smile=((65, 57.8), (62.4, 56.4), (61, 54.4)), size=0.88, tilt=-0.1,
    shift=(2, 10), build=0.76, slope=0.12, neck=2)
_YOUTH = replace(                               # nearly grown: long straight nose, slim jaw
    _LAD,
    brow=((62, 16), (66.4, 25), (68.7, 33), (70, 39.6), (72.2, 45), (75, 50), (74.6, 51.6),
          (70.6, 52.6)),
    upper_lip=((70.6, 52.6), (70.2, 54.4), (71.4, 56.2), (70.9, 57.6), (69.2, 58.2)),
    lower_lip=((69.2, 58.2), (70.4, 59.4), (70, 61), (67.8, 62.6)),
    jaw=((67.8, 62.6), (68.4, 64.6), (68.4, 67), (66.6, 70), (63, 71), (57, 69.2),
         (50.4, 65.4), (45.4, 60.4), (43, 55)),
    look="plain", eye=(55, 40), eyebrow=((55, 36.4), (59.6, 33.8), (64, 33.4), (68, 34.8)),
    brow_width=1.9, smile=((66.4, 58.6), (64.4, 58)), size=0.96, tilt=0.05,
    shift=(-2, 2), build=0.84, slope=0, hunch=2, neck=1.6)
_WOMAN = replace(
    _YOUTH,
    brow=((62, 16), (66.2, 25), (68.1, 33), (69.8, 40), (71.8, 45.6), (73.8, 49.8), (73.2, 51.4),
          (70, 52.6)),
    upper_lip=((70, 52.6), (69.8, 54.4), (71.4, 56.2), (70.8, 57.6), (69, 58.2)),
    lower_lip=((69, 58.2), (70.4, 59.4), (70, 61), (67.7, 62.8)),
    jaw=((67.7, 62.8), (68.2, 64.8), (68, 67.2), (66, 70), (62.2, 71), (56.6, 69.4),
         (50, 65.6), (45, 60.4), (43, 55)),
    eyebrow=((54, 36.6), (58.6, 33.8), (63.4, 33.6), (67.2, 35.4)), brow_width=1.7,
    smile=((66.4, 58.8), (64, 58.2), (62.4, 56.8)), size=0.97, tilt=0.09,
    shift=(2, 1), build=0.9, slope=-0.05, hunch=0, neck=0.8)
_MAN = Face(
    brow=((62, 14), (66.4, 23), (68.6, 31), (70, 37.6), (72.6, 44), (75.4, 49.4), (74.9, 51.2),
          (71, 52.6)),
    upper_lip=((71, 52.6), (70.8, 54.6), (72.2, 56.4), (71.6, 57.8), (69.8, 58.4)),
    lower_lip=((69.8, 58.4), (71.2, 59.6), (70.9, 61.4), (68.8, 63.2)),
    jaw=((68.8, 63.2), (69.8, 65.6), (70.4, 68.6), (68.4, 72), (64.2, 73.6), (57, 72),
         (49.6, 68), (44.4, 62), (43, 55)),
    eye=(56, 39), eyebrow=((55, 36), (60, 32.6), (65, 32.4), (68.6, 34.2)),
    smile=((66.8, 58.4), (64.6, 58.8)), size=1.02, shift=(-1, 5), build=1.08, hunch=1, neck=-1)
_ELDER = replace(
    _MAN,
    brow=((58, 12.5), (64.4, 19), (67.4, 27), (69.3, 34.4), (69.2, 38.4), (72, 43.6),
          (75.2, 49.4), (75.2, 51.4), (73.4, 53), (70.6, 53.6)),
    upper_lip=((70.6, 53.6), (70.6, 55.4), (71.8, 57), (71.4, 58.2), (69.6, 58.8)),
    lower_lip=((69.6, 58.8), (71, 60), (70.6, 61.6), (68.6, 63.2)),
    look="deep", eye=(55, 40), eyebrow=((52.6, 39), (57, 35.6), (63, 35.2), (68.8, 38)),
    wrinkles=(((59.4, 30), (63, 29.2), (66, 29.8)),),
    tilt=0.13, size=1.02, shift=(3, 2), build=1.02, hunch=3)


def face_of(look: Look) -> Face:
    """The profile that suits a person's age and sex, going by hair and dress."""
    if look.hair_style == "elder":
        return _ELDER
    if look.bearded:
        return _MAN
    if look.outfit == "peplos" or look.hair_style == "bun":
        return _WOMAN
    return {"curly": _BOY, "tousled": _LAD}.get(look.hair_style, _YOUTH)
