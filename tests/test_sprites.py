"""Sprite smoke tests: every generator draws something without raising."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

import settings as s
from entities.npc import NPC
from systems import content
from systems.sprites import (
    DIRECTIONS, GROUND_TYPES, OBJECT_TYPES, PLAYER_LOOK, PORTRAIT_SIZE, WALK_FRAMES, Look,
    app_icon, battle_pose, cast_shadow, character, character_shadow, combat_backdrop,
    continue_arrow, enemy, fret_corner, interact_bubble, item, laurel,
    meander, medallion, portrait, title, wreath,
)
from systems.sprites.battle_poses import READY, STRIKE, STRUCK, WEAPONS
from systems.sprites.characters import GARMENTS, HAIR_STYLES
from systems.sprites.creatures import ENEMY_GENERATORS, ENEMY_IDLE_FRAMES, POSES
from systems.sprites.items import ITEM_GENERATORS
from systems.sprites.pixel_art import from_grid
from systems.sprites.portrait_dress import OUTFITS
from systems.sprites.portrait_faces import FACES
from systems.sprites.portrait_hair import HAIR
from systems.sprites.portraits import LIDS, MOUTHS
from systems.sprites.scatter import SCATTER, scatter
from systems.sprites.vase_dress import OUTFITS as VASE_OUTFITS
from systems.sprites.vase_hair import HAIR as VASE_HAIR
from systems.sprites.vase_portraits import vase_portrait
from systems.sprites.vase_profiles import MOODS
from ui.pixel_font import _GLYPHS
from ui.widgets import font, wrap_text

# One sensible size per object type, as used in the maps
OBJECT_SIZES = {"household_altar": (1, 1), "wattle_gate": (2, 1), "farmhouse": (7, 6),
                "terrace_wall": (8, 2), "stone_steps": (2, 2), "stone_bench": (2, 1),
                "firewood": (2, 1), "donkey": (2, 2), "house": (7, 4), "temple": (7, 6),
                "stone_wall": (8, 3), "well": (2, 2), "amphorae": (1, 1), "olive_tree": (3, 3),
                "cypress": (2, 4), "plane_tree": (7, 8), "aleppo_pine": (4, 5),
                "fig_tree": (3, 3), "bush": (1, 1), "boulder": (2, 2), "sign": (1, 1),
                "notice_board": (2, 2), "doorway": (1, 2), "rug": (3, 2), "bed": (1, 2),
                "table": (2, 1), "stool": (1, 1), "hearth": (2, 2), "shelf": (2, 2),
                "loom": (2, 2), "chest": (1, 1), "altar": (2, 2), "brazier": (1, 2),
                "column": (1, 3), "athena_statue": (3, 4), "herm": (1, 2),
                "votive_shrine": (1, 2), "bronze_tripod": (1, 2), "pithoi": (2, 2),
                "olive_press": (2, 2), "beehives": (2, 2), "grape_arbor": (3, 3),
                "market_stall": (3, 3), "vine": (1, 1), "vegetables": (4, 1)}


def has_pixels(surface: pygame.Surface) -> bool:
    """Anything drawn at all, translucent shadows included."""
    return surface.get_bounding_rect(min_alpha=1).width > 0


@pytest.mark.parametrize("type_name", sorted(OBJECT_TYPES))
def test_object_types_draw(type_name):
    kind = OBJECT_TYPES[type_name]
    geometry = ((True, False, True, False),) if kind.tiled else OBJECT_SIZES[type_name]
    for variant in range(6):
        assert has_pixels(kind.draw(*geometry, variant))
    if kind.footprint:
        assert kind.footprint(*geometry)
    if kind.shadow:
        assert kind.shadow(*geometry, 0)
    if kind.harvestable:
        assert has_pixels(kind.draw(*geometry, 0, ripe=False))
    if kind.frames > 1:
        frames = {kind.draw(*geometry, 0, frame=i) for i in range(kind.frames)}
        assert len({surface.get_size() for surface in frames}) == 1


def test_every_object_type_has_a_test_size():
    assert {name for name, kind in OBJECT_TYPES.items() if not kind.tiled} == set(OBJECT_SIZES)


@pytest.mark.parametrize("hair_style", HAIR_STYLES)
def test_characters_walk_in_all_directions(hair_style):
    look = Look(tunic=(200, 120, 80), hair_style=hair_style, bearded=True)
    sizes = {character(look, direction, frame).get_size()
             for direction in DIRECTIONS for frame in range(WALK_FRAMES + 1)}
    assert len(sizes) == 1      # every frame the same size: no jitter while walking


@pytest.mark.parametrize("outfit", sorted(GARMENTS))
def test_outfits_on_the_map(outfit):
    look = Look(tunic=(200, 120, 80), outfit=outfit, wreath=True)
    sizes = {character(look, direction, frame).get_size()
             for direction in DIRECTIONS for frame in range(WALK_FRAMES + 1)}
    assert len(sizes) == 1


def test_portraits_know_every_style_of_the_map_sprites():
    assert set(HAIR) == set(HAIR_STYLES)
    assert set(OUTFITS) == set(GARMENTS)


def test_player_look_everywhere_it_is_drawn():
    assert has_pixels(character(PLAYER_LOOK, "down_left", 1))
    assert has_pixels(character_shadow())
    assert app_icon(s.ICON_SIZE).get_size() == (s.ICON_SIZE, s.ICON_SIZE)


@pytest.mark.parametrize("face", sorted(FACES))
@pytest.mark.parametrize("bearded", (False, True))
def test_portraits_talk_and_blink(face, bearded):
    look = Look(tunic=(80, 130, 200), face=face, bearded=bearded, freckles=True)
    frames = set()
    for mouth in range(MOUTHS):
        for lids in range(LIDS):
            bust = portrait(look, mouth, lids)
            assert bust.get_size() == (PORTRAIT_SIZE,) * 2
            frames.add(pygame.image.tobytes(bust, "RGBA"))
    assert len(frames) == MOUTHS * LIDS     # every step looks different


@pytest.mark.parametrize("hair_style", sorted(HAIR))
@pytest.mark.parametrize("outfit", sorted(OUTFITS))
def test_portraits_wear_everything(hair_style, outfit):
    for extras in ({}, {"headband": (180, 60, 50), "charm": True}, {"wreath": True}):
        look = Look(tunic=(80, 130, 200), hair_style=hair_style, outfit=outfit, **extras)
        assert has_pixels(portrait(look))


def _speakers() -> dict[str, Look]:
    """Everybody who talks: the player and the people on the maps."""
    looks = {"Kallinos": PLAYER_LOOK}
    for path in sorted(Path(s.DATA_DIR, "maps").glob("*.json")):
        for npc in content.load_map(path.stem).get("npcs", []):
            looks.setdefault(npc["name"], NPC.from_data(npc).look)
    return looks


def _fills_its_frame(bust: pygame.Surface) -> bool:
    solid = pygame.mask.from_surface(bust.convert_alpha()).count()
    return bust.get_size() == (PORTRAIT_SIZE,) * 2 and solid == PORTRAIT_SIZE ** 2


@pytest.mark.parametrize("look", _speakers().values(), ids=_speakers())
def test_vase_portraits_talk_and_blink(look):
    busts = [vase_portrait(look, mouth, lids) for mouth in range(MOUTHS) for lids in range(LIDS)]
    assert all(_fills_its_frame(bust) for bust in busts)
    assert len({pygame.image.tobytes(bust, "RGB") for bust in busts}) == len(busts)


@pytest.mark.parametrize("bearded", (False, True))
@pytest.mark.parametrize("hair_style", sorted(HAIR))
@pytest.mark.parametrize("outfit", sorted(OUTFITS))
def test_vase_portraits_wear_everything(outfit, hair_style, bearded):
    look = Look(tunic=(80, 130, 200), hair_style=hair_style, outfit=outfit, bearded=bearded,
                headband=(180, 60, 50), charm=True, wreath=True)
    assert hair_style in VASE_HAIR and outfit in VASE_OUTFITS
    assert _fills_its_frame(vase_portrait(look))


@pytest.mark.parametrize("mood", sorted(MOODS))
def test_vase_portraits_show_moods(mood):
    calm = pygame.image.tobytes(vase_portrait(PLAYER_LOOK), "RGB")
    assert pygame.image.tobytes(vase_portrait(PLAYER_LOOK, mood=mood), "RGB") != calm


@pytest.mark.parametrize("pose", (READY, STRIKE, STRUCK))
def test_kallinos_fights_with_every_weapon(pose):
    bare = battle_pose(PLAYER_LOOK, pose)
    assert has_pixels(cast_shadow(bare))
    for weapon in WEAPONS:
        armed = battle_pose(PLAYER_LOOK, pose, weapon)
        assert armed.get_size() == bare.get_size()      # he stays put when the pose changes
        assert pygame.image.tobytes(armed, "RGBA") != pygame.image.tobytes(bare, "RGBA")


def test_enemies_and_items():
    for enemy_id in ENEMY_GENERATORS:
        for frame in range(ENEMY_IDLE_FRAMES[enemy_id]):
            assert has_pixels(enemy(enemy_id, frame))
        idle = enemy(enemy_id)
        for pose in POSES:                              # poses share the idle frame's canvas
            assert enemy(enemy_id, pose=pose).get_size() == idle.get_size()
    assert has_pixels(enemy("not_drawn_yet"))           # placeholder blob
    for item_id in ITEM_GENERATORS:
        assert has_pixels(item(item_id))
    assert item("not_drawn_yet") is None                # callers fall back to a color


@pytest.mark.parametrize("tile_id", sorted(i for i, kind in GROUND_TYPES.items() if kind.draw))
def test_ground_types_draw(tile_id):
    kind = GROUND_TYPES[tile_id]
    for surround in ((False,) * 8, (True,) * 8, (True, False, False, True) * 2):
        for roll in range(5):
            assert kind.draw(surround, roll).get_size() == (s.TILE, s.TILE)


@pytest.mark.parametrize("kind", sorted(SCATTER))
def test_scatter_draws_small_and_never_the_same_twice(kind):
    pieces = [scatter(kind, variant) for variant in range(SCATTER[kind])]
    assert all(has_pixels(piece) and piece.get_width() <= s.TILE for piece in pieces)
    assert len({pygame.image.tobytes(piece, "RGBA") for piece in pieces}) == len(pieces)


def test_tiles_icons_and_scenes():
    for surface in (interact_bubble(), continue_arrow(), laurel(), laurel(flip=True),
                    title.sky(), title.sea(), title.islands(), title.headland(),
                    title.foreground(), title.logo(), title.gull(0), title.cloud(40, 1)):
        assert has_pixels(surface)
    backdrop = combat_backdrop((190, 410), (566, 252))
    assert backdrop.get_size() == (s.SCREEN_WIDTH, s.SCREEN_HEIGHT)


def test_ornaments():
    assert has_pixels(wreath()) and has_pixels(medallion(20, 2))
    assert fret_corner(True, False).get_size() == fret_corner(False, True).get_size()
    for width in (60, 485, s.SCREEN_WIDTH):             # whole turns, never wider than asked
        assert width - meander(10).get_width() < meander(width).get_width() <= width


def test_ragged_grids_are_rejected():
    with pytest.raises(ValueError):
        from_grid(["ab", "a"], {"a": (0, 0, 0), "b": (9, 9, 9)})


def test_pixel_font_draws_every_glyph():
    small = font(20)
    for ch in _GLYPHS:
        assert small.render(ch).get_height() == small.get_height()
    assert small.size("") == (0, small.get_height())
    assert small.render("ж").get_size() == small.render("?").get_size()   # unknown → "?"
    assert font(30).scale > small.scale


def test_wrap_text_fits_the_width():
    text = "A fat, hissing frog the size of a cat stares back at you."
    wrapped = wrap_text(text, font(30), 300)
    assert len(wrapped) > 1
    assert " ".join(wrapped) == text
    assert all(font(30).size(line)[0] <= 300 for line in wrapped)
