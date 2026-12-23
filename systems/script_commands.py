"""The commands story scripts are written in, one small function each.

A command is a JSON object whose **first key** names it; the value is its main
argument and further keys are options::

    {"move": "niko", "path": [[17, 6], [17, 9]]}

Commands without arguments are plain strings: ``"fade_out"``, ``"end"``.

To add a command, write a function with the ``@command`` decorator. Its
parameters are the JSON keys (the first one is the value of the command key;
those without a default are required), and the decorator says how each is
checked when the script is loaded. It returns nothing to go straight on,
a ``Wait`` to be ticked every frame until done, or ``HOLD`` when something
else will call ``run.resume()``.
"""

from __future__ import annotations

import inspect
import math
from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import settings as s
from systems import audio, conditions, content
from systems.sprites import DIRECTIONS, MOODS
from ui.effects import draw_motes, draw_veil

if TYPE_CHECKING:
    import pygame

    from entities.character import Character
    from entities.npc import NPC
    from systems.script_runner import ScriptRunner, Target

PLAYER = "player"           # stands for Kallinos wherever a script names a person
HOLD = object()             # returned by commands that end with a ``run.resume()`` callback


@dataclass
class Wait:
    """What a command waits for: ``tick(dt)`` runs every frame until it returns True."""

    tick: Callable[[float], bool]
    draw: Callable[[pygame.Surface, int, int], None] | None = None   # (surface, cam_x, cam_y)


def timed(ms: float, step: Callable[[float], None] | None = None,
          draw: Callable[[pygame.Surface, int, int], None] | None = None) -> Wait:
    """Wait ``ms``; ``step`` gets the time passed (never more than ``ms``) every frame."""
    passed = 0.0

    def tick(dt: float) -> bool:
        nonlocal passed
        passed = min(ms, passed + dt)
        if step:
            step(passed)
        return passed >= ms

    return Wait(tick, draw)


# ── Checking arguments when a script is loaded ───────────────────────────────

@dataclass
class Names:
    """What scripts may refer to on their map; None means "not known, don't check"."""

    npcs: Collection[str] | None = None
    props: Collection[str] | None = None
    zones: Collection[str] | None = None
    scripts: Collection[str] | None = None


# check(value, names, all arguments) -> what is wrong with the value, or None
Check = Callable[[object, Names, dict], str | None]


def _expect(what: str, test: Callable[[object], bool]) -> Check:
    return lambda value, names, args: None if test(value) else f"expected {what}, not {value!r}"


def _known(what: str, options: Callable[[Names], Collection[str] | None]) -> Check:
    """The value must be one of the names ``options`` returns."""
    def check(value: object, names: Names, args: dict) -> str | None:
        known = options(names)
        if not isinstance(value, str):
            return f"expected {what}, not {value!r}"
        return None if known is None or value in known else f"unknown {what} {value!r}"
    return check


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0


def _is_tile(value: object) -> bool:
    return isinstance(value, list) and len(value) == 2 and all(map(_is_number, value))


def _is_line(value: object) -> bool:
    return isinstance(value, list) and len(value) in (2, 3) and \
        all(isinstance(v, str) for v in value)


def _is_list_of(test: Callable[[object], bool]) -> Callable[[object], bool]:
    return lambda value: isinstance(value, list) and bool(value) and all(map(test, value))


def _check_condition(value: object, names: Names, args: dict) -> str | None:
    try:
        items = conditions.validate(value)
    except conditions.ConditionError as error:
        return str(error)
    unknown = items - content.items().keys()
    return f"unknown item {sorted(unknown)} in the condition" if unknown else None


def _check_map(value: object, names: Names, args: dict) -> str | None:
    try:
        content.load_map(value)
    except content.ContentError as error:
        return str(error)
    return None


def _check_spawn(value: object, names: Names, args: dict) -> str | None:
    spawns = content.load_map(args["to_map"]).get("spawns", {})
    return None if value in list(spawns) else f"map {args['to_map']!r} has no spawn {value!r}"


def _check_facing_target(value: object, names: Names, args: dict) -> str | None:
    if value in DIRECTIONS or _is_tile(value):
        return None
    return ACTOR(value, names, args)


