"""How a person looks: one ``Look`` drives the map sprite, the portrait and the battle pose."""

from __future__ import annotations

from dataclasses import dataclass

from systems.sprites.pixel_art import Color

_WOMENS_HAIR = ("bun", "knot", "braid", "kerchief")
_BOYS_AGE = {"curly": 12, "tousled": 15}
_GROWN_UP, _CHILD = 18, 13
_GROWTH = 0.06          # how much of an adult's height every year up to then adds...
_CHILDS_GROWTH = 0.025  # ...and every year of a child: the last ones do the most


@dataclass(frozen=True)
class Look:
    """Palette and accessories for one character. Must be hashable (cached).

    ``outfit`` is ``"chiton"`` (default), ``"exomis"`` (one bare shoulder), ``"peplos"``
    (a woman's long dress) or ``"himation"`` (a mantle over a long chiton). ``age``, ``nose``,
    ``beard`` and ``mark`` make a face its own; without an age, hair and dress tell it.
    """

    tunic: Color
    hair: Color = (70, 48, 30)
    skin: Color = (226, 186, 146)
    belt: Color = (139, 94, 52)
    sandal: Color = (110, 74, 44)
    trim: Color | None = None          # woven hem; defaults to a darker tunic
    hair_style: str = "short"
    age: int | None = None             # in years: the profile, wrinkles, first grey hairs
    nose: str = ""                     # one of the portrait's NOSES instead of the usual one
    bearded: bool = False
    beard: str = "full"                # its cut: "full", "long", "curly" or "short"
    outfit: str = "chiton"
    headband: Color | None = None
    wreath: bool = False               # laurel around the head
    staff: bool = False                # a walking staff, held under a himation
    charm: bool = False
    barefoot: bool = False
    freckles: bool = False
    mark: str = ""                     # "clay" on the cheek, a "scar" or a "mole"
    burly: bool = False                # broad in the shoulders
    carries: str = ""                  # on the head: a "hydria" for water
    face: str = ""                     # the mood it usually shows, one of the portrait's MOODS

    @property
    def woman(self) -> bool:
        return self.outfit == "peplos" or self.hair_style in _WOMENS_HAIR

    @property
    def years(self) -> int:
        """The age, guessed from hair, beard and dress if it is not given."""
        if self.age is not None:
            return self.age
        if self.hair_style == "elder":
            return 72
        return 35 if self.bearded else 28 if self.woman else _BOYS_AGE.get(self.hair_style, 19)

    @property
    def stature(self) -> float:
        """How tall the body is, as a share of a grown-up's."""
        return (1 - _GROWTH * max(0, _GROWN_UP - max(self.years, _CHILD))
                - _CHILDS_GROWTH * max(0, _CHILD - self.years))

    @property
    def greying(self) -> float:
        """How much grey runs through the hair, 0 to 1."""
        return min(1.0, max(0.0, (self.years - 36) / 16))


PLAYER_LOOK = Look(tunic=(206, 192, 158), hair=(92, 56, 34), skin=(212, 162, 114),
                   belt=(118, 70, 42),
                   hair_style="tousled", outfit="exomis", headband=(178, 66, 52),
                   charm=True, barefoot=True, freckles=True)
