"""The faces of the portraits: a head shape of their own for everybody, and small calm features.

As in a picture book, a face is a quiet flat shape with very little in it: dark spots for
eyes, a soft shadow for the nose, a short line for the mouth. Everybody looks at the player
and is friendly. Expression comes from the brows and the shape of the head; realism (whites
of the eyes, lips, shiny skin) is what made earlier faces uncanny.
"""

from __future__ import annotations

from dataclasses import dataclass

from systems.sprites.looks import Look
from systems.sprites.palette import BRONZE
from systems.sprites.people_tones import drawn_hair, drawn_skin
from systems.sprites.pixel_art import Color, lerp
from systems.sprites.planes import Board, Point, shifted
from systems.sprites.portrait_dress import CHILD, MAN, WOMAN, Build
from systems.sprites.portrait_hair import beard

LID, IRIS, GLINT, WHITE = (50, 28, 30), (66, 38, 34), (255, 240, 214), (248, 236, 212)
BLUSH = (236, 136, 104)
MOUTH_LINE, MOUTH = (134, 68, 58), (98, 42, 44)
BEARD_GAP = (136, 116, 112)             # a mouth hidden under a white moustache
Outline = tuple[Point, ...]
Grid = list[str]


@dataclass(frozen=True)
class Eyes:
    """Both eyes open, half closed and closed: l lid, k eye, i its lighter rim, g glint,
    w a pixel of white."""

    near: tuple[Grid, Grid, Grid]
    far: tuple[Grid, Grid, Grid]


@dataclass(frozen=True)
class Face:
    """One person's head and features; positions are pixels of the picture."""

    head: Outline
    light: Outline                          # the part of the face turned to the sun
    lit: Outline                            # all that is not in the shade at the right
    eyes: Eyes
    eyes_at: tuple[tuple[int, int], tuple[int, int]]
    brows: tuple[Outline, Outline]
    nose: Grid
    nose_at: tuple[int, int]
    mouths: tuple[Grid, Grid, Grid]
    mouth_at: tuple[int, int]
    cheeks: tuple[Point, Point]             # the middle of the blush
    blush: float = 0.35
    ears: tuple[float, float] | None = (28.0, 68.0)
    lines: tuple[Outline, ...] = ()         # what the years have drawn
    build: Build = CHILD


_BIG_EYES = Eyes(
    near=(["..llll..", ".llllll.", "llkkkkl.", ".kkgkkk.", ".kkkkkk.", "..kiik.."],
          ["........", "........", "llllllll", ".kkkkkk.", "..kiik..", "........"],
          ["........", "........", "........", "l......l", ".llllll.", "........"]),
    far=([".llll..", "llllll.", "lkkkkll", ".kgkkk.", ".kkkkk.", "..iik.."],
         [".......", ".......", "lllllll", ".kkkkk.", "..iik..", "......."],
         [".......", ".......", ".......", "l.....l", ".lllll.", "......."]))
_LASHED_EYES = Eyes(
    near=(["..lllll.", ".lllllll", "llkkkkl.", "..kgkkk.", "...kkk.."],
          ["........", "........", "llllllll", "..kkkkk.", "........"],
          ["........", "........", "l......l", ".llllll.", "........"]),
    far=([".lllll..", "lllllll.", ".lkkkkll", ".kgkkk..", "..kkk..."],
         ["........", "........", "llllllll", ".kkkkk..", "........"],
         ["........", "........", "l......l", ".llllll.", "........"]))
_SMALL_EYES = Eyes(
    near=([".llllll.", "llkkkkll", ".wkgkkk.", "..kkkk.."],
          ["........", "llllllll", ".kkkkkk.", "........"],
          ["........", "........", "l......l", ".llllll."]),
    far=([".lllll.", "llkkkll", ".kgkkw.", "..kkk.."],
         [".......", "lllllll", ".kkkkk.", "......."],
         [".......", ".......", "l.....l", ".lllll."]))
_HALF_SMILE = (["........m", "m......m.", ".mmmmmm.."],
               ["........m", "m......m.", ".mmmmmm..", "...ddd..."],
               [".......mm", ".mmmmmmd.", "..dddddd.", "...dddd.."])

_BOY = ((29, 36), (28.4, 46), (29.6, 55), (33, 62.6), (40, 69.4), (48.6, 72), (56.6, 69.6),
        (63.4, 62.6), (67.2, 55), (68.4, 46), (67.6, 36), (58, 24), (40, 24))