def _check_line(value: object, names: Names, args: dict) -> str | None:
    """Who says what, and how they look while they say it: ``["Niko", "Ha!", "laughing"]``."""
    if not _is_line(value):
        return f'expected a line ["Speaker", "text"] or ["Speaker", "text", "mood"], not {value!r}'
    unknown = set(value[2:]) - MOODS.keys()
    return f"unknown mood {unknown.pop()!r}, there is {', '.join(MOODS)}" if unknown else None


def _check_lines(value: object, names: Names, args: dict) -> str | None:
    if not _is_list_of(_is_line)(value):
        return f'expected lines [["Speaker", "text"], ...], not {value!r}'
    return next(filter(None, (_check_line(line, names, args) for line in value)), None)


def _check_camera_target(value: object, names: Names, args: dict) -> str | None:
    return None if _is_tile(value) else ACTOR(value, names, args)


TEXT = _expect("text", lambda v: isinstance(v, str))
VALUE = _expect("true/false, a number or text", lambda v: isinstance(v, (bool, int, str)))
SWITCH = _expect("true or false", lambda v: isinstance(v, bool))
NUMBER = _expect("a number", _is_number)
AMOUNT = _expect("a whole number", lambda v: isinstance(v, int) and not isinstance(v, bool))
HEALING = _expect('a whole number or "full"',
                  lambda v: v == "full" or isinstance(v, int) and not isinstance(v, bool))
COLOR = _expect("[r, g, b]", lambda v: isinstance(v, list) and len(v) == 3)
TILE = _expect("a tile [x, y]", _is_tile)
PATH = _expect("a list of tiles [x, y]", _is_list_of(_is_tile))
FACING = _known("direction", lambda names: DIRECTIONS)
NPC_ID = _known("npc", lambda names: names.npcs)
ACTOR = _known("person", lambda names: None if names.npcs is None else {PLAYER, *names.npcs})
PROP = _known("map object id", lambda names: names.props)
ZONE = _known("trigger", lambda names: names.zones)
SCRIPT = _known("script", lambda names: names.scripts)
ITEM = _known("item", lambda names: content.items().keys())
SKILL = _known("skill", lambda names: content.skills().keys())
ENEMY = _known("enemy", lambda names: content.enemies().keys())
TRACK = _known("music track", lambda names: audio.TRACK_NAMES)
LINE = _check_line
LINES = _check_lines
CONDITION = _check_condition
MAP = _check_map
SPAWN = _check_spawn
FACING_TARGET = _check_facing_target
CAMERA_TARGET = _check_camera_target


def BRANCH(value: object, names: Names, args: dict) -> str | None:
    """Where to go on: a label's name, or a list of commands to run there and then."""
    return None if isinstance(value, (str, list)) else \
        f"expected a label or a list of commands, not {value!r}"


def OPTIONS(value: object, names: Names, args: dict) -> str | None:
    """Choices: ``["text"]`` to simply go on, or ``["text", branch]``."""
    ok = isinstance(value, list) and len(value) >= 2 and all(
        isinstance(option, list) and len(option) in (1, 2) and isinstance(option[0], str)
        and isinstance(option[-1], (str, list)) for option in value)
    return None if ok else 'expected at least two options ["text", branch]'


# ── The registry ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Command:
    """A command's function and its JSON keys, in order (the first is the main argument)."""

    run: Callable
    checks: dict[str, Check] = field(default_factory=dict)
    required: frozenset[str] = frozenset()

    @property
    def main(self) -> str | None:
        return next(iter(self.checks), None)


COMMANDS: dict[str, Command] = {}


def command(name: str, /, **checks: Check) -> Callable[[Callable], Callable]:
    """Register a function as a script command; ``checks`` maps its parameters to kinds.

    A trailing underscore (``else_``) keeps Python keywords usable as JSON keys.
    """
    def register(func: Callable) -> Callable:
        params = list(inspect.signature(func).parameters.values())[1:]     # without ``run``
        if [p.name for p in params] != list(checks):
            raise TypeError(f"Script command {name!r}: checks don't match its parameters")
        required = frozenset(p.name.rstrip("_") for p in params if p.default is p.empty)
        COMMANDS[name] = Command(func, {k.rstrip("_"): c for k, c in checks.items()}, required)
        return func
    return register


