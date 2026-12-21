"""Hair for the dialogue busts, one :class:`HairStyle` per ``Look.hair_style``.

A style is painted lock by lock (``Canvas.lock``) in three layers: ``back``
behind the head, ``front`` on top of it, and ``loose`` strands that also fall over a
headband. ``band`` is the line a headband or fillet follows on this hair.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from systems.sprites.brushes import Canvas, Point
from systems.sprites.palette import Ramp, ball_light

Painter = Callable[[Canvas, Ramp], None]


@dataclass(frozen=True)
class HairStyle:
    """How one hair style is painted, and where a headband sits on it."""

    front: Painter
    back: Painter | None = None
    loose: Painter | None = None
    band: tuple[Point, ...] = ((11, 23), (20, 21.5), (33, 19.5), (46, 20))
    band_width: int = 3
    knot: Point | None = (11, 24)          # where the band's tails hang, if they show


def _locks(canvas: Canvas, hair: Ramp, locks: tuple) -> None:
    """Paint (points, width, options) locks in order, back to front."""
    for points, width, options in locks:
        canvas.lock(hair, points, width, **options)


# ── Tousled: Kallinos, a mop that has not met a comb ─────────────────────────

def _tousled_back(canvas: Canvas, hair: Ramp) -> None:
    _locks(canvas, hair, (
        (((19, 22), (14, 29), (13, 35), (15, 41)), 8, {"base": 0.22, "shine": 0.1}),
        (((18, 20), (11, 25), (8.5, 31), (9, 37)), 7, {"base": 0.28, "shine": 0.12}),
    ))


def _tousled_front(canvas: Canvas, hair: Ramp) -> None:
    cap = canvas.shape([
        (12, 26), (11, 18), (17, 10), (29, 6.5), (39, 9), (45.5, 15), (46.5, 23), (44, 22),
        (34, 20), (22, 21), (16, 26)])
    canvas.paint(cap, hair, ball_light((27, 20), (20, 16), 0.28, 0.4))
    _locks(canvas, hair, (
        (((25, 11), (14, 15), (8, 21), (3, 29)), 8, {"base": 0.34}),
        (((27, 10), (17, 10), (8, 13), (1.5, 19)), 8, {"base": 0.42}),
        (((35, 10), (43, 12), (47.5, 18), (50, 27)), 8, {"base": 0.3, "shine": 0.22}),
        (((33, 9), (42, 8), (48.5, 11), (54, 18)), 7, {"base": 0.34}),
        (((29, 10), (21, 6), (13, 6), (6, 9.5)), 8, {"base": 0.44}),
        (((32, 10), (38, 5.5), (44, 4), (51, 6.5)), 7, {"base": 0.38}),
        (((30, 11), (25, 5), (19, 2.5), (13, 2)), 7, {"base": 0.46}),
        (((32, 11), (34, 5), (39, 2), (43, 1.5)), 6, {"base": 0.4}),
        (((30, 11), (29, 5), (31, 2.5), (33, 0.5)), 6, {"base": 0.46}),
        (((28, 10), (18, 14), (15, 19), (14, 26)), 8, {"base": 0.42}),
        (((30, 9), (24, 14), (21, 18), (21, 22)), 8, {"base": 0.46}),
        (((33, 9), (40, 13), (43, 17), (44, 21)), 8, {"base": 0.36}),
        (((31, 9), (32, 14), (32, 17), (33, 21)), 8, {"base": 0.44}),
    ))


def _tousled_loose(canvas: Canvas, hair: Ramp) -> None:
    _locks(canvas, hair, (
        (((24, 14), (19, 18), (17.5, 22), (19, 28)), 4.6, {"base": 0.44, "band": 0.2}),
        (((29, 13), (28, 18), (29, 22), (32, 26.5)), 4.4, {"base": 0.46, "band": 0.25}),
        (((43, 14), (46, 20), (46.8, 25), (45.6, 31)), 4, {"base": 0.3, "shine": 0.2}),
    ))


# ── Short: Doros, combed neatly from a side parting ──────────────────────────

def _short_back(canvas: Canvas, hair: Ramp) -> None:
    _locks(canvas, hair, (
        (((20, 22), (13.5, 28), (12.5, 34), (15, 41)), 8, {"base": 0.22, "shine": 0.1}),
    ))


def _short_front(canvas: Canvas, hair: Ramp) -> None:
    cap = canvas.shape([
        (12, 34), (10, 22), (14, 12), (24, 6), (35, 5.5), (44, 11), (47.5, 20), (47, 28),
        (44.5, 24), (41, 17), (30, 18), (20, 22), (16, 30)])
    canvas.paint(cap, hair, ball_light((26, 20), (21, 17), 0.3, 0.42))
    _locks(canvas, hair, (
        (((36, 7), (43, 9), (47, 17), (47, 29)), 8, {"base": 0.3, "shine": 0.26}),
        (((34, 6.5), (22, 6), (13, 13), (10.5, 25)), 9, {"base": 0.38, "band": 0.42}),
        (((35, 7), (25, 9), (16, 16), (13, 31)), 9, {"base": 0.4, "band": 0.4}),
        (((36, 8), (28, 11), (20, 17), (17, 26)), 9, {"base": 0.42, "band": 0.36}),
        (((37, 8), (33, 13), (26, 18), (20.5, 23.5)), 9, {"base": 0.42, "band": 0.4}),
        (((37, 8), (38, 14), (34, 19), (27.5, 22.5)), 8, {"base": 0.4, "band": 0.45}),
        (((38, 8), (43, 12), (45, 18), (44.5, 25)), 6, {"base": 0.34, "shine": 0.28}),
    ))
    canvas.stroke(hair.deep, [(37, 5), (37.5, 9), (39.5, 14)])


# ── Curly: Niko, a storm of curls ────────────────────────────────────────────

def _curl(canvas: Canvas, hair: Ramp, center: Point, radius: float, turn: float,
          base: float) -> None:
    """A ringlet: a lock wound once around ``center``, starting at the angle ``turn``."""
    points = []
    for i in range(7):
        angle = turn + i * 0.95
        r = radius * (1 - 0.1 * i)
        points.append((center[0] + math.cos(angle) * r, center[1] + math.sin(angle) * r * 0.9))
    canvas.lock(hair, points, radius * 1.15, base=base, shine=0.34, band=0.3, tip=0.3)


_CURLS_BACK = ((14, 28, 5), (12, 33, 4.6), (14, 38, 3.6), (48.5, 27, 3.6))
_CURLS = (  # x, y, radius: from the back of the mop to the front
    (17, 9, 4.4), (24, 6.6, 4.4), (32, 6, 4.4), (40, 7.4, 4.4), (46, 11, 4.4), (11, 14, 4.6),
    (50, 16.5, 4), (8, 20.5, 4.6), (50, 22.5, 3.6), (20, 12, 4.8), (29, 10, 4.8), (38, 11, 4.8),
    (45, 15, 4.4), (14, 17, 4.8), (9.5, 26, 4.4), (24, 15, 4.8), (33, 14.5, 4.8), (41, 17, 4.2),
    (18, 21, 4.6), (13, 28, 3.8), (28, 19.5, 4.2), (36, 19.5, 3.8), (46.5, 22, 3.4),
    (22, 25, 3), (43, 22.5, 2.6),
)


def _curly_back(canvas: Canvas, hair: Ramp) -> None:
    for i, (x, y, r) in enumerate(_CURLS_BACK):
        _curl(canvas, hair, (x, y), r, i * 2.4, 0.22)


def _curly_front(canvas: Canvas, hair: Ramp) -> None:
    mass = canvas.shape([(9, 26), (9, 14), (17, 6), (30, 4), (43, 7), (50, 16), (49, 24), (42, 21),
                  (32, 20), (22, 22), (15, 29)])
    canvas.paint(mass, hair, lambda x, y: 0.1)
    overall = ball_light((28, 17), (24, 18), 0.3, 0.3)
    for i, (x, y, r) in enumerate(_CURLS):
        _curl(canvas, hair, (x, y), r, i * 2.4, overall(int(x), int(y)))


# ── Bun: Mother, parted in the middle, pinned up at the back ─────────────────

def _bun_back(canvas: Canvas, hair: Ramp) -> None:
    knot = canvas.shape([
        (3, 19), (5, 11), (12, 8), (19, 11), (21, 19), (18, 27), (10, 29), (4.5, 26)])
    canvas.paint(knot, hair, ball_light((12, 18.5), (10, 11), 0.36, 0.5))
    _locks(canvas, hair, (
        (((18, 14), (10, 10), (5, 16), (6, 24)), 5, {"base": 0.44}),
        (((19, 19), (12, 15), (8, 20), (10, 27)), 5, {"base": 0.42}),
        (((20, 22), (13, 31), (14, 38), (18, 43)), 9, {"base": 0.22, "shine": 0.1}),
    ))


def _bun_front(canvas: Canvas, hair: Ramp) -> None:
    cap = canvas.shape([
        (13, 33), (12, 22), (16, 12), (25, 7), (36, 6.5), (43.5, 11), (47, 20), (46.5, 31),
        (44.5, 27), (42, 19), (37.5, 14), (30, 17), (23, 23), (19, 32)])
    canvas.paint(cap, hair, ball_light((27, 20), (20, 18), 0.32, 0.42))
    _locks(canvas, hair, (
        (((37, 8), (28, 6), (18, 10), (12, 19)), 8, {"base": 0.42, "band": 0.45}),
        (((37, 9), (27, 10), (18, 16), (12, 25)), 8, {"base": 0.42, "band": 0.45}),
        (((37, 11), (29, 14), (21, 21), (13, 31)), 8, {"base": 0.42, "band": 0.42}),
        (((37, 13), (31, 16), (24, 23), (17, 34)), 6, {"base": 0.4, "band": 0.36}),
        (((38, 8), (44, 11), (47, 19), (47, 31)), 6, {"base": 0.32, "shine": 0.26}),
        (((38, 11), (42, 15), (45, 21), (46, 30)), 5, {"base": 0.34, "shine": 0.28}),
    ))
    canvas.stroke(hair.deep, [(37, 6), (37.5, 10), (37.5, 14)])


def _bun_loose(canvas: Canvas, hair: Ramp) -> None:
    _locks(canvas, hair, (
        (((21, 28), (19, 34), (20.5, 39), (19, 45)), 3, {"base": 0.44, "band": 0.4}),
        (((46, 26), (47, 31), (45.5, 36), (46.5, 40)), 2.4, {"base": 0.36}),
    ))


# ── Elder: Theron, bald on top, long white hair around ───────────────────────

def _elder_back(canvas: Canvas, hair: Ramp) -> None:
    _locks(canvas, hair, (
        (((17, 24), (12, 32), (12, 40), (16, 48)), 9, {"base": 0.24, "shine": 0.14}),
        (((15, 23), (9.5, 30), (9.5, 37), (12.5, 45)), 6, {"base": 0.32, "shine": 0.2}),
        (((45, 24), (48.5, 30), (48.5, 38), (46, 44)), 5, {"base": 0.24, "shine": 0.1}),
    ))


def _elder_front(canvas: Canvas, hair: Ramp) -> None:
    _locks(canvas, hair, (
        (((17, 18), (11.5, 23), (10, 30), (12, 38)), 6, {"base": 0.48}),
        (((18, 19), (14, 25), (13, 31), (15.5, 38)), 5.4, {"base": 0.52, "band": 0.3}),
        (((19, 21), (18, 26), (17, 31), (18.5, 36)), 4, {"base": 0.5, "band": 0.3}),
        (((45, 21), (47, 26), (47, 31), (46, 36)), 3.4, {"base": 0.4}),
    ))


HAIR = {
    "tousled": HairStyle(_tousled_front, _tousled_back, _tousled_loose),
    "short": HairStyle(_short_front, _short_back),
    "curly": HairStyle(_curly_front, _curly_back),
    "bun": HairStyle(_bun_front, _bun_back, _bun_loose, band_width=2, knot=None,
                     band=((11, 21), (18, 14), (28, 9.5), (40, 9), (47, 17))),
    "elder": HairStyle(_elder_front, _elder_back, band=((11, 23), (20, 18.5), (32, 16), (46, 19)),
                       band_width=3, knot=(12, 24)),
}


# ── Beard ────────────────────────────────────────────────────────────────────

def beard(canvas: Canvas, hair: Ramp) -> None:
    """A full beard in waves, down to the chest. The mustache comes later, over the mouth."""
    mass = canvas.shape([(18, 36), (22, 42), (27, 43), (33, 41.5), (40, 42), (44, 38), (45.5, 40),
                  (44.5, 48), (41, 55), (35, 61), (30, 58), (22, 50), (18.5, 43)])
    canvas.paint(mass, hair, ball_light((30, 47), (15, 14), 0.4, 0.4))
    _locks(canvas, hair, (
        (((19, 37), (20, 45), (24, 51), (28, 58)), 6, {"base": 0.46}),
        (((44, 38), (44.5, 45), (41, 51), (38, 57)), 5, {"base": 0.32}),
        (((24, 43), (25, 49), (29, 55), (32, 61)), 6, {"base": 0.5}),
        (((40, 43), (40, 49), (37, 55), (35, 61)), 6, {"base": 0.38}),
        (((30, 46), (31, 52), (34, 57), (33.5, 63)), 6, {"base": 0.5}),
    ))


def mustache(canvas: Canvas, hair: Ramp) -> None:
    """Two locks from under the nose, left and right of the mouth."""
    _locks(canvas, hair, (
        (((35, 40.5), (30, 41), (26, 43.5), (23.5, 48)), 4, {"base": 0.6, "band": 0.4}),
        (((35.5, 40.5), (39, 41), (41, 43.5), (42.5, 47)), 3.6, {"base": 0.46}),
    ))


def knot_tails(canvas: Canvas, cloth: Ramp, at: Point) -> None:
    """The knot of a headband behind the ear and its two hanging ends."""
    x, y = at
    canvas.lock(cloth, ((x, y), (x - 4, y + 4), (x - 5, y + 11)), 4, tip=0.7, shine=0.2)
    canvas.lock(cloth, ((x, y), (x - 1, y + 6), (x - 0.5, y + 13)), 4, base=0.5, tip=0.7, shine=0.2)
    knot = canvas.shape([(x - 2, y - 1.5), (x + 1.5, y - 1.5), (x + 1.5, y + 2), (x - 2, y + 2)])
    canvas.paint(knot, cloth, ball_light((x, y + 0.5), (3, 3), 0.4, 0.5))
