"""Things built of stone: terrace walls, steps, garden walls and the fitted stones in them.

Everything here is on the single pixel grid (see ``paint``). :func:`lay_courses` stacks
stones of very different sizes without mortar, big ones at the foot and long ones on top,
the way a farmer uses what the plough turns up. :func:`fit` presses them against each other
and :func:`stonework` gives each of them a body and a color.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

import settings as s
from systems.sprites import greenery
from systems.sprites.paint import (
    Array, Picture, Shape, dome, fractal, grid, grow, light, mix, noise, rng, speckle, tones,
)
from systems.sprites.palette import Ramp
from systems.sprites.pixel_art import cached

T = s.TILE

# Limestone from the field: honey grey, some stones with more iron, some paler
FIELDSTONES = (
    Ramp((72, 58, 54), (112, 96, 80), (154, 137, 110), (190, 173, 140), (220, 205, 170)),
    Ramp((74, 54, 48), (118, 92, 70), (162, 132, 98), (194, 164, 124), (220, 195, 154)),
    Ramp((68, 58, 58), (106, 95, 86), (146, 135, 117), (180, 169, 147), (212, 202, 178)),
)
JOINT = (70, 53, 50)

Block = tuple[float, float, float, float, int]      # center x, y, half width, height; course


@dataclass
class Stones:
    """Fitted stones: whose pixel it is, how deep inside its stone, and the blocks themselves."""

    owner: Array
    depth: Array
    blocks: Array                   # (n, 5), see Block

    def of(self, column: int) -> Array:
        """One property of the block that owns each pixel."""
        return self.blocks[:, column][self.owner]


def lay_courses(left: float, right: float, top: float, foot: float, size: tuple[float, float],
                *seed: object, variety: float = 1.0, cap: float = 0) -> list[Block]:
    """Rows of blocks from the foot up; ``cap`` is the height of a last course of long slabs."""
    tall, wide = size
    dice = rng("courses", *seed)
    space = foot - top - cap
    count = max(1, round(space / tall))
    weights = np.linspace(1 + 0.45 * variety, 1 - 0.3 * variety, count)
    weights *= 1 + 0.3 * variety * (dice.random(count) - 0.5)
    heights = list(weights / weights.sum() * space) + ([cap] if cap else [])
    blocks, y = [], foot
    for course, height in enumerate(heights):
        last = bool(cap) and course == count
        x = left - dice.random() * wide * 0.5
        while x < right:
            width = wide * float(np.exp(0.42 * variety * dice.standard_normal())) \
                * (0.75 + 0.35 * height / tall) * (1.35 if last else 1.0)
            width = min(max(width, 0.45 * wide), 2.2 * wide)
            if right - x - width < 0.45 * wide:
                width = right - x + dice.random() * 2
            stacked = not last and height > 7 and width < 1.2 * wide \
                and dice.random() < 0.22 * variety
            middle = x + width / 2
            if stacked:                         # two flat stones instead of one
                share = 0.38 + 0.24 * dice.random()
                blocks.append((middle, y - height * share / 2, width / 2, height * share / 2,
                               course))
                blocks.append((middle + dice.random() * 2 - 1, y - height * (1 + share) / 2,
                               width / 2, height * (1 - share) / 2, course))
            else:
                lift = (dice.random() - 0.5) * (4.4 if last else 1.8) * variety
                blocks.append((middle, y - height / 2 - lift / 2, width / 2,
                               (height + lift) / 2, course))
            x += width
        y -= height
    return blocks


def fit(shape: Shape, blocks: Sequence[Block], *seed: object, warp: float = 1.0,
        calm: float = 0) -> Stones:
    """Press rounded blocks against each other; their borders bend a little (``warp``).

    ``calm`` is how many px from the picture's edge they stop bending, for tiles.
    """
    height, width = shape
    dice = rng("fit", *seed)
    y, x = grid(shape)
    bend = warp * np.clip(np.minimum(np.minimum(x, width - x), np.minimum(y, height - y))
                          / (calm or 0.01), 0, 1)
    x = x + (noise(shape, 7, "wx", *seed) - 0.5) * 4.5 * bend
    y = y + (noise(shape, (6, 9), "wy", *seed) - 0.5) * 3.2 * bend
    nearest, second = np.full(shape, 9.0), np.full(shape, 9.0)
    steep, steep2 = np.ones(shape), np.ones(shape)
    owner = np.zeros(shape, int)
    corner = 2.6 + 2.6 * dice.random(len(blocks))           # low: round pebble, high: hewn
    for index, (cx, cy, hw, hh, _) in enumerate(blocks):
        reach_x, reach_y = hw * 1.5 + 4, hh * 1.5 + 4
        rows = slice(max(0, int(cy - reach_y)), max(0, min(height, int(cy + reach_y) + 1)))
        columns = slice(max(0, int(cx - reach_x)), max(0, min(width, int(cx + reach_x) + 1)))
        here = (rows, columns)
        if not nearest[here].size:
            continue
        a, b = np.abs(x[here] - cx) / hw, np.abs(y[here] - cy) / hh
        p = corner[index]
        far = np.maximum((a ** p + b ** p) ** (1 / p), 0.05)
        slope = np.hypot((a / far) ** (p - 1) / hw, (b / far) ** (p - 1) / hh)
        closer = far < nearest[here]
        runner = ~closer & (far < second[here])
        second[here] = np.where(closer, nearest[here], np.where(runner, far, second[here]))
        steep2[here] = np.where(closer, steep[here], np.where(runner, slope, steep2[here]))
        nearest[here] = np.where(closer, far, nearest[here])
        steep[here] = np.where(closer, slope, steep[here])
        owner[here] = np.where(closer, index, owner[here])
    own = (1.10 - nearest) / steep
    shared = (second - nearest) / (steep + steep2)
    return Stones(owner, np.minimum(own, shared), np.array(blocks, float))


def stonework(stones: Stones, *seed: object, colors: tuple[Ramp, ...] = FIELDSTONES,
              bevel: float = 2.8, bright: float = 0.0) -> tuple[Array, Array]:
    """The colors of fitted stones and where they are (the rest is joint).

    Every stone gets its own kind, brightness, lean and a broken facet or two.
    """
    shape = stones.owner.shape
    dice = rng("stonework", *seed)
    count = len(stones.blocks)
    y, x = grid(shape)
    dx, dy = x - stones.of(0), y - stones.of(1)
    owner = stones.owner

    joint = 0.55                                # how much of a stone's rim the mortar takes
    inside = np.clip((stones.depth - joint + 0.4) / bevel, 0, 1)
    height = bevel * 0.8 * np.sqrt(1 - (1 - inside) ** 2)
    for _ in range(2):                          # flat breaks across the round of the stone
        angle = dice.random(count) * 2 * np.pi
        slope = 0.10 + 0.34 * dice.random(count) ** 2
        reach = bevel * (0.75 + 0.9 * dice.random(count))
        plane = reach[owner] + slope[owner] * (np.cos(angle)[owner] * dx
                                               + np.sin(angle)[owner] * dy)
        height = np.minimum(height, np.maximum(plane, 0.2))
    height += 0.9 * fractal(shape, 5, "rough", *seed, octaves=2)
    value = light(height) - 0.13 + bright
    value += (0.16 * (dice.random(count) - 0.5))[owner]
    value -= 0.09 * np.clip(dy / 7, -1, 1)
    grain = speckle(shape, "stonework", *seed, stretch=(1, 2))
    shares = [0.5] + [0.5 / max(1, len(colors) - 1)] * (len(colors) - 1)
    kinds = dice.choice(len(colors), count, p=np.array(shares) / sum(shares))[owner]
    color = np.zeros((*shape, 3))
    for index, kind in enumerate(colors):
        color = np.where((kinds == index)[..., None], tones(value, kind, grain, 0.05), color)
    lichen = fractal(shape, 6, "lichen", *seed) + 0.3 * fractal(shape, 28, "damp", *seed)
    color = mix(color, (186, 180, 136), np.clip((lichen - 0.86) * 12, 0, 0.42))
    return color, stones.depth > joint


def joints(shape: Shape, *seed: object) -> Array:
    """What shows between the stones: shade, here and there packed earth."""
    earth = fractal(shape, 6, "joints", *seed)
    return mix(JOINT, (112, 86, 64), np.clip((earth - 0.45) * 2.4, 0, 0.8))


def _hull(stones: Array) -> Array:
    """Everything between the first and the last stone pixel of each column."""
    below = np.maximum.accumulate(stones, axis=0)
    above = np.maximum.accumulate(stones[::-1], axis=0)[::-1]
    return below & above


def _first(mask: Array) -> Array:
    """The y of the first set pixel per column (the height of the picture if there is none)."""
    return np.where(mask.any(axis=0), mask.argmax(axis=0), mask.shape[0])


# ── Terraces ─────────────────────────────────────────────────────────────────

@cached
def terrace_wall(w: int, h: int, variant: int = 0) -> object:
    """A dry-stone wall that holds up a field: the grass of the field hangs over its top.

    1 or 2 tiles high. The strip above the capstones is left open for the ground up there.
    """
    pic = Picture(w * T, h * T)
    seed = ("terrace", w, h, variant)
    dice = rng(*seed)
    height, width = pic.shape
    top, foot = 8, height - 4
    blocks = lay_courses(1, width - 1, top, foot, (10.5, 17), *seed, cap=9.5)
    stones = fit(pic.shape, blocks, *seed)
    color, body = stonework(stones, *seed)
    course = stones.of(4)
    cap = course == course.max()
    # Slabs on top show their upper side: paler, with a worn front edge
    _, x = grid(pic.shape)
    y = grid(pic.shape)[0]
    upper = cap & (y < stones.of(1) - 0.05 * stones.of(3))
    color = mix(color, (226, 210, 174), np.where(upper, 0.20, 0.0))
    # Some stones are missing: a dark hole where a caper or a lizard lives
    for index in range(len(blocks)):
        cx, cy, hw, hh, row = blocks[index]
        if 0 < row < course.max() and hw < 9 and dice.random() < 0.07:
            hole = stones.owner == index
            body = body & ~hole
    hull = _hull(body)
    pic.paint(hull, joints(pic.shape, *seed))
    pic.paint(body, color)
    lintel = np.zeros(pic.shape, bool)
    lintel[2:] = cap[:-2] & body[:-2]
    pic.shade(hull & lintel & ~cap, 0.34)
    pic.shade(hull, 0.24 * np.clip((y - foot + 14) / 14, 0, 1))
    _fallen(pic, foot, *seed)
    pic.outline(0.42, 0.12)

    line = _first(hull)
    for _ in range(max(1, round(width * h / 230))):         # capers root in the upper joints
        x0 = 12 + dice.random() * (width - 24)
        greenery.caper(pic, x0, line[int(x0)] + 6 + dice.random() * 9 * h, 8 + 6 * dice.random(),
                       *seed)
    _sward(pic, line, *seed)
    return pic.surface()


def _sward(pic: Picture, line: Array, *seed: object) -> None:
    """The grass of the field above leans over the edge of the wall, here thick, there thin."""
    dice = rng("sward", *seed)
    width = pic.shape[1]
    thick = fractal((1, width), (1, 34), "sward", *seed, octaves=2)[0]
    x = 0.5
    while x < width - 0.5:
        much = np.clip((thick[int(x)] - 0.22) * 1.7, 0.05, 1)
        size = 4 + 7 * much * (0.6 + 0.6 * dice.random())
        colors = greenery.STRAW if dice.random() < 0.3 else greenery.GRASS
        greenery.grass_tuft(pic, x, line[int(x)] + 1 + 3 * much * dice.random(), size, *seed,
                            colors=colors, blades=int(3 + 5 * much),
                            droop=1.5 * dice.random() * (much > 0.35))
        x += 1.6 + 5 * dice.random() * (1.25 - much)


def _fallen(pic: Picture, foot: int, *seed: object) -> None:
    """A few stones that rolled out and lie at the bottom."""
    dice = rng("fallen", *seed)
    height, width = pic.shape
    for _ in range(max(1, round(width / 90))):
        cx, rx = 8 + dice.random() * (width - 16), 3.5 + 4 * dice.random()
        ry = rx * (0.6 + 0.15 * dice.random())
        cy = foot + 3.4 - ry + dice.random() * 0.8
        rock = dome(pic.shape, cx, cy, rx, ry, 0.62 * rx)
        rock = np.minimum(rock, 0.42 * rx + 0.3 * (cy - grid(pic.shape)[0])) * (rock > 0)
        rock += 0.7 * noise(pic.shape, 3, "rock", cx) * (rock > 0)
        pic.shade((dome(pic.shape, cx + 1.5, cy, rx + 1.5, ry + 1) > 0) & pic.mask, 0.4)
        kind = FIELDSTONES[int(dice.integers(len(FIELDSTONES)))]
        pic.paint(rock > 0.3, tones(light(rock) - 0.10, kind, speckle(pic.shape, "rock", cx), 0.06))


def terrace_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    """The whole face of the wall and the brink above it."""
    return [(0, 4, w * T, h * T - 8)]


@cached
def stone_steps(w: int = 2, h: int = 2, variant: int = 0) -> object:
    """Steps of rough slabs that lead up through a terrace wall of the same height."""
    pic = Picture(w * T, h * T)
    seed = ("steps", w, h, variant)
    dice = rng(*seed)
    height, width = pic.shape
    y, x = grid(pic.shape)
    count = 3 * h
    rise = (height - 12) / count
    grain = speckle(pic.shape, "steps", *seed, stretch=(1, 2))
    rough = fractal(pic.shape, 6, "steps", *seed, octaves=2)
    for step in range(count):                               # from the top down
        front = 8 + rise * (step + 1) + 0.6 * (dice.random() - 0.5)
        left, right = 5 + 2.5 * dice.random(), width - 5 - 2.5 * dice.random()
        split = width * (0.3 + 0.4 * dice.random()) if dice.random() < 0.75 else -9
        bend = 1.3 * (noise((1, width), (1, 16), "nose", step, *seed)[0] - 0.5)
        nose = front - 4 + bend                             # where the tread breaks off
        inside = (x > left) & (x < right)
        tread = inside & (y > nose - rise + 3) & (y <= nose)
        riser = inside & (y > nose) & (y < front + 1)
        kind = FIELDSTONES[int(dice.integers(len(FIELDSTONES)))]
        other = FIELDSTONES[int(dice.integers(len(FIELDSTONES)))]
        hollow = 1.4 * dome(pic.shape, width / 2 + 2, nose - 1, width * 0.3, 6)
        slab = light(1.6 * rough - hollow) + 0.05 * (dice.random() - 0.5) + 0.04
        slab = slab + 0.12 * (y > nose - 1)                 # the edge polished by feet
        shaded = 0.30 + 0.3 * (rough - 0.5) - 0.12 * (y > front - 0.5)
        for where, value in ((tread, slab), (riser, shaded)):
            pic.paint(where & (x < split), tones(value, kind, grain, 0.05))
            pic.paint(where & (x >= split), tones(value - 0.03, other, grain, 0.05))
        pic.shade(inside & (np.abs(x - split) < 0.9) & (y > nose - rise + 3) & (y < front + 1), 0.5)
        pic.shade(tread & (y < nose - rise + 4.4), 0.34)
    # Boulders hold the bank back on both sides
    for side in (0, 1):
        blocks, cy = [], height - 6.0
        while cy > 6:
            hh = 4.2 + 2.6 * dice.random()
            hw = 4.6 + 1.6 * dice.random()
            blocks.append(((hw - 1.0) if side == 0 else width - hw + 1.0, cy - hh + 3, hw, hh, 0))
            cy -= hh * 1.75
        cheek = fit(pic.shape, blocks, "cheek", side, *seed)
        color, body = stonework(cheek, "cheek", side, *seed, bright=0.02)
        shadow = np.zeros(pic.shape, bool)
        shadow[1:, 2:] = body[:-1, :-2]
        pic.shade(shadow & pic.mask, 0.38)
        pic.paint(grow(body) & (cheek.depth > -0.6), joints(pic.shape, "cheek", *seed))
        pic.paint(body, color)
    pic.outline(0.42, 0.12)
    for _ in range(5 * h):
        side = dice.random() < 0.5
        gx = 9 + 4 * dice.random() if side else width - 9 - 4 * dice.random()
        greenery.grass_tuft(pic, gx, 12 + dice.random() * (height - 18), 3 + 3 * dice.random(),
                            *seed, blades=4)
    for gx in (3.0, 9.0, width - 10.0, width - 4.0):
        greenery.grass_tuft(pic, gx, 10 + 2 * dice.random(), 6, *seed, blades=6, droop=0.4)
    return pic.surface()


def steps_footprint(w: int, h: int) -> list[tuple[int, int, int, int]]:
    """Only the boulders at both sides are in the way."""
    return [(0, 4, 6, h * T - 8), (w * T - 6, 4, 6, h * T - 8)]


# ── Garden wall ──────────────────────────────────────────────────────────────

Links = tuple[bool, bool, bool, bool]

_WALL_HIGH = 14                     # px the garden wall stands up
_WALL_THICK = 10                    # how thick it is seen from the front, on the ground,
_WALL_WIDE = 16                     # and how wide its crown is where it runs away from us
_WALL_FOOT = 28                     # its front edge in the tile


def _field_plan(links: Links) -> list[tuple[float, float, float, float]]:
    """The wall's outline on the ground, as (x, y, w, h) boxes in the tile."""
    north, east, south, west = links
    back, half = _WALL_FOOT - _WALL_THICK, _WALL_WIDE / 2
    left = 0 if west else T / 2 - half
    right = T if east else T / 2 + half
    plan = []
    if east or west or not (north or south):
        plan.append((left, back, right - left, _WALL_THICK))
    if north:
        plan.append((T / 2 - half, 0, _WALL_WIDE, back + 1 if south else _WALL_FOOT))
    if south:
        plan.append((T / 2 - half, back, _WALL_WIDE, T - back))
    return plan


