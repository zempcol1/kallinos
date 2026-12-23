"""Dialogue portraits in the manner of Greek vases: 96x96 heads in profile.

The figures stand in the orange of the clay, black glaze is painted around them, and the
features are drawn into them with fine lines of the same glaze. Hair, skin and clothes have the
colors of the figure on the map, laid on flat like the added colors of the vase painters.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pygame

from systems.sprites.looks import Look
from systems.sprites.pixel_art import cached
from systems.sprites.portrait_beards import paint_beard
from systems.sprites.portrait_brush import GROUND, SHEEN, Vase
from systems.sprites.portrait_dress import paint_body, paint_earring, paint_staff
from systems.sprites.portrait_faces import paint_ear, paint_face
from systems.sprites.portrait_hair import HAIR, paint_headdress
from systems.sprites.portrait_paints import paints
from systems.sprites.portrait_profiles import MOODS, Mood, face_of

PORTRAIT_SIZE = 96
MOUTHS = 3          # closed, half open, open
LIDS = 3            # open, half closed, closed


def _glaze(vase: Vase) -> None:
    """A soft sheen on the black behind the face, in a few even steps."""
    x, y = np.mgrid[:PORTRAIT_SIZE, :PORTRAIT_SIZE] / PORTRAIT_SIZE
    shine = np.clip(1.1 - np.hypot(x - 0.82, (y - 0.3) * 0.9) * 1.5, 0, 0.7)
    steps = np.floor(shine * 5) / 5
    vase.rgb += (np.array(SHEEN) - vase.rgb) * steps[..., None]


@cached
def portrait(look: Look, mouth: int = 0, lids: int = 0, mood: str | None = None) -> pygame.Surface:
    """A person's head and shoulders; ``mouth`` 0-2 opens it, ``lids`` 0-2 closes the eye.

    ``mood`` is one of the ``MOODS`` ("laughing", "afraid", "grieving"...); without it the
    person's usual ``look.face`` shows.
    """
    vase = Vase(PORTRAIT_SIZE, GROUND)
    _glaze(vase)
    colors = paints(look)
    feeling = MOODS.get(mood or look.face, Mood())
    face = face_of(look)
    face = replace(face, tilt=face.tilt + feeling.bow)
    mouth = max(mouth, feeling.parted)

    vase.place = face.place_body
    paint_body(vase, colors, look, face.neck)
    vase.place = face.place
    paint_face(vase, look, colors, face, feeling, mouth, lids)
    if look.bearded:
        paint_beard(vase, colors, face, look.beard, mouth)
    HAIR.get(look.hair_style, HAIR["short"])(vase, colors, look)
    paint_ear(vase, colors)
    if look.woman and look.years > 11:
        paint_earring(vase)
    paint_headdress(vase, colors, look)
    if look.staff:
        vase.place = face.place_body
        paint_staff(vase, colors)
    return vase.surface()
