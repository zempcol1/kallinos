"""Hair of the portraits: overlapping locks laid like roof tiles, never single strands.

A style has two halves: what is seen behind head and neck, and what lies over the face.
The lowest locks come first: ``dim`` ones on the shaded side, ``lit`` ones where the sun
gets to them, with tips it has bleached. A few thin wisps break the outline.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

from systems.sprites.looks import Look
from systems.sprites.people_tones import Hair, cloth_tones, hair_tones
from systems.sprites.pixel_art import Color
from systems.sprites.planes import Board, LockTones

_WIDTHS = (5, 9, 8, 5, 1)           # of a common lock, from its root to its tip
_SLIM = (4, 7, 6, 4, 1)
_THICK = (6, 12, 11, 7, 1)


class _Tones(NamedTuple):
    """The locks one head of hair is made of, by the light they get."""

    dim: LockTones
    mid: LockTones
    lit: LockTones
    fair: LockTones             # lit, with a sun-bleached tip
    bleached: LockTones         # the same, brighter


def _tones(hair: Hair) -> _Tones:
    lit = LockTones(hair.gap, hair.dark, hair.mid, hair.light, hair.shine)
    return _Tones(LockTones(hair.gap, hair.gap, hair.dark, hair.mid), lit._replace(shine=None),
                  lit, lit._replace(tip=hair.shine), lit._replace(tip=hair.tip))


# ── Kallinos: a soft mop of tousled curls, pushed up by the headband ─────────

def _tousled_behind(board: Board, look: Look, hair: Hair) -> None:
    dim = _tones(hair).dim
    board.fill([(28, 36), (23, 44), (22, 51), (26, 58), (33, 61), (40, 62), (44, 44), (38, 32)],
               hair.gap)
    board.lock([(33, 44), (32, 51), (33, 57), (29, 62)], _WIDTHS, dim)
    board.lock([(29, 42), (25, 47), (25, 53), (20, 57)], _WIDTHS, dim)


def _tousled_over(board: Board, look: Look, hair: Hair) -> None:
    tones = _tones(hair)
    for wisp in ([(28, 14), (23, 12), (19, 13)], [(44, 10), (40, 6), (35, 5.4)],
                 [(62, 13), (67, 11), (71, 12.6)], [(24, 34), (19, 37), (16.6, 42)],
                 [(69, 24), (72, 27), (72, 31)]):
        board.line(wisp, hair.mid)
    board.fill([(32, 42), (26, 42), (22, 34), (22, 24), (30, 14), (41, 9.4), (52, 9.4),
                (62, 12), (69, 19), (70, 26), (68, 30), (60, 27), (48, 28), (37, 34)], hair.gap)
    # The outer locks: their tips make the outline of the head
    board.lock([(32, 34), (27, 37), (23, 42), (24, 48)], _SLIM, tones.dim)
    board.lock([(58, 19), (65, 18), (70, 22), (71, 29)], _WIDTHS, tones.dim)
    board.lock([(32, 29), (25, 32), (20, 37), (19, 43)], _WIDTHS, tones.mid)
    board.lock([(32, 24), (24, 26), (19, 31), (16, 36)], _WIDTHS, tones.mid)
    board.lock([(35, 20), (27, 19), (21, 23), (17, 29)], _WIDTHS, tones.lit)
    board.lock([(39, 17), (31, 14), (24, 16), (19, 21)], _WIDTHS, tones.lit)
    board.lock([(44, 15), (37, 10), (29, 10), (23, 14)], _WIDTHS, tones.fair)
    board.lock([(58, 18), (63, 13.4), (68, 15), (72, 20)], _WIDTHS, tones.mid)
    board.lock([(53, 16), (57, 10.6), (62, 10), (67, 13)], _WIDTHS, tones.mid)
    board.lock([(52, 16), (49, 9.6), (43, 7.4), (36, 9)], _WIDTHS, tones.lit)
    # The fringe, pushed up by the band
    board.lock([(58, 18), (65, 20), (68, 24), (67, 30)], _WIDTHS, tones.mid)
    board.lock([(52, 19), (56, 22), (57, 26), (54, 30)], _WIDTHS, tones.mid)
    board.lock([(46, 20), (49, 24), (48, 28), (43, 31)], _WIDTHS, tones.lit)
    board.lock([(42, 20), (43, 25), (41, 29), (35, 33)], _WIDTHS, tones.lit)
    if look.headband:
        _headband(board, look.headband)
    # A few locks fall over it, the rest hides their roots
    board.lock([(41, 19), (35, 21), (32, 26), (33, 31), (37, 34)], (5, 9, 9, 6, 1), tones.lit)
    board.lock([(37, 21), (31, 23), (27, 28), (25, 34)], _WIDTHS, tones.lit)
    board.lock([(38, 23), (32, 29), (32, 38), (27, 45)], (4, 8, 8, 5, 1), tones.fair)
    board.lock([(52, 17), (58, 15.6), (64, 18), (67, 24)], _WIDTHS, tones.mid)
    board.lock([(53, 18), (59, 21), (61, 28), (57, 35)], (5, 9, 8, 5, 1), tones.bleached)
    board.lock([(48, 19), (42, 15), (35, 15.6), (29, 20)], _WIDTHS, tones.lit)
    board.lock([(50, 17), (45, 12.6), (38, 12), (32, 15)], _SLIM, tones.lit)
    board.lock([(46, 17), (51, 19), (53, 23), (49, 28)], (5, 9, 8, 5, 1), tones.lit)
    for wisp in ([(55, 27), (54, 33), (50, 36)], [(37, 32), (37, 38), (34, 42)]):
        board.line(wisp, hair.dark)


def _headband(board: Board, color: Color) -> None:
    """A strip of cloth across the forehead."""
    cloth = cloth_tones(color)
    band = board.fill([(31, 43), (37, 34), (50, 27.4), (62, 27), (68, 30), (68.6, 34.6),
                       (62, 32), (50, 32.6), (40, 37.6), (33.6, 46)], cloth.mid)
    board.fill([(31, 43), (37, 34), (50, 27.4), (60, 27.2), (50, 30.2), (40, 35), (33, 44)],
               cloth.light, band)
    board.fill([(41, 32.4), (49, 29), (49, 30), (42, 33.6)], cloth.glow, band)
    board.line([(33.4, 45), (40, 37), (50, 32), (62, 31.4), (68, 33.6)], cloth.deep, band)


def _knot_tails(board: Board, color: Color) -> None:
    """The loose ends of the headband, behind the head."""
    cloth = cloth_tones(color)
    board.fill(board.strand([(27, 39.4), (19, 41.6), (13.6, 48), (6.4, 50.4)], [4, 6, 7, 1]),
               cloth.dark)
    board.fill(board.strand([(26, 38.4), (19, 40), (13, 46), (7.4, 49.4)], [1, 2.6, 2.6, 1]),
               cloth.light)
    board.fill(board.strand([(27, 40.4), (20.6, 46.6), (18.6, 54.6), (12.6, 61)], [4, 6, 6, 1]),
               cloth.deep)
    board.fill(board.strand([(26, 40.4), (19.6, 46), (17.4, 53.4)], [1, 2.4, 1]), cloth.dark)


# ── Doros: thick dark hair, combed to one side ───────────────────────────────

def _short_behind(board: Board, look: Look, hair: Hair) -> None:
    board.fill([(27, 34), (25, 46), (28, 56), (36, 60), (42, 44), (38, 32)], hair.gap)


def _short_over(board: Board, look: Look, hair: Hair) -> None:
    tones = _tones(hair)
    board.fill([(33, 47), (28, 45), (23, 34), (24, 22), (32, 13), (44, 9), (56, 10), (66, 17),
                (69, 27), (68, 35), (62, 29), (50, 28), (40, 32), (36, 40)], hair.dark)
    board.lock([(42, 14), (31, 17), (26, 27), (27, 38), (31, 48)], (8, 14, 13, 10, 2), tones.lit)
    board.lock([(62, 16), (69, 22), (69, 30), (67, 38)], (6, 9, 8, 4, 1), tones.dim)
    board.lock([(46, 13), (36, 19), (33, 28), (34, 40)], (8, 12, 11, 7, 1), tones.lit)
    board.lock([(44, 13), (56, 11), (66, 18), (70, 29)], (8, 13, 12, 7, 1), tones.mid)
    board.lock([(42, 14), (52, 17), (61, 23), (67, 33)], (8, 13, 11, 6, 1), tones.lit)
    board.lock([(43, 13), (47, 20), (54, 26), (62, 32)], (7, 12, 10, 5, 1), tones.lit)
    board.lock([(43, 13), (41, 21), (44, 28), (51, 33)], (7, 11, 9, 5, 1), tones.lit)
    if look.headband:
        _headband(board, look.headband)


# ── Niko: a wild head of copper curls ────────────────────────────────────────

_CURLS_DIM = ((66, 34), (72, 26), (71, 17), (25, 46), (21, 38), (30, 50))
_CURLS_MID = ((64, 11), (55, 7), (18, 29), (62, 26), (68, 21), (26, 40))
_CURLS_LIT = ((20, 20), (27, 12), (36, 7), (46, 6), (24, 31), (30, 23), (58, 17), (52, 24),
              (44, 27), (35, 32), (38, 16), (48, 15), (29, 38), (41, 22))


def _curl(board: Board, x: float, y: float, tones: LockTones) -> None:
    """One round curl, its tip rolled in."""
    board.lock([(x + 3, y - 4), (x - 3, y - 3), (x - 4, y + 3), (x + 1, y + 5), (x + 3, y + 1)],
               (5, 7, 7, 5, 1), tones, parted=False)


def _curly_behind(board: Board, look: Look, hair: Hair) -> None:
    dim = _tones(hair).dim
    board.fill([(26, 34), (19, 42), (21, 52), (28, 58), (38, 58), (42, 44)], hair.gap)
    for x, y in ((34, 54), (28, 55), (22, 49)):
        _curl(board, x, y, dim)


def _curly_over(board: Board, look: Look, hair: Hair) -> None:
    tones = _tones(hair)
    board.fill([(33, 44), (24, 48), (18, 36), (17, 22), (26, 10), (40, 4), (56, 5), (69, 13),
                (74, 26), (68, 34), (58, 27), (46, 29), (38, 35)], hair.dark)
    for spots, tone in ((_CURLS_DIM, tones.dim), (_CURLS_MID, tones.mid), (_CURLS_LIT, tones.lit)):
        for x, y in spots:
            _curl(board, x, y, tone)
    if look.headband:
        _headband(board, look.headband)


# ── Mother: parted waves, swept up into a knot ───────────────────────────────

def _bun_behind(board: Board, look: Look, hair: Hair) -> None:
    tones = _tones(hair)
    board.fill([(30, 32), (27, 44), (30, 54), (38, 56), (44, 40)], hair.gap)
    board.fill([(28, 20), (18, 18), (11, 24), (11, 33), (18, 39), (28, 36)], hair.dark)
    board.lock([(27, 22), (18, 20), (12, 27), (16, 36), (25, 36)], (6, 9, 9, 7, 2), tones.lit)
    board.lock([(27, 27), (20, 26), (18, 31), (24, 33)], (4, 6, 5, 1), tones.mid)


def _bun_over(board: Board, look: Look, hair: Hair) -> None:
    tones = _tones(hair)
    board.fill([(34, 48), (28, 42), (25, 30), (29, 18), (40, 11), (54, 10), (65, 16), (69, 28),
                (69, 42), (66, 36), (62, 28), (55, 24), (46, 28), (39, 36), (37, 44)], hair.dark)
    board.lock([(56, 14), (66, 19), (69, 29), (68, 44)], (8, 9, 7, 5, 1), tones.dim)
    board.lock([(54, 13), (61, 18), (66, 25), (67, 35)], (7, 9, 7, 4, 1), tones.mid)
    board.lock([(54, 12), (42, 12), (31, 18), (25, 28)], (6, 12, 12, 9, 3), tones.lit)
    board.lock([(54, 15), (43, 18), (33, 25), (27, 34)], (5, 12, 12, 9, 3), tones.lit)
    board.lock([(54, 18), (45, 23), (37, 31), (30, 41)], (4, 11, 11, 8, 2), tones.lit)
    board.lock([(39, 34), (36, 42), (38, 50), (35, 56)], (4, 5, 4, 3, 1), tones.mid, parted=False)
    if look.headband:
        ribbon = cloth_tones(look.headband)
        for dy, tone in ((0, ribbon.light), (1, ribbon.mid), (2, ribbon.deep)):
            board.line([(30, 36 + dy), (32, 25 + dy), (39, 16 + dy), (50, 11 + dy)], tone)


# ── Theron: a bald crown, white hair behind the ears, a long beard ───────────

def _elder_behind(board: Board, look: Look, hair: Hair) -> None:
    pass


def _elder_over(board: Board, look: Look, hair: Hair) -> None:
    pass


class HairStyle(NamedTuple):
    """The two halves of a style: behind the head and over the face."""

    behind: Callable[[Board, Look, Hair], None]
    over: Callable[[Board, Look, Hair], None]
    knot: bool = True           # whether a headband is tied behind the head


HAIR = {
    "tousled": HairStyle(_tousled_behind, _tousled_over),
    "short": HairStyle(_short_behind, _short_over),
    "curly": HairStyle(_curly_behind, _curly_over),
    "bun": HairStyle(_bun_behind, _bun_over, knot=False),
    "elder": HairStyle(_elder_behind, _elder_over),
}


def hair_behind(board: Board, look: Look) -> None:
    """The hair behind head and neck, and the ends of a headband."""
    style = HAIR[look.hair_style]
    style.behind(board, look, hair_tones(look.hair))
    if look.headband and style.knot:
        _knot_tails(board, look.headband)


def hair_over(board: Board, look: Look) -> None:
    """The hair over head and forehead, with the headband."""
    HAIR[look.hair_style].over(board, look, hair_tones(look.hair))