@cached
def field_wall(links: Links, variant: int = 0) -> object:
    """One tile of a low loose garden wall; ``links`` = (north, east, south, west)."""
    pic = Picture(T, T)
    y, x = grid(pic.shape)
    north, east, south, west = links
    seed = ("field", variant)
    # Both edges of the crown wander, but meet the next tile where it expects them
    along = np.sin(np.pi * np.linspace(0, 1, T))
    drift = 4.4 * (noise((T, 4), (6, 1), "drift", *seed) - 0.5) * along[:, None]
    back, half = _WALL_FOOT - _WALL_THICK - _WALL_HIGH, _WALL_WIDE / 2
    beam = np.zeros(pic.shape, bool)            # the part that runs left and right
    if east or west or not (north or south):
        beam = (y > back + drift[:, 0][None, :]) & (y < back + _WALL_THICK) \
            & (x > (0 if west else T / 2 - half)) & (x < (T if east else T / 2 + half))
    arm = np.zeros(pic.shape, bool)             # the part that runs away from us
    if north or south:
        arm = (x > T / 2 - half + drift[:, 1][:, None]) & (x < T / 2 + half + drift[:, 2][:, None])
        arm &= (y < T if south else y < back + _WALL_THICK) & (y > (0 if north else back))
    crown = beam | arm
    face = np.zeros(pic.shape, bool)
    for drop in range(1, _WALL_HIGH + 1):
        face[drop:] |= crown[:-drop]
    face &= ~crown

    face_blocks = _shared_blocks((7.0, 11.0), _WALL_FOOT - _WALL_HIGH - 0.5, _WALL_FOOT + 1.5,
                                 "face", *seed)
    color, body = stonework(fit(pic.shape, face_blocks, "face"), "face", *seed, bright=-0.05)
    pic.paint(face, joints(pic.shape, "face"))
    pic.paint(face & body, color)

    straight = (north and south and not (east or west)) or (east and west and not (north or south))
    heavy = 0 if straight else _WALL_WIDE + 1       # one big stone holds every corner and end
    blocks = []
    if beam.any():
        blocks += _crown_row(back + _WALL_THICK / 2, heavy, *seed)
    if arm.any():
        blocks += _arm_blocks(half, back + _WALL_THICK + 0.5 if beam.any() else 0, *seed)
    # Stones end at the tile's border, so their bent joints have to straighten out there
    color, body = stonework(fit(pic.shape, blocks, "crown", *seed, warp=0.8, calm=5), "crown",
                            *seed, bright=0.07)
    pic.paint(crown, joints(pic.shape, "crown"))
    pic.paint(crown & body, color)
    if arm.any():                               # its right side turns away from the sun
        turned = arm & ~beam & (x > T / 2 + half - 2.4 + drift[:, 2][:, None])
        pic.shade(turned, 0.30)
        lit = arm & ~beam & (x < T / 2 - half + 1.6 + drift[:, 1][:, None])
        pic.color = np.where(lit[..., None], mix(pic.color, FIELDSTONES[0].glow, 0.22), pic.color)
    lip = np.zeros(pic.shape, bool)
    lip[1:] = crown[:-1]
    pic.shade(lip & face, 0.36)
    pic.shade(face & (y > _WALL_FOOT - 4), 0.2)
    _rim(pic, links)
    dice = rng("weeds", *links, variant)
    for _ in range(int(dice.integers(0, 3))):
        gx = 6 + dice.random() * 20
        gy = _WALL_FOOT - _WALL_HIGH + 2 if beam.any() else 4 + dice.random() * 24
        if pic.alpha[int(gy) - 1, int(gx)]:
            greenery.grass_tuft(pic, gx, gy, 3 + 3 * dice.random(), "weed", variant, blades=4)
    return pic.surface()


