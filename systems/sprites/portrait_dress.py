"""Clothes for the dialogue busts, one function per ``Look.outfit``.

All of them are what Greeks made of uncut cloth: pinned at the shoulder with a bronze
fibula, falling in folds from the pin, with a border woven into the edge.
"""

from __future__ import annotations

import math

from systems.sprites.brushes import Canvas, Light, Point, spot, together
from systems.sprites.looks import Look
from systems.sprites.palette import BRONZE, LINEN, Ramp, ball_light, ramp

_FAR_PIN = (46, 55)         # on the shoulder turned away from us
_NEAR_PIN = (15, 56)
_KEY = "xx.x."              # the woven border: a key pattern as far as pixels allow


def _fan(pin: Point, count: float, lean: float = 0.0) -> Light:
    """Folds that spread from a pin; ``count`` is how many fit into a half circle."""
    def light(x: int, y: int) -> float:
        dx, dy = x + 0.5 - pin[0], y + 0.5 - pin[1]
        ridge = math.sin(math.atan2(dy, dx) * count * 2 + lean)
        return 0.5 + 0.27 * ridge * min(1.0, math.hypot(dx, dy) / 5)
    return light


def _cowl(count: float) -> Light:
    """Folds that hang in arcs between the two shoulder pins."""
    def light(x: int, y: int) -> float:
        across = (x + 0.5 - 30.5) / 15.5
        depth = y + 0.5 - (56 + 6 * (1 - across * across))
        return 0.52 + 0.2 * math.cos(depth * count + across) - 0.1 * across
    return light


def _fibula(canvas: Canvas, at: Point) -> None:
    """A round bronze pin with a glint."""
    x, y = int(at[0]), int(at[1])
    for dx, dy, color in ((0, -1, BRONZE.light), (1, -1, BRONZE.mid), (-1, 0, BRONZE.light),
                          (0, 0, BRONZE.glow), (1, 0, BRONZE.mid), (2, 0, BRONZE.dark),
                          (-1, 1, BRONZE.mid), (0, 1, BRONZE.mid), (1, 1, BRONZE.dark),
                          (2, 1, BRONZE.deep), (0, 2, BRONZE.dark), (1, 2, BRONZE.deep)):
        canvas.surf.set_at((x + dx, y + dy), color)


def _trim(look: Look) -> Ramp:
    return ramp(look.trim) if look.trim else ramp(ramp(look.tunic).dark)


def _shoulders(canvas: Canvas, skin: Ramp, build: float) -> None:
    """Bare shoulders, chest and neck; ``build`` widens or narrows the frame."""
    def wide(points: tuple[Point, ...]) -> list[Point]:
        return [(31 + (x - 31) * build, y) for x, y in points]

    body = canvas.shape(wide((
        (3, 74), (4.5, 65), (8.5, 59), (16, 55), (24, 52), (38, 52), (46, 54.5), (52, 58.5),
        (55, 65), (55.5, 74))))
    canvas.paint(body, skin, together(ball_light((24, 72), (27, 20), 0.42, 0.42),
                                     spot((34, 56), (9, 4), -0.12)))
    neck = canvas.shape(((22, 38), (23, 46), (21, 53), (27, 59), (34, 58), (38.5, 53), (37.5, 44)))
    canvas.paint(neck, skin, lambda x, y: 0.58 - 0.018 * (x - 20 - (y - 48) * 0.7))
    canvas.stroke(skin.dark, [(13, 60.5), (19, 59.5), (25, 61), (29, 63)])     # collarbones
    canvas.stroke(skin.dark, [(34, 62), (38, 59.5), (43, 58.5)])
    canvas.stroke(skin.dark, [(27, 55), (28.6, 58), (30.5, 61)])


def _chiton(canvas: Canvas, look: Look) -> None:
    cloth = ramp(look.tunic)
    drape = canvas.shape((
        (13, 55), (17, 53.5), (21, 58), (30, 63), (40, 58.5), (44.5, 53), (48, 54.5), (53, 61),
        (55, 74), (6, 74), (9, 62)))
    canvas.paint(drape, cloth, _cowl(1.05))
    canvas.ribbon(_trim(look), ((15, 56), (21, 60), (30, 63), (40, 60), (46, 55)), 2)
    _fibula(canvas, _NEAR_PIN)
    _fibula(canvas, _FAR_PIN)


def _exomis(canvas: Canvas, look: Look) -> None:
    cloth = ramp(look.tunic)
    drape = canvas.shape(((40, 51.5), (47, 53.5), (52, 57), (55, 64), (57, 76), (9, 76), (15, 66),
                   (27, 62), (36, 57)))
    canvas.paint(drape, cloth, _fan((46, 50), 4.5, 0.6))
    canvas.stroke(cloth.light, [(40, 53), (36, 58), (27, 63), (15, 67)])
    _fibula(canvas, _FAR_PIN)


def _peplos(canvas: Canvas, look: Look) -> None:
    cloth = ramp(look.tunic)
    drape = canvas.shape(((11, 56), (16, 53.5), (20, 58), (30, 64), (41, 58), (45, 53), (49, 55),
                   (53, 62), (54, 74), (6, 74), (8, 63)))
    canvas.paint(drape, cloth, _cowl(1.15))
    canvas.ribbon(_trim(look), ((14, 56), (21, 61), (30, 63.5), (40, 60.5), (47, 55)), 3, _KEY)
    _fibula(canvas, _NEAR_PIN)
    _fibula(canvas, _FAR_PIN)


def _himation(canvas: Canvas, look: Look) -> None:
    under = canvas.shape(((12, 56), (17, 54), (30, 60), (40, 56), (40, 74), (3, 74), (7, 62)))
    canvas.paint(under, LINEN, _fan(_NEAR_PIN, 5, 1.2))
    _fibula(canvas, _NEAR_PIN)
    cloth = ramp(look.tunic)
    mantle = canvas.shape(((38, 50), (47, 50.5), (55, 56), (59, 65), (60, 76), (12, 76), (17, 69),
                    (27, 65), (34, 59)))
    canvas.paint(mantle, cloth, _fan((48, 44), 5.5, 0.2))
    canvas.ribbon(_trim(look), ((38, 52), (34, 59), (27, 64), (15, 68)), 3, _KEY)


OUTFITS = {"chiton": _chiton, "exomis": _exomis, "peplos": _peplos, "himation": _himation}


def body(canvas: Canvas, look: Look, skin: Ramp, build: float) -> None:
    """Shoulders and neck, dressed in the look's outfit."""
    _shoulders(canvas, skin, build)
    OUTFITS[look.outfit](canvas, look)
