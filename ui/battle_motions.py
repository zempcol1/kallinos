"""The choreography of a fight: how each action is carried out.

An action names its motion in the JSON (``"motion": "sweep"``); without one, what it does
decides (:func:`motion_for`). A :class:`Motion` is a short list of key frames: where the
fighter is at that moment, in which pose, and when his hits land. The stage plays it, the
combat screen asks it when the next hit is due. A new motion is one entry in :data:`MOTIONS`;
its poses are names from ``battle_poses`` (Kallinos) or ``creatures`` (enemies).

``near`` is the way to the other side: 0 at home, 1 where a blow touches, below 0 back. When
the fighter ``leaves``, it is the way out of the picture.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, NamedTuple

from systems.battle import ENEMY
from ui.battle_effects import FlungDust, KickedDust, SwingTrail, Voice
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
        leaves: he goes out of the picture, not to the other one.
    """

    keys: tuple[Key, ...]
    lands: tuple[int, ...] = ()
    cues: tuple[tuple[int, Cue], ...] = ()
    voice: int = 0
    stays: bool = False
    leaves: bool = False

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
    """The sickle of a wide swing, partly behind his body."""
    for beside in (False, True):
        stage.add(SwingTrail(stage.time, side, stage.armed(side), beside))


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


def voice(stage: BattleStage, side: str) -> None:
    """An enemy's voice comes out of its open mouth, on to Kallinos."""
    stage.add(Voice(stage.time, stage.spot(side, stage.sides[side].figure.mouth)))


# ── Motions ──────────────────────────────────────────────────────────────────

_TREMBLE = tuple(Key(210 + 45 * i, "croak_2" if i % 2 else "croak", 0.012 if i % 2 else 0.003)
                 for i in range(15))
_STRIDES = tuple(Key(110 * i, "run_b" if i % 2 else "run_a", 0.1 * i, hop=5, ease=even,
                     turned=True) for i in range(10))

