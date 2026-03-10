"""
Config flow and options flow for Climate IR Dashboard.

Config flow  → initial setup (name the integration, add first rooms)
Options flow → edit rooms, add/remove sensors per room WITHOUT
               reconfiguring the whole integration.

Each room gets its own sub-menu so users can update a single
room's IR device or presence sensor independently.
"""
from __future__ import annotations

import logging
import re
import uuid
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    BooleanSelector,
)

from .const import (
    DOMAIN,
    CONF_ROOMS,
    CONF_ROOM_ID,
    CONF_ROOM_NAME,
    CONF_ROOM_COLOR,
    CONF_TEMP_SENSOR,
    CONF_HUMIDITY_SENSOR,
    CONF_PRESENCE_SENSOR,
    CONF_AC_STATE_ENTITY,
    CONF_IR_DEVICE,
    CONF_IR_TYPE,
    CONF_AUTO_OFF_ENABLED,
    CONF_AUTO_OFF_DELAY,
    IR_TYPE_OPTIONS,
    IR_TYPE_NONE,
    DEFAULT_AUTO_OFF_DELAY,
    ROOM_COLORS,
)

_LOGGER = logging.getLogger(__name__)

# ── Helpers ────────────────────────────────────────────────────────────────

def _slug(name: str) -> str:
    """Turn a room name into a safe entity-friendly id."""
    return re.sub(r"[^a-z0-9_]", "_", name.lower().strip()).strip("_")


def _room_schema(defaults: dict | None = None) -> vol.Schema:
    d = defaults or {}
    return vol.Schema({
        vol.Required(CONF_ROOM_NAME, default=d.get(CONF_ROOM_NAME, "")): TextSelector(),
        vol.Optional(CONF_ROOM_COLOR, default=d.get(CONF_ROOM_COLOR, ROOM_COLORS[0])): SelectSelector(
            SelectSelectorConfig(options=ROOM_COLORS, mode=SelectSelectorMode.LIST)
        ),
    })


def _sensor_schema(defaults: dict | None = None) -> vol.Schema:
    """Schema for assigning sensors to a room. All fields optional."""
    d = defaults or {}
    return vol.Schema({
        vol.Optional(CONF_TEMP_SENSOR, default=d.get(CONF_TEMP_SENSOR)): vol.Any(
            None,
            EntitySelector(EntitySelectorConfig(domain="sensor", device_class="temperature")),
        ),
        vol.Optional(CONF_HUMIDITY_SENSOR, default=d.get(CONF_HUMIDITY_SENSOR)): vol.Any(
            None,
            EntitySelector(EntitySelectorConfig(domain="sensor", device_class="humidity")),
        ),
        vol.Optional(CONF_PRESENCE_SENSOR, default=d.get(CONF_PRESENCE_SENSOR)): vol.Any(
            None,
            EntitySelector(EntitySelectorConfig(
                domain=["binary_sensor"],
                device_class=["presence", "occupancy", "motion"],
            )),
        ),
        vol.Optional(CONF_AC_STATE_ENTITY, default=d.get(CONF_AC_STATE_ENTITY)): vol.Any(
            None,
            EntitySelector(EntitySelectorConfig(domain=["climate", "input_boolean"])),
        ),
    })


def _ir_schema(defaults: dict | None = None) -> vol.Schema:
    d = defaults or {}
    return vol.Schema({
        vol.Required(CONF_IR_TYPE, default=d.get(CONF_IR_TYPE, IR_TYPE_NONE)): SelectSelector(
            SelectSelectorConfig(
                options=IR_TYPE_OPTIONS,
                mode=SelectSelectorMode.LIST,
                translation_key="ir_type",
            )
        ),
        vol.Optional(CONF_IR_DEVICE, default=d.get(CONF_IR_DEVICE, "")): TextSelector(),
    })


def _auto_off_schema(defaults: dict | None = None) -> vol.Schema:
    d = defaults or {}
    return vol.Schema({
        vol.Required(CONF_AUTO_OFF_ENABLED, default=d.get(CONF_AUTO_OFF_ENABLED, False)): BooleanSelector(),
        vol.Required(CONF_AUTO_OFF_DELAY, default=d.get(CONF_AUTO_OFF_DELAY, DEFAULT_AUTO_OFF_DELAY)): NumberSelector(
            NumberSelectorConfig(min=5, max=120, step=5, unit_of_measurement="min", mode=NumberSelectorMode.SLIDER)
        ),
    })


