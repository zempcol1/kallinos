"""Sprite smoke tests: every generator draws something without raising."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path

import pygame
import pytest

import settings as s
from entities.npc import NPC
from states.main_menu import MainMenu
from systems import content, progression
from systems.sprites import (
    DIRECTIONS, MOODS, OBJECT_TYPES, PLAYER_LOOK, PORTRAIT_SIZE, WALK_FRAMES, Look,
    app_icon, arrowhead, battle_air, battle_pose, cast_shadow, character, character_shadow,
    combat_backdrop, continue_arrow, enemy, fret_corner, interact_bubble, item, laurel, meander,
    medallion, portrait, title, wreath,
)
from systems.sprites.backdrops import PLACES, in_front
from systems.sprites.battle_poses import _STANCES, POSES, WEAPONS, reach
from systems.sprites.characters import GARMENTS
from systems.sprites.coiffures import BEARDS as MAP_BEARDS, HAIR as MAP_HAIR
from systems.sprites.creatures import CREATURES, creature, enemy_frames
from systems.sprites.items import ITEM_GENERATORS
from systems.sprites.lettering import gilded, letter_faces
from systems.sprites.pixel_art import from_grid
from systems.sprites.portrait_beards import BEARDS
from systems.sprites.portrait_dress import OUTFITS
from systems.sprites.portrait_faces import MARKS
from systems.sprites.portrait_hair import HAIR
from systems.sprites.portrait_profiles import NOSES, face_of
from systems.sprites.portraits import LIDS, MOUTHS
from systems.sprites.scatter import SCATTER, scatter
from ui.battle_stage import BattleStage
from ui.pixel_font import _GLYPHS
from ui.widgets import font, wrap_text

# One sensible size per object type, as used in the maps
OBJECT_SIZES = {"temple_steps": (4, 2), "ash_altar": (3, 2), "votive_column": (1, 3),
                "water_basin": (1, 2), "kore": (1, 2), "household_altar": (1, 1),
                "wattle_gate": (2, 1), "farmhouse": (7, 6), "terrace_wall": (8, 2),
                "stone_steps": (2, 2), "stone_bench": (2, 1), "firewood": (2, 1), "donkey": (2, 2),
                "temple": (11, 10), "well": (2, 2), "amphorae": (1, 1),
                "olive_tree": (3, 3), "cypress": (2, 4), "plane_tree": (7, 8),
                "aleppo_pine": (4, 5), "fig_tree": (3, 3), "bush": (1, 1), "boulder": (2, 2),
                "notice_board": (2, 2), "rug": (3, 2), "bed": (2, 3), "table": (2, 1),
                "stool": (1, 1), "hearth": (3, 3), "shelf": (3, 3), "loom": (3, 4),
                "chest": (2, 2), "brazier": (1, 3), "column": (1, 4),
                "athena_statue": (4, 6), "herm": (1, 2), "votive_shrine": (1, 2),
                "bronze_tripod": (1, 2), "pithoi": (2, 2), "olive_press": (3, 3),
                "beehives": (2, 2), "grape_arbor": (3, 3), "market_stall": (3, 3), "vine": (1, 1),
                "vegetables": (4, 1), "puddle": (2, 1), "cart": (3, 2),
                "drying_rack": (2, 1), "trough": (2, 1),
                "baskets": (1, 1), "goat": (2, 2), "hens": (1, 1), "dog": (1, 1), "cat": (1, 1),
                "potters_house": (8, 6), "weavers_house": (6, 6), "tower_house": (6, 8),
                "fishers_house": (7, 6), "gabled_house": (6, 7), "stable": (5, 4),
                "wool_basket": (1, 1), "toys": (1, 1), "lampstand": (1, 2), "grain_jars": (2, 2),
                "quern": (1, 1), "wall_window": (2, 2), "wall_niche": (1, 2), "wall_pegs": (2, 2),
                "temple_curtain": (5, 5), "offering_table": (3, 2), "wall_gifts": (2, 4),
                "peplos_stand": (1, 2), "small_bronzes": (2, 2), "offering_chest": (1, 1),
                "fishing_boat": (5, 2), "jetty": (5, 2), "drying_net": (3, 3),
                "anchor_stones": (1, 1), "threshing_floor": (5, 4), "straw_heap": (2, 2)}


LARGE = 30          # tiles: painting one of these takes long, and there are few of them


def has_pixels(surface: pygame.Surface) -> bool:
    """Anything drawn at all, translucent shadows included."""
    return surface.get_bounding_rect(min_alpha=1).width > 0


def differ(surfaces: Iterable[pygame.Surface]) -> bool:
    """Whether no two of the pictures are the same."""
    pictures = [pygame.image.tobytes(surface, "RGBA") for surface in surfaces]
    return len(set(pictures)) == len(pictures)


@pytest.mark.parametrize("type_name", sorted(OBJECT_TYPES))
def test_object_types_draw(type_name):
    kind = OBJECT_TYPES[type_name]
    geometry = ((True, False, True, False),) if kind.tiled else OBJECT_SIZES[type_name]
    variants = 2 if not kind.tiled and math.prod(geometry) > LARGE else 6
    sprites = [kind.draw(*geometry, variant) for variant in range(variants)]
    assert all(map(has_pixels, sprites)) and differ(sprites)
    if kind.footprint:
        assert kind.footprint(*geometry)
    if kind.harvestable:
        assert has_pixels(kind.draw(*geometry, 0, ripe=False))
    if kind.frames > 1:
        frames = {kind.draw(*geometry, 0, frame=i) for i in range(kind.frames)}
        assert len({surface.get_size() for surface in frames}) == 1


def test_every_object_type_has_a_test_size():
    assert {name for name, kind in OBJECT_TYPES.items() if not kind.tiled} == set(OBJECT_SIZES)


def fits_its_frame(look: Look, direction: str, frame: int) -> bool:
    """Whether nothing of a person sticks out of the picture, as tall as anybody gets."""
    tallest = progression.stages()[-1]["stature"]
    sprite = character(look, direction, frame, tallest)
    painted = sprite.get_bounding_rect()
    return painted.top > 0 and painted.left > 0 and painted.right < sprite.get_width()


@pytest.mark.parametrize("outfit", sorted(GARMENTS))
def test_people_walk_in_all_directions(outfit):
    look = Look(tunic=(200, 120, 80), outfit=outfit, bearded=True, wreath=True)
    assert all(fits_its_frame(look, direction, 0) for direction in DIRECTIONS)
    for direction in ("down", "right"):                 # from the front, and at full stride
        assert all(fits_its_frame(look, direction, step) for step in range(1, WALK_FRAMES + 1))
    assert differ(character(look, "right", frame) for frame in range(WALK_FRAMES + 1))


@pytest.mark.parametrize("hair_style", MAP_HAIR)
def test_hair_fits_the_frame(hair_style):
    look = Look(tunic=(200, 120, 80), hair_style=hair_style)
    highest = 2                                         # the step that lifts the head most
    assert all(fits_its_frame(look, direction, highest) for direction in DIRECTIONS)


def test_the_jar_stands_on_top_of_the_figure():
    bare = Look(tunic=(200, 120, 80), outfit="peplos", hair_style="braid", headband=(200, 160, 80))
    carrying = replace(bare, carries="hydria")
    for direction in DIRECTIONS:
        assert fits_its_frame(carrying, direction, 0)
        assert (character(carrying, direction).get_bounding_rect().h
                > character(bare, direction).get_bounding_rect().h)


def test_children_are_smaller_and_a_hero_grows():
    def height(look, *stature):
        return character(look, "down", 0, *stature).get_bounding_rect().h

    adult = Look(tunic=(200, 120, 80), age=30)
    assert height(replace(adult, age=9)) < height(replace(adult, age=13)) < height(adult)
    assert height(replace(adult, age=9)) > height(adult) * 0.7          # not a doll
    statures = [stage["stature"] for stage in progression.stages()]
    grown = [height(PLAYER_LOOK, tall) for tall in statures]
    assert all(b - a >= 5 for a, b in zip(grown, grown[1:]))            # each step is plain to see
    assert height(replace(adult, age=13)) < grown[0] < 0.9 * height(adult)      # his friends' age
    assert grown[-1] > height(adult)


def test_player_look_everywhere_it_is_drawn():
    assert has_pixels(character(PLAYER_LOOK, "down_left", 1))
    assert has_pixels(character_shadow())
    assert app_icon(s.ICON_SIZE).get_size() == (s.ICON_SIZE, s.ICON_SIZE)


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
def test_portraits_talk_and_blink(look):
    busts = [portrait(look, mouth, lids) for mouth in range(MOUTHS) for lids in range(LIDS)]
    assert all(map(_fills_its_frame, busts)) and differ(busts)


@pytest.mark.parametrize("hair_style", sorted(HAIR))
@pytest.mark.parametrize("outfit", sorted(OUTFITS))
def test_portraits_wear_everything(outfit, hair_style):
    look = Look(tunic=(80, 130, 200), hair_style=hair_style, outfit=outfit, headband=(180, 60, 50),
                charm=True, wreath=True)
    assert _fills_its_frame(portrait(look))


@pytest.mark.parametrize("age", (30, 58, 75))
def test_portraits_of_men(age):
    man = Look(tunic=(80, 130, 200), age=age, bearded=True, burly=True)
    looks = [replace(man, beard=cut) for cut in BEARDS]
    looks += [replace(man, bearded=False, nose=nose) for nose in NOSES]
    busts = [portrait(look) for look in looks]
    assert all(map(_fills_its_frame, busts)) and differ(busts)
    assert differ(character(look) for look in looks[:len(BEARDS)])


def test_every_age_has_a_profile_of_its_own():
    for outfit, ages in (("chiton", (12, 15, 20, 35, 60, 75)), ("peplos", (10, 15, 28, 45, 70))):
        faces = {face_of(Look(tunic=(80, 130, 200), outfit=outfit, age=age)) for age in ages}
        assert len(faces) == len(ages)


def test_people_have_known_features_and_a_face_of_their_own():
    faces = {}
    for name, look in _speakers().items():
        assert look.hair_style in HAIR and look.outfit in OUTFITS and look.beard in BEARDS, name
        assert look.nose in ("", *NOSES) and look.mark in ("", *MARKS), name
        assert look.carries in ("", "hydria") and look.face in ("", *MOODS), name
        faces.setdefault((face_of(look), look.hair_style, look.bearded and look.beard), name)
    assert len(faces) == len(_speakers())


def test_portraits_know_every_style_of_the_map_sprites():
    assert set(HAIR) == set(MAP_HAIR)
    assert set(BEARDS) == set(MAP_BEARDS)
    assert set(OUTFITS) == set(GARMENTS)


def test_portraits_show_moods():
    assert differ(portrait(PLAYER_LOOK, mood=mood) for mood in (None, *MOODS))


@pytest.mark.parametrize("pose", POSES)
def test_kallinos_fights_with_every_weapon(pose):
    bare = battle_pose(PLAYER_LOOK, pose)
    assert has_pixels(cast_shadow(bare))
    armed = [battle_pose(PLAYER_LOOK, pose, weapon) for weapon in WEAPONS]
    assert {picture.get_size() for picture in armed} == {bare.get_size()}   # he stays put
    assert differ([bare, *armed])


def test_his_limbs_keep_their_length():
    """The same boy in every pose: his thighs, shanks and near arm neither grow nor shrink."""
    lengths = {}
    for pose, stance in _STANCES.items():
        hips = [(stance.pelvis[0] + aside, stance.pelvis[1] - 3) for aside in (6, -5)]
        limbs = [(hips[0], *stance.near_leg[:2]), (hips[1], *stance.far_leg[:2]),
                 (stance.shoulders[0], *stance.near_arm)]
        lengths[pose] = [math.dist(a, b) for joints in limbs for a, b in zip(joints, joints[1:])]
    for number, longest in enumerate(map(max, zip(*lengths.values()))):
        for pose, limb in lengths.items():
            assert limb[number] > 0.78 * longest, pose      # a little: it points towards us


def test_the_fighter_grows_up_with_him():
    """Boy, youth and man: taller and broader each time, his head and his weapon hardly change."""
    ages = [stage["age"] for stage in progression.stages()]
    looks = [replace(PLAYER_LOOK, age=age) for age in ages]
    boxes = [battle_pose(look).get_bounding_rect() for look in looks]
    for before, after in zip(boxes, boxes[1:]):
        assert after.h > 1.08 * before.h and after.w > 1.05 * before.w
    for pose in POSES:
        for look in (looks[0], looks[-1]):
            picture = battle_pose(look, pose, "olive_branch")
            box = picture.get_bounding_rect()                   # the canvas is large enough
            assert box.top > 0 and 0 < box.left and box.right < picture.get_width(), pose
        x, up = reach(looks[0], pose, "olive_branch")
        grown_x, grown_up = reach(looks[-1], pose, "olive_branch")
        assert grown_up >= up and math.hypot(grown_x - x, grown_up - up) < 80


def test_he_breathes():
    assert differ([battle_pose(PLAYER_LOOK), battle_pose(PLAYER_LOOK, breath=True)])


@pytest.mark.parametrize("enemy_id", CREATURES)
def test_every_pose_of_an_enemy_draws(enemy_id):
    height = enemy(enemy_id).get_height()
    for pose in creature(enemy_id).poses:
        for frame in range(enemy_frames(enemy_id, pose)):
            picture = enemy(enemy_id, frame, pose)
            assert has_pixels(picture) and has_pixels(cast_shadow(picture)), pose
            assert picture.get_height() == height, pose     # its feet stay on the ground


def test_what_hangs_in_the_air_draws():
    for paint, steps in ((battle_air.dust_cloud, battle_air.CLOUD_STEPS),
                         (battle_air.dust_clump, battle_air.CLUMPS),
                         (battle_air.kicked_dust, battle_air.KICK_STEPS),
                         (battle_air.voice_arc, battle_air.ARC_STEPS)):
        assert all(has_pixels(paint(step)) for step in range(steps)), paint.__name__
    for step in range(len(battle_air.TRAIL_STEPS)):         # one half goes behind his body
        assert any(has_pixels(battle_air.swing_trail(step, 84, 97, beside))
                   for beside in (True, False))


def test_enemies_and_items():
    assert has_pixels(enemy("not_drawn_yet"))           # placeholder blob
    for item_id in ITEM_GENERATORS:
        assert has_pixels(item(item_id))
    assert item("not_drawn_yet") is None                # callers fall back to a color


@pytest.mark.parametrize("kind", sorted(SCATTER))
def test_scatter_draws_small_and_never_the_same_twice(kind):
    pieces = [scatter(kind, variant) for variant in range(SCATTER[kind])]
    assert all(has_pixels(piece) and piece.get_width() <= s.TILE for piece in pieces)
    assert differ(pieces)


def test_icons_and_the_title():
    for surface in (interact_bubble(), continue_arrow(), arrowhead(), laurel(), laurel(flip=True),
                    title.sky(), title.far_shore(), title.sea(), title.ship(),
                    title.headland()[0], title.foreground()[0]):
        assert has_pixels(surface)


@pytest.mark.parametrize("place", PLACES)
def test_places_to_fight_at(place):
    view = combat_backdrop(BattleStage.PLAYER_FEET, BattleStage.ENEMY_FEET, place)
    assert view.get_size() == (s.SCREEN_WIDTH, s.SCREEN_HEIGHT)
    nearer = in_front(place)
    assert nearer is None or has_pixels(nearer[0])


def test_what_moves_on_the_title():
    assert len(MainMenu.CLOUDS) == title.CLOUDS
    pictures = [title.drifting_cloud(number) for number in range(title.CLOUDS)]
    pictures += [title.boy(frame) for frame in range(title.BOY_FRAMES)]
    assert all(has_pixels(picture) for picture in [*pictures, *map(title.gull, range(3))])
    for land, place in (title.headland(), title.foreground()):      # only the sea glints
        rock, area = pygame.mask.from_surface(land), land.get_rect(topleft=place)
        assert not any(rock.get_at((glint.left - area.x, glint.y - area.y))
                       for glint in title.glints() if area.collidepoint(glint.left, glint.y))


def test_the_logo_is_gilded():
    logo, faces = gilded(MainMenu.LOGO), letter_faces(MainMenu.LOGO)
    assert has_pixels(logo) and logo.get_size() == faces.get_size()


def test_ornaments():
    assert has_pixels(wreath()) and has_pixels(medallion(40))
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
    assert font(30).get_height() > small.get_height()


def test_wrap_text_fits_the_width():
    text = "A fat, hissing frog the size of a cat stares back at you."
    wrapped = wrap_text(text, font(30), 300)
    assert len(wrapped) > 1
    assert " ".join(wrapped) == text
    assert all(font(30).size(line)[0] <= 300 for line in wrapped)
