# Kallinos: Rise of a Mortal

A 2D turn-based RPG set in Ancient Greece. Start as a nobody from the village
of Kyrillos, armed with a stick, and rise to legend and beyond.
Built with Python and pygame-ce; all art, music and sound are generated in code.

<p align="center">
  <img src="docs/title.png" width="49%" alt="Title screen: a boy with an olive branch on a cliff, the sun setting into the sea below a temple">
  <img src="docs/prologue.png" width="49%" alt="The prologue: a black-figure vase frieze of the Muse playing her lyre">
  <img src="docs/coast.png" width="49%" alt="Kallinos on the jetty of Kyrillos, beside the fisherman's hut and a boat with painted eyes">
  <img src="docs/combat.png" width="49%" alt="A fight: Kallinos raises his olive branch against a very large frog">
</p>

## Quick start

Requires Python 3.12 or newer.

```bash
pip install pygame-ce numpy
python main.py
```

## Controls

| Key               | Action                                            |
|-------------------|---------------------------------------------------|
| WASD / Arrows     | Walk (also diagonally), choose in menus           |
| E / Enter         | Talk, pick up, look at things                     |
| E / Enter / Space | Confirm, go on in a dialogue                      |
| Esc               | Pause menu (items, save, settings), step back     |
| Mouse             | Click in menus, fights and dialogue; right = back |
| M                 | Sound on / off                                    |
| F11               | Full screen on / off                              |

## What's playable

- **Prologue:** an invocation to the Muse, told along a painted Greek vase.
- **Tutorial:** the garden, Niko's disappearance, figs picked from the fig
  trees, the olive-wood branch, and a turn-based fight with the Vátrachos (a
  very large frog).
- **The next morning:** Kallinos' house, the village of Kyrillos from its olive
  press down to the beach, and the painted Temple of Athena, with a first quest
  from Elder Theron.
- **Combat:** skills paid for with Menos (battle fury), status effects, enemies
  with their own moves, level ups.
- **Music:** lyre, pipes and frame drum. The title theme is the Seikilos epitaph,
  the oldest complete song that survives from antiquity.
- **Pause menu:** items, equipment, status, quests, three save slots plus
  auto-save, volume and text speed.

Next up: the harbor, the olive grove, a market with a shop, side quests, and
the rest of Act I.

## For the curious

- The game has no picture or sound files: every sprite, tune and letter is drawn or
  played by the code in `systems/sprites/`, `systems/sound/` and `ui/pixel_font.py`.
- The story is data: maps, dialogue, quests, enemies and items are JSON files in
  `assets/data/`.
- **F1** starts anywhere in the story, with a hero of any level, and
  `python main.py village` goes straight to a map. Neither touches your auto-save.
- The tests play the story without a window, check the combat rules and make sure
  that every map, sprite and sound works. They take about a minute:

  ```bash
  pip install pytest
  pytest
  ```

## Windows executable

To get a single `Kallinos.exe` that runs on any Windows PC without Python:

```bash
pip install pygame-ce numpy pyinstaller
python build_exe.py
```

The game is written to `dist/Kallinos.exe`; copy it anywhere and double-click.
Rebuild after changing the game. (F1 is switched off in it.)
