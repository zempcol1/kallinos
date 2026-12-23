"""Hair, beards and what is worn on the head in the portraits: a few big drawn shapes.

A style has two halves, what is seen behind the head and what lies over it. Shapes are
outlines from tip to tip (``planes.tufts``) in three flat tones with a contour.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import NamedTuple

from systems.sprites.looks import Look
from systems.sprites.people_tones import Flat, drawn_cloth, drawn_hair
from systems.sprites.pixel_art import Color
from systems.sprites.planes import Board, Mask, Point, shifted, tufts

Shapes = Sequence[Sequence[Point]]


def _finish(board: Board, inside: Mask, hair: Flat, lights: Shapes, shades: Shapes,
            lines: Shapes) -> None:
    """The big light and dark parts of a head of hair, then where its locks part."""
    for shade in shades:
        board.fill(shade, hair.shade, inside)
    for light in lights:
        board.fill(light, hair.light, inside)
    for line in lines:
        board.line(line, hair.line, inside)


# ── Kallinos: a tousled mop, pushed up by the headband ───────────────────────

def _headband(board: Board, color: Color) -> None:
    cloth = drawn_cloth(color)
    inside = board.shape([(28, 39), (38, 35), (49, 33.6), (60, 34.6), (68.8, 38.4), (69, 31),
                          (58, 26), (40, 26), (27.6, 31)], cloth.base, cloth.line)
    board.fill([(29, 35.6), (38, 31.6), (49, 30), (49, 32.4), (38, 34), (29, 37)], cloth.light,
               inside)
    board.fill([(58, 28), (70, 30), (70, 40), (62, 36.4)], cloth.shade, inside)


def _knot_tails(board: Board, color: Color) -> None:
    """The loose ends of the headband."""
    cloth = drawn_cloth(color)
    board.shape([(26, 41), (18, 42), (10, 49), (8, 56), (8, 56), (15, 53), (22, 50), (28, 46)],
                cloth.base, cloth.line)
    board.shape([(27, 43), (20, 49), (17, 57), (18, 63), (18, 63), (24, 57), (30, 49)],
                cloth.shade, cloth.line)


def _tousled(board: Board, look: Look, hair: Flat) -> None:
    if look.headband:
        _headband(board, look.headband)
    inside = board.shape(tufts([
        ((31, 45), 0), ((22.6, 51), 0.2), ((22, 42.6), -0.12), ((15, 43.6), 0.22),
        ((18.4, 34), -0.1), ((12.6, 30.6), 0.24), ((19, 22), -0.05), ((18.6, 14.6), 0.2),
        ((29, 11), -0.05), ((33, 5.4), 0.14), ((41, 7.6), -0.06), ((46, 4), 0.12),
        ((52, 7), 0.12), ((63, 8.4), -0.12), ((67, 7), 0.2), ((71.6, 16.6), 0.2),
        ((79.4, 24.4), -0.16), ((76, 29), 0.2), ((79.6, 40), -0.16), ((74, 40.6), 0.16),
        ((73, 50), -0.1), ((68.6, 44), 0), ((68, 34), -0.08), ((60, 29.6), -0.1),
        ((49, 29.4), -0.08), ((38, 30.4), -0.06), ((31, 35), 0)]), hair.base, hair.line)
    _finish(board, inside, hair,
            lights=([(41, 10), (33, 8), (25, 14), (20, 21), (22, 27), (27, 20), (34, 14)],
                    [(27, 24), (20, 30), (18, 37), (21, 40), (24, 33), (28, 28)],
                    [(52, 10.4), (60, 10), (68, 15), (71, 22), (65, 18), (58, 14)],
                    [(43, 17), (38, 22), (37, 28), (42, 28), (44, 23)]),
            shades=([(70, 14), (82, 24), (82, 54), (66, 46), (68, 35), (64, 31), (70, 26)],
                    [(22, 52), (20, 42), (26, 36), (30, 30), (34, 33), (32, 46)]),
            lines=([(18.4, 34), (23, 32), (29, 26), (33, 19)], [(35.6, 31), (35, 25), (38, 18)],
                   [(76, 29), (72, 24), (66, 20)], [(64, 31), (63, 26), (59, 20)]))
    # One lock over the band
    lock = board.shape([(46, 20), (52, 23), (56, 29), (56, 36), (53, 42), (53, 42), (52.6, 36.6),
                        (49.4, 32), (45, 28)], hair.base, hair.line)
    board.fill([(47.6, 22.6), (51.4, 25), (54, 30), (54, 34), (51, 30.4), (48, 27)], hair.light,
               lock)


# ── Theron: a bald crown with laurel, soft white hair at the sides ───────────

def _elder_behind(board: Board, look: Look, hair: Flat) -> None:
    """Hair from the temples, lying close behind the ears, that runs out into the beard."""
    near = board.shape(tufts([
        ((35, 24), -0.14), ((22, 33), -0.1), ((18.6, 42), -0.1), ((21, 51), 0), ((20.4, 54), -0.1),
        ((25, 59), 0), ((25, 62), -0.08), ((32, 69), 0), ((37, 44), 0)]), hair.base, hair.line)
    _finish(board, near, hair,
            lights=([(33, 26), (26, 29.6), (22, 35), (20.6, 42), (22.4, 48), (24.6, 48),
                     (24.6, 40), (28, 34)],),
            shades=([(34, 38), (28, 45), (26, 52), (28, 62), (36, 68)],), lines=())
    far = board.shape(tufts([
        ((65, 24), 0.14), ((75.6, 33), 0.1), ((78, 42), 0.1), ((75.6, 51), 0), ((76, 54), 0.1),
        ((71, 61), 0), ((64, 66), 0), ((64, 42), 0)]), hair.base, hair.line)
    board.fill([(74, 30), (80, 40), (78, 58), (66, 66), (68, 58), (72.6, 50), (73.6, 40)],
               hair.shade, far)


def _elder(board: Board, look: Look, hair: Flat) -> None:
    if look.headband:
        _headband(board, look.headband)


_LEAF = Flat((156, 174, 98), (110, 138, 72), (78, 106, 58), (44, 62, 44))
_TWIGS = (((26, 36), (29, 30), (34.6, 26), (41.6, 23.6), (49, 22.6), (56, 22)),
          ((74, 36), (71.6, 30), (66.6, 26), (60, 23.6), (53.6, 22.6)))


def wreath(board: Board) -> None:
    """Laurel: two twigs from the back of the head, their leaves meet over the forehead."""
    for number, twig in enumerate(_TWIGS):
        for (x, y), (to_x, to_y) in zip(twig, twig[1:]):
            dx, dy = to_x - x, to_y - y
            for side, tone, vein in ((1, _LEAF.shade, _LEAF.base), (-1, _LEAF.base, _LEAF.light)):
                out = side * (0.62 if number == 0 else -0.62)
                ax, ay = dx * 1.15 - dy * out, dy * 1.15 + dx * out
                wide, high = ax * 0.3, ay * 0.3
                leaf = board.shape([(x, y), (x + ax / 2 + high, y + ay / 2 - wide),
                                    (x + ax, y + ay), (x + ax, y + ay),
                                    (x + ax / 2 - high, y + ay / 2 + wide)], tone, _LEAF.line)
                board.line([(x + ax * 0.25, y + ay * 0.25), (x + ax * 0.7, y + ay * 0.7)], vein,
                           leaf)


def beard(board: Board, look: Look) -> None:
    """A full beard along the jaw and down the chest, with a drooping moustache."""
    hair = drawn_hair(look.hair)
    inside = board.shape(tufts([
        ((28.4, 45), 0), ((31, 55), -0.08), ((37, 62.6), -0.05), ((52, 62), -0.05),
        ((64, 62.6), -0.08), ((70, 55), 0), ((71.6, 45), 0.06), ((73.6, 60), 0.1), ((73, 68), 0),
        ((71, 69), 0.12), ((67, 79), 0), ((64.6, 79), 0.12), ((59, 88), 0), ((57, 88), 0.12),
        ((49.6, 94), 0.1), ((44, 88), 0), ((42, 88), 0.14), ((36, 80), 0), ((34, 79), 0.12),
        ((29.4, 69), 0), ((28.6, 67), 0.1)]), hair.base, hair.line)
    board.fill([(28, 48), (31, 57), (37, 64), (44, 65), (41, 72), (43, 82), (47, 92), (38, 84),
                (31, 73), (28, 60)], hair.light, inside)
    board.fill([(47, 70), (52, 71), (53, 78), (50, 86), (47, 78)], hair.light, inside)
    board.fill([(72, 48), (76, 60), (73, 72), (58, 92), (50, 96), (56, 86), (61, 77), (66, 68),
                (69, 60)], hair.shade, inside)
    for strand in ([(35, 69), (36, 75), (41, 81)], [(43, 72), (43, 79), (48, 86)],
                   [(55, 73), (57, 79), (53, 87)], [(62, 71), (62, 76), (58, 81)],
                   [(31, 60), (32, 66), (34, 70)]):
        board.line(strand, hair.shade, inside)
    for wing, tone in (([(52.6, 57), (47, 56.4), (40, 59), (35.4, 65), (33, 74), (33, 74),
                         (39.6, 71), (47, 67.4), (52.6, 62)], hair.light),
                       ([(52.6, 57), (58, 56.4), (64, 59), (68.4, 65), (70.6, 73), (70.6, 73),
                         (65, 70.6), (58, 67.4), (52.6, 62)], hair.base)):
        shape = board.fill(wing, tone)
        board.fill(shape & shifted(shape, 0, -1) & ~shifted(shape, 0, -2), hair.shade)
        board.fill(shape & ~shifted(shape, 0, -1), hair.line)


# ── Doros: a neat dark cap, combed to one side ───────────────────────────────

def _short(board: Board, look: Look, hair: Flat) -> None:
    inside = board.shape(tufts([
        ((31, 47), 0), ((26, 52), 0.1), ((21.6, 36), 0.18), ((29, 15), 0.2), ((49, 7.4), 0.16),
        ((68, 16), 0.18), ((75, 36), 0.12), ((71, 51), 0), ((68, 45), 0), ((67, 35), -0.06),
        ((61, 28), 0), ((62, 33), 0.14), ((48, 34), 0), ((49, 37), 0.16), ((33, 38), 0)]),
        hair.base, hair.line)
    _finish(board, inside, hair,
            lights=([(44, 11), (34, 14), (26, 24), (24.6, 36), (28, 36), (32, 26), (40, 18)],
                    [(48, 13), (57, 12), (65, 19), (58, 18), (50, 18)],
                    [(41, 21), (36, 28), (35, 34), (40, 33), (44, 27)]),
            shades=([(68, 18), (77, 34), (76, 54), (66, 50), (69, 36)],),
            lines=([(61, 28), (55, 22), (47, 18)], [(48, 34), (45, 28), (46, 22)],
                   [(33, 38), (32, 30), (36, 22)]))
    if look.headband:
        _headband(board, look.headband)


# ── Niko: a cloud of copper curls ────────────────────────────────────────────

_CURLS = ((29, 46), (22, 40), (18, 31), (19, 21), (26, 13), (35, 8), (45, 6), (55, 6), (64, 9),
          (72, 15), (78, 24), (79, 34), (75, 43), (69, 49), (66, 38), (60, 32), (52, 30), (44, 31),
          (37, 34), (32, 40))


def _curly(board: Board, look: Look, hair: Flat) -> None:
    inside = board.shape(tufts([(spot, 0.42 if i < 14 else 0.3) for i, spot in enumerate(_CURLS)]),
                         hair.base, hair.line)
    _finish(board, inside, hair,
            lights=([(40, 9), (30, 13), (22, 22), (21, 33), (27, 30), (32, 21), (40, 15)],
                    [(50, 10), (60, 11), (66, 16), (58, 17), (50, 15)],
                    [(43, 20), (36, 24), (34, 31), (40, 30), (45, 26)]),
            shades=([(72, 16), (82, 28), (80, 46), (66, 50), (67, 40), (70, 30)],), lines=())
    for x, y in ((29, 24), (40, 15), (53, 18), (65, 21), (47, 26), (31, 36), (70, 33), (58, 27)):
        board.line([(x + 3, y - 1), (x, y - 3), (x - 3, y), (x - 1, y + 3), (x + 1, y + 1)],
                   hair.shade, inside)
    if look.headband:
        _headband(board, look.headband)


# ── Mother: parted waves, swept up into a knot ───────────────────────────────

def _bun_behind(board: Board, look: Look, hair: Flat) -> None:
    knot = board.shape([(63, 16), (61, 8), (52, 3), (43, 4), (37, 10), (37, 18), (50, 22)],
                       hair.base, hair.line)
    board.fill([(54, 5), (45, 5.4), (39, 11), (40, 15), (46, 9)], hair.light, knot)
    board.line([(43, 16), (46, 9), (54, 8), (57, 13)], hair.line, knot)
    board.shape([(29, 40), (28, 54), (34, 62), (62, 62), (68, 54), (68, 40)], hair.shade, hair.line)


def _bun(board: Board, look: Look, hair: Flat) -> None:
    inside = board.shape(tufts([
        ((31, 53), 0.06), ((25, 43), 0.12), ((27, 25), 0.2), ((49, 13), 0.2), ((71, 25), 0.12),
        ((72.6, 43), 0.06), ((67, 53), 0), ((66.6, 41), -0.14), ((50, 25), -0.14),
        ((31.6, 41), 0)]), hair.base, hair.line)
    _finish(board, inside, hair,
            lights=([(46, 16), (35, 20), (29, 29), (27.6, 40), (31, 36), (36, 27), (45, 21)],
                    [(52, 17), (60, 19), (66, 25), (60, 23), (53, 21)]),
            shades=([(67, 24), (76, 38), (70, 55), (65, 52), (68, 38)],),
            lines=([(48, 24), (39, 29), (32, 39), (30, 49)], [(51, 24), (60, 29), (67, 39)]))
    if look.headband:
        ribbon = drawn_cloth(look.headband)
        for dy, tone in ((0, ribbon.light), (1, ribbon.base), (2, ribbon.shade)):
            board.line([(28, 27 + dy), (37, 19 + dy), (49, 16.4 + dy), (61, 19 + dy),
                        (70, 27 + dy)], tone, inside)


def _nothing(board: Board, look: Look, hair: Flat) -> None:
    """Nothing to see behind this head."""


class HairStyle(NamedTuple):
    """The two halves of a style: behind the head and over the face."""

    over: Callable[[Board, Look, Flat], None]
    behind: Callable[[Board, Look, Flat], None] = _nothing
    knot: bool = True           # whether a headband is tied at the side


HAIR = {
    "tousled": HairStyle(_tousled), "short": HairStyle(_short), "curly": HairStyle(_curly),
    "bun": HairStyle(_bun, _bun_behind, knot=False), "elder": HairStyle(_elder, _elder_behind),
}


def hair_behind(board: Board, look: Look) -> None:
    """The hair behind the head, and the ends of a headband."""
    style = HAIR[look.hair_style]
    if look.headband and style.knot:
        _knot_tails(board, look.headband)
    style.behind(board, look, drawn_hair(look.hair))


def hair_over(board: Board, look: Look) -> None:
    """The hair over the head, with whatever is worn in it."""
    HAIR[look.hair_style].over(board, look, drawn_hair(look.hair))
    if look.wreath:
        wreath(board)
