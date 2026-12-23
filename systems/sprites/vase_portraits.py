"""Dialogue portraits in the manner of red-figure vases: 96x96 heads in profile.

The figures stand in the orange of the clay, black glaze is painted around them, and the
features are drawn into them with fine lines of the same glaze.
"""

from __future__ import annotations

import numpy as np
import pygame

from systems.sprites.looks import Look
from systems.sprites.pixel_art import cached
from systems.sprites.vase_brush import GROUND, SHEEN, Vase
from systems.sprites.vase_dress import paint_body, paint_charm, paint_earring
from systems.sprites.vase_faces import face_of, paint_ear, paint_face
from systems.sprites.vase_hair import HAIR, paint_beard, paint_headdress

PORTRAIT_SIZE = 96


def _glaze(vase: Vase) -> None:
    """A soft sheen on the black behind the face, in a few even steps."""
    x, y = np.mgrid[:PORTRAIT_SIZE, :PORTRAIT_SIZE] / PORTRAIT_SIZE
    shine = np.clip(1.1 - np.hypot(x - 0.82, (y - 0.3) * 0.9) * 1.5, 0, 0.7)
    steps = np.floor(shine * 5) / 5
    vase.rgb += (np.array(SHEEN) - vase.rgb) * steps[..., None]


@cached
def vase_portrait(look: Look, mouth: int = 0, lids: int = 0) -> pygame.Surface:
    """A person's head and shoulders; ``mouth`` 0-2 opens it, ``lids`` 0-2 closes the eye."""
    vase = Vase(PORTRAIT_SIZE, GROUND)
    _glaze(vase)
    face = face_of(look)
    vase.place = lambda point: (46 + (point[0] - 46) * face.build, point[1])
    paint_body(vase, look)
    if look.charm:
        paint_charm(vase)
    vase.place = face.place
    paint_face(vase, look, face, mouth, lids)
    if look.bearded:
        paint_beard(vase, look, mouth)
    HAIR.get(look.hair_style, HAIR["short"])(vase, look)
    paint_ear(vase)
    if look.outfit == "peplos":
        paint_earring(vase)
    paint_headdress(vase, look)
    return vase.surface()
