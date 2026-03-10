"""
Helper entity management for Climate IR Dashboard.

Creates/removes input_boolean and input_number helpers for each room.
These are used by automations and surfaced in the dashboard.
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.components.input_boolean import (
    DOMAIN as INPUT_BOOLEAN_DOMAIN,
)
from homeassistant.components.input_number import (
    DOMAIN as INPUT_NUMBER_DOMAIN,
)

from .const import (
    DOMAIN,
    DEFAULT_AUTO_OFF_DELAY,
    HELPER_AUTO_OFF_BOOL,
    HELPER_AUTO_OFF_DELAY,
    HELPER_AC_STATE,
)

_LOGGER = logging.getLogger(__name__)


def _bool_id(room_id: str) -> str:
    return HELPER_AUTO_OFF_BOOL.format(domain=DOMAIN, room_id=room_id)


def _delay_id(room_id: str) -> str:
    return HELPER_AUTO_OFF_DELAY.format(domain=DOMAIN, room_id=room_id)


def _ac_state_id(room_id: str) -> str:
    return HELPER_AC_STATE.format(domain=DOMAIN, room_id=room_id)


async def async_create_room_helpers(
    hass: HomeAssistant,
    room_id: str,
    room_name: str,
    has_presence: bool,
    has_ir: bool,
    auto_off_enabled: bool = False,
    auto_off_delay: int = DEFAULT_AUTO_OFF_DELAY,
) -> dict[str, str]:
    """
    Create helper entities for a room. Safe to call multiple times —
    skips creation if entity already exists.

    Returns dict of {helper_type: entity_id} for created/existing helpers.
    """
    created: dict[str, str] = {}

    # input_boolean: AC auto-off toggle (only if room has presence sensor)
    if has_presence:
        bool_id = _bool_id(room_id)
        entity_id = f"input_boolean.{bool_id}"
        if not hass.states.get(entity_id):
            await hass.services.async_call(
                INPUT_BOOLEAN_DOMAIN,
                "create",
                {
                    "name": f"{room_name} AC Auto-off",
                    "icon": "mdi:air-conditioner",
                    "id": bool_id,
                    "initial": auto_off_enabled,
                },
                blocking=True,
            )
            _LOGGER.debug("Created helper %s", entity_id)
        created["auto_off_bool"] = entity_id

        # input_number: auto-off delay
        delay_id = _delay_id(room_id)
        entity_id = f"input_number.{delay_id}"
        if not hass.states.get(entity_id):
            await hass.services.async_call(
                INPUT_NUMBER_DOMAIN,
                "create",
                {
                    "name": f"{room_name} Auto-off Delay",
                    "icon": "mdi:timer",
                    "id": delay_id,
                    "min": 5,
                    "max": 120,
                    "step": 5,
                    "initial": auto_off_delay,
                    "unit_of_measurement": "min",
                    "mode": "slider",
                },
                blocking=True,
            )
            _LOGGER.debug("Created helper %s", entity_id)
        created["auto_off_delay"] = entity_id

    # input_boolean: AC state tracking (if IR device but no native climate entity)
    if has_ir:
        ac_id = _ac_state_id(room_id)
        entity_id = f"input_boolean.{ac_id}"
        if not hass.states.get(entity_id):
            await hass.services.async_call(
                INPUT_BOOLEAN_DOMAIN,
                "create",
                {
                    "name": f"{room_name} AC State",
                    "icon": "mdi:snowflake",
                    "id": ac_id,
                    "initial": False,
                },
                blocking=True,
            )
            _LOGGER.debug("Created helper %s", entity_id)
        created["ac_state"] = entity_id

    return created


async def async_remove_room_helpers(
    hass: HomeAssistant,
    room_id: str,
) -> None:
    """
    Remove helpers for a room when it is deleted.
    Silently skips if entity doesn't exist.
    """
    for entity_id in [
        f"input_boolean.{_bool_id(room_id)}",
        f"input_number.{_delay_id(room_id)}",
        f"input_boolean.{_ac_state_id(room_id)}",
    ]:
        if hass.states.get(entity_id):
            try:
                await hass.services.async_call(
                    entity_id.split(".")[0],
                    "delete",
                    {"id": entity_id.split(".")[1]},
                    blocking=True,
                )
                _LOGGER.debug("Removed helper %s", entity_id)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Could not remove helper %s: %s", entity_id, err)


async def async_update_room_helpers(
    hass: HomeAssistant,
    room_id: str,
    room_name: str,
    old_config: dict[str, Any],
    new_config: dict[str, Any],
) -> None:
    """
    Reconcile helpers when a room's sensor assignments change.

    - If presence sensor added: create auto-off helpers
    - If presence sensor removed: remove auto-off helpers
    - If IR device added: create AC state helper
    - If IR device removed: remove AC state helper
    """
    old_has_presence = bool(old_config.get("presence_sensor"))
    new_has_presence = bool(new_config.get("presence_sensor"))
    old_has_ir = old_config.get("ir_type", "none") != "none"
    new_has_ir = new_config.get("ir_type", "none") != "none"

    if not old_has_presence and new_has_presence:
        _LOGGER.info("Room %s gained presence sensor — creating auto-off helpers", room_id)
        await async_create_room_helpers(
            hass, room_id, room_name,
            has_presence=True, has_ir=False,
        )
    elif old_has_presence and not new_has_presence:
        _LOGGER.info("Room %s lost presence sensor — removing auto-off helpers", room_id)
        for entity_id in [
            f"input_boolean.{_bool_id(room_id)}",
            f"input_number.{_delay_id(room_id)}",
        ]:
            if hass.states.get(entity_id):
                try:
                    await hass.services.async_call(
                        entity_id.split(".")[0], "delete",
                        {"id": entity_id.split(".")[1]}, blocking=True,
                    )
                except Exception as err:  # noqa: BLE001
                    _LOGGER.warning("Could not remove %s: %s", entity_id, err)

    if not old_has_ir and new_has_ir:
        _LOGGER.info("Room %s gained IR device — creating AC state helper", room_id)
        await async_create_room_helpers(
            hass, room_id, room_name,
            has_presence=False, has_ir=True,
        )
    elif old_has_ir and not new_has_ir:
        entity_id = f"input_boolean.{_ac_state_id(room_id)}"
        if hass.states.get(entity_id):
            try:
                await hass.services.async_call(
                    "input_boolean", "delete",
                    {"id": _ac_state_id(room_id)}, blocking=True,
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Could not remove %s: %s", entity_id, err)
