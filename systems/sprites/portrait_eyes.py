"""The eyes of the portraits as pixel grids, each one open, half closed and closed."""

from __future__ import annotations

# I ink, i thin ink, w white, h honey
_OPEN = [
    ".....IIIIII..",
    "...IIwIIIIwIi",
    ".iIwwwIIIIwwi",
    "iIiwwwIIIIww.",
    "..IiwwwIIww..",
    "...iIIIIIi...",
]
_AHEAD = [                              # a child's: the iris well in front
    ".....IIIIII..",
    "...IIwwIIIIIi",
    ".iIwwwwIIIIwi",
    "iIiwwwwIIIIw.",
    "..IiwwwwIIi..",
    "...iIIIIIi...",
]
_DEEP = [
    "...hhhhhhh...",
    "..h.IIIIIIi..",
    "..IIIIIIIIIIi",
    ".IiwwIIIIwwi.",
    "I..iwwIIwwi..",
    ".h..iIIIIi...",
    "..hh.........",
]
_DROWSY = [
    ".............",
    "....iIIIII...",
    "..IIIIIIIIIIi",
    "iIiwwwIIIIww.",
    "..IiwwwIIww..",
    "...iIIIIIi...",
]
_SHUT = [
    ".............",
    ".............",
    ".............",
    "iIi.......iI.",
    "..IIi...iII..",
    "....IIIII....",
]
_LAUGHING = [
    ".............",
    "....iIIIi....",
    "..iIIIIIIIi..",
    ".iIi....iIIi.",
    "iI........iI.",
    "...hhhhh.....",
]
_KIND = [                               # a heavy lid, a soft crease below
    "....hhhhh....",
    "....iIIIII...",
    "..IIIIIIIIIIi",
    "iIiwwIIIIwww.",
    "..IiwIIIIww..",
    "...iIIIIIi...",
    "....hhhh.....",
]
_WIDE = [                               # the lid drawn up, but the iris still hangs from it
    "....iIIIIIi..",
    "..iIIwIIIIIi.",
    ".iIwwwIIIIwIi",
    "iIwwwwIIIIww.",
    ".iIwwwwIIwwi.",
    "..iIwwwwwwi..",
    "....iIIIIi...",
]
_DOWNCAST = [
    ".............",
    ".............",
    "...iIIIIIi...",
    ".iIIIIIIIIIi.",
    "iIiwwwwIIIIi.",
    "...IIwwIIIi..",
    ".....iIIi....",
]
_BLINK = (_DROWSY, _SHUT)
EYES = {"plain": (_OPEN, *_BLINK), "ahead": (_AHEAD, *_BLINK), "deep": (_DEEP, *_BLINK),
        "kind": (_KIND, *_BLINK),
        "laughing": (_LAUGHING, _LAUGHING, _SHUT), "wide": (_WIDE, *_BLINK),
        "downcast": (_DOWNCAST, _DOWNCAST, _SHUT)}
