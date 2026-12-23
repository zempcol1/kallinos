"""The player's inventory."""

from __future__ import annotations

from systems import content

# Equipment slots; an item's ``type`` names the slot it goes into
SLOTS = ("weapon", "armor", "accessory")
# What gear can improve, with a key ``<stat>_bonus``
GEAR_STATS = ("attack", "defense")
# Every item type. Quest items can't be used, equipped or sold.
ITEM_TYPES = ("consumable", *SLOTS, "quest")


class Inventory:
    """What the player carries: item ids with counts, plus what is equipped.

    Only ids are stored (which keeps it trivial to save); the item data comes
    from ``content.items()``. Items keep the order they were first picked up
    in. Equipped items stay in the counts.
    """

    def __init__(self) -> None:
        self._counts: dict[str, int] = {}
        self._equipped: dict[str, str] = {}     # slot -> item id

    # ── Carrying ─────────────────────────────────────────────────────────────

    def add_item(self, item_id: str, count: int = 1) -> None:
        if item_id not in content.items():
            raise KeyError(f"Unknown item id {item_id!r}")
        self._counts[item_id] = self._counts.get(item_id, 0) + count

    def collect(self, item_id: str, count: int = 1) -> None:
        """Add something found, given or bought: gear goes into its slot at once if that is empty."""
        self.add_item(item_id, count)
        if self.equipped(content.items()[item_id]["type"]) is None:
            self.equip(item_id)

    def remove_item(self, item_id: str) -> bool:
        """Take one away; False if there was none. The last copy is unequipped."""
        if item_id not in self._counts:
            return False
        self._counts[item_id] -= 1
        if self._counts[item_id] <= 0:
            del self._counts[item_id]
            self._equipped = {slot: worn for slot, worn in self._equipped.items()
                              if worn != item_id}
        return True

    def has_item(self, item_id: str) -> bool:
        return item_id in self._counts

    def count(self, item_id: str) -> int:
        return self._counts.get(item_id, 0)

    def stacks(self, *item_types: str) -> list[tuple[dict, int]]:
        """Carried items as (item data, count), optionally only some types."""
        items = content.items()
        return [(items[item_id], count) for item_id, count in self._counts.items()
                if not item_types or items[item_id]["type"] in item_types]

    # ── Equipment ────────────────────────────────────────────────────────────

    def equip(self, item_id: str) -> bool:
        """Put a carried item in its slot; False if it isn't carried or isn't gear."""
        if not self.has_item(item_id):
            return False
        slot = content.items()[item_id]["type"]
        if slot not in SLOTS:
            return False
        self._equipped[slot] = item_id
        return True

    def unequip(self, slot: str) -> None:
        self._equipped.pop(slot, None)

    def equipped(self, slot: str) -> dict | None:
        """The item data of what is worn in a slot, if anything."""
        item_id = self._equipped.get(slot)
        return content.items()[item_id] if item_id else None

    def is_equipped(self, item_id: str) -> bool:
        return item_id in self._equipped.values()

    @property
    def weapon(self) -> dict | None:
        """The equipped weapon's item data, if any."""
        return self.equipped("weapon")

    def bonus(self, stat: str) -> int:
        """What all equipment adds to a stat: the sum of its ``<stat>_bonus`` keys."""
        items = content.items()
        return sum(items[item_id].get(f"{stat}_bonus", 0) for item_id in self._equipped.values())

    # ── Save files ───────────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {"items": dict(self._counts), "equipped": dict(self._equipped)}

    @classmethod
    def from_dict(cls, data: dict) -> Inventory:
        """Rebuild from ``to_dict``; items that no longer exist are dropped."""
        inventory = cls()
        for item_id, count in data.get("items", {}).items():
            if item_id in content.items() and isinstance(count, int) and count > 0:
                inventory.add_item(item_id, count)
        for item_id in data.get("equipped", {}).values():
            inventory.equip(item_id)
        return inventory