MOTIONS: dict[str, Motion] = {
    # Kallinos: runs up, winds up over his shoulder, down, carried on by the blow, back again
    "strike": Motion(
        (Key(0, "run_b"), Key(55, "run_a", 0.14, ease=even), Key(140, "wind", 0.6, ease=even),
         Key(215, "raise", 0.84), Key(255, "strike", 0.97, ease=even), Key(275, "strike", 1.0),
         Key(335, "follow", 1.0), Key(440, "back", 1.02), Key(640, None, hop=8)),
        lands=(275,), cues=((205, sound("swing")),)),
    # Winds up with his whole body, runs, turns around himself and can hardly stop
    "sweep": Motion(
        (Key(0, "sweep_back"), Key(170, "sweep_back", -0.17, ease=ease_out),
         Key(225, "run_a", -0.18), Key(320, "sweep", 0.7, ease=rush),
         Key(375, "sweep", 1.0, ease=even), Key(435, "sweep_end", 1.06),
         Key(550, "sweep_end", 1.16, up=2), Key(680, "sweep_end", 1.1), Key(720, "back", 1.1),
         Key(930, None, hop=9)),
        lands=(375,), cues=((230, sound("swoosh")), (318, trail), (680, kick_dust(20)))),
    "jabs": Motion(
        (Key(0, "run_b"), Key(50, "charge", 0.14, ease=even), Key(130, "jab_back", 0.78, ease=even),
         Key(155, "jab_high", 1.08, ease=rush), Key(210, "jab_high", 1.08),
         Key(240, "jab_back", 0.9), Key(305, "jab_back", 0.9), Key(330, "jab_low", 1.16, ease=rush),
         Key(385, "jab_low", 1.16), Key(415, "jab_back", 0.98), Key(480, "jab_back", 0.98),
         Key(505, "jab_high", 1.2, ease=rush), Key(590, "jab_high", 1.2), Key(620, "back", 1.12),
         Key(810, None, hop=8)),
        lands=(155, 330, 505),
        cues=tuple((ms, sound("swing", 0.7)) for ms in (110, 285, 460))),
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
         Key(660, "back", 0.2), Key(840, None, hop=5)),
        lands=(615,), cues=((120, sound("dust", 0.7)), (130, kick_dust(44)),
                            (385, sound("dust")), (385, fling_dust), (610, flinch))),
    "eat": Motion(
        (Key(0), Key(70, "eat"), Key(300, "eat", -0.012), Key(400, "eat", 0.0),
         Key(500, "eat", -0.012), Key(620)),
        lands=(420,), cues=((150, sound("munch")),)),
    "flee": Motion((*_STRIDES, Key(1100, "run_a", 1.0, turned=True)), stays=True, leaves=True,
                   cues=((0, sound("swoosh")), (0, kick_dust(-10)))),
    "balk": Motion(
        (Key(0, "run_a", turned=True), Key(120, "run_b", -0.3, hop=5, turned=True),
         Key(240, "run_a", -0.56, hop=5, turned=True), Key(330, "guard", -0.66, ease=ease_out),
         Key(620, "run_b", -0.66), Key(730, "run_a", -0.33, ease=even), Key(840, ease=even)),
        cues=((0, kick_dust(-10)), (330, kick_dust(-30)))),
    # Out of the way of a blow
    "dodge": Motion((Key(0, "back"), Key(100, "guard", -0.36, hop=10, ease=ease_out),
                     Key(270, "run_b", -0.36), Key(440, ease=even))),
    # The fight is won: he straightens up and holds his weapon out to the wreath
    "cheer": Motion((Key(0), Key(60, "lift"), Key(240, "cheer")), stays=True),

    # Creatures: gathers himself, flies at the other one, drops down before him and hops back
    "lunge": Motion(
        (Key(0, "squat"), Key(150, "leap"), Key(325, "leap", 1.0, up=16, hop=44, ease=even),
         Key(375, "leap", 1.0, up=16), Key(440, "squat", 0.88, ease=rush),
         Key(550, "hop", 0.88), Key(740, "squat", hop=40, ease=even), Key(820)),
        lands=(330,), cues=((150, kick_dust(-20)), (440, kick_dust(0)),
                            (440, sound("thud", 0.4)), (740, kick_dust(-10)))),
    "lash": Motion(
        (Key(0, "squat"), Key(60, "hop"), Key(180, "gape", 0.38, hop=16, ease=even),
         Key(235, "gape", 0.38), Key(260, "lash", 0.4), Key(285, "lash_out", 0.42, ease=even),
         Key(350, "lash_out", 0.42), Key(380, "lash", 0.4), Key(410, "gape", 0.38),
         Key(480, "squat", 0.38), Key(530, "hop", 0.38), Key(660, "squat", hop=16, ease=even),
         Key(730)),
        lands=(290,), voice=200),
    "swell": Motion((Key(0, "squat"), Key(120, "swell"), Key(215, "guard"), Key(520)),
                    lands=(225,)),
    "croak": Motion((Key(0, "swell"), *_TREMBLE, Key(890)), voice=200,
                    cues=((215, voice), (215 + 370, flinch))),
    "hop_back": Motion((Key(0, "hop"), Key(110, "squat", -0.2, hop=14), Key(270, "hop", -0.2),
                        Key(400, "squat", hop=14, ease=even), Key(470))),
    # Beaten: a moment to understand it, then he turns round and leaves in three leaps
    "hop_away": Motion(
        (Key(0), Key(140, "squat", turned=True), Key(270, "leap", turned=True),
         Key(520, "squat", 0.31, hop=24, ease=even, turned=True),
         Key(620, "leap", 0.31, turned=True),
         Key(870, "squat", 0.62, hop=24, ease=even, turned=True),
         Key(960, "leap", 0.62, turned=True),
         Key(1220, "leap", 1.0, hop=24, ease=even, turned=True)),
        stays=True, leaves=True,
        cues=((270, kick_dust(0)), (520, sound("thud", 0.3)), (870, sound("thud", 0.2)))),
    # Nothing in particular: half a step ahead and back
    "stir": Motion((Key(0), Key(140, None, 0.05), Key(280)), lands=(140,)),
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