def _cuts(start: float, end: float, size: float, dice: np.random.Generator) -> list[float]:
    """Uneven cuts that divide a length into pieces of about ``size``."""
    count = max(1, round((end - start) / size + (dice.random() - 0.5) * 1.1))
    parts = 0.62 + 0.76 * dice.random(count)
    return [start, *(start + np.cumsum(parts) / parts.sum() * (end - start))]


def _crown_row(middle: float, heavy: float, *seed: object) -> list[Block]:
    """The crown of a wall across: one row of stones from border to border of the tile."""
    dice = rng("crown row", *seed)
    left, right = (T - heavy) / 2, (T + heavy) / 2
    spans = [(0, left), (right, T)] if heavy else [(0, T)]
    blocks = [(T / 2, middle, heavy / 2, _WALL_THICK / 2 + 0.6, 0)] if heavy else []
    for start, end in spans:
        edges = _cuts(start, end, 12.5, dice)
        for a, b in zip(edges, edges[1:]):
            x, hw = (a + b) / 2, (b - a) / 2
            if hw < 6.5 and dice.random() < 0.22:           # two small ones behind each other
                share = _WALL_THICK * (0.4 + 0.2 * dice.random())
                blocks.append((x, middle - _WALL_THICK / 2 + share / 2, hw, share / 2, 0))
                blocks.append((x, middle + share / 2, hw, (_WALL_THICK - share) / 2, 0))
            else:
                blocks.append((x, middle + dice.random() - 0.5, hw, _WALL_THICK / 2 + 0.6, 0))
    return blocks


