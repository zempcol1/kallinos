"""The beards of the portraits: one body of hair from ear to chin, and a moustache over it."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from systems.sprites.portrait_brush import INK, Points, Vase, curve
from systems.sprites.portrait_faces import chin_drop, paint_gap, sunk
from systems.sprites.portrait_hair import Lock, curls, hair_mass
from systems.sprites.portrait_paints import Paints
from systems.sprites.portrait_profiles import Face


def _hung(vase: Vase, colors: Paints, down: float, outline: Points,
          locks: Sequence[Lock]) -> None:
    hair_mass(vase, colors, curve(sunk(outline, down)), [(sunk(p, down), w) for p, w in locks])


_CHEEK = ((44, 46), (48, 53), (54, 57.6), (60, 59.4), (66, 59), (69.4, 60.6), (71, 62.6),
          (71.6, 68), (66, 75), (54, 73), (46, 64), (43, 54), (44, 46))


def _full(vase: Vase, colors: Paints, down: float) -> None:
    """Long waves that end in separate tips."""
    _hung(vase, colors, down, _CHEEK, (
        (((45, 47), (45.6, 55), (44, 63), (46.6, 70)), (4, 8, 7, 0.8)),
        (((49, 55), (51, 62), (48.8, 71), (51.6, 78)), (5, 9, 8, 0.8)),
        (((54, 59), (57, 66), (54.6, 76), (58, 84)), (6, 9, 8, 0.8)),
        (((59, 61), (62.6, 68), (60.6, 78), (64.6, 87)), (6, 9, 8, 0.8)),
        (((64, 62), (68, 69), (66.6, 77), (71, 84)), (5, 8, 7.4, 0.8)),
        (((67.6, 62.6), (71, 67), (71, 73), (75.4, 78)), (3, 6, 6, 0.8)),
    ))


def _long(vase: Vase, colors: Paints, down: float) -> None:
    """Combed straight down to a point on the chest."""
    outline = ((43.6, 47), (47, 54), (53, 59.4), (60, 61), (66.4, 60), (69.8, 61.4), (71.4, 65),
               (72.4, 72), (71.4, 80), (68.6, 88), (65.4, 95), (63, 97), (60, 93), (55, 85),
               (49.4, 75), (45, 64), (42.8, 54), (43.6, 47))
    beard = hair_mass(vase, colors, curve(sunk(outline, down)))
    for i in range(7):
        k = i / 6
        strand = [(47 + 22 * k, 54.6 + 9 * k ** 0.5), (50 + 20 * k, 68 + 3 * k),
                  (56 + 13.4 * k, 80 + 2 * k), (61.4 + 4 * k, 92)]
        vase.hair_line(curve(sunk(strand, down)), colors.shine if i % 2 else colors.lock, beard)


def _curly(vase: Vase, colors: Paints, down: float) -> None:
    """Short curls all along the jaw."""
    rows = (((44.6, 50), (47, 56), (51.4, 60.6), (57, 63), (62.8, 64), (68, 65)),
            ((44.4, 57.6), (47.6, 63.6), (52.6, 68), (58.6, 70.6), (64.6, 71.4), (69.6, 70.4)),
            ((55.6, 73.6), (61.6, 76), (67, 75.4)))
    curls(vase, colors, [sunk(row, down) for row in rows], 3.7,
          sunk(((44, 48), (52, 60), (68, 63), (69, 71), (56, 72), (46, 62)), down))


def _short(vase: Vase, colors: Paints, down: float) -> None:
    """Trimmed close to the jaw."""
    outline = ((44, 47), (46.6, 54), (52, 59), (59, 62), (65, 61.6), (69, 61.6), (71, 65),
               (71.4, 70), (69, 74), (63.6, 75.6), (56, 73.6), (48.6, 69), (43.8, 62), (42.6, 54),
               (44, 47))
    beard = hair_mass(vase, colors, curve(sunk(outline, down)))
    for i in range(8):
        x, y = 47 + 3 * i, 58.4 + 7 * (i / 7) ** 0.6
        vase.hair_line(sunk([(x, y), (x + 0.6, y + 2.6), (x + 2.2, y + 5)], down),
                       colors.shine if i % 2 else colors.lock, beard)


_Moustache = tuple[Points, Sequence[float]]
_DROOPING = ((72.4, 56), (68, 56.4), (63.4, 58.8), (60.4, 63.4), (57, 67))
BEARDS: dict[str, tuple[Callable[[Vase, Paints, float], None], _Moustache]] = {
    "full": (_full, (_DROOPING, (1.2, 3, 3.4, 2.6, 0.6))),
    "long": (_long, (((72.2, 56), (68.4, 56.6), (65, 60.4), (63.8, 66.6), (64.6, 72)),
                     (1.4, 3, 3, 2.4, 0.6))),
    "curly": (_curly, (((72.6, 55.4), (68.6, 55), (64, 56.4), (60.4, 59.4), (57.6, 58.6)),
                       (1.8, 4.4, 4.4, 3, 0.8))),
    "short": (_short, (((72, 56), (68, 56.2), (64, 58), (61.4, 61.4)), (1, 2.2, 2.2, 1))),
}


def paint_beard(vase: Vase, colors: Paints, face: Face, cut: str, mouth: int) -> None:
    """A beard in one of the ``BEARDS``; between it and the moustache lies the lower lip."""
    lay, (way, widths) = BEARDS.get(cut, BEARDS["full"])
    lay(vase, colors, chin_drop(mouth))
    x, y = face.upper_lip[-1]
    gap = max(1, mouth * 1.4)
    paint_gap(vase, (x, y), gap)
    vase.line([(x - 2.8, y + gap + 1), (x + 1.2, y + gap + 1)], 2.4, INK)
    vase.line([(x - 2.4, y + gap + 0.7), (x + 1.2, y + gap + 0.5)], 1.7, colors.skin)
    moustache = curve(way)
    vase.line(moustache, [width + 1.8 for width in widths], INK)
    vase.line(moustache, widths, colors.hair)
    vase.hair_line(moustache[8:-8], colors.shine)