# ── Flow ─────────────────────────────────────────────────────────────────────

@command("label", name=TEXT)
def _label(run: ScriptRunner, name: str) -> None:
    """A place to jump to; does nothing itself."""


@command("goto", target=BRANCH)
def _goto(run: ScriptRunner, target: Target) -> None:
    run.jump(target)


@command("end")
def _end(run: ScriptRunner) -> None:
    run.stop()


@command("if", condition=CONDITION, then=BRANCH, else_=BRANCH)
def _if(run: ScriptRunner, condition: dict, then: Target | None = None,
        else_: Target | None = None) -> None:
    run.jump(then if run.session.check(condition) else else_)


@command("run", script=SCRIPT)
def _run_script(run: ScriptRunner, script: str) -> object:
    """Play another script of this map, then go on here."""
    run.scene.run_script(script, run.resume)
    return HOLD


@command("wait", ms=NUMBER)
def _wait(run: ScriptRunner, ms: float) -> Wait:
    return timed(ms)


# ── Talking ──────────────────────────────────────────────────────────────────

@command("say", lines=LINES)
def _say(run: ScriptRunner, lines: list[list[str]]) -> object:
    run.scene.push_dialogue([tuple(line) for line in lines], run.resume)
    return HOLD


@command("choice", options=OPTIONS, ask=LINE)
def _choice(run: ScriptRunner, options: list[tuple[str, Target | None]], ask: list[str]) -> object:
    """Ask a question; each option may lead somewhere, else the script just goes on."""
    run.scene.push_choice(tuple(ask), [text for text, _ in options],
                          lambda index: run.resume(options[index][1]))
    return HOLD


@command("toast", text=TEXT)
def _toast(run: ScriptRunner, text: str) -> None:
    run.scene.show_toast(text)


# ── Story state, items, stats ────────────────────────────────────────────────

@command("set_flag", flag=TEXT, value=VALUE)
def _set_flag(run: ScriptRunner, flag: str, value: bool | int | str = True) -> None:
    run.session.set_flag(flag, value)


@command("add_to_flag", flag=TEXT, amount=AMOUNT)
def _add_to_flag(run: ScriptRunner, flag: str, amount: int = 1) -> None:
    """Count something up (or down): enemies beaten, people helped..."""
    run.session.set_flag(flag, run.session.get_flag(flag, 0) + amount)


@command("give_item", item=ITEM, count=AMOUNT, quiet=SWITCH)
def _give_item(run: ScriptRunner, item: str, count: int = 1, quiet: bool = False) -> None:
    for _ in range(count):
        data = run.scene.give_item(item)
    if not quiet:
        amount = f" x{count}" if count > 1 else ""
        run.scene.show_toast(f"Received {data['name']}{amount}")
        run.audio.play("pickup")


@command("take_item", item=ITEM, count=AMOUNT)
def _take_item(run: ScriptRunner, item: str, count: int = 1) -> None:
    for _ in range(count):
        run.player.inventory.remove_item(item)


@command("give_xp", amount=AMOUNT)
def _give_xp(run: ScriptRunner, amount: int) -> None:
    run.scene.give_xp(amount)


@command("learn_skill", skill=SKILL)
def _learn_skill(run: ScriptRunner, skill: str) -> None:
    """A combat skill the story teaches."""
    if run.player.learn_skill(skill):
        run.scene.show_toast(f"Learned {content.skills()[skill]['name']}")
        run.audio.play("chime")


@command("heal", amount=HEALING)
def _heal(run: ScriptRunner, amount: int | str = "full") -> None:
    player = run.player
    player.hp = player.max_hp if amount == "full" else min(player.max_hp, player.hp + amount)
    run.audio.play("heal")


# ── People ───────────────────────────────────────────────────────────────────

@command("move", who=ACTOR, path=PATH, wait=SWITCH)
def _move(run: ScriptRunner, who: str, path: list[list[int]], wait: bool = True) -> Wait | None:
    """Walk through tiles, ignoring collisions. ``wait: false`` goes on meanwhile."""
    actor = run.actor(who)
    actor.walk(path)
    return Wait(lambda dt: not actor.walking) if wait else None


