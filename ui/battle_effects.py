"""What flies and flashes around the fighters: sparks, dust, trails, a loud voice.

Every effect is a small object that draws itself for ``LIFE_MS``; the stage keeps those that
are alive. Those that are ``below`` lie under the fighters, the others in front of them.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

import settings as s
from systems.sprites.battle_air import (
    ARC_STEPS, CLOUD_STEPS, CLUMPS, KICK_STEPS, TRAIL_STEPS, dust_clump, dust_cloud, kicked_dust,
    swing_trail, voice_arc,
)
from ui.effects import ease_out

if TYPE_CHECKING:
    from ui.battle_stage import BattleStage

Spot = tuple[float, float]
_SPREAD = 0.618                 # golden-ratio step: even, without a pattern


def paint_ahead() -> None:
    """Paint every picture that the effects use."""
    for paint, steps in ((dust_cloud, CLOUD_STEPS), (dust_clump, CLUMPS),
                         (kicked_dust, KICK_STEPS), (voice_arc, ARC_STEPS)):
        for step in range(steps):
            paint(step)
    for step in range(len(TRAIL_STEPS)):
        for reach in SwingTrail.REACH.values():
            for beside in (False, True):
                swing_trail(step, reach, beside)


class Effect:
    """Something seen for a moment."""

    LIFE_MS = 300
    below = False

    def __init__(self, born: float) -> None:
        self.born = born

    def over(self, now: float) -> bool:
        return now - self.born >= self.LIFE_MS

    def draw(self, surface: pygame.Surface, stage: BattleStage) -> None:
        raise NotImplementedError


class Spark(Effect):
    """Where a hit lands: slim rays that let go of the middle, and flecks thrown further out."""

    LIFE_MS = 260
    EDGE = (74, 40, 34)
    RAYS = 9
    REACH = 34
    FLECKS = 14

    def __init__(self, born: float, pos: Spot, strong: bool = False) -> None:
        super().__init__(born)
        self._pos = pos
        self._reach = self.REACH * (2 if strong else 1)

    def draw(self, surface: pygame.Surface, stage: BattleStage) -> None:
        t = (stage.time - self.born) / self.LIFE_MS
        x, y = self._pos
        rays = []
        for i in range(self.RAYS):
            a = i * math.tau / self.RAYS + 0.3
            far = self._reach * (0.65 + 0.35 * (i % 2)) * ease_out(t * 1.4)
            near, wide = far * min(0.95, 0.12 + t), 3.6 * (1 - t)
            cos, sin, middle = math.cos(a), math.sin(a), near + (far - near) * 0.35
            rays.append([(round(x + cos * along - sin * aside), round(y + sin * along
                                                                     + cos * aside))
                         for along, aside in ((near, 0), (middle, wide), (far, 0),
                                              (middle, -wide))])
        for ray in rays:
            pygame.draw.polygon(surface, self.EDGE, ray, 3)
        for ray in rays:
            pygame.draw.polygon(surface, s.COLOR_WHITE if t < 0.4 else s.COLOR_TITLE_GOLD, ray)
        for i in range(self.FLECKS):
            a, speed = i * 2.4, 0.8 + 0.7 * (i * _SPREAD % 1)
            far = self._reach * speed * ease_out(t)
            size = 2 if i % 3 and t < 0.6 else 1
            surface.fill(s.COLOR_TITLE_GOLD if i % 2 else s.COLOR_WHITE,
                         (round(x + math.cos(a) * far),
                          round(y + math.sin(a) * far + 14 * t * t), size, size))


class SwingTrail(Effect):
    """The sickle behind the end of a weapon that is swung all around: half of it, see below."""

    LIFE_MS = 180
    REACH = {True: 176, False: 96}      # with a weapon, with bare fists

    def __init__(self, born: float, side: str, armed: bool, beside: bool) -> None:
        super().__init__(born)
        self._side, self._reach, self._beside = side, self.REACH[armed], beside
        self.below = not beside

    def draw(self, surface: pygame.Surface, stage: BattleStage) -> None:
        step = int((stage.time - self.born) / self.LIFE_MS * len(TRAIL_STEPS))
        trail = swing_trail(step, self._reach, self._beside)
        surface.blit(trail, trail.get_rect(midbottom=stage.stands_at(self._side)))


class KickedDust(Effect):
    """Dust that feet stir up."""

    LIFE_MS = 440

    def __init__(self, born: float, pos: Spot) -> None:
        super().__init__(born)
        self._pos = pos

    def draw(self, surface: pygame.Surface, stage: BattleStage) -> None:
        dust = kicked_dust(int((stage.time - self.born) / self.LIFE_MS * KICK_STEPS))
        x, y = self._pos
        surface.blit(dust, dust.get_rect(midbottom=(round(x), round(y) + 8)))


class FlungDust(Effect):
    """A handful of dust: flies at its target, bursts there, hangs and sinks."""

    LIFE_MS = 1400
    FLIGHT_MS = 230
    ARC = 26                            # px it flies higher than straight
    FOLLOW_MS = 34                      # from one clump to the next
    GRAINS = 60
    GRAIN_COLORS = ((240, 222, 180), (206, 176, 130), (166, 132, 94))

    def __init__(self, born: float, start: Spot, target: Spot) -> None:
        super().__init__(born)
        self._start, self._target = start, target

    def _along(self, fly: float) -> Spot:
        (x0, y0), (x1, y1) = self._start, self._target
        return (x0 + (x1 - x0) * fly,
                y0 + (y1 - y0) * fly - 4 * self.ARC * fly * (1 - fly))

    def draw(self, surface: pygame.Surface, stage: BattleStage) -> None:
        age = stage.time - self.born
        if age < self.FLIGHT_MS + CLUMPS * self.FOLLOW_MS:
            for clump in reversed(range(CLUMPS)):
                fly = (age - self.FOLLOW_MS * clump) / self.FLIGHT_MS
                if 0 <= fly < 1:
                    dust = dust_clump(clump)
                    surface.blit(dust, dust.get_rect(center=self._along(fly)))
        if age >= self.FLIGHT_MS:
            t = (age - self.FLIGHT_MS) / (self.LIFE_MS - self.FLIGHT_MS)
            cloud = dust_cloud(min(CLOUD_STEPS - 1, int(t ** 0.75 * CLOUD_STEPS)))
            surface.blit(cloud, cloud.get_rect(center=self._target))
        for i in range(self.GRAINS):                        # grains fan out, and fall sooner
            even = i * _SPREAD % 1
            fly = (age - 90 * even) / self.FLIGHT_MS
            if not 0 <= fly < 1 + 0.5 * even:
                continue
            x, y = self._along(fly)
            aside = ((i * 0.377) % 1 - 0.5) * 58 * fly
            surface.fill(self.GRAIN_COLORS[i % 3], (round(x), round(y + aside + 9 * fly * fly),
                                                    2, 1 + (i % 3 == 0)))


class Voice(Effect):
    """A voice so loud that it can be seen: arc after arc leaves the open mouth to the left."""

    below = True
    ARCS, GAP_MS, WAY_MS = 4, 125, 430
    LIFE_MS = (ARCS - 1) * GAP_MS + WAY_MS

    def __init__(self, born: float, mouth: Spot) -> None:
        super().__init__(born)
        self._mouth = round(mouth[0]), round(mouth[1])

    def draw(self, surface: pygame.Surface, stage: BattleStage) -> None:
        for number in range(self.ARCS):
            t = (stage.time - self.born - number * self.GAP_MS) / self.WAY_MS
            if 0 <= t < 1:
                arc = voice_arc(int(t * ARC_STEPS))
                surface.blit(arc, arc.get_rect(midright=self._mouth))