_BOY_LIGHT = ((24, 30), (50, 30), (48, 40), (40, 47), (38, 56), (33, 60), (26, 50))
_BOY_LIT = ((60, 30), (66, 40), (65, 51), (60.6, 60), (53, 68), (44, 71.6), (20, 72), (20, 20))

FACES: dict[str, Face] = {
    # Kallinos: an open face, no longer a child's, and half a smile
    "cheeky": Face(
        head=_BOY, light=_BOY_LIGHT, lit=_BOY_LIT, eyes=_BIG_EYES, eyes_at=((37, 46), (54, 46)),
        brows=(((36.6, 43.6), (40, 41.4), (45, 41.8)), ((54.4, 42.4), (62.4, 43.2))),
        nose=["....s", "....s", "....s", "....s", "....s", ".ssss"], nose_at=(47, 52),
        mouths=_HALF_SMILE, mouth_at=(45, 61),
        cheeks=((35.4, 57), (61.6, 57))),
    # Doros: a longer face, brows that worry
    "worried": Face(
        head=((30, 34), (29.4, 46), (31, 55), (35, 63), (42, 70), (49, 72), (56, 70), (62, 63),
              (66, 55), (67.4, 46), (66.6, 34), (58, 24), (40, 24)),
        light=_BOY_LIGHT, lit=_BOY_LIT, eyes=_BIG_EYES, eyes_at=((38, 46), (54, 46)),
        brows=(((37, 43.8), (41, 42), (45.6, 40.6)), ((54, 40.6), (58, 42), (61.6, 43.8))),
        nose=["...s", "...s", "...s", ".sss"], nose_at=(48, 55),
        mouths=(["mmmmmmm"], ["mmmmmmm", "..ddd.."], [".mmmmm.", "mdddddm", ".ddddd.", "..ddd.."]),
        mouth_at=(46, 64), cheeks=((36.4, 58), (60.4, 58)), blush=0.22),
    # Niko: broad and square, a grin from ear to ear
    "bold": Face(
        head=((28.6, 36), (28, 48), (29, 57), (33.6, 64), (41, 68.6), (49, 69.6), (57, 68.6),
              (64, 64), (68.4, 57), (69, 48), (68.4, 36), (58, 24), (40, 24)),
        light=_BOY_LIGHT, lit=_BOY_LIT, eyes=_BIG_EYES, eyes_at=((37, 46), (55, 46)),
        brows=(((36, 42.6), (40.6, 41.6), (45.6, 43)), ((54, 43), (59, 41.6), (63.4, 42.6))),
        nose=["....s", ".ssss"], nose_at=(47, 55),
        mouths=(["m.........m", ".m.......m.", "..mmmmmmm.."],
                ["m.........m", ".mmmmmmmmm.", "..mdddddm.."],
                ["m.........m", ".mmmmmmmmm.", "..ddddddd..", "...ddddd..."]),
        mouth_at=(44, 60), cheeks=((35, 57), (62.6, 57)), blush=0.5),
    # Mother: a soft full oval, lashes, a quiet smile
    "warm": Face(
        head=((30, 34), (29.4, 46), (30.6, 55), (34, 62.4), (41, 68.6), (49, 70.4), (56.6, 68.6),
              (63, 62.4), (66.6, 55), (67.6, 46), (67, 34), (58, 22), (40, 22)),
        light=_BOY_LIGHT, lit=_BOY_LIT, eyes=_LASHED_EYES, eyes_at=((36, 46), (54, 46)),
        brows=(((36.6, 43), (40, 40.8), (45, 41.4)), ((53.6, 41.4), (58.6, 40.8), (62, 43))),
        nose=["...s", "...s", "...s", ".sss"], nose_at=(48, 53),
        mouths=(["m......m", ".mmmmmm.", "..ssss.."], ["m......m", ".mmmmmm.", "..dddd.."],
                [".mmmmmm.", "mddddddm", ".dddddd.", "..dddd.."]),
        mouth_at=(45, 61), cheeks=((36, 56), (61, 56)), build=WOMAN),
    # Theron: a broad old face under brows like awnings
    "wise": Face(
        head=((28, 38), (28, 50), (31, 60), (40, 67), (50, 69), (61, 67), (68, 59), (71.4, 50),
              (71.4, 37), (69.6, 25), (62.6, 15), (50, 10.6), (37.6, 14), (29.6, 24)),
        light=((28, 44), (29.6, 27), (37, 15.6), (49, 11.6), (57, 13.6), (49, 20), (43, 30),
               (41, 44), (42, 56), (36, 64), (29, 54)),
        lit=((61, 8), (66, 24), (67, 38), (65, 52), (62, 70), (20, 70), (20, 8)),
        eyes=_SMALL_EYES, eyes_at=((38, 44), (57, 44)),
        brows=(((31, 43.4), (34, 38.6), (41, 36), (47, 37), (50.4, 41), (46, 41), (40, 40.8),
                (35, 43)),
               ((54.6, 41), (57.6, 37), (63, 36), (68.6, 38.4), (71.6, 42.6), (66, 41.4),
                (60, 41))),
        nose=[".....s.", ".....s.", ".....ss", ".....ss", "s....ss", "s....ss", ".soosso"],
        nose_at=(48, 50),
        mouths=(["bbbbbb"], ["bbbbbb", ".dddd."], [".bbbb.", "dddddd", ".dddd."]),
        mouth_at=(50, 66), cheeks=((37, 57), (65, 57)), blush=0.16, ears=None, build=MAN,
        lines=(((41, 32.6), (48, 31.4), (54, 32)), ((57, 32), (63, 32.8)),
               ((39, 51), (43, 52), (47, 51)), ((58, 51), (61, 52), (65, 51)))),
}
FACES["plain"] = FACES["cheeky"]