@command("place", who=ACTOR, at=TILE, facing=FACING)
def _place(run: ScriptRunner, who: str, at: list[int], facing: str | None = None) -> None:
    actor = run.actor(who)
    actor.place(*at)
    actor.facing = facing or actor.facing


@command("face", who=ACTOR, to=FACING_TARGET)
def _face(run: ScriptRunner, who: str, to: str | list[int]) -> None:
    """Look in a direction ("up_left"), at a person or at a tile."""
    actor = run.actor(who)
    if isinstance(to, str) and to in DIRECTIONS:
        actor.facing = to
    else:
        actor.face_towards(*run.position(to))


@command("show", who=NPC_ID, ms=NUMBER)
def _show(run: ScriptRunner, who: str, ms: float = 0) -> Wait | None:
    npc = run.npc(who)
    npc.visible = True
    return _fade_npc(npc, 0, 255, ms) if ms else None


@command("hide", who=NPC_ID, ms=NUMBER)
def _hide(run: ScriptRunner, who: str, ms: float = 0) -> Wait | None:
    npc = run.npc(who)
    if not ms:
        npc.visible = False
        return None

    def gone() -> None:
        npc.visible = False
        npc.alpha = 255

    return _fade_npc(npc, 255, 0, ms, gone)


def _fade_npc(npc: NPC, start: int, end: int, ms: float,
              then: Callable[[], None] | None = None) -> Wait:
    npc.alpha = start

    def step(passed: float) -> None:
        npc.alpha = int(start + (end - start) * passed / ms)
        if passed >= ms and then:
            then()

    return timed(ms, step)


FALL_GRAVITY = 0.004            # px per ms²


@command("drop", who=ACTOR, tiles=NUMBER)
def _drop(run: ScriptRunner, who: str, tiles: float) -> Wait:
    """Fall onto the current spot from ``tiles`` above it (out of a tree, off a roof)."""
    actor: Character = run.actor(who)
    actor.lift = tiles * s.TILE
    speed = 0.0

    def tick(dt: float) -> bool:
        nonlocal speed
        speed += FALL_GRAVITY * dt
        actor.lift = max(0.0, actor.lift - speed * dt)
        return actor.lift <= 0

    return Wait(tick)


@command("step_back", zone=ZONE)
def _step_back(run: ScriptRunner, zone: str) -> None:
    """Put the player back where they stood before walking into a trigger zone."""
    run.player.x, run.player.y = run.host.safe_spot(zone)


# ── Screen, camera, sound ────────────────────────────────────────────────────

@command("fade_out")
def _fade_out(run: ScriptRunner) -> object:
    """To black; it stays black until ``fade_in``, ``warp`` or ``title_card``."""
    run.scene.fade_out(run.resume)
    return HOLD


@command("fade_in")
def _fade_in(run: ScriptRunner) -> object:
    run.scene.fade_in(run.resume)
    return HOLD


@command("flash", ms=NUMBER, color=COLOR)
def _flash(run: ScriptRunner, ms: float = 250, color: list[int] | None = None) -> Wait:
    """The screen lights up in one color and clears again."""
    left = 1.0

    def step(passed: float) -> None:
        nonlocal left
        left = 1 - passed / ms

    return timed(ms, step, lambda surface, cam_x, cam_y: draw_veil(
        surface, 255 * left, tuple(color or s.COLOR_WHITE)))


SHAKE_STEP_MS = 50


