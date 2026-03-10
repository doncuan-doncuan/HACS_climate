"""
Automation management for Climate IR Dashboard.

Registers and removes HA automations for each room.
Automations appear natively in Settings → Automations.
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.components.automation import (
    DOMAIN as AUTOMATION_DOMAIN,
)

from .const import (
    DOMAIN,
    HELPER_AUTO_OFF_BOOL,
    HELPER_AUTO_OFF_DELAY,
    AUTOMATION_AUTO_OFF,
)

_LOGGER = logging.getLogger(__name__)


def _auto_off_id(room_id: str) -> str:
    return AUTOMATION_AUTO_OFF.format(domain=DOMAIN, room_id=room_id)


def _build_auto_off_automation(
    room_id: str,
    room_name: str,
    presence_entity: str,
    ac_entity: str,
    auto_off_bool_entity: str,
    auto_off_delay_entity: str,
) -> dict[str, Any]:
    """
    Build the automation config dict for auto-off.

    Uses `mode: restart` so the delay resets if presence is
    briefly lost then re-detected (e.g. someone walks past).
    """
    return {
        "id": _auto_off_id(room_id),
        "alias": f"Climate IR: {room_name} auto-off when unoccupied",
        "description": (
            f"Managed by Climate IR Dashboard. "
            f"Turns off {room_name} AC after a configurable delay "
            f"when no presence is detected. "
            f"Edit the delay via the dashboard or the helper entity."
        ),
        "mode": "restart",
        "trigger": [
            {
                "platform": "state",
                "entity_id": presence_entity,
                "to": "off",
            }
        ],
        "condition": [
            {
                "condition": "state",
                "entity_id": auto_off_bool_entity,
                "state": "on",
            }
        ],
        "action": [
            # Wait the configurable delay
            {
                "delay": {
                    "minutes": (
                        f"{{{{ states('{auto_off_delay_entity}') | int(30) }}}}"
                    )
                }
            },
            # Re-check presence hasn't returned during the delay
            {
                "condition": "state",
                "entity_id": presence_entity,
                "state": "off",
            },
            # Turn off AC — handles both climate entities and input_boolean proxies
            {
                "choose": [
                    {
                        "conditions": [
                            {
                                "condition": "template",
                                "value_template": (
                                    f"{{{{ '{ac_entity}'.startswith('climate.') }}}}"
                                ),
                            }
                        ],
                        "sequence": [
                            {
                                "service": "climate.turn_off",
                                "target": {"entity_id": ac_entity},
                            }
                        ],
                    },
                    {
                        "conditions": [
                            {
                                "condition": "template",
                                "value_template": (
                                    f"{{{{ '{ac_entity}'.startswith('input_boolean.') }}}}"
                                ),
                            }
                        ],
                        "sequence": [
                            {
                                "service": "input_boolean.turn_off",
                                "target": {"entity_id": ac_entity},
                            }
                        ],
                    },
                ],
                "default": [],
            },
            # Persistent notification
            {
                "service": "notify.persistent_notification",
                "data": {
                    "title": "Climate IR: Auto-off",
                    "message": (
                        f"{room_name} AC turned off — no presence detected "
                        f"for {{{{ states('{auto_off_delay_entity}') | int(30) }}}} minutes."
                    ),
                    "notification_id": f"climate_ir_auto_off_{room_id}",
                },
            },
        ],
    }


async def async_create_auto_off_automation(
    hass: HomeAssistant,
    room_id: str,
    room_name: str,
    presence_entity: str,
    ac_entity: str,
) -> str | None:
    """
    Create the auto-off automation for a room.
    Returns the automation entity_id or None on failure.
    Skips creation if automation already exists (identified by unique id).
    """
    auto_off_bool = f"input_boolean.{HELPER_AUTO_OFF_BOOL.format(domain=DOMAIN, room_id=room_id)}"
    auto_off_delay = f"input_number.{HELPER_AUTO_OFF_DELAY.format(domain=DOMAIN, room_id=room_id)}"

    config = _build_auto_off_automation(
        room_id, room_name,
        presence_entity, ac_entity,
        auto_off_bool, auto_off_delay,
    )

    try:
        # Check if it already exists
        existing = _find_automation(hass, _auto_off_id(room_id))
        if existing:
            _LOGGER.debug("Auto-off automation for %s already exists", room_id)
            return existing

        await hass.services.async_call(
            AUTOMATION_DOMAIN,
            "create",
            config,
            blocking=True,
        )
        _LOGGER.info("Created auto-off automation for room %s", room_id)
        return f"automation.{_auto_off_id(room_id)}"
    except Exception as err:  # noqa: BLE001
        _LOGGER.error("Failed to create automation for %s: %s", room_id, err)
        return None


async def async_remove_auto_off_automation(
    hass: HomeAssistant,
    room_id: str,
) -> None:
    """Remove the auto-off automation for a room."""
    automation_id = _auto_off_id(room_id)
    entity_id = _find_automation(hass, automation_id)
    if entity_id:
        try:
            await hass.services.async_call(
                AUTOMATION_DOMAIN,
                "delete",
                {"entity_id": entity_id},
                blocking=True,
            )
            _LOGGER.info("Removed auto-off automation for room %s", room_id)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Could not remove automation %s: %s", entity_id, err)


async def async_update_auto_off_automation(
    hass: HomeAssistant,
    room_id: str,
    room_name: str,
    old_config: dict[str, Any],
    new_config: dict[str, Any],
) -> None:
    """
    Reconcile automation when room config changes.

    Cases handled:
    - Presence sensor added → create automation
    - Presence sensor changed → delete + recreate with new entity
    - Presence sensor removed → delete automation
    - AC entity changed → delete + recreate with new entity
    """
    old_presence = old_config.get("presence_sensor")
    new_presence = new_config.get("presence_sensor")
    old_ac = old_config.get("ac_state_entity")
    new_ac = new_config.get("ac_state_entity")

    presence_changed = old_presence != new_presence
    ac_changed = old_ac != new_ac

    # Remove if presence lost or any key entity changed
    if old_presence and (not new_presence or presence_changed or ac_changed):
        await async_remove_auto_off_automation(hass, room_id)

    # Create/recreate if presence exists and AC entity exists
    if new_presence and new_ac and (not old_presence or presence_changed or ac_changed):
        await async_create_auto_off_automation(
            hass, room_id, room_name, new_presence, new_ac,
        )


def _find_automation(hass: HomeAssistant, automation_id: str) -> str | None:
    """Find an automation entity_id by its unique id attribute."""
    for state in hass.states.async_all(AUTOMATION_DOMAIN):
        attrs = state.attributes
        if attrs.get("id") == automation_id:
            return state.entity_id
    return None
