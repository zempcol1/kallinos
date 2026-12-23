"""Inventory: counts by item id and the equipped weapon."""

from __future__ import annotations

import pytest

from entities.player import Player
from systems import content
from systems.inventory_system import Inventory
from systems.item_effects import use_item, would_help


def test_items_stack_and_keep_pickup_order():
    inventory = Inventory()
    inventory.add_item("figs")
    inventory.add_item("olive_branch")
    inventory.add_item("figs", 2)

    assert inventory.count("figs") == 3
    assert [(item["id"], count) for item, count in inventory.stacks()] == [
        ("figs", 3), ("olive_branch", 1)]
    assert [item["id"] for item, _ in inventory.stacks("consumable")] == ["figs"]


def test_remove_takes_one_at_a_time():
    inventory = Inventory()
    inventory.add_item("figs", 2)

    assert inventory.remove_item("figs")
    assert inventory.has_item("figs")
    assert inventory.remove_item("figs")
    assert not inventory.has_item("figs")
    assert not inventory.remove_item("figs")


def test_unknown_items_are_rejected():
    with pytest.raises(KeyError):
        Inventory().add_item("excalibur")


def test_only_carried_gear_can_be_equipped():
    inventory = Inventory()
    assert inventory.weapon is None
    assert not inventory.equip("olive_branch")             # not carried

    inventory.add_item("figs")
    assert not inventory.equip("figs")                     # nothing to wield or wear

    inventory.add_item("olive_branch")
    assert inventory.equip("olive_branch")
    assert inventory.weapon["name"] == "Olive-Wood Branch"


def test_what_is_collected_goes_into_an_empty_slot(monkeypatch):
    club = {"id": "club", "name": "Club", "type": "weapon"}
    monkeypatch.setitem(content.items(), "club", club)
    inventory = Inventory()
    for item_id in ("figs", "olive_branch", "club"):
        inventory.collect(item_id, 2)
        assert inventory.count(item_id) == 2
    assert inventory.weapon["id"] == "olive_branch"


def test_losing_the_last_copy_unequips_the_weapon():
    inventory = Inventory()
    inventory.add_item("olive_branch", 2)
    inventory.equip("olive_branch")

    inventory.remove_item("olive_branch")
    assert inventory.weapon is not None
    inventory.remove_item("olive_branch")
    assert inventory.weapon is None


def test_slots_bonuses_and_unequipping():
    inventory = Inventory()
    for item_id in ("olive_branch", "leather_cuirass", "owl_charm"):
        inventory.add_item(item_id)
        assert inventory.equip(item_id)
    assert inventory.equipped("armor")["id"] == "leather_cuirass"
    assert inventory.bonus("attack") == 2 + 1
    assert inventory.bonus("defense") == 2 + 1
    assert inventory.bonus("speed") == 0

    inventory.unequip("weapon")
    inventory.unequip("weapon")                             # already empty: fine
    assert inventory.weapon is None and inventory.has_item("olive_branch")
    assert not inventory.equip("figs")
    assert not inventory.equip("excalibur")


def test_items_only_help_when_hurt():
    player = Player(0, 0)
    figs, branch = content.items()["figs"], content.items()["olive_branch"]
    player.inventory.add_item("figs")
    assert not would_help(figs, player)
    player.hp = player.max_hp - 4
    assert would_help(figs, player) and not would_help(branch, player)
    assert use_item(figs, player) == 4
    assert use_item(figs, player) == 0                      # none left
