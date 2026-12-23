"""What the painter mixes for one person: the clay of the vase, dyed with the ``Look``.

The Greeks added white, gold, red, blue and purple to the clay and the black glaze. Here the
added colors come from the clothes, hair and skin of the figure on the map, laid on flat and a
little muted, so a new person gets a fitting portrait for free.
"""

from __future__ import annotations

from typing import NamedTuple

from systems.sprites.looks import Look
from systems.sprites.people_tones import hair_tones, is_white
from systems.sprites.pixel_art import Color, cached, lerp
from systems.sprites.portrait_brush import INK

CLAY = (212, 118, 66)
LINEN = (232, 220, 192)
WHITE = (240, 226, 196)                 # of the eyes
GOLD = (236, 184, 88)
LEAF, LEAF_LIGHT = (104, 124, 62), (152, 164, 88)
WOOD, WOOD_LIGHT = (134, 88, 50), (180, 130, 78)

_USUAL_SKIN = (216, 166, 120)           # a skin like this is the plain clay
_CLAY_PALE = (232, 158, 104)


class Paints(NamedTuple):
    """The colors of one person, each a single flat tone."""

    skin: Color
    muscle: Color                       # thinned glaze on skin
    hair: Color
    lock: Color                         # lines between the locks
    shine: Color                        # single lighter hairs
    hair_edge: Color                    # parts the hair from the background
    brow: Color
    cloth: Color
    crease: Color                       # small folds
    border: Color
    dots: Color                         # woven into the border
    band: Color
    band_light: Color


@cached
def paints(look: Look) -> Paints:
    """Mix the colors for a person."""
    tint = tuple(max(0, min(255, clay + own - usual))
                 for clay, own, usual in zip(CLAY, look.skin, _USUAL_SKIN))
    skin = lerp(tint, look.skin, 0.1)
    tones = hair_tones(look.hair)
    if is_white(look.hair):
        hair, lock, shine, edge = (240, 234, 220), (160, 134, 120), (206, 192, 178), INK
    else:
        hair, lock, shine = lerp(tones.mid, tones.light, 0.5), INK, tones.shine
        edge = lerp(tones.shine, CLAY, 0.5)
    cloth = lerp(look.tunic, _CLAY_PALE, 0.12)
    border = look.trim or lerp(look.tunic, (96, 40, 30), 0.6)
    band = look.headband or border
    return Paints(
        skin=skin, muscle=lerp(skin, (90, 34, 20), 0.45), hair=hair, lock=lock, shine=shine,
        hair_edge=edge, brow=hair if is_white(look.hair) else INK, cloth=cloth,
        crease=lerp(cloth, (60, 26, 26), 0.42), border=border,
        dots=lerp(cloth, INK, 0.35) if sum(border) > 380 else WHITE,
        band=band, band_light=lerp(band, (255, 226, 170), 0.35))
