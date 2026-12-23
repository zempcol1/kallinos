"""Dialogue portraits: 96×96 busts in three-quarter view, on the canvas' own pixel grid.

They are drawn with flat planes (``planes.Board``) from the back to the front: the hair behind
the neck, the body (``portrait_dress``), the face of the person (``portrait_faces``) and the
hair over it (``portrait_hair``). ``mouth`` and ``lids`` open the mouth and close the eyes in
three steps; nothing else moves.
"""

from __future__ import annotations

import pygame

from systems.sprites.looks import Look
from systems.sprites.pixel_art import cached
from systems.sprites.planes import Board, chain
from systems.sprites.portrait_dress import paint_body
from systems.sprites.portrait_faces import FACES, paint_face, placing
from systems.sprites.portrait_hair import hair_behind, hair_over

PORTRAIT_SIZE = 96
MOUTHS = 3          # closed, half open, open
LIDS = 3            # open, half closed, closed
_DROP = 3           # air above the hair
_EDGE = (30, 18, 26)


@cached
def portrait(look: Look, mouth: int = 0, lids: int = 0) -> pygame.Surface:
    """A person's bust; ``mouth`` 0-2 opens it, ``lids`` 0-2 closes the eyes."""
    face = FACES.get(look.face, FACES["plain"])
    body = Board(PORTRAIT_SIZE, PORTRAIT_SIZE, lambda x, y: (x, y + _DROP))
    head = body.placed(chain(placing(face), body.place))
    hair_behind(head, look)
    paint_body(body, look)
    paint_face(head, look, face, mouth, lids)
    hair_over(head, look)
    body.rim(0.5, _EDGE)
    return body.surface()
