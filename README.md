# Climate IR Dashboard

A Home Assistant integration and Lovelace card for room-by-room climate monitoring, IR AC control, and presence-based auto-off automations.

## Features

- **Per-room sensor assignment** — temperature, humidity, presence, AC state
- **IR blaster control** — ESPHome and Broadlink supported; send commands, learn new ones
- **AC state inference** — detects active cooling from temperature trends even without a native AC integration
- **Auto-off automations** — created natively in HA, visible and editable under Settings → Automations
- **Live floor plan** — draggable room layout with sensor and AC state indicators
- **Non-breaking options flow** — add or swap any sensor/device per room without reconfiguring others

---

## Installation via HACS

1. In HACS, go to **Integrations** → ⋮ → **Custom repositories**
2. Add `https://github.com/YOUR_USERNAME/ha-climate-ir-dashboard` as an **Integration**
3. Install **Climate IR Dashboard**
4. Restart Home Assistant
5. Go to **Settings → Integrations → Add Integration** → search **Climate IR Dashboard**

The Lovelace card is registered automatically.

---

## Manual Installation

1. Copy `custom_components/climate_ir_dashboard/` into your HA config's `custom_components/` directory
2. Copy `www/climate-ir-dashboard.js` into `config/www/`
3. Add the JS as a Lovelace resource:
   - Settings → Dashboards → ⋮ → Resources → Add
   - URL: `/local/climate-ir-dashboard.js` · Type: JavaScript Module
4. Restart HA and add the integration

---

## Setup

### 1. Add the Integration

Settings → Integrations → Add → **Climate IR Dashboard**

The setup wizard guides you through:
- Naming rooms and picking colours
- Assigning sensors (all optional — skip any you don't have)
- Configuring IR devices (ESPHome or Broadlink)
- Setting auto-off behaviour

### 2. Add the Card

In your Lovelace dashboard, add a card → search **Climate IR Dashboard**.

The card reads rooms directly from the integration — no YAML room config needed.

```yaml
type: custom:climate-ir-dashboard
```

---

## Changing Sensors or Devices Later

Go to **Settings → Integrations → Climate IR Dashboard → Configure**.

You'll see a per-room menu:
- **Change sensors** — reassign temperature, humidity, presence, or AC entity independently
- **Change IR device** — add, swap, or remove an IR blaster for a single room
- **Auto-off settings** — toggle and adjust delay
- **Rename / recolour**
- **Add / remove rooms**

Changing one room's IR device does **not** affect other rooms.

When you add a presence sensor to a room, the auto-off helper entities and automation are created automatically. When you remove one, they are cleaned up.

---

## Automations

Auto-off automations are created as native HA automations and are visible at:

**Settings → Automations → "Climate IR: [Room] auto-off when unoccupied"**

You can edit them directly there. The integration will not overwrite manual changes unless you trigger a reconcile via the options flow.

---

## IR Devices

### ESPHome

Your ESPHome device needs a `remote_transmitter` and optionally a `remote_receiver` component.

Example ESPHome config:
```yaml
remote_transmitter:
  pin: GPIO4
  carrier_duty_percent: 50%

remote_receiver:
  pin: GPIO5
  dump: all
```

The integration calls `esphome.<device_name>_send_command` with `command: <command_name>`.

### Broadlink

Uses the HA Broadlink integration. Set the IR device field to your Broadlink entity ID.

---

## AC State Inference

If no native climate entity is available, the dashboard infers AC activity from temperature trends — sustained drops of ≥0.2° across multiple readings suggest active cooling. This is shown as an amber indicator (vs blue for confirmed-on).

For more accurate inference, add a `statistics` platform sensor in `configuration.yaml`:

```yaml
sensor:
  - platform: statistics
    name: "Living Room Temp 30min Mean"
    entity_id: sensor.living_room_temperature
    state_characteristic: mean
    max_age:
      minutes: 30
```

Then create a template binary sensor and assign it as the AC inferred entity for the room.

---

## GitHub Release (for HACS)

HACS requires tagged releases. After pushing to GitHub:

```bash
git tag v1.0.0
git push origin v1.0.0
```

Then create a release on GitHub from that tag. HACS will pick it up automatically.
