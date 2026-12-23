"""Player entity with movement and collision."""

from __future__ import annotations

import functools
from dataclasses import replace

import pygame

import settings as s
from entities.character import Character
from systems import content, controls, progression
from systems.inventory_system import Inventory
from systems.sprites import PLAYER_LOOK, Look


@functools.cache
def hero_look(level: int) -> Look:
    """What Kallinos looks like at a level: his face grows up with the stages of his life."""
    return replace(PLAYER_LOOK, age=progression.stage(level)["age"])


class Player(Character):
    """The player character on the exploration map."""

    REACH = s.TILE // 2   # how far in front of the feet interactions reach
    DIAGONAL_GRACE_MS = 90       # keep a diagonal facing while one key is let go first
    DIAGONAL = 0.7071            # 1/sqrt(2): diagonal steps are no faster than straight ones
    CRIT_CHANCE = 0.06
    # Attributes a save file stores (all plain JSON values)
    SAVED_STATS = ("max_hp", "hp", "attack", "defense", "speed", "max_menos", "level", "xp",
                   "drachma", "skills")
    _FACING_STEP = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0),
                    "up_left": (-0.7, -0.7), "up_right": (0.7, -0.7),
                    "down_left": (-0.7, 0.7), "down_right": (0.7, 0.7)}

    def __init__(self, tile_x: float, tile_y: float) -> None:
        super().__init__(tile_x, tile_y, PLAYER_LOOK)

        # Stats (growth per level is in combat.json, see systems/progression.py)
        self.name = "Kallinos"
        self.type = "mortal"
        self.max_hp = 35
        self.hp = 35
        self.attack = 3
        self.defense = 1
        self.speed = 5              # turn order in combat (walking speed is ``walk_speed``)
        self.crit_chance = self.CRIT_CHANCE
        self.max_menos = 10         # battle fury: every fight starts without any
        self.level = 1
        self.xp = 0                 # toward the next level
        self.drachma = 0
        self.skills: list[str] = progression.skills_at(self.level)   # known skill ids

        self.inventory = Inventory()
        self._diagonal_grace = 0.0

    @property
    def xp_to_next(self) -> int:
        """What it takes to get from this level to the next one, from the level's start."""
        return progression.xp_to_next(self.level)

    @property
    def attack_power(self) -> int:
        """Attack including everything equipped."""
        return self.attack + self.inventory.bonus("attack")

    @property
    def defense_power(self) -> int:
        """Defense including everything equipped."""
        return self.defense + self.inventory.bonus("defense")

    @property
    def look(self) -> Look:
        return hero_look(self.level)

    @property
    def stature(self) -> float:
        """He grows with his deeds, from a boy to somebody people look up to."""
        return progression.stage(self.level)["stature"]

    @property
    def weapon_id(self) -> str | None:
        """What he holds in a fight; None: his bare fists."""
        weapon = self.inventory.weapon
        return weapon["id"] if weapon else None

    def learn_skill(self, skill_id: str) -> bool:
        """Add a skill (level up, story); False if it was known already."""
        if skill_id not in content.skills():
            raise KeyError(f"Unknown skill id {skill_id!r}")
        if skill_id in self.skills:
            return False
        self.skills.append(skill_id)
        return True

    def handle_input(self, keys: pygame.key.ScancodeWrapper, dt: float,
                     collisions: list[pygame.Rect]) -> None:
        """Move the player based on held keys, respecting collisions."""
        dist = self.walk_speed * (dt / 1000.0)
        step_x, step_y = controls.movement(keys)
        dx, dy = step_x * dist, step_y * dist

        self.moving = bool(dx or dy)
        if self.moving:
            facing = self.facing_for(dx, dy)
            if "_" in facing:
                self._diagonal_grace = self.DIAGONAL_GRACE_MS
            elif self._diagonal_grace > 0 and facing in self.facing.split("_"):
                facing = self.facing          # releasing a diagonal: hold the pose
            self.facing = facing
        self._diagonal_grace = max(0.0, self._diagonal_grace - dt)

        if dx and dy:
            dx *= self.DIAGONAL
            dy *= self.DIAGONAL

        # Move X then Y separately for sliding along walls
        self.x += dx
        if self._collides(collisions):
            self.x -= dx

        self.y += dy
        if self._collides(collisions):
            self.y -= dy

        self.update_animation(dt)

    def reach_rect(self) -> pygame.Rect:
        """The area in front of the player that interactions can reach."""
        dx, dy = self._FACING_STEP[self.facing]
        ahead = self.rect.move(round(dx * self.REACH), round(dy * self.REACH))
        return ahead.inflate(self.REACH // 2, self.REACH // 2)

    def stop(self) -> None:
        """Halt the walk cycle (e.g. when a cutscene takes control)."""
        self.moving = False
        self.update_animation(0)

    def _collides(self, collisions: list[pygame.Rect]) -> bool:
        return self.rect.collidelist(collisions) != -1