def _arm_blocks(half: float, start: float, *seed: object) -> list[Block]:
    """The crown of a wall running away from us: pairs of stones, now and then a through-stone.

    ``start`` is the y where a wall across ends, if there is one in this tile.
    """
    dice = rng("arm", *seed)
    blocks, x = [], T / 2
    side = 1 if dice.random() < 0.5 else -1
    edges = _cuts(start, T, 9.2, dice)
    for a, b in zip(edges, edges[1:]):
        y, hh = (a + b) / 2, (b - a) / 2
        roll = dice.random()
        if roll < 0.24:
            blocks.append((x, y, half + 0.5, hh, 0))
            continue
        cut = side * half * (0.12 + 0.36 * dice.random())
        side = -side if dice.random() < 0.75 else side
        for left, right in ((x - half - 0.5, x + cut), (x + cut, x + half + 0.5)):
            if roll > 0.80 and right - left > half and hh > 4:      # split across as well
                share = 0.4 + 0.2 * dice.random()
                blocks.append(((left + right) / 2, a + hh * share, (right - left) / 2, hh * share,
                               0))
                blocks.append(((left + right) / 2, b - hh * (1 - share), (right - left) / 2,
                               hh * (1 - share), 0))
            else:
                blocks.append(((left + right) / 2, y, (right - left) / 2, hh, 0))
    if start:                                   # the bit of wall behind the corner
        blocks.append((x, 1.0, half + 0.5, 3.4, 0))
    return blocks


