"""Map atmosphere: light, drifting leaves, butterflies and walking dust.

Configured by the map JSON's optional ``"ambience"`` block::

    {"tint": [255, 232, 196], "glow": true, "vignette": true,
     "leaves": true, "butterflies": 3}

``tint`` multiplies the world's colors (time of day), ``glow`` adds warm low
sunlight from the top-left, falling in soft shafts with pollen floating in
them, ``vignette`` darkens the corners a little. (``daylight``, how the sun falls into a room
and how dim it is elsewhere, is painted by ``systems/interior.py``.)
Objects whose type has a ``smoke`` point (altar, roof vent) send up a thread of smoke.
Particles live in world space; the light is applied in screen space after
the world is drawn and before the HUD.
"""

from __future__ import annotations

import math
import random

import pygame

import settings as s
from entities.prop import Prop
from systems.sprites.palette import tone
from systems.sprites.pixel_art import cached, from_grid

# Light is built at low resolution, then smoothly scaled to the screen
_LIGHT_RES = (s.SCREEN_WIDTH // 8, s.SCREEN_HEIGHT // 8)
_GLOW = (66, 42, 8)                   # strongest added light, at the top-left corner
_SHAFTS = ((0.30, 0.10), (0.56, 0.07), (0.80, 0.12), (1.08, 0.06))   # (angle, half width) rad
_SHAFT_SOURCE = (-0.12, -0.18)        # where the light comes from, in screen sizes
_SHADE = 0.45                         # glow left between the shafts
_VIGNETTE = 0.82                      # brightness left in the far corners

_LEAF_COLORS = ((156, 170, 112), (192, 202, 150), (118, 140, 88))
_LEAF_EVERY_MS = (900, 2600)          # per tree on screen
_LEAF_FALL = 0.035                    # px per ms
_LEAF_SIZE = (4, 2)                   # px, lying flat
_LEAF_REST_MS = 2200                  # lying on the ground before fading out
_BUTTERFLY_COLORS = ((248, 244, 228), (246, 210, 90), (232, 140, 72), (150, 170, 230))
_BUTTERFLY_FRAMES = (["WW...WW", "WWWkWWW", ".WWkWW.", "..wkw.."],        # wings open, shut
                     ["..WW", ".WWW", ".WWk", "..wk"])
_BUTTERFLY_BODY = (60, 44, 36)
_BUTTERFLY_SPEED = 0.06               # px per ms
_BUTTERFLY_RANGE = s.TILE * 2
_BUTTERFLY_NEAR = 8                   # px from its goal: time for a new one
_FLAP_MS = 110
_POLLEN = 34                          # specks on screen on a sunny map
_POLLEN_COLOR = (255, 236, 168)
_POLLEN_LEVELS = (40, 90, 150, 210)   # alpha steps a speck glints through
_POLLEN_DRIFT = (0.010, 0.004)        # px per ms
_POLLEN_GLINT_MS = 900
_DUST_MS = 420
_DUST_COLOR = (214, 196, 152)
_DUST_SIZE = 3                        # px; a puff doubles while it fades

_SMOKE_EVERY_MS = (170, 420)
_SMOKE_MS = 4200
_SMOKE_COLOR = (222, 214, 206)
_SMOKE_RISE = 0.011                   # px per ms
_SMOKE_DRIFT = 0.006                  # px per ms, with the breeze
_SMOKE_SIZE = (1, 6)                  # radius of a puff, young and old
_SMOKE_ALPHA = 105

_LEAF_TREES = {"olive_tree", "fig_tree", "plane_tree"}


@cached
def _butterfly(color: tuple[int, int, int], frame: int) -> pygame.Surface:
    return from_grid(_BUTTERFLY_FRAMES[frame], {"W": color, "w": tone(color, -0.35),
                                                "k": _BUTTERFLY_BODY})


class Ambience:
    """Light and small life for one map; owned by the exploration state."""

    def __init__(self, config: dict, props: list[Prop], seed: str) -> None:
        self._rng = random.Random(seed)
        self._light_mult = self._build_mult(config)
        self._light_add = self._build_glow() if config.get("glow") else None
        self._trees = [p for p in props if p.type in _LEAF_TREES] if config.get("leaves") \
            else []
        self._leaf_timers = [self._rng.uniform(*_LEAF_EVERY_MS) for _ in self._trees]
        self._leaves: list[dict] = []
        self._dust: list[list] = []          # [x, y, age, dx]
        self._fires = [(p.rect.x + p.kind.smoke[0], p.rect.y + p.kind.smoke[1])
                       for p in props if p.kind.smoke]
        self._smoke_timers = [0.0] * len(self._fires)
        self._smoke: list[list] = []         # [x, y, age, phase]
        self._pollen = [(self._rng.uniform(0, s.SCREEN_WIDTH),
                         self._rng.uniform(0, s.SCREEN_HEIGHT), self._rng.uniform(0, math.tau))
                        for _ in range(_POLLEN if config.get("glow") else 0)]
        self._pollen_offset = (0, 0)         # the camera, so specks hang in the world
        self._time = 0.0
        homes = [p.rect.center for p in props if p.type in ("bush", "fig_tree")]
        self._butterflies = []
        for i in range(config.get("butterflies", 0) if homes else 0):
            home = homes[i * 3 % len(homes)]
            self._butterflies.append({
                "home": home, "pos": [home[0], home[1] - s.TILE],
                "target": home, "color": _BUTTERFLY_COLORS[i % len(_BUTTERFLY_COLORS)],
                "phase": self._rng.random() * 1000,
            })

    # ── Light ────────────────────────────────────────────────────────────────

    @staticmethod
    def _build_mult(config: dict) -> pygame.Surface | None:
        tint = config.get("tint")
        if not tint and not config.get("vignette"):
            return None
        tint = tint or (255, 255, 255)
        small = pygame.Surface(_LIGHT_RES)
        w, h = _LIGHT_RES
        for y in range(h):
            for x in range(w):
                k = 1.0
                if config.get("vignette"):
                    d = math.hypot((x / w - 0.5) * 2, (y / h - 0.5) * 2) / math.sqrt(2)
                    k = 1 - (1 - _VIGNETTE) * d ** 2
                small.set_at((x, y), tuple(min(255, int(c * k)) for c in tint))
        return pygame.transform.smoothscale(small, (s.SCREEN_WIDTH, s.SCREEN_HEIGHT))

    @staticmethod
    def _build_glow() -> pygame.Surface:
        """Low sun from the top-left: brightest in a few slanting shafts."""
        small = pygame.Surface(_LIGHT_RES)
        w, h = _LIGHT_RES
        source_x, source_y = _SHAFT_SOURCE
        for y in range(h):
            for x in range(w):
                fade = max(0.0, 1 - math.hypot(x / w, y / h) / 1.25) ** 1.4
                angle = math.atan2(y / h - source_y, x / w - source_x)
                shaft = max(math.exp(-((angle - at) / width) ** 2) for at, width in _SHAFTS)
                k = fade * (_SHADE + (1 - _SHADE) * shaft)
                small.set_at((x, y), tuple(int(c * k) for c in _GLOW))
        return pygame.transform.smoothscale(small, (s.SCREEN_WIDTH, s.SCREEN_HEIGHT))

    def render_light(self, surface: pygame.Surface) -> None:
        """Time-of-day light over the world (call before drawing the HUD)."""
        if self._light_mult is not None:
            surface.blit(self._light_mult, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        if self._light_add is not None:
            surface.blit(self._light_add, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        self._render_pollen(surface)

    # ── Particles ────────────────────────────────────────────────────────────

    def dust(self, x: float, y: float) -> None:
        """A small puff kicked up by a footstep at world position (x, y)."""
        for side in (-1, 1):
            self._dust.append([x + side * _DUST_SIZE, y, 0.0, side * 0.012])

    def update(self, dt: float, view: pygame.Rect) -> None:
        """Advance particles; ``view`` is the visible world rect (spawns only there)."""
        self._time += dt
        for i, tree in enumerate(self._trees):
            if not view.colliderect(tree.rect):
                continue
            self._leaf_timers[i] -= dt
            if self._leaf_timers[i] <= 0:
                self._leaf_timers[i] = self._rng.uniform(*_LEAF_EVERY_MS)
                self._spawn_leaf(tree)
        for leaf in self._leaves:
            if leaf["y"] < leaf["ground"]:
                leaf["y"] = min(leaf["ground"], leaf["y"] + _LEAF_FALL * dt)
                leaf["x"] += math.sin(self._time / 380 + leaf["phase"]) * 0.03 * dt
            else:
                leaf["rest"] += dt
        self._leaves = [leaf for leaf in self._leaves if leaf["rest"] < _LEAF_REST_MS]
        for puff in self._dust:
            puff[2] += dt
            puff[0] += puff[3] * dt
            puff[1] -= 0.01 * dt
        self._dust = [p for p in self._dust if p[2] < _DUST_MS]
        for fly in self._butterflies:
            self._move_butterfly(fly, dt)
        self._update_smoke(dt, view)

    def _update_smoke(self, dt: float, view: pygame.Rect) -> None:
        near = view.inflate(0, s.TILE * 6)
        for i, fire in enumerate(self._fires):
            self._smoke_timers[i] -= dt
            if self._smoke_timers[i] <= 0 and near.collidepoint(fire):
                self._smoke_timers[i] = self._rng.uniform(*_SMOKE_EVERY_MS)
                self._smoke.append([*fire, 0.0, self._rng.random() * math.tau])
        for puff in self._smoke:
            puff[2] += dt
            puff[1] -= _SMOKE_RISE * dt
            puff[0] += (_SMOKE_DRIFT + 0.006 * math.sin(self._time / 900 + puff[3])) * dt
        self._smoke = [puff for puff in self._smoke if puff[2] < _SMOKE_MS]

    def _spawn_leaf(self, tree: Prop) -> None:
        crown = tree.rect.inflate(-tree.rect.w // 4, -tree.rect.h // 2)
        crown.top = tree.rect.top + tree.rect.h // 6
        self._leaves.append({
            "x": self._rng.uniform(crown.left, crown.right),
            "y": self._rng.uniform(crown.top, crown.bottom),
            "ground": tree.depth + self._rng.uniform(-s.TILE, s.TILE * 0.5),
            "color": self._rng.choice(_LEAF_COLORS),
            "phase": self._rng.random() * math.tau,
            "rest": 0.0,
        })

    def _move_butterfly(self, fly: dict, dt: float) -> None:
        x, y = fly["pos"]
        tx, ty = fly["target"]
        dist = math.hypot(tx - x, ty - y)
        if dist < _BUTTERFLY_NEAR:
            hx, hy = fly["home"]
            fly["target"] = (hx + self._rng.uniform(-_BUTTERFLY_RANGE, _BUTTERFLY_RANGE),
                             hy - s.TILE + self._rng.uniform(-_BUTTERFLY_RANGE / 2,
                                                                     _BUTTERFLY_RANGE / 2))
            return
        step = _BUTTERFLY_SPEED * dt
        wobble = math.sin((self._time + fly["phase"]) / 90) * 0.6
        fly["pos"][0] += (tx - x) / dist * step
        fly["pos"][1] += (ty - y) / dist * step + wobble * step

    def _render_pollen(self, surface: pygame.Surface) -> None:
        """Specks of pollen hanging in the warm air, glinting as they turn."""
        speck = pygame.Surface((1, 1))
        speck.fill(_POLLEN_COLOR)
        cam_x, cam_y = self._pollen_offset
        for x, y, phase in self._pollen:
            glint = math.sin(self._time / _POLLEN_GLINT_MS + phase)
            if glint <= 0:
                continue
            x += self._time * _POLLEN_DRIFT[0] + math.sin(self._time / 1700 + phase) * 14 - cam_x
            y += self._time * _POLLEN_DRIFT[1] + math.sin(self._time / 1300 + phase) * 9 - cam_y
            speck.set_alpha(_POLLEN_LEVELS[int(glint * (len(_POLLEN_LEVELS) - 0.01))])
            surface.blit(speck, (round(x % s.SCREEN_WIDTH), round(y % s.SCREEN_HEIGHT)))

    def render(self, surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        """Leaves, dust, smoke and butterflies, in world space."""
        for leaf in self._leaves:
            alpha = 1 - leaf["rest"] / _LEAF_REST_MS
            x, y = round(leaf["x"] - cam_x), round(leaf["y"] - cam_y)
            spin = int((self._time / 260 + leaf["phase"]) % 2) if leaf["rest"] == 0 else 0
            size = _LEAF_SIZE if spin == 0 else _LEAF_SIZE[::-1]
            color = tuple(int(c * (0.6 + 0.4 * alpha)) for c in leaf["color"])
            if alpha > 0.15:
                surface.fill(color, (x, y, *size))
        self._pollen_offset = (cam_x, cam_y)
        for x, y, age, _ in self._dust:
            t = age / _DUST_MS
            size = _DUST_SIZE + round(t * _DUST_SIZE)
            puff = pygame.Surface((size, size), pygame.SRCALPHA)
            pygame.draw.ellipse(puff, (*_DUST_COLOR, int(150 * (1 - t))), puff.get_rect())
            surface.blit(puff, puff.get_rect(center=(round(x - cam_x), round(y - cam_y))))
        for x, y, age, _ in self._smoke:
            t = age / _SMOKE_MS
            radius = round(_SMOKE_SIZE[0] + (_SMOKE_SIZE[1] - _SMOKE_SIZE[0]) * t)
            alpha = int(_SMOKE_ALPHA * min(1.0, t * 8) * (1 - t) ** 1.3 / 8) * 8
            puff = pygame.Surface((radius * 2 + 1, radius * 2 + 1), pygame.SRCALPHA)
            pygame.draw.circle(puff, (*_SMOKE_COLOR, alpha), (radius, radius), radius)
            surface.blit(puff, puff.get_rect(center=(round(x - cam_x), round(y - cam_y))))
        for fly in self._butterflies:
            x, y = round(fly["pos"][0] - cam_x), round(fly["pos"][1] - cam_y)
            sprite = _butterfly(fly["color"], int((self._time + fly["phase"]) // _FLAP_MS) % 2)
            surface.blit(sprite, sprite.get_rect(center=(x, y)))
