"""Runs story scripts: lists of JSON commands, played one at a time.

``compile_script`` checks a script and turns it into a ``Program`` when its
map is loaded, so typos show up at once and not halfway through a scene.
``ScriptRunner`` then plays the program: it runs commands until one has to
wait (for dialogue, a walk, a fight, a timer) and goes on when that is done.
The commands themselves live in ``systems/script_commands.py``.
"""

from __future__ import annotations

import difflib
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from systems.content import ContentError
from systems.script_commands import (
    BRANCH, COMMANDS, HOLD, OPTIONS, PLAYER, Command, Names, Wait,
)

if TYPE_CHECKING:
    import pygame

    from entities.character import Character
    from entities.npc import NPC
    from entities.player import Player
    from game.session import GameSession
    from states.exploration import Exploration
    from story.map_script import MapScript
    from systems.audio import Audio


class ScriptError(ContentError):
    """A script is written wrong; the message says which command and why."""


# ── Compiling ────────────────────────────────────────────────────────────────

@dataclass
class Target:
    """Where a jump goes: a step index, found from its label once all steps are known."""

    where: str
    label: str | None = None
    index: int = -1


@dataclass
class Step:
    """One checked command, ready to run."""

    name: str
    command: Command
    args: dict
    next: int = -1          # the step after this one, past any inline branches


@dataclass
class Program:
    """A checked script: its steps, flat, with every branch turned into a jump."""

    steps: list[Step] = field(default_factory=list)

    def values(self, name: str) -> list:
        """The main argument of every ``name`` command (e.g. each sound played)."""
        return [step.args[step.command.main] for step in self.steps if step.name == name]


class _Compiler:
    """Flattens nested commands into one step list and resolves the labels."""

    _JUMP = COMMANDS["goto"]

    def __init__(self, names: Names) -> None:
        self._names = names
        self._steps: list[Step] = []
        self._labels: dict[str, int] = {}
        self._targets: list[Target] = []

    def compile(self, commands: list, where: str) -> Program:
        self._block(commands, where)
        for target in self._targets:
            if target.label is not None:
                if target.label not in self._labels:
                    raise ScriptError(f"{target.where}: there is no label {target.label!r}")
                target.index = self._labels[target.label]
        return Program(self._steps)

    def _block(self, commands: list, where: str) -> None:
        if not isinstance(commands, list):
            raise ScriptError(f"{where}: expected a list of commands, not {commands!r}")
        for i, entry in enumerate(commands):
            self._command(entry, f"{where}[{i}]")

    def _command(self, entry: dict | str, where: str) -> None:
        name, spec, args = self._parse(entry, where)
        where = f"{where} ({name})"
        if name == "label":
            if args["name"] in self._labels:
                raise ScriptError(f"{where}: label {args['name']!r} is used twice")
            self._labels[args["name"]] = len(self._steps)

        step = Step(name, spec, args)
        self._steps.append(step)
        after = Target(where)       # inline branches come next in the list and jump past here
        for key, check in spec.checks.items():
            if key not in args:
                continue
            if check is BRANCH:
                args[key] = self._branch(args[key], f"{where}.{key}", after)
            elif check is OPTIONS:
                args[key] = [(option[0], self._branch(option[1], f"{where}[{i}]", after)
                              if len(option) > 1 else None)
                             for i, option in enumerate(args[key])]
        step.next = after.index = len(self._steps)

    def _branch(self, branch: str | list, where: str, after: Target) -> Target:
        """A label becomes a jump to it; a list of commands is placed right here."""
        if isinstance(branch, str):
            target = Target(where, label=branch)
            self._targets.append(target)
            return target
        target = Target(where, index=len(self._steps))
        self._block(branch, where)
        jump = Step("goto", self._JUMP, {"target": after}, next=len(self._steps) + 1)
        self._steps.append(jump)
        return target

    def _parse(self, entry: dict | str, where: str) -> tuple[str, Command, dict]:
        """Split a JSON command into (name, command, arguments), all checked."""
        if isinstance(entry, str):
            name, args = entry, {}
        elif isinstance(entry, dict) and entry:
            name, *_ = entry
            args = dict(entry)
        else:
            raise ScriptError(f"{where}: a command is an object or a word, not {entry!r}")
        spec = COMMANDS.get(name)
        if spec is None:
            close = difflib.get_close_matches(name, COMMANDS, n=1)
            hint = f", did you mean {close[0]!r}?" if close else ""
            raise ScriptError(f"{where}: unknown command {name!r}{hint}")

        where = f"{where} ({name})"
        if args:
            value = args.pop(name)
            if spec.main is None:
                raise ScriptError(f"{where}: takes no arguments, write it as \"{name}\"")
            if spec.main in args:
                raise ScriptError(f"{where}: unknown key {spec.main!r}")
            args = {spec.main: value, **args}
        unknown = args.keys() - spec.checks.keys()
        if unknown:
            raise ScriptError(f"{where}: unknown key {sorted(unknown)}, "
                              f"known are {list(spec.checks)[1:]}")
        missing = spec.required - args.keys()
        if missing:
            raise ScriptError(f"{where}: missing {sorted(missing)}")
        for key, value in args.items():
            problem = spec.checks[key](value, self._names, args)
            if problem:
                raise ScriptError(f"{where}: {problem}")
        return name, spec, args


