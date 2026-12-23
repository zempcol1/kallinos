"""Draws the heads of the red-figure portraits: contour, eye, brow, nose, lips and ear."""

from __future__ import annotations

from systems.sprites.looks import Look
from systems.sprites.pixel_art import lerp
from systems.sprites.portrait_brush import INK, Point, Points, Vase, curve, rim
from systems.sprites.portrait_eyes import EYES
from systems.sprites.portrait_paints import WHITE, Paints
from systems.sprites.portrait_profiles import Face, Mood

_SKULL = ((41, 48), (30, 42), (28, 28), (36, 17), (50, 12))     # closes a face behind the ear
_EAR = ((41.4, 45), (38, 43.8), (35.6, 46.6), (36.2, 51.4), (38.4, 56), (41.2, 56), (42.8, 51.6),
        (43.2, 47.6), (41.4, 45))
_EAR_FOLD = ((41.8, 47.8), (38.8, 47.2), (38.4, 50), (40.6, 51.6), (39.6, 54))
_FRECKLES = ((61, 49), (63.4, 47.6), (65.4, 49.6), (59, 47))
_SLIP = (226, 196, 158)                 # clay, dried on the skin
_GAP = 1.4              # pixels between the lips per step of the mouth
_CHIN = 0.5             # pixels the chin sinks per step
_WEDGE = 4.6            # how far the open mouth reaches back from the lips


def sunk(points: Points, by: float) -> list[Point]:
    """The jaw turns on the ear, so what lies in front sinks most."""
    return [(x, y + by * min(1, max(0, x - 43) / 22)) for x, y in points]


def chin_drop(mouth: int) -> float:
    """How far the chin sinks with the mouth ``mouth`` steps open."""
    return mouth * _CHIN


def paint_face(vase: Vase, look: Look, colors: Paints, face: Face, mood: Mood, mouth: int,
               lids: int) -> None:
    """The bare head with its features."""
    corner = face.upper_lip[-1]
    jaw = sunk(face.jaw, chin_drop(mouth))
    gap = mouth * _GAP
    last = len(face.lower_lip) - 1      # the lower lip makes room, the chin hardly moves
    lip = [(x, y + gap + (chin_drop(mouth) - gap) * i / last)
           for i, (x, y) in enumerate(face.lower_lip)]
    contour = [*face.forehead, *face.nose, *face.upper_lip, *([corner] if mouth else []), *lip,
               *jaw]
    vase.fill(curve([*contour, *_SKULL]), colors.skin)
    vase.line(curve(jaw[1:]), (0.6, 1.2, 1.5, 1.5, 1.2), INK)
    _eye(vase, colors, face, mood, lids)
    x, y = face.nose[-1]                # the wing of the nose
    vase.line(curve([(x + 1, y - 1.2), (x - 0.8, y - 1.4), (x - 2.2, y - 3), (x - 1.5, y - 5)]),
              (0.8, 1.2, 0.8), INK)
    if look.freckles:
        for spot in _FRECKLES:
            vase.speck(spot, colors.muscle)
    if look.mark in MARKS:
        MARKS[look.mark](vase, colors)
    if look.bearded:
        return                          # the beard brings its own lips
    ends = len(face.smile) - 1
    level = face.smile[0][1]
    smile = [(x, level + (y - level) * mood.own_smile + mood.mouth_corner * i / ends)
             for i, (x, y) in enumerate(face.smile)]
    paint_gap(vase, corner, gap)
    vase.hair_line(curve([(corner[0] + 0.6, corner[1] - 0.4), *smile]), INK)


def _clay(vase: Vase, colors: Paints) -> None:
    """A smear of wet clay that a potter wiped over his cheek."""
    vase.line(curve([(51, 51.4), (54.6, 49.8), (58.6, 50.6)]), (1.6, 3.4, 1.2), _SLIP)
    vase.line([(53, 54.4), (56.4, 53.4)], (1.4, 1), _SLIP)


def _scar(vase: Vase, colors: Paints) -> None:
    vase.hair_line([(54, 49.4), (57.4, 52.6), (59.6, 57)], colors.muscle)
    vase.hair_line([(55, 52.6), (57.4, 51)], colors.muscle)


def _mole(vase: Vase, colors: Paints) -> None:
    vase.dot((60.6, 56), 1.8, INK)


MARKS = {"clay": _clay, "scar": _scar, "mole": _mole}


def paint_gap(vase: Vase, corner: Point, gap: float) -> None:
    """The dark between parted lips, a wedge that opens to the front."""
    if gap:
        x, y = corner
        vase.fill([(x + 1.2, y - 0.6), (x - _WEDGE, y - 0.6), (x - _WEDGE, y + gap * 0.3),
                   (x - _WEDGE * 0.4, y + gap * 0.9), (x + 1.2, y + gap)], INK)


def _eye(vase: Vase, colors: Paints, face: Face, mood: Mood, lids: int) -> None:
    left, top = (round(v) for v in face.place(face.eye))
    vase.grid(EYES[mood.eye or face.look][lids],
              {"I": INK, "i": lerp(INK, colors.skin, 0.5), "w": WHITE, "h": colors.muscle},
              left, top)
    ends = len(face.eyebrow) - 1
    brow = curve([(x, y + mood.brow_back + (mood.brow_front - mood.brow_back) * i / ends)
                  for i, (x, y) in enumerate(face.eyebrow)])
    if colors.brow != INK:
        vase.line(brow, (1.2, 3.4, 3.4, 2), INK)
    width = face.brow_width
    vase.line(brow, (width / 2, width, width, width * 0.65), colors.brow)
    for wrinkle in face.wrinkles:
        vase.hair_line(curve(wrinkle), colors.muscle)


def paint_ear(vase: Vase, colors: Paints) -> None:
    """The ear, over the hair."""
    ear = vase.area(curve(_EAR))
    vase.rgb[rim(ear >= 0.5)] = INK
    vase.paint(ear, colors.skin)
    vase.hair_line(curve(_EAR_FOLD), INK)
