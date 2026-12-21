"""Global constants and configuration for Kallinos."""

import os
import sys

# ── Display ──────────────────────────────────────────────────────────────────
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
GAME_TITLE = "Kallinos — Rise of a Mortal"
GAME_VERSION = "v0.1.2"
START_MAP = "tutorial"
HOME_MAP = "kallinos_house"     # where a save wakes up whose map no longer exists

# ── Tile / Map ───────────────────────────────────────────────────────────────
TILE_SIZE = 16          # Logical tile size in pixels
SCALE = 3               # Render scale (16 × 3 = 48px on screen)
SCALED_TILE = TILE_SIZE * SCALE   # 48
PLAYER_SPEED = 120      # Pixels per second (at scale)
WALK_FRAME_MS = 150     # Walk-cycle frame duration (design.md)
TEXT_SPEED_CPS = 45     # Dialogue typewriter speed, characters per second
COMBAT_SCALE = 6        # Sprite scale in the combat view (2× exploration)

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
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
FONTS_DIR = os.path.join(ASSETS_DIR, "fonts")
IMAGES_DIR = os.path.join(ASSETS_DIR, "images")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")
DATA_DIR = os.path.join(ASSETS_DIR, "data")   # read through systems/content.py



def _user_dir() -> str:
    """Where this user's saves live (never BASE_DIR: the .exe unpacks to a temp folder)."""
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "Kallinos", "saves")


SAVE_DIR = os.environ.get("KALLINOS_SAVE_DIR") or _user_dir()   # used by systems/save.py

# ── Colors (from design.md palette) ────────────────────────────────
# Menu / UI
COLOR_MENU_BG = (15, 15, 35)         # #0F0F23
COLOR_TITLE_GOLD = (241, 196, 15)    # #F1C40F
COLOR_ACCENT_GOLD = (212, 168, 68)   # #D4A844
COLOR_BUTTON_NORMAL = (44, 62, 80)   # #2C3E50
COLOR_BUTTON_HOVER = (52, 73, 94)    # #34495E
COLOR_WHITE = (255, 255, 255)
COLOR_TEXT_DIM = (149, 165, 166)      # #95A5A6
COLOR_BLACK = (0, 0, 0)
COLOR_TEXT_DISABLED = (128, 124, 140)  # menu options that can't be chosen
COLOR_PORTRAIT_BG = (44, 36, 54)       # behind portraits in dialogue and combat

# Combat
COLOR_COMBAT_BG = (26, 26, 46)       # #1A1A2E
COLOR_PANEL_BLUE = (22, 33, 62)      # #16213E
COLOR_HP_RED = (192, 57, 43)         # #C0392B
COLOR_MP_BLUE = (41, 128, 185)       # #2980B9
COLOR_XP_GREEN = (39, 174, 96)       # #27AE60
COLOR_TEXT_LIGHT = (236, 240, 241)    # #ECF0F1

# Exploration
COLOR_OLIVE_GREEN = (107, 142, 78)   # #6B8E4E
COLOR_SAND = (232, 213, 163)         # #E8D5A3
COLOR_DEEP_SEA = (27, 79, 114)       # #1B4F72

# Dialogue box
COLOR_DIALOGUE_BG = (15, 15, 35, 230)
COLOR_DIALOGUE_BORDER = (212, 168, 68)

# Toast
COLOR_TOAST_BG = (30, 30, 50, 200)
