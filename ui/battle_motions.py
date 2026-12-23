"""The choreography of a fight: how each action is carried out.

An action names its motion in the JSON (``"motion": "sweep"``); without one, what it does
decides (:func:`motion_for`). A :class:`Motion` is a short list of key frames: where the
fighter is at that moment, in which pose, and when his hits land. The stage plays it, the
combat screen asks it when the next hit is due. A new motion is one entry in :data:`MOTIONS`;
its poses are names from ``battle_poses`` (Kallinos) or ``creatures`` (enemies).

``near`` is the way to the other side: 0 at home, 1 within reach of a blow, below 0 back.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, NamedTuple

from systems.battle import ENEMY
from ui.battle_effects import FlungDust, KickedDust, SoundRings, SwingTrail
from ui.effects import ease_out

if TYPE_CHECKING:
    from systems.actions import Action
    from ui.battle_stage import BattleStage

Cue = Callable[["BattleStage", str], None]      # what else happens: (stage, whose motion)


def even(t: float) -> float:
    return t


def glide(t: float) -> float:
    """Starts and ends softly."""
    return t * t * (3 - 2 * t)


def rush(t: float) -> float:
    """Starts slowly and ends at full speed: into a blow."""
    return t * t


@dataclass(frozen=True)
class Key:
    """A moment of a motion. The pose lasts until the next key, the way there is eased."""

    at: int                             # ms since the motion began
    pose: str | None = None             # None: as he stands when nothing happens
    near: float = 0.0
    up: float = 0.0                     # px off the ground
    hop: float = 0.0                    # height of the arc on the way to this key
    ease: Callable[[float], float] = glide
    turned: bool = False                # with his back to the other side


class Moment(NamedTuple):
    """What a motion shows at one time."""

    pose: str | None
    near: float
    up: float
    turned: bool


@dataclass(frozen=True)
class Motion:
    """How an action looks.

    Attributes:
        keys: the key frames, in order.
        lands: when its hits (or its healing, its guard) take effect, in ms.
        cues: what else happens on the way, in order: (ms, cue).
        voice: when the action's own sound is heard, in ms.
        stays: he stays as the last key has him, until something else happens.
    """

    keys: tuple[Key, ...]
    lands: tuple[int, ...] = ()
    cues: tuple[tuple[int, Cue], ...] = ()
    voice: int = 0
    stays: bool = False

    @property
    def length(self) -> int:
        return self.keys[-1].at

    def at(self, ms: float) -> Moment:
        before = self.keys[0]
        for key in self.keys[1:]:
            if ms < key.at:
                t = max(0.0, ms - before.at) / (key.at - before.at)
                share = key.ease(t)
                return Moment(before.pose, before.near + (key.near - before.near) * share,
                              before.up + (key.up - before.up) * share + 4 * key.hop * t * (1 - t),
                              before.turned)
            before = key
        return Moment(before.pose, before.near, before.up, before.turned)

    def repeated(self, hits: int) -> Motion:
        """Long enough for this many hits: it starts over when it has too few of its own."""
        rounds = -(-hits // len(self.lands)) if self.lands else 1
        if rounds <= 1:
            return self
        starts = [number * self.length for number in range(rounds)]
        return replace(
            self, lands=tuple(start + ms for start in starts for ms in self.lands),
            keys=tuple(replace(key, at=start + key.at) for start in starts for key in self.keys),
            cues=tuple((start + ms, cue) for start in starts for ms, cue in self.cues))


# ── Cues ─────────────────────────────────────────────────────────────────────

def sound(name: str, volume: float = 1.0) -> Cue:
    return lambda stage, side: stage.play(name, volume)


def trail(stage: BattleStage, side: str) -> None:
    """The arc of a wide swing."""
    stage.add(SwingTrail(stage.time, side, stage.armed(side)))


def kick_dust(aside: float = 0) -> Cue:
    """Feet stir up the ground, ``aside`` px nearer to the other one."""
    def cue(stage: BattleStage, side: str) -> None:
        stage.add(KickedDust(stage.time, stage.spot(side, (aside, 0), grounded=True)))
    return cue


def fling_dust(stage: BattleStage, side: str) -> None:
    """The handful leaves his hand and flies into the other one's face."""
    other = stage.other(side)
    stage.add(FlungDust(stage.time, stage.spot(side, (82, 128)), stage.face(other)))


def flinch(stage: BattleStage, side: str) -> None:
    """The other one screws up his eyes."""
    stage.flinch(stage.other(side))


def sound_rings(stage: BattleStage, side: str) -> None:
    """An enemy's voice rolls over the ground, on to Kallinos."""
    stage.add(SoundRings(stage.time, stage.spot(side, (10, 0), grounded=True)))


# ── Motions ──────────────────────────────────────────────────────────────────

_TREMBLE = tuple(Key(210 + 45 * i, "croak_2" if i % 2 else "croak", 0.012 if i % 2 else 0.003)
                 for i in range(15))
_STRIDES = tuple(Key(110 * i, "run_b" if i % 2 else "run_a", -0.32 * i, hop=5, ease=even,
                     turned=True) for i in range(10))

