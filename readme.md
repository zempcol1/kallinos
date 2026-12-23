# Kallinos — Rise of a Mortal

A 2D turn-based RPG set in Ancient Greece. Start as a nobody from the village
of Kyrillos, armed with a stick, and rise to legend and beyond.
Built with Python and pygame-ce; all art, music and sound are generated in code.

<p align="center">
  <img src="docs/prologue.png" width="49%" alt="The prologue: a black-figure vase frieze of the Muse playing her lyre">
  <img src="docs/village.png" width="49%" alt="Kallinos and Elder Theron in the shade of the plane tree by the village well">
</p>

## Quick start

Requires Python 3.12+.

```bash
pip install pygame-ce numpy
python main.py
```

The art is being redrawn at one resolution; `python main.py corner` opens the first corner
of the village in the new look.

## Windows executable

To get a single `Kallinos.exe` that runs on any Windows PC without Python:

```bash
pip install pygame-ce numpy pyinstaller
python build_exe.py
```

The game is written to `dist/Kallinos.exe`; copy it anywhere and double-click.
Rebuild after changing the game.

## Tests

```bash
pip install pytest
pytest
```

The suite plays the tutorial without a window, checks the combat rules and
makes sure every data file and sprite loads.

## Controls

| Key               | Action                                 |
|-------------------|----------------------------------------|
| WASD / Arrows     | Move (also diagonally), navigate menus |
| E / Enter         | Interact                               |
| Enter / Space / E | Confirm, advance dialogue              |
| ESC               | Pause menu (items, save...), step back |
| M                 | Sound on / off                         |
| F11               | Full screen on / off                   |

## What's playable

- **Prologue:** an invocation to the Muse, told along a painted Greek vase.
- **Tutorial:** the garden, Niko's disappearance, figs picked from the fig
  trees, the olive-wood branch, and a turn-based fight with the Vátrachos (a
  very large frog).
- **The next morning:** Kallinos' house, Kyrillos village and the Temple of
  Athena, with a first quest from Elder Theron.
- **Combat:** skills paid for with Menos (battle fury), status effects, enemies
  with their own moves, level ups.
- **Music:** lyre, pipes and frame drum. The title theme is the Seikilos epitaph,
  the oldest complete song that survives from antiquity.
- **Pause menu:** items, equipment, status, quests, three save slots plus
  auto-save, volume and text speed.

Next up: the harbor, the olive grove, a market with a shop, side quests, and
the rest of Act I.
