"""Global constants and configuration for Kallinos."""

import os
import sys

# Read by numpy when it is imported. Otherwise its matrix library sets aside about 480 MB for
# one thread per processor core, and nothing we multiply is big enough to need them.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

# ── Display ──────────────────────────────────────────────────────────────────
# The canvas everything is drawn on. The window shows it enlarged by a whole number
# (2 = full HD, see game/display.py), so all art shares one pixel size.
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 540
FPS = 60
LONGEST_FRAME_MS = 100      # after a hitch the game goes on from where it was, without a leap
THREAD_SWITCH_S = 0.001     # painting ahead makes way for the next frame this quickly
GAME_TITLE = "Kallinos — Rise of a Mortal"
GAME_VERSION = "v0.1.2"
START_MAP = "tutorial"
HOME_MAP = "kallinos_house"     # where a save wakes up whose map no longer exists

# ── Tile / Map ───────────────────────────────────────────────────────────────
TILE = 32               # A map tile in canvas pixels
PLAYER_SPEED = 84       # Canvas pixels per second
WALK_FRAME_MS = 85      # One of the six frames of the walk
TEXT_SPEED_CPS = 45     # Dialogue typewriter speed, characters per second

# ── Audio (synthesized in code, see systems/sound/) ──────────────────────────
AUDIO_RATE = 22050      # Hz, mono 16-bit
AUDIO_BUFFER = 512
MUSIC_VOLUME = 0.5
SFX_VOLUME = 0.8
SOUNDSCAPE_VOLUME = 0.6
ICON_SIZE = 64          # Window icon size in pixels

# ── Paths ────────────────────────────────────────────────────────────────────
# A bundled build (build_exe.py) unpacks the code and assets into sys._MEIPASS
BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
DEBUG = not hasattr(sys, "_MEIPASS")          # F1 starts anywhere in the story; not in the .exe
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
DATA_DIR = os.path.join(ASSETS_DIR, "data")   # read through systems/content.py


def _user_dir() -> str:
    """Where this user's saves live (never BASE_DIR: the .exe unpacks to a temp folder)."""
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "Kallinos", "saves")


SAVE_DIR = os.environ.get("KALLINOS_SAVE_DIR") or _user_dir()   # used by systems/save.py

# ── Colors ───────────────────────────────────────────────────────────────────
# The interface is painted like Greek pottery: orange clay and cream on black
# glaze (frames and ornaments: systems/sprites/ornaments.py)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_GLAZE = (27, 19, 17)
COLOR_ACCENT_GOLD = (212, 138, 78)     # clay lines: frames, rules, idle selection
COLOR_TITLE_GOLD = (252, 208, 112)     # headings and the selected option
COLOR_SAND = (236, 212, 170)           # labels and options
COLOR_TEXT_LIGHT = (250, 240, 218)     # values and running text
COLOR_TEXT_DIM = (184, 162, 142)       # hints
COLOR_TEXT_DISABLED = (146, 126, 114)  # menu options that can't be chosen
COLOR_RULE = (104, 60, 42)             # quiet dividing lines
COLOR_NICHE = (54, 38, 33)             # behind pictures of items: thin glaze

COLOR_HP_RED = (206, 66, 50)
COLOR_MP_BLUE = (74, 134, 186)
COLOR_XP_GOLD = (222, 160, 84)

COLOR_DIALOGUE_BG = (*COLOR_GLAZE, 248)
COLOR_TOAST_BG = (*COLOR_GLAZE, 232)
