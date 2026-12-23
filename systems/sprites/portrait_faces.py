"""The faces of the portraits: bones, eyes, nose and mouth of every person.

All coordinates are those of an upright head, turned three quarters to the right (towards
the text box) in a 96 px picture: brows at y 36, chin at y 67, the ear at x 31. ``build``
bends them into the bones of one person and ``tilt`` gives the head its posture. Eyes are
grids: at this size a face is decided by single pixels.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from systems.sprites.looks import Look
from systems.sprites.people_tones import (
    EYE_SHADE, EYE_WHITE, GLINT, IRIS, LINE, PUPIL, Skin, hair_tones, skin_tones,
)
from systems.sprites.pixel_art import Palette, lerp
from systems.sprites.planes import Board, Mask, Placing, Point, tilt

NECK = (50, 66)                     # what a head is tilted around
MOUTH = (84, 28, 36)
TEETH = (232, 212, 184)
Outline = tuple[Point, ...]
Eye = tuple[list[str], list[str], list[str]]        # open, half closed, closed


@dataclass(frozen=True)
class Mouth:
    """One step of a mouth: the line between the lips, or what is seen between them."""

    line: Outline
    lip: Outline                    # the lit lower lip
    opening: Outline = ()
    teeth: Outline = ()
    chin: float = 0.0               # how far the shade below the lip has moved down


@dataclass(frozen=True)
class Face:
    """One person's face. Legend of the eye grids:

    L lash line · w, W white in the lid's shadow and out of it · k pupil · i, I iris, dark
    and lit · g glint · h lid · s crease of the lid · u edge of the lower lid
    """

    near_eye: Eye
    far_eye: Eye
    near_brow: tuple[Outline, tuple[float, ...]]
    far_brow: tuple[Outline, tuple[float, ...]]
    mouths: tuple[Mouth, Mouth, Mouth]
    near_eye_at: Point = (45, 37.3)
    far_eye_at: Point = (62, 38.1)
    tilt: float = 0.0
    build: Placing | None = None
    marks: tuple[Outline, ...] = ()         # lines life has drawn


# ── Kallinos ─────────────────────────────────────────────────────────────────

_SMIRK = ((48.5, 55.8), (50.5, 58.6), (55, 60.2), (59, 59.8), (63, 59))
_CHEEKY = Face(
    tilt=-6,
    near_eye=(["...ssssssss.",
               "..sLLLLLLLLs",
               ".LLLLkkkkLLL",
               "LLwwWkkgIkL.",
               ".uwwWkkiIkw.",
               "..uuwwiiiu..",
               "....uuuuu..."],
              ["...ssssssss.",
               "..shhhhhhhhs",
               ".shLLLLLLLLs",
               "LLLLkkkkLLL.",
               ".uwwWkkiIkw.",
               "..uuwwiiiu..",
               "....uuuuu..."],
              ["...ssssssss.",
               "..shhhhhhhhs",
               ".shhhhhhhhhs",
               "LhhhhhhhhhhL",
               ".LLhhhhhhLL.",
               "..uLLLLLLu..",
               "....uuuuu..."]),
    far_eye=([".......",
              "LLLLLL.",
              "LwkkkL.",
              "uwkkgI.",
              ".uwiI..",
              "..uuu.."],
             [".......",
              "hhhhhh.",
              "LLLLLL.",
              "uwkkkL.",
              ".uwiI..",
              "..uuu.."],
             [".......",
              "hhhhhh.",
              "hhhhhh.",
              "LhhhhL.",
              ".LLLL..",
              "..uuu.."]),
    near_brow=(((39.6, 39.6), (43, 35.4), (48.6, 33.6), (55, 36.8)), (1, 2.2, 2.9, 2)),
    far_brow=(((60.4, 37), (64, 35.4), (67.8, 36.2)), (2.2, 2, 1)),
    mouths=(
        Mouth(_SMIRK, lip=((54.6, 61), (58, 61.2), (61, 60.6), (60, 62.6), (56, 62.8))),
        Mouth(_SMIRK, lip=((54.6, 62), (58, 62.2), (61, 61.6), (60, 63.4), (56, 63.6)),
              opening=((51.6, 59), (55, 60), (59, 59.6), (62.6, 58.8), (60.6, 61.6), (56, 62)),
              chin=0.4),
        Mouth(_SMIRK, lip=((54.6, 63), (58, 63.2), (61, 62.4), (60, 64.4), (56, 64.6)),
              opening=((51.2, 58.8), (55, 60), (59, 59.6), (62.8, 58.8), (61, 62.6), (57, 63.4),
                       (53.4, 62)),
              teeth=((52.2, 59.6), (55, 60.4), (59, 60), (62.4, 59.2), (61.4, 61), (56, 61.8)),
              chin=1.2)),
)


# Everybody else borrows his bones until their portrait is drawn
FACES: dict[str, Face] = {
    "cheeky": _CHEEKY,
    "plain": replace(_CHEEKY, tilt=0),
    "bold": replace(_CHEEKY, tilt=-9),
    "worried": replace(_CHEEKY, tilt=2),
    "warm": replace(_CHEEKY, tilt=0),
    "wise": replace(_CHEEKY, tilt=0),
}


# ── Painting ─────────────────────────────────────────────────────────────────

def _bones(board: Board, skin: Skin) -> Mask:
    """The head without features: a few planes, lit from the top left."""
    head = board.fill([(36, 26), (50, 22), (62, 24), (67, 30), (68, 36), (66.2, 40.6),
                       (67.6, 45), (66.8, 50), (64.8, 56), (62.2, 61), (59.4, 65.4), (55, 67.6),
                       (49.5, 66.8), (43, 63), (37.8, 57.8), (34.6, 51.6), (33, 44), (34, 32)],
                      skin.mid)
    board.fill([(35, 30), (50, 28), (56, 32), (55, 38), (46, 38.5), (37, 42), (34, 40)],
               skin.light, head)
    board.fill([(34, 42), (42, 45), (50, 47), (56, 48), (55, 53), (51, 57), (45, 58.6),
                (39, 55.4), (34.6, 51)], skin.light, head)                      # cheek
    board.fill([(42, 53), (47, 51.6), (53, 52), (51, 55.6), (46, 56.6)], skin.flush, head)
    board.fill([(37, 46.4), (42, 48.6), (50, 49), (47, 51), (42, 51)], skin.glow, head)
    board.fill([(35, 34), (50, 27), (64, 27), (69, 33), (62, 33.6), (51, 34), (41, 39),
                (34, 46)], skin.half, head)                                     # hair's shadow
    board.fill([(62, 32), (72, 28), (72, 50), (67, 58), (62, 65), (57, 71), (58.5, 64),
                (62.2, 57), (64, 51), (62, 45)], skin.half, head)               # far side
    board.fill([(66, 44), (70, 44), (68, 55), (63, 63), (65, 54)], skin.shade, head)
    board.fill([(33, 51), (38, 56), (45, 60.4), (50, 63), (56, 65), (52, 72), (42, 68),
                (32, 58)], skin.half, head)                                     # jaw
    board.fill([(34, 55.6), (41, 61.4), (49, 65.4), (57, 65.8), (54, 72), (40, 68)],
               skin.shade, head)
    board.fill([(40, 42), (47, 38.6), (54.5, 39), (58, 42), (56, 46.6), (52, 45), (43, 43.6)],
               skin.half, head)                                                 # eye sockets
    board.fill([(53.6, 40), (57.6, 39.4), (58, 43), (56, 46)], skin.shade, head)
    board.fill([(60.6, 38), (70, 37), (66, 44.6), (61.6, 46)], skin.shade, head)
    board.line([(67.2, 44), (66.6, 50), (64.6, 55.6), (62.2, 60.6), (59.4, 65)], skin.rim, head)
    return head


def _nose(board: Board, skin: Skin, head: Mask) -> None:
    """Long and straight, starting high between the brows, as on the old statues."""
    board.fill([(56, 41), (59.5, 37), (61.6, 45), (64.2, 51), (61.4, 54), (56, 54), (54, 51.4),
                (57, 47)], skin.light, head)
    board.line([(60.5, 40), (62.2, 45.6), (64.6, 50.4)], skin.shade, head)
    board.line([(59, 37), (61, 45), (63, 50)], skin.glow, head)
    board.fill([(61.4, 49.4), (63.6, 49.4), (63.8, 51.8), (61.4, 52)], skin.glow, head)
    board.fill([(56, 53.6), (60, 54.2), (64.4, 52), (63.4, 54.6), (60, 56), (57, 55.6)],
               skin.shade, head)
    board.line([(58.4, 54.4), (60.4, 54.2)], LINE, head)
    board.line([(55, 51), (54.6, 52.8), (56, 54.6)], skin.shade, head)


def _ear(board: Board, skin: Skin) -> None:
    ear = board.fill([(34, 42), (29.6, 39.6), (27, 42), (27.6, 47), (30, 52), (33, 54), (36, 52),
                      (36, 45)], skin.mid)
    board.fill([(34, 43), (31, 42), (30, 45), (32, 50), (35, 49)], skin.shade, ear)
    board.line([(29.6, 41), (28.6, 45), (31, 51)], skin.light, ear)
    board.line([(33.4, 43.6), (32.4, 46), (33.6, 48)], skin.half, ear)


def _mouth(board: Board, skin: Skin, head: Mask, mouth: Mouth) -> None:
    board.fill([(53, 58.4), (58, 57.4), (62, 58), (63, 59.6), (57, 60)], skin.half, head)
    board.fill(mouth.lip, skin.lip, head)
    if mouth.opening:
        inside = board.fill(mouth.opening, MOUTH, head)
        if mouth.teeth:
            board.fill(mouth.teeth, TEETH, inside)
    board.line(mouth.line, LINE, head)
    x, y = mouth.line[0]
    board.line([(x - 1.5, y - 1.2), (x - 1.5, y + 1.2)], skin.shade, head)      # dimple
    board.line([(54.5, 64.2 + mouth.chin), (58, 64.2 + mouth.chin)], skin.shade, head)


_FRECKLES = ((40, 52), (43, 54), (46, 53), (50, 54), (48, 56), (53, 52), (65, 48), (64, 52),
             (58, 49))


def _eye_colors(skin: Skin) -> Palette:
    return {"L": LINE, "w": EYE_SHADE, "W": EYE_WHITE, "k": PUPIL, "i": IRIS[0], "I": IRIS[1],
            "g": GLINT, "h": lerp(skin.half, skin.mid, 0.4), "s": skin.shade, "u": skin.half}


def placing(face: Face) -> Placing:
    """How the upright head becomes this person's: the bones, then the posture."""
    turn = tilt(face.tilt, NECK)
    return turn if face.build is None else lambda x, y: turn(*face.build(x, y))


def paint_face(board: Board, look: Look, face: Face, mouth: int, lids: int) -> None:
    """Head and features on a board that has the face's ``placing``."""
    skin = skin_tones(look.skin)
    head = _bones(board, skin)
    _nose(board, skin, head)
    _ear(board, skin)
    for mark in face.marks:
        board.line(mark, skin.half, head)
    if look.freckles:
        for spot in _FRECKLES:
            board.grid(["f"], {"f": lerp(skin.half, skin.mid, 0.3)}, spot)
    _mouth(board, skin, head, face.mouths[mouth])
    brow = hair_tones(look.hair).dark
    for line, widths in (face.near_brow, face.far_brow):
        board.fill(board.strand(line, widths), brow)
    colors = _eye_colors(skin)
    board.grid(face.near_eye[lids], colors, face.near_eye_at)
    board.grid(face.far_eye[lids], colors, face.far_eye_at)