# ── Config Flow (initial setup) ────────────────────────────────────────────

class ClimateIRDashboardConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """
    Config flow: run once when the integration is first added.
    Steps: intro → add first room → sensors → IR → done
    Additional rooms are added via the options flow after setup.
    """

    VERSION = 1

    def __init__(self) -> None:
        self._rooms: list[dict] = []
        self._current_room: dict = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 1: Welcome / confirm setup."""
        if user_input is not None:
            return await self.async_step_add_room()

        return self.async_show_form(
            step_id="user",
            description_placeholders={
                "info": "Climate IR Dashboard manages your room climate sensors, IR blasters, and auto-off automations. You'll add rooms one at a time. You can always add or edit rooms later from the integration options."
            },
            data_schema=vol.Schema({}),
        )

    async def async_step_add_room(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 2: Name the room and pick a colour."""
        errors = {}
        if user_input is not None:
            name = user_input[CONF_ROOM_NAME].strip()
            if not name:
                errors[CONF_ROOM_NAME] = "empty_name"
            else:
                self._current_room = {
                    CONF_ROOM_ID: _slug(name) + "_" + uuid.uuid4().hex[:4],
                    CONF_ROOM_NAME: name,
                    CONF_ROOM_COLOR: user_input.get(CONF_ROOM_COLOR, ROOM_COLORS[0]),
                }
                return await self.async_step_room_sensors()

        return self.async_show_form(
            step_id="add_room",
            data_schema=_room_schema(),
            errors=errors,
        )

    async def async_step_room_sensors(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 3: Assign sensors to the room."""
        if user_input is not None:
            self._current_room.update({k: v for k, v in user_input.items() if v})
            return await self.async_step_room_ir()

        return self.async_show_form(
            step_id="room_sensors",
            description_placeholders={"room": self._current_room[CONF_ROOM_NAME]},
            data_schema=_sensor_schema(),
        )

    async def async_step_room_ir(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 4: IR device configuration."""
        if user_input is not None:
            self._current_room.update(user_input)
            return await self.async_step_room_auto_off()

        return self.async_show_form(
            step_id="room_ir",
            description_placeholders={"room": self._current_room[CONF_ROOM_NAME]},
            data_schema=_ir_schema(),
        )

    async def async_step_room_auto_off(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 5: Auto-off configuration (only shown if presence sensor assigned)."""
        has_presence = bool(self._current_room.get(CONF_PRESENCE_SENSOR))

        if not has_presence or user_input is not None:
            if user_input:
                self._current_room.update(user_input)
            self._rooms.append(dict(self._current_room))
            self._current_room = {}
            return await self.async_step_another_room()

        return self.async_show_form(
            step_id="room_auto_off",
            description_placeholders={"room": self._current_room[CONF_ROOM_NAME]},
            data_schema=_auto_off_schema(),
        )

    async def async_step_another_room(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 6: Ask if user wants to add another room."""
        if user_input is not None:
            if user_input.get("add_another"):
                return await self.async_step_add_room()
            # Done — create the entry
            return self.async_create_entry(
                title="Climate IR Dashboard",
                data={CONF_ROOMS: self._rooms},
            )

        return self.async_show_form(
            step_id="another_room",
            description_placeholders={"count": str(len(self._rooms))},
            data_schema=vol.Schema({
                vol.Required("add_another", default=False): BooleanSelector(),
            }),
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> ClimateIRDashboardOptionsFlow:
        return ClimateIRDashboardOptionsFlow(config_entry)


# ── Options Flow (edit without reconfiguring) ──────────────────────────────

class ClimateIRDashboardOptionsFlow(config_entries.OptionsFlow):
    """
    Options flow: available at any time via Configure on the integration card.

    Top-level menu:
      ├── Add a new room
      ├── Edit room: Living Room       ← one entry per existing room
      ├── Edit room: Bedroom
      └── Remove a room

    Each "Edit room" entry is itself a sub-menu:
      ├── Rename / recolour
      ├── Change sensors              ← reassign any sensor independently
      ├── Change IR device            ← add / change / remove IR blaster
      └── Auto-off settings
    """

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._entry = config_entry
        # Work on a mutable copy — only saved on final confirm
        self._rooms: list[dict] = list(
            config_entry.options.get(CONF_ROOMS)
            or config_entry.data.get(CONF_ROOMS, [])
        )
        self._editing_room_id: str | None = None
        self._pending_room_changes: dict = {}

    def _room_by_id(self, room_id: str) -> dict | None:
        return next((r for r in self._rooms if r[CONF_ROOM_ID] == room_id), None)

    def _room_menu_options(self) -> list[str]:
        opts = ["add_room"]
        for room in self._rooms:
            opts.append(f"edit__{room[CONF_ROOM_ID]}")
        opts.append("remove_room")
        return opts

    # ── Top-level menu ──────────────────────────────────────────────────────

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Show the top-level room management menu."""
        menu_options = self._room_menu_options()
        return self.async_show_menu(
            step_id="init",
            menu_options=menu_options,
        )

    # ── Add room ────────────────────────────────────────────────────────────

    async def async_step_add_room(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        errors = {}
        if user_input is not None:
            name = user_input[CONF_ROOM_NAME].strip()
            if not name:
                errors[CONF_ROOM_NAME] = "empty_name"
            else:
                color_idx = len(self._rooms) % len(ROOM_COLORS)
                self._pending_room_changes = {
                    CONF_ROOM_ID: _slug(name) + "_" + uuid.uuid4().hex[:4],
                    CONF_ROOM_NAME: name,
                    CONF_ROOM_COLOR: user_input.get(CONF_ROOM_COLOR, ROOM_COLORS[color_idx]),
                    # layout defaults
                    "x": 60, "y": 60, "w": 150, "h": 110,
                }
                self._editing_room_id = None  # new room
                return await self.async_step_sensors_menu()

        return self.async_show_form(
            step_id="add_room",
            data_schema=_room_schema(),
            errors=errors,
        )

    # ── Edit room menu ──────────────────────────────────────────────────────

    async def async_step_edit_room_menu(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Sub-menu for a specific room."""
        room = self._room_by_id(self._editing_room_id)
        return self.async_show_menu(
            step_id="edit_room_menu",
            menu_options=["rename_room", "sensors_menu", "ir_menu", "auto_off_menu"],
            description_placeholders={"room": room[CONF_ROOM_NAME] if room else ""},
        )

    # Dynamic dispatch: edit__<room_id> routes here
    async def async_step_edit__(
        self, user_input: dict[str, Any] | None = None, room_id: str = ""
    ) -> config_entries.FlowResult:
        self._editing_room_id = room_id
        room = self._room_by_id(room_id)
        if not room:
            return await self.async_step_init()
        self._pending_room_changes = dict(room)
        return await self.async_step_edit_room_menu()

    def __getattr__(self, name: str):
        """Intercept edit__<room_id> step calls dynamically."""
        if name.startswith("async_step_edit__"):
            room_id = name[len("async_step_edit__"):]
            async def _handler(user_input=None):
                return await self.async_step_edit__(user_input, room_id=room_id)
            return _handler
        raise AttributeError(name)

    # ── Rename room ─────────────────────────────────────────────────────────

    async def async_step_rename_room(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        errors = {}
        room = self._room_by_id(self._editing_room_id)
        if user_input is not None:
            name = user_input[CONF_ROOM_NAME].strip()
            if not name:
                errors[CONF_ROOM_NAME] = "empty_name"
            else:
                self._pending_room_changes[CONF_ROOM_NAME] = name
                self._pending_room_changes[CONF_ROOM_COLOR] = user_input.get(CONF_ROOM_COLOR, room[CONF_ROOM_COLOR])
                return await self._save_room_changes()

        return self.async_show_form(
            step_id="rename_room",
            data_schema=_room_schema(room),
            errors=errors,
        )

    # ── Sensors sub-menu ────────────────────────────────────────────────────

    async def async_step_sensors_menu(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """
        Single form to reassign any sensor independently.
        Pre-populated with current values so unchanged fields stay intact.
        """
        room = self._pending_room_changes or (self._room_by_id(self._editing_room_id) or {})
        errors = {}

        if user_input is not None:
            # Merge — None means "unassign this sensor"
            for key in [CONF_TEMP_SENSOR, CONF_HUMIDITY_SENSOR, CONF_PRESENCE_SENSOR, CONF_AC_STATE_ENTITY]:
                self._pending_room_changes[key] = user_input.get(key) or None

            if self._editing_room_id is None:
                # New room flow — continue to IR step
                return await self.async_step_ir_menu()
            return await self._save_room_changes()

        return self.async_show_form(
            step_id="sensors_menu",
            description_placeholders={"room": room.get(CONF_ROOM_NAME, "")},
            data_schema=_sensor_schema(room),
            errors=errors,
        )

    # ── IR sub-menu ─────────────────────────────────────────────────────────

    async def async_step_ir_menu(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """
        Assign or change the IR device for a room.
        Handles: add new IR blaster, swap device, remove IR entirely.
        Changes trigger helper creation/removal automatically via __init__.py.
        """
        room = self._pending_room_changes or (self._room_by_id(self._editing_room_id) or {})

        if user_input is not None:
            self._pending_room_changes[CONF_IR_TYPE] = user_input.get(CONF_IR_TYPE, IR_TYPE_NONE)
            self._pending_room_changes[CONF_IR_DEVICE] = user_input.get(CONF_IR_DEVICE, "")

            if self._editing_room_id is None:
                # New room flow — continue to auto-off
                return await self.async_step_auto_off_menu()
            return await self._save_room_changes()

        return self.async_show_form(
            step_id="ir_menu",
            description_placeholders={"room": room.get(CONF_ROOM_NAME, "")},
            data_schema=_ir_schema(room),
        )

    # ── Auto-off sub-menu ───────────────────────────────────────────────────

    async def async_step_auto_off_menu(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        room = self._pending_room_changes or (self._room_by_id(self._editing_room_id) or {})
        has_presence = bool(room.get(CONF_PRESENCE_SENSOR))

        if not has_presence:
            # No presence sensor — auto-off not applicable
            if self._editing_room_id is None:
                return await self._save_room_changes()
            return self.async_show_form(
                step_id="auto_off_menu",
                description_placeholders={"room": room.get(CONF_ROOM_NAME, "")},
                data_schema=vol.Schema({}),
                errors={"base": "no_presence_sensor"},
            )

        if user_input is not None:
            self._pending_room_changes[CONF_AUTO_OFF_ENABLED] = user_input.get(CONF_AUTO_OFF_ENABLED, False)
            self._pending_room_changes[CONF_AUTO_OFF_DELAY] = user_input.get(CONF_AUTO_OFF_DELAY, DEFAULT_AUTO_OFF_DELAY)
            return await self._save_room_changes()

        return self.async_show_form(
            step_id="auto_off_menu",
            description_placeholders={"room": room.get(CONF_ROOM_NAME, "")},
            data_schema=_auto_off_schema(room),
        )

    # ── Remove room ─────────────────────────────────────────────────────────

    async def async_step_remove_room(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        if user_input is not None:
            room_id = user_input.get("room_id")
            if room_id:
                self._rooms = [r for r in self._rooms if r[CONF_ROOM_ID] != room_id]
                # Cleanup of helpers/automations happens in __init__.py listener
                return self._finish()
            return await self.async_step_init()

        room_options = {r[CONF_ROOM_ID]: r[CONF_ROOM_NAME] for r in self._rooms}
        return self.async_show_form(
            step_id="remove_room",
            data_schema=vol.Schema({
                vol.Required("room_id"): SelectSelector(
                    SelectSelectorConfig(
                        options=[{"value": k, "label": v} for k, v in room_options.items()],
                        mode=SelectSelectorMode.LIST,
                    )
                )
            }),
        )

    # ── Save helpers ────────────────────────────────────────────────────────

    async def _save_room_changes(self) -> config_entries.FlowResult:
        """Merge pending changes and persist."""
        changes = self._pending_room_changes
        room_id = changes.get(CONF_ROOM_ID)

        existing_idx = next(
            (i for i, r in enumerate(self._rooms) if r[CONF_ROOM_ID] == room_id),
            None,
        )

        if existing_idx is not None:
            old = dict(self._rooms[existing_idx])
            self._rooms[existing_idx] = {**old, **changes}
            # Signal __init__.py to reconcile helpers/automations
            self.hass.bus.async_fire(
                f"{DOMAIN}_room_updated",
                {"room_id": room_id, "old": old, "new": self._rooms[existing_idx]},
            )
        else:
            # New room
            self._rooms.append(changes)
            self.hass.bus.async_fire(
                f"{DOMAIN}_room_added",
                {"room": changes},
            )

        self._editing_room_id = None
        self._pending_room_changes = {}
        return self._finish()

    def _finish(self) -> config_entries.FlowResult:
        return self.async_create_entry(
            title="",
            data={CONF_ROOMS: self._rooms},
        )