def compile_script(commands: list, where: str, names: Names | None = None) -> Program:
    """Check a list of JSON commands and prepare it to run.

    Args:
        commands: the script as written in JSON.
        where: how error messages name it, e.g. ``"tutorial.json: intro"``.
        names: what exists on its map; left out, those names go unchecked.

    Raises:
        ScriptError: naming the script, the command's index and the problem.
    """
    return _Compiler(names or Names()).compile(commands, where)


# ── Running ──────────────────────────────────────────────────────────────────

class ScriptRunner:
    """Plays one program on the exploration map.

    Commands get the runner as their first argument: ``scene``, ``player``,
    ``session`` and ``audio`` to act on, ``actor``/``npc``/``position`` to look
    people up, ``jump``/``stop`` to steer, and ``resume`` as the callback that
    ends a ``HOLD``.
    """

    def __init__(self, program: Program, scene: Exploration, host: MapScript,
                 on_done: Callable[[], None] | None = None, once: str | None = None) -> None:
        """``once`` is the flag that keeps this script from playing a second time."""
        self.scene = scene
        self.host = host
        self.on_done = on_done
        self.done = False
        self._once = once
        self._steps = program.steps
        self._at = 0
        self._wait: Wait | None = None

    # ── For commands ─────────────────────────────────────────────────────────

    @property
    def player(self) -> Player:
        return self.scene.player

    @property
    def session(self) -> GameSession:
        return self.scene.game.session

    @property
    def audio(self) -> Audio:
        return self.scene.game.audio

    def npc(self, npc_id: str) -> NPC:
        npc = self.scene.get_npc(npc_id)
        if npc is None:
            raise ScriptError(f"There is no npc {npc_id!r} on this map right now")
        return npc

    def actor(self, who: str) -> Character:
        return self.player if who == PLAYER else self.npc(who)

    def position(self, target: str | list[int]) -> tuple[float, float]:
        """World position of a person (by id) or of a tile."""
        if isinstance(target, str):
            actor = self.actor(target)
            return actor.x, actor.y
        return self.player.tile_position(*target)

    def jump(self, target: Target | None) -> None:
        """Go on from ``target`` instead of the next command (None: no change)."""
        if target is not None:
            self._at = target.index

    def stop(self) -> None:
        self._at = len(self._steps)

    def break_off(self) -> None:
        """End early because the player got away: a ``once`` script may then play again."""
        if self._once:
            self.session.set_flag(self._once, False)
        self.stop()

    def resume(self, target: Target | None = None) -> None:
        """Whatever the script was waiting for is over: go on (at ``target``)."""
        self._wait = None
        self.jump(target)
        self.play()

    # ── For the map script ───────────────────────────────────────────────────

    def play(self) -> None:
        """Run commands until one has to wait, or the script is over."""
        while self._at < len(self._steps):
            step = self._steps[self._at]
            self._at = step.next
            args = {key + "_" if key == "else" else key: v for key, v in step.args.items()}
            outcome = step.command.run(self, **args)
            if outcome is HOLD:
                return
            if outcome is not None:
                self._wait = outcome
                return
        self.done = True
        self.host.finished(self)

    def update(self, dt: float) -> None:
        if self._wait is not None and self._wait.tick(dt):
            self.resume()

    def render(self, surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        if self._wait is not None and self._wait.draw:
            self._wait.draw(surface, cam_x, cam_y)