def paint_face(board: Board, look: Look, face: Face, mouth: int, lids: int) -> None:
    """Head and features; ``mouth`` and ``lids`` are the steps of talking and blinking."""
    skin = drawn_skin(look.skin)
    if face.ears:
        for x, out in zip(face.ears, (-1, 1)):
            board.shape([(x + 3 * -out, 46), (x + 2 * out, 44), (x + 3.4 * out, 49),
                         (x + out, 55), (x - 4 * out, 57)], skin.base, skin.line)
            board.line([(x, 48), (x, 52)], skin.shade)
    inside = board.shape(face.head, skin.base, skin.line)
    board.fill(face.light, skin.light, inside)
    board.fill(inside & ~board.area(face.lit), skin.shade)
    if look.hair_style != "elder":          # the shadow of the hair on the forehead
        board.fill([(28, 34), (38, 33), (50, 32.6), (68, 34), (68.6, 42), (60, 38.6), (48, 37.4),
                    (37, 38.6), (28, 43)], skin.shade, inside)
    blush = lerp(skin.base, BLUSH, face.blush)
    for x, y in face.cheeks:
        board.fill([(x - 4, y), (x - 2, y - 2.2), (x + 1.6, y - 2.4), (x + 4, y - 0.4),
                    (x + 2.2, y + 2), (x - 1.6, y + 2.4)], blush, inside)
        if look.freckles:
            for dx, dy in ((-3, -1), (0, -2), (1, 1)):
                board.grid(["f"], {"f": lerp(blush, skin.shade, 0.6)},
                           (round(x) + dx, round(y) + dy))
    for line in face.lines:
        board.line(line, skin.shade, inside)
    if look.bearded:
        beard(board, look)
    inks: dict[str, Color] = {
        "l": LID, "k": IRIS, "i": lerp(IRIS, skin.base, 0.3), "g": GLINT, "s": skin.shade,
        "o": skin.line, "m": MOUTH_LINE, "d": MOUTH, "w": WHITE, "b": BEARD_GAP}
    for rows, spot in zip((face.eyes.near[lids], face.eyes.far[lids]), face.eyes_at):
        board.grid(rows, inks, spot)
    _brows(board, look, face)
    board.grid(face.nose, inks, face.nose_at)
    board.grid(face.mouths[mouth], inks, face.mouth_at)
    if look.outfit == "peplos" and face.ears:
        board.grid(["g", "G", "g"], {"g": BRONZE.mid, "G": BRONZE.glow}, (26, 57))


def _brows(board: Board, look: Look, face: Face) -> None:
    hair = drawn_hair(look.hair)
    for brow in face.brows:
        if len(brow) > 3:                   # bushy ones are shapes, with a shadow under them
            shape = board.fill(brow, hair.light)
            board.fill(shape & ~shifted(shape, 0, -1), hair.shade)
        else:
            for dy in (0, 1):
                board.line([(x, y + dy) for x, y in brow], hair.shade)