def _shared_blocks(size: tuple[float, float], top: float, foot: float, *seed: object
                   ) -> list[Block]:
    """Courses in which the stones across the tile's borders are the same in every tile."""
    tall, wide = size
    count = max(1, round((foot - top) / tall))
    height = (foot - top) / count
    blocks = []
    for course in range(count):
        common = rng("across", seed[0], course % 4)
        cy = foot - height * (course + 0.5)
        half = wide * (0.38 + 0.25 * common.random())
        shift = (common.random() - 0.5) * wide * 0.8
        blocks += [(shift, cy, half, height / 2, course), (T + shift, cy, half, height / 2, course)]
        dice = rng("inner", course, *seed)
        edges = _cuts(shift + half, T + shift - half, wide, dice)
        for a, b in zip(edges, edges[1:]):
            blocks.append(((a + b) / 2, cy + dice.random() - 0.5, (b - a) / 2,
                           height / 2 * (0.95 + 0.15 * dice.random()), course))
    return blocks


def _rim(pic: Picture, links: Links) -> None:
    """``Picture.outline`` for a tile: no rim where the wall goes on."""
    north, east, south, west = links
    big = Picture(T + 2, T + 2)
    big.color[1:-1, 1:-1], big.alpha[1:-1, 1:-1] = pic.color, pic.alpha
    for on, there, here in ((north, 0, 1), (south, -1, -2)):
        if on:
            big.alpha[there] = big.alpha[here]
    for on, there, here in ((west, 0, 1), (east, -1, -2)):
        if on:
            big.alpha[:, there] = big.alpha[:, here]
    big.outline(0.42, 0.14)
    pic.color = big.color[1:-1, 1:-1]


def field_wall_footprint(links: Links) -> list[tuple[int, int, int, int]]:
    """What the wall covers on the ground."""
    return [(round(x), round(y), round(w), round(h)) for x, y, w, h in _field_plan(links)]
