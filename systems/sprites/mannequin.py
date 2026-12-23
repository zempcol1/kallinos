"""Small figures modelled in clay: beads in space, seen from any side, lit by one sun.

A person on the map is only 44 pixels tall, but is seen from eight sides and in every phase
of a step. So people are not drawn view by view: a :class:`Mannequin` is a heap of beads
(ellipsoids) with a material each, and ``render`` looks at it from where it is turned. Every
pixel takes one flat tone of its material, so the result is pixel art, not a 3D picture;
eyes and other single pixels are :class:`Mark`\\ s that are set last.

Coordinates are pixels from the point between the feet: ``(left, front, up)`` as the person
feels them. The view is the map's: from the front and a little from above.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace

import numpy as np

from systems.sprites.paint import Picture
from systems.sprites.pixel_art import Color

Spot = tuple[float, float, float]
Half = tuple[float, float, float, float]        # keeps points where (l, f, u) · normal >= last
TILT = 0.3                      # how much further down something nearer to the viewer is seen
_SUN = np.array((-0.56, 0.5, 0.66))             # to the sun: from the left, the front, above
_SEAM = 1.6                     # a step in depth from which on things throw a shadow
_FAR = np.float32(-1e6)
_AMBIENT, _SUNSHINE = 0.36, 0.52
# Which way each facing looks: to the right of the picture and towards the viewer
_S = 0.7071
FACINGS = {
    "down": (0.0, 1.0), "down_right": (_S, _S), "right": (1.0, 0.0), "up_right": (_S, -_S),
    "up": (0.0, -1.0), "up_left": (-_S, -_S), "left": (-1.0, 0.0), "down_left": (-_S, _S),
}


@dataclass(frozen=True)
class Mark:
    """Single pixels on the surface: an eye, a brooch. ``size`` is (wide, tall)."""

    at: Spot
    color: Color
    size: tuple[int, int] = (1, 1)
    reach: float = 1.2          # how deep below the surface it may lie and still be seen


@dataclass
class Mannequin:
    """Beads and marks; see the module."""

    centers: list[Spot] = field(default_factory=list)
    radii: list[Spot] = field(default_factory=list)
    materials: list[str] = field(default_factory=list)
    lifts: list[float] = field(default_factory=list)
    cuts: dict[int, tuple[Half, ...]] = field(default_factory=dict)     # by number of the bead
    marks: list[Mark] = field(default_factory=list)

    def bead(self, material: str, at: Spot, radius: float | Spot, lift: float = 0.0,
             keep: Sequence[Half] = ()) -> None:
        """An ellipsoid; ``lift`` makes it lighter or darker, ``keep`` cuts it by planes."""
        if keep:
            self.cuts[len(self.centers)] = tuple(keep)
        self.centers.append(at)
        self.radii.append(radius if isinstance(radius, tuple) else (radius,) * 3)
        self.materials.append(material)
        self.lifts.append(lift)

    def limb(self, material: str, points: Sequence[tuple[float, float, float, float]],
             lift: float = 0.0) -> None:
        """A round limb or fold of cloth through (left, front, up, radius) points."""
        for start, end in zip(points, points[1:]):
            length = sum((b - a) ** 2 for a, b in zip(start[:3], end[:3])) ** 0.5
            count = max(1, round(length / (0.45 * max(0.6, min(start[3], end[3])))))
            for i in range(count + 1):
                l, f, u, r = (a + (b - a) * i / count for a, b in zip(start, end))
                self.bead(material, (l, f, u), r, lift)

    def widen(self, share: float) -> None:
        """Make everything modelled so far that much broader, from side to side."""
        self.centers = [(l * share, f, u) for l, f, u in self.centers]
        self.radii = [(l * share, f, u) for l, f, u in self.radii]
        self.cuts = {bead: tuple((l / share, f, u, least) for l, f, u, least in halves)
                     for bead, halves in self.cuts.items()}
        self.marks = [replace(mark, at=(mark.at[0] * share, *mark.at[1:])) for mark in self.marks]

    def resize(self, body: float, head: float, neck: float) -> None:
        """Make a smaller or bigger person of it: by ``body`` below the neck, by ``head`` above.

        Heads differ less than bodies do, so a child is not simply a small adult.
        """
        def fit(at: Spot) -> tuple[float, float]:
            """How much a point is resized, and how far up it moves with what is below it."""
            return (head, neck * (body - head)) if at[2] > neck else (body, 0.0)

        fits = [fit(at) for at in self.centers]
        self.centers = [(l * share, f * share, u * share + up)
                        for (l, f, u), (share, up) in zip(self.centers, fits)]
        self.radii = [tuple(r * share for r in radii)
                      for radii, (share, _) in zip(self.radii, fits)]
        self.cuts = {bead: tuple((l, f, u, least * fits[bead][0] + u * fits[bead][1])
                                 for l, f, u, least in halves)
                     for bead, halves in self.cuts.items()}
        self.marks = [replace(mark, at=(l * share, f * share, u * share + up))
                      for mark in self.marks
                      for (l, f, u), (share, up) in ((mark.at, fit(mark.at)),)]

    # ── Seen from outside ────────────────────────────────────────────────────

    def render(self, facing: str, size: tuple[int, int],
               ramps: dict[str, Sequence[Color]]) -> Picture:
        """The figure turned towards ``facing``, its feet at the bottom center."""
        width, height = size
        front = FACINGS[facing]
        left = (front[1], -front[0])
        across = np.arange(width) + 0.5 - width / 2
        up = height - 1.0 - (np.arange(height) + 0.5)
        across, up = np.meshgrid(across, up)
        # The line of sight through every pixel, in the person's own directions
        origin = np.stack((across * left[0], across * front[0], up))
        sight = np.array((left[1], front[1], TILT))

        near = self._hits(origin, sight)
        first = near.argmax(0)
        depth = near.max(0)
        seen = depth > _FAR

        rows, columns = np.nonzero(seen)
        bead = first[seen]
        at = origin[:, rows, columns].T + depth[seen][:, None] * sight
        normal = (at - np.array(self.centers)[bead]) / np.array(self.radii)[bead] ** 2
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        facing_sun = (normal[:, 0] * (left[0] * _SUN[0] + left[1] * _SUN[1])
                      + normal[:, 1] * (front[0] * _SUN[0] + front[1] * _SUN[1])
                      + normal[:, 2] * _SUN[2])
        light = np.full((height, width), -1.0)
        light[seen] = _AMBIENT + _SUNSHINE * facing_sun + np.array(self.lifts)[bead]
        light -= 0.2 * self._seams(depth, seen)

        pic = Picture(width, height)
        names = np.array(self.materials)[bead]
        for name in set(names):
            ramp = np.array([color[:3] for color in ramps[name]], float)
            here = np.zeros_like(seen)
            here[rows[names == name], columns[names == name]] = True
            tone = np.clip((light * len(ramp)).astype(int), 0, len(ramp) - 1)
            pic.paint(here, ramp[_calm(tone, here)])
        self._set_marks(pic, depth, left, front)
        return pic

    def _hits(self, origin: np.ndarray, sight: np.ndarray) -> np.ndarray:
        """How near to the viewer every bead is met by every line of sight (_FAR: not at all)."""
        shape = origin.shape[1:]
        rays = origin.reshape(3, -1).astype(np.float32)
        inverse = 1 / np.array(self.radii, np.float32)              # beads × 3
        v = inverse * sight.astype(np.float32)
        middle = np.array(self.centers, np.float32) * inverse
        # |ray / radii - center / radii + t v| = 1, solved for t. Most of the time to paint a
        # person goes in here, hence written out, in place and rooted only where there is a hit
        a = (v * v).sum(1)[:, None]
        b = (v * inverse) @ rays
        b -= (v * middle).sum(1)[:, None]
        c = (inverse * inverse) @ (rays * rays)
        c -= 2 * (inverse * middle) @ rays
        c += (middle * middle).sum(1)[:, None]
        c -= 1
        c *= a
        inside = b * b
        inside -= c
        met = np.nonzero(inside > 0)
        near = np.full(inside.shape, _FAR, np.float32)
        near[met] = (np.sqrt(inside[met]) - b[met]) / a[met[0], 0]
        for bead, halves in self.cuts.items():
            for l, f, u, least in halves:
                along = (rays[0] * l + rays[1] * f + rays[2] * u
                         + near[bead] * (sight[0] * l + sight[1] * f + sight[2] * u))
                near[bead] = np.where(along >= least, near[bead], _FAR)
        return near.reshape(-1, *shape)

    @staticmethod
    def _seams(depth: np.ndarray, seen: np.ndarray) -> np.ndarray:
        """Where something nearer to the viewer, above or to the left, throws its shadow."""
        filled = np.where(seen, depth, -99.0)
        padded = np.pad(filled, 1, constant_values=-99.0)
        above, before = padded[:-2, 1:-1], padded[1:-1, :-2]
        return (seen & ((above > filled + _SEAM) | (before > filled + _SEAM))).astype(float)

    def _set_marks(self, pic: Picture, depth: np.ndarray, left: tuple[float, float],
                   front: tuple[float, float]) -> None:
        height, width = pic.shape
        for mark in self.marks:
            l, f, u = mark.at
            near = l * left[1] + f * front[1]
            x = int(np.floor(width / 2 + l * left[0] + f * front[0]))
            y = int(np.floor(height - 1.0 - u + TILT * near))
            wide, tall = mark.size
            for py in range(y, y + tall):
                for px in range(x, x + wide):
                    if 0 <= px < width and 0 <= py < height and pic.alpha[py, px] > 0 \
                            and near > depth[py, px] - mark.reach:
                        pic.color[py, px] = mark.color[:3]


def _calm(tone: np.ndarray, here: np.ndarray) -> np.ndarray:
    """Give single pixels, lighter or darker than all their neighbours, a neighbour's tone."""
    high = np.pad(np.where(here, tone, -1), 1, constant_values=-1)
    low = np.pad(np.where(here, tone, 99), 1, constant_values=99)
    around = (np.s_[:-2, 1:-1], np.s_[2:, 1:-1], np.s_[1:-1, :-2], np.s_[1:-1, 2:])
    top = np.max([high[side] for side in around], axis=0)
    bottom = np.min([low[side] for side in around], axis=0)
    return np.where(top >= 0, np.clip(tone, np.minimum(bottom, top), top), tone)
