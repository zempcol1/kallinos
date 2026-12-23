"""Dialogue portraits: 96×96 busts like picture-book drawings, on the canvas' own pixel grid.

They are drawn from the back to the front: hair behind the head, the body
(``portrait_dress``), the face (``portrait_faces``), the hair over it (``portrait_hair``).
``mouth`` and ``lids`` open the mouth and close the eyes in three steps; nothing else moves.
"""

from __future__ import annotations

import pygame

from systems.sprites.looks import Look
from systems.sprites.pixel_art import cached
from systems.sprites.planes import Board
from systems.sprites.portrait_dress import paint_body
from systems.sprites.portrait_faces import FACES, paint_face
from systems.sprites.portrait_hair import hair_behind, hair_over

PORTRAIT_SIZE = 96
MOUTHS = 3          # closed, half open, open
LIDS = 3            # open, half closed, closed


@cached
def portrait(look: Look, mouth: int = 0, lids: int = 0) -> pygame.Surface:
    """A person's bust; ``mouth`` 0-2 opens it, ``lids`` 0-2 closes the eyes."""
    face = FACES.get(look.face, FACES["plain"])
    board = Board(PORTRAIT_SIZE, PORTRAIT_SIZE)
    hair_behind(board, look)
    paint_body(board, look, face.build)
    paint_face(board, look, face, mouth, lids)
    hair_over(board, look)
    return board.surface()
