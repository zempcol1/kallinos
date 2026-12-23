"""The pages of the pause menu: items, equipment, status, quests, saves, settings.

Each page is a small class with a title, keys and drawing; the shell
(``states/pause_menu.py``) owns the frame, the navigation and yes/no
questions. Add a page by adding its class to ``PAGES``.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from typing import TYPE_CHECKING

import pygame

import settings as s
from systems import content, controls, item_effects, save
from systems.inventory_system import SLOTS
from systems.preferences import PORTRAIT_STYLES, TEXT_SPEEDS, VOLUME_STEPS
from systems.quests import QuestLog
from systems.sprites import PORTRAIT_SIZE, laurel
from systems.sprites import item as item_sprite
from ui.menu import Menu
from ui.portraits import draw_portrait
from ui.widgets import draw_bar, draw_list, draw_shadowed_text, draw_wrapped_text, font

if TYPE_CHECKING:
    from entities.player import Player
    from game.game import Game
    from states.pause_menu import PauseMenu

GOOD, BAD = (130, 220, 120), (236, 120, 100)
STATS = (("attack", "Attack"), ("defense", "Defense"))      # stats equipment can change


def format_time(ms: float) -> str:
    """Play time as hours and minutes, "1:05"."""
    minutes = int(ms // 60000)
    return f"{minutes // 60}:{minutes % 60:02}"


class Page:
    """One page. ``open`` runs whenever it comes into view, so it always shows fresh data."""

    title = ""
    hint = "Up / Down  choose     Enter  select     Esc  back"

    def __init__(self, shell: PauseMenu) -> None:
        self.shell = shell

    @property
    def game(self) -> Game:
        return self.shell.game

    @property
    def player(self) -> Player:
        return self.game.session.player

    def open(self) -> None:
        """Read what the page shows."""

    def step_in(self) -> bool:
        """The player confirmed the page's name; False if there is nothing to do in it."""
        return False

    def handle_key(self, key: int) -> bool:
        """A key while inside; True if it was used (an unused Esc leaves the page)."""
        return False

    def update(self, dt: float) -> None:
        """Per-frame work (timers)."""

    def draw(self, surface: pygame.Surface, area: pygame.Rect, active: bool) -> None:
        """Draw below the page title; ``active`` while the keys go to this page."""
        raise NotImplementedError


class NoticePage(Page):
    """A page with a line of feedback at the bottom ("You eat the figs. +10 HP")."""

    NOTICE_MS = 2500

    def __init__(self, shell: PauseMenu) -> None:
        super().__init__(shell)
        self._notice = ""
        self._notice_left = 0.0

    def open(self) -> None:
        self._notice_left = 0.0

    def notify(self, text: str, sound: str) -> None:
        self._notice, self._notice_left = text, self.NOTICE_MS
        self.game.audio.play(sound)

    def update(self, dt: float) -> None:
        self._notice_left -= dt

    def draw_notice(self, surface: pygame.Surface, area: pygame.Rect) -> None:
        if self._notice_left > 0:
            draw_shadowed_text(surface, self._notice, font(24), area.midbottom,
                               s.COLOR_TITLE_GOLD, anchor="midbottom")


def draw_slot(surface: pygame.Surface, center: tuple[int, int], sprite: pygame.Surface | None,
              size: int) -> None:
    """A square niche for an item's picture, empty without a sprite."""
    niche = pygame.Rect(0, 0, size, size)
    niche.center = center
    pygame.draw.rect(surface, s.COLOR_PORTRAIT_BG if sprite else s.COLOR_GLAZE, niche)
    pygame.draw.rect(surface, s.COLOR_RULE, niche, 2)
    if sprite:
        surface.blit(sprite, sprite.get_rect(center=center))


def draw_stat_change(surface: pygame.Surface, player: Player, slot: str, item: dict | None,
                     pos: tuple[int, int]) -> None:
    """What the player's stats would become with ``item`` in ``slot`` (None: empty)."""
    x, y = pos
    worn = player.inventory.equipped(slot) or {}
    for stat, label in STATS:
        now = getattr(player, stat) + player.inventory.bonus(stat)
        change = (item or {}).get(f"{stat}_bonus", 0) - worn.get(f"{stat}_bonus", 0)
        rect = draw_shadowed_text(surface, f"{label} {now}", font(24), (x, y), s.COLOR_SAND)
        if change:
            draw_shadowed_text(surface, f"> {now + change}", font(24), (rect.right + 10, y),
                               GOOD if change > 0 else BAD)
        x += 200


