"""How a person looks: one ``Look`` drives the map sprite, the portrait and the battle pose."""

from __future__ import annotations

from dataclasses import dataclass

from systems.sprites.pixel_art import Color


@dataclass(frozen=True)
class Look:
    """Palette and accessories for one character. Must be hashable (cached).

    ``outfit`` is ``"chiton"`` (default), ``"exomis"`` (one bare shoulder), ``"peplos"``
    (a woman's long dress) or ``"himation"`` (a mantle over a long chiton).
    """

    tunic: Color
    hair: Color = (70, 48, 30)
    skin: Color = (226, 186, 146)
    belt: Color = (139, 94, 52)
    sandal: Color = (110, 74, 44)
    trim: Color | None = None          # woven hem; defaults to a darker tunic
    hair_style: str = "short"
    bearded: bool = False
    outfit: str = "chiton"
    headband: Color | None = None
    wreath: bool = False               # laurel around the head
    staff: bool = False                # a walking staff, held under a himation
    charm: bool = False
    barefoot: bool = False
    freckles: bool = False
    face: str = "plain"                # portrait expression set


PLAYER_LOOK = Look(tunic=(206, 192, 158), hair=(92, 56, 34), skin=(212, 162, 114),
                   belt=(118, 70, 42), sandal=(104, 62, 42),
                   hair_style="tousled", outfit="exomis", headband=(178, 66, 52),
                   charm=True, freckles=True, face="cheeky")