@command("shake", ms=NUMBER, strength=NUMBER)
def _shake(run: ScriptRunner, ms: float = 300, strength: float = 2) -> Wait:
    """Shake the camera by ``strength`` logical pixels, calming down toward the end."""
    def step(passed: float) -> None:
        side = 1 if int(passed // SHAKE_STEP_MS) % 2 else -1
        reach = round(strength * (1 - passed / ms)) * s.SCALE
        run.host.camera_offset = (side * reach, 0)

    return timed(ms, step)


@command("camera_pan", to=CAMERA_TARGET, ms=NUMBER)
def _camera_pan(run: ScriptRunner, to: str | list[int], ms: float = 800) -> Wait:
    """Glide the camera to a person or tile. It returns to the player when the script ends."""
    start_x, start_y = run.host.camera_focus or (run.player.x, run.player.y)
    end_x, end_y = run.position(to)

    def step(passed: float) -> None:
        t = passed / ms if ms else 1.0
        t = t * t * (3 - 2 * t)         # smoothstep: eases in and out
        run.host.camera_focus = (start_x + (end_x - start_x) * t,
                                 start_y + (end_y - start_y) * t)

    return timed(ms, step)


SHIMMER_PULSE_MS = 300.0
SHIMMER_SETTLE_MS = 250.0       # the glow dies down at the end
SHIMMER_MOTES = 14
SHIMMER_RISE_MS = 1600
SHIMMER_START = 0.55            # motes rise from this height of the sprite
SHIMMER_SWAY = s.SCALE * 2


@command("shimmer", thing=PROP, ms=NUMBER)
def _shimmer(run: ScriptRunner, thing: str, ms: float) -> Wait:
    """Athena's sign: a map object pulses gold and motes drift up out of it."""
    prop = run.scene.tile_map.get_prop(thing)
    time = 0.0

    def step(passed: float) -> None:
        nonlocal time
        time = passed
        settle = min(1.0, (ms - passed) / SHIMMER_SETTLE_MS)
        prop.glow = abs(math.sin(passed / SHIMMER_PULSE_MS)) * settle

    def draw(surface: pygame.Surface, cam_x: int, cam_y: int) -> None:
        rect = prop.rect.move(-cam_x, -cam_y)
        rise = rect.h * SHIMMER_START
        draw_motes(surface, (rect.left, rect.top + rise), (rect.w, rise), time,
                   count=SHIMMER_MOTES, rise_ms=SHIMMER_RISE_MS, sway=SHIMMER_SWAY,
                   glints=True, snap=True)

    return timed(ms, step, draw)


@command("play_sfx", sound=TEXT, volume=NUMBER)
def _play_sfx(run: ScriptRunner, sound: str, volume: float = 1.0) -> None:
    run.audio.play(sound, volume)


@command("play_music", track=TRACK)
def _play_music(run: ScriptRunner, track: str) -> None:
    run.scene.set_music(track)


@command("stop_music")
def _stop_music(run: ScriptRunner) -> None:
    run.scene.set_music(None)


# ── Fights and leaving the map ───────────────────────────────────────────────

@command("start_combat", enemy=ENEMY, can_flee=SWITCH, hint=TEXT, on_win=BRANCH, on_flee=BRANCH)
def _start_combat(run: ScriptRunner, enemy: str, can_flee: bool = True, hint: str | None = None,
                  on_win: Target | None = None, on_flee: Target | None = None) -> Wait:
    """Fight. A win goes on (or to ``on_win``); fleeing breaks the script off unless ``on_flee``.

    Defeat leaves for the Game Over screen, so the script never hears of it.
    """
    run.scene.start_combat(enemy, can_flee, hint, on_victory=lambda: run.resume(on_win))

    def fled(dt: float) -> bool:
        # The map only gets frames again once combat has closed; a win has resumed by then
        if on_flee is None:
            run.break_off()
        run.jump(on_flee)
        return True

    return Wait(fled)


@command("warp", to_map=MAP, spawn=SPAWN)
def _warp(run: ScriptRunner, to_map: str, spawn: str | None = None) -> object:
    """Fade out and arrive on another map. The script ends here."""
    run.scene.change_map(to_map, spawn)
    return HOLD


@command("title_card", title=TEXT, to_map=MAP, spawn=SPAWN, subtitle=TEXT)
def _title_card(run: ScriptRunner, title: str, to_map: str, spawn: str | None = None,
                subtitle: str = "") -> object:
    """A full-screen chapter card, then another map. The script ends here."""
    run.scene.game.state_machine.change("title_card", {
        "title": title,
        "subtitle": subtitle,
        "next_state": "exploration",
        "next_params": {"map": to_map, "spawn": spawn},
    })
    return HOLD