MOTIONS: dict[str, Motion] = {
    # Kallinos: a step in, raised over the shoulder, down, carried on by the blow, back again
    "strike": Motion(
        (Key(0, "wind"), Key(120, "wind", -0.08, ease=ease_out), Key(205, "strike", 0.8, ease=rush),
         Key(235, "strike", 1.0, ease=even), Key(290, "follow", 1.05), Key(430, None, 1.05),
         Key(630, None, hop=7)),
        lands=(235,), cues=((170, sound("swing")),)),
    # Winds up with his whole body, turns around himself and can hardly stop
    "sweep": Motion(
        (Key(0, "sweep_back"), Key(170, "sweep_back", -0.17, ease=ease_out),
         Key(265, "sweep_back", -0.2), Key(325, "sweep", 0.62, ease=rush),
         Key(380, "sweep", 1.0, ease=even), Key(440, "sweep_end", 1.1),
         Key(560, "sweep_end", 1.2, up=2), Key(700, "sweep_end", 1.12), Key(740, None, 1.12),
         Key(960, None, hop=7)),
        lands=(380,), cues=((240, sound("swoosh")), (275, trail), (700, kick_dust(20)))),
    "jabs": Motion(
        (Key(0, "jab_back"), Key(120, "jab_back", 0.82), Key(150, "jab_high", 1.05, ease=rush),
         Key(205, "jab_high", 1.05), Key(235, "jab_back", 0.84), Key(305, "jab_back", 0.84),
         Key(330, "jab_low", 1.05, ease=rush), Key(385, "jab_low", 1.05),
         Key(415, "jab_back", 0.86), Key(485, "jab_back", 0.86),
         Key(510, "jab_high", 1.12, ease=rush), Key(590, "jab_high", 1.12), Key(620, None, 1.02),
         Key(800, None, hop=7)),
        lands=(150, 330, 510),
        cues=tuple((ms, sound("swing", 0.7)) for ms in (105, 285, 465))),
    "guard": Motion(
        (Key(0, "guard"), Key(110, "guard", -0.09, ease=ease_out), Key(330, None, -0.09),
         Key(480)),
        lands=(130,), cues=((60, kick_dust(-20)),)),
    # Plants his feet, holds his breath, comes up behind his guard
    "brace": Motion(
        (Key(0, "grit"), Key(130, "grit", -0.03, ease=ease_out), Key(620, "guard", -0.03),
         Key(860, None, -0.03), Key(980)),
        lands=(300, 680), cues=((40, kick_dust(-4)),)),
    "throw": Motion(
        (Key(0, "scoop"), Key(320, "scoop"), Key(385, "throw", 0.2, ease=ease_out),
         Key(660, None, 0.2), Key(860, None, hop=4)),
        lands=(615,), cues=((120, sound("dust", 0.7)), (130, kick_dust(44)),
                            (385, sound("dust")), (385, fling_dust), (610, flinch))),
    "eat": Motion(
        (Key(0), Key(70, "eat"), Key(300, "eat", -0.012), Key(400, "eat", 0.0),
         Key(500, "eat", -0.012), Key(620)),
        lands=(420,), cues=((150, sound("munch")),)),
    "flee": Motion((*_STRIDES, Key(1100, "run_a", -3.2, turned=True)), stays=True,
                   cues=((0, sound("swoosh")), (0, kick_dust(-10)))),
    "balk": Motion(
        (Key(0, "run_a", turned=True), Key(120, "run_b", -0.3, hop=5, turned=True),
         Key(240, "run_a", -0.56, hop=5, turned=True), Key(330, "guard", -0.66, ease=ease_out),
         Key(620, None, -0.66), Key(840, None, hop=5)),
        cues=((0, kick_dust(-10)), (330, kick_dust(-30)))),
    # Out of the way of a blow
    "dodge": Motion((Key(0), Key(100, None, -0.36, hop=9, ease=ease_out), Key(260, None, -0.36),
                     Key(460, None, hop=5))),
    # The fight is won: he straightens up and holds his weapon out to the wreath
    "cheer": Motion((Key(0), Key(60, "lift"), Key(240, "cheer")), stays=True),

    # Creatures: gathers himself, flies at the other one, drops down before him and hops back
    "lunge": Motion(
        (Key(0, "squat"), Key(150, "leap", -0.05, ease=ease_out),
         Key(325, "leap", 1.0, up=16, hop=44, ease=even), Key(335, "leap", 1.0, up=16),
         Key(420, "squat", 0.86, hop=5, ease=rush), Key(530, "squat", 0.86),
         Key(720, "squat", hop=38), Key(790)),
        lands=(330,), cues=((150, kick_dust(-20)), (420, kick_dust(0)),
                            (420, sound("thud", 0.4)), (720, kick_dust(-10)))),
    "lash": Motion(
        (Key(0, "gape"), Key(130, "gape", 0.4, hop=12), Key(185, "gape", 0.4),
         Key(210, "lash", 0.42), Key(235, "lash_out", 0.44, ease=even), Key(300, "lash_out", 0.44),
         Key(330, "lash", 0.42), Key(360, "gape", 0.4), Key(440, None, 0.4),
         Key(620, None, hop=12)),
        lands=(240,), voice=150),
    "swell": Motion((Key(0, "squat"), Key(120, "swell"), Key(215, "guard"), Key(520)),
                    lands=(225,)),
    "croak": Motion((Key(0, "swell"), *_TREMBLE, Key(890)), voice=200,
                    cues=((215, sound_rings), (480, flinch))),
    "hop_back": Motion((Key(0), Key(100, None, -0.2, hop=9, ease=ease_out), Key(260, None, -0.2),
                        Key(440, None, hop=5))),
    # Nothing in particular: a small hop on the spot
    "stir": Motion((Key(0), Key(140, None, hop=8), Key(220)), lands=(140,)),
}


def motion_name(action: Action, side: str) -> str:
    """The motion of an action: the one it names, else what fits to what it does."""
    if action.motion:
        return action.motion
    if side == ENEMY:
        return "lunge" if action.power else "stir"
    return "strike" if action.power else "guard" if action.guard else "stir"


def motion_for(action: Action, side: str) -> Motion:
    """How this action is carried out, with a landing for each of its hits."""
    motion = MOTIONS[motion_name(action, side)]
    return motion.repeated(action.hits) if action.power else motion
