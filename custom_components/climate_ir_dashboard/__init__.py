"""
Climate IR Dashboard — Home Assistant Integration.

Lifecycle:
  async_setup_entry   → called on HA start or integration reload
                        reads room config, creates helpers + automations
                        registers services, fires up WebSocket API endpoint

  async_unload_entry  → clean unload (does NOT delete helpers/automations
                        so user data survives a reload)

  Event listeners:
    climate_ir_dashboard_room_updated → reconcile helpers/automations for changed room
    climate_ir_dashboard_room_added   → create helpers/automations for new room
    climate_ir_dashboard_room_removed → remove helpers/automations for deleted room
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers.typing import ConfigType

from .const import (
    DOMAIN,
    CONF_ROOMS,
    CONF_ROOM_ID,
    CONF_ROOM_NAME,
    CONF_PRESENCE_SENSOR,
    CONF_AC_STATE_ENTITY,
    CONF_IR_TYPE,
    CONF_AUTO_OFF_ENABLED,
    IR_TYPE_NONE,
    SERVICE_SEND_IR,
    SERVICE_LEARN_IR,
    HELPER_AC_STATE,
)
from .helpers import (
    async_create_room_helpers,
    async_remove_room_helpers,
    async_update_room_helpers,
)
from .automations import (
    async_create_auto_off_automation,
    async_remove_auto_off_automation,
    async_update_auto_off_automation,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[str] = []


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up via YAML (not used — we're config-flow only)."""
    hass.data.setdefault(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """
    Called when integration is loaded (HA start or after options change).
    """
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {"entry": entry}

    # Merge options over data (options flow writes to entry.options)
    rooms: list[dict] = list(
        entry.options.get(CONF_ROOMS) or entry.data.get(CONF_ROOMS, [])
    )

    # Create helpers and automations for all rooms
    for room in rooms:
        await _setup_room(hass, room)

    # Register services
    _register_services(hass)

    # Listen for room changes fired by options flow
    @callback
    def _on_room_updated(event) -> None:
        hass.async_create_task(
            _reconcile_room(hass, event.data["room_id"], event.data["old"], event.data["new"])
        )

    @callback
    def _on_room_added(event) -> None:
        hass.async_create_task(_setup_room(hass, event.data["room"]))

    @callback
    def _on_room_removed(event) -> None:
        hass.async_create_task(_teardown_room(hass, event.data["room_id"]))

    entry.async_on_unload(
        hass.bus.async_listen(f"{DOMAIN}_room_updated", _on_room_updated)
    )
    entry.async_on_unload(
        hass.bus.async_listen(f"{DOMAIN}_room_added", _on_room_added)
    )
    entry.async_on_unload(
        hass.bus.async_listen(f"{DOMAIN}_room_removed", _on_room_removed)
    )

    # Re-run setup when options are saved (in case we reload)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    _LOGGER.info("Climate IR Dashboard loaded with %d room(s)", len(rooms))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload — keeps helpers and automations intact."""
    hass.data[DOMAIN].pop(entry.entry_id, None)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Called when options are saved — reload to pick up changes."""
    await hass.config_entries.async_reload(entry.entry_id)


# ── Per-room lifecycle ─────────────────────────────────────────────────────

async def _setup_room(hass: HomeAssistant, room: dict[str, Any]) -> None:
    """Create helpers and automations for a single room."""
    room_id = room[CONF_ROOM_ID]
    room_name = room[CONF_ROOM_NAME]
    has_presence = bool(room.get(CONF_PRESENCE_SENSOR))
    has_ir = room.get(CONF_IR_TYPE, IR_TYPE_NONE) != IR_TYPE_NONE

    await async_create_room_helpers(
        hass,
        room_id=room_id,
        room_name=room_name,
        has_presence=has_presence,
        has_ir=has_ir,
        auto_off_enabled=room.get(CONF_AUTO_OFF_ENABLED, False),
    )

    presence = room.get(CONF_PRESENCE_SENSOR)
    # Prefer explicit AC entity; fall back to the helper we create for IR rooms
    ac_entity = room.get(CONF_AC_STATE_ENTITY) or (
        f"input_boolean.{HELPER_AC_STATE.format(domain=DOMAIN, room_id=room_id)}"
        if has_ir else None
    )

    if presence and ac_entity:
        await async_create_auto_off_automation(
            hass,
            room_id=room_id,
            room_name=room_name,
            presence_entity=presence,
            ac_entity=ac_entity,
        )


async def _teardown_room(hass: HomeAssistant, room_id: str) -> None:
    """Remove all helpers and automations for a deleted room."""
    await async_remove_auto_off_automation(hass, room_id)
    await async_remove_room_helpers(hass, room_id)


async def _reconcile_room(
    hass: HomeAssistant,
    room_id: str,
    old: dict[str, Any],
    new: dict[str, Any],
) -> None:
    """
    Called when a room's config changes via options flow.
    Adds/removes helpers and automations as needed — does NOT touch
    things that haven't changed.
    """
    room_name = new[CONF_ROOM_NAME]

    await async_update_room_helpers(hass, room_id, room_name, old, new)

    new_ac = new.get(CONF_AC_STATE_ENTITY) or (
        f"input_boolean.{HELPER_AC_STATE.format(domain=DOMAIN, room_id=room_id)}"
        if new.get(CONF_IR_TYPE, IR_TYPE_NONE) != IR_TYPE_NONE else None
    )
    new_with_ac = {**new, CONF_AC_STATE_ENTITY: new_ac}

    old_ac = old.get(CONF_AC_STATE_ENTITY) or (
        f"input_boolean.{HELPER_AC_STATE.format(domain=DOMAIN, room_id=room_id)}"
        if old.get(CONF_IR_TYPE, IR_TYPE_NONE) != IR_TYPE_NONE else None
    )
    old_with_ac = {**old, CONF_AC_STATE_ENTITY: old_ac}

    await async_update_auto_off_automation(hass, room_id, room_name, old_with_ac, new_with_ac)

    _LOGGER.info("Reconciled room %s (%s)", room_id, room_name)


# ── Services ───────────────────────────────────────────────────────────────

def _register_services(hass: HomeAssistant) -> None:
    """Register integration services callable from automations/scripts/dashboard."""

    import voluptuous as vol
    import homeassistant.helpers.config_validation as cv

    async def handle_send_ir(call: ServiceCall) -> None:
        """
        Send an IR command via ESPHome or Broadlink.

        service: climate_ir_dashboard.send_ir_command
        data:
          room_id: living_room_abc1
          command: ac_power_on
        """
        room_id = call.data["room_id"]
        command = call.data["command"]
        rooms = _get_rooms(hass)
        room = next((r for r in rooms if r[CONF_ROOM_ID] == room_id), None)
        if not room:
            _LOGGER.error("send_ir_command: room %s not found", room_id)
            return

        ir_type = room.get(CONF_IR_TYPE, IR_TYPE_NONE)
        ir_device = room.get("ir_device", "")

        if ir_type == "esphome" and ir_device:
            # ESPHome service: esphome.<device>_send_command
            service_name = f"{ir_device}_send_command".replace(".", "_").replace("-", "_")
            try:
                await hass.services.async_call(
                    "esphome", service_name, {"command": command}, blocking=True
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.error("IR send failed for %s: %s", room_id, err)

        elif ir_type == "broadlink" and ir_device:
            try:
                await hass.services.async_call(
                    "broadlink", "send",
                    {"device": ir_device, "command": command},
                    blocking=True,
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.error("Broadlink send failed for %s: %s", room_id, err)
        else:
            _LOGGER.warning("No IR device configured for room %s", room_id)

    async def handle_learn_ir(call: ServiceCall) -> None:
        """
        Trigger IR learning mode on an ESPHome device.

        service: climate_ir_dashboard.learn_ir_command
        data:
          room_id: living_room_abc1
          command_name: power_on
        """
        room_id = call.data["room_id"]
        command_name = call.data["command_name"]
        rooms = _get_rooms(hass)
        room = next((r for r in rooms if r[CONF_ROOM_ID] == room_id), None)
        if not room:
            _LOGGER.error("learn_ir_command: room %s not found", room_id)
            return

        ir_device = room.get("ir_device", "")
        if not ir_device:
            _LOGGER.warning("No IR device for room %s", room_id)
            return

        learn_service = f"{ir_device}_learn_command".replace(".", "_").replace("-", "_")
        try:
            await hass.services.async_call(
                "esphome", learn_service, {"command": command_name}, blocking=True
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.error("IR learn failed for %s: %s", room_id, err)

    if not hass.services.has_service(DOMAIN, SERVICE_SEND_IR):
        hass.services.async_register(
            DOMAIN, SERVICE_SEND_IR, handle_send_ir,
            schema=vol.Schema({
                vol.Required("room_id"): cv.string,
                vol.Required("command"): cv.string,
            }),
        )

    if not hass.services.has_service(DOMAIN, SERVICE_LEARN_IR):
        hass.services.async_register(
            DOMAIN, SERVICE_LEARN_IR, handle_learn_ir,
            schema=vol.Schema({
                vol.Required("room_id"): cv.string,
                vol.Required("command_name"): cv.string,
            }),
        )


def _get_rooms(hass: HomeAssistant) -> list[dict]:
    """Get current room list from any loaded entry."""
    for entry_data in hass.data.get(DOMAIN, {}).values():
        entry = entry_data.get("entry")
        if entry:
            return list(
                entry.options.get(CONF_ROOMS) or entry.data.get(CONF_ROOMS, [])
            )
    return []