class ItemsPage(NoticePage):
    """Everything carried, by category; use food and put on gear."""

    title = "Items"
    hint = "Left / Right  category     Enter  use / equip     Esc  back"
    CATEGORIES = {"Supplies": ("consumable",), "Gear": SLOTS, "Keepsakes": ("quest",)}
    EMPTY = {"Supplies": "Nothing to eat or drink.", "Gear": "Nothing to wield or wear.",
             "Keepsakes": "Nothing worth a story yet."}
    ROWS = 6
    ROW_HEIGHT = 36
    DETAIL_HEIGHT = 142
    PICTURE = 58                    # the niche around the chosen item's picture

    def __init__(self, shell: PauseMenu) -> None:
        super().__init__(shell)
        self._tabs = Menu(self.game.audio, list(self.CATEGORIES), horizontal=True)
        self._list = Menu(self.game.audio)
        self._stacks: list[tuple[dict, int]] = []

    def open(self) -> None:
        super().open()
        self._refresh()
        self._list.selected = 0

    def _refresh(self) -> None:
        self._stacks = self.player.inventory.stacks(*self.CATEGORIES[self._tabs.choice])
        self._list.refresh([item["name"] for item, _ in self._stacks])

    def step_in(self) -> bool:
        return True

    def handle_key(self, key: int) -> bool:
        if key in controls.LEFT + controls.RIGHT:
            self._tabs.handle_key(key)
            self.open()
        elif self._list.handle_key(key) and self._stacks:
            self._use(self._stacks[self._list.selected][0])
            self._refresh()
        return key not in controls.BACK

    def _use(self, item: dict) -> None:
        inventory = self.player.inventory
        if item["type"] in SLOTS:
            if inventory.is_equipped(item["id"]):
                inventory.unequip(item["type"])
                self.notify(f"You put the {item['name']} away.", "menu_move")
            else:
                inventory.equip(item["id"])
                self.notify(f"You equip the {item['name']}.", "pickup")
        elif item["type"] == "quest":
            self.notify("Better keep that safe.", "deny")
        elif item_effects.would_help(item, self.player):
            healed = item_effects.use_item(item, self.player)
            self.notify(f"You use the {item['name']}. +{healed} HP", "heal")
        else:
            self.notify("You don't need that right now.", "deny")

    def draw(self, surface: pygame.Surface, area: pygame.Rect, active: bool) -> None:
        x = area.x
        for i, name in enumerate(self._tabs.options):
            chosen = i == self._tabs.selected
            rect = draw_shadowed_text(surface, name, font(24), (x, area.y),
                                      s.COLOR_TITLE_GOLD if chosen else s.COLOR_TEXT_DISABLED)
            if chosen:
                pygame.draw.line(surface, s.COLOR_ACCENT_GOLD, (rect.x, rect.bottom + 4),
                                 (rect.right, rect.bottom + 4), 2)
            x = rect.right + 28

        rows = pygame.Rect(area.x, area.y + 38, area.w, self.ROWS * self.ROW_HEIGHT)
        if not self._stacks:
            draw_shadowed_text(surface, self.EMPTY[self._tabs.choice], font(24),
                               (rows.x, rows.y + 6), s.COLOR_TEXT_DIM)
            self.draw_notice(surface, area)
            return
        worn = self.player.inventory.is_equipped
        draw_list(surface, self._list, rows, self.ROW_HEIGHT, self.shell.time, active,
                  notes=["equipped" if worn(item["id"]) else f"x{count}"
                         for item, count in self._stacks])
        detail = pygame.Rect(area.x, area.bottom - self.DETAIL_HEIGHT, area.w,
                             self.DETAIL_HEIGHT)
        self._draw_detail(surface, detail, self._stacks[self._list.selected][0])
        self.draw_notice(surface, area)

    def _draw_detail(self, surface: pygame.Surface, area: pygame.Rect, item: dict) -> None:
        pygame.draw.line(surface, s.COLOR_RULE, area.topleft, area.topright, 2)
        text_x = area.x + self.PICTURE + 16
        draw_slot(surface, (area.x + self.PICTURE // 2, area.y + 14 + self.PICTURE // 2),
                  item_sprite(item["id"]), self.PICTURE)
        y = draw_wrapped_text(surface, item["description"], font(24), (text_x, area.y + 14),
                              area.right - text_x, s.COLOR_TEXT_LIGHT)
        if item["type"] in SLOTS and not self.player.inventory.is_equipped(item["id"]):
            draw_stat_change(surface, self.player, item["type"], item, (text_x, y + 6))
        elif item.get("heal"):
            draw_shadowed_text(surface, f"Restores {item['heal']} HP     HP "
                               f"{self.player.hp}/{self.player.max_hp}", font(24),
                               (text_x, y + 6), GOOD)


class EquipmentPage(Page):
    """One row per slot; confirming a slot lists what could go in it."""

    title = "Equipment"
    NOTHING = "Nothing"
    PICTURE = 42                    # the niche around each worn item's picture
    ROW_HEIGHT = 60
    LIST_ROW_HEIGHT = 34
    LIST_ROWS = 4

    def __init__(self, shell: PauseMenu) -> None:
        super().__init__(shell)
        self._slots = Menu(self.game.audio, [slot.title() for slot in SLOTS])
        self._choices = Menu(self.game.audio)
        self._candidates: list[dict | None] = []        # None: take the item off
        self._choosing = False

    def open(self) -> None:
        self._slots.reset()
        self._choosing = False

    @property
    def _slot(self) -> str:
        return SLOTS[self._slots.selected]

    def step_in(self) -> bool:
        return True

    def handle_key(self, key: int) -> bool:
        if self._choosing:
            if key in controls.BACK:
                self._choosing = False
            elif self._choices.handle_key(key):
                self._put_on(self._candidates[self._choices.selected])
            return True
        if self._slots.handle_key(key):
            self._list_candidates()
        return key not in controls.BACK

    def _list_candidates(self) -> None:
        inventory = self.player.inventory
        gear = [item for item, _ in inventory.stacks(self._slot)]
        if not gear:
            self.game.audio.play("deny")
            return
        self.game.audio.play("menu_select")
        self._candidates = [*gear, None]
        self._choices.reset([item["name"] for item in gear] + [self.NOTHING])
        worn = inventory.equipped(self._slot)
        self._choices.selected = self._candidates.index(worn) if worn else 0
        self._choosing = True

    def _put_on(self, item: dict | None) -> None:
        if item is None:
            self.player.inventory.unequip(self._slot)
        else:
            self.player.inventory.equip(item["id"])
        self.game.audio.play("pickup" if item else "menu_move")
        self._choosing = False

    def draw(self, surface: pygame.Surface, area: pygame.Rect, active: bool) -> None:
        inventory = self.player.inventory
        rows = pygame.Rect(area.x, area.y + 8, area.w, len(SLOTS) * self.ROW_HEIGHT)
        draw_list(surface, self._slots, rows, self.ROW_HEIGHT, self.shell.time,
                  active and not self._choosing)
        for i, slot in enumerate(SLOTS):
            item = inventory.equipped(slot)
            y = rows.y + i * self.ROW_HEIGHT
            draw_slot(surface, (rows.right - self.PICTURE // 2, y + 12),
                      item_sprite(item["id"], 2) if item else None, self.PICTURE)
            draw_shadowed_text(surface, item["name"] if item else "Empty", font(24),
                               (rows.right - self.PICTURE - 12, y + 4),
                               s.COLOR_TEXT_LIGHT if item else s.COLOR_TEXT_DISABLED,
                               anchor="topright")

        below = pygame.Rect(area.x, rows.bottom + 4, area.w, area.bottom - rows.bottom - 4)
        pygame.draw.line(surface, s.COLOR_RULE, below.topleft, below.topright, 2)
        stats_pos = (below.x, area.bottom - 24)
        if self._choosing:
            draw_list(surface, self._choices,
                      pygame.Rect(below.x, below.y + 16, below.w,
                                  self.LIST_ROWS * self.LIST_ROW_HEIGHT),
                      self.LIST_ROW_HEIGHT, self.shell.time)
            draw_stat_change(surface, self.player, self._slot,
                             self._candidates[self._choices.selected], stats_pos)
            return
        worn = inventory.equipped(self._slot)
        text = worn["description"] if worn else "Nothing here yet."
        draw_wrapped_text(surface, text, font(24), (below.x, below.y + 18), below.w,
                          s.COLOR_TEXT_LIGHT if worn else s.COLOR_TEXT_DIM)
        draw_stat_change(surface, self.player, self._slot, worn, stats_pos)


class StatusPage(Page):
    """Who Kallinos has become so far."""

    title = "Status"
    LABEL_WIDTH = 150
    ROW_HEIGHT = 30

    def draw(self, surface: pygame.Surface, area: pygame.Rect, active: bool) -> None:
        player = self.player
        frame = pygame.Rect(area.x + 2, area.y + 6, PORTRAIT_SIZE, PORTRAIT_SIZE)
        draw_portrait(surface, frame, player.look)

        x = frame.right + 24
        draw_shadowed_text(surface, player.name, font(30), (x, frame.y), s.COLOR_TITLE_GOLD)
        draw_shadowed_text(surface, f"Level {player.level}", font(24), (area.right, frame.y + 6),
                           s.COLOR_SAND, anchor="topright")
        for y, label, value, limit, color in (
                (frame.y + 42, "HP", player.hp, player.max_hp, s.COLOR_HP_RED),
                (frame.y + 72, "XP", player.xp, player.xp_to_next, s.COLOR_XP_GREEN)):
            draw_shadowed_text(surface, label, font(22), (x, y), s.COLOR_SAND)
            bar = pygame.Rect(x + 36, y + 4, 180, 10)
            draw_bar(surface, bar, min(1.0, value / max(1, limit)), color)
            draw_shadowed_text(surface, f"{value}/{limit}", font(22), (area.right, y),
                               s.COLOR_TEXT_LIGHT, anchor="topright")

        y = frame.bottom + 28
        rows = [(label, self._stat(stat)) for stat, label in STATS]
        rows += [("Drachma", str(player.drachma)),
                 ("Play time", format_time(self.game.session.play_time))]
        for label, value in rows:
            draw_shadowed_text(surface, label, font(24), (area.x, y), s.COLOR_SAND)
            draw_shadowed_text(surface, value, font(24), (area.x + self.LABEL_WIDTH, y))
            y += self.ROW_HEIGHT
        skills = [content.skills()[skill_id]["name"] for skill_id in player.skills]
        if skills:
            draw_shadowed_text(surface, "Skills", font(24), (area.x, y), s.COLOR_SAND)
            draw_wrapped_text(surface, ", ".join(skills), font(24),
                              (area.x + self.LABEL_WIDTH, y), area.w - self.LABEL_WIDTH)

    def _stat(self, stat: str) -> str:
        base, bonus = getattr(self.player, stat), self.player.inventory.bonus(stat)
        return f"{base + bonus}   ({base} + {bonus} gear)" if bonus else str(base)


class QuestsPage(Page):
    """Running quests with their next goal, then the finished ones."""

    title = "Quests"
    EMPTY = "Nobody needs you yet. Enjoy it."
    GAP = 14
    INDENT = 20

    def open(self) -> None:
        self._log = QuestLog(self.game.session)

    def draw(self, surface: pygame.Surface, area: pygame.Rect, active: bool) -> None:
        text_font = font(24)
        y = area.y
        if not self._log.active and not self._log.completed:
            draw_shadowed_text(surface, self.EMPTY, text_font, (area.x, y), s.COLOR_TEXT_DIM)
            return
        for quest in self._log.active:
            draw_shadowed_text(surface, quest["title"], text_font, (area.x, y),
                               s.COLOR_TITLE_GOLD)
            y = draw_wrapped_text(surface, self._log.goal(quest), text_font,
                                  (area.x + self.INDENT, y + text_font.get_linesize()),
                                  area.w - self.INDENT, s.COLOR_SAND) + self.GAP
        for quest in reversed(self._log.completed):     # the latest that still fit
            if y + text_font.get_linesize() > area.bottom:
                return
            draw_shadowed_text(surface, f"{quest['title']} (done)", text_font, (area.x, y),
                               s.COLOR_TEXT_DISABLED)
            y += text_font.get_linesize()


class SavePage(NoticePage):
    """Write to a slot, or go back to an earlier save."""

    title = "Save"
    NAMES = {save.AUTO: "Auto-save", "slot1": "Slot 1", "slot2": "Slot 2", "slot3": "Slot 3"}
    PROBLEMS = {save.EMPTY: "Empty", save.DAMAGED: "Damaged file",
                save.NEWER: "From a newer version of the game"}
    SAVE, LOAD = "Save here", "Load"
    ROW_HEIGHT = 74

    def __init__(self, shell: PauseMenu) -> None:
        super().__init__(shell)
        self._order = (*save.MANUAL_SLOTS, save.AUTO)
        self._list = Menu(self.game.audio, [self.NAMES[slot] for slot in self._order])
        self._actions = Menu(self.game.audio, horizontal=True)
        self._saves: list[save.SaveSlot] = []
        self._acting = False

    def open(self) -> None:
        super().open()
        self._acting = False
        self._saves = [save.read(slot) for slot in self._order]

    def step_in(self) -> bool:
        return True

    def handle_key(self, key: int) -> bool:
        if self._acting:
            if key in controls.BACK:
                self._acting = False
            elif self._actions.handle_key(key):
                self._acting = False
                self._act(self._actions.choice, self._saves[self._list.selected])
            return True
        if self._list.handle_key(key):
            self._offer_actions(self._saves[self._list.selected])
        return key not in controls.BACK

    def _offer_actions(self, chosen: save.SaveSlot) -> None:
        actions = [self.SAVE] if chosen.slot != save.AUTO else []
        if chosen.loadable:
            actions.append(self.LOAD)
        if not actions:
            self.notify("Written by itself when you travel.", "deny")
        elif actions == [self.SAVE] and chosen.status == save.EMPTY:
            self._act(self.SAVE, chosen)
        else:
            self._actions.reset(actions)
            self._acting = True
            self.game.audio.play("menu_select")

    def _act(self, action: str, chosen: save.SaveSlot) -> None:
        name = self.NAMES[chosen.slot]
        if action == self.LOAD:
            self.shell.ask(f"Load {name}?\nProgress since your last save is lost.",
                           lambda: self.game.load_game(chosen))
        elif not self.shell.scene.can_save:
            self.notify("Not now: finish this moment first.", "deny")
        elif chosen.status == save.EMPTY:
            self._write(chosen.slot)
        else:
            self.shell.ask(f"Overwrite {name}?", lambda: self._write(chosen.slot))

    def _write(self, slot: str) -> None:
        done = self.game.save_game(slot)
        self.open()
        if done:
            self.notify("Your journey is saved.", "chime")
        else:
            self.notify("The save could not be written.", "deny")

    def draw(self, surface: pygame.Surface, area: pygame.Rect, active: bool) -> None:
        rows = pygame.Rect(area.x, area.y + 8, area.w, len(self._order) * self.ROW_HEIGHT)
        draw_list(surface, self._list, rows, self.ROW_HEIGHT, self.shell.time,
                  active and not self._acting)
        for i, saved in enumerate(self._saves):
            y = rows.y + i * self.ROW_HEIGHT
            text_x = rows.x + laurel().get_width()
            if saved.loadable:
                level = saved.session.get("stats", {}).get("level", 1)
                played = format_time(saved.session.get("play_time", 0))
                when = time.strftime("%d.%m.%Y  %H:%M", time.localtime(saved.saved_at))
                draw_shadowed_text(surface, when, font(22), (rows.right, y + 6),
                                   s.COLOR_TEXT_DIM, anchor="topright")
                draw_shadowed_text(surface, f"Lv {level}  ·  {played}", font(22),
                                   (rows.right, y + 34), s.COLOR_TEXT_LIGHT, anchor="topright")
                text = saved.place
            else:
                text = self.PROBLEMS[saved.status]
            draw_shadowed_text(surface, text, font(22), (text_x, y + 34),
                               s.COLOR_TEXT_LIGHT if saved.loadable else s.COLOR_TEXT_DISABLED)
        if self._acting:
            x = area.x + laurel().get_width()
            for i, action in enumerate(self._actions.options):
                chosen = i == self._actions.selected
                rect = draw_shadowed_text(surface, action, font(30), (x, area.bottom - 34),
                                          s.COLOR_TITLE_GOLD if chosen else s.COLOR_SAND)
                if chosen:
                    pygame.draw.line(surface, s.COLOR_TITLE_GOLD, (rect.x, rect.bottom + 2),
                                     (rect.right, rect.bottom + 2), 2)
                x = rect.right + 48
        else:
            self.draw_notice(surface, area)


def _neighbour(options: Sequence[str], current: str, step: int) -> str:
    """The option ``step`` further in the list, stopping at its ends."""
    return options[max(0, min(len(options) - 1, options.index(current) + step))]


class SettingsPage(Page):
    """Volumes, text speed and portrait style; every change shows at once and is kept."""

    title = "Settings"
    hint = "Up / Down  choose     Left / Right  change     Esc  back"
    MUSIC, EFFECTS, TEXT, PORTRAITS = "Music", "Effects", "Text speed", "Portraits"
    ROW_HEIGHT = 52
    BAR = (190, 14)

    def __init__(self, shell: PauseMenu) -> None:
        super().__init__(shell)
        self._rows = Menu(self.game.audio, [self.MUSIC, self.EFFECTS, self.TEXT, self.PORTRAITS])

    def step_in(self) -> bool:
        return True

    def handle_key(self, key: int) -> bool:
        self._rows.handle_key(key)
        step = (key in controls.RIGHT) - (key in controls.LEFT)
        if step:
            self._change(step)
        return key not in controls.BACK

    def _change(self, step: int) -> None:
        prefs = self.game.preferences
        if self._rows.choice == self.MUSIC:
            prefs.music = max(0, min(VOLUME_STEPS, prefs.music + step))
        elif self._rows.choice == self.EFFECTS:
            prefs.effects = max(0, min(VOLUME_STEPS, prefs.effects + step))
        elif self._rows.choice == self.TEXT:
            prefs.text_speed = _neighbour(tuple(TEXT_SPEEDS), prefs.text_speed, step)
        else:
            prefs.portraits = _neighbour(PORTRAIT_STYLES, prefs.portraits, step)
        self.game.apply_preferences()
        prefs.store()
        self.game.audio.play("menu_move")

    def draw(self, surface: pygame.Surface, area: pygame.Rect, active: bool) -> None:
        prefs = self.game.preferences
        rows = pygame.Rect(area.x, area.y + 14, area.w, 4 * self.ROW_HEIGHT)
        draw_list(surface, self._rows, rows, self.ROW_HEIGHT, self.shell.time, active)
        for i, level in enumerate((prefs.music, prefs.effects)):
            y = rows.y + i * self.ROW_HEIGHT
            bar = pygame.Rect((rows.right - self.BAR[0] - 44, y + 7), self.BAR)
            draw_bar(surface, bar, level / VOLUME_STEPS, s.COLOR_ACCENT_GOLD)
            draw_shadowed_text(surface, str(level), font(24), (rows.right, y + 4),
                               s.COLOR_TEXT_LIGHT, anchor="topright")
        for i, choice in enumerate((prefs.text_speed, prefs.portraits), start=2):
            draw_shadowed_text(surface, f"<  {choice}  >", font(24),
                               (rows.right, rows.y + i * self.ROW_HEIGHT + 4), s.COLOR_TEXT_LIGHT,
                               anchor="topright")
        frame = pygame.Rect(0, rows.bottom + 14, PORTRAIT_SIZE, PORTRAIT_SIZE)
        frame.right = rows.right - 2
        draw_portrait(surface, frame, self.player.look)


class QuitPage(Page):
    """Back to the title screen, after asking."""

    title = "Quit to Title"

    def step_in(self) -> bool:
        self.shell.ask("Return to the title screen?\nProgress since your last save is lost.",
                       lambda: self.game.state_machine.restart("main_menu"))
        return False

    def draw(self, surface: pygame.Surface, area: pygame.Rect, active: bool) -> None:
        draw_wrapped_text(surface, "Leave Kallinos here for now. Continue on the title screen "
                          "picks up your newest save.", font(24), (area.x, area.y + 14),
                          area.w, s.COLOR_TEXT_LIGHT)


PAGES: tuple[type[Page], ...] = (ItemsPage, EquipmentPage, StatusPage, QuestsPage, SavePage,
                                 SettingsPage, QuitPage)
